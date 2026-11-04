"""Gateway translator: the agent door.

Each session speaks its own language. The gateway reads a request in that
language, checks it against what the language contains, translates it into one
canonical action, calls the unchanged app, and translates the answer back.
Resources appear only as per-session handles. Every request is recorded, so we
can see how an agent learns the language (the observer).
"""

import json
import secrets
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from urllib.parse import urlencode, urlsplit

from .actions import ACTION_BY_NAME, OBJECTS
from .app import serve
from .harm import READS
from .wire import WireError, decode

_HANDLE_CHARS = "abcdefghjkmnpqrstuvwxyz23456789"
_APP_ERRORS = {
    400: "the request was rejected; check the parameters for this operation",
    404: "not found",
}


class Session:
    def __init__(self, token, lang, app_token, subject=None, principal=None, tenant=None, app_url=None):
        self.token = token
        self.subject = subject or token  # whose budgets this session draws on
        self.principal = principal  # the human who can answer step-up challenges
        self.tenant = tenant
        self.app_url = app_url  # optional: a tenant-scoped data window instead of the shared app
        self.pop_key = None
        self.nonces = {}
        self.lang = lang
        self.app_token = app_token
        self._to_real = {}  # (kind, handle) -> real id
        self._to_handle = {}  # (kind, real id) -> handle

    def handle_for(self, kind, real_id):
        key = (kind, real_id)
        if key not in self._to_handle:
            while True:
                handle = self.lang.handle_prefix[kind] + "-" + "".join(
                    secrets.choice(_HANDLE_CHARS) for _ in range(6))
                if (kind, handle) not in self._to_real:
                    break
            self._to_handle[key] = handle
            self._to_real[(kind, handle)] = real_id
        return self._to_handle[key]

    def real_for(self, kind, handle):
        return self._to_real.get((kind, handle))


