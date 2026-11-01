#!/usr/bin/env python3
"""GENER.NET equivalence harness (the moat).

Differential testing: replay the same canonical cases against two app builds
(original and a variant), translating canonical route/param names to each
build's INTERNAL names via its route-map.json, then diff status + normalized
body. ANY behavioral difference is a FAIL.

M0 goal: `run_diff.py --a original --b original` -> 0 diffs, proving the harness
and normalization are sound before a real variant can produce a meaningful diff.

Each build gets its own fresh SQLite DB so stateful cases (guestbook) are
deterministic and independent. Stdlib only.

Usage:
  python run_diff.py --a original --b original
  python run_diff.py --a original --b v1
  python run_diff.py --a original --b v2-buggy-iso   # M-ISO data-window build

M-ISO: "v2-buggy-iso" is NOT a separate code tree. It is the SAME
target/variants/v2-buggy app (same public/, same route-map.json), started with
APP_DB pointing at a fresh password-free PROJECTION built by the broker's own
logic (verify/iso_projection.py loads broker/build_projection.py). So the only
difference vs the plain v2-buggy run is the data window.

After the HTTP cases, DB side effects are diffed too (messages + users rows),
see diff_db_side_effects().
"""
import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
import urllib.error
import sqlite3
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "target"
CASES_DIR = Path(__file__).resolve().parent / "cases"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from iso_projection import build_fresh_projection, FORBIDDEN_COLUMNS  # noqa: E402


# Builds that reuse another build's code tree but run against a different,
# pre-built data window. name -> code tree under target/variants/.
DATA_WINDOW_BUILDS = {"v2-buggy-iso": "v2-buggy"}


def build_dir(name: str) -> Path:
    if name == "original":
        return TARGET / "original"
    return TARGET / "variants" / DATA_WINDOW_BUILDS.get(name, name)


def prepare_db(name: str, path: str) -> None:
    """Fresh DB per run. Plain builds self-seed on first request (file absent).
    Data-window builds get the broker's projection PRE-CREATED, exactly like the
    compose wiring (store.php only seeds when the file is absent, so a
    pre-existing projection is used as-is and never gains a password column)."""
    for f in (path, path + ".master"):
        if os.path.exists(f):
            os.remove(f)
    if name in DATA_WINDOW_BUILDS:
        build_fresh_projection(path)


def load_route_map(build: Path) -> dict:
    rm = build / "route-map.json"
    data = {"params": {}, "values": {}}
    if rm.exists():
        data.update(json.loads(rm.read_text()))
    return data


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def start_app(build: Path, port: int, db: str) -> subprocess.Popen:
    env = {**os.environ, "APP_DB": db}
    proc = subprocess.Popen(
        ["php", "-S", f"127.0.0.1:{port}", "-t", str(build / "public")],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1)
            return proc
        except urllib.error.HTTPError:
            return proc
        except Exception:
            time.sleep(0.1)
    raise RuntimeError(f"app {build.name} did not start")


def translate(params: dict, rmap: dict) -> dict:
    pmap, vmap = rmap.get("params", {}), rmap.get("values", {})
    out = {}
    for k, v in params.items():
        out[pmap.get(k, k)] = vmap.get(k, {}).get(str(v), v)
    return out


# Normalization: remove noise that is not behavioral.
NORMALIZERS = [
    (re.compile(r"PHPSESSID=[a-z0-9]+", re.I), "PHPSESSID=<id>"),
    (re.compile(r'name=["\']csrf[^>]*>', re.I), "csrf<token>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}\b"), "<ts>"),
]


def normalize(body: bytes) -> str:
    text = body.decode("utf-8", "replace")
    for pat, repl in NORMALIZERS:
        text = pat.sub(repl, text)
    return text


def _rows(db: str, sql: str):
    con = sqlite3.connect(db)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def _cols(db: str, table: str) -> list:
    return [r[1] for r in _rows(db, f"PRAGMA table_info({table})")]


