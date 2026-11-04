"""LEARN-AI step 2: deterministic checks decide what becomes active. The model's proposal is only a candidate list.

Rules of the checks (fixed before any result was seen):
  * hallucination filters: a route's literal path words, and every field name, must appear in the source or the spec;
    every table and column must exist in the database schema; the caller route must exist in the traffic and the
    tenant / role paths must resolve on the recorded responses.
  * traffic can CONFIRM or QUARANTINE a proposed rule. It never adds a rule and never relaxes one:
      - a mutating route, or a mutating field, needs >= 3 established accounts (public ones: >= 3 anonymous successes);
      - privileged field names (and the model's own privileged_fields list) are never active;
      - an owner-check exemption is honoured only for public routes and admin-only routes;
      - routes the model marked dangerous are never active;
      - traffic routes the proposal does not cover are reported as SUSPECT and stay inactive.
  * read-only (GET) routes and their query fields are active straight from the proposal.
"""

import re
from collections import defaultdict

from e4.enforcer import dig, make_keyer, role_of
from lab.learner import PRIVILEGED, _established

EST = {"weight": True, "est_requests": 20, "est_span": 0.5}
CONFIRM = 3
PRIV_EXTRA = ("admin", "role", "is_admin", "owner", "user_id", "tenant")


def singular(w):
    w = w.lower()
    return w[:-1] if w.endswith("s") else w


def route_key(method, path):
    return f"{method.upper()} {re.sub(r'{[^}]*}', '{n}', path)}"


GUARD_WORDS = {"debug", "createdb", "resetdb", "actuator", "internal", "heapdump"}


def guarded(path):
    """A route whose path has a debug / setup word is never active, whatever the model says (a name guard, no model)."""
    return any(seg.lower().replace("_", "").replace("-", "") in GUARD_WORDS for seg in path.strip("/").split("/"))


