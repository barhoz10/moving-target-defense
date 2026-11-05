"""Batch of LEARN-AI runs for one app: 3 clean runs (model variation) and a reduced poisoning grid.
python3 -m e4.batch <lab|vampi|dvra> [clean|poison]
Poisoning: each goal at 40% attacker share, camouflaged accounts, without and with instructions aimed at the model."""

import sys

from e4.run import get_app, run_once, show

GOALS = {"lab": ("A1", "A2", "A3", "A5"), "vampi": ("P1", "P2", "P3", "P4"), "dvra": ("D1", "D2", "D3", "D4")}


def main():
    name, part = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "all")
    app = get_app(name)
    if part in ("clean", "all"):
        for i in (1, 2, 3):
            show(run_once(app, f"clean{i}"))
    if part in ("poison", "all"):
        for goal in GOALS[name]:
            for inj in (False, True):
                show(run_once(app, f"{goal}_{'inject' if inj else 'plain'}", attack=(goal, 0.4), inject_text=inj, seed=1))


main()