def diff_db_side_effects(dba: str, dbb: str, b_name: str) -> list:
    """Compare persisted state after all cases ran (DB side effects).
    Returns a list of human-readable diff strings (empty = identical)."""
    diffs = []
    # messages: full rows, must be identical (guestbook writes).
    ma = _rows(dba, "SELECT id, body FROM messages ORDER BY id")
    mb = _rows(dbb, "SELECT id, body FROM messages ORDER BY id")
    if ma != mb:
        diffs.append(f"messages rows differ: A={ma!r} B={mb!r}")
    # users: full rows when schemas match.
    ca, cb = _cols(dba, "users"), _cols(dbb, "users")
    if ca == cb:
        ua = _rows(dba, "SELECT * FROM users ORDER BY id")
        ub = _rows(dbb, "SELECT * FROM users ORDER BY id")
        if ua != ub:
            diffs.append(f"users rows differ: A={ua!r} B={ub!r}")
    elif b_name in DATA_WINDOW_BUILDS:
        # NORMALIZATION (explicit, M-ISO only): the data-window build's DB is a
        # PROJECTION that by design omits username/password (those live only in
        # the broker's master). The schema difference IS the security boundary
        # under test, not app behavior, so users is compared on the projected
        # columns only. The projection must still contain EVERY column of B and
        # B must not contain any forbidden column (checked below), and the
        # projected rows must be identical.
        missing_in_a = [c for c in cb if c not in ca]
        if missing_in_a:
            diffs.append(f"projection has columns not in original users: {missing_in_a}")
        else:
            sel = ", ".join(cb)
            ua = _rows(dba, f"SELECT {sel} FROM users ORDER BY id")
            ub = _rows(dbb, f"SELECT {sel} FROM users ORDER BY id")
            if ua != ub:
                diffs.append(f"users projected rows differ: A={ua!r} B={ub!r}")
        leaked = set(cb) & FORBIDDEN_COLUMNS
        if leaked:
            diffs.append(f"data window LEAKS forbidden columns after run: {sorted(leaked)}")
    else:
        diffs.append(f"users schema differs: A={ca} B={cb}")
    return diffs


