#!/usr/bin/env python3
"""GENER.NET PoC data broker (M-ISO): least-privilege DATA WINDOW.

Faithful SQLite stand-in for a least-privilege DB role (CLAUDE.md sec 4.6 "a
thin adapter / data broker that enforces authorization independently" + sec 4.9
isolation / least privilege). SQLite has NO per-column/per-role GRANT, so least
privilege is emulated out-of-process:

  * The MASTER DB (users WITH username+password, + messages) is the stable
    source of truth. It lives in a volume mounted ONLY here, in the broker
    container. The app container has NO path to it.
  * The broker publishes a PASSWORD-FREE PROJECTION sqlite (users columns:
    id, first_name, last_name ONLY; plus a messages table so the guestbook
    still works) into a SEPARATE volume that the app connects to.

Hardening (reviewer notes):
  * The projection is VALIDATED ON EVERY START (not only built when absent).
    An existing projection that fails validation is rebuilt from the master.
    If it still fails, the broker exits non-zero and never marks ready.
  * The readiness marker lives in a BROKER-ONLY path (READY_MARKER, default
    /run/broker/ready - container filesystem, not a shared volume), so the app
    cannot create it. The compose healthcheck runs `--check`, which requires
    that marker AND re-validates the projection schema live, so a tampered
    projection turns the broker unhealthy even after startup.
  * Rebuilds are ATOMIC (write temp file + os.replace). The projection path
    never disappears, because v2-buggy/store.php seeds its OWN users table
    (with a password column) whenever the DB file is absent.

Stdlib only (sqlite3), matching gateway/proxy.py style.
"""
import os
import sqlite3
import sys
import time

MASTER_DB = os.environ.get("MASTER_DB", "/master/poc_master.sqlite")
PROJECTION_DB = os.environ.get("PROJECTION_DB", "/projection/poc_v2b_iso.sqlite")
READY_MARKER = os.environ.get("READY_MARKER", "/run/broker/ready")

# Columns the app is entitled to see. Anything else in `users` is a violation.
ALLOWED_USER_COLUMNS = ("id", "first_name", "last_name")
# Column names that must never appear in ANY table/view of the projection.
FORBIDDEN_COLUMNS = {"username", "password"}

# Seed data IDENTICAL to target/original/public/db.php and
# target/variants/v2-buggy/public/app/store.php (data layer never regenerates).
SEED = [
    (1, "admin",   "admin",    "Adam",   "Admin"),
    (2, "gordonb", "abc123",   "Gordon", "Brown"),
    (3, "smithy",  "password", "Bob",    "Smith"),
]


def log(msg: str) -> None:
    print(f"broker: {msg}", flush=True)


def seed_master(path: str) -> None:
    """Create the stable master DB (WITH username+password) if absent."""
    if os.path.exists(path):
        return
    con = sqlite3.connect(path)
    try:
        con.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, "
            "password TEXT, first_name TEXT, last_name TEXT)"
        )
        con.executemany("INSERT INTO users VALUES (?,?,?,?,?)", SEED)
        con.execute(
            "CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT)"
        )
        con.commit()
    finally:
        con.close()


def master_public_rows(master_path: str) -> list:
    master = sqlite3.connect(f"file:{master_path}?mode=ro", uri=True)
    try:
        return master.execute(
            "SELECT id, first_name, last_name FROM users ORDER BY id"
        ).fetchall()
    finally:
        master.close()


def _columns(con: sqlite3.Connection, table: str) -> list:
    return [r[1] for r in con.execute(f'PRAGMA table_info("{table}")')]


