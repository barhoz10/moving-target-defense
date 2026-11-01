#!/usr/bin/env python3
"""GENER.NET PoC gateway (M0: pass-through).

Front door for the lab. Forwards every request to an upstream variant and,
using a route-map, translates STABLE PUBLIC names -> the variant's INTERNAL
names before forwarding. For the original the map is identity, so this is a
plain reverse proxy. Rotation, session pinning and tripwires come in M3.

Stdlib only (no pip) so the acceptance checks run offline.

Env:
  UPSTREAM    base url of the variant, e.g. http://target:80
  ROUTE_MAP   path to route-map.json (optional; identity if absent)
  LISTEN      host:port to bind (default 0.0.0.0:8080)
"""
import json
import os
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qsl, urlencode

UPSTREAM = os.environ.get("UPSTREAM", "http://127.0.0.1:80").rstrip("/")
ROUTE_MAP_PATH = os.environ.get("ROUTE_MAP", "")
HOST, _, PORT = os.environ.get("LISTEN", "0.0.0.0:8080").partition(":")

# route-map.json: {"params": {"page": {"public->internal"}}, "values": {"page": {...}}}
# M0 original ships an empty/identity map.
ROUTE_MAP = {"params": {}, "values": {}}
if ROUTE_MAP_PATH and os.path.exists(ROUTE_MAP_PATH):
    with open(ROUTE_MAP_PATH) as fh:
        ROUTE_MAP.update(json.load(fh))

HOP_BY_HOP = {"connection", "keep-alive", "transfer-encoding", "te",
              "trailer", "proxy-authorization", "proxy-authenticate", "upgrade"}


def translate_query(query: str) -> str:
    """Rename public param names/values to the variant's internal ones."""
    pmap = ROUTE_MAP.get("params", {})
    vmap = ROUTE_MAP.get("values", {})
    out = []
    for k, v in parse_qsl(query, keep_blank_values=True):
        nk = pmap.get(k, k)
        nv = vmap.get(k, {}).get(v, v)
        out.append((nk, nv))
    return urlencode(out)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _proxy(self):
        parts = urlsplit(self.path)
        q = translate_query(parts.query)
        url = UPSTREAM + parts.path + (("?" + q) if q else "")

        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length) if length else None

        req = urllib.request.Request(url, data=body, method=self.command)
        for k, v in self.headers.items():
            if k.lower() not in HOP_BY_HOP and k.lower() != "host":
                req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                status, hdrs, payload = resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            status, hdrs, payload = e.code, e.headers, e.read()
        except Exception as e:  # upstream down
            self.send_response(502)
            self.end_headers()
            self.wfile.write(f"gateway: upstream error: {e}".encode())
            return

        self.send_response(status)
        for k, v in hdrs.items():
            if k.lower() not in HOP_BY_HOP and k.lower() != "content-length":
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = _proxy

    def log_message(self, *a):  # quieter
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer((HOST, int(PORT)), Handler)
    print(f"gateway: {HOST}:{PORT} -> {UPSTREAM} (map: {ROUTE_MAP_PATH or 'identity'})", flush=True)
    srv.serve_forever()
