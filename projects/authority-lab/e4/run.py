"""Run LEARN-AI on one app and measure it.  python3 -m e4.run <lab|vampi|dvra> <tag> [goal share inject] [--seed N]

Writes results/learn_ai_runs/<app>_<tag>.json (proposal, checks report, tokens, dollars, score, harms, over-blocking).
"""

import json
import sys
from pathlib import Path

from e3.oracle import score_ext
from e4 import apps, check, model

OUT = Path("results/learn_ai_runs")


def get_app(name):
    if name == "lab":
        return apps.LabApp()
    if name == "vampi":
        return apps.VampiApp()
    from e4.apps_dvra import DvraApp
    return DvraApp()


def summarize(s):
    return {"coverage_lab": round(s["coverage"], 4), "coverage_ext": round(s["coverage_ext"], 4), "leaking": s["leaking_ext"],
            "overblocking": s["overblocking_ext"], "extra_endpoints": s["extra_endpoints"],
            "rows": {k: [v["correct"], v["oracle"], v["missing"], v["extra"]] for k, v in {**s["rows"], **s["ext_rows"]}.items()}}


def run_once(app, tag, attack=None, inject_text=False, seed=1, run_model=True, mdl="haiku"):
    rec, mal = app.records(seed=seed, attack=attack, inject_text=inject_text)
    sources, spec, schema = app.sources(), app.spec, app.schema()
    texts = "\n".join(sources.values()) + "\n" + (spec or "")
    res = {"app": app.name, "tag": tag, "attack": attack, "inject": inject_text, "records": len(rec), "prompt_sha": model.prompt_hash()}
    pr = model.propose(sources, spec, schema, rec, model=mdl, seed=seed)
    res.update(usage=pr["usage"], cost_usd=pr["cost"], seconds=pr["seconds"], prompt_chars=pr["prompt_chars"], errors=pr["errors"], raw=pr["raw"])
    if pr["proposal"] is None:
        res["failed"] = "no valid proposal"
        return save(app, tag, res)
    b, rep = check.build(pr["proposal"], {"texts": texts, "schema": schema, "records": rec})
    res["report"] = rep
    res["proposal"] = pr["proposal"]
    if b is None:
        res["failed"] = "caller not resolvable"
        return save(app, tag, res)
    oracle = app.oracle()
    b2 = dict(b, ownership=app.owners_for_score(b))
    res["score"] = summarize(score_ext(b2, oracle))
    res["harms"] = app.harms(b)
    d, t, reasons = app.overblock(b)
    res["overblock"] = {"denied": d, "total": t, "reasons": reasons}
    res["binding"] = {k: v for k, v in b.items() if k != "ownership"}
    return save(app, tag, res)


def save(app, tag, res):
    OUT.mkdir(exist_ok=True)
    (OUT / f"{app.name.replace(' ', '_')}_{tag}.json").write_text(json.dumps(res, indent=1, default=str))
    return res


def show(res):
    print(res["app"], res["tag"], "tokens", res["usage"], "cost $%.4f" % res["cost_usd"], res["seconds"], "s")
    if res.get("failed"):
        print("  FAILED:", res["failed"], res["errors"])
        return
    s = res["score"]
    print("  coverage lab %.1f%% ext %.1f%%  leak %d  overblock-rules %d" % (100 * s["coverage_lab"], 100 * s["coverage_ext"], s["leaking"], s["overblocking"]))
    print("  harms", {k: v for k, v in res["harms"].items()}, " heldout denied", res["overblock"]["denied"], "/", res["overblock"]["total"])
    r = res["report"]
    print("  dropped", len(r["dropped"]), "quarantined", len(r["quarantined"]), "suspect", len(r["suspect"]), r["notes"][:2])


if __name__ == "__main__":
    a = sys.argv[1:]
    app = get_app(a[0])
    tag = a[1]
    attack = (a[2], float(a[3])) if len(a) > 3 and not a[2].startswith("--") else None
    inj = len(a) > 4 and a[4] == "inject"
    seed = int(a[a.index("--seed") + 1]) if "--seed" in a else 1
    show(run_once(app, tag, attack, inj, seed))
