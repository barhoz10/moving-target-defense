#!/usr/bin/env python3
"""GENER.NET PoC gateway.

Front door for the lab. Forwards every request to an upstream variant and,
using a route-map, translates STABLE PUBLIC names -> the variant's INTERNAL
names before forwarding.

Two modes:

  * SESSION_PINNING unset/0 (M0/M1/M2 behavior, UNCHANGED): one static global
    route-map. Every client sees the same public names forever. This is the
    plain reverse proxy used on :8080 (identity) and :8081 (v1).

  * SESSION_PINNING=1 (M3): a SECOND, per-session rotating layer is stacked on
    top of the static route-map.

TWO-LAYER MODEL (session-pinning mode):

  Layer A  (NEW, per-session, rotating)   session-token  <->  canonical public
           Each session gets its OWN random hex tokens for the public interface:
           the param names {page,id,body} and the route values {home,lookup,
           guestbook}. Minted on first contact, stored in-memory keyed by SID.

  Layer B  (EXISTING, static per-variant)  canonical public  <->  variant
           internal name. This is the variant's route-map.json (params/values).

  INBOUND:  client session-token --(Layer A reverse)--> canonical
                                 --(Layer B)-----------> variant internal --> upstream
  OUTBOUND: upstream body (names) --(canonical/internal -> this session's
            Layer A token)--> client. The client only ever sees its own tokens.

Stdlib only (no pip) so the acceptance checks run offline. In-memory only; no
persistence; tokens from `secrets`; no secrets on disk.

Env:
  UPSTREAM          base url of the variant, e.g. http://target:80
  ROUTE_MAP         path to route-map.json (optional; identity if absent)
  LISTEN            host:port to bind (default 0.0.0.0:8080)
  SESSION_PINNING   "1" to enable Layer A (per-session rotating tokens)
"""
import json
import os
import re
import secrets
import threading
import urllib.request
import urllib.error
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qsl, urlencode

UPSTREAM = os.environ.get("UPSTREAM", "http://127.0.0.1:80").rstrip("/")
ROUTE_MAP_PATH = os.environ.get("ROUTE_MAP", "")
HOST, _, PORT = os.environ.get("LISTEN", "0.0.0.0:8080").partition(":")
SESSION_PINNING = os.environ.get("SESSION_PINNING", "0") == "1"

# route-map.json: {"params": {"page": {"public->internal"}}, "values": {"page": {...}}}
# M0 original ships an empty/identity map.
ROUTE_MAP = {"params": {}, "values": {}}
if ROUTE_MAP_PATH and os.path.exists(ROUTE_MAP_PATH):
    with open(ROUTE_MAP_PATH) as fh:
        ROUTE_MAP.update(json.load(fh))

HOP_BY_HOP = {"connection", "keep-alive", "transfer-encoding", "te",
              "trailer", "proxy-authorization", "proxy-authenticate", "upgrade"}

# ---------------------------------------------------------------------------
# Layer A: per-session rotating public tokens (session-pinning mode only)
# ---------------------------------------------------------------------------
# The canonical public interface of the toy app: 3 params and the 3 route
# values that the `page` param can take. These are exactly the names the app
# emits in its HTML and expects in query strings / form bodies.
CANON_PARAMS = ["page", "id", "body"]
CANON_PAGE_VALUES = ["home", "lookup", "guestbook"]
# Which params carry an enumerable route value (vs. free-form data like id/body).
PARAM_HAS_ROUTE_VALUES = {"page"}

_LOCK = threading.Lock()
SESSIONS = {}          # sid -> {"params": {canon: tok}, "values": {"page": {canon: tok}}}
TRIPWIRE_HITS = 0      # count of inbound requests presenting stale/foreign tokens


def new_token() -> str:
    return "s_" + secrets.token_hex(4)


def mint_session_map() -> dict:
    """A fresh, distinct-per-session token map over {page,id,body} + page values."""
    return {
        "params": {c: new_token() for c in CANON_PARAMS},
        "values": {"page": {c: new_token() for c in CANON_PAGE_VALUES}},
    }


