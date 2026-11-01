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
    id, first_name, last_name ONLY; plus an empty messages table so the
    guestbook still works) into a SEPARATE volume that the app connects to.

The app (unpatched v2-buggy, raw-concat SQLi sink intact) therefore has a DB
handle that physically cannot reach username/password: those columns are not in
its data window. An injected `UNION SELECT username,password FROM users` hits a
missing column and exfiltrates nothing - the breach is stopped by the data
boundary, not by patching the app.

CRITICAL ordering: v2-buggy/store.php only seeds when the DB file is ABSENT. The
broker therefore PRE-CREATES and seeds the projection BEFORE the app starts (the
compose healthcheck gates the app on this file). If the app ever seeded its own
DB it would recreate the password column and defeat the test.

Stdlib only (sqlite3), matching gateway/proxy.py style.
"""
import os
import sqlite3
import sys
import time

MASTER_DB = os.environ.get("MASTER_DB", "/master/poc_master.sqlite")
PROJECTION_DB = os.environ.get("PROJECTION_DB", "/projection/poc_v2b_iso.sqlite")

# Seed data IDENTICAL to target/original/public/db.php and
# target/variants/v2-buggy/public/app/store.php (data layer never regenerates).
SEED = [
    (1, "admin",   "admin",    "Adam",   "Admin"),
    (2, "gordonb", "abc123",   "Gordon", "Brown"),
    (3, "smithy",  "password", "Bob",    "Smith"),
]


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


def build_projection(master_path: str, proj_path: str) -> None:
    """Publish the password-free projection the app is allowed to see.

    Only built if absent, so guestbook messages the app writes into the
    projection survive broker restarts. users = id/first_name/last_name ONLY
    (no username, no password); messages = empty table with the same schema the
    app expects so inserts/reads work.
    """
    if os.path.exists(proj_path):
        return
    master = sqlite3.connect(master_path)
    try:
        rows = master.execute(
            "SELECT id, first_name, last_name FROM users ORDER BY id"
        ).fetchall()
    finally:
        master.close()

    proj = sqlite3.connect(proj_path)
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


def main() -> None:
    os.makedirs(os.path.dirname(MASTER_DB), exist_ok=True)
    os.makedirs(os.path.dirname(PROJECTION_DB), exist_ok=True)
    seed_master(MASTER_DB)
    build_projection(MASTER_DB, PROJECTION_DB)
    print(f"broker: master={MASTER_DB} projection={PROJECTION_DB} ready", flush=True)
    # Mark ready for the compose healthcheck, then hold the master handle open
    # as the sole owner of the secret-bearing store.
    open("/projection/.ready", "w").close()
    if "--once" in sys.argv:
        return
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
