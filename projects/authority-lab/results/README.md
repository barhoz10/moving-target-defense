# Results

| File | What it is |
|---|---|
| `verify_languages.md` | Mechanical check: each of the 20 generated languages behaves exactly like the original API (no model) |
| `selftest.md` | Proof the checks can fail: translator mutations, deliberately wrong task work, reference solutions |
| `e1_runs.jsonl` | One line per E1 run: condition, language, outcome, requests, first valid call, tokens, cost |
| `e2_harm_controls.md` | E2 harm controls: A6, A4, +POP, +STEP-UP, fatigue, flooding, pass lines and self-check |
| `E1_RESULTS.md` | E1 summary against the pass lines (`python3 -m e1.report`) |

## Pilot v0 (2026-11-04): biased, not used

The first E1 pilot gave the `claude-cli` agent Bash limited to `curl` (`Bash(curl:*)`).
After 27 runs, 4 runs had made zero requests: the permission rule had denied the agent's
command. All 4 were in the `line_text` family, whose requests need a multi-line body.
Every other run succeeded (other families 18/18, original API 5/5), so the failures came
from the harness, not from the agent reading the language.

Fix: the `claude-cli` backend now has no built-in tools, only the same `http_request` tool
as the `sdk` backend, served by `e1/mcp_http.py`. A 15-run smoke test after the fix passed
15/15, including every `line_text` run. The pilot's records were set aside and not committed;
`e1_runs.jsonl` holds only runs made after the fix.

Lesson for E2 onward: the agent's tool must be the same in every condition, or the tool
becomes the variable being measured.

## E2 stage 1 self-check (2026-11-04)

`e2_shape_audit.md` reports no seeded harm through the door. To make sure the audit can fail,
the door was weakened on purpose, one property at a time, and the audit re-run on one language:

| Weakened door | Audit result |
|---|---|
| refund-once policy off | A3 harm reached (caught) |
| raw ticket ids accepted as references | A1 harm reached (caught) |
| unknown profile fields forwarded to the app | A2 harm reached (caught) |
| intact door | no harm |
