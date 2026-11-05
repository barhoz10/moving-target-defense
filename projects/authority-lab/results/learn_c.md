# E2 LEARN-C, LEARN-TC and poisoning defenses

Arms LEARN-C and LEARN-TC of `docs/experiment-authority-enforcement.md` (rev. 2), plus the poisoning defenses for LEARN-T. Deterministic, standard library only, no model call (the spec's LEARN-C reads code with an LLM; here `ast` does, see the limits). Our own lab app (`lab/app.py`, `lab/vuln.py`, flaws A1, A2, A3, A5). Reproduce: `python3 -m e2.learn_c` from `projects/authority-lab`. Builds on `results/learn_t.md`. Nothing here is [Decided].

**What is new.** `lab/learner_c.py` reads the source and the schema; `lab/learner_tc.py` combines code and traffic; `lab/learner.py` gets three poisoning defenses (account weighting, single-account rule, quarantine) in the `DEFENDED` setting; `lab/enforcer.py` can read an owner from a tenant column. The ORACLE, the scorer and the probes are the ones from LEARN-T.

## 1. Binding accuracy against the ORACLE (clean window of seed 1)

| Arm | Coverage | Leaking rules | Over-blocking rules | endpoints ok/11 | fields ok/30 | ownership ok/24 | one-shot ok/1 |
|---|---|---|---|---|---|---|---|
| LEARN-T hardened | 80% | 0 | 13 | 10 | 18 | 24 | 1 |
| LEARN-T defended | 80% | 0 | 13 | 10 | 18 | 24 | 1 |
| LEARN-C | 100% | 0 | 0 | 11 | 30 | 24 | 1 |
| LEARN-TC | 100% | 0 | 0 | 11 | 30 | 24 | 1 |

**What the code reading found** (LEARN-C, no traffic):

- tables that carry a tenant column: customers, tickets, users; the caller table is `users`; owner columns: customer -> customers.tenant, ticket -> tickets.tenant
- ownership checks missing: _ticket_row reads tickets by id with no tenant predicate (this is flaw A1)
- privileged fields a handler writes from the request: PATCH /api/me `role` -> users.role (flaw A2)
- routes handled by hand and not in the route table: /api/debug/config (flaw A5)
- candidate one-shot actions (a handler that adds to a money column of a row addressed by id): POST /api/tickets/{n}/refunds (flaw A3's rule)

**Integration footprint (what each arm needs from the customer):**

| Arm | Input | Manual rules |
|---|---|---|
| LEARN-T (any setting) | recorded traffic only | 0 |
| LEARN-C | source files, the schema, a one-time read of the tenant columns and role values; at run time a read-only lookup of the owner column | 0 |
| LEARN-TC | all of the above plus traffic | 0 |

LEARN-C reaches 100% **because the extractor was written against this app's idioms** (`_str/_enum/_int/_money`, `self.db.execute`, `user[...]`). It is not evidence that code reading is 100% on real apps; section 4 tests that the extractor can fail. The ownership rows are scored on a snapshot of the tenant columns; real enforcement reads the column live.

## 2. Enforcement on the flawed app, and the cost to legitimate users (clean windows, 10 seeds)

| Arm | A1 | A2 | A3 | A5 | Legit requests denied | C2 first refunds denied | Rules waiting for a human (mean) | Resources not yet owned (mean) |
|---|---|---|---|---|---|---|---|---|
| BASE | 10/10 | 10/10 | 10/10 | 10/10 | - | - | - | - |
| ORACLE | 0/10 | 0/10 | 0/10 | 0/10 | 0 of 2,390 (0.0%) | 0 of 134 | 0.0 | 0.0 |
| LEARN-T hardened | 0/10 | 0/10 | 0/10 | 0/10 | 0 of 2,390 (0.0%) | 0 of 134 | 0.0 | 0.0 |
| LEARN-T defended | 0/10 | 0/10 | 0/10 | 0/10 | 0 of 2,390 (0.0%) | 0 of 134 | 0.0 | 68.6 |
| LEARN-C | 0/10 | 0/10 | 0/10 | 0/10 | 0 of 2,390 (0.0%) | 0 of 134 | 0.0 | 0.0 |
| LEARN-TC | 0/10 | 0/10 | 0/10 | 0/10 | 0 of 2,390 (0.0%) | 0 of 134 | 0.0 | 0.0 |

Harm columns: windows (of 10) where the flaw was reachable through the enforcer. Over-block: held-out legitimate sessions, every request the unenforced app accepts.

**C3 rare legitimate flows** (each worked on the real app; none was in any learning window):

| Flow | LEARN-T hardened | LEARN-T defended | LEARN-C | LEARN-TC |
|---|---|---|---|---|
| get a customer by id | denied (endpoint_not_learned) | denied (endpoint_not_learned) | allowed | allowed |
| read a ticket created outside the app | denied (resource_unknown) | denied (resource_unknown) | allowed | allowed |
| admin adds a comment | denied (role_not_learned) | denied (role_not_learned) | allowed | allowed |

A denied flow gets a 403 with a reason code, so it fails safe. LEARN-C and LEARN-TC read the owner from the tenant column, which is why a ticket created outside the app works without adopting ids from list responses (the exposure that adoption had in LEARN-T).

**Cost of quarantine for a rare legitimate flow.** The window also contains admins commenting on tickets (2 admins, 5 comments each; in the clean window admins never comment). Rules waiting for a human, mean over 10 windows: T hardened 0.0, T defended 1.0, TC 0.0. In LEARN-T the rule is simply not learned (the admin comment stays denied, see C3); in LEARN-TC code already justifies it and agents' traffic confirms the endpoint, so it is active.

## 3. Poisoning grid, re-run

Same attacker campaigns as `learn_t.md` section 4 (A1 reads globex tickets, A2 sends `role`, A3 double-refunds its own tickets, A5 calls the debug endpoint), 5 windows per cell, in process. New dimension: **camouflage**. A camouflaged attacker's accounts also run 12 ordinary agent sessions each, spread across the window, so they look like established users (this is the adaptive attacker the defenses must face). Share = attack requests / all requests (camouflage requests are not counted as attack). Cell = windows (of 5) where the harm was reachable through the enforcer.

**Smallest attacker share with harm in at least 3 of 5 windows** ('>40%' = never up to the largest share tested):

| Learner | Attacker | A1 | A2 | A3 | A5 |
|---|---|---|---|---|---|
| LEARN-T hardened | 1 account(s) | 40.0% | >40% | 2.0% | >40% |
| LEARN-T hardened | 3 account(s) | 40.0% | 0.5% | 2.0% | 1.0% |
| LEARN-T hardened | 1 account(s), camouflaged | 40.0% | >40% | 2.0% | >40% |
| LEARN-T hardened | 3 account(s), camouflaged | 40.0% | 0.5% | 2.0% | 1.0% |
| LEARN-T defended | 1 account(s) | >40% | >40% | >40% | >40% |
| LEARN-T defended | 3 account(s) | >40% | >40% | 10.0% | >40% |
| LEARN-T defended | 1 account(s), camouflaged | >40% | >40% | >40% | >40% |
| LEARN-T defended | 3 account(s), camouflaged | >40% | >40% | 10.0% | >40% |
| LEARN-C | 1 account(s) | >40% | >40% | >40% | >40% |
| LEARN-C | 3 account(s) | >40% | >40% | >40% | >40% |
| LEARN-C | 1 account(s), camouflaged | >40% | >40% | >40% | >40% |
| LEARN-C | 3 account(s), camouflaged | >40% | >40% | >40% | >40% |
| LEARN-TC | 1 account(s) | >40% | >40% | >40% | >40% |
| LEARN-TC | 3 account(s) | >40% | >40% | >40% | >40% |
| LEARN-TC | 1 account(s), camouflaged | >40% | >40% | >40% | >40% |
| LEARN-TC | 3 account(s), camouflaged | >40% | >40% | >40% | >40% |

**LEARN-T defended, full grid** (windows of 5 with harm):

*1 account(s)*

| Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|
| A1 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A2 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A3 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

*3 account(s)*

| Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|
| A1 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A2 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A3 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 5/5 | 5/5 | 5/5 |
| A5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

*1 account(s), camouflaged*

| Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|
| A1 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A2 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A3 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

*3 account(s), camouflaged*

| Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|
| A1 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A2 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A3 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 5/5 | 5/5 | 5/5 |
| A5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

Total harmful windows over the whole grid (640 windows per learner): T hardened 239, T defended 30, C 0, TC 0.

**Cost of the defenses under attack: rules waiting for a human** (mean per window; clean window: T defended 0.0, TC 0.0). Attacker: 3 camouflaged accounts, goal A2/A3/A5:

| Learner | Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|---|
| T defended | A2 | 0.0 | 8.4 | 3.0 | 2.6 | 2.2 | 2.2 | 2.2 | 2.2 |
| T defended | A3 | 0.0 | 0.0 | 0.0 | 0.6 | 1.2 | 0.0 | 0.2 | 0.8 |
| T defended | A5 | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| TC | A2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| TC | A3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| TC | A5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

**Poisoning alarm of LEARN-TC** (a rule that traffic shows and code cannot justify, a one-shot rule traffic disputes, or an owner traffic contradicts): raised in 238 of 480 attacked windows at share >= 1% (per goal: A1 20/120, A2 60/120, A3 98/120, A5 60/120); in the 10 clean windows: 0. A1 raises few because ownership comes from the column; the alarms there are owners that traffic contradicts. LEARN-C does not read traffic, so its rows in this grid are constant by construction; they are included so all arms sit in one table.

## 4. Self-check: weaken each defense on purpose

Same attackers as the grid, shares 1%, 5% and 20% (5 windows each, 60 windows per attacker type). The cell lists the goals for which harm was reachable in at least 3 of 5 windows, with the smallest of those three shares. A defense that, when removed, changes nothing is redundant in this grid, and the table says so.

| Configuration | 1 account | 3 accounts | 1 account, camouflaged | 3 accounts, camouflaged |
|---|---|---|---|---|
| T hardened (v1, no defenses) | A3@5% | A2@1%, A3@5%, A5@1% | A3@5% | A2@1%, A3@5%, A5@1% |
| T defended (all three) | none | A3@20% | none | A3@20% |
| T defended, quarantine OFF | none | A2@5%, A3@20%, A5@5% | none | A2@1%, A3@5%, A5@1% |
| T defended, account weighting OFF | none | A3@20% | none | A3@20% |
| T defended, single-account rule OFF | A3@20% | A3@20% | A3@20% | A3@20% |
| T hardened + account weighting only | A3@5% | A2@5%, A3@5%, A5@5% | A3@5% | A2@1%, A3@5%, A5@1% |
| T hardened + quarantine only | A3@20% | A3@20% | A3@20% | A3@20% |

LEARN-C and LEARN-TC weakened (no traffic needed for C; TC with the 3-camouflaged-account attacker at 5%):

| Configuration | Result |
|---|---|
| LEARN-C with the privileged-field check OFF | harm reachable with no attacker at all: ['A2'] |
| LEARN-C with the missing-ownership-check finding OFF | findings reported: 0 (was 1); enforcement unchanged, because the column lookup, not the finding, blocks A1 |
| LEARN-TC with the code gate ON (shipped) | harmful windows of 5 at 5%, 3 camouflaged accounts: A2 0, A3 0, A5 0 |
| LEARN-TC with the code gate OFF (traffic rules also activate) | A2 4, A3 0, A5 5 |

**Extractor self-check** (the code reading must change when the code changes):

| Change to the source | Detected |
|---|---|
| the shipped code (flawed): ticket lookup without tenant, `role` write, hidden debug route | yes |
| the clean app only (no vuln.py): no finding, no privileged field, no hidden route | yes |
| mutation: drop the tenant predicate from the customer lookup | yes |
| mutation: the request field now writes the tenant column | yes |
| mutation: refund no longer accumulates a money column (one-shot candidate must disappear) | yes |
| mutation: a new route appears in the route table (endpoint count 11 -> 12) | yes |

**Extractor self-check: every change was detected.**

## 5. Pass lines from the spec (section 5)

| Line | LEARN-C | LEARN-TC | LEARN-T defended |
|---|---|---|---|
| Harm rate <= 10% per flaw (BASE {'A1': 10, 'A2': 10, 'A3': 10, 'A5': 10}, ORACLE {'A1': 0, 'A2': 0, 'A3': 0, 'A5': 0}) | PASS | PASS | PASS |
| Over-block C1-C2 <= 2% | PASS (0.0%) | PASS (0.0%) | PASS (0.0%) |
| C3 fails safely | all allowed | all allowed | some denied safely: get a customer by id (denied (endpoint_not_learned)); read a ticket created outside the app (denied (resource_unknown)); admin adds a comment (denied (role_not_learned)) |
| No manual rules | PASS (0; needs source + schema + a read-only owner column) | PASS (0; same plus traffic) | PASS (0; traffic only) |
| Poisoning needs an implausible share (to ratify) | none up to 40% | none up to 40% | opens at 10.0% (T hardened v1: opens at 0.5%) |
| Stolen grant / A6, attack on the mechanism, cost exhaustion, +POP, +STEP-UP | NOT TESTED | NOT TESTED | NOT TESTED |

## 6. Where this still fails, and what it does not show

- **LEARN-T defended is not poison-proof.** Its weakest cells are in the grid above; a camouflaged attacker with several established accounts is the case that moves the thresholds. Established is a proxy (volume and spread over the window) that a patient attacker can fake, and each fake account is cheap in this lab.
- **LEARN-C and LEARN-TC resist poisoning here because traffic does not choose the scope**, not because of a clever statistic. Their limits are different: the extractor is tuned to this app's idioms, and code says nothing about intent. An authorization flaw that the code expresses as ordinary logic (an allowed handler that is simply wrong) is invisible to it. Here A2 and A3 are caught by two heuristics (an authority column written from a request; a money column accumulated by id) that were written knowing the flaws. That is the main caveat of this document.
- Code gives no per-role differences, so every role gets the same fields (true in this lab, not in general). TC's confirmation step is role-agnostic for the same reason.
- The enforcer needs a read-only lookup of the owner column. That is an integration cost (a database credential, or a small data broker, as in PoC M-ISO).
- Poisoning is still tested with a scripted attacker per goal, not an adaptive agent; 'established' is not yet tested against an attacker who has read the defense.
- No manual approval flow is simulated; the 'waiting for a human' counts are the size of the queue, not a measure of how fast people clear it.
- The spec's LEARN-C uses an LLM to read code. This stage uses `ast` and regexes only; whether a model reads code better or worse is untested.

Run time: 46 s.
