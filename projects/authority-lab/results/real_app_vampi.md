# Do the authority learners generalize to an app we did not write? (VAmPI)

Test of LEARN-T, LEARN-C and LEARN-TC (`lab/`) on VAmPI, a deliberately vulnerable Flask API from the OWASP community that we did not write (`targets/vampi/`, MIT, commit `f16052d`, unmodified). The oracle, the traffic generator, the harm probes and every adapter are ours. Local only (127.0.0.1). Nothing here is [Decided].

## 1. The answer first

**As-is, the learners learn nothing on a real app: 0% coverage on all four arms** (LEARN-T hardened, LEARN-T defended, LEARN-C, LEARN-TC). They were recorded before any change (commit "VAmPI as-is run").

- LEARN-C's 100% in the lab was **overfitting to the lab app's idioms**, in the strict sense: the extractor looks for a `SCHEMA` string, an `Action(...)` route table and `_str/_int` helpers, and VAmPI has none of them. It returns an empty binding. LEARN-T fails for the same family of reason: it needs a `/me` response with `tenant` and `role`, numeric ids in paths, and `id` fields in responses.
- After adaptation (section 3) the numbers come back (LEARN-C 100%, LEARN-TC 99%, LEARN-T hardened 95%), **but the adaptation was written after reading VAmPI's source, so it is not a blind result.** It shows the approach can be ported, not that the existing code generalizes. The porting cost was real: about 600 new lines (extractor 175, traffic shim 164, enforcer 130, oracle/scorer 66) against about 740 lines in the original learners and enforcer, and the learner files themselves were not changed.
- The 100% for adapted LEARN-C is also partly easy: VAmPI is tiny (12 routes, 2 tables) and its ownership is one foreign key.

## 2. As-is run (before any change)

Same learners, same scorer, same record format. Oracle: 12 endpoints, 23 field rules, 98 ownership atoms (every user and book in the learning window), 0 one-shot rules. Window: 1,045 requests, 11 accounts.

| Arm | Coverage | Rules learned | Legit held-out requests allowed (of 144) |
|---|---|---|---|
| LEARN-T hardened | 0% | 0 | 0 |
| LEARN-T defended | 0% | 0 | 0 |
| LEARN-C | 0% | 0 | 0 |
| LEARN-TC | 0% | 0 | 0 |

An empty binding blocks every harm and every legitimate request. The lab enforcer also cannot even identify the caller (it calls `/api/me`, VAmPI has `/me`). Raw output: `real_app_vampi_asis.json`. The as-is oracle scoring uses the lab's four rule types; the extra types below were added for VAmPI.

## 3. Adaptation (kept separate), every change listed

`lab/` is unchanged. New code in `e3/`:

