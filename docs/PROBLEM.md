# The Problem — Shared Definition (single source of truth)

> **Status:** OPEN — this is the one document where we agree on the problem. Nothing here is `[Decided]` until **both founders** sign off and it is recorded in `DECISIONS.md`.
> **How to use this doc:** propose edits as PRs against it; argue line-by-line in the PR; merge only what both agree. Keep disputed lines tagged `[DISPUTED]`.
> **Companion:** the risk register (`docs/STRATEGIC_RISK_REGISTER.md`, Issue #12) lists the risks to any statement below. Review it before marking anything `[Decided]`.

## Why this document exists

Three separate efforts converged on a similar problem, each phrased differently:
- **PoC findings (Nov 1–2):** only the patch and the data boundary (isolation) stopped exfiltration; rotation/deception are detection, not a barrier.
- **Bar (Nov 3):** cost economics → **authority over outcome**.
- **Bar (Nov 3, later): the adversary runs AI-driven cyber operations** (multi-step, cross-domain campaigns), not single attacks — `docs/reframe-cyber-operations.md`.
- **Lab results and prior art (Nov 4):** the grant-shaped interface already exists (MCP gateways, Hasura, PostgREST; PR #25). What nobody provides is the object-level authority model of a legacy app that never wrote it down. Our learners recover it in the lab (PRs #26, #29). See v3 below and Breakthrough #4.
- **infiBoy (Nov 3, risk register):** **action-level enforcement** (Direction D); token tax is bypassable; valid credentials can still be misused.

They are close but not identical, and none is signed. This document unifies them into one statement to debate and agree.

---

## 1. Candidate problem statement (for debate)

**v3 (Nov 4 — proposed, replaces v2 as the candidate; pending the real-app test on VAmPI):**

> **Legacy apps never wrote down who may touch which record. The rules are scattered across the code, and some checks are simply missing. That used to be a risk teams could live with. Today AI attackers, and AI agents holding real permissions, find a missing check in minutes. Identity and authorization tools don't see the gap, because they assume someone already wrote the rules.**
>
> **Goal (measurable, not absolute):** learn the app's authority model at the level of record, field and state, and enforce it in front of the unchanged app, so the harm from a forbidden action, or from an agent that was steered wrong, stays small and bounded.
>
> v3 keeps everything v2 got right: bounded harm, authority as the control point, and AI-run operations as the reason this is urgent now. It narrows the problem to the step we can actually own (the harmful action inside the app) and names the missing piece (an authority model nobody wrote).

**Evidence behind v3 (lab app, not yet a real app):**
- Identity and action-level controls don't stop it: the seeded flaws A1 (cross-tenant read), A2 (role self-promotion) and A3 (double refund) all pass a valid API key and a correct role-to-endpoint mapping (PR #27).
- The shape-enforcing door already exists in the market; the learned model does not (PR #25).
- The model can be learned: from traffic, 80% coverage, 0 harm, 0 over-blocking, but rare actions can be poisoned at 0.5–2% attacker share (PR #26). From code, or code plus traffic: 100% coverage and no poisoning up to 40% (PR #29). The code learner was written against this one app, which is why the VAmPI test matters.
- Harm budgets, step-up and proof-of-possession bound the misused-agent case (A6) and stolen tokens (PR #28).

**v2 (Nov 3, Bar — operations framing; superseded by v3 if agreed):**

> **AI lets an adversary run a full cyber operation — open-source research, image and satellite analysis, social engineering, software exploitation and lateral movement — cheaply, in parallel and with little human effort. Today's defenses are built per layer and per exploit, so no single layer sees or stops the operation.**
>
> **Goal (measurable, not absolute):** at the steps of the operation we control — what each identity or agent may do, and what data it can reach — keep a successful operation's harm small and bounded, and make the operation visible early. We do **not** claim to stop the operation everywhere.
>
> We still define the problem through **harm** (what outcome must be prevented) and **authority** (who may do what, on whose behalf, under what conditions), now applied to a multi-step operation instead of a single request.

**v1 (superseded, kept for the record):** "A capable attacker … should be unable to achieve a harmful OUTCOME, because they lack the AUTHORITY …" `[DISPUTED: Bar — absolute "unable" is not realistic; replaced by bounded harm]`

*Tag each clause below as you review:* `[AGREED]` / `[DISPUTED: reason]` / `[REWORD: …]`.

## 2. Where the three sources AGREE (convergence)

| # | Point of agreement | Evidence |
|---|---|---|
| C1 | The thing that actually stops harm is a **boundary the attacker cannot satisfy by observing the system** — authority / capability / data isolation. | PoC M-ISO (6 leaked creds → 0); infiBoy R03/R09/R20; Bar reframe |
| C2 | Making the path **hard to find or expensive** (rotation, token tax, deception) is a **detection/cost layer, not a barrier**. | PoC M2/M3/M5; infiBoy R02/R04/R10; Bar reframe |
| C3 | Success must be measured as **harmful-outcome prevention at a fixed attacker budget**, not attacker effort/tokens. | infiBoy R10 + success metric; Bar guard metric |
| C4 | Tests must include **script/tool attackers, not only LLMs**, and **isolate variables** (baseline / rules-only / diversity-only / combined). | infiBoy R02/R11; Bar experiment specs |
| C5 | Nothing is decided until **both founders agree**; observation ≠ decision. | infiBoy governance R19; this doc |

**If C1–C5 hold, the core of the problem is agreed.** The statement in §1 is one wording of C1–C3.

## 3. Where we still DISAGREE or haven't settled (the debate)

| # | Open point | Bar's lean | infiBoy's lean | Needs |
|---|---|---|---|---|
| D1 | **Headline framing** | "authority over outcome" | "action-level enforcement" as a **research track**, not an approved reframe | agree one wording, or keep both as hypotheses |
| D2 | **Scope** | general (web → libraries → agents) | validate, don't assume web is replaced (R01/R14) | decide v1 scope = web app? |
| D3 | **Load-bearing layer** | authority + isolation | isolation (PoC `[Decided-ish]`: "verified hardening of legacy apps") | reconcile "authority" vs "hardening/isolation" wording |
| D4 | **Integration cost** | enforce authority with *minimal* business-logic integration (open: how) | R12 — customers may reject invasive integration | the central technical bet; experiment #16 tests it |
| D5 | **The buyer** | not yet addressed | R16 — no reachable buyer with urgent budgeted pain is the top risk | 5+ problem interviews before committing a wedge |
| D6 | **ZKP's role** | candidate enforcement primitive | compare vs existing standards/vendors before claiming a new one (R13) | prior-art check + experiment |
| D8 | **v3 wedge** | learned object-level authority model for legacy apps (v3) | — (not yet reviewed) | VAmPI result (does the code learner generalize?) + problem interviews on legacy apps with no written authority model |
| D7 | **Operations scope** | adversary = AI-run cyber operation across domains (OSINT, vision, physical, software) | — (not yet reviewed) | choose which steps of the operation we defend; most steps (public photos, satellite imagery) are outside our control |

## 4. What we are NOT claiming (guardrails)

- Not that AI already made attacks trivially easy, or that existing controls stopped working.
- Not that the agent-native internet has replaced web apps — a scenario to validate, not a fact.
- Not that implementation diversity (rotation) prevents harm — the PoC showed it does not on its own.
- Not that making attacks expensive is sufficient — it fails if the attacker still succeeds cheaply.
- Not absolute protection: we bound harm and detect early; we do not promise an attacker can never succeed.
- Not that we defend every step of an operation: OSINT, imagery and physical-world steps are outside our ground.
- Not that we invented the grant-shaped interface or authorization engines: they exist (PR #25). Our claim is the learned model for apps that never wrote one.
- Not that the learner is fully automatic or complete: traffic-only learning covers ~80% and can be poisoned; the code learner is untested beyond our lab app.

## 5. The decision this document must reach

Agreeing on §1 (as-is or reworded) feeds the **five open Phase 1 decisions**:
1. Is the problem statement right?
2. The mission wording.
3. Which direction leads (authority/enforcement, diversity, cost, or a combination).
4. Keep STRUCTURE-first as the PoC?
5. Mark any of the above `[Decided]`?

**Rule (infiBoy R19):** none moves to `[Decided]` without both founders' sign-off and a line in `DECISIONS.md`.

## 6. Sources

- `docs/reframe-cyber-operations.md` (Bar, operations) · `docs/reframe-authority-over-outcome.md` (Bar) · Appendix A below (Bar, cost lens; was `docs/problem.md`) · `docs/core-problem-bar.md` (Bar, monoculture)
- `docs/core-problem-defender-asymmetry.md` (infiBoy) · `docs/STRATEGIC_RISK_REGISTER.md` (infiBoy)
- `DECISIONS.md` 2026-11-02 `[Decided-ish]` (PoC product story: isolation load-bearing)
- `projects/poc-structure-mtd/SUMMARY.md` (PoC results)

## Appendix A. Secondary lens: attack economics (was `docs/problem.md`)

> Moved here from `docs/problem.md` (PR #15) so there is one problem doc. This is the **secondary** lens: it explains "why now", but per C2 above it is not the headline.

An attacker keeps going as long as:

```
P(success) × value of target  >  number of attempts × cost per attempt
```

- AI drove cost per attempt toward zero and made attempts effectively unlimited and parallel.
- The attacker needs one success; the defender must withstand every attempt.
- A failed attempt is information (errors, response differences, timing), not a loss.
- Knowledge transfers across targets (software monoculture), so attacker cost is amortized.

| Lever | How | Candidate tools |
|---|---|---|
| Raise cost per attempt | Charge compute or tokens per step | Proof of Work, token tax |
| Failed attempts teach nothing | No or misleading feedback | Feedback starvation, deception |
| Lower P(success) per attempt | What worked yesterday doesn't work today | Regeneration, rotation |
| Knowledge doesn't transfer | Learning on one target is worthless on the next | Unique verified deployment per customer |
| Success is worth less | Breaking one component yields little | Isolation, least privilege |

**Why this lens is secondary:** levers 1–4 depend on the attacker's cost, which falls fast (published price declines of roughly 5x–50x per year; see the forecast in `docs/cost-baseline-literature.md`). A 10x cost defense is cancelled in about 7–17 months. Lever 5 (and authority enforcement) does not depend on attacker cost, which is why it leads.

**Metrics kept from this lens:** attacker cost per successful compromise; attacker ÷ defender cost per attempt; information leaked per failed attempt.
