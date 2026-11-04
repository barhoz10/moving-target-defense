"""Steps 3-6: adapted learners on VAmPI, scored against the ORACLE, enforced in front of the unchanged app, over-blocking
on held-out sessions. Run from projects/authority-lab:  python3 -m e3.run_adapted
"""

import ast
import json
from collections import Counter
from pathlib import Path

from e3 import learner_c_flask as LC
from e3 import shim, vam
from e3.enforcer_gen import GenEnforcer, column_reader
from e3.oracle import oracle_binding, score_ext
from lab.enforcer import http_upstream
from lab.learner import DEFENDED, HARDENED

T = Path("targets/vampi")
MODS = {"api_views.main": "api_views/main.py", "api_views.users": "api_views/users.py", "api_views.books": "api_views/books.py",
        "models.user_model": "models/user_model.py", "models.books_model": "models/books_model.py"}


def code_binding(deny_debug=False):
    trees = {m: ast.parse((T / p).read_text()) for m, p in MODS.items()}
    return LC.learn_code((T / "openapi_specs/openapi3.yml").read_text(), trees, deny_debug_names=deny_debug)


def with_owner_rows(b, rd):
    """Materialise ownership atoms for scoring (one read of the owner columns); enforcement reads them live."""
    rd_fn = column_reader(rd, b["owner_columns"])
    b = json.loads(json.dumps(b))
    owners = vam.snapshot_owners(rd)
    b["ownership"] = {k: {i: rd_fn(k, i) for i in v} for k, v in owners.items()}
    return b


def evaluate(name, b, g, rd, seeds=(101, 102, 103)):
    reader = column_reader(rd, b["owner_columns"]) if b.get("owner_columns") else None
    out = {"harms": {}, "overblock": [0, 0], "reasons": Counter()}
    vam.snap(restore=True)
    enf = GenEnforcer(http_upstream(vam.BASE), b, reader)
    out["harms"] = vam.probe_harms(vam.via(enf), {n: g.users[n]["pw"] for n in ("name1", "name2")})
    for s in seeds:
        vam.snap(restore=True)
        enf = GenEnforcer(http_upstream(vam.BASE), b, reader)
        rec = vam.heldout_session(g, vam.via(enf), s)
        out["overblock"][1] += len(rec)
        for r in rec:
            if isinstance(r["response"], dict) and r["response"].get("denied_by") == "authority-binding":
                out["overblock"][0] += 1
                out["reasons"][f'{r["response"]["reason"]} {r["method"]} {r["path"].split("?")[0][:18]}'] += 1
    return out


def main():
    rec, g = vam.train_window(1)
    rd = vam.OwnerReader()
    vam.snap()
    owners = vam.snapshot_owners(rd)
    oracle = oracle_binding(owners)
    oracle.update(templates=list(oracle["endpoints"]), key_names={"book": "book_title", "user": "username"}, one_shot=[])
    c1, c2 = code_binding(False), code_binding(True)
    arms = {"LEARN-T hardened": shim.learn_t(rec, HARDENED), "LEARN-T defended": shim.learn_t(rec, DEFENDED),
            "LEARN-C (v1)": c1, "LEARN-TC (v1)": shim.learn_tc(c1, rec),
            "LEARN-C (v2, debug names dropped)": c2, "LEARN-TC (v2)": shim.learn_tc(c2, rec)}
    scored = {k: (with_owner_rows(b, rd) if b.get("owner_columns") else b) for k, b in arms.items()}
    res = {"records": len(rec), "arms": {}, "controls": {}}
    # controls: the measurement can succeed and can fail
    res["controls"]["oracle_vs_oracle"] = score_ext(oracle, oracle)["coverage_ext"]
    broken = json.loads(json.dumps(oracle))
    broken["endpoints"].remove("GET /books/v1/{n}")
    broken["endpoints"].append("GET /users/v1/_debug")
    broken["fields"]["user"]["POST /books/v1"] = ["book_title"]
    sb = score_ext(broken, oracle)
    res["controls"]["damaged_oracle"] = {"coverage_ext": sb["coverage_ext"], "leaking": sb["leaking_ext"], "overblocking": sb["overblocking_ext"]}
    base = vam.probe_harms(vam.direct, {n: g.users[n]["pw"] for n in ("name1", "name2")})
    res["controls"]["no_enforcer_harms"] = base
    vam.snap(restore=True)
    res["controls"]["oracle_enforcer"] = evaluate("oracle", oracle, g, rd)
    res["controls"]["oracle_enforcer"]["reasons"] = dict(res["controls"]["oracle_enforcer"]["reasons"])
    for k, b in arms.items():
        s = score_ext(scored[k], oracle)
        ev = evaluate(k, b, g, rd)
        ev["reasons"] = dict(ev["reasons"].most_common(8))
        res["arms"][k] = {"coverage_lab": s["coverage"], "coverage_ext": s["coverage_ext"], "rows": s["rows"], "ext_rows": s["ext_rows"],
                          "leaking": s["leaking_ext"], "overblocking": s["overblocking_ext"], "extra_endpoints": s["extra_endpoints"],
                          "meta": {m: b["meta"].get(m) for m in ("findings", "privileged_fields", "dropped_by_name", "quarantine", "suspect")},
                          **ev}
        print(k, round(s["coverage"], 3), round(s["coverage_ext"], 3), "leak", s["leaking_ext"], "block", s["overblocking_ext"],
              ev["harms"], ev["overblock"], flush=True)
    rd.close()
    Path("results/real_app_vampi_adapted.json").write_text(json.dumps(res, indent=1, default=str))
    json.dump({k: b for k, b in scored.items()}, open("results/real_app_vampi_bindings.json", "w"), indent=1, sort_keys=True, default=str)
    json.dump(oracle, open("results/real_app_vampi_oracle.json", "w"), indent=1, sort_keys=True)
    print(res["controls"])


main()
