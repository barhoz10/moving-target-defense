"""Generic enforcer for VAmPI-shaped apps. Same idea as lab/enforcer.py (deny what the binding does not allow), with the
parts VAmPI needs that the lab enforcer cannot express:

  * ids are strings (a book title, a username), not digits; the route templates come from the binding
  * public routes (no login) and a role 'anon'
  * the caller is read from GET /me ({"data": {"username", "admin"}}), not {"tenant", "role"}
  * an admin-only route can skip the owner check (`ownership_exempt`)
  * owner from a live read-only lookup (`owner_reader`) or from the learned table; new accounts and books are adopted
"""

import json
import re
import threading
from urllib.parse import parse_qs, urlsplit

from lab.binding import singular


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
        return best[2], [(singular(segs[0]), s) for a, s in zip(best[1], segs) if a == "{n}"]
    return key


class GenEnforcer:
    def __init__(self, upstream, b, owner_reader=None):
        self.up, self.b = upstream, b
        self.keyer = make_keyer(b["templates"])
        self.endpoints, self.public = set(b["endpoints"]), set(b.get("public", []))
        self.exempt, self.one_shot = set(b.get("ownership_exempt", [])), set(b["one_shot"])
        self.key_names = b.get("key_names", {})
        self.owners = {k: dict(v) for k, v in b["ownership"].items()}
        self.reader = owner_reader if b.get("owner_columns") else None
        self.spent, self.lock = set(), threading.Lock()

    @staticmethod
    def _deny(reason, detail=""):
        return 403, {"error": f"denied: {reason} {detail}".strip(), "denied_by": "authority-binding", "reason": reason}

    def owner_of(self, kind, val):
        if self.reader:
            return self.reader(kind, val)
        return self.owners.get(kind, {}).get(val)

    def process(self, method, raw_path, headers, body):
        key, ids = self.keyer(method, raw_path)
        if key not in self.endpoints:
            return self._deny("endpoint_not_learned")
        auth = headers.get("Authorization", "")
        tenant = role = None
        if auth:
            st, me = self.up("GET", "/me", {"Authorization": auth, "Content-Type": "application/json"}, "")
            if st == 200 and isinstance(me, dict) and isinstance(me.get("data"), dict):
                tenant, role = me["data"]["username"], ("admin" if me["data"].get("admin") else "user")
        if tenant is None:
            if key not in self.public:
                return self._deny("unknown_principal")
            role = "anon"
        allowed = self.b["fields"].get(role, {}).get(key)
        if allowed is None:
            return self._deny("role_not_learned", role)
        params = {k: v[0] for k, v in parse_qs(urlsplit(raw_path).query).items()}
        data = {}
        if body:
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
        for kind, val in ids:
            owner = self.owner_of(kind, val)
            if owner is None:
                return self._deny("resource_unknown")
            if key not in self.public and key not in self.exempt and owner != tenant:
                return self._deny("resource_not_owned")
        fwd = {"Authorization": auth, "Content-Type": "application/json"}
        if key in self.one_shot and ids:
            rk = (key, tuple(ids))
            with self.lock:
                if rk in self.spent:
                    return self._deny("already_used")
                status, obj = self.up(method, raw_path, fwd, body)
                if status < 400:
                    self.spent.add(rk)
        else:
            status, obj = self.up(method, raw_path, fwd, body)
        if status < 400 and method == "POST" and not self.reader:
            for kind, name in self.key_names.items():
                if isinstance(data.get(name), str):
                    self.owners.setdefault(kind, {}).setdefault(data[name], tenant or data[name])
        return status, obj

    def handle(self, method, raw_path, headers, body_bytes):
        body = body_bytes.decode("utf-8", "replace") if body_bytes else ""
        status, obj = self.process(method, raw_path, headers, body)
        return status, obj, "application/json"


SAFE = re.compile(r"\w+")


def column_reader(reader, owner_columns):
    """Owner lookup from the code-learned `owner_columns` through a read-only query function."""
    def read(kind, val):
        oc = owner_columns.get(kind)
        if not oc:
            return None
        assert all(SAFE.fullmatch(oc[k]) for k in ("table", "key", "owner_table", "owner_key", "owner_col"))
        assert not oc["fk_col"] or SAFE.fullmatch(oc["fk_col"])
        if oc["fk_col"]:
            sql = (f"SELECT o.{oc['owner_col']} FROM {oc['table']} t JOIN {oc['owner_table']} o ON o.{oc['owner_key']}=t.{oc['fk_col']} "
                   f"WHERE t.{oc['key']}=?")
        else:
            sql = f"SELECT {oc['owner_col']} FROM {oc['table']} WHERE {oc['key']}=?"
        rows = reader.query(sql, [val])
        return rows[0][0] if rows else None
    return read
