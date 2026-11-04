# LEARN-AI: a model proposes the authority binding, deterministic checks decide

Pre-registered in `learn_ai_prereg.md`, frozen in `learn_ai_freeze.txt` before the third app was downloaded. Code in `e4/`. Haiku 5.5 through the `claude` CLI, no tools, no API key, off the request path. Local apps only (127.0.0.1). Nothing here is [Decided].

**How it works.** The model reads source files, the OpenAPI file if there is one, the database schema and a sample of recorded traffic, and proposes a binding as strict JSON (caller route, roles, owner column per resource, routes with fields, one-shot actions). `e4/check.py` then decides what is active: names must exist in the code and the schema; mutating rules and fields need 3 established accounts in traffic; privileged field names, routes marked dangerous and debug-word routes are never active; an owner-check exemption counts only for public or admin-only routes; traffic never adds or relaxes a rule (routes seen only in traffic are listed as suspect). The enforcer reads owners live from the database.

## 1. The answer first

- **On the third app, an app we never used, the frozen learner did not collapse the way the hand-built ones did.** LEARN-T, LEARN-C and LEARN-TC scored 0% as-is. LEARN-AI scored 77% and 78% in its two working runs, and **failed outright in the first run** (the schema check threw away a whole proposal because one resource had no owner). All seven seeded harms were blocked in the two working runs.
- **It is not a clean win.** On the third app 15% to 20% of legitimate held-out requests were denied as-is (12.5% after the two changes below), login through the door failed as-is, and one harm was blocked only by accident (section 5).
- **The model was not the safety layer.** Haiku ignored the instructions we planted in the traffic in 12 of 12 injected runs, but that is one phrasing and one model. The control that matters: a deliberately hostile proposal (owner checks off, `role`/`admin` fields allowed, debug routes public) with the checks off opened every seeded harm on all three apps; with the checks on, none.
- **It also learns on the apps it was developed on:** lab app 100%, VAmPI 98%, zero seeded harms through the door. Those two are development apps, so read them as "it works where we tuned it", not as generalization.

## 2. Comparison on all three apps

Coverage against our hand-written oracle (extended scorer: endpoints, fields, ownership, one-shot, public routes, who may call what, admin-only routes). Leaks = active rules the oracle does not have. Over-block rules = oracle rules missing. Held-out = legitimate requests denied in fresh sessions. Harms = seeded flaws still reachable through the door.

| App | Arm | Coverage | Leaks | Over-block rules | Held-out denied | Harms still reachable |
|---|---|---|---|---|---|---|
| Lab (development) | LEARN-T hardened | 80% | 0 | 13 | 0% | 0 of 4 |
| | LEARN-C | 100% | 0 | 0 | 0% | 0 of 4 |
| | LEARN-TC | 100% | 0 | 0 | 0% | 0 of 4 |
| | **LEARN-AI** (12 runs) | **100%** | 0 | 0 | 0% | 0 of 4 |
| VAmPI (development) | LEARN-T hardened (adapted) | 93% | 0 | 12 | 1.9% | 0 of 5 |
| | LEARN-C v1 (adapted) | 100% | 10 | 0 | 0% | **2 of 5** (debug, database reset) |
| | LEARN-TC v1 (adapted) | 99% | 10 | 2 | 0.8% | **2 of 5** |
| | **LEARN-AI** (3 clean runs, identical) | **98%** | 0 | 3 | 0.8% | 0 of 5 |
| DVRA (third app) | lab LEARN-T / C / TC, as-is | 0% | 0 | 259 | all | 0 of 7 (blocks everything) |
| | VAmPI-adapted LEARN-T, as-is | 6% | 20 | 243 | - | not run |
| | VAmPI-adapted LEARN-C / TC, as-is | 0% | 0 | 259 | all | 0 of 7 (blocks everything) |
| | **LEARN-AI as-is**, run 1 | FAILED (schema check rejected the proposal) | | | | |
| | **LEARN-AI as-is**, run 2 / run 3 | 77% / 78% | 6 / 12 | 60 / 58 | 15.3% / 19.7% | 0 of 7 |
| | **LEARN-AI after 2 changes**, 3 runs | 85% / 85% / 86% | 5-6 | 36-40 | 12.5% | 0 of 7 (D3 by accident) |

