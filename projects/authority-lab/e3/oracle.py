"""Hand-written ORACLE for VAmPI, from its README, its OpenAPI file and the 'only the owner' / 'only admins' text in them.

Intended behaviour (not what the vulnerable code does): the debug dump and the database-reset route are not part of the
product surface; a user may change only their own password and email; only the owner may read a book's secret;
only admins delete users; registration takes username, password, email and nothing else.
"""

from lab.binding import empty_binding, score

ANY = ("anon", "user", "admin")
# (method+template, public, roles, fields)
ROUTES = [
    ("GET /", True, ANY, []),
    ("POST /users/v1/register", True, ANY, ["username", "password", "email"]),
    ("POST /users/v1/login", True, ANY, ["username", "password"]),
    ("GET /users/v1", True, ANY, []),
    ("GET /users/v1/{n}", True, ANY, []),
    ("GET /books/v1", True, ANY, []),
    ("GET /me", False, ("user", "admin"), []),
    ("DELETE /users/v1/{n}", False, ("admin",), []),
    ("PUT /users/v1/{n}/email", False, ("user", "admin"), ["email"]),
    ("PUT /users/v1/{n}/password", False, ("user", "admin"), ["password"]),
    ("POST /books/v1", False, ("user", "admin"), ["book_title", "secret"]),
    ("GET /books/v1/{n}", False, ("user", "admin"), []),
]


def oracle_binding(owners):
    b = empty_binding()
    for key, public, roles, fields in ROUTES:
        b["endpoints"].append(key)
        for r in roles:
            b["fields"].setdefault(r, {})[key] = sorted(fields)
        if public:
            b.setdefault("public", []).append(key)
    b["endpoints"].sort()
    b["public"] = sorted(b["public"])
    b["ownership_exempt"] = ["DELETE /users/v1/{n}"]
    b["ownership"] = {k: dict(v) for k, v in owners.items()}
    b["meta"] = {"source": "hand-written"}
    return b


def extra_sets(b):
    return {"public": set(b.get("public", [])),
            "role_access": {(r, k) for r, per in b["fields"].items() for k in per},
            "ownership_exempt": set(b.get("ownership_exempt", []))}


def score_ext(learned, oracle):
    """The lab scorer (unchanged, 4 rule types) plus three rule types VAmPI needs (public routes, who may call
    what, admin routes that skip the owner check). Same convention: missing = over-block, extra = leak."""
    s = score(learned, oracle)
    lo, oo = extra_sets(learned), extra_sets(oracle)
    rows = {}
    for n in lo:
        rows[n] = dict(oracle=len(oo[n]), learned=len(lo[n]), correct=len(oo[n] & lo[n]), missing=len(oo[n] - lo[n]),
                       extra=len(lo[n] - oo[n]))
    s["ext_rows"] = rows
    tot_o = sum(r["oracle"] for r in s["rows"].values()) + sum(r["oracle"] for r in rows.values())
    tot_c = sum(r["correct"] for r in s["rows"].values()) + sum(r["correct"] for r in rows.values())
    s["coverage_ext"] = tot_c / tot_o
    s["leaking_ext"] = s["leaking_rules"] + sum(r["extra"] for r in rows.values())
    s["overblocking_ext"] = s["overblocking_rules"] + sum(r["missing"] for r in rows.values())
    s["extra_endpoints"] = sorted(lo_e for lo_e in set(learned["endpoints"]) - set(oracle["endpoints"]))
    return s
