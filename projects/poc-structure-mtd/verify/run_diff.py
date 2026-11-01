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

    # Diff classification (FINDING 3):
    # A case may carry "expected_diff": true (e.g. an intended, pre-authorized
    # security fix like parameterizing a SQLi sink). Such a diff is detected and
    # PRINTED like any other, but it does NOT fail the run. Only *unexpected*
    # diffs fail. This keeps the verdict honest and automatable: M4's unattended
    # FAIL-rate loop keys on the exit code, so a correctly-SQLi-fixed variant must
    # exit 0, not be counted as broken.
    #
    # Verdict rule: exit 0 / PASS iff there are ZERO unexpected diffs.
    #
    # Edge case: a case marked expected_diff that does NOT differ. Meaning depends
    # on what we are comparing:
    #   - Comparing a real VARIANT against the original (args.a != args.b): the
    #     variant left the intended change out (e.g. the SQLi sink is still
    #     exploitable). That is a real failure of the fix - we PRINT a loud
    #     MISS/MISSING-EXPECTED-DIFF line and count it as failing (exit 1), because
    #     a variant that silently preserves a known-dangerous sink must not pass
    #     unattended.
    #   - Comparing a build against ITSELF (args.a == args.b, the M0 identity
    #     baseline that proves the harness/normalizers are sound): no fix was
    #     applied on either side, so the expected diff legitimately cannot appear.
    #     Here a missing expected-diff is NOT a failure - it is reported as an
    #     informational baseline line and the run stays PASS.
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
            is_expected = bool(c.get("expected_diff"))
            if sa != sb or ba != bb:
                if is_expected:
                    expected.append(c["name"])
                    print(f"DIFF  {c['name']}: status {sa} vs {sb}  [EXPECTED: {c.get('reason','')}]")
                else:
                    unexpected.append((c["name"], sa, sb))
                    print(f"DIFF  {c['name']}: status {sa} vs {sb}  [UNEXPECTED]")
                if ba != bb:
                    print(f"      body A[:120]={ba[:120]!r}\n      body B[:120]={bb[:120]!r}")
            else:
                if is_expected and not identity_run:
                    missing.append(c["name"])
                    print(f"MISS  {c['name']}: expected a diff (reason: {c.get('reason','')}) "
                          f"but {args.b} matches {args.a} -> intended change NOT applied")
                elif is_expected:
                    print(f"ok    {c['name']} (status {sa}) "
                          f"[identity baseline: expected-diff case, no fix on either side]")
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
