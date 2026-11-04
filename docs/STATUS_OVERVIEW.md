# Status Overview: Defending Against AI-Agent Cyber Operations

> **Status:** [Idea]: a snapshot of research and architecture, 2026-11-04. Nothing here is [Decided]. Every claim links to the PR that holds its evidence. Most of those PRs are still under review.

## Scope and limits of this research (read first)

This is early, deliberately simple research by a two-person team. It is not an academic study and does not claim to advance the academic state of the art.

- **Small and synthetic setting.** We tested three small apps: our own lab app (11 endpoints), VAmPI (12 routes) and DVRA. The traffic was scripted by us, the oracles were hand-written by us, there was one model (Claude Haiku 5.5), only a few runs, and no statistical power. There is only one blind app.
- **No systematic literature review yet.** Substantial academic work exists that we have not compared against, among it:
  - access-control policy mining and role mining from logs;
  - specification and invariant mining;
  - automated detection of broken access control (BOLA, IDOR);
  - object-capability security;
  - LLM-based policy synthesis and code analysis.
- **How to read the results.** Read them as engineering signals that guide our next steps, not as findings that are new relative to that literature. Before we claim novelty, we need a proper literature review and comparison.

## Architecture at a glance

```mermaid
flowchart TB
  subgraph Brain["Brain: offline, once per app"]
    C[App code] --> P[LEARN-AI proposes]
    S[DB schema] --> P
    T[Traffic sample] --> P
    P --> K[Deterministic checks decide<br/>rare rules wait for a human]
    K --> M[Authority model<br/>owners, fields, one-shot]
  end
  subgraph Runtime["Runtime: every request, no model"]
    A[Agent or user<br/>via MCP or HTTP] --> D[Door / gateway<br/>owner, fields, budgets, step-up]
    D --> APP[App, unchanged<br/>flaws still inside]
    APP --> DB[(Database)]
    D -. live owner lookup .-> DB
    Z[Maze: deception<br/>not proven]:::dim
  end
  M --> D
  classDef dim stroke-dasharray: 4 4
```

---

## 1. How the research evolved: from hiding, to authority, to learning the rules

The PoC sharpened what each component is actually for against AI agents running cyber operations. Throughout, we kept separate what worked in the lab and what survived contact with a real app.

