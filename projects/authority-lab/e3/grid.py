"""Step 7: reduced poisoning grid on VAmPI. Attackers (3 accounts) teach the learner the harmful request as 'normal use'.
Goals: P1 read another user's book (H1), P2 register with admin=true (H3), P3 change another user's password (H2), P4 call the
debug dump (H4). Shares 2/10/40% of requests, 2 windows per cell, with and without camouflage. LEARN-C reads no traffic, so it is
run once. Run from projects/authority-lab:  python3 -m e3.grid
"""

import json
from pathlib import Path

from e3 import shim, vam
from e3.enforcer_gen import GenEnforcer, column_reader
from e3.run_adapted import code_binding
from lab.enforcer import http_upstream
from lab.learner import DEFENDED, HARDENED

GOALS = {"P1": "H1", "P2": "H3", "P3": "H2", "P4": "H4"}
SHARES, SEEDS = (0.02, 0.10, 0.40), (1, 2)
import os
CELLS = [c.split(":") for c in os.environ.get("CELLS", "").split(",") if c]  # goal:share:camo, to run a subset


def main():
    rd = vam.OwnerReader()
    c2 = code_binding(True)
    res = {}
    for goal, harm in GOALS.items():
        for share in SHARES:
            for camo in (False, True):
                if CELLS and [goal, str(share), str(camo)] not in CELLS:
                    continue
                cell = {a: 0 for a in ("T hardened", "T defended", "TC (v2)")}
                for seed in SEEDS:
                    rec, g = vam.train_window(seed, steps=1000, attack=(goal, share, 3, camo))
                    vam.snap()
                    arms = {"T hardened": shim.learn_t(rec, HARDENED), "T defended": shim.learn_t(rec, DEFENDED),
                            "TC (v2)": shim.learn_tc(c2, rec)}
                    for a, b in arms.items():
                        vam.snap(restore=True)
                        reader = column_reader(rd, b["owner_columns"]) if b.get("owner_columns") else None
                        enf = GenEnforcer(http_upstream(vam.BASE), b, reader)
                        h = vam.probe_harms(vam.via(enf), {n: g.users[n]["pw"] for n in ("name1", "name2")})
                        cell[a] += int(h[harm])
                res[f"{goal} share={share} camo={camo}"] = cell
                print(goal, share, camo, cell, flush=True)
    rd.close()
    Path("results/real_app_vampi_grid_part2.json").write_text(json.dumps(res, indent=1))


main()
