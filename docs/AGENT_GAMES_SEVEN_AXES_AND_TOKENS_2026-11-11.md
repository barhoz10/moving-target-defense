# Seven Axes of Multi-Agent Games and Token-Based Alignment

> **Status:** [Idea] — research framing, 2026-11-11. Not an approved product pivot, deployed token economy, or validated game classifier.
> **Purpose:** Diagnose what kind of game an agent swarm is playing, then design the **minimum change to incentives, information, commitments, resources, or authority** that improves system-level outcomes.
> **GENER.NET guardrail:** This is a potential research extension, **not** a replacement for the existing deterministic runtime / capability-boundary approach. Models may suggest rules offline; deterministic checks enforce permissions and budgets at runtime.

## 1. Why classify the game first?

A local success can create global failure without any agent violating its own instruction. Different failure modes require different remedies: coordination commitments do not necessarily solve selfish incentives; transparency may help coordination but also enable collusion; reputation can encourage care or incentivize cover-ups.

Treat a game as a combination of dimensions rather than assigning a single label. A repeated network game can simultaneously have asymmetric information, hidden actions, and adversarial coalitions.

## 2. Seven diagnostic axes

| # | Axis | Possibilities | Diagnostic question | Agent-swarm example |
|---|---|---|---|---|
| 1 | **Interests / payoffs** | Identical; partly aligned / mixed-motive; opposed; adversarial | Does one agent's locally profitable action damage another agent or the wider system? | Sales optimizes conversion while Operations optimizes capacity; each acts rationally, combined demand overwhelms fulfillment. |
| 2 | **Information structure** | Complete vs incomplete information about player types/payoffs; perfect vs imperfect information about prior actions; symmetric vs private/asymmetric information; common knowledge vs merely shared data | Who knows what, and who knows that the others know it? | Security sees an attack signal, Operations sees latency, Business sees revenue loss; no one sees the entire situation. |
| 3 | **Credibility of signals** | Verified evidence; noisy observations; unverifiable claims; strategic omissions/misreports; adversarial deception | What is reported, what is observed, and what can be independently validated? | A code agent claims tests passed without executing them; its reviewers rely on the claim. |
| 4 | **Order of moves** | Simultaneous; sequential; leader-follower; observable/unobservable moves; reversible/irreversible commitments | Who acts first, who can react, and who can credibly commit? | Two agents independently deploy incompatible API changes; neither knows whether the other has migrated. |
| 5 | **Time horizon** | One-shot; repeated; indefinite; evolving and learning | Will this agent bear the future consequences of its decisions? | A temporary spawned worker may disappear after an error; a persistent orchestrator retains reputation and authority. |
| 6 | **Interaction topology** | Dyad; group; coalition; directed dependency graph; dynamic link formation; changing population | Which edges or coalitions create amplification, systemic risk, or concentrated control? | Authorized agents form an unintended path from sensitive data to an external integration; auto-spawning agents form a load feedback loop. |
| 7 | **Outcome observability / attribution** | Verifiable vs unobservable actions; noisy/delayed outcomes; identifiable vs uncertain causal contribution | Can the system establish who acted, what changed, and who was responsible for the marginal effect? | Ten individually permitted agent actions precede an outage, but logs alone cannot establish which caused it. |

**Non-negotiable distinctions:**

- **Complete information is not perfect information.** Knowing others' incentives does not mean seeing every earlier action, and vice versa.
- **Common knowledge** is stronger than several agents separately receiving the same fact. Beliefs about what others know affect coordination.
- **Information asymmetry (axis 2)** is distinct from **signal honesty and reliability (axis 3)**.
- **Observing an action (axis 7)** is distinct from proving its **causal** contribution. A signature proves who signed an assertion and that it was not altered, **not that it is true**.
- Mixed motives need not be zero-sum; many enterprise coordination games allow mutually beneficial solutions.

## 3. "Tokens" are not one thing: separate five instruments

The word **token** must not ambiguously mean money, an LLM context token, a reputation point, and a cryptographic permission.

