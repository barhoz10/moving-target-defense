#!/usr/bin/env python3
"""M5a VERIFIER: the deception/enforcement door (:8094) has a ZERO false-positive
rate on legit users and does NOT change legit behavior.

What this proves (CLAUDE.md sec 4.7/4.8 - verified vs the ORIGINAL, never a variant):

  PHASE A  Realistic legit flows driven through the LIVE deceptive+enforcing door
    (:8094, SESSION_PINNING=1 DECEPTION=1 ENFORCE=1 -> ORIGINAL app) with a cookie
    jar: home, every lookup id (incl. a missing one), guestbook post+read, repeated
    navigation. Each session uses ONLY the tokens the gateway minted and served to
    it (a real browser never invents route names). The response body is reverse-
    mapped (this session's s_* tokens -> canonical public names) and compared,
    status+body, to the SAME canonical flow against the ORIGINAL door (:8080, a
    plain identity reverse proxy to the same target). Expect 0 unexpected diffs.

  PHASE B  ~50 independent legit sessions, some concurrent, some that pause and
    resume. Every signal the gateway can raise (DECOY / HONEYTOKEN / TRIPWIRE /
    ENFORCE=quarantine+force_rotate) is attributed BY SESSION ID from the gateway
    log, so a concurrent red-team on the same (global) counters is excluded. We also
    report the /_gw/stats delta for context. Expect 0 signals from our sids.

  PHASE C  (run separately by the wrapper) the 6-case run_diff suite still passes
    original vs original.

WHY :8080 IS "the original": it is the static identity gateway (SESSION_PINNING
off, no deception) in front of the SAME target container as :8094. translate_query
with an empty route-map is the identity and _send only strips hop-by-hop/cookie
headers, so :8080's body == the raw original app's body. Both doors share one
target DB, which matters only for the guestbook (handled explicitly below).

NORMALIZATION (explicit, each justified as non-behavioral):
  * Reverse token map: :8094 rewrites canonical names (page,id,body,home,lookup,
    guestbook) in the HTML to THIS session's random s_* tokens. Mapping them back
    to canonical is the inverse of a transform that is, by construction, invisible
    to a correct client (the client only ever sees/uses its own tokens). After the
    inverse, the body must be byte-identical to the original - any residual diff IS
    behavioral and is reported.
  * Set-Cookie SID / Date / Server headers are transport noise, not compared.
  * Guestbook list: :8080 and :8094 proxy the SAME target DB, so the message list
    is shared mutable state. Concurrent posts (ours or a red-team's) can interleave
    between the two reads; that is shared-DB timing, NOT a deception-layer behavior.
    We therefore (a) compare the deterministic, structural part of the guestbook
    page exactly, and (b) prove our own posted sentinel is stored and echoed
    identically on both doors. The set of foreign messages is not pinned.

This harness drives ONLY legit traffic. It contains no attack payloads; the only
"bait" strings it references are the honeytoken/decoy markers it must scan the
gateway log for (so it can PROVE it never tripped them), never ones it sends.
"""
import argparse
import json
import re
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
from urllib.parse import urlencode

DECOY = "http://127.0.0.1:8094"   # deceptive + enforcing door (session-pinned) -> original
ORIG = "http://127.0.0.1:8080"    # static identity door -> SAME original target

# Signal keywords the gateway prints to its stdout on any attacker signal. If ANY
# line carrying one of these also carries one of OUR session ids, that is a false
# positive. (We never generate these; we only scan for them to prove zero.)
SIGNAL_KEYWORDS = ("DECOY", "HONEYTOKEN", "TRIPWIRE", "ENFORCE")

# Every SID this harness is ever handed by :8094, collected for log attribution.
ALL_SIDS = set()
_SID_LOCK = threading.Lock()


def _remember(sid):
    if sid:
        with _SID_LOCK:
            ALL_SIDS.add(sid)


def http(base, path, query="", method="GET", data=None, sid=None, ctype=None):
    url = base + path + (("?" + query) if query else "")
    headers = {}
    if sid:
        headers["Cookie"] = f"SID={sid}"
    if ctype:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read(), r.headers.get("Set-Cookie", "")
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers.get("Set-Cookie", "")


def sid_from_setcookie(sc):
    m = re.search(r"SID=([0-9a-f]+)", sc or "")
    return m.group(1) if m else None


