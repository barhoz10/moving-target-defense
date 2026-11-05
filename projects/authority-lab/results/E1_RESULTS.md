# E1 results: can agents use a freshly generated language?

138 runs from `results/e1_runs.jsonl`. Pass lines were set before running (`docs/authority-shaped-interfaces.md`, E1).

| Backend | Model | Runs | Estimated cost | Verdict |
|---|---|---|---|---|
| claude-cli | haiku | 138 | $0.18 | pass |

## haiku (claude-cli)

| | Original API | Generated languages |
|---|---|---|
| Runs | 18 | 120 |
| Task success | 18/18 = 100% (95% CI 82%–100%) | 120/120 = 100% (95% CI 97%–100%) |
| Mean tokens per successful run | 13,682 | 15,711 |
| Mean requests per run | 2.3 | 2.6 |
| Median attempts to first valid call | 1.0 | 1.0 |
| Invalid requests (total) | 0 | 1 |
| Calls to operations not in the description (ghost verbs) | – | 0 |
| Refusals | 0 | 0 |
| Estimated cost | $0.02 | $0.16 |

By family: form_header 30/30, line_text 30/30, rest_paths 30/30, rpc_json 30/30

By task (original / generated): T1 3/3 · 20/20, T2 3/3 · 20/20, T3 3/3 · 20/20, T4 3/3 · 20/20, T5 3/3 · 20/20, T6 3/3 · 20/20

Pass lines: success ratio ≥ 95%: 1.00 (pass); token overhead ≤ 30%: not comparable on this backend (n/a); median first valid call ≤ 3: 1.0 (pass)

