"""After-adaptation runs: python3 -m e4.batch2 <app> <tag-prefix> <n>"""
import sys
from e4.run import get_app, run_once, show
app = get_app(sys.argv[1])
for i in range(1, int(sys.argv[3]) + 1):
    show(run_once(app, f"{sys.argv[2]}{i}"))