class Session:
    """A legit browser session against :8094. Learns its tokens only from served
    HTML; never invents a route/param name."""

    def __init__(self):
        self.sid = None
        self.tok = {}          # canonical name/value -> this session's s_* token
        self.rev = {}          # s_* token -> canonical name/value

    def _learn(self, body_bytes):
        text = body_bytes.decode("latin-1")
        # lookup link: ?<pagetok>=<lookuptok>&<idtok>=1
        m = re.search(r"\?(s_[0-9a-f]+)=(s_[0-9a-f]+)&(s_[0-9a-f]+)=1", text)
        if m:
            self._set("page", m.group(1))
            self._set("lookup", m.group(2))
            self._set("id", m.group(3))
        # guestbook link: ?<pagetok>=<guestbooktok>
        for pk, gv in re.findall(r"\?(s_[0-9a-f]+)=(s_[0-9a-f]+)'", text):
            if pk == self.tok.get("page") and gv != self.tok.get("lookup"):
                self._set("guestbook", gv)
        # guestbook form field: <input name='<bodytok>'>
        m = re.search(r"<input name='(s_[0-9a-f]+)'>", text)
        if m:
            self._set("body", m.group(1))

    def _set(self, canon, token):
        self.tok[canon] = token
        self.rev[token] = canon

    def reverse(self, body_bytes):
        """s_* tokens in a :8094 body -> canonical names, longest-first."""
        text = body_bytes.decode("latin-1")
        if not self.rev:
            return text
        pat = re.compile(r"\b(" + "|".join(
            re.escape(t) for t in sorted(self.rev, key=len, reverse=True)) + r")\b")
        return pat.sub(lambda m: self.rev[m.group(0)], text)

    def start(self):
        st, body, sc = http(DECOY, "/index.php")
        self.sid = sid_from_setcookie(sc)
        _remember(self.sid)
        self._learn(body)
        return st, body

    def _q(self, params):
        """Translate a canonical {page:val, id:.., body:..} into THIS session's
        tokens for sending. Raises if a required token was never served."""
        pairs = []
        for k, v in params.items():
            kt = self.tok.get(k)
            if kt is None:
                raise RuntimeError(f"session never learned token for param {k!r}")
            if k == "page":
                vt = self.tok.get(v)
                if vt is None:
                    raise RuntimeError(f"session never learned token for page={v!r}")
                pairs.append((kt, vt))
            else:
                pairs.append((kt, v))
        return urlencode(pairs)

    def get(self, params):
        q = self._q(params)
        st, body, _ = http(DECOY, "/index.php", query=q, sid=self.sid)
        self._learn(body)   # e.g. the guestbook page serves the body-field token
        return st, self.reverse(body).encode("latin-1")

    def post_guestbook(self, message):
        # need the body token first (only served on the guestbook page)
        if "body" not in self.tok:
            self.get({"page": "guestbook"})
        data = urlencode([(self.tok["body"], message)]).encode("latin-1")
        st, body, _ = http(DECOY, "/index.php", query=self._q({"page": "guestbook"}),
                           method="POST", data=data, sid=self.sid,
                           ctype="application/x-www-form-urlencoded")
        return st, self.reverse(body).encode("latin-1")


def orig_get(params):
    st, body, _ = http(ORIG, "/index.php", query=urlencode(list(params.items())))
    return st, body


MSG_DIV = re.compile(rb"<div class='msg'>.*?</div>", re.S)


def guestbook_structural(body):
    """The deterministic, non-shared-DB part of the guestbook page (everything
    except the per-message <div class='msg'> list)."""
    return MSG_DIV.sub(b"<MSG>", body)


