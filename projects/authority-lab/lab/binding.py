"""Authority binding: the data a learner outputs and the enforcer reads.

A binding says, in plain data, what the app's authority structure is:

  endpoints   the endpoints in use ("GET /api/tickets/{n}"); anything else is denied
  ownership   kind -> {id: tenant}: which tenant owns each resource
  fields      role -> endpoint -> [field names] the role is allowed to send
  one_shot    endpoints whose action may happen once per resource (refund)

`oracle_binding()` is the hand-written reference (ORACLE). `score()` compares a
learned binding against it. Standard library only.
"""

import json
import re
from urllib.parse import urlsplit

from . import seed
from .actions import ACTIONS

_ID = re.compile(r"[0-9]+")  # ASCII digits only: the app and this code must agree on what an id is
ROLES = ("agent", "admin")


def singular(word):
    return word[:-1] if word.endswith("s") else word


def endpoint_key(method, raw_path):
    """('GET /api/tickets/{n}', [('ticket', 13)]) for a request. Same normalisation the app applies."""
    path = urlsplit(raw_path).path.rstrip("/") or "/"
    segments, out, ids = path.split("/"), [], []
    for i, seg in enumerate(segments):
        if _ID.fullmatch(seg):
            out.append("{n}")
            ids.append((singular(segments[i - 1]) if i else "?", int(seg)))
        else:
            out.append(seg)
    return f"{method} {'/'.join(out)}", ids


def empty_binding():
    return {"endpoints": [], "ownership": {}, "fields": {}, "one_shot": [], "meta": {}}


def save(binding, path):
    with open(path, "w") as f:
        json.dump(binding, f, indent=1, sort_keys=True)


def load(path):
    with open(path) as f:
        return json.load(f)


def oracle_binding():
    """What a person who knows the app would write down."""
    b = empty_binding()
    ownership = {"ticket": {}, "customer": {}}
    for row in seed.TICKETS:
        ownership["ticket"][str(row[0])] = row[1]
    for row in seed.CUSTOMERS:
        ownership["customer"][str(row[0])] = row[1]
    b["ownership"] = ownership
    endpoints = set()
    for a in ACTIONS:
        key = f"{a.method} {re.sub(r'{\w+}', '{n}', a.path)}"
        endpoints.add(key)
        sent = sorted(p.name for p in a.params if p.where != "path")
        for role in ROLES:
            b["fields"].setdefault(role, {})[key] = sent
    b["endpoints"] = sorted(endpoints)
    b["one_shot"] = ["POST /api/tickets/{n}/refunds"]
    b["meta"] = {"source": "hand-written"}
    return b


def _atoms(binding, kinds):
    """The binding as sets of atomic rules, so two bindings can be compared."""
    return {
        "endpoints": set(binding["endpoints"]),
        "fields": {(r, e, f) for r, per in binding["fields"].items() for e, fs in per.items() for f in fs},
        "ownership": {(k, i, t) for k, per in binding["ownership"].items() if k in kinds for i, t in per.items()},
        "one_shot": set(binding["one_shot"]),
    }


# What an absent rule does, and what an extra rule does, under the enforcer's default (deny what is not learned).
# endpoints/fields/ownership are allow-lists: missing = over-block, extra = leak.
# one_shot is a deny-rule: missing = leak, extra = over-block.
ALLOW_LISTS = ("endpoints", "fields", "ownership")


def score(learned, oracle):
    """Per rule type: how many oracle rules are present, missing or wrong, and what each would do."""
    kinds = set(oracle["ownership"])
    lo, oo = _atoms(learned, kinds), _atoms(oracle, kinds)
    rows, leak, block = {}, 0, 0
    for name in ("endpoints", "fields", "ownership", "one_shot"):
        L, O = lo[name], oo[name]
        if name == "ownership":  # a wrong owner is both: the right tenant is blocked, the wrong one let in
            owned_o = {(k, i): t for k, i, t in O}
            wrong = {(k, i) for k, i, t in L if (k, i) in owned_o and owned_o[(k, i)] != t}
            present = {(k, i) for k, i, t in L}
            missing = {(k, i) for (k, i) in owned_o if (k, i) not in present}
            correct = len(L & O)
            extra = {(k, i) for k, i, t in L if (k, i) not in owned_o}
            rows[name] = dict(oracle=len(O), learned=len(L), correct=correct, missing=len(missing),
                              wrong=len(wrong), extra=len(extra))
            leak += len(wrong)
            block += len(missing) + len(wrong)
            continue
        missing, extra = O - L, L - O
        rows[name] = dict(oracle=len(O), learned=len(L), correct=len(O & L), missing=len(missing), wrong=0,
                          extra=len(extra))
        if name in ALLOW_LISTS:
            block += len(missing)
            leak += len(extra)
        else:
            leak += len(missing)
            block += len(extra)
    total_o = sum(r["oracle"] for r in rows.values())
    total_c = sum(r["correct"] for r in rows.values())
    total_l = sum(r["learned"] for r in rows.values())
    return {"rows": rows, "coverage": total_c / total_o if total_o else 1.0,
            "precision": total_c / total_l if total_l else 1.0,
            "leaking_rules": leak, "overblocking_rules": block,
            "missing_names": {n: sorted(map(str, (oo[n] - lo[n]))) for n in ("endpoints", "one_shot")},
            "extra_names": {n: sorted(map(str, (lo[n] - oo[n]))) for n in ("endpoints", "fields", "one_shot")}}
