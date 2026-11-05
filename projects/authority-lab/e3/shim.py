"""Adaptation layer for LEARN-T and LEARN-TC on VAmPI. lab/learner.py and lab/learner_tc.py are NOT edited: the shim
rewrites the traffic so the unchanged learners can read it, and adds the few rules their design cannot express.

What the lab learner assumes, and what the shim does about it:
  1. Paths carry numeric ids.                 -> learn route templates from traffic (a position with >= 4 distinct values is a
                                                 parameter), replace each parameter value by an integer.
  2. /api/me returns {"tenant", "role"}.      -> rewrite the /me response to that shape (tenant = username, role = user/admin).
  3. Responses carry {"id": n}.               -> a successful request on a resource (path parameter, or a body field that
                                                 names a resource) gets {"id": n} as its response. Lists are NOT used as
                                                 ownership evidence: VAmPI lists every user's books to every caller.
  4. Unauthenticated traffic is never evidence-> new rule: an endpoint is PUBLIC if it has >= 5 successful unauthenticated
                                                 calls; its fields are those sent in >= 10% of them (defended: >= 40%, and
                                                 privileged names such as `admin` go to quarantine).
After learning, integer ids are mapped back to (kind, value) so the generic enforcer can use them.
"""

import copy
from collections import Counter, defaultdict
from urllib.parse import urlsplit

from e3.enforcer_gen import make_keyer
from lab.binding import singular
from lab.learner import HARDENED, PRIVILEGED, learn
from lab.learner_tc import combine


def learn_templates(records, min_distinct=4):
    groups = defaultdict(list)
    for r in records:
        if 200 <= r["status"] < 300:
            segs = urlsplit(r["path"]).path.strip("/").split("/")
            groups[(r["method"], len(segs), segs[0])].append(segs)
    out = set()
    for (m, n, _), paths in groups.items():
        param = {i for i in range(1, n) if len({p[i] for p in paths}) >= min_distinct}
        for p in paths:
            out.add(f"{m} /" + "/".join("{n}" if i in param else s for i, s in enumerate(p)))
    return sorted(out)


def key_names(records, keyer):
    values, tally, total = defaultdict(set), Counter(), Counter()
    for r in records:
        if 200 <= r["status"] < 300:
            for kind, v in keyer(r["method"], r["path"])[1]:
                values[kind].add(v)
    for r in records:
        if 200 <= r["status"] < 300 and r["method"] == "POST" and isinstance(r["body"], dict):
            for f, v in r["body"].items():
                if isinstance(v, str):
                    total[f] += 1
                    for kind in values:
                        if v in values[kind]:
                            tally[(f, kind)] += 1
    out = {}
    for (f, kind), n in tally.most_common():
        if n >= 3 and n / total[f] >= 0.5 and kind not in out:
            out[kind] = f
    return out


def normalize(records, templates, kn):
    keyer, ids, back = make_keyer(templates), {}, {}
    sid = lambda kind, v: ids.setdefault((kind, v), len(ids) + 1)
    out = []
    for r in records:
        key, found = keyer(r["method"], r["path"])
        path, resp, ok = r["path"], r["response"], 200 <= r["status"] < 300
        if found:
            segs = urlsplit(path).path.strip("/").split("/")
            params = iter(found)
            tl = key.split(" ", 1)[1].strip("/").split("/")
            segs = [str(sid(*next(params))) if t == "{n}" else s for t, s in zip(tl, segs)]
            path = "/" + "/".join(segs)
            if ok:
                resp = {"id": sid(*found[-1])}
        elif ok and r["method"] == "POST" and isinstance(r["body"], dict):
            for kind, f in kn.items():
                if isinstance(r["body"].get(f), str):
                    resp = {"id": sid(kind, r["body"][f])}
        if key == "GET /me" and ok and isinstance(resp, dict) and isinstance(resp.get("data"), dict):
            resp = {"tenant": resp["data"]["username"], "role": "admin" if resp["data"].get("admin") else "user"}
        out.append(dict(r, path=path, response=resp))
    return out, {v: k for k, v in ids.items()}


def public_rules(records, keyer, defended, min_calls=5):
    calls, fields = Counter(), defaultdict(Counter)
    for r in records:
        if not r["principal"] and 200 <= r["status"] < 300:
            key = keyer(r["method"], r["path"])[0]
            calls[key] += 1
            for f in (r["body"] or {}):
                fields[key][f] += 1
    share, quar, pub = (0.4 if defended else 0.1), [], {}
    for key, n in calls.items():
        if n < min_calls:
            continue
        keep = []
        for f, c in fields[key].items():
            if defended and key.split(" ")[0] != "GET" and any(p in f.lower() for p in PRIVILEGED):
                quar.append({"class": "field", "rule": f"anon {key} {f}", "why": "privileged field name"})
            elif c / n >= share:
                keep.append(f)
        pub[key] = sorted(keep)
    return pub, quar


def finish(b, templates, kn, pub, back):
    """Map integer ids back to real values and attach the extra rule types."""
    own = {}
    for kind, per in b["ownership"].items():
        for i, t in per.items():
            k, v = back[int(i)]
            own.setdefault(k, {})[v] = t
    b["ownership"] = own
    b["templates"], b["key_names"] = templates, kn
    b["public"] = sorted(pub)
    b.setdefault("ownership_exempt", [])
    return b


def add_public(b, pub, roles=("anon", "user", "admin")):
    for key, fields in pub.items():
        if key not in b["endpoints"]:
            b["endpoints"].append(key)
        for role in roles:
            if key not in b["fields"].get(role, {}):
                b["fields"].setdefault(role, {})[key] = list(fields)
    b["endpoints"].sort()


def learn_t(records, cfg):
    tm = learn_templates(records)
    keyer = make_keyer(tm)
    kn = key_names(records, keyer)
    norm, back = normalize(records, tm, kn)
    b = learn(norm, cfg)
    pub, quar = public_rules(records, keyer, bool(cfg.get("quarantine")))
    b = finish(b, tm, kn, pub, back)
    add_public(b, pub)
    b["meta"]["quarantine"] = b["meta"].get("quarantine", []) + quar
    return b


def learn_tc(code_b, records):
    """code_b from learner_c_flask; traffic confirms mutating rules exactly as lab.learner_tc does, plus public routes."""
    tm = code_b["templates"]
    keyer = make_keyer(tm)
    norm, back = normalize(records, tm, code_b["key_names"])
    b = combine(copy.deepcopy(code_b), norm)
    pub, _ = public_rules(records, keyer, True)
    # lab combine() counts only logged-in accounts, so it quarantines public POST routes (register, login): confirm them
    # from unauthenticated calls instead, for routes the code says are public
    for key in code_b["public"]:
        if key in pub or key.startswith("GET "):
            if key not in b["endpoints"]:
                b["endpoints"].append(key)
            for role, per in code_b["fields"].items():
                if key in per:
                    b["fields"].setdefault(role, {})[key] = [f for f in per[key] if f in (pub.get(key) or per[key])] if key in pub else per[key]
    b["endpoints"].sort()
    b["public"] = list(code_b["public"])
    return b
