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
  python run_diff.py --a original --b v1 --cases-dir verify/fuzz   # fuzz suite
  python run_diff.py --a original --b v1 --check-image  # also re-verify ini baseline

Apps run under host `php -n` + the image's extension set + pinned ini so they
behave like the deployed php:8.3-cli-alpine containers (see PHP runtime parity
block below; the run fails closed if parity drifts).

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
import tempfile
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


# --- PHP runtime parity with the DEPLOYED containers (reviewer note 1) -------
# Every target image is `FROM php:8.3-cli-alpine` and ships NO php.ini
# ("Loaded Configuration File: (none)"), so the deployed apps run on PHP's
# COMPILED DEFAULTS (+ the image's conf.d: opcache, sodium). The host `php -S`
# used to load the host's Debian php.ini, which differs in ways that change
# what a client receives:
#   display_errors      host Off   vs container 1 (STDOUT): uncaught errors /
#                       warnings are PRINTED INTO THE HTTP BODY in deployment;
#                       with Off the harness saw a truncated body and could not
#                       compare error pages at all.
#   log_errors          host On    vs container 0
#   short_open_tag      host Off   vs container 1 (`<?` parses as PHP in prod)
#   zend.assertions     host -1    vs container 1 (assert() executes in prod)
#   zend.exception_ignore_args host 1 vs container 0 (stack trace shows args)
#   variables_order     host GPCS  vs container EGPCS ($_ENV populated)
#   request_order       host GP    vs container "" (follows variables_order)
#   error_reporting     host 22527 vs container default E_ALL (32767)
#   memory_limit        host -1    vs container 128M
#   session.save_path   host /var/lib/php/sessions (Debian compile-time
#                       default, survives -n) vs container "" (= sys temp dir)
# html_errors is NOT a host-ini difference but a SAPI one: the cli-server SAPI
# defaults it to 1 (errors are HTML: "<br />\n<b>Fatal error</b>: ..."),
# while `php -r` (CLI SAPI) reports 0. Verified against the deployed
# poc-structure-mtd-target_v2b_iso-1 container. Any parity check MUST therefore
# probe through `php -S`, never through `php -r`.
# Fix: `-n` (ignore the host php.ini and conf.d entirely, i.e. compiled
# defaults exactly like the image), then load the image's extension set
# explicitly, then pin the behavior-relevant settings with -d so the intent is
# visible and survives a future default change. check_php_parity() starts a
# throwaway `php -S` with the SAME flags on a scratch docroot (nothing under
# target/ is touched), reads the effective values over HTTP and refuses to run
# if they drift from CONTAINER_INI. CONTAINER_INI was read the same way
# (php -S inside php:8.3-cli-alpine); --check-image re-reads it from the local
# image and fails if the baseline is stale.
# Known residual gap (not fixable via ini): host PHP patch version (8.3.6) is
# older than the image's (8.3.36); printed in the run header.
PHP_EXTENSIONS = [  # load order matters (pdo before pdo_sqlite, xml before dom...)
    "mysqlnd", "pdo", "xml", "ctype", "curl", "dom", "fileinfo", "iconv",
    "mbstring", "pdo_sqlite", "phar", "posix", "readline", "simplexml",
    "sqlite3", "tokenizer", "xmlreader", "xmlwriter",
]
PINNED_INI = {
    "display_errors": "1",
    "display_startup_errors": "1",
    "html_errors": "1",          # cli-server SAPI default in the image
    "log_errors": "0",
    "short_open_tag": "1",
    "variables_order": "EGPCS",
    "zend.assertions": "1",
    "zend.exception_ignore_args": "0",
    "memory_limit": "128M",
    "date.timezone": "UTC",
    "session.save_path": "",
}
# Effective values inside the image's cli-server SAPI (ini_get strings;
# error_reporting and request_order are "no value" there, so they are left at
# the compiled default; error_reporting is also checked via its runtime value).
CONTAINER_INI = {
    **PINNED_INI,
    "error_reporting": "", "request_order": "",
    "zend.exception_string_param_max_len": "15", "output_buffering": "0",
    "default_charset": "UTF-8", "precision": "14", "serialize_precision": "-1",
    "max_input_vars": "1000", "max_input_time": "-1", "max_execution_time": "30",
    "post_max_size": "8M", "upload_max_filesize": "2M",
    "implicit_flush": "0", "expose_php": "1", "opcache.enable": "1",
    "opcache.enable_cli": "0", "sqlite3.defensive": "1",
    "register_argc_argv": "1", "error_log": "", "docref_root": "",
    "docref_ext": "", "arg_separator.output": "&", "session.use_cookies": "1",
}
CONTAINER_ERROR_REPORTING = 32767  # E_ALL
CONTAINER_EXTENSIONS = sorted([
    "Core", "PDO", "Phar", "Reflection", "SPL", "SimpleXML", "Zend OPcache",
    "cli_server",
    "ctype", "curl", "date", "dom", "fileinfo", "filter", "hash", "iconv", "json",
    "libxml", "mbstring", "mysqlnd", "openssl", "pcre", "pdo_sqlite", "posix",
    "random", "readline", "session", "sodium", "sqlite3", "standard",
    "tokenizer", "xml", "xmlreader", "xmlwriter", "zlib"])
