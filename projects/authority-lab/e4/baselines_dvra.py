"""As-is scores of the earlier arms on the third app (before any change): the lab's LEARN-T/C/TC, and the VAmPI-adapted versions
from e3 run unchanged. python3 -m e4.baselines_dvra"""

import ast
import json
import traceback
from pathlib import Path

from e3 import learner_c_flask as LCF
from e3 import shim
from e3.oracle import score_ext
from e4.apps_dvra import DvraApp
from lab.learner import DEFENDED, HARDENED, learn
from lab.learner_c import learn_code
from lab.learner_tc import combine


def main():
    app = DvraApp()
    rec, _ = app.records(1)
    oracle = app.oracle()
    src = "\n".join(app.sources().values())
    arms = {}

    def add(name, fn):
        try:
            b = fn()
            b.setdefault("public", [])
            arms[name] = {k: v for k, v in score_ext(b, oracle).items() if k in ("coverage", "coverage_ext", "leaking_ext", "overblocking_ext")}
            arms[name]["learned_endpoints"] = len(b["endpoints"])
        except Exception:
            arms[name] = {"crashed": traceback.format_exc().splitlines()[-1]}
    add("lab LEARN-T hardened", lambda: learn(rec, HARDENED))
    add("lab LEARN-T defended", lambda: learn(rec, DEFENDED))
    code = {}
    add("lab LEARN-C", lambda: code.setdefault("b", learn_code(src, "", src)))
    add("lab LEARN-TC", lambda: combine(code["b"], rec))
    add("VAmPI-adapted LEARN-T hardened", lambda: shim.learn_t(rec, HARDENED))
    add("VAmPI-adapted LEARN-T defended", lambda: shim.learn_t(rec, DEFENDED))
    trees = {f.replace("/", ".")[:-3]: ast.parse(t) for f, t in app.sources().items()}
    c2 = {}
    add("VAmPI-adapted LEARN-C", lambda: c2.setdefault("b", LCF.learn_code("", trees)))
    add("VAmPI-adapted LEARN-TC", lambda: shim.learn_tc(c2["b"], rec))
    Path("results/learn_ai_baselines_dvra.json").write_text(json.dumps(arms, indent=1))
    for k, v in arms.items():
        print(k, v)


main()
