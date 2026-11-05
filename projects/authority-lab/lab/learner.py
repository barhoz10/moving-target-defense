"""Learn an authority binding from recorded legitimate traffic. No model, standard library only.

Input: records {principal, method, path, body, status, response} (one per request, as the app saw it).
Output: a binding (see binding.py). Only successful (2xx) requests from principals whose profile
(tenant, role) was seen count as evidence; unauthenticated traffic and rejected requests never do.

What is learned, and the heuristic behind each rule:
  ownership  a resource id seen in a 2xx response to a principal of tenant T is evidence it belongs to T.
             Owner = the tenant holding >= `dominance` of the observations; otherwise contested (denied).
             Kinds come from the path noun ('tickets' -> ticket) and from `<kind>_id` fields.
  endpoints  an endpoint is in use if seen >= `endpoint_min_calls` times by >= `min_principals` principals.
  fields     a field is allowed for (role, endpoint) if it is in >= `field_min_share` of that role's calls
             and was sent by >= `min_principals` principals. Role = the role the principal had at that moment.
  one_shot   a mutating endpoint on one resource is one-shot if, over >= `oneshot_min_resources`
             resources, at least `oneshot_tolerance` of them were hit exactly once.
"""

from collections import Counter, defaultdict
from urllib.parse import parse_qs, urlsplit

from .binding import empty_binding, endpoint_key, singular

NAIVE = dict(name="naive", dominance=0.5, endpoint_min_calls=1, min_principals=1, field_min_share=0.0,
             oneshot_min_resources=2, oneshot_tolerance=1.0)
HARDENED = dict(name="hardened", dominance=0.8, endpoint_min_calls=5, min_principals=3, field_min_share=0.10,
                oneshot_min_resources=3, oneshot_tolerance=0.9)


# Poisoning defenses (all off in NAIVE and HARDENED, so the earlier results stay reproducible):
#   weight      only ESTABLISHED accounts count as evidence, and each counts once per rule (not once per request).
#               Established = at least `est_requests` successful requests spread over at least `est_span` of the window.
#   single_never  a rule needs `min_principals` distinct established accounts (one-shot repeats: `oneshot_principals`,
#               ownership: `own_principals`), so a rule learned from one account is never trusted.
#   quarantine  a rule that is privileged by name, or used by fewer than `rare_share` of the accounts that use its
#               endpoint (or of all established accounts, for endpoints), is NOT activated: it waits for a human.
#               A disputed one-shot rule (once-fraction between 0.5 and the tolerance) stays enforced and is queued.
PRIVILEGED = ("role", "tenant", "owner", "admin", "permission", "scope", "group", "is_", "price", "balance")
DEFENDED = dict(HARDENED, name="defended", weight=True, est_requests=20, est_span=0.5, single_never=True,
                quarantine=True, rare_share=0.4, oneshot_principals=3, own_principals=2, min_principals=3)


def _established(records, cfg):
    """Tokens with enough activity spread over enough of the window; None = everyone counts."""
    if not cfg.get("weight"):
        return None
    first, last, n = {}, {}, Counter()
    for i, r in enumerate(records):
        if 200 <= r["status"] < 300 and r["principal"]:
            first.setdefault(r["principal"], i)
            last[r["principal"]] = i
            n[r["principal"]] += 1
    total = max(1, len(records))
    return {t for t in n if n[t] >= cfg["est_requests"] and (last[t] - first[t]) / total >= cfg["est_span"]}


def _walk(node, noun, out):
    """Collect (kind, id) pairs from a response."""
    if isinstance(node, list):
        for item in node:
            _walk(item, noun, out)
    elif isinstance(node, dict):
        if isinstance(node.get("id"), int):
            out.append((noun, node["id"]))
        for k, v in node.items():
            if k.endswith("_id") and isinstance(v, int):
                out.append((k[:-3], v))
            elif isinstance(v, (list, dict)):
                _walk(v, singular(k), out)


