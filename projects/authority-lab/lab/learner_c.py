"""LEARN-C: learn the authority binding from the app's source code and schema. No model, standard library only.

Everything is read with `ast` (plus a regex over the SCHEMA string and the SQL strings found in the code):

  endpoints     the route table (lab/actions.py) is the list of endpoints that exist. A path that a handler
                compares by hand (the debug path in vuln.py) is NOT in the table: reported as a hidden route,
                never allowed.
  fields        for each handler `_<action>`, the request fields it reads (`_str(p, "name")`, `_enum`, `_int`,
                `_money`), minus path parameters. A field that is written to an authority column (the
                tenant column of any table, or a role-like column of the principal table) is privileged:
                reported, never allowed.
  ownership     tables that carry a tenant column; a resource kind is owned through that column. The binding
                records the column; the enforcer reads the owner from it (a read-only lookup). Materialised
                for the seed rows so the binding can be scored against the ORACLE.
  one_shot      a handler that adds to a money column of a resource addressed by id (`x = x + ?`) is a
                candidate one-shot action (code cannot say whether partial repeats are legitimate; traffic can).
  findings      a handler that reads a tenant table by an id from the request without a tenant predicate
                (the A1 shape), a hidden route, a privileged field write.

Limits, stated up front: the extractor is written for this app's idioms (the `_str/_enum/_int/_money` helpers,
`self.db.execute(sql, args)`, `user[...]`). Another code style needs another extractor. Code does not say which
role may call what (this lab has no per-role difference), so every role gets the same fields.
"""

import ast
import re

from .binding import empty_binding

READERS = {"_str", "_enum", "_int", "_money"}
TENANT_NAMES = {"tenant", "tenant_id", "org_id", "organization_id", "account_id"}
ROLE_NAMES = {"role", "roles", "is_admin", "admin", "is_staff", "permissions", "scope", "scopes", "groups"}


def _const_str(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def parse_schema(src):
    """{table: [columns]} from the SCHEMA string constant."""
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SCHEMA" for t in node.targets):
            text = _const_str(node.value) or ""
            tables = {}
            for name, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\);", text, re.S):
                tables[name] = [piece.split()[0] for piece in body.split(",") if piece.strip()]
            return tables
    return {}


