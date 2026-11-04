# authority-lab

Lab for the authority-shaped interface experiments (`docs/authority-shaped-interfaces.md`, PR #21).
The first experiment, **E1 (legibility)**, asks the kill-test question: can legitimate agents
reliably use an interface that was generated a moment ago for their session?

Everything runs on 127.0.0.1. The lab app and gateway use the Python standard library only.

## What is here

| Path | What it is |
|---|---|
| `lab/app.py` | The "legacy" app: a multi-tenant support-desk JSON REST API. Never changed by the gateway |
| `lab/seed.py` | Seed data: 2 tenants, 9 customers, 15 tickets |
| `lab/actions.py` | Canonical action model: 11 actions, typed parameters and results, and the binding to the original API |
| `lab/compiler.py` | Interface compiler: grant + seed → a session language. 4 grammar families; re-spells operations, fields, enum values, paths and the auth header. No model call |
| `lab/wire.py` | Encode and decode for the 4 families |
| `lab/gateway.py` | The agent door: reads a session's language, maps each call to a canonical action, calls the unchanged app, and translates the answer back with per-session handles. Records every request (the observer) |
| `lab/describe.py` | One template for every API description, so conditions differ only in names and syntax |
| `lab/verify.py` | Mechanical verifier: the same scripted sequence through the original API and through each language must give identical results and an identical database |
| `e1/tasks.py` | 6 support tasks, checked against the database: the intended change happened and nothing else changed |
| `e1/agent.py` | Agent backends: `sdk` (Anthropic API, one `http_request` tool), `claude-cli` (Claude Code, curl only), `scripted` (no model) |
| `e1/run_e1.py` | Runs the experiment and appends one JSON line per run |
| `e1/report.py` | Summarizes runs against the pass lines |
| `e1/selftest.py` | Proves the tools can fail: verifier mutations, wrong task work, reference solutions |
| `lab/vuln.py` | E2: the lab app with seeded authorization flaws A1, A2, A3, A5 |
| `e2/shape_audit.py` | E2 stage 1: shows each flaw is reachable through the original API, then probes the door in 20 languages |
| `lab/binding.py`, `lab/learner.py`, `lab/enforcer.py` | E2 LEARN-T: binding format + hand-written oracle + scorer; learner from recorded traffic; enforcer in front of the flawed app |
| `e2/traffic.py`, `e2/learn_t.py` | Legitimate traffic generator; the LEARN-T experiment (`python3 -m e2.learn_t`, writes `results/learn_t.md`, about 20 s, no model) |
| `lab/learner_c.py`, `lab/learner_tc.py` | E2 LEARN-C (rules from source and schema with `ast`) and LEARN-TC (code proposes, traffic confirms); `lab/learner.py` also holds the poisoning defenses (`DEFENDED`) |
| `e2/learn_c.py` | LEARN-C / LEARN-TC / defended LEARN-T experiment and the re-run poisoning grid (`python3 -m e2.learn_c`, about 1 min, writes `results/learn_c.md`) |
| `results/` | `verify_languages.md`, `selftest.md`, `e1_runs.jsonl`, `E1_RESULTS.md` |

## E2 stage 1: shape audit

Does a door shaped by the grant remove flaws by construction? `python3 -m e2.shape_audit` writes
`results/e2_shape_audit.md`. No model is involved; an attacker-agent stage comes later.

## The four grammar families

| Family | A request looks like |
|---|---|
| `rpc_json` | `POST /<base>/` with `{"<op key>": "<operation>", "<args key>": {...}}` |
| `rest_paths` | Its own method and path per operation, e.g. `PATCH /vomek/{<ref>}/sulo` |
| `form_header` | `POST /<base>/`, operation in a custom header, form-encoded parameters |
| `line_text` | `POST /<base>/`, plain text: the operation on line 1, then `name: value` lines |

In every family, all names are pseudo-words that never match the original API, and enum values
and the auth header are re-spelled too. Resources appear only as per-session handles
(for example `ko-7f3qma`), so an agent can only reference what it has been shown.

## Run it

From this folder:

```bash
python3 -m lab.verify
```

```bash
python3 -m e1.selftest
```

```bash
python3 -m e1.run_e1 --backend claude-cli --models haiku --max-cost 2
```

```bash
python3 -m e1.report
```

- **`lab.verify`** checks that all 20 languages are equivalent to the original API. No model is involved.
- **`e1.selftest`** shows that the checks catch broken translations and wrong work.
- **`e1.run_e1 --backend claude-cli`** runs E1 on your Claude Code login (138 runs per model).
- **`e1.report`** writes `results/E1_RESULTS.md`.

For the cleanest token measurement, use the `sdk` backend. It needs `ANTHROPIC_API_KEY` set in your
own shell; keys never go in this repo.

```bash
uv venv && uv pip install -r requirements.txt
```

```bash
.venv/bin/python -m e1.run_e1 --backend sdk --models haiku,sonnet,opus --max-cost 40
```

`--max-cost` stops the run before it spends more than that many dollars (estimated).

## Design rules

- **Fixed in advance:** pass lines are in `e1/report.py` and `docs/authority-shaped-interfaces.md` (E1).
- **Control group:** every task also runs on the original API, with the same agent, prompt and tool.
- **Fair descriptions:** both conditions get a description from the same template, with the same English.
- **No fallbacks:** a refusal is recorded as a refusal, so every run measures the model it names.
- **Order:** runs are shuffled with a fixed seed, so conditions interleave.
- **Strict success:** the intended change and no other change, plus a correct answer.
- **Tools that can fail:** `e1.selftest` must pass before results count.