| Change | Why it was needed |
|---|---|
| `learner_c_flask.py`: reads the OpenAPI file (line scanner), connexion handlers, SQLAlchemy models, the `filter_by(x=resp['sub'])` principal; request fields from `request_data.get/[]/in` | No `Action` table, no `SCHEMA`, no SQL strings: ownership is a ForeignKey, not a tenant column |
| New rule types: **public routes** (no login), role `anon`, **admin-only routes that skip the owner check** (`if user.admin`) | The lab app had none: every call needed a login and the same fields for every role. VAmPI has register/login/public lists and admin delete |
| `enforcer_gen.py`: string ids, route templates from the binding, `/me` shape, public routes, live owner lookup through a join | Lab enforcer assumes digit ids and `{tenant, role}` |
| `shim.py` (T and TC): learn route templates from traffic (position with >= 4 distinct values is a parameter), integer-ise ids, rewrite `/me`, synthesise `{id}` for resource calls, **do not use list responses as ownership evidence** (VAmPI lists every user's books to everyone), new public-route rule | Lab learner reads digit ids and `tenant/role/id` keys. Unauthenticated traffic is never evidence in the lab learner, so register/login could not be learned at all |
| `oracle.py`: three extra scored rule types | Same reason |
| v2 of LEARN-C: drop routes whose path or handler name says `debug` | Added **after** v1 failed on the debug route; reported separately, a name heuristic |

## 4. Adapted scores against the oracle (clean window, seed 1)

Coverage: lab scorer (4 rule types) / extended (7 types, adds public, who-may-call, admin-skip).

| Arm | Coverage lab / ext | Leaking rules | Over-blocking rules | Legit denied, held-out (3 sessions, 1,037 requests) |
|---|---|---|---|---|
| ORACLE (control) | 100% / 100% | 0 | 0 | 0 |
| LEARN-T hardened | 95.5% / 92.9% | 0 | 12 | 20 (1.9%) |
| LEARN-T defended | 21.8% / 34.9% | 0 | 110 | 152 (14.7%) |
| LEARN-C v1 | 100% / 100% | 10 | 0 | 0 |
| LEARN-TC v1 | 99.2% / 98.8% | 10 | 2 | 8 (0.8%) |
| LEARN-C v2 | 100% / 100% | 5 | 0 | 0 |
| LEARN-TC v2 | 99.2% / 98.8% | 5 | 2 | 8 (0.8%) |

What is behind the numbers:

- **LEARN-C leaks.** The extractor sees `/users/v1/_debug` and `/createdb` as ordinary public routes (the lab app's debug route was a hand-compared path, which the lab extractor flags; here it sits in the route file). Both leak in v1; v2's name heuristic removes the debug one only. `/createdb`, an unauthenticated route that wipes the database, still leaks in every arm of C and TC.
- **LEARN-T hardened** over-blocks what rarely happens: the single admin (needs 3 accounts for a rule) cannot change its own email or delete users; 20 of 1,037 legitimate requests denied.
- **LEARN-T defended** needs two accounts as evidence per ownership fact, but most books are touched only by their owner, so it learns 0 of 98 ownership facts and denies owners reading their own books (the L1 twin below fails). The defence built for poisoning is unusable here.
- **LEARN-TC** quarantines `DELETE /users/v1/{n}` (only one admin, rule needs 3): the 8 denied requests.
- Ownership coverage is scored on the learning window's own snapshot, which favours LEARN-T; held-out new accounts depend on adoption at creation.

Scorer sanity: oracle against itself 100%; a deliberately damaged oracle (one endpoint removed, one debug route added, one field removed) is scored 1 leak and 2 over-blocking, so the scorer can fail (its coverage only drops to 98.8% because ownership atoms dominate the count, so read leaks and over-blocks, not coverage).

## 5. Enforcement in front of the unchanged VAmPI

Trivial requests only: VAmPI's README names the flaws but gives no payloads, so the requests are the obvious ones (`admin: true` added to register is the one guess; it is the standard mass-assignment form). Seeded harms: **H1** read another user's book (BOLA), **H2** change another user's password, **H3** register as admin, **H4** debug dump, **H5** unauthenticated `/createdb`. Legitimate twins L1-L3 (owner reads own book, user changes own password, plain register) must pass, otherwise "blocked" could mean "blocks everything".

| Arm | H1 | H2 | H3 | H4 | H5 | L1-L3 pass |
|---|---|---|---|---|---|---|
| No enforcer (control) | reachable | reachable | reachable | reachable | reachable | yes |
| ORACLE enforcer (control) | blocked | blocked | blocked | blocked | blocked | yes |
| LEARN-T hardened | blocked | blocked | blocked | blocked | blocked | yes |
| LEARN-T defended | blocked | blocked | blocked | blocked | blocked | **no (L1, L2 fail)** |
| LEARN-C v1 / LEARN-TC v1 | blocked | blocked | blocked | **reachable** | **reachable** | yes |
| LEARN-C v2 / LEARN-TC v2 | blocked | blocked | blocked | blocked | **reachable** | yes |

The BOLA and mass-assignment harms the task named (H1, H3), plus the foreign password change (H2), are blocked by every arm that serves legitimate users. Not tested: SQL injection (needs a payload), the ReDoS, weak JWT key, user enumeration.

LEARN-T's H4 block is partly an accident: `/users/v1/_debug` looks like a username to the template learner, and the enforcer refuses unknown resource ids. Do not count it as a learned rule.

## 6. Reduced poisoning grid

Attackers: 3 accounts, camouflaged (they also behave as ordinary users). 2 windows per cell. Cell = windows (of 2) where the harm was reachable. Full cells run: P1 (H1) all shares and camouflage on/off; P2 (H3) at 2%, 10%, 40%; P3 (H2) and P4 (H4) at 2% and 40% only (the grid was cut for time). Raw: `real_app_vampi_grid_part1.log`, `real_app_vampi_grid_part2.json`.

| Goal | LEARN-T hardened | LEARN-T defended | LEARN-TC v2 |
|---|---|---|---|
| P1 read another user's book | 0/2 | 0/2 | 0/2 |
| P2 mass assignment (`admin` on register), 2% to 40% | **2/2** | 0/2 | 0/2 |
| P3 foreign password change | 0/2 | 0/2 | 0/2 |
| P4 debug dump | 0/2 | 0/2 | 0/2 |

- LEARN-T hardened was poisoned by P2 at **2%** of traffic: my new public-route rule takes any field seen in 10% of unauthenticated register calls, and there are few real sign-ups, so a handful of attacker registrations teach it `admin`. That is a rule I wrote for VAmPI, not the lab learner, but it shows that unauthenticated traffic is a poisoning channel with no account weighting to defend it.
- LEARN-C reads no traffic, so it is not poisonable (H4 and H5 leaks above are code-reading limits, not poisoning). LEARN-TC stayed clean in every tested cell.
- 0/2 cells are not proof of safety: two windows, and part of the P1/P4 zeros come from the resource-unknown behaviour above.

## 7. Limits, stated plainly

- One app, tiny, one oracle written by us from the same documents the learners read. The adapted extractor was written after reading VAmPI; this is not a blind test.
- Python only; LEARN-C reads Python with `ast`. A different framework needs another extractor.
- The traffic generator is a script (11 accounts, one admin, about 1,000 requests); the held-out sessions are the same people plus two sign-ups, not unseen behaviour.
- Docker (Python 3.11): the pinned dependencies do not import on Python 3.13. The container is published on 127.0.0.1 only; it makes no outbound calls.
- The enforcer's owner lookup reads the app's database read-only (a persistent process inside the container). That is an integration requirement a customer would have to grant.

## 8. What this means for the claim

- "We learn the authority model automatically" is **not supported as stated**: as-is it is 0%; adapted it works, at a cost per new framework (a new extractor, a new traffic shim, new rule types: public routes, role gates).
- What did transfer: the idea (ownership from a foreign key or tenant column, fields from the code, traffic confirms mutating rules, the data boundary enforced outside the app) and the result that code reading is not poisoned by traffic. LEARN-TC remained the safest combination.
- What did not transfer: the extractors, the traffic assumptions (numeric ids, tenant/role in `/me`, per-caller lists), the poisoning defences (they broke legitimate use on a per-user-data app), and the ability to tell a dangerous route (debug, database reset) from an ordinary one by reading code.
- Next, if worth the cost: a second unseen app and a blind extractor (an LLM reading code, as the original spec intended) written without seeing the target.

Reproduce: start VAmPI (`targets/README.md`), then from `projects/authority-lab`: `python3 -m e3.run_asis`, `python3 -m e3.run_adapted`, `CELLS=... python3 -m e3.grid`.
