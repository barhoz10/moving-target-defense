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
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "target"
CASES_DIR = Path(__file__).resolve().parent / "cases"


def build_dir(name: str) -> Path:
    return TARGET / "original" if name == "original" else TARGET / "variants" / name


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
    for f in (dba, dbb):
        if os.path.exists(f):
            os.remove(f)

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
                    expected.append(c["name"])
                    print(f"DIFF  {c['name']}: status {sa} vs {sb}  [EXPECTED for {args.b}: {c.get('reason','')}]")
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

    # Missing expected diffs fail only on a variant comparison (see note above).
    failing = len(unexpected) + len(missing)
    verdict = "PASS" if failing == 0 else "FAIL"
    print(f"\n{args.a} vs {args.b}: {len(cases)} cases, "
          f"{len(unexpected)} unexpected diff(s), {len(expected)} expected diff(s), "
          f"{len(missing)} missing-expected -> {verdict}")
    sys.exit(0 if verdict == "PASS" else 1)


if __name__ == "__main__":
    main()