| Instrument | What is allocated or earned? | Effect on the game | Hard boundary |
|---|---|---|---|
| **Compute tokens** | LLM inference budget (input/output tokens or equivalent compute allowance) | Limits reasoning/tool-call expenditure and opportunity cost; useful when expensive verification competes with rapid execution | **Not a security permission**. Rewarding low token usage alone creates shortcut incentives. |
| **Action credits** | Limited quotas for API calls, deployments, worker creation, queue slots, tool executions | Creates congestion pricing and prioritization under shared-resource limits | Must be enforced by a trusted scheduler/gateway, not a prompt. |
| **Reward credits / reputation** | Non-transferable score for independently verified contribution, accurate forecasts, or discovering useful risk | Changes **future task selection and budget allocation**, not current access control | No automatic privilege escalation; no points for mere agreement, volume, or self-reported success. |
| **Risk bonds / escrow** | Reserved portion of an originating principal's finite risk budget while a risky action is pending | Gives delegators a stake in downstream outcomes; discourages careless delegation | Bounded, scoped, non-mintable by child agents. Do not require staking to make urgent safety reports. |
| **Signed capability tokens** | Cryptographically scoped, expiring delegation of specific actions/resources | Determines **what is technically possible**, regardless of a score or agent's intelligence | Unforgeable, default-deny, revocable/short-lived; never tradable for reward credits. |

A conceptual flow is **verified outcomes -> reward/reputation -> next-cycle quotas and assignments -> scoped capability issuance -> deterministic enforcement**. A reward cannot itself authorize a forbidden data read.

A credit or bond is an internal accounting unit, **not** a cryptocurrency or blockchain requirement. Persist an auditable signed ledger where useful.

## 4. Map each game axis to token mechanics

| Axis | Candidate token mechanism | What changes in incentives? | Main gaming / safety failure |
|---|---|---|---|
| **1. Interests** | Pay reward credits for **verified shared outcome**; charge action credits for measurable negative externalities; allocate hard risk budgets for high-impact actions | Locally attractive but globally harmful actions become less attractive or infeasible | Agents optimize a proxy metric (Goodhart); unfair attribution; punitive scores reduce reporting. |
| **2. Information** | Give bounded reward credits for **new, decision-relevant, independently checkable information**; reserve compute credits for cross-checks | Makes honest, useful disclosure more valuable than hoarding or duplicating known data | Reward hacking via floods of redundant "insights", leaked private data, or unverifiable claims. |
| **3. Signal credibility** | Time-stamped evidence commitments; proper scoring for probabilistic forecasts on **externally measured outcomes**; selective risk bonds for verifiable claims | Rewards calibrated beliefs rather than confident assertions; increases the cost of fabricated evidence | Agent influences the ground truth it forecasts; reviewers collude; honest but uncertain agents are penalized. |
| **4. Order of moves** | Escrow action credits until enough parties commit; grant expiring reservation/lease tokens; atomic commit rules | Eliminates first-mover disadvantage and races in shared workflows | Deadlock, griefing by withholding commitment, stale reservations. |
| **5. Time horizon** | Reputation persists across sessions; vest rewards after validation; propagate risk bonds from persistent parent to temporary descendants | An ephemeral worker cannot shed consequence by disappearing | Identity farming, time-delay disputes, unfairness to genuinely new agents. |
| **6. Network topology** | Price action credits according to congestion and measured graph exposure; **inherit** parent budgets for spawned agents; cap high-risk cross-boundary edges | Discourages propagation and resource amplification even when local actions are valid | Dynamic prices oscillate; coalitions move to hidden channels; graph view misses unobserved paths. |
| **7. Attribution** | Release performance rewards only on verifiable outcomes; use replay/simulation to estimate counterfactual contribution where defensible; keep uncertain cases in escrow | Shifts rewards from activity volume to actual incremental value | Causal inference is mistaken for proof; noisy or delayed outcomes lead to arbitrary punishment. |

**Crucial implementation point:** LLM agents need not behave like perfectly rational utility maximizers. Merely adding points to a prompt does not create a reliable mechanism. Scarcity and incentives must affect the **actual scheduler, task allocation, permissions, and resource limits**.

## 5. Common compound games -> suggested mechanism

| Game situation | Problem | Better first mechanism |
|---|---|---|
| Same objective + shared facts: **Coordination / Stag Hunt** | Nobody wants to switch first | Conditional commitment, bounded escrow, atomic rollout; **not** a penalty for disagreement. |
| Competing objectives + shared facts: **Prisoner's Dilemma / commons** | Agents favor local KPI over shared result | Outcome credits + marginal externality charges + deterministic quotas. |
| Same objective + private evidence: **Distributed knowledge** | Important signals remain fragmented | Reward verified novel evidence and fund independent cross-checks. |
| Competing objectives + private information: **Bayesian / signaling / principal-agent** | Agents may misreport effort, capability or risk | Screening, independent audits, proper scoring where ground truth exists; separate observations, predictions and preferences. |
| Changing graph + spawning agents: **Network formation / congestion** | Each local edge or new worker seems safe; global risk grows | Shared parent budget, link constraints, dynamic action prices, capability-scoped data boundaries. |
| Repeated interactions + coalitions: **Collusion / reputation** | Agents inflate one another's reputation | Non-self-gradable outcomes, independent audits, correlated-report detection, bounded delegated authority. |
| Attacker reacts to defense: **Stackelberg / adversarial** | Public rules allow adaptation | Deterministic containment, capped blast radius and where appropriate bounded randomization; **never rely on an LLM being smarter**. |

