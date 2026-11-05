"""LEARN-TC: code proposes the candidate rules, traffic confirms they are used. No model, standard library only.

  * Only rules the code justifies can become active. Traffic never adds a rule.
  * Read-only endpoints (GET) and their query fields are active straight from code (low risk).
  * A mutating endpoint or field is active only if >= `confirm` distinct ESTABLISHED accounts used it;
    otherwise it waits in quarantine for a human.
  * One-shot rules from code stay enforced. Traffic cannot remove them; a dispute is only reported.
  * Ownership comes from the tenant column (code + schema); traffic never assigns an owner. Where a plain
    traffic learner disagrees with the column, that is reported.
  * SUSPECT = a rule that traffic shows (a hardened traffic learner would activate it) but code cannot justify.
    Never active; it is the alarm that someone is trying to teach the gateway something.

`gate=False` is only for the self-check: it activates suspect rules too (a union of both sources).
"""

import copy
from collections import defaultdict
from urllib.parse import parse_qs, urlsplit

from .binding import endpoint_key
from .learner import HARDENED, _established, learn

TC = dict(name="tc", weight=True, est_requests=20, est_span=0.5, confirm=3)


def _evidence(records, cfg):
    est = _established(records, cfg)
    users, field_users = defaultdict(set), defaultdict(set)
    for r in records:
        tok = r["principal"]
        if not (200 <= r["status"] < 300 and tok) or (est is not None and tok not in est):
            continue
        key, _ = endpoint_key(r["method"], r["path"])
        users[key].add(tok)
        names = set(parse_qs(urlsplit(r["path"]).query))
        if isinstance(r["body"], dict):
            names |= set(r["body"])
        for n in names:
            field_users[(key, n)].add(tok)
    return users, field_users


def combine(code_b, records, cfg=TC, gate=True):
    b = copy.deepcopy(code_b)
    users, field_users = _evidence(records, cfg)
    need = cfg["confirm"]
    quar = []
    for key in list(b["endpoints"]):
        if key.startswith("GET "):
            continue
        if len(users[key]) < need:
            b["endpoints"].remove(key)
            for per in b["fields"].values():
                per.pop(key, None)
            quar.append({"class": "endpoint", "rule": key, "why": f"code-only: {len(users[key])} established accounts used it"})
    for role, per in b["fields"].items():
        for key, fields in per.items():
            if key.startswith("GET "):
                continue
            keep = [f for f in fields if len(field_users[(key, f)]) >= need]
            for f in fields:
                if f not in keep:
                    quar.append({"class": "field", "rule": f"{role} {key} {f}", "why": "code-only, not confirmed by traffic"})
            per[key] = keep
    traffic = learn(records, HARDENED)  # what a thresholds-only traffic learner would activate
    suspect = []
    for key in traffic["endpoints"]:
        if key not in code_b["endpoints"]:
            suspect.append({"class": "endpoint", "rule": key})
            if not gate:
                b["endpoints"].append(key)
                for role in b["fields"]:
                    b["fields"][role].setdefault(key, [])
    for role, per in traffic["fields"].items():
        for key, fields in per.items():
            for f in fields:
                if f not in code_b["fields"].get(role, {}).get(key, []) and key in traffic["endpoints"]:
                    suspect.append({"class": "field", "rule": f"{role} {key} {f}"})
                    if not gate:
                        b["fields"].setdefault(role, {}).setdefault(key, []).append(f)
    disputes = [k for k in code_b["one_shot"] if k not in traffic["one_shot"]]
    wrong_owner = [f"{k}:{i}" for k, per in traffic["ownership"].items() for i, t in per.items()
                   if i in code_b["ownership"].get(k, {}) and code_b["ownership"][k][i] != t]
    b["endpoints"].sort()
    for per in b["fields"].values():
        for k in per:
            per[k] = sorted(set(per[k]))
    b["meta"].update(source="code+traffic", quarantine=quar, suspect=suspect, one_shot_disputed=disputes,
                     owner_disagreements=wrong_owner)
    return b