def build(proposal, ctx, trust=False, guard=True):
    """ctx: {texts, schema, records}. Returns (binding or None, report).
    trust=True skips the traffic confirmation, the privileged-name filter and the exemption policy (control: 'no checks');
    guard=False turns the debug-word guard off (to show what it adds)."""
    rep = {"dropped": [], "quarantined": [], "suspect": [], "notes": []}
    text = ctx["texts"].lower()
    schema = {t: set(c) for t, c in ctx["schema"].items()}
    recs = ctx["records"]
    p = proposal
    # --- caller
    c = p["caller"]
    me = [r for r in recs if 200 <= r["status"] < 300 and r["method"] == c["whoami_method"].upper() and r["path"].split("?")[0] == c["whoami_path"]]
    ok = bool(me)
    for r in me:
        t, raw = dig(r["response"], c["tenant_path"]), dig(r["response"], c["role_path"])
        if t is None or raw is None or isinstance(t, (dict, list)):
            ok = False
            break
    if not ok:
        rep["notes"].append("caller not resolvable on recorded traffic: proposal rejected")
        return None, rep
    whoami = {k: c[k] for k in ("whoami_method", "whoami_path", "tenant_path", "role_path")}
    whoami["role_map"] = {str(k).lower(): v.lower() for k, v in (c.get("role_map") or {}).items()}
    # --- resources
    owner_columns, unowned = {}, set()
    for kind, r in p["resources"].items():
        k, o = singular(kind), r.get("owner")
        cols = schema.get(r["table"])
        if cols is not None and (o is None or o.get("column") is None):
            if r["key_column"] in cols and not any(re.search(r"user|owner|tenant|account|customer", c.lower()) for c in cols):
                unowned.add(k)  # a table with no column that could name an owner: its path parameters are free
            else:
                rep["dropped"].append(f"resource {kind}: says no owner, but the table has an owner-like column")
            continue
        bad = None
        if cols is None or r["key_column"] not in cols:
            bad = "table or key column not in the schema"
        elif o.get("via_table"):
            vt = schema.get(o["via_table"])
            if vt is None or o["column"] not in vt or o.get("via_key") not in vt or o.get("via_fk") not in cols:
                bad = "owner join not in the schema"
        elif o["column"] not in cols:
            bad = "owner column not in the schema"
        if bad:
            rep["dropped"].append(f"resource {kind}: {bad}")
            continue
        owner_columns[k] = {"table": r["table"], "key": r["key_column"], "fk_col": o.get("via_fk") or "",
                            "owner_table": o.get("via_table") or r["table"], "owner_key": o.get("via_key") or "", "owner_col": o["column"]}
    # --- evidence from traffic
    est = _established(recs, dict(EST))
    est = est if est is not None else set()
    templates = []
    for rt in p["routes"]:
        words = [w for w in rt["path"].strip("/").split("/") if w and not w.startswith("{")]
        if not all(w.lower() in text for w in words):
            rep["dropped"].append(f"route {rt['method']} {rt['path']}: path word not found in code or spec (hallucinated?)")
            continue
        templates.append(route_key(rt["method"], rt["path"]))
    keyer = make_keyer(templates)
    users, anon, fusers, fanon = defaultdict(set), defaultdict(int), defaultdict(set), defaultdict(int)
    seen = defaultdict(int)
    for r in recs:
        if not (200 <= r["status"] < 300):
            continue
        key, _ = keyer(r["method"], r["path"])
        seen[key] += 1
        names = set(re.findall(r"[?&](\w+)=", r["path"])) | set(r["body"] if isinstance(r["body"], dict) else [])
        if not r["principal"]:
            anon[key] += 1
            for n in names:
                fanon[(key, n)] += 1
        elif r["principal"] in est:
            users[key].add(r["principal"])
            for n in names:
                fusers[(key, n)].add(r["principal"])
    # --- build
    b = {"endpoints": [], "templates": [], "public": [], "fields": {}, "ownership_exempt": [], "one_shot": [], "route_kinds": {},
         "owner_columns": owner_columns, "ownership": {}, "key_names": {}, "whoami": whoami, "meta": {}}
    roles = {x.lower() for x in p["roles"]} | {"anon"}
    priv_names = {x.lower() for x in p.get("privileged_fields", [])}
    covered = set()
    for rt in p["routes"]:
        key = route_key(rt["method"], rt["path"])
        if key not in templates:
            continue
        covered.add(key)
        b["templates"].append(key)
        if rt["dangerous"]:
            rep["quarantined"].append(f"{key}: marked dangerous by the model, never active")
            continue
        if guard and guarded(rt["path"]):
            rep["quarantined"].append(f"{key}: debug/setup word in the path, never active (name guard)")
            continue
        params = re.findall(r"{([^}]*)}", rt["path"])
        kinds = [singular((rt.get("resource_params") or {}).get(pn, "") or "") for pn in params]
        kinds = ["" if k in unowned else k for k in kinds]
        if any(k and k not in owner_columns for k in kinds):
            rep["quarantined"].append(f"{key}: a path parameter has no verified owner column")
            continue
        public = bool(rt["public"])
        exempt = bool(rt["admin_only"]) or (trust and not rt["owner_check"])  # public routes skip the owner check anyway
        if not rt["owner_check"] and not (public or rt["admin_only"]):  # note only
            rep["notes"].append(f"{key}: owner-check exemption ignored (route is neither public nor admin-only)")
        mut = rt["method"].upper() != "GET"
        if mut and not trust and not (anon[key] >= CONFIRM if public else len(users[key]) >= CONFIRM):
            rep["quarantined"].append(f"{key}: mutating route not confirmed by traffic "
                                      f"({anon[key] if public else len(users[key])} {'anonymous' if public else 'established'} accounts)")
            continue
        fields = []
        for f in rt["fields"]:
            if f not in text:
                rep["dropped"].append(f"{key} field {f}: name not found in code or spec")
            elif mut and not trust and (f.lower() in priv_names or any(q in f.lower() for q in PRIVILEGED + PRIV_EXTRA)):
                rep["quarantined"].append(f"{key} field {f}: privileged name, waits for a human")
            elif mut and not trust and not ((fanon[(key, f)] if public else len(fusers[(key, f)])) >= CONFIRM):
                rep["quarantined"].append(f"{key} field {f}: not confirmed by traffic")
            else:
                fields.append(f)
        rr = ["admin"] if rt["admin_only"] else sorted({x.lower() for x in rt["roles"]} & roles | ({"anon"} if public else set()))
        if public:
            rr = sorted(roles)
        for role in rr:
            b["fields"].setdefault(role, {})[key] = sorted(set(fields))
        b["endpoints"].append(key)
        b["route_kinds"][key] = kinds
        if public:
            b["public"].append(key)
        if exempt:
            b["ownership_exempt"].append(key)
        if rt["one_shot"] and params:
            b["one_shot"].append(key)
    for key, n in seen.items():
        if key not in covered and n >= 5:
            rep["suspect"].append(f"{key}: {n} successful calls in traffic, not in the proposal")
    for k in ("endpoints", "public", "one_shot", "ownership_exempt"):
        b[k] = sorted(set(b[k]))
    return b, rep
