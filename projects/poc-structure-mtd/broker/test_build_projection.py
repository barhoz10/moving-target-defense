"""Unit tests for the M-ISO broker projection hardening (pytest, stdlib only).

Run: docker run --rm -v "$PWD/broker:/src:ro" -w /src python:3.12-alpine \
       sh -c "pip install -q pytest && pytest -q -p no:cacheprovider"
"""
import importlib
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture()
def bp(tmp_path, monkeypatch):
    monkeypatch.setenv("MASTER_DB", str(tmp_path / "master" / "m.sqlite"))
    monkeypatch.setenv("PROJECTION_DB", str(tmp_path / "proj" / "p.sqlite"))
    monkeypatch.setenv("READY_MARKER", str(tmp_path / "run" / "ready"))
    import build_projection
    mod = importlib.reload(build_projection)
    os.makedirs(tmp_path / "master")
    os.makedirs(tmp_path / "proj")
    mod.seed_master(mod.MASTER_DB)
    return mod


def _cols(path, table):
    con = sqlite3.connect(path)
    try:
        return [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
    finally:
        con.close()


def _start(bp):
    return bp.main(["--once"])


def test_fresh_start_builds_valid_projection_and_marks_ready(bp):
    assert _start(bp) == 0
    assert _cols(bp.PROJECTION_DB, "users") == ["id", "first_name", "last_name"]
    assert bp.validate_projection(bp.PROJECTION_DB, bp.MASTER_DB) == []
    assert os.path.isfile(bp.READY_MARKER)
    assert bp.check() == 0


def test_marker_is_not_in_shared_projection_dir(bp):
    _start(bp)
    proj_dir = os.path.dirname(bp.PROJECTION_DB)
    assert not os.path.exists(os.path.join(proj_dir, ".ready"))
    assert os.path.dirname(bp.READY_MARKER) != proj_dir


def test_legacy_shared_marker_is_removed_on_start(bp):
    legacy = os.path.join(os.path.dirname(bp.PROJECTION_DB), ".ready")
    open(legacy, "w").close()
    _start(bp)
    assert not os.path.exists(legacy)


def test_valid_projection_kept_so_messages_survive_restart(bp):
    _start(bp)
    con = sqlite3.connect(bp.PROJECTION_DB)
    con.execute("INSERT INTO messages (body) VALUES ('keep-me')")
    con.commit()
    con.close()
    assert _start(bp) == 0
    con = sqlite3.connect(bp.PROJECTION_DB)
    assert con.execute("SELECT body FROM messages").fetchall() == [("keep-me",)]
    con.close()


def _app_style_seed(path):
    """What v2-buggy/store.php creates when the file is absent (secret columns)."""
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, "
                "password TEXT, first_name TEXT, last_name TEXT)")
    con.execute("INSERT INTO users VALUES (1,'u','p','A','B')")
    con.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT)")
    con.commit()
    con.close()


@pytest.mark.parametrize("tamper", [
    "app_seeded_secret_columns",
    "extra_password_column",
    "side_table_with_password",
    "view_exposing_username",
    "messages_dropped",
    "users_rows_changed",
    "garbage_file",
])
def test_tampered_projection_is_rebuilt(bp, tamper):
    p = bp.PROJECTION_DB
    if tamper == "app_seeded_secret_columns":
        _app_style_seed(p)
    elif tamper == "garbage_file":
        with open(p, "wb") as f:
            f.write(b"not a sqlite database at all" * 100)
    else:
        _start(bp)
        con = sqlite3.connect(p)
        stmt = {
            "extra_password_column": "ALTER TABLE users ADD COLUMN password TEXT",
            "side_table_with_password": "CREATE TABLE creds (username TEXT, password TEXT)",
            "view_exposing_username": "CREATE VIEW v AS SELECT first_name AS username FROM users",
            "messages_dropped": "DROP TABLE messages",
            "users_rows_changed": "UPDATE users SET first_name='Mallory' WHERE id=1",
        }[tamper]
        con.execute(stmt)
        con.commit()
        con.close()
    assert bp.validate_projection(p, bp.MASTER_DB) != []
    assert bp.check() == 1  # healthcheck sees the tamper live
    assert _start(bp) == 0
    assert bp.validate_projection(p, bp.MASTER_DB) == []
    assert _cols(p, "users") == ["id", "first_name", "last_name"]
    assert bp.check() == 0


def test_check_fails_without_marker_even_if_schema_valid(bp):
    _start(bp)
    os.remove(bp.READY_MARKER)
    assert bp.check() == 1


def test_still_invalid_after_rebuild_exits_nonzero_and_not_ready(bp, monkeypatch):
    # Simulate a rebuild that cannot produce a valid projection.
    monkeypatch.setattr(bp, "build_projection", lambda m, p: None)  # leaves bad file
    _app_style_seed(bp.PROJECTION_DB)
    os.makedirs(os.path.dirname(bp.READY_MARKER), exist_ok=True)
    open(bp.READY_MARKER, "w").close()  # stale marker from a previous run
    assert _start(bp) == 1
    assert not os.path.exists(bp.READY_MARKER)
    assert bp.check() == 1


def test_rebuild_is_atomic_path_never_absent(bp, monkeypatch):
    _app_style_seed(bp.PROJECTION_DB)
    seen = []
    real_replace = os.replace

    def spy(src, dst):
        seen.append(os.path.exists(dst))
        real_replace(src, dst)

    monkeypatch.setattr(bp.os, "replace", spy)
    assert _start(bp) == 0
    assert seen == [True]  # target existed right up to the atomic swap
