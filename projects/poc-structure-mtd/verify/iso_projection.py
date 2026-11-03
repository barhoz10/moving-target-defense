#!/usr/bin/env python3
"""Build a fresh M-ISO password-free projection for the equivalence harness.

The harness must test the SAME projection the deployed broker publishes, not a
re-implementation of it. So this helper does NOT copy the schema/seed: it loads
broker/build_projection.py by path (read-only; broker/ is not edited) and calls
its own seed_master() + build_projection() into throwaway paths. Any change the
builder makes to the projection logic is therefore picked up by the verifier
automatically.

It then asserts the window is really password-free (no username/password
column in users) so a broken projection cannot silently turn the iso run into a
plain v2-buggy run with the full table.

Usage (standalone):  python iso_projection.py <projection_path>
"""
import importlib.util
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BROKER_SRC = ROOT / "broker" / "build_projection.py"

FORBIDDEN_COLUMNS = {"username", "password"}


def _load_broker():
    spec = importlib.util.spec_from_file_location("gn_broker_projection", BROKER_SRC)
    mod = importlib.util.module_from_spec(spec)
    # Read-only on broker/: never drop a __pycache__ into a tree we do not own.
    prev, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(mod)  # module top-level only defines functions/consts
    finally:
        sys.dont_write_bytecode = prev
    return mod


def users_columns(db_path: str) -> list:
    con = sqlite3.connect(db_path)
    try:
        return [r[1] for r in con.execute("PRAGMA table_info(users)")]
    finally:
        con.close()


def assert_password_free(db_path: str) -> None:
    cols = set(users_columns(db_path))
    leaked = cols & FORBIDDEN_COLUMNS
    if leaked:
        raise RuntimeError(f"projection {db_path} exposes forbidden columns {sorted(leaked)}")
    if not cols:
        raise RuntimeError(f"projection {db_path} has no users table")


def build_fresh_projection(proj_path: str) -> str:
    """Create a fresh master + projection pair; return the projection path."""
    master_path = proj_path + ".master"
    for p in (proj_path, master_path):
        if os.path.exists(p):
            os.remove(p)
    broker = _load_broker()
    broker.seed_master(master_path)
    broker.build_projection(master_path, proj_path)
    # The master is the broker's secret store; the app under test gets ONLY the
    # projection path. Remove the master so nothing in the harness run can reach it.
    os.remove(master_path)
    assert_password_free(proj_path)
    return proj_path


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/verify_iso_projection.sqlite"
    build_fresh_projection(out)
    print(f"projection {out}: users columns = {users_columns(out)}")
