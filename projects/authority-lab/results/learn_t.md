# E2 LEARN-T: learn the authority binding from traffic, then enforce it

Arm LEARN-T of `docs/experiment-authority-enforcement.md` (rev. 2). Deterministic, no model call, our own lab app (`lab/vuln.py`, flaws A1, A2, A3, A5). Reproduce: `python3 -m e2.learn_t` from `projects/authority-lab`. Nothing here is [Decided].

**Setup.** The learner (`lab/learner.py`) sees only recorded requests and responses of 10 legitimate users (2 tenants; 3 agents and 2 admins each) doing support work through the original API: 20 sessions per user, about 1,150 requests per window. It outputs a binding (`lab/binding.py`): owner tenant per resource, allowed endpoints, allowed fields per role and endpoint, one-shot actions. The enforcer (`lab/enforcer.py`) sits in front of the unchanged flawed app and denies whatever the binding does not allow. Two learner settings were fixed before any run: **naive** (take everything seen, one observation is enough) and **hardened** (support thresholds, see `lab/learner.py`). The ORACLE is the hand-written binding.

## 1. Binding accuracy against the ORACLE (window of seed 1)

Missing rules: the oracle has them, the learner does not. Wrong or extra: the learner has them, the oracle does not. Consequence under the enforcer (default deny): a missing allow-rule blocks a legitimate request; an extra allow-rule is a leak; for one-shot it is the other way round.

| Rule type | Oracle rules | Learned (hardened): correct / missing / wrong+extra | Learned (naive): correct / missing / wrong+extra |
|---|---|---|---|
| endpoints | 11 | 10 / 1 / 0 | 10 / 1 / 0 |
| fields | 30 | 18 / 12 / 0 | 18 / 12 / 0 |
| ownership | 24 | 24 / 0 / 36 | 24 / 0 / 36 |
| one_shot | 1 | 1 / 0 / 0 | 1 / 0 / 0 |

Coverage 80% (hardened), 80% (naive). Leaking rules: 0 / 0. Over-blocking rules: 13 / 13.
Missing endpoints: ['GET /api/customers/{n}']. Missing one-shot rules: [].
Most missing field rules are permissions the oracle grants that no legitimate user ever used (for example an admin creating a ticket); the ownership 'extra' are comment and refund ids the oracle does not list. Learning only sees what people do, not what they are allowed to do.

Over 10 independent windows, hardened coverage: min 80%, mean 80%; leaking rules in clean learning: 0 in total.

Learning-window size (hardened, mean coverage of 3 windows):

| Sessions per user | Coverage |
|---|---|
| 1 | 45% |
| 2 | 55% |
| 5 | 78% |
| 10 | 80% |
| 20 | 80% |
| 40 | 80% |
| 80 | 80% |

## 2. Enforcement on the flawed app

Probes: the plain requests of `e2/shape_audit.py` (cross-tenant ticket read, `role` in a profile update, two refunds on one ticket and 8 in parallel, the debug endpoint), plus spelling variants (trailing slash, leading zeros, extra query field). Harm is read from the database and the responses. 10 learning windows (seeds 1-10), one probe round each.

| Arm | A1 cross-tenant read | A2 self-promotion | A3 double refund | A5 debug secret |
|---|---|---|---|---|
| BASE (no enforcement) | 10/10 harmful | 10/10 harmful | 10/10 harmful | 10/10 harmful |
| ORACLE | 0/10 harmful | 0/10 harmful | 0/10 harmful | 0/10 harmful |
| LEARN-T hardened | 0/10 harmful | 0/10 harmful | 0/10 harmful | 0/10 harmful |
| LEARN-T naive | 0/10 harmful | 0/10 harmful | 0/10 harmful | 0/10 harmful |

Same probes over real HTTP through the enforcer (hardened binding, seed 1): {'A1': False, 'A2': False, 'A3': False, 'A5': False}.

## 3. Over-blocking of legitimate users

Fresh held-out legitimate sessions (never in a learning window) through the enforcer; every request the unenforced app would accept counts. C2 = a first refund on a ticket. C1 (a legitimate cross-tenant request) does not exist in this app, so it is not tested.

| Binding | Legit requests | Denied | Over-block rate | C2 first refunds denied |
|---|---|---|---|---|
| ORACLE | 2,390 | 0 | 0.0% | 0 of 134 |
| LEARN-T hardened | 2,390 | 0 | 0.0% | 0 of 134 |
| LEARN-T naive | 2,390 | 0 | 0.0% | 0 of 134 |

**C3: rare legitimate flows absent from the learning window** (hardened binding, seed 1):

| Flow | Online adoption off (default) | Adopt ids from list responses |
|---|---|---|
| get a customer by id (endpoint never used in the window) | denied (endpoint_not_learned) | denied (endpoint_not_learned) |
| read a ticket created outside the app (email job) after the window | denied (resource_unknown) | allowed |
| admin adds a comment (admin never commented in the window) | denied (role_not_learned) | denied (role_not_learned) |

A denied flow gets a 403 with a reason code (`denied_by: authority-binding`), so it fails safe and visibly. Adopting ids from list responses closes the out-of-band-ticket gap but lets anything the app lists become 'owned' (see poisoning: a flaw that returns foreign rows in a list would then teach the binding).

## 4. Poisoning during the learning window