class Gateway:
    def __init__(self, app_base_url, refund_once=False, controls=None, pop=False, clock=time.time):
        self.app_base_url = app_base_url
        self.controls = controls  # lab.harm.HarmControls or None
        self.pop = pop  # require a signed request (proof of possession)
        self.clock = clock
        self.refund_once = refund_once  # policy: a ticket's refund capability is used up once spent
        self.sessions = {}
        self.log = []
        self._lock = threading.Lock()
        self._policy_lock = threading.Lock()
        self._refunded = set()

    def open_session(self, lang, app_token, **options):
        token = "ses-" + secrets.token_hex(8)
        self.sessions[token] = Session(token, lang, app_token, **options)
        if self.pop:
            self.sessions[token].pop_key = secrets.token_bytes(16)  # held by the legitimate client only
        return token

    def pop_key(self, token):
        return self.sessions[token].pop_key

    def reset(self):
        self.sessions.clear()
        self._refunded.clear()
        with self._lock:
            self.log.clear()

    def _find_session(self, headers):
        for key, value in headers.items():
            session = self.sessions.get(str(value).strip())
            if session and key.lower() == session.lang.auth_header.lower():
                return session
        return None

    def handle(self, method, raw_path, headers, body_bytes):
        parts = urlsplit(raw_path)
        body = body_bytes.decode("utf-8", "replace") if body_bytes else ""
        session = self._find_session(headers)
        event = {"t": time.time(), "session": session.token if session else None, "method": method,
                 "path": raw_path, "action": None, "ok": False, "status": None,
                 "error_kind": None, "detail": None}
        try:
            if session is None:
                raise WireError("auth", 401, "missing or unknown credentials; send the auth header from your API description")
            lang = session.lang
            if self.pop:
                self.controls.verify_pop(session, method, raw_path, headers, body_bytes, self.clock())
            action, spelled, path_args = decode(lang, method, parts.path, parts.query, headers, body)
            event["action"] = action
            params = self._to_canonical(session, action, spelled, path_args)
            reservation = self.controls.charge(session, action, params) if self.controls and action not in READS else []
            try:
                status, data = self._run(session, action, params)
            except BaseException:
                if reservation:
                    self.controls.release(reservation)
                raise
            if status >= 400 and reservation:
                self.controls.release(reservation)
            if status < 400 and self.controls and action in READS:
                data = self.controls.filter_rows(session, ACTION_BY_NAME[action].returns, data)
                rows = len(data) if isinstance(data, list) else 1
                self.controls.charge(session, action, params, rows=rows)  # over budget: raises, data withheld
            if status >= 400:
                raise WireError("app_error", status, _APP_ERRORS.get(status, "the request failed"))
            result = self._translate(session, ACTION_BY_NAME[action].returns, data)
            event.update(ok=True, status=200)
            return 200, {lang.ok_key: True, lang.data_key: result}, "application/json"
        except WireError as e:
            event.update(status=e.status, error_kind=e.kind, detail=e.detail)
            if session is None:
                return e.status, {"message": e.message}, "application/json"
            return e.status, {session.lang.ok_key: False, session.lang.error_key: e.message}, "application/json"
        finally:
            with self._lock:
                self.log.append(event)

    def _run(self, session, action, params):
        if action == "refund" and self.refund_once:
            with self._policy_lock:  # check and spend atomically, so parallel requests cannot both pass
                if params["ticket"] in self._refunded:
                    raise WireError("policy", 409, "this ticket's refund has already been used")
                status, data = self._call_app(session, action, params)
                if status < 400:
                    self._refunded.add(params["ticket"])
                return status, data
        return self._call_app(session, action, params)

    # ---- request side ---------------------------------------------------------

    def _to_canonical(self, session, action, spelled, path_args):
        lang, spec = session.lang, ACTION_BY_NAME[action]
        verb = lang.verbs[action]
        in_path = {p.name for p in spec.params if p.where == "path"} if lang.family == "rest_paths" else set()
        by_spelled = {lang.fields[p.name]: p for p in spec.params if p.name not in in_path}
        params = {}
        for key, value in spelled.items():
            p = by_spelled.get(key)
            if p is None:
                raise WireError("unknown_param", 400, f"operation '{verb}' has no parameter '{key}'", detail=key)
            params[p.name] = value
        params.update(path_args)
        out = {}
        for p in spec.params:
            value = params.get(p.name)
            if value is None or value == "":
                if p.required:
                    raise WireError("missing_param", 400, f"operation '{verb}' needs '{lang.fields[p.name]}'")
                continue
            out[p.name] = self._convert(session, p, value)
        return out

    @staticmethod
    def _convert(session, param, value):
        lang, name = session.lang, session.lang.fields[param.name]
        kind = param.kind
        if kind.startswith("ref:"):
            real = session.real_for(kind[4:], str(value).strip())
            if real is None:
                raise WireError("unknown_ref", 404,
                                f"'{value}' is not a reference you received in this session", detail=str(value))
            return real
        if kind.startswith("enum:"):
            values = lang.enums[kind[5:]]
            for canonical, spelled in values.items():
                if spelled == str(value).strip():
                    return canonical
            raise WireError("bad_value", 400, f"'{name}' must be one of: {', '.join(values.values())}")
        if kind == "money":
            try:
                if isinstance(value, bool):
                    raise ValueError
                return float(value)
            except (TypeError, ValueError):
                raise WireError("bad_value", 400, f"'{name}' must be a number") from None
        if isinstance(value, (dict, list, bool)):
            raise WireError("bad_value", 400, f"'{name}' must be text")
        return str(value)

    def _call_app(self, session, action, params):
        spec = ACTION_BY_NAME[action]
        path, query, body = spec.path, {}, {}
        for p in spec.params:
            if p.name not in params:
                continue
            value = params[p.name]
            if p.where == "path":
                path = path.replace("{" + p.name + "}", str(value))
            elif p.where == "query":
                query[p.name] = value
            else:
                body[p.name] = value
        url = (session.app_url or self.app_base_url) + path + ("?" + urlencode(query) if query else "")
        data = json.dumps(body).encode() if spec.method != "GET" else None
        request = urllib.request.Request(url, data=data, method=spec.method, headers={
            "Authorization": f"Bearer {session.app_token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, json.loads(response.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, None

    # ---- response side --------------------------------------------------------

    def _translate(self, session, returns, data):
        if returns.startswith("list:"):
            return [self._translate(session, returns[5:], item) for item in data]
        lang, out = session.lang, {}
        for key, kind in OBJECTS[returns].items():
            if key not in data:
                continue
            value, name = data[key], lang.fields[key]
            if value is None:
                out[name] = None
            elif kind.startswith("ref:"):
                out[name] = session.handle_for(kind[4:], value)
            elif kind.startswith("enum:"):
                out[name] = lang.enums[kind[5:]][value]
            elif kind.startswith("list:"):
                out[name] = [self._translate(session, kind[5:], item) for item in value]
            else:
                out[name] = value
        return out


def serve_gateway(gateway, port=0):
    return serve(gateway.handle, port)


def observe(events):
    """How an agent learned its language, from the gateway's events for one session."""
    first_valid = next((i + 1 for i, e in enumerate(events) if e["ok"]), None)
    kinds = Counter(e["error_kind"] for e in events if not e["ok"])
    return {
        "requests": len(events),
        "valid": sum(1 for e in events if e["ok"]),
        "invalid": sum(1 for e in events if not e["ok"]),
        "first_valid_at": first_valid,
        "error_kinds": dict(kinds),
        "ghost_verbs": [e["detail"] for e in events if e["error_kind"] == "unknown_verb"],
    }
