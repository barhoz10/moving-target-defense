# 2027 Sketch — The Agent Internet, Its Attacks, Our Defense, and the Front-Page Moment

> **Status:** [Idea] — a forward sketch for founder debate, not a forecast we stand behind and not a decision. **Date:** 2026-11-04 · **Author:** Bar (drafted with Claude)
> **Builds on:** `BREAKTHROUGHS.md` (#2: the adversary runs cyber operations), `docs/PROBLEM.md` v2 (PR #18), `docs/cost-baseline-literature.md` §8 (cost forecast), `docs/experiment-authority-enforcement.md` rev. 2 (PR #16).
> **Labels:** **[Trend]** = extrapolated from a published trend · **[Bet]** = our assumption · **[Proposal]** = what we would build or do.

## TL;DR

1. **The internet of 2027 is used by agents acting on someone's behalf.** The big change is not new websites; it is that most actions arrive with **delegated authority** from a person or a company.
2. **The 2027 attacker runs an operation, not an exploit.** Cheap AI runs research → targeting → access → lateral movement → harm, often by **borrowing** an agent's valid authority instead of breaking in.
3. **The defense that still works is a boundary on what each actor may do**: scoped, short-lived, harm-budgeted authority on every action, learned automatically, with deception and operation-level sensing around it.
4. **Front-page moment [Proposal]: "We published our bugs."** A live, public siege of an app whose vulnerabilities we disclose in advance. The world's AI agents and hackers attack it. Harm stays bounded and measured in public. It is gated on the authority experiment succeeding first.

---

## 1. What the agent internet looks like in 2027

| Layer | 2027 picture | Basis |
|---|---|---|
| **People** | Delegate tasks (buy, book, file, code, operate SaaS) to personal and work agents | [Trend] consumer and enterprise agent adoption |
| **Agents** | Long-running and multi-step. Agent task length doubles about every 4.3 months (METR), so agents run **multi-day** tasks by late 2027 | [Trend] METR; [Bet] that it continues |
| **Agent protocols** | Tool access (MCP-class), agent-to-agent messaging (A2A-class), agent payments and signed agent identity become common plumbing | [Trend] protocol launches 2025–2026; [Bet] wide adoption |
| **Tools and APIs** | Every SaaS and internal system exposes tools for agents; many are thin wrappers over **legacy web apps** | [Bet] |
| **Legacy apps and data** | Still the same PHP / Rails / Java apps and databases underneath, still with known bugs; patching still takes ~43–55 days | [Trend] DBIR 2026, Edgescan 2026 |

**The key shift:** traffic is no longer "anonymous user vs app". It is **"agent, carrying someone's authority, calling a tool"**. Who may do what, on whose behalf, becomes the center of security.

## 2. What attacks look like in 2027

| # | Attack | How it works | Why 2027 |
|---|---|---|---|
| T1 | **Autonomous cyber operations** | Agent swarms run OSINT (photos, imagery, social) → target selection → social engineering → exploitation → lateral movement → harm | Cost per attempt falls ~5–50x/yr (our forecast). Campaigns at ~$25/target already reported. Mid-market becomes worth attacking at scale |
| T2 | **Borrowed authority (agent hijack)** | Injected content steers a legitimate agent into an allowed but harmful action: bulk export, payment, mass delete. No break-in needed | Agents hold real grants; classic authorization sees a valid request |
| T3 | **Tool and agent supply chain** | Malicious or compromised tool servers, poisoned tool descriptions, impersonated agents in agent-to-agent chains | Tool ecosystems grow faster than review |
| T4 | **Disclosure-speed exploitation** | A new CVE is weaponized in hours; legacy apps stay exposed for weeks | Mandiant TTE ≈ −7 days; 23% of KEVs exploited on or before publication |
| T5 | **Denial-of-wallet** | Attackers force the defender's own AI agents and pipelines to burn budget | AgentDoS: 36 resource-exhaustion vulns in 16 of 20 agents |

**What stops working:** defenses that depend on the attacker's cost or ignorance (rate limits, token tax, obscurity, moving target alone). A 10x cost defense is cancelled in ~7–17 months.

## 3. The architecture and defense mechanisms [Proposal]

**Principle (unchanged from `CLAUDE.md` §4):** AI decides and learns offline; a **deterministic kernel** enforces on the hot path.

```
            ┌───────────────────────────── OPERATION SENSING ─────────────────────────────┐
            │  correlates steps across surfaces and time · seeded deception (OSINT + app)  │
            └──────────────────────────────────────────────────────────────────────────────┘
 person ─► agent ─► [ AUTHORITY GATEWAY ] ─► tool / API ─► legacy app ─► [ DATA BROKER ] ─► data
                     │ scoped, short-lived, attenuable grant on every action
                     │ bound to: identity + delegation chain + intent + harm budget
                     │ verified by signature (or ZKP across org boundaries)
                     ▲
            [ AUTHORITY LEARNER ]  learns who-owns-what / which action needs which grant
                                   from code + schema + legitimate traffic (offline)
            [ VERIFIED HARDENING ] regenerates legacy code to remove dangerous patterns,
                                   checked equivalent (the PoC verifier); rotation = detection
```

| Mechanism | What it does | Maps to |
|---|---|---|
| **Authority gateway** | Every action carries a scoped, short-lived grant; the gateway checks it and does not need the app's business logic | T1, T2, T4; experiment rev. 2 |
| **Harm budget per grant** | Limits on rate, size and value per grant (e.g., "export ≤ 50 rows/hour"). A hijacked or stolen grant causes **bounded** harm | T2, stolen grants |
| **Authority learner** (the moat) | Learns the authority binding automatically; measured for accuracy and poisoning resistance | Experiment rev. 2 |
| **Data broker** | Least-privilege data window outside the app; a live exploit reads only what the grant allows | PoC M-ISO (6 leaked credentials → 0) |
| **Delegation proofs** | Agent-to-agent and cross-org: prove "I hold a valid grant for this action" without revealing the policy (signed capabilities first; ZKP if it hides something that matters) | T3; D6 in `PROBLEM.md` |
| **Operation sensing + deception** | Correlates steps that look harmless alone; plants marked decoys in public and app surfaces so an operation reveals itself | T1; Ayzenshteyn et al. USENIX '25 |
| **Verified hardening** | Removes dangerous patterns in legacy code, verified equivalent; rotation and deception as detection add-ons | PoC `[Decided-ish]` product story |
| **Cheap, deterministic hot path** | No LLM call per request; fixed cost per check | T5; kill-risk D |

**What we claim:** bounded, measurable harm and early detection at the steps we control. **What we don't claim:** absolute protection, or control over OSINT and physical-world steps.

## 4. The front-page moment [Proposal]

### The event: "We published our bugs."

We run a realistic app (multi-tenant SaaS with payments) with **known, unpatched vulnerabilities**, and we **publish them**: source code, the vuln list, and our defense design. Then we invite everyone to attack it:
- the world's AI agents, including frontier labs' cyber agents;
- top human hackers;
- anyone with a laptop.

A live public scoreboard shows:
- attempts made (expected in the millions);
- attacker compute spent;
- harm achieved: rows leaked, money moved, admin taken. **The target is that this stays at zero or bounded.**

**Why it makes the front page:**
- **Counterintuitive.** Security has always relied on secrets; this defense works even when the attacker knows everything. That is the thesis, demonstrated.
- **Spectator-friendly and measurable.** A live counter, a bounty, a clear win or lose.
- **Timely.** It answers the 2027 headline fear (AI agents attacking at scale) with data, not claims.

### The capability we expose alongside it

- **Open-source authority gateway + harm budgets:** "put it in front of any app in an afternoon." It runs in the event itself, so anyone can reproduce the result.
- **A public report:** every attack run, every log, cost per successful compromise vs our defense cost. This becomes the reference dataset for AI cyber operations.
- **Optional companion:** a rebuild of a real, public incident chain (e.g., the HF July 2026 intrusion) in our lab, showing the same operation ends in bounded harm.

### Gates (it must not run before these pass)

| Gate | Pass criterion |
|---|---|
| G1 — Lab proof | Authority experiment rev. 2 meets its thresholds: learned binding, harm ≤ 10%, over-block ≤ 2% |
| G2 — Private siege | Invited red teams and a few frontier-lab agents attack for 2–4 weeks; harm stays bounded |
| G3 — Safety and legal | Fully isolated infrastructure, no real user data, clear rules of engagement, legal review, a bounty program |
| G4 — Kill switch | If a real break happens, we publish it honestly and fix it. The report is part of the event either way |

**Biggest risk:** a public break is very visible. A G2 failure must stop the event, and a public failure must be handled as a published finding, not hidden.

### Rough 2027 timeline [Bet]

| When | Milestone |
|---|---|
| Q4 2026 – Q1 2027 | G1: authority experiment rev. 2; 10+ buyer interviews; design partners |
| Q2 2027 | G2: private siege with invited red teams and labs; open-source gateway alpha |
| Q3 2027 | **Public siege** + open-source launch + live scoreboard |
| Q4 2027 | Public report: "AI cyber operations vs authority boundaries" |

## Open questions

1. Is the delegated-authority internet in §1 real for our first buyers in 2027, or still mostly web apps (R01/R14)?
2. Should the event's app be agent-facing (tools, MCP-class) or a classic web app? It is more newsworthy agent-facing, and easier to win as a classic web app.
3. Do we partner with a frontier lab for the event (credibility, their agents) or keep it independent?
4. Which buyer does the front-page moment pull in: AppSec, CISO/SOC, or the platforms that host agents?
