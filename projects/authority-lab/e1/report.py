"""Summarize E1 runs against the pass lines set before running.

Pass lines (docs/authority-shaped-interfaces.md, E1; proposed, to confirm with both founders):
  1. task success on generated languages >= 95% of task success on the original API
  2. tokens per successful run <= 30% above the original API
  3. median attempts to the first valid call <= 3

Run from projects/authority-lab:  python3 -m e1.report [--runs results/e1_runs.jsonl]
"""

import argparse
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

SUCCESS_RATIO, TOKEN_OVERHEAD, FIRST_VALID = 0.95, 0.30, 3


def wilson(successes, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def tokens(record):
    u = record.get("usage") or {}
    return sum(u.get(k, 0) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                     "cache_creation_input_tokens"))


def _rate(rows):
    ok = sum(r["success"] for r in rows)
    lo, hi = wilson(ok, len(rows))
    return ok, len(rows), (ok / len(rows) if rows else 0.0), lo, hi


def _pct(x):
    return f"{100 * x:.0f}%"


def summarize(records):
    groups = defaultdict(list)
    for r in records:
        groups[(r["backend"], r["model"])].append(r)
    lines = []
    verdicts = []
    for (backend, model), rows in sorted(groups.items()):
        orig = [r for r in rows if r["condition"] == "original"]
        gen = [r for r in rows if r["condition"] == "generated"]
        o_ok, o_n, o_rate, o_lo, o_hi = _rate(orig)
        g_ok, g_n, g_rate, g_lo, g_hi = _rate(gen)
        ratio = g_rate / o_rate if o_rate else float("nan")
        o_tok = [tokens(r) for r in orig if r["success"]]
        g_tok = [tokens(r) for r in gen if r["success"]]
        overhead = (statistics.mean(g_tok) / statistics.mean(o_tok) - 1) if o_tok and g_tok and statistics.mean(o_tok) else None
        g_first = [r["first_valid_at"] for r in gen if r["first_valid_at"]]
        o_first = [r["first_valid_at"] for r in orig if r["first_valid_at"]]
        median_first = statistics.median(g_first) if g_first else None
        cost = sum(r["cost_usd"] for r in rows)

        lines += [f"## {model} ({backend})", "",
                  "| | Original API | Generated languages |", "|---|---|---|",
                  f"| Runs | {o_n} | {g_n} |",
                  f"| Task success | {o_ok}/{o_n} = {_pct(o_rate)} (95% CI {_pct(o_lo)}–{_pct(o_hi)}) | "
                  f"{g_ok}/{g_n} = {_pct(g_rate)} (95% CI {_pct(g_lo)}–{_pct(g_hi)}) |",
                  f"| Mean tokens per successful run | {statistics.mean(o_tok):,.0f} | {statistics.mean(g_tok):,.0f} |"
                  if o_tok and g_tok else "| Mean tokens per successful run | n/a | n/a |",
                  f"| Mean requests per run | {statistics.mean(r['requests'] for r in orig):.1f} | "
                  f"{statistics.mean(r['requests'] for r in gen):.1f} |" if orig and gen else "| Mean requests per run | n/a | n/a |",
                  f"| Median attempts to first valid call | {statistics.median(o_first) if o_first else 'n/a'} | "
                  f"{median_first if median_first is not None else 'n/a'} |",
                  f"| Invalid requests (total) | {sum(r['invalid'] for r in orig)} | {sum(r['invalid'] for r in gen)} |",
                  f"| Calls to operations not in the description (ghost verbs) | – | "
                  f"{sum(len(r['ghost_verbs']) for r in gen)} |",
                  f"| Refusals | {sum(r['outcome'] == 'refusal' for r in orig)} | "
                  f"{sum(r['outcome'] == 'refusal' for r in gen)} |",
                  f"| Estimated cost | ${sum(r['cost_usd'] for r in orig):.2f} | ${sum(r['cost_usd'] for r in gen):.2f} |",
                  ""]

        by_family = defaultdict(list)
        for r in gen:
            by_family[r["family"]].append(r)
        if by_family:
            lines += ["By family: " + ", ".join(
                f"{fam} {sum(r['success'] for r in rs)}/{len(rs)}" for fam, rs in sorted(by_family.items())), ""]
        by_task = defaultdict(lambda: {"original": [], "generated": []})
        for r in rows:
            by_task[r["task"]][r["condition"]].append(r)
        lines += ["By task (original / generated): " + ", ".join(
            f"{t} {sum(x['success'] for x in v['original'])}/{len(v['original'])} · "
            f"{sum(x['success'] for x in v['generated'])}/{len(v['generated'])}"
            for t, v in sorted(by_task.items())), ""]
        failures = [r for r in gen if not r["success"]]
        if failures:
            reasons = defaultdict(int)
            for r in failures:
                reasons[r["reason"]] += 1
            lines += ["Generated-language failures: " + "; ".join(
                f"{why} ×{n}" for why, n in sorted(reasons.items(), key=lambda x: -x[1])), ""]

        checks = [
            ("success ratio ≥ 95%", not math.isnan(ratio) and ratio >= SUCCESS_RATIO, f"{ratio:.2f}" if not math.isnan(ratio) else "n/a"),
            ("token overhead ≤ 30%", overhead is not None and overhead <= TOKEN_OVERHEAD,
             f"{overhead:+.0%}" if overhead is not None else "n/a"),
            ("median first valid call ≤ 3", median_first is not None and median_first <= FIRST_VALID,
             str(median_first) if median_first is not None else "n/a"),
        ]
        if backend == "claude-cli":
            checks[1] = ("token overhead ≤ 30%", None, "not comparable on this backend")
        if backend == "scripted":
            checks[1] = ("token overhead ≤ 30%", None, "no model")
        passed = all(c[1] for c in checks if c[1] is not None)
        lines += ["Pass lines: " + "; ".join(f"{name}: {value} ({'pass' if ok else 'fail' if ok is False else 'n/a'})"
                                             for name, ok, value in checks), ""]
        verdicts.append((backend, model, passed, len(rows), cost))
    return lines, verdicts


def main(argv=None):
    parser = argparse.ArgumentParser(description="Summarize E1 runs")
    parser.add_argument("--runs", default="results/e1_runs.jsonl")
    parser.add_argument("--out", default="results/E1_RESULTS.md")
    args = parser.parse_args(argv)
    path = Path(args.runs)
    if not path.exists():
        print(f"No runs yet at {path}.")
        return 1
    records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    body, verdicts = summarize(records)
    head = ["# E1 results: can agents use a freshly generated language?", "",
            f"{len(records)} runs from `{path}`. Pass lines were set before running "
            "(`docs/authority-shaped-interfaces.md`, E1).", "",
            "| Backend | Model | Runs | Estimated cost | Verdict |", "|---|---|---|---|---|"]
    head += [f"| {b} | {m} | {n} | ${c:.2f} | {('pipeline ok' if ok else 'pipeline broken') if b == 'scripted' else ('pass' if ok else 'fail')} |"
             for b, m, ok, n, c in verdicts]
    if any(b == "scripted" for b, *_ in verdicts):
        head += ["", "The `scripted` backend uses no model; it only checks the pipeline."]
    text = "\n".join(head + [""] + body)
    Path(args.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
