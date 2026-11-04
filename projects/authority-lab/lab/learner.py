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
    profile, tenant_seen = {}, {}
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
        key, ids = endpoint_key(r["method"], r["path"])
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
        if r["method"] != "GET" and ids:
            per_resource[key][tuple(ids)] += 1
    b = empty_binding()
    allowed = {k for k, n in ep_calls.items() if n >= cfg["endpoint_min_calls"] and len(ep_princ[k]) >= cfg["min_principals"]}
    b["endpoints"] = sorted(allowed)
    for (role, key, name), n in f_count.items():
        if key in allowed and n / f_calls[(role, key)] >= cfg["field_min_share"] and len(f_princ[(role, key, name)]) >= cfg["min_principals"]:
            b["fields"].setdefault(role, {}).setdefault(key, []).append(name)
    for (role, key) in f_calls:
        if key in allowed:
            b["fields"].setdefault(role, {}).setdefault(key, [])
    for per in b["fields"].values():
        for k in per:
            per[k].sort()
    contested = []
    for (kind, i), c in owners.items():
        top, n = c.most_common(1)[0]
        if n / sum(c.values()) >= cfg["dominance"] and n / sum(c.values()) > 0.5:
            b["ownership"].setdefault(kind, {})[str(i)] = top
        else:
            contested.append(f"{kind}:{i}")
    for key, res in per_resource.items():
        once = sum(1 for c in res.values() if c == 1)
        if key in allowed and len(res) >= cfg["oneshot_min_resources"] and once / len(res) >= cfg["oneshot_tolerance"]:
            b["one_shot"].append(key)
    b["one_shot"].sort()
    b["meta"] = {"source": "learned", "config": cfg["name"], "records": len(records),
                 "principals": len(profile), "contested": sorted(contested)}
    return b