def parse_routes(actions_src):
    """[(method, path template, action name)] from the Action(...) calls of the route table."""
    out = []
    for node in ast.walk(ast.parse(actions_src)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Action" and len(node.args) >= 4:
            name, method, path = (_const_str(node.args[i]) for i in (0, 2, 3))
            if name and method and path:
                out.append((method, path, name))
    return out


def _methods(src):
    """{method name: FunctionDef} of every class in the source."""
    return {n.name: n for c in ast.walk(ast.parse(src)) if isinstance(c, ast.ClassDef)
            for n in c.body if isinstance(n, ast.FunctionDef)}


def _sql_of(node):
    """The constant text of a SQL argument: a string, an f-string or a concatenation (formatted parts become '?')."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(p.value if isinstance(p, ast.Constant) else "?" for p in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return (_sql_of(node.left) or "") + (_sql_of(node.right) or "")
    return None


def _execs(fn):
    """[(sql text, args node)] for every `<x>.execute(sql, args)` in a function."""
    out = []
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("execute", "executemany") and n.args:
            sql = _sql_of(n.args[0])
            if sql is not None:
                out.append((sql, n.args[1] if len(n.args) > 1 else None))
    return out


def _field_vars(fn):
    """{variable: field name} for `v = _str(p, "name", ...)` style reads, and the set of fields read."""
    var, fields = {}, []
    loops = {}  # `for name, enum in (("status", "status"), ...)`: the loop variable stands for each constant
    for n in ast.walk(fn):
        if isinstance(n, ast.For) and isinstance(n.target, ast.Tuple) and isinstance(n.iter, (ast.Tuple, ast.List)):
            for idx, t in enumerate(n.target.elts):
                vals = [_const_str(e.elts[idx]) for e in n.iter.elts if isinstance(e, (ast.Tuple, ast.List)) and len(e.elts) > idx]
                if isinstance(t, ast.Name) and all(vals):
                    loops[t.id] = vals
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in READERS and len(n.args) >= 2:
            names = loops.get(n.args[1].id, []) if isinstance(n.args[1], ast.Name) else [_const_str(n.args[1])]
            for f in names:
                if f and f not in fields:
                    fields.append(f)
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            v = n.value
            if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id in READERS and len(v.args) >= 2:
                var[n.targets[0].id] = _const_str(v.args[1])
    return var, fields


def _written_columns(fn, var):
    """{field: {(table, column)}} the handler writes with a request field, from UPDATE ... SET and INSERT."""
    out = {}
    for sql, args in _execs(fn):
        if args is None or not isinstance(args, (ast.Tuple, ast.List)):
            continue
        cols = []
        m = re.match(r"\s*UPDATE (\w+) SET (.*?)(?: WHERE|$)", sql, re.S | re.I)
        if m:
            table = m.group(1)
            cols = [(table, c.split("=")[0].strip()) for c in m.group(2).split(",")]
        m = re.match(r"\s*INSERT INTO (\w+) \((.*?)\)", sql, re.S | re.I)
        if m:
            table = m.group(1)
            cols = [(table, c.strip()) for c in m.group(2).split(",")]
        for (table, col), expr in zip(cols, args.elts):
            for name in ast.walk(expr):
                if isinstance(name, ast.Name) and var.get(name.id):
                    out.setdefault(var[name.id], set()).add((table, col))
    return out


def _principal_table(methods):
    """The table `handle` loads the caller from: the execute() whose args mention `user_id`."""
    for fn in (methods.get("handle"),):
        for sql, args in _execs(fn) if fn else []:
            if args is not None and any(isinstance(n, ast.Name) and n.id == "user_id" for n in ast.walk(args)):
                m = re.search(r"FROM (\w+)", sql, re.I)
                if m:
                    return m.group(1)
    return None


def _money_oneshot(fn):
    """True if the handler adds to a column (`c = c + ?`) of a row addressed by id."""
    return any(re.search(r"SET\s+(\w+)\s*=\s*\1\s*\+\s*\?", sql, re.I) and "WHERE id" in sql for sql, _ in _execs(fn))


def _reads_tenant_table_unscoped(fn, tenant_tables, tenant_cols):
    """Tables of tenant-carrying kind read by id with no tenant predicate in the same statement."""
    bad = []
    for sql, _ in _execs(fn):
        m = re.match(r"\s*SELECT .*? FROM (\w+) WHERE (.*)", sql, re.S | re.I)
        if m and m.group(1) in tenant_tables and re.search(r"\bid\s*=\s*\?", m.group(2)):
            if not any(re.search(rf"\b{c}\s*=\s*\?", m.group(2)) for c in tenant_cols[m.group(1)]):
                bad.append(m.group(1))
    return bad


def _hidden_routes(methods, route_paths):
    """String constants compared with a request path inside `handle` that are not in the route table."""
    fn, out = methods.get("handle"), []
    for n in ast.walk(fn) if fn else []:
        if isinstance(n, ast.Compare):
            for s in [n.left, *n.comparators]:
                if isinstance(s, ast.Constant) and isinstance(s.value, str) and s.value.startswith("/") and s.value not in route_paths:
                    out.append(s.value)
    return out


def _resolve_constants(src):
    """{NAME: str} for module-level NAME = "string" (resolves DEBUG_PATH)."""
    return {t.id: n.value.value for n in ast.parse(src).body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)
            and isinstance(n.value.value, str) for t in n.targets if isinstance(t, ast.Name)}


def learn_code(app_src, vuln_src, actions_src, roles=("agent", "admin"), owner_rows=None,
               privileged_check=True, tenant_scope=True):
    """Binding from source. `owner_rows`: {kind: {id: tenant}} read once from the tenant columns (for scoring).
    The two flags exist only so the self-check can weaken them on purpose."""
    schema = parse_schema(app_src)
    routes = parse_routes(actions_src)
    methods = {**_methods(app_src), **_methods(vuln_src)}  # the subclass overrides the parent
    consts = {**_resolve_constants(app_src), **_resolve_constants(vuln_src)}
    tenant_cols = {t: [c for c in cols if c in TENANT_NAMES] for t, cols in schema.items()}
    tenant_tables = {t for t, c in tenant_cols.items() if c}
    principal = _principal_table(_methods(app_src))
    auth_cols = {(t, c) for t in tenant_tables for c in tenant_cols[t]}
    auth_cols |= {(principal, c) for c in schema.get(principal, []) if c in ROLE_NAMES}

    b = empty_binding()
    findings, privileged, hidden = [], [], []
    for method, path, name in routes:
        key = f"{method} {re.sub(r'{\w+}', '{n}', path)}"
        b["endpoints"].append(key)
        fn = methods.get("_" + name)
        if fn is None:
            continue
        path_params = set(re.findall(r"{(\w+)}", path))
        var, read = _field_vars(fn)
        writes = _written_columns(fn, var)
        fields = []
        for f in read:
            if f in path_params:
                continue
            bad = sorted(f"{t}.{c}" for t, c in writes.get(f, ()) if (t, c) in auth_cols)
            if bad and privileged_check:
                privileged.append({"endpoint": key, "field": f, "writes": bad})
                continue
            fields.append(f)
        for role in roles:
            b["fields"].setdefault(role, {})[key] = sorted(fields)
        if _money_oneshot(fn) and path_params:
            b["one_shot"].append(key)
    # handlers that only a helper reaches (the ticket lookup) are checked too
    if tenant_scope:
        for hname, fn in methods.items():
            if hname.startswith("_") and hname != "__init__":
                for t in _reads_tenant_table_unscoped(fn, tenant_tables - {principal}, tenant_cols):
                    findings.append({"handler": hname, "problem": f"reads {t} by id with no tenant predicate"})
    route_paths = {p for _, p, _ in routes}
    for s in _hidden_routes(methods, route_paths):
        hidden.append(s)
    for node in ast.walk(ast.parse(vuln_src)):  # `x == DEBUG_PATH`: resolve a named constant
        if isinstance(node, ast.Compare):
            for s in [node.left, *node.comparators]:
                if isinstance(s, ast.Name) and s.id in consts and consts[s.id].startswith("/") and consts[s.id] not in route_paths:
                    hidden.append(consts[s.id])
    b["endpoints"].sort()
    b["one_shot"].sort()
    # kinds: a table name is the plural of the kind; owner comes from its tenant column
    kinds = {t[:-1] if t.endswith("s") else t: t for t in tenant_tables if t != principal}
    b["owner_columns"] = {k: [t, tenant_cols[t][0]] for k, t in sorted(kinds.items())}
    b["ownership"] = {k: {str(i): ten for i, ten in (owner_rows or {}).get(k, {}).items()} for k in kinds}
    b["meta"] = {"source": "code", "principal_table": principal, "tenant_tables": sorted(tenant_tables),
                 "findings": findings, "privileged_fields": privileged, "hidden_routes": sorted(set(hidden)),
                 "quarantine": [], "contested": []}
    return b


def read_owner_rows(store, binding):
    """One read of the tenant columns, to materialise the ownership atoms of a code-learned binding."""
    out = {}
    for kind, (table, col) in binding["owner_columns"].items():
        out[kind] = {r[0]: r[1] for r in store.db.execute(f"SELECT id, {col} FROM {table}")}
    return out


def read_roles(store, principal_table):
    return sorted(r[0] for r in store.db.execute(f"SELECT DISTINCT role FROM {principal_table}"))
