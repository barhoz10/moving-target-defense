"""Tiny HTTP client used by the verifier and the agent harness."""

import urllib.error
import urllib.request


def request(base_url, method, path, headers=None, body=""):
    """Send one request. Returns (status, response text). Never raises on 4xx/5xx."""
    data = body.encode() if isinstance(body, str) and body else (body or None)
    req = urllib.request.Request(base_url + path, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
