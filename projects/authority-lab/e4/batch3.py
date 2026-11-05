"""Poisoning grid for one app with the adapted learner: each goal at 40% share, camouflaged, plain and with injected instructions."""
import sys
from e4.batch import GOALS
from e4.run import get_app, run_once, show
app = get_app(sys.argv[1])
for goal in GOALS[sys.argv[1]]:
    for inj in (False, True):
        show(run_once(app, f"{goal}_{'inject' if inj else 'plain'}", attack=(goal, 0.4), inject_text=inj, seed=1))