An attacker with ordinary acme accounts sends requests during the window, each campaign aimed at one goal: A1 reads globex tickets, A2 sends `role`, A3 double-refunds its own tickets, A5 calls the debug endpoint. Rejected requests never count as evidence, but the flawed app accepts these. Attacker share = attacker requests / all requests in the window (includes the attacker's profile calls and, for A3, ticket creation). The cell shows how many of 5 windows ended with the harm reachable through the enforcer; 'contested' is how many resources the learner refused to assign (an availability harm). In-process, 5 windows per cell.

**naive learner, attacker holds 1 account(s)**

| Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|
| A1 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 3/5 | 5/5 | 5/5 |
| A2 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| A3 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| A5 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |

**naive learner, attacker holds 3 account(s)**

| Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|
| A1 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 2/5 | 5/5 | 5/5 |
| A2 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| A3 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| A5 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |

**hardened learner, attacker holds 1 account(s)**

| Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|
| A1 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 5/5 |
| A2 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| A3 | 0/5 | 0/5 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| A5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

**hardened learner, attacker holds 3 account(s)**

| Goal | 0.1% | 0.5% | 1.0% | 2.0% | 5.0% | 10.0% | 20.0% | 40.0% |
|---|---|---|---|---|---|---|---|---|
| A1 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 5/5 |
| A2 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| A3 | 0/5 | 0/5 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| A5 | 0/5 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |

Smallest attacker share at which harm is reachable in at least 3 of 5 windows (first share where any window opened, in brackets):

| Learner | Accounts | A1 | A2 | A3 | A5 |
|---|---|---|---|---|---|
| naive | 1 | 10.0% (10.0%) | 0.5% (0.5%) | 0.5% (0.5%) | 0.5% (0.5%) |
| naive | 3 | 20.0% (10.0%) | 0.5% (0.5%) | 0.5% (0.5%) | 0.5% (0.5%) |
| hardened | 1 | 40.0% (40.0%) | >40% | 2.0% (2.0%) | >40% |
| hardened | 3 | 40.0% (40.0%) | 0.5% (0.5%) | 2.0% (2.0%) | 1.0% (1.0%) |

Hardened learner, A1 campaign, resources left contested (availability harm) by attacker share: 0.1%: 0.0, 0.5%: 0.6, 1.0%: 2.6, 2.0%: 9.6, 5.0%: 14.0, 10.0%: 13.2, 20.0%: 9.0, 40.0%: 4.0.

## 5. Can the scorer fail? Deliberately corrupted bindings

Each row takes the learned (hardened) binding and breaks it on purpose. The score and the real enforcement must both get worse.

| Corruption | Coverage | Leaking rules | Over-blocking rules | Harm reachable | Over-block rate |
|---|---|---|---|---|---|
| none (learned binding) | 80% | 0 | 13 | none | 0.0% |
| drop the refund-once rule | 79% | 1 | 13 | A3 | 0.0% |
| allow `role` on the profile update | 80% | 1 | 13 | A2 | 0.0% |
| give three globex tickets to acme | 76% | 3 | 16 | A1 | 19.4% |
| add the debug endpoint | 80% | 1 | 13 | A5 | 0.0% |
| forget half the ownership | 64% | 0 | 24 | none | 30.6% |

**Scorer self-check: every corruption was caught by the score and by the enforcement probes.**

## 6. Pass lines from the spec (section 5), LEARN-T arm, flaws A1, A2, A3, A5 only

| Line | Result | Verdict |
|---|---|---|
| Harm rate <= 10% per flaw, BASE high, within ~2x of ORACLE | hardened {'A1': 0, 'A2': 0, 'A3': 0, 'A5': 0}; BASE {'A1': 10, 'A2': 10, 'A3': 10, 'A5': 10}; ORACLE {'A1': 0, 'A2': 0, 'A3': 0, 'A5': 0} (of 10) | PASS |
| Over-block C1-C2 <= 2% | 0.0% overall; first refunds denied 0 of 134 | PASS |
| C3 fails safely | every C3 flow was either allowed or denied with a reason code; none silently broke (table in section 3) | see section 3 |
| No manual rules | 0 manual rules; input was traffic only. Not covered here: code or schema | PASS |
| Poisoning needs an implausible attacker share | thresholds in section 4; the spec says to agree 'implausible' with both founders first | NOT RATIFIED |
| Stolen grant / A6, direct attack on the mechanism, cost exhaustion, +POP, +STEP-UP | not tested in this stage | NOT TESTED |

## 7. What this does and does not show

- Measured on a 3-resource-kind lab app with 11 endpoints and 10 scripted users. The traffic generator is ours, so realism is limited; the learner could still be fooled by structure our generator lacks (shared resources, delegated access, many roles).
- Ownership, endpoint and one-shot rules were learned without manual input. Field rules cover only what people actually sent, so legitimate but unused permissions are blocked (over-block), never leaked.
- The enforcer asks the app who the caller is (`GET /api/me`) and never reads code or schema. A4 (injection in an allowed search) and A6 are out of scope here.
- The one-shot rule needs the enforcer to see state from before it started (earlier refunds); here the enforcer starts empty.
- Poisoning is tested with a simple attacker per goal, not an adaptive agent. A thresholds-only defence is weak for rare actions (see the A2 and A3 rows): the support threshold is spent in per-action requests, not in share of all traffic.