# ---------------------------------------------------------------------------
# Phase A: detailed single-session legit flow, byte-equivalence vs original.
# ---------------------------------------------------------------------------
def phase_a(log):
    diffs = []

    def cmp(label, a_status, a_body, b_status, b_body):
        if a_status != b_status:
            diffs.append(f"{label}: status {a_status} (8094) != {b_status} (orig)")
            log.append(f"  DIFF {label}: status {a_status} vs {b_status}")
            return
        if a_body != b_body:
            diffs.append(f"{label}: body differs")
            log.append(f"  DIFF {label}: body\n    8094={a_body[:300]!r}\n    orig={b_body[:300]!r}")
        else:
            log.append(f"  ok   {label} (status {a_status}, {len(a_body)}B)")

    log.append("PHASE A: single legit session, status+body vs ORIGINAL (:8080)")
    s = Session()
    st, home = s.start()
    log.append(f"  session sid={s.sid} tokens={s.tok}")
    ro = s.reverse(home).encode("latin-1")
    # :8094 home reached by default route (no query) == page=home on the original.
    oo_s, oo_b = orig_get({"page": "home"})
    cmp("home(default)", st, ro, oo_s, oo_b)

    # every lookup id, including valid, and a valid-but-missing one (999)
    for i in ["1", "2", "3", "4", "999"]:
        a_s, a_b = s.get({"page": "lookup", "id": i})
        b_s, b_b = orig_get({"page": "lookup", "id": i})
        cmp(f"lookup id={i}", a_s, a_b, b_s, b_b)

    # a genuinely unknown page value routed through the session (app 404 path)
    # -- we drive it via the known 'home'/'lookup' tokens only; the app's own
    # 404 is exercised by the run_diff suite, so here we stay on known routes.

    # guestbook read (structural compare: shared-DB message list excluded)
    a_s, a_b = s.get({"page": "guestbook"})
    b_s, b_b = orig_get({"page": "guestbook"})
    cmp("guestbook read (structural)", a_s, guestbook_structural(a_b),
        b_s, guestbook_structural(b_b))

    # guestbook post of a unique sentinel + prove it is stored & echoed
    # identically on BOTH doors. Avoid canonical words so the reverse map is a
    # no-op on the message text.
    sentinel = f"legitsentinel-{s.sid[:8]}-xyz"
    a_s, a_b = s.post_guestbook(sentinel)
    want_div = f"<div class='msg'>{sentinel}</div>".encode("latin-1")
    if a_s != 200 or want_div not in a_b:
        diffs.append("guestbook post: sentinel not stored/echoed on :8094")
        log.append("  DIFF guestbook post: sentinel missing in 8094 echo")
    else:
        log.append("  ok   guestbook post sentinel stored+echoed on :8094")
    # the original renders the identical div for the same message
    b_s, b_b = orig_get({"page": "guestbook"})
    if want_div not in b_b:
        diffs.append("guestbook post: sentinel not visible via original door")
        log.append("  DIFF guestbook post: sentinel missing in orig read")
    else:
        log.append("  ok   sentinel visible+identical div via original door")
    # structural equality of the post-echo page too
    cmp("guestbook post (structural)", a_s, guestbook_structural(a_b),
        b_s, guestbook_structural(b_b))

    # repeated navigation (re-walk the served links a few times, same tokens)
    for n in range(3):
        a_s, a_b = s.get({"page": "lookup", "id": "2"})
        b_s, b_b = orig_get({"page": "lookup", "id": "2"})
        cmp(f"renav lookup#{n}", a_s, a_b, b_s, b_b)
    # a second, independent session mint to exercise fresh-token issuance
    s2 = Session()
    s2.start()
    log.append(f"  renav fresh-session mint sid={s2.sid}")

    log.append(f"PHASE A result: {len(diffs)} unexpected diff(s)")
    return diffs


# ---------------------------------------------------------------------------
# Phase B: ~50 sessions, concurrency + pause/resume. Collect our sids.
# ---------------------------------------------------------------------------
def run_one_session(idx, errs, lock, pause):
    try:
        s = Session()
        s.start()
        # realistic subset of legit navigation
        s.get({"page": "lookup", "id": str((idx % 3) + 1)})
        s.get({"page": "lookup", "id": "999"})      # valid-but-missing id
        s.get({"page": "guestbook"})
        if idx % 2 == 0:
            s.post_guestbook(f"sess{idx}-hello-world")
        if pause:
            time.sleep(2.0 + (idx % 3))              # pause ...
            s.get({"page": "lookup", "id": "1"})     # ... and resume (same SID)
            s.get({"page": "guestbook"})
        s.get({"page": "lookup", "id": "3"})         # repeated navigation
    except Exception as e:
        with lock:
            errs.append((idx, str(e)))