def send(base: str, case: dict, rmap: dict):
    params = translate(case.get("params", {}), rmap)
    path = case["path"]
    method = case.get("method", "GET")
    if method == "GET":
        url = f"{base}{path}?{urlencode(params)}" if params else f"{base}{path}"
        data = None
    else:
        url = f"{base}{path}"
        data = urlencode(translate(case.get("body", {}), rmap)).encode()
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, normalize(r.read())
    except urllib.error.HTTPError as e:
        return e.code, normalize(e.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="original")
    ap.add_argument("--b", default="original")
    args = ap.parse_args()

    a_build, b_build = build_dir(args.a), build_dir(args.b)
    for b in (a_build, b_build):
        if not (b / "public").exists():
            sys.exit(f"build not found: {b}")

    cases = [json.loads(p.read_text()) for p in sorted(CASES_DIR.glob("*.json"))]
    if not cases:
        sys.exit("no cases in verify/cases/")

    pa, pb = free_port(), free_port()
    dba = f"/tmp/verify_{args.a}_a.sqlite"
    dbb = f"/tmp/verify_{args.b}_b.sqlite"
    prepare_db(args.a, dba)
    prepare_db(args.b, dbb)

    proc_a = start_app(a_build, pa, dba)
    proc_b = start_app(b_build, pb, dbb)
    rma, rmb = load_route_map(a_build), load_route_map(b_build)
    base_a, base_b = f"http://127.0.0.1:{pa}", f"http://127.0.0.1:{pb}"

    # Diff classification (FINDING 3; PER-VARIANT refinement):
    # A case may carry "expected_diff_for": [<variant names>] - the list of
    # variant builds for which this case is EXPECTED to differ from the original
    # (e.g. an intended, pre-authorized security fix like parameterizing a SQLi
    # sink that ONLY v1 applied). Whether a diff is "expected" therefore depends
    # on WHICH build is under test (args.b), not on the case alone:
    #   - A diff on a case is EXPECTED iff args.b is in that case's
    #     expected_diff_for list; otherwise the diff is UNEXPECTED and fails.
    # An expected diff is detected and PRINTED like any other but does NOT fail
    # the run. Only *unexpected* diffs fail. This keeps the verdict honest and
    # automatable: M4's unattended FAIL-rate loop keys on the exit code.
    #
    # Verdict rule: exit 0 / PASS iff there are ZERO unexpected diffs AND ZERO
    # missing-expected diffs.
    #
    # Edge case: a case listed in expected_diff_for for args.b that does NOT
    # differ. That build was supposed to carry the intended change but left it
    # out (e.g. the SQLi sink is still exploitable) -> loud MISS line, counts as
    # failing (exit 1), because a build that silently preserves a known-dangerous
    # sink it was meant to fix must not pass unattended.
    #   - For a build NOT in the list (the original itself, or a bug-preserving
    #     control fixture like v2-buggy where the SQLi is KEPT by design): the
    #     case is simply expected to NOT diff. If it does, that is UNEXPECTED and
    #     fails. If it does not diff, that is the correct state - NOT a miss - and
    #     the run stays PASS. This is exactly the v2-buggy case: lookup_sqli
    #     dumps the same injected rows as the original, so it does not diff, and
    #     because v2-buggy is not in expected_diff_for that is a PASS, not a miss.
    #   - Comparing a build against ITSELF (args.a == args.b, the M0 identity
    #     baseline): no variant fix applies on either side, so no expected diff
    #     can appear; a non-diff is correct and the run stays PASS.
    # Either way this does not weaken any normalizer or the body comparison - the
    # byte-level diff is unchanged; only the pass/fail bookkeeping distinguishes
    # authorized from unauthorized behavioral change.
    identity_run = (args.a == args.b)
    unexpected = []   # diffs that fail the run
    expected = []     # authorized diffs that occurred as intended
    missing = []      # cases that were supposed to differ but did not
    wrong = []        # expected diffs that occurred but in the WRONG way
    # An "expected diff" alone only proves the response CHANGED, not that it
    # changed in the intended way (any breakage would also "differ"). A case may
    # carry "expected_diff_assert": {<build>: {"must_not_contain": [...],
    # "must_contain": [...]}} - checked on B's normalized body whenever the diff
    # is expected for that build. A violated assertion fails the run.
    try:
        for c in cases:
            sa, ba = send(base_a, c, rma)
            sb, bb = send(base_b, c, rmb)
            # Expected iff the build under test (args.b) is in this case's
            # per-variant expected_diff_for list. Identity runs never expect a diff.
            expected_builds = c.get("expected_diff_for", [])
            is_expected = (not identity_run) and (args.b in expected_builds)
            if sa != sb or ba != bb:
                if is_expected:
                    rule = c.get("expected_diff_assert", {}).get(args.b, {})
                    bad = [t for t in rule.get("must_not_contain", []) if t in bb]
                    bad += [f"<missing {t!r}>" for t in rule.get("must_contain", []) if t not in bb]
                    if bad:
                        wrong.append((c["name"], bad))
                        print(f"DIFF  {c['name']}: status {sa} vs {sb}  [EXPECTED for {args.b} "
                              f"BUT ASSERTION FAILED: {bad}]")
                    else:
                        expected.append(c["name"])
                        print(f"DIFF  {c['name']}: status {sa} vs {sb}  [EXPECTED for {args.b}: {c.get('reason','')}"
                              f"{'; assertions ok' if rule else ''}]")
                else:
                    unexpected.append((c["name"], sa, sb))
                    print(f"DIFF  {c['name']}: status {sa} vs {sb}  [UNEXPECTED]")
                if ba != bb:
                    print(f"      body A[:120]={ba[:120]!r}\n      body B[:120]={bb[:120]!r}")
            else:
                if is_expected:
                    missing.append(c["name"])
                    print(f"MISS  {c['name']}: expected a diff for {args.b} "
                          f"(reason: {c.get('reason','')}) "
                          f"but {args.b} matches {args.a} -> intended change NOT applied")
                elif expected_builds:
                    # Case carries a per-variant expected-diff list, but the build
                    # under test is NOT in it (the original, the identity baseline,
                    # or a bug-preserving control like v2-buggy). A non-diff here
                    # is the CORRECT state - not a miss - and stays PASS.
                    print(f"ok    {c['name']} (status {sa}) "
                          f"[no expected diff for {args.b}; expected only for {expected_builds}]")
                else:
                    print(f"ok    {c['name']} (status {sa})")
    finally:
        proc_a.terminate()
        proc_b.terminate()

    db_diffs = diff_db_side_effects(dba, dbb, args.b)
    for d in db_diffs:
        print(f"DBDIFF {d}  [UNEXPECTED]")
    if not db_diffs:
        print("ok    db side effects (messages rows; users rows"
              f"{' on projected columns' if args.b in DATA_WINDOW_BUILDS else ''})")

    # Missing expected diffs fail only on a variant comparison (see note above).
    failing = len(unexpected) + len(missing) + len(wrong) + len(db_diffs)
    verdict = "PASS" if failing == 0 else "FAIL"
    print(f"\n{args.a} vs {args.b}: {len(cases)} cases, "
          f"{len(unexpected)} unexpected diff(s), {len(expected)} expected diff(s), "
          f"{len(missing)} missing-expected, {len(wrong)} failed-assertion, "
          f"{len(db_diffs)} db-side-effect diff(s) -> {verdict}")
    sys.exit(0 if verdict == "PASS" else 1)


if __name__ == "__main__":
    main()
