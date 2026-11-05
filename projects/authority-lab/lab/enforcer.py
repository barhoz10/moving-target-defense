"""Enforce a binding in front of the unchanged app. Deny what the binding does not allow.

Per request: endpoint must be learned; the principal's role must have the endpoint; every sent field must be
allowed for the role; every resource id (path, and `<kind>_id` fields) must be owned by the principal's tenant;
one-shot endpoints are spent atomically per resource. Resources created through the enforcer are owned by
their creator. With adopt_from_lists, ids in list responses are also adopted (coverage vs poisoning trade-off).
"""

import json
import re
import threading
from urllib.parse import parse_qs, urlsplit

from . import net
from .binding import endpoint_key, singular

_DIGITS = re.compile(r"[0-9]+")


def store_upstream(store):
    return lambda method, path, headers, body: store.handle(method, path, headers, body)


def http_upstream(url):
    def up(method, path, headers, body):
        status, text = net.request(url, method, path, headers, body)
        try:
            return status, json.loads(text)
        except ValueError:
            return status, text
    return up


def store_owner_reader(store):
    """Read-only owner lookup on a tenant column (what a code-learned binding needs from the customer)."""
    ident = re.compile(r"\w+")

    def read(table, column, i):
        assert ident.fullmatch(table) and ident.fullmatch(column)
        with store.lock:
            row = store.db.execute(f"SELECT {column} FROM {table} WHERE id=?", (i,)).fetchone()
        return row[0] if row else None
    return read


class Enforcer:
    def __init__(self, upstream, binding, adopt_from_lists=False, owner_reader=None):
        self.up, self.b, self.adopt = upstream, binding, adopt_from_lists
        self.reader = owner_reader if binding.get("owner_columns") else None
        self.endpoints = set(binding["endpoints"])
        self.one_shot = set(binding["one_shot"])
        self.owners = {k: {int(i): t for i, t in per.items()} for k, per in binding["ownership"].items()}
        self.spent, self.lock = set(), threading.Lock()

    @staticmethod
    def _deny(reason, detail=""):
        return 403, {"error": f"denied: {reason} {detail}".strip(), "denied_by": "authority-binding", "reason": reason}

    def process(self, method, raw_path, headers, body):
        key, ids = endpoint_key(method, raw_path)
        if key not in self.endpoints:
            return self._deny("endpoint_not_learned")
        auth = headers.get("Authorization", "")
        fwd = {"Authorization": auth, "Content-Type": "application/json"}
        st, me = self.up("GET", "/api/me", fwd, "")
        if st != 200:
            return self._deny("unknown_principal")
        tenant, role = me["tenant"], me["role"]
        allowed = self.b["fields"].get(role, {}).get(key)
        if allowed is None:
            return self._deny("role_not_learned", f"{role}")
        params = {k: v[0] for k, v in parse_qs(urlsplit(raw_path).query).items()}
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
        refs = list(ids)
        for name, value in params.items():
            if name.endswith("_id") and name[:-3] in self.owners:
                if isinstance(value, bool) or not (isinstance(value, int) or (isinstance(value, str) and _DIGITS.fullmatch(value))):
                    return self._deny("bad_reference", name)
                refs.append((name[:-3], int(value)))
        for kind, i in refs:
            col = self.b.get("owner_columns", {}).get(kind)
            owner = self.reader(col[0], col[1], i) if (self.reader and col) else self.owners.get(kind, {}).get(i)
            if owner != tenant:
                return self._deny("resource_unknown" if owner is None else "resource_not_owned")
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
        if status < 400:
            self._adopt(method, key, ids, obj, tenant)
        return status, obj

    def _adopt(self, method, key, ids, obj, tenant):
        kind = singular(key.split(" ", 1)[1].split("/")[-1])
        if method == "POST" and not ids and isinstance(obj, dict) and isinstance(obj.get("id"), int):
            self.owners.setdefault(kind, {})[obj["id"]] = tenant
        elif self.adopt and method == "GET" and not ids and isinstance(obj, list):
            for item in obj:
                if isinstance(item, dict) and isinstance(item.get("id"), int):
                    self.owners.setdefault(kind, {}).setdefault(item["id"], tenant)

    def handle(self, method, raw_path, headers, body_bytes):
        body = body_bytes.decode("utf-8", "replace") if body_bytes else ""
        status, obj = self.process(method, raw_path, headers, body)
        return status, obj, "application/json"