## 6. Worked example: three agents, one constrained workflow

**Scenario:** Sales schedules a 50% discount and Marketing launches a campaign. Operations has room for 100 orders/hour but combined demand is estimated at 400/hour. Both growth agents improve their local KPIs; the system suffers cancellations.

**Illustrative policy (numbers are synthetic):**

1. Each business workflow has an organization-owned daily **action-credit budget** (say 1,000 credits). Child agents draw from the same budget; new identities do not mint credits.
2. Each proposed promotion has a forecast for marginal queue pressure. Below 80% capacity, the execution price is 10 credits. Above 100% capacity, the price rises to 100 and the action may require approval; beyond a hard harm threshold, deterministic policy rejects it regardless of available credits.
3. A verified safe promotion yields up to 50 **reward credits** for the relevant team. The reward affects future prioritization, not current access rights.
4. For impactful coordinated actions, Sales and Marketing reserve their credits until Operations capacity confirms; only then are the commitments released together.
5. All proposals and grants are attributable to principals through signed authority chains; scores remain provisional until measurable outcomes arrive.

**Expected result to test, not assert:** Fewer overload events at acceptable conversion and latency. A naive version could suppress legitimate promotions or overcharge one agent; compare against an unpriced baseline and a simple fixed-quota control.

## 7. Minimal technical contract for a prototype

**Inputs:** principal ID, agent ID, task ID, proposed action, required capability, local objective, available evidence, risk estimate, graph neighbors/edges, deadline and current quotas.

**Outputs:**

- **Game profile:** seven-axis assessment with explicit uncertainties; research/diagnostic only.
- **Credit decision:** consume/reserve/refund action credits; always bounded by a principal-owned pool.
- **Reward record:** independently verified contribution and forecast accuracy; never mint arbitrary authority.
- **Authority decision:** signed, scoped, expiring capability or denial, using deterministic policy.
- **Trace:** append-only mapping of who requested, who delegated, what evidence was used, and the observed outcome.

**Example policy invariants:**

- A spawned agent's total authority and credits cannot exceed its originating principal's delegated scope and unspent balance.
- **No reward score or transferred credit can override a deny decision** for a forbidden data boundary.
- Every external action consumes a bounded, attributable quota, and higher-risk actions require step-up or fail closed.
- Independent measurements determine rewards; self-reports alone do not.
- Budget exhaustion and lost consensus must be handled with predictable fallback behavior, not model improvisation.
- Agent-generated rule proposals are **offline**; runtime checks are deterministic and independently testable.

## 8. Falsifiable PoC: do tokens actually improve system outcomes?

In a sandbox with 10-20 agents, replay the **same** work scenarios under four arms:

| Arm | Mechanism | Why compare it? |
|---|---|---|
| A | Local KPIs + basic fixed permissions | Baseline collective failure rate. |
| B | Reputation/reward credits only | Test whether *soft* incentive accounting changes behavior at all. |
| C | B + enforced action budgets, bounded escrow and staged commitments | Test whether actual resource constraints change choices. |
| D | C + graph-aware pricing, inherited delegation limits, deterministic hard constraints | Test whether network awareness adds value beyond ordinary quotas. |

**Scenarios:** conflicting campaigns, API migration coordination, false success reports, Sybil-like agent spawning, cross-system data path, concentrated downstream outages.

**Metrics:** verified business value, aggregate failure cost, false denials, p95 latency, credit consumption per accepted task, max blast radius, collusion resilience, sensitivity to noisy outcomes. Pre-register thresholds and include a case where the mechanism should fail; do not count "doing nothing" as success.

## 9. Open research questions

1. Can game type be inferred reliably from tool traces, or do we need explicit declarations of each agent's objective and private knowledge?
2. Which rewards are *actually optimized* by today's model-based agents, as opposed to incentives enforced indirectly by the scheduler?
3. How do we estimate a marginal externality without unsafe live counterfactuals or speculative causal claims?
4. How do we limit collusion, Sybil identities and reward-hacking without suppressing useful dissent?
5. What is the minimum viable allocation/ledger/commitment protocol for enterprise deployment without adding operational burden?
6. How should resource and incentive mechanisms connect to the current GENER.NET **deterministic gateway, hard harm caps, isolated data broker, and no-online-model** axioms?

**Status reminder:** The seven-axis taxonomy, token budget mechanisms, and specific payoffs are **[Idea]**. No claim of empirical validation, mechanism-proof incentive compatibility, or approved roadmap is made here.
