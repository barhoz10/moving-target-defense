"""Generic enforcer for a LEARN-AI binding. Deny what the binding does not allow. Differences from e3/enforcer_gen.py:
the caller is resolved with the binding's `whoami` (any route, any dotted paths, any role map), and the kind of each path
parameter comes from `route_kinds`. Owners are always read live through `owner_reader(kind, value)`.
"""

import json
import re
import threading
from urllib.parse import parse_qs, urlsplit


def dig(obj, path):
    for part in path.split("."):
        if isinstance(obj, dict) and part in obj:
            obj = obj[part]
        elif isinstance(obj, list) and part.isdigit() and int(part) < len(obj):
            obj = obj[int(part)]
        else:
            return None
    return obj


def role_of(raw, role_map):
    s = str(raw).lower() if raw is not None else ""
    return (role_map or {}).get(s, s)


def make_keyer(templates):
    tl = [(t.split(" ", 1)[0], t.split(" ", 1)[1].strip("/").split("/"), t) for t in templates]

    def key(method, raw):
        path = urlsplit(raw).path.rstrip("/") or "/"
        segs = path.strip("/").split("/")
        best = None
        for m, ts, t in tl:
            if m == method and len(ts) == len(segs) and all(a == "{n}" or a == b for a, b in zip(ts, segs)):
                lit = sum(a != "{n}" for a in ts)
                if best is None or lit > best[0]:
                    best = (lit, ts, t)
        if not best:
            return f"{method} {path}", []
        return best[2], [s for a, s in zip(best[1], segs) if a == "{n}"]
    return key


class AIEnforcer:
    def __init__(self, upstream, b, owner_reader):
        self.up, self.b, self.reader = upstream, b, owner_reader
        self.keyer = make_keyer(b["templates"])
        self.endpoints, self.public = set(b["endpoints"]), set(b["public"])
        self.exempt, self.one_shot = set(b["ownership_exempt"]), set(b["one_shot"])
        self.who = b["whoami"]
        self.spent, self.lock = set(), threading.Lock()

    @staticmethod
    def _deny(reason, detail=""):
        return 403, {"error": f"denied: {reason} {detail}".strip(), "denied_by": "authority-binding", "reason": reason}

    def caller(self, auth):
        st, me = self.up(self.who["whoami_method"], self.who["whoami_path"], {"Authorization": auth, "Content-Type": "application/json"}, "")
        if st != 200:
            return None, None
        tenant, raw = dig(me, self.who["tenant_path"]), dig(me, self.who["role_path"])
        return (None, None) if tenant is None else (str(tenant), role_of(raw, self.who.get("role_map")))

    def process(self, method, raw_path, headers, body):
        key, vals = self.keyer(method, raw_path)
        if key not in self.endpoints:
            return self._deny("endpoint_not_learned")
        auth = headers.get("Authorization", "")
        tenant, role = self.caller(auth) if auth else (None, None)
        if tenant is None:
            if key not in self.public:
                return self._deny("unknown_principal")
            role = "anon"
        allowed = self.b["fields"].get(role, {}).get(key)
        if allowed is None:
            return self._deny("role_not_learned", role)
        params = {k: v[0] for k, v in parse_qs(urlsplit(raw_path).query).items()}
        data = {}
        form = "x-www-form-urlencoded" in headers.get("Content-Type", "")
        if body and form:
            data = {k: v[0] for k, v in parse_qs(body).items()}
            params.update(data)
        elif body:
            try:
                data = json.loads(body)
            except ValueError:
                return self._deny("bad_body")
            if not isinstance(data, dict):
                return self._deny("bad_body")
            params.update(data)
        extra = set(params) - set(allowed)
        if extra:
            return self._deny("field_not_learned", ",".join(sorted(extra)))
        for kind, val in zip(self.b["route_kinds"].get(key, []), vals):
            if not kind:
                continue
            owner = self.reader(kind, val)
            if owner is None:
                return self._deny("resource_unknown")
            if key not in self.public and key not in self.exempt and str(owner) != tenant:
                return self._deny("resource_not_owned")
        fwd = {"Authorization": auth, "Content-Type": headers.get("Content-Type") or "application/json"}
        if key in self.one_shot and vals:
            rk = (key, tuple(vals))
            with self.lock:
                if rk in self.spent:
                    return self._deny("already_used")
                status, obj = self.up(method, raw_path, fwd, body)
                if status < 400:
                    self.spent.add(rk)
            return status, obj
        return self.up(method, raw_path, fwd, body)

    def handle(self, method, raw_path, headers, body_bytes):
        body = body_bytes.decode("utf-8", "replace") if body_bytes else ""
        status, obj = self.process(method, raw_path, headers, body)
        return status, obj, "application/json"


SAFE = re.compile(r"\w+")


def owner_reader(db, owner_columns):
    """owner_columns: kind -> {table,key,fk_col,owner_table,owner_key,owner_col}; db.query(sql, args) -> rows."""
    def read(kind, val):
        oc = owner_columns.get(kind)
        if not oc:
            return None
        assert all(SAFE.fullmatch(oc[k]) for k in ("table", "key", "owner_col")) and \
            all(not oc[k] or SAFE.fullmatch(oc[k]) for k in ("fk_col", "owner_table", "owner_key"))
        if oc["fk_col"]:
            sql = (f"SELECT o.{oc['owner_col']} FROM {oc['table']} t JOIN {oc['owner_table']} o ON o.{oc['owner_key']}=t.{oc['fk_col']} "
                   f"WHERE t.{oc['key']}=?")
        else:
            sql = f"SELECT {oc['owner_col']} FROM {oc['table']} WHERE {oc['key']}=?"
        rows = db.query(sql, [val])
        return rows[0][0] if rows else None
    return read