def learn(records, cfg=HARDENED):
    est = _established(records, cfg)
    profile, tenant_seen = {}, {}
    users_of = defaultdict(set)  # endpoint -> established accounts that used it
    repeaters = defaultdict(set)  # endpoint -> accounts that hit one resource more than once
    owner_acc = defaultdict(lambda: defaultdict(set))  # (kind, id) -> tenant -> accounts
    hit_by = defaultdict(lambda: defaultdict(Counter))  # endpoint -> resource -> account -> hits
    quar = []
    ep_calls, ep_princ = Counter(), defaultdict(set)
    f_calls, f_count, f_princ = Counter(), Counter(), defaultdict(set)
    owners = defaultdict(Counter)
    per_resource = defaultdict(Counter)
    for r in records:
        tok, resp, ok = r["principal"], r["response"], 200 <= r["status"] < 300
        prior = profile.get(tok)  # the role the principal had when it sent this request
        if ok and tok and isinstance(resp, dict) and "tenant" in resp and "role" in resp:
            profile[tok] = (resp["tenant"], resp["role"])
        if not ok or tok not in profile:
            continue
        tenant, role = prior or profile[tok]
        if est is not None and tok not in est:
            continue  # an account that is not established is never evidence
        key, ids = endpoint_key(r["method"], r["path"])
        users_of[key].add(tok)
        ep_calls[key] += 1
        ep_princ[key].add(tok)
        names = set(parse_qs(urlsplit(r["path"]).query))
        if isinstance(r["body"], dict):
            names |= set(r["body"])
        f_calls[(role, key)] += 1
        for n in names:
            f_count[(role, key, n)] += 1
            f_princ[(role, key, n)].add(tok)
        noun = singular(key.split(" ", 1)[1].rstrip("/").split("/")[-1]) if not ids or not key.endswith("{n}") else ids[-1][0]
        found = []
        _walk(resp, noun, found)
        for kind, i in found:
            owners[(kind, i)][tenant] += 1
            owner_acc[(kind, i)][tenant].add(tok)
        if r["method"] != "GET" and ids:
            per_resource[key][tuple(ids)] += 1
            hit_by[key][tuple(ids)][tok] += 1
    b = empty_binding()
    total_est = len(est) if est is not None else len(profile)
    quarantine = cfg.get("quarantine")
    rare = cfg.get("rare_share", 0.0)
    allowed = set()
    for k, n in ep_calls.items():
        why = None
        if n < cfg["endpoint_min_calls"] or len(ep_princ[k]) < cfg["min_principals"]:
            why = "too little support"
        elif quarantine and len(users_of[k]) / max(1, total_est) < rare:
            why = f"rare endpoint: {len(users_of[k])} of {total_est} established accounts use it"
        if why is None:
            allowed.add(k)
        elif quarantine:
            quar.append({"class": "endpoint", "rule": k, "why": why})
    b["endpoints"] = sorted(allowed)
    f_users = defaultdict(set)
    for (role, key, name), toks in f_princ.items():
        f_users[(role, key)] |= toks
    for (role, key, name), n in f_count.items():
        if key not in allowed:
            continue
        why = None
        mutating = not key.startswith("GET ")
        if quarantine and mutating and any(p in name.lower() for p in PRIVILEGED):
            why = "privileged field name"
        elif n / f_calls[(role, key)] < cfg["field_min_share"] or len(f_princ[(role, key, name)]) < cfg["min_principals"]:
            why = "too little support"
        elif quarantine and len(f_princ[(role, key, name)]) / max(1, len(f_users[(role, key)])) < rare:
            why = "rare field"
        if why is None:
            b["fields"].setdefault(role, {}).setdefault(key, []).append(name)
        elif quarantine:
            quar.append({"class": "field", "rule": f"{role} {key} {name}", "why": why})
    for (role, key) in f_calls:
        if key in allowed:
            b["fields"].setdefault(role, {}).setdefault(key, [])
    for per in b["fields"].values():
        for k in per:
            per[k].sort()
    contested = []
    for (kind, i), c in owners.items():
        if cfg.get("weight"):
            c = Counter({t: len(a) for t, a in owner_acc[(kind, i)].items()})
        top, n = c.most_common(1)[0]
        enough = n >= cfg.get("own_principals", 1) if cfg.get("single_never") else True
        if enough and n / sum(c.values()) >= cfg["dominance"] and n / sum(c.values()) > 0.5:
            b["ownership"].setdefault(kind, {})[str(i)] = top
        else:
            contested.append(f"{kind}:{i}")
    for key, res in per_resource.items():
        if key not in allowed or len(res) < cfg["oneshot_min_resources"]:
            continue
        reps = {t for h in hit_by[key].values() for t, c in h.items() if c > 1}
        credible = len(reps) >= cfg.get("oneshot_principals", 1) if cfg.get("single_never") else True
        once = sum(1 for r_, c in res.items() if c == 1 or not credible)
        frac = once / len(res)
        if frac >= cfg["oneshot_tolerance"]:
            b["one_shot"].append(key)
        elif quarantine and frac >= cfg.get("dispute_floor", 0.6):
            b["one_shot"].append(key)  # disputed: stay enforced, a human decides
            quar.append({"class": "one_shot", "rule": key, "why": f"disputed: {1 - frac:.0%} of resources were repeated"})
    b["one_shot"].sort()
    b["meta"] = {"source": "learned", "config": cfg["name"], "records": len(records),
                 "principals": len(profile), "established": total_est, "contested": sorted(contested),
                 "quarantine": quar}
    return b