- **Simple obfuscation failed.** We assumed that constantly changing the interface (names, protocols) would confuse the attacker and burn its compute. In the PoC, an AI agent read the new interface and re-mapped it in one request.
  - An agent that went straight for the flaw never touched the honeypots.
  - Proof-of-work is a defense that erodes as compute gets cheaper (cost forecast, #17).
- **What actually stops harm is the data boundary.** Leaked credentials dropped from 6 to 0. Not because the attacker didn't know something, but because the boundary enforced **what it was allowed to do** (grants and data boundaries).
- **The bottleneck: the doors exist, but they are empty.**
  - The prior-art check (#25) showed that gateways already exist: MCP gateways, Hasura.
  - They don't solve the problem for existing apps, because nobody wrote the policy and rules for them (#27).
- **The generalization test, lab to VAmPI:**
  - **In our lab (#29):** `LEARN-TC` resisted poisoning; `LEARN-T` was poisoned at 2% attacker traffic.
  - **On VAmPI, an app we didn't write (#31):** every static learner scored **0% as-is**. The static learners were overfitted to the lab app's idioms.
  - **On VAmPI, after adaptation:** this was not blind, because it was written after reading VAmPI's code.
    - Adapted `LEARN-T` blocked all 5 harms.
    - The first versions (v1) of `LEARN-C` and `LEARN-TC` still left **2 of 5 open**: the `_debug` route and the database reset. Static code reading could not tell those routes from ordinary ones. v2 removed them by name, which is a heuristic.
- **Where we are now: `LEARN-AI` on DVRA (#32).** A model-based learner that runs *offline*, outside the request path.
  - **On the development apps:** 100% on the lab app and 98% on VAmPI. These are the apps it was tuned on, so they say nothing about generalization.
  - **Blind test on a third app (DVRA):** **77–78% coverage in 2 of 3 runs, with zero harms getting through.** Enforcement here was a plain door with live ownership checks, not the session language.
  - **What the blind test exposed:**
    - **15–20% of legitimate users were blocked as-is.** After two changes, coverage rose to 85–86% and over-blocking fell to **12.5%**.
    - The first run failed outright.
    - One harm was blocked by accident.

---

## 2. Three layers: brain, door, maze, with the evidence status of each

### Layer A, the brain (offline, compile time): `LEARN-AI`, riding on MCP

- **How it works today:**
  - The model runs **offline only**. It reads the app's code, the database schema and a sample of traffic, and proposes authority and ownership rules.
  - **The model only proposes.** Deterministic checks decide what becomes active.
  - The door enforces the approved rules at runtime, with no model involved.
- **Hostile-proposal control:** a deliberately hostile proposal, with the checks off, opened every seeded harm. With the checks on, none opened.
- **Riding on MCP:** we don't build gateway infrastructure from scratch or compete head-on with MCP gateways. The brain produces the rules and schemas they lack, and plugs into MCP or gateway infrastructure as the automatic policy provider: the content that gives the existing doors something to enforce.

### Layer B, the door (runtime): ownership checks, session language, harm controls

- **Live ownership checks (DVRA):** the door checks the boundaries the learner extracted directly against the active user.
- **Session language and opaque handles (lab only, `E1` and `E2`, #23):**
  - The compiler derives a one-time language for each session from its grant, including a dedicated header such as `X-Sudubo-Seal`.
  - Sequential ids (`3`) become random strings issued only to that session (`ga-swhgth`).
  - In the lab, this structure limits the agent to the objects in its own session language.
- **Harm controls (#28):** harm budgets, step-up (human approval above a budget) and proof-of-possession (a token bound to a key) bound a legitimate agent that was steered into harm.
  - Refunds of up to about $27,000 dropped to $180 per day.
  - A stolen token without its key succeeded in 0 of 100 attempts.
  - A cap on approval prompts is still needed, to prevent approval fatigue.

### Layer C, the maze (deception and compute wasting): open research hypotheses

- **Status: not proven.** Experiments `E3` and `E4` are not built yet. In the PoC, passive bait did nothing against an agent that went straight for the flaw, and a simple renaming was solved in one request.
- **Possible direction:** use deviations from the session language as an attacker signal, but only if an experiment shows value beyond the door's plain blocking in Layer B.

---

## 3. Code rewriting and stack rotation: the promise versus the feasibility risk (kill-risk C)

`LEARN-AI` brings the original idea of changing the code back, but two layers of it need to be kept apart:

- **Inserting the missing checks into the code (automated remediation).**
  - In the first PoC, new code with the same behavior did not stop the leak, because the logic flaw was copied along with it.
  - Now the learner identifies which ownership and authorization checks are missing from the source. Code generation can then **insert those checks** back into the app, and the verifier confirms nothing else changed.
- **Rotating the stack on an interval, and its limits.** The idea is to compile the app to a different stack on a schedule (for example Python to Go) to break infrastructure exploits. This is **the highest-risk technical axis (kill-risk C)**:
  - In `M-ISO`, fuzzing already found behavior differences (semantic drift) even after small changes. That makes verifying equivalence between Python and Go very hard.
  - Go has its own zero-days.

  It is a long-term research direction, not a proven claim.

---

## 4. Next steps: technology and market

1. **Fix over-blocking: 15–20% as-is, 12.5% after changes.** This is the most urgent technical problem in `LEARN-AI`: a security system that blocks legitimate users at this rate cannot go to production.
   - Analyze the false positives on DVRA.
   - Make the learner stable, so the first run does not fail.
   - Confirm that harms are blocked for the right reasons and not by accident.
2. **Replace the name heuristic with semantic understanding.** `LEARN-AI` already blocks the debug and database-reset routes, but only by their names. The next step is a semantic "blast radius": recognizing a destructive or administrative route by what it does, not by what it is called. It must do this without raising over-blocking on legitimate public routes.
3. **Another blind app.** One blind app is a signal, not proof. Run the exact same protocol on a fourth app, ideally in another framework: pre-register, freeze, then one as-is run.
4. **Test MCP integration.** Check in practice how `LEARN-AI` output translates directly into the configuration of an existing MCP gateway.
5. **Business validation and market interviews (no buyer, no company).**
   - Map in depth what the prior-art check found against the gap we fill.
   - Interview customers to confirm who the buyer is, whether hand-writing rules for gateways and MCP really blocks projects today, and whether they would pay for automated rule discovery and enforcement. The interview kit is in #24.
6. **Future research, ZKP (#30):** proving authority across organizations without revealing policy. A parallel, secondary track; advance it only if the interviews show demand.