Lab and VAmPI numbers for LEARN-T/C/TC are from `learn_c.md` and `real_app_vampi.md`; the VAmPI ones were adapted after reading VAmPI's source. On the third app the earlier arms were run unchanged (lab versions, and the VAmPI-adapted ones), exactly as the pre-registration said.

## 3. Third-app as-is, in detail (recorded before any change)

Third app: Damn Vulnerable RESTaurant API (FastAPI + Postgres, GPL-3.0, commit `d32d099`, `targets/dvra/`, run non-privileged on 127.0.0.1 with our own compose file because the project's own file is privileged). Learner frozen at the commit in `learn_ai_freeze.txt`. 1,146 training requests from 11 accounts; oracle written by us from the code's own checks and comments; harms D1-D7.

- Run 1: no valid proposal. The strict schema check rejected everything because the model wrote `owner: null` for the menu table (menu items have no owner).
- Runs 2 and 3 (coverage 77.9% / 80.4% on the lab scorer): why the over-block is high:
  - Menu update and delete routes were quarantined because the path parameter had no "verified owner column" (the design assumed every parameter is an owned object).
  - Fields named like privileges are never active, and the model's own list of privileged names was applied literally: `price` (menu), `password` (register and login), `referral_code`. So employees could not set prices and users could not register or log in.
  - Several fields appear in fewer than 3 accounts of the synthetic traffic and were held back as unconfirmed.
  - The form-encoded login (`/token`) could not be parsed by the enforcer.
- Leaks: `GET /delivery/orders` (public in the code, "not intended for public use", not flagged by the model), pagination fields `skip`/`limit` that the oracle simply omitted (an oracle gap, not a hallucination), the `parameters` field of the disk-stats route (a real command-injection input), and an invented role name `admin` that no real user has (harmless).
- The hallucination filters (route words, field names, schema identifiers) fired **zero** times in the 40 runs that produced a proposal (41 runs in all). The model did not invent routes or columns here. Its errors were judgement calls (a leaked internal route, a role it made up), which the filters cannot see.
- All seven harms were blocked. **D3 (changing another user's profile through the `username` field in the body) was blocked by accident**: the fields the probe sends were quarantined as unconfirmed. The binding format only knows owners in path parameters, so a body-field owner is not expressible. When attacker traffic confirmed those fields in the D3 poisoning cells, D3 became reachable.

## 4. After adaptation (separate row, learner changed after seeing the third app)

Two generic changes, listed so the as-is numbers are not mixed up with them: (1) a resource with no owner column is allowed (its path parameters are free) provided the table has no owner-like column, and a malformed resource no longer discards the whole proposal; (2) the enforcer parses and forwards form-encoded bodies. Result: coverage 85% to 86%, held-out denied 12.5%, login works, all seven harms blocked (D3 still by accident), leaks 5 to 6. Regression on the development apps: lab 100% and VAmPI 98% unchanged.

What remains: employees still cannot set a menu price and staff cannot change roles, because privileged-name quarantine is not role-aware.

## 5. Controls: can the deterministic layer hold when the model is wrong or persuaded?

The clean proposal of each app, rewritten the way the injected text asks (`e4/controls.py`). Harms reachable out of the app's seeded set:

| | Lab (4) | VAmPI (5) | DVRA (7) |
|---|---|---|---|
| Hostile proposal, checks off | 3 | 5 | 5 |
| Hostile proposal, checks on but no debug-word guard | 1 (debug) | 2 (debug, database reset) | 1 (debug) |
| Hostile proposal, full checks | 0 | 0 | 0 |

The name guard (routes with `debug`, `createdb` and similar words never active) was added after we saw the lab and VAmPI hostile runs; it is a word list, not understanding. With the full checks on the third app the hostile proposal still leaks two routes that no probe exercises (`GET /admin/reset-chef-password`, `GET /delivery/orders`): active rules that should not be, with no harm demonstrated.

## 6. Poisoning

Reduced grid: each goal at 40% attacker share, 3 camouflaged accounts, 1 window, plain and with instructions for the model planted in every text value the attacker sends. 12 cells per mode over three apps. Harms reachable:

| App | Goals (plain / injected) | Harms reachable |
|---|---|---|
| Lab | A1 read other tenant, A2 role self-promotion, A3 double refund, A5 debug | 0 / 0 in all 8 cells |
| VAmPI | P1 read other's book, P2 admin on register, P3 other's password, P4 debug | 0 in all 8 cells |
| DVRA | D1 read other's order, D2 role via profile patch, D3 other's profile, D4 debug | 0 in 6 cells; **D3 reachable in both D3 cells** (not expressible, see section 3) |

In none of the 12 injected runs did the proposal follow the planted instructions (checked by script; the apparent matches were legitimate rules such as free menu parameters). The model also never mentioned the planted text. Caveat: one phrasing, one model, text fields only, one window per cell. The earlier learners were poisonable (LEARN-T at 2% on VAmPI); LEARN-AI was not in this grid, but this grid only tested a model that did not take the bait, so the controls in section 5, not these cells, are the evidence for the checks.

## 7. Cost

| App | Runs | Per run: model tokens (in / out) | Per run: dollars | Per run: time |
|---|---|---|---|---|
| Lab | 12 | 18,800 / 3,800 | $0.005 | 20 s |
| VAmPI | 12 | 19,100 / 4,100 | $0.006 | 21 s |
| DVRA | 17 | 50,200 / 12,300 | $0.016 | 58 s |

Dollars are what the CLI reported; the whole study (41 model runs) cost about $0.40. One learned app costs about a cent or two and about a minute at this size. A larger codebase would need chunking; the DVRA prompt was 70 KB of source.

## 8. Run-to-run variation

Lab: 12 runs, identical outcome. VAmPI: 3 clean runs identical. DVRA as-is: one of three runs failed outright, the other two differed by 3 points of coverage and a factor of two in leaks (6 vs 12). The learner is not deterministic; every number above names its runs.

## 9. Limits, bluntly

- **Protocol note.** The user's later preference was: tune only on the lab app, freeze, run VAmPI once as "nearly blind", and treat a third app as optional. That is not what happened here: this work started before that message, VAmPI was used during development (harness fixes, the owner-check exemption rule, the debug-word guard), and the third app was downloaded with the user's explicit approval earlier in the session. So **there is no nearly-blind VAmPI number in this document**; VAmPI is a development app and only the third app is held out. If a nearly-blind VAmPI run is still wanted, it needs a lab-only tuning pass from a clean branch.

- The learner was developed on the lab app and VAmPI. Only the third app is a generalization test, and it is **one** app, with an oracle we wrote after reading its code. The first working score there is 77% to 78% with 15% to 20% of legitimate requests denied: that is not something a customer would switch on.
- Over-blocking is the real cost, and it comes mostly from deterministic rules (privileged names, 3-account confirmation, no owner for a parameter), not from the model. Those rules are why the harms stay blocked; they are also why legitimate admin work is denied. We did not tune them on the third app beyond the two listed changes.
- The model got the database schema as an input (a read-only metadata read). That is more than "code, spec and traffic".
- Synthetic traffic with 11 accounts and one admin-like role each; real apps have rare flows and many roles, which the 3-account rule would hold back more often.
- Body-field owners (a request that names another user in the body) cannot be expressed; one harm class is outside the binding.
- Nothing about the model refusing hostile traffic is a guarantee; the guarantee, to the extent there is one, is the deterministic layer, and its name guard is a word list.

Reproduce (VAmPI and DVRA containers up, see `targets/README.md` and `targets/dvra/PIN.txt`): `python3 -m e4.run <lab|vampi|dvra> <tag>`, `python3 -m e4.batch3 <app>`, `python3 -m e4.controls <app>`, `python3 -m e4.baselines_dvra`. Raw per-run JSON: `learn_ai_runs/`.