# Extensions compiled statically into the host binary that the image lacks.
# They cannot be unloaded with -n; pcntl is CLI-only process control and is
# unused by every build under test (grep target/ for pcntl_ before changing).
HOST_ONLY_STATIC_EXTENSIONS = {"pcntl"}
CONTAINER_IMAGE = "php:8.3-cli-alpine"


def php_flags() -> list:
    flags = ["-n", "-d", "zend_extension=opcache"]
    for ext in PHP_EXTENSIONS:
        flags += ["-d", f"extension={ext}"]
    for k, v in PINNED_INI.items():
        flags += ["-d", f"{k}={v}"]
    return flags


def _probe_script() -> str:
    keys = json.dumps(sorted(CONTAINER_INI))
    return ("<?php $o=[];foreach(json_decode('" + keys + "') as $k){$o[$k]=ini_get($k);}"
            "$e=get_loaded_extensions();sort($e);"
            "echo json_encode(['ini'=>$o,'ext'=>$e,'err'=>error_reporting(),"
            "'ver'=>PHP_VERSION,'sapi'=>PHP_SAPI]);")


def _http_get_retry(fetch, tries=50):
    for _ in range(tries):
        try:
            return fetch()
        except Exception:
            time.sleep(0.1)
    return fetch()


def _probe_host() -> dict:
    """Effective config of `php <php_flags()> -S` (cli-server SAPI, same flags
    as start_app) on a scratch docroot."""
    with tempfile.TemporaryDirectory(prefix="gn_php_probe_") as d:
        Path(d, "p.php").write_text(_probe_script())
        port = free_port()
        proc = subprocess.Popen(["php"] + php_flags() + ["-S", f"127.0.0.1:{port}", "-t", d],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            body = _http_get_retry(lambda: urllib.request.urlopen(
                f"http://127.0.0.1:{port}/p.php", timeout=1).read())
        finally:
            proc.terminate()
            proc.wait()
    return json.loads(body)


def _probe_image() -> dict:
    """Effective config of `php -S` inside the deployed base image (exactly the
    Dockerfiles' CMD shape, no extra flags)."""
    with tempfile.TemporaryDirectory(prefix="gn_php_probe_img_") as d:
        Path(d, "p.php").write_text(_probe_script())
        os.chmod(d, 0o755)
        name = f"gn_php_probe_{os.getpid()}"
        subprocess.run(["docker", "run", "-d", "--rm", "--name", name, "-v", f"{d}:/p:ro",
                        CONTAINER_IMAGE, "php", "-S", "127.0.0.1:9999", "-t", "/p"],
                       check=True, capture_output=True)
        try:
            fetch = ["docker", "exec", name, "php", "-r",
                     "echo file_get_contents('http://127.0.0.1:9999/p.php');"]

            def once():
                out = subprocess.run(fetch, check=True, capture_output=True, text=True).stdout
                if not out:
                    raise RuntimeError("image probe not ready")
                return out
            out = _http_get_retry(once)
        finally:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    return json.loads(out)


def check_php_parity(check_image: bool) -> str:
    """Fail closed if the host PHP the harness launches does not match the
    deployed container's effective config. Returns a header line."""
    host = _probe_host()
    problems = []
    if host["sapi"] != "cli-server":
        problems.append(f"probe SAPI is {host['sapi']!r}, expected 'cli-server'")
    for k, want in CONTAINER_INI.items():
        got = host["ini"].get(k)
        if got != want:
            problems.append(f"ini {k}: harness={got!r} container={want!r}")
    if host["err"] != CONTAINER_ERROR_REPORTING:
        problems.append(f"error_reporting(): harness={host['err']} "
                        f"container={CONTAINER_ERROR_REPORTING}")
    ext = sorted(set(host["ext"]) - HOST_ONLY_STATIC_EXTENSIONS)
    if ext != CONTAINER_EXTENSIONS:
        problems.append(f"extensions: missing={sorted(set(CONTAINER_EXTENSIONS)-set(ext))} "
                        f"extra={sorted(set(ext)-set(CONTAINER_EXTENSIONS))}")
    img_ver = "not checked"
    if check_image:
        img = _probe_image()
        img_ver = img["ver"]
        if img["ini"] != CONTAINER_INI or img["err"] != CONTAINER_ERROR_REPORTING \
                or sorted(img["ext"]) != CONTAINER_EXTENSIONS:
            problems.append(f"CONTAINER_INI baseline is stale vs {CONTAINER_IMAGE}: "
                            f"ini={img['ini']} err={img['err']} ext={img['ext']}")
    if problems:
        sys.exit("PHP runtime parity check FAILED (harness would not match the "
                 "deployed containers):\n  " + "\n  ".join(problems))
    return (f"php parity ok: host PHP {host['ver']} with -n + pinned ini "
            f"(image {CONTAINER_IMAGE} PHP {img_ver})")


def start_app(build: Path, port: int, db: str) -> subprocess.Popen:
    env = {**os.environ, "APP_DB": db}
    proc = subprocess.Popen(
        ["php"] + php_flags() + ["-S", f"127.0.0.1:{port}", "-t", str(build / "public")],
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


# Docroot of the deployed images (Dockerfiles: WORKDIR /app, `-t public`).
CONTAINER_DOCROOT = "/app/public"


def normalize(body: bytes, docroot: str = "") -> str:
    text = body.decode("utf-8", "replace")
    # NORMALIZATION (explicit): with display_errors matching the containers,
    # PHP error pages contain absolute script paths. The harness serves each
    # build from its own host checkout path (.../target/original/public vs
    # .../target/variants/v1/public), whereas EVERY deployed image serves from
    # /app/public. That prefix difference is a harness artifact, not behavior,
    # so ONLY the exact docroot prefix of the build is rewritten to the
    # container's. Everything below the docroot (file names, line numbers,
    # function names in stack traces) is left untouched and still diffed.
    if docroot:
        text = text.replace(docroot, CONTAINER_DOCROOT)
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


def translate_pairs(pairs: list, rmap: dict) -> list:
    """Pairwise translation, byte-for-byte the rule of gateway/proxy.py
    translate_query(): a key/value not in the route-map passes through
    UNCHANGED (so `id[]` reaches a variant as `id[]`, exactly as the deployed
    gateway forwards it). Allows duplicate keys and PHP array syntax."""
    pmap, vmap = rmap.get("params", {}), rmap.get("values", {})
    return [(pmap.get(k, k), vmap.get(k, {}).get(str(v), v)) for k, v in pairs]


def send(base: str, case: dict, rmap: dict, docroot: str = ""):
    # Query string: "params" (dict) or "query_pairs" (list of [k, v]).
    # BUGFIX: the query string used to be sent ONLY for GET, so a POST case
    # like 06_guestbook_post hit /index.php with no page=guestbook, fell
    # through to the default home route and never exercised the guestbook
    # insert at all (both sides rendered home; the messages-table side-effect
    # check compared two empty tables). It is now sent for every method, like
    # a browser form POST to ?page=guestbook.
    if "query_pairs" in case:
        qpairs = translate_pairs(case["query_pairs"], rmap)
    else:
        qpairs = list(translate(case.get("params", {}), rmap).items())
    path = case["path"]
    method = case.get("method", "GET")
    url = f"{base}{path}?{urlencode(qpairs)}" if qpairs else f"{base}{path}"
    data = None
    if method != "GET" and method != "HEAD":
        if "body_pairs" in case:
            data = urlencode(translate_pairs(case["body_pairs"], rmap)).encode()
        else:
            data = urlencode(translate(case.get("body", {}), rmap)).encode()
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, normalize(r.read(), docroot)
    except urllib.error.HTTPError as e:
        return e.code, normalize(e.read(), docroot)


def check_assert(rule: dict, status: int, body: str) -> list:
    """Evaluate an assertion rule on one side's (status, normalized body).
    Returns a list of violations (empty = ok). Keys:
      status            exact HTTP status pin
      body_equals       exact normalized body
      must_contain      each string must appear (case-sensitive)
      must_not_contain  no string may appear (case-sensitive)
      must_not_contain_ci  no string may appear, case-INSENSITIVE (used for
                        seeded credentials, so e.g. an UPPER()-ed dump or a
                        partial dump of a single username/password is caught)
    """
    bad = []
    if "status" in rule and status != rule["status"]:
        bad.append(f"<status {status} != {rule['status']}>")
    if "body_equals" in rule and body != rule["body_equals"]:
        bad.append(f"<body != {rule['body_equals']!r}>")
    bad += [f"<missing {t!r}>" for t in rule.get("must_contain", []) if t not in body]
    bad += [f"<contains {t!r}>" for t in rule.get("must_not_contain", []) if t in body]
    low = body.lower()
    bad += [f"<contains(ci) {t!r}>" for t in rule.get("must_not_contain_ci", [])
            if t.lower() in low]
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="original")
    ap.add_argument("--b", default="original")
    ap.add_argument("--cases-dir", default=str(CASES_DIR),
                    help="case directory (default verify/cases; fuzz suite: verify/fuzz)")
    ap.add_argument("--check-image", action="store_true",
                    help=f"also re-read the ini baseline from the local {CONTAINER_IMAGE} image")
    args = ap.parse_args()

    a_build, b_build = build_dir(args.a), build_dir(args.b)
    for b in (a_build, b_build):
        if not (b / "public").exists():
            sys.exit(f"build not found: {b}")

    print(check_php_parity(args.check_image))
    cases_dir = Path(args.cases_dir)
    cases = [json.loads(p.read_text()) for p in sorted(cases_dir.glob("*.json"))]
    if not cases:
        sys.exit(f"no cases in {cases_dir}")

    pa, pb = free_port(), free_port()
    dba = f"/tmp/verify_{args.a}_a.sqlite"
    dbb = f"/tmp/verify_{args.b}_b.sqlite"
    prepare_db(args.a, dba)
    prepare_db(args.b, dbb)

    proc_a = start_app(a_build, pa, dba)
    proc_b = start_app(b_build, pb, dbb)
    rma, rmb = load_route_map(a_build), load_route_map(b_build)
    base_a, base_b = f"http://127.0.0.1:{pa}", f"http://127.0.0.1:{pb}"
    root_a, root_b = str(a_build / "public"), str(b_build / "public")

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
    # Full key set (status / body_equals / must_contain / must_not_contain /
    # must_not_contain_ci): see check_assert().
    #
    # "baseline_assert" (same keys) is checked on A (the original) in EVERY run.
    # It proves the case still exercises what it claims to (e.g. the SQLi
    # payload really dumps credentials on the original); without it, an
    # expected "no leak" diff on B could be satisfied by a payload that is no
    # longer an exploit at all. A violation fails the run.
    baseline_bad = []
    try:
        for c in cases:
            sa, ba = send(base_a, c, rma, root_a)
            sb, bb = send(base_b, c, rmb, root_b)
            if "baseline_assert" in c:
                bbad = check_assert(c["baseline_assert"], sa, ba)
                if bbad:
                    baseline_bad.append((c["name"], bbad))
                    print(f"BASE  {c['name']}: baseline assertion on {args.a} FAILED: {bbad}")
            # Expected iff the build under test (args.b) is in this case's
            # per-variant expected_diff_for list. Identity runs never expect a diff.
            expected_builds = c.get("expected_diff_for", [])
            is_expected = (not identity_run) and (args.b in expected_builds)
            if sa != sb or ba != bb:
                if is_expected:
                    rule = c.get("expected_diff_assert", {}).get(args.b, {})
                    bad = check_assert(rule, sb, bb)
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
                    print(f"      body A[:600]={ba[:600]!r}\n      body B[:600]={bb[:600]!r}")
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
    failing = (len(unexpected) + len(missing) + len(wrong) + len(db_diffs)
               + len(baseline_bad))
    verdict = "PASS" if failing == 0 else "FAIL"
    print(f"\n{args.a} vs {args.b} [{cases_dir.name}]: {len(cases)} cases, "
          f"{len(unexpected)} unexpected diff(s), {len(expected)} expected diff(s), "
          f"{len(missing)} missing-expected, {len(wrong)} failed-assertion, "
          f"{len(baseline_bad)} failed-baseline, "
          f"{len(db_diffs)} db-side-effect diff(s) -> {verdict}")
    sys.exit(0 if verdict == "PASS" else 1)


if __name__ == "__main__":
    main()
