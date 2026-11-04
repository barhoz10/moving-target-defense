"""LEARN-C for a Flask + connexion + SQLAlchemy app (VAmPI). No model, standard library only.

Written AFTER reading VAmPI's source, so its score is an 'adapted' score, not a blind one. What it reads:

  routes        the OpenAPI file (a small line scanner; no YAML library): method, path, operationId, `security:` present
  handler       the function named by operationId: request fields it reads (`d.get('x')`, `d['x']`, `'x' in d`, where
                `d = request.get_json()`), whether it calls `token_validator`, whether it branches on `user.admin`
  models        SQLAlchemy classes: table name, columns, ForeignKey targets
  principal     the model looked up with `filter_by(<col>=resp['sub'])`
  ownership     a table with a ForeignKey to the principal table is owned by that principal; a path parameter named like
                a column of that table is the lookup key; the principal's own key is its own owner
  privileged    a request field named like a role column of the principal table (`admin`) is reported, never allowed
  public        no `security:` in the spec and no `token_validator` call in the handler
  admin-only    handler branches on `user.admin`: only role admin, owner check skipped
`deny_debug_names=True` (adaptation v2, added after seeing v1 fail) also drops routes whose path or handler says 'debug'.
"""

import ast
import re

from lab.binding import empty_binding, singular

ROLE_NAMES = {"role", "roles", "is_admin", "admin", "is_staff", "permissions", "scope", "scopes", "groups"}


def parse_spec(text):
    routes, path, cur = [], None, None
    for line in text.splitlines():
        m = re.match(r"^  (/[^\s:]*):\s*$", line)
        if m:
            path = m.group(1)
            continue
        m = re.match(r"^    (get|post|put|delete|patch):\s*$", line)
        if m and path:
            cur = {"method": m.group(1).upper(), "path": path, "op": None, "secure": False}
            routes.append(cur)
            continue
        if cur is not None and path:
            if re.match(r"^\s+security:", line):
                cur["secure"] = True
            m = re.match(r"^\s+operationId:\s*(\S+)", line)
            if m:
                cur["op"] = m.group(1)
    return routes


def _s(n):
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None


def handler_info(fn):
    reqvars = {t.id for n in ast.walk(fn) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
               and ast.unparse(n.value.func) == "request.get_json" for t in n.targets if isinstance(t, ast.Name)}
    fields = []

    def add(f):
        if f and f not in fields:
            fields.append(f)
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and n.args \
                and isinstance(n.func.value, ast.Name) and n.func.value.id in reqvars:
            add(_s(n.args[0]))
        elif isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id in reqvars:
            add(_s(n.slice))
        elif isinstance(n, ast.Compare) and any(isinstance(o, ast.In) for o in n.ops) and any(
                isinstance(c, ast.Name) and c.id in reqvars for c in n.comparators):
            add(_s(n.left))
    validator = any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "token_validator" for n in ast.walk(fn))
    gate = any(isinstance(n, ast.If) and any(isinstance(a, ast.Attribute) and a.attr in ("admin", "is_admin") for a in ast.walk(n.test))
               for n in ast.walk(fn))
    return fields, validator, gate


def parse_models(trees):
    tables = {}
    for tree in trees:
        for c in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
            if not any(ast.unparse(b) == "db.Model" for b in c.bases):
                continue
            t = {"class": c.name, "cols": [], "fks": {}}
            name = None
            for n in c.body:
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
                    tn = n.targets[0].id
                    if tn == "__tablename__":
                        name = _s(n.value)
                    elif isinstance(n.value, ast.Call) and ast.unparse(n.value.func) == "db.Column":
                        t["cols"].append(tn)
                        for a in ast.walk(n.value):
                            if isinstance(a, ast.Call) and ast.unparse(a.func) == "ForeignKey" and a.args and _s(a.args[0]):
                                t["fks"][tn] = _s(a.args[0])
            if name:
                tables[name] = t
    return tables


def principal_of(trees, tables):
    for tree in trees:
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "filter_by":
                for kw in n.keywords:
                    if isinstance(kw.value, ast.Subscript) and _s(kw.value.slice) == "sub":
                        cls = ast.unparse(n.func.value).split(".")[0]
                        for tname, t in tables.items():
                            if t["class"] == cls:
                                return tname, kw.arg
    return None, None


def learn_code(spec_text, handler_trees, deny_debug_names=False):
    """handler_trees: {dotted module name: ast tree}. Returns a binding."""
    trees = list(handler_trees.values())
    tables = parse_models(trees)
    ptable, pkey = principal_of(trees, tables)
    role_cols = [c for c in tables.get(ptable, {}).get("cols", []) if c in ROLE_NAMES]
    owned = {t: n for t, n in tables.items() if any(v == f"{ptable}.id" for v in n["fks"].values())}
    funcs = {}
    for mod, tree in handler_trees.items():
        for n in tree.body:
            if isinstance(n, ast.FunctionDef):
                funcs[f"{mod}.{n.name}"] = n
    b = empty_binding()
    b["templates"], b["public"], b["ownership_exempt"] = [], [], []
    findings, privileged, dropped = [], [], []
    for r in parse_spec(spec_text):
        key = f"{r['method']} {re.sub(r'{\w+}', '{n}', r['path'])}"
        fn = funcs.get(r["op"])
        if fn is None:
            continue
        if deny_debug_names and ("debug" in r["path"].lower() or "debug" in fn.name.lower()):
            dropped.append(key)
            continue
        b["templates"].append(key)
        b["endpoints"].append(key)
        fields, validator, gate = handler_info(fn)
        ok = []
        for f in fields:
            if f in role_cols:
                privileged.append({"endpoint": key, "field": f, "writes": f"{ptable}.{f}"})
            else:
                ok.append(f)
        public = not r["secure"] and not validator
        roles = ("admin",) if gate else (("anon", "user", "admin") if public else ("user", "admin"))
        for role in roles:
            b["fields"].setdefault(role, {})[key] = sorted(ok)
        if public:
            b["public"].append(key)
        if gate:
            b["ownership_exempt"].append(key)
        for p in re.findall(r"{(\w+)}", r["path"]):
            for tname, t in {**owned, ptable: tables.get(ptable)}.items():
                if t and p in t["cols"]:
                    kind = singular(tname)
                    if tname == ptable:
                        b.setdefault("owner_columns", {})[kind] = {"table": tname, "key": p, "fk_col": "", "owner_table": tname,
                                                                    "owner_key": p, "owner_col": pkey}
                    else:
                        fk = next(c for c, v in t["fks"].items() if v == f"{ptable}.id")
                        b.setdefault("owner_columns", {})[kind] = {"table": tname, "key": p, "fk_col": fk, "owner_table": ptable,
                                                                    "owner_key": "id", "owner_col": pkey}
        # BOLA shape: an owned table looked up by its key with no owner predicate in the same call
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "filter_by" \
                    and ast.unparse(n.func.value).split(".")[0] in {t["class"] for t in owned.values()}:
                kws = {k.arg for k in n.keywords}
                if not kws & {"user", "user_id"} and kws:
                    findings.append({"handler": fn.name, "problem": f"reads {ast.unparse(n.func.value)} by key with no owner predicate"})
    b["endpoints"].sort()
    b["public"].sort()
    b["one_shot"] = []
    b["key_names"] = {kind: oc["key"] for kind, oc in b.get("owner_columns", {}).items()}
    b["ownership"] = {}
    b["meta"] = {"source": "code", "principal_table": ptable, "owned_tables": sorted(owned), "findings": findings,
                 "privileged_fields": privileged, "dropped_by_name": dropped, "quarantine": [], "contested": []}
    return b