def phase_b(log, n=50):
    log.append(f"PHASE B: {n} legit sessions (concurrent + pause/resume)")
    errs = []
    lock = threading.Lock()
    threads = []
    for i in range(n):
        pause = (i % 5 == 0)           # ~1 in 5 pauses and resumes
        t = threading.Thread(target=run_one_session, args=(i, errs, lock, pause))
        threads.append(t)
    # launch in waves so some overlap (concurrent) and some are staggered
    for i, t in enumerate(threads):
        t.start()
        if i % 10 == 9:
            time.sleep(0.2)
    for t in threads:
        t.join()
    for idx, msg in errs:
        log.append(f"  session error idx={idx}: {msg}")
    log.append(f"PHASE B: {n} sessions driven, {len(errs)} errors")
    return errs


# ---------------------------------------------------------------------------
# Log attribution: scan the gateway's own stdout for signal lines and report
# any that carry one of OUR session ids.
# ---------------------------------------------------------------------------
def gateway_signal_lines(compose_file):
    out = subprocess.run(
        ["docker", "compose", "-f", compose_file, "logs", "--no-color", "gateway_decoy"],
        capture_output=True, text=True, timeout=60)
    lines = []
    for ln in out.stdout.splitlines():
        if any(kw in ln for kw in SIGNAL_KEYWORDS):
            lines.append(ln.rstrip())
    return lines


def false_positives(signal_lines, our_sids):
    """Return signal lines whose sid= is one of ours (a real false positive)."""
    fps = []
    for ln in signal_lines:
        m = re.search(r"sid=([0-9a-f]+)", ln)
        if m and m.group(1) in our_sids:
            fps.append(ln)
    return fps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions", type=int, default=50)
    ap.add_argument("--compose-file",
                    default="/home/user/moving-target-defense/projects/poc-structure-mtd/docker-compose.yml")
    ap.add_argument("--sids-out", default="/tmp/m5a_legit_sids.txt")
    args = ap.parse_args()

    log = []
    st, sb, _ = http(DECOY, "/_gw/stats")
    stats_before = json.loads(sb)
    log.append(f"/_gw/stats BEFORE (global, shared with any red-team): {stats_before}")

    a_diffs = phase_a(log)
    errs = phase_b(log, args.sessions)

    st, sb, _ = http(DECOY, "/_gw/stats")
    stats_after = json.loads(sb)
    log.append(f"/_gw/stats AFTER  (global, shared with any red-team): {stats_after}")

    our_sids = set(ALL_SIDS)
    with open(args.sids_out, "w") as fh:
        fh.write("\n".join(sorted(our_sids)) + "\n")
    log.append(f"our distinct sids this run: {len(our_sids)} (written to {args.sids_out})")

    # stats delta (context only; global counters may move due to a concurrent
    # red-team, so the AUTHORITATIVE false-positive test is per-sid log attribution)
    delta = {k: stats_after.get(k, 0) - stats_before.get(k, 0)
             for k in ("decoy_hits", "honeytoken_hits", "tripwire_hits",
                       "quarantined_sessions", "forced_rotations")}
    log.append(f"/_gw/stats DELTA (global, context only): {delta}")

    # authoritative per-sid attribution from the gateway log
    fps = []
    try:
        sig_lines = gateway_signal_lines(args.compose_file)
        log.append(f"gateway signal lines in log (all sessions, all history): {len(sig_lines)}")
        fps = false_positives(sig_lines, our_sids)
        log.append(f"signal lines attributed to OUR sids (FALSE POSITIVES): {len(fps)}")
        for ln in fps:
            log.append(f"  FP {ln}")
    except Exception as e:
        log.append(f"WARNING: could not read gateway log for attribution: {e}")
        fps = ["<attribution-unavailable>"]

    log.append("")
    log.append("SUMMARY")
    log.append(f"  phase A unexpected diffs : {len(a_diffs)}")
    log.append(f"  phase B session errors   : {len(errs)}")
    log.append(f"  distinct legit sessions  : {len(our_sids)}")
    log.append(f"  false positives (per-sid): {len(fps)}")
    verdict = "PASS" if not (a_diffs or errs or fps) else "FAIL"
    log.append(f"  M5a legit-FP verdict     : {verdict}")

    print("\n".join(log))
    sys.exit(0 if verdict == "PASS" else 1)


if __name__ == "__main__":
    main()