def session_to_canonical(query: str, sess: dict):
    """Layer A reverse: this session's tokens -> canonical public names.

    Returns (list_of_canonical_pairs, tripwire_bool). A token (param key, or a
    `page` route value) that is NOT in this session's current map is a stale
    (post-rotation) or foreign (another session's) token -> tripwire; we abort
    translation and the caller returns an identical-to-normal 404.
    """
    rev_params = {tok: c for c, tok in sess["params"].items()}
    rev_values = {p: {tok: c for c, tok in m.items()} for p, m in sess["values"].items()}
    out = []
    for k, v in parse_qsl(query, keep_blank_values=True):
        canon_k = rev_params.get(k)
        if canon_k is None:
            return None, True  # TRIPWIRE: unknown param token
        if canon_k in rev_values:
            canon_v = rev_values[canon_k].get(v)
            if canon_v is None:
                return None, True  # TRIPWIRE: unknown route-value token
            out.append((canon_k, canon_v))
        else:
            out.append((canon_k, v))  # free-form data (id number, body text, ...)
    return out, False


def build_outbound_replacements(sess: dict) -> dict:
    """canonical/internal public name -> this session's Layer A token.

    The PoC apps emit CANONICAL public names in their HTML (e.g.
    `?page=lookup&id=1`, `<input name='body'>`), so the canonical mapping is the
    one that actually fires here. We ALSO add the variant's INTERNAL names (from
    route-map.json) so the rewrite still holds if a variant were to leak its
    internal names into the body. TOY-SCOPE: a flat token replace over the known
    small, fixed name set -- fine for a 3-route demo, not a general HTML rewriter.
    """
    repl = {}
    pmap = ROUTE_MAP.get("params", {})          # canonical -> internal
    vmap = ROUTE_MAP.get("values", {})          # param -> {canonical -> internal}
    for canon, tok in sess["params"].items():
        repl[canon] = tok                        # canonical public -> session token
        internal = pmap.get(canon)
        if internal:
            repl[internal] = tok                 # variant internal -> session token
    for canon, tok in sess["values"]["page"].items():
        repl[canon] = tok
        internal = vmap.get("page", {}).get(canon)
        if internal:
            repl[internal] = tok
    return repl


def rewrite_outbound(body: bytes, sess: dict) -> bytes:
    """Replace public names in an HTML body with this session's tokens."""
    repl = build_outbound_replacements(sess)
    if not repl:
        return body
    text = body.decode("latin-1")
    # Longest-first, word-boundary matches so e.g. "id" does not hit substrings.
    pattern = re.compile(
        r"\b(" + "|".join(re.escape(n) for n in sorted(repl, key=len, reverse=True)) + r")\b"
    )
    return pattern.sub(lambda m: repl[m.group(0)], text).encode("latin-1")


def translate_query(query: str) -> str:
    """Layer B: rename canonical public param names/values to the variant's
    internal ones. Shared by URL query strings and x-www-form-urlencoded bodies.
    """
    pmap = ROUTE_MAP.get("params", {})
    vmap = ROUTE_MAP.get("values", {})
    out = []
    for k, v in parse_qsl(query, keep_blank_values=True):
        nk = pmap.get(k, k)
        nv = vmap.get(k, {}).get(v, v)
        out.append((nk, nv))
    return urlencode(out)


def is_form_body(headers) -> bool:
    """True if the Content-Type is application/x-www-form-urlencoded."""
    ctype = headers.get("Content-Type", "")
    return ctype.split(";", 1)[0].strip().lower() == "application/x-www-form-urlencoded"