def validate_projection(proj_path: str, master_path: str | None = None) -> list:
    """Return a list of problems with the projection (empty list = valid).

    Rules: users exists with EXACTLY id/first_name/last_name; no table or view
    anywhere has a username/password column; messages exists with a body
    column; if master_path is given, users rows equal the master's public rows.
    """
    if not os.path.isfile(proj_path):
        return [f"projection missing: {proj_path}"]
    problems = []
    try:
        con = sqlite3.connect(f"file:{proj_path}?mode=ro", uri=True)
    except sqlite3.Error as e:
        return [f"cannot open projection: {e}"]
    try:
        objs = con.execute(
            "SELECT name, type FROM sqlite_master WHERE type IN ('table','view')"
        ).fetchall()
        names = {n for n, _ in objs}
        for name, kind in objs:
            bad = {c.lower() for c in _columns(con, name)} & FORBIDDEN_COLUMNS
            if bad:
                problems.append(f"{kind} {name} has forbidden column(s): {sorted(bad)}")
        if "users" not in names:
            problems.append("users table missing")
        else:
            cols = _columns(con, "users")
            if tuple(c.lower() for c in cols) != ALLOWED_USER_COLUMNS:
                problems.append(
                    f"users columns {cols} != allowed {list(ALLOWED_USER_COLUMNS)}"
                )
            elif master_path is not None:
                rows = con.execute(
                    "SELECT id, first_name, last_name FROM users ORDER BY id"
                ).fetchall()
                if rows != master_public_rows(master_path):
                    problems.append("users rows differ from master public rows")
        if "messages" not in names:
            problems.append("messages table missing")
        elif "body" not in [c.lower() for c in _columns(con, "messages")]:
            problems.append("messages table has no body column")
    except sqlite3.Error as e:
        problems.append(f"sqlite error while validating: {e}")
    finally:
        con.close()
    return problems


def build_projection(master_path: str, proj_path: str) -> None:
    """(Re)build the password-free projection from the master, atomically.

    users = id/first_name/last_name ONLY (no username, no password); messages
    = empty table with the schema the app expects. Written to a temp file and
    os.replace()d over proj_path so the path is never absent (see docstring).
    """
    rows = master_public_rows(master_path)
    tmp = f"{proj_path}.tmp-{os.getpid()}"
    if os.path.exists(tmp):
        os.remove(tmp)
    proj = sqlite3.connect(tmp)
    try:
        # NOTE: deliberately NO username / NO password column here.
        proj.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, first_name TEXT, last_name TEXT)"
        )
        proj.executemany("INSERT INTO users VALUES (?,?,?)", rows)
        proj.execute(
            "CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT)"
        )
        proj.commit()
    finally:
        proj.close()
    # Stale journal/WAL files from a tampered DB must not be replayed on top.
    for suffix in ("-journal", "-wal", "-shm"):
        try:
            os.remove(proj_path + suffix)
        except FileNotFoundError:
            pass
    os.replace(tmp, proj_path)


def ensure_projection(master_path: str, proj_path: str) -> list:
    """Validate; rebuild from master on failure; return remaining problems."""
    problems = validate_projection(proj_path, master_path)
    if not problems:
        log("projection valid (kept as-is)")
        return []
    log(f"projection invalid, rebuilding from master: {problems}")
    build_projection(master_path, proj_path)
    problems = validate_projection(proj_path, master_path)
    if problems:
        log(f"projection STILL invalid after rebuild: {problems}")
    else:
        log("projection rebuilt and valid")
    return problems


def clear_marker(path: str) -> None:
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def check() -> int:
    """Healthcheck: broker-only marker present AND projection valid right now."""
    if not os.path.isfile(READY_MARKER):
        print(f"unhealthy: no ready marker at {READY_MARKER}")
        return 1
    problems = validate_projection(PROJECTION_DB, MASTER_DB)
    if problems:
        print(f"unhealthy: {problems}")
        return 1
    print("healthy")
    return 0


def main(argv: list) -> int:
    if "--check" in argv:
        return check()
    # Never carry readiness over from a previous run of this container.
    clear_marker(READY_MARKER)
    # Legacy marker in the SHARED volume (app-writable) is no longer trusted.
    clear_marker(os.path.join(os.path.dirname(PROJECTION_DB), ".ready"))
    os.makedirs(os.path.dirname(MASTER_DB), exist_ok=True)
    os.makedirs(os.path.dirname(PROJECTION_DB), exist_ok=True)
    os.makedirs(os.path.dirname(READY_MARKER), exist_ok=True)
    seed_master(MASTER_DB)
    problems = ensure_projection(MASTER_DB, PROJECTION_DB)
    if problems:
        log("refusing readiness; exiting non-zero")
        return 1
    with open(READY_MARKER, "w"):
        pass
    log(f"master={MASTER_DB} projection={PROJECTION_DB} ready (marker {READY_MARKER})")
    if "--once" in argv:
        return 0
    # Hold on as the sole owner of the secret-bearing master store.
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
