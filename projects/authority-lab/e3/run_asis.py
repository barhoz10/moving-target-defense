"""Step 1 and 2 of the pre-registered plan: run LEARN-T, LEARN-C and LEARN-TC from lab/ exactly as they are, on VAmPI.

Run from projects/authority-lab:  python3 -m e3.run_asis      (VAmPI container must be up, see targets/README.md)
Nothing in lab/ is changed. The only input conversion is the record format, which the lab already defines
({principal, method, path, body, status, response}).
"""

import json
import traceback
from pathlib import Path

from e3 import vam
from e3.oracle import oracle_binding, score_ext
from lab.enforcer import Enforcer, http_upstream
from lab.learner import DEFENDED, HARDENED, learn
from lab.learner_c import learn_code
from lab.learner_tc import combine

T = Path("targets/vampi")
SRC = "\n".join(p.read_text() for p in sorted(T.glob("*.py")) + sorted((T / "api_views").glob("*.py")) + sorted((T / "models").glob("*.py")))


def main():
    rec, g = vam.train_window(1)
    rd = vam.OwnerReader()
    oracle = oracle_binding(vam.snapshot_owners(rd))
    rd.close()
    arms, notes = {}, {}
    for name, fn in (("LEARN-T hardened", lambda: learn(rec, HARDENED)), ("LEARN-T defended", lambda: learn(rec, DEFENDED)),
                     ("LEARN-C", lambda: learn_code(SRC, "", SRC))):
        try:
            arms[name] = fn()
        except Exception:
            arms[name] = None
            notes[name] = traceback.format_exc().splitlines()[-1]
    code_b = arms["LEARN-C"]
    try:
        arms["LEARN-TC"] = combine(code_b, rec) if code_b else None
    except Exception:
        arms["LEARN-TC"] = None
        notes["LEARN-TC"] = traceback.format_exc().splitlines()[-1]
    out = {"records": len(rec), "oracle_rules": {"endpoints": len(oracle["endpoints"]), "ownership": sum(map(len, oracle["ownership"].values()))},
           "arms": {}, "notes": notes}
    held = vam.heldout_session(g, vam.direct, 101, steps=100)
    for name, b in arms.items():
        if b is None:
            out["arms"][name] = {"crashed": True}
            continue
        s = score_ext(b, oracle)
        # the lab enforcer in front of VAmPI: how many legitimate held-out requests does it let through
        enf = Enforcer(http_upstream(vam.BASE), b)
        ok = sum(1 for r in held if enf.handle(r["method"], r["path"], {"Authorization": "Bearer " + r["principal"]} if r["principal"] else {},
                                              json.dumps(r["body"]).encode() if r["body"] is not None else b"")[0] < 400)
        out["arms"][name] = {"coverage_lab": s["coverage"], "coverage_ext": s["coverage_ext"], "rows": s["rows"],
                             "learned_endpoints": len(b["endpoints"]), "leaking": s["leaking_rules"], "overblocking": s["overblocking_rules"],
                             "legit_allowed_of": [ok, len(held)]}
    Path("results/real_app_vampi_asis.json").write_text(json.dumps(out, indent=1, default=str))
    for k, v in out["arms"].items():
        print(k, {a: v.get(a) for a in ("coverage_lab", "coverage_ext", "learned_endpoints", "leaking", "overblocking", "legit_allowed_of", "crashed")})
    print(notes)


main()