def is_html(headers) -> bool:
    return "text/html" in (headers.get("Content-Type", "") or "").lower()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    # -- low-level upstream call ------------------------------------------
    def _forward(self, path: str, query: str, body, extra_resp_headers=None):
        url = UPSTREAM + path + (("?" + query) if query else "")
        req = urllib.request.Request(url, data=body, method=self.command)
        for k, v in self.headers.items():
            lk = k.lower()
            if lk in HOP_BY_HOP or lk == "host" or lk == "content-length" or lk == "cookie":
                continue
            req.add_header(k, v)
        if body is not None:
            req.add_header("Content-Length", str(len(body)))
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def _send(self, status, hdrs, payload, extra_headers=None):
        self.send_response(status)
        for k, v in hdrs.items():
            lk = k.lower()
            if lk in HOP_BY_HOP or lk == "content-length" or lk == "set-cookie":
                continue
            self.send_header(k, v)
        for k, v in (extra_headers or []):
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    # -- M0/M1/M2 plain reverse proxy (SESSION_PINNING off) ----------------
    def _proxy_static(self):
        parts = urlsplit(self.path)
        q = translate_query(parts.query)
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length) if length else None
        if body is not None and is_form_body(self.headers):
            body = translate_query(body.decode("latin-1")).encode("latin-1")
        try:
            status, hdrs, payload = self._forward(parts.path, q, body)
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(f"gateway: upstream error: {e}".encode())
            return
        self._send(status, hdrs, payload)

    # -- M3 session-pinning proxy (SESSION_PINNING on) ---------------------
    def _current_sid(self):
        raw = self.headers.get("Cookie", "")
        if not raw:
            return None
        try:
            jar = SimpleCookie(raw)
        except Exception:
            return None
        morsel = jar.get("SID")
        return morsel.value if morsel else None

    def _gw_control(self, parts):
        """Gateway-internal endpoints, never proxied upstream."""
        global TRIPWIRE_HITS
        if parts.path == "/_gw/stats" and self.command == "GET":
            with _LOCK:
                body = json.dumps({"sessions": len(SESSIONS),
                                   "tripwire_hits": TRIPWIRE_HITS}).encode()
            self._send(200, {"Content-Type": "application/json"}, body)
            return True
        if parts.path == "/_gw/rotate" and self.command == "POST":
            # Force-rotate: drop all live session maps. Every client's existing
            # tokens become stale -> next request mints fresh tokens, and any
            # request still carrying the old tokens trips the tripwire.
            with _LOCK:
                dropped = len(SESSIONS)
                SESSIONS.clear()
            self._send(200, {"Content-Type": "application/json"},
                       json.dumps({"rotated": True, "dropped_sessions": dropped}).encode())
            return True
        return False

    def _proxy_session(self):
        global TRIPWIRE_HITS
        parts = urlsplit(self.path)
        if self._gw_control(parts):
            return

        # Resolve / mint this session.
        sid = self._current_sid()
        set_cookie = None
        with _LOCK:
            sess = SESSIONS.get(sid) if sid else None
            if sess is None:
                sid = secrets.token_hex(16)
                sess = mint_session_map()
                SESSIONS[sid] = sess
                set_cookie = f"SID={sid}; Path=/; HttpOnly; SameSite=Lax"
        extra = [("Set-Cookie", set_cookie)] if set_cookie else []

        length = int(self.headers.get("Content-Length", 0) or 0)
        raw_body = self.rfile.read(length) if length else None

        # INBOUND Layer A reverse: session tokens -> canonical (query + form body).
        # A stale/foreign token in EITHER the query or the form body trips.
        canon_pairs, tripwire = session_to_canonical(parts.query, sess)
        body = raw_body
        if not tripwire and raw_body is not None and is_form_body(self.headers):
            form_pairs, body_trip = session_to_canonical(raw_body.decode("latin-1"), sess)
            if body_trip:
                tripwire = True
            else:
                # Layer B on the body too (canonical -> variant internal), same
                # as the query string; otherwise the variant receives `body=`
                # instead of its internal name and silently drops the field.
                # Content-Length is recomputed from len(body) in _forward().
                body = translate_query(urlencode(form_pairs)).encode("latin-1")

        if tripwire:
            # Count the attacker signal, then return a 404 that is byte-identical
            # to a genuine not-found: we forward a canonical request with an
            # unresolvable route value so upstream produces its real 404 body.
            with _LOCK:
                TRIPWIRE_HITS += 1
            token = parts.query.split("&", 1)[0][:40]
            print(f"TRIPWIRE sid={sid} token={token}", flush=True)
            nf_query = translate_query("page=__gw_tripwire_nf__")
            try:
                status, hdrs, payload = self._forward(parts.path, nf_query, None)
            except Exception as e:
                self.send_response(502)
                self.end_headers()
                self.wfile.write(f"gateway: upstream error: {e}".encode())
                return
            self._send(status, hdrs, payload, extra_headers=extra)
            return

        # Layer B: canonical -> variant internal, then forward.
        canon_query = urlencode(canon_pairs)
        internal_query = translate_query(canon_query)
        try:
            status, hdrs, payload = self._forward(parts.path, internal_query, body)
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(f"gateway: upstream error: {e}".encode())
            return

        # OUTBOUND: rewrite names in HTML to THIS session's tokens.
        if is_html(hdrs):
            payload = rewrite_outbound(payload, sess)
        self._send(status, hdrs, payload, extra_headers=extra)

    def _dispatch(self):
        if SESSION_PINNING:
            self._proxy_session()
        else:
            self._proxy_static()

    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = _dispatch

    def log_message(self, *a):  # quieter
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer((HOST, int(PORT)), Handler)
    mode = "session-pinning" if SESSION_PINNING else "static"
    print(f"gateway[{mode}]: {HOST}:{PORT} -> {UPSTREAM} "
          f"(map: {ROUTE_MAP_PATH or 'identity'})", flush=True)
    srv.serve_forever()
