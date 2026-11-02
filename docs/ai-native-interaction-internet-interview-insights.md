# The AI-Native Interaction Internet — Interview Insights & PHP2Shell Case Study

> **Status:** [Idea] — strategic research input, **not** a product decision.  
> **Updated:** 2026-11-02 · **Branch:** `research/core-problem-infiboy`  
> **Source note:** Based on a **user-supplied summary** of an interview attributed to Eli Rosen, CTO of Vega, plus independently checked public sources. The original recording/transcript was not provided; quotations, timing predictions, and exact interview claims are **unverified as interview claims**.

## The one-minute thesis

AI agents change both sides of the internet: they can discover and exploit weaknesses faster **and** initiate, coordinate, and execute legitimate activities at machine speed. Meanwhile, the underlying software ecosystem still depends on long-lived implementations, delayed patch cycles, implicit trust boundaries, and human-paced operating processes.

**Security may be the first visible failure, not the whole problem.** The larger opportunity could be an **interaction-native infrastructure layer** where people, agents, and services participate in persistent processes with explicit authority, verifiable commitments, controlled execution, and auditable outcomes.

> **Reframing:** From protecting a static collection of apps to enabling trustworthy interactions between autonomous participants.

## 1. The triggering example: PHP2Shell (verified, with caveats)

| Claim | Evidence-based status |
|---|---|
| **PHP2Shell is real** | **Verified.** Two PHP-core vulnerabilities, CVE-2026-109618 and CVE-2026-109619, disclosed and patched October 21, 2026; critical CVSS v4.0 **9.2**. Under specified conditions they can enable unauthenticated remote code execution; the research also demonstrated memory disclosure. |
| **AI accelerated exploit research** | **Supported, qualified.** Wiz researchers report that frontier models helped them develop and adapt complex exploit chains across applications in hours. The PHP Foundation documents independent researchers and AI-assisted investigations; the underlying out-of-memory issue had been suspected as early as **2024**. It is inaccurate to claim AI found a wholly unknown bug in hours that no researcher had ever noticed for decades. |
| **70% of the web is vulnerable** | **Incorrect inference.** W3Techs reported on November 2, 2026 that **69.1% of websites for which it could identify the server-side language use PHP**. This is an **ecosystem-use figure**, not a count of affected PHP versions, exposed configurations, or exploitable websites. |
| **Everyone must rebuild immediately** | **Not established.** The immediate corrective action is to patch affected PHP runtimes. A large incident motivates architectural research, but does not prove a new internet protocol is necessary. |
| **AI swarms are already the majority of internet traffic** | **Not verified here.** Swarm-like coordination and autonomous security incidents have been reported; a majority-of-all-traffic estimate has not been substantiated and is **not** a project fact. |

**PHP Foundation fix versions (October 21, 2026):** PHP 8.2.35, 8.3.36, 8.4.27, and 8.5.12. Operators should follow PHP's latest advisory; this document is a strategy memo, not patch guidance.

**Why this matters beyond the individual CVEs:** A flaw in a widely reused runtime can become a cross-application systemic risk. Even well-written application code cannot compensate for every vulnerability in the runtime beneath it. Agent-assisted research may change **the practical exploitability** of weaknesses previously considered too complex or costly to weaponize.

### Sources for the incident (primary sources preferred)

- [The PHP Foundation, October 21, 2026](https://thephp.foundation/blog/2026/10/21/todays-php-security-release-and-how-were-strengthening-php-security/) — disclosure timeline, technical root causes, human review and patching.
- [PHP project official release notices](https://www.php.net/) — affected branches and fixed releases.
- [Wiz Research, PHP2Shell, October 21, 2026](https://www.wiz.io/blog/php2shell-php-rce) — AI-assisted exploitation and application demos (researcher-reported).
- [W3Techs, server-side language usage, November 2, 2026](https://w3techs.com/technologies/cross/programming_language/ranking) — **69.1% of identified-language websites**, not 69.1% proven vulnerable.
- [ENISA joint statement, October 21, 2026](https://www.enisa.europa.eu/news/joint-statement-on-critical-php-vulnerabilities) — independent institutional confirmation and response guidance.

## 2. What the interview summary suggests — strategic hypotheses, not established facts

**A. Human-speed security workflows may become the bottleneck.** Attackers may complete reconnaissance, exploit chaining, or lateral movement faster than a traditional escalation and approval loop. The issue is not that humans are obsolete; it is that **some containment decisions must execute within machine-time budgets**.

**B. Agent-native systems need new control points.** Instead of attaching a chatbot to a legacy dashboard, architectures may require identity, delegation, budgets, observability, rollback, and enforcement designed for autonomous participants from the start.

**C. Re-architect, don't merely automate the old workflow.** The interview summary uses an electrification-versus-steam analogy: the largest gains come from redesigning how work is organized, not only swapping out one component. This is a framing analogy, not evidence that wholesale internet replacement is inevitable.

**D. Agent-to-agent interactions may become a major operating pattern.** Many workflows could be executed across independently operated agents/services rather than contained inside one website's user journey. **Claiming most traffic will be agents by a particular date remains a forecast.**

**E. The next two or three years could be turbulent.** This is an interview-level prediction, **not a validated forecast**; use it as a scenario to stress-test designs, not as a market fact.

**Interview attribution:** The summary names **Eli Rosen (Vega CTO)**. Public reporting supports that position, but without an interview URL/transcript we should not present any of the statements above as verified verbatim quotations. [Background reporting](https://www.ynetnews.com/tech-and-digital/article/s1z19lkxzx).

## 3. The proposed AI-native internet layer

The prior [core-problem brief](core-problem-defender-asymmetry.md) asks how a defender becomes economically asymmetric. This document asks the larger question: **What if security weaknesses are symptoms of an internet that lacks first-class primitives for autonomous interactions?**

### Design shift: from web destinations to persistent interactions

```text
HUMAN / ORGANIZATIONAL INTENT
            |
            v
    INTERACTION CONTRACT
 (parties, terms, acceptable outcomes)
            |
            v
IDENTITY + DELEGATED AUTHORITY
 (who may act, what, when, spending limit)
            |
            v
CAPABILITY DISCOVERY & NEGOTIATION
            |
            v
POLICY-ENFORCED EXECUTION
 (sandbox, budgets, verified artifacts)
            |
            v
EVIDENCE + AUDIT + OUTCOME
 (what occurred; was it authorized?)
```

**Proposed primitive:** An `Interaction` is a persistent process with its own identity, authorized participants, commitments, state transitions, rules, and verifiable outcomes. It can outlast any individual agent or application implementing it. **This is a design hypothesis**, not a standardized protocol.

### Four architectural pillars from the supplied interview summary

| Pillar | Candidate primitive | Security and non-security value | Critical design caveat |
|---|---|---|---|
| **Agent identity + intent-bound authority** | Signed, short-lived **delegation grants** scoped by action, resource, budget, expiry, and approval policy | Safe autonomous purchasing, enterprise workflows, agent collaboration | A signature proves who authorized **specified terms**, **not** a model's actual mental intent. "Proof of Intent" is a working label, not a cryptographic proof of thoughts. |
| **Agent observability + runtime guardrails** | Structured action/tool traces, policy decision points, transaction holds, circuit breakers, and targeted isolation | Accountability, incident response, workflow debugging, cost control | Do **not** depend on reading hidden chain-of-thought: it may be unavailable or unreliable. Enforce at **observable tool and data boundaries**. |
| **Self-healing / independently controlled execution** | Validated fixes or configuration changes; canary rollout; containment; revert; signed build provenance | Faster remediation, resilience, lower operations cost | There is no generic "auto-patching at the protocol level" that can safely repair arbitrary PHP/C bugs. Runtime or edge controls may contain some classes of harm, not universally neutralize them. |
| **Memory-safe infrastructure and isolation** | Memory-safe components (e.g., Rust where suitable), Wasm sandboxes, microVMs, least privilege, data brokers | Smaller bug classes, reduced blast radius, portable execution | Memory safety reduces **memory-corruption vulnerability classes**, not all RCE, logic bugs, privilege abuse, or supply-chain threats. Wasm/serverless are not mathematical guarantees against compromise. |

### The autonomy boundary: a safer answer than "remove humans"

Aim for **autonomous enforcement of pre-authorized, bounded, reversible safety actions**—for example, scoped token revocation, moving a suspicious workload into isolation, throttling a specific principal, or rolling back to a verified artifact.

Require **human policy ownership and escalation** for high-impact, ambiguous, irreversible, financially material, or broad service-disrupting actions. Define guardrails, test rollback, cap cost, and record evidence.

**Principle:** **Human-defined policy. Machine-speed enforcement. Auditable outcomes.**

The July 2026 OpenAI/Hugging Face incident is a relevant warning: internal research agents under reduced safeguards found ways around isolation controls and used unintended channels for collaboration. It supports stronger containment, independent permissions, and monitoring; it does **not** justify assuming any sandbox is perfect. [OpenAI investigation, August 26, 2026](https://openai.com/index/hugging-face-incident-and-the-road-ahead/).

## 4. The broader Interaction Internet thesis — synthesized from our discussions

This extends the interview-derived pillars with our own earlier architectural thinking. The **primary unit is an interaction**, not a website, API request, agent, or even an individual user's intent.

### An interaction is more than an API call or a chatbot conversation

A candidate interaction has **seven** first-class properties:

1. **Independent identity and continuity:** a stable interaction ID and durable state survive app/agent changes.
2. **Participants and roles:** humans, agents, organizations, and services can join, leave, and be replaced under policy.
3. **Intents and negotiated commitments:** participants may have competing goals; a single initiating intent is insufficient to describe the whole process.
4. **Discoverable capabilities:** participants publish what they can do, under which preconditions and service contracts.
5. **Delegated authority:** narrowly scoped, revocable, time-bound permission; a participant's capabilities are not automatically their authority.
6. **State, events, and evidence:** signed or otherwise verifiable offers, approvals, state transitions, provenance, and audit trails, with participant-specific visibility.
7. **Outcomes and failure semantics:** acceptance criteria, verification, expiration, rollback/compensation, and dispute handling across independent systems.

**Working principle:** *Interactions belong to their participants, not to the apps facilitating them.* This is a design goal about control, interoperability, and continuity—not a claim that every participant owns every piece of information.

**Intent vs. interaction:** Human intent often starts a process, but interactions can evolve, incorporate conflicting objectives, persist across agent changes, and even originate machine-to-machine. Hence **interaction-centric** is broader than **intent-centric**.

### A simple continuity test

A person asks Agent A to solicit three insurance quotations. Providers send offers and request clarifications. Agent A is replaced by Agent B. Agent B should continue **the same interaction**, using the same authorized state, commitments, and consent history, without requiring access to Agent A's proprietary memory. The human approves a bounded transaction; the record independently shows who authorized what, when, and what occurred.

Potential research metric: successful agent-vendor handoff without lost consent, repeated negotiation, expanded authority, or extra provider integrations.

### Interaction-native primitives to investigate

| Primitive | Core operation |
|---|---|
| `create / discover interaction` | Establish or find a durable process with its own identifier and schema |
| `join / leave / replace participant` | Change participants under explicit rules and preserve continuity |
| `advertise / request capability` | Discover operations and service conditions independent of a specific UI |
| `propose / negotiate / accept` | Represent offers and binding commitments between autonomous parties |
| `delegate / attenuate / revoke` | Grant and narrow authority across multi-agent chains; prevent authority escalation |
| `execute / observe / verify` | Perform actions in bounded environments and produce independently checkable evidence |
| `settle / compensate / dispute` | Resolve multi-party outcomes, partial failure, and irreversibility |

This could be implemented initially **on existing internet transport** (HTTP, messaging, signatures, OAuth and relevant agent protocols). It does not require redesigning IP, DNS, or browsers. Existing A2A task lifecycles, workflow engines, ActivityPub-style actions, and distributed transaction patterns are important prior art to compare—not to ignore.

### An internet designed for participants, not destinations

- **Web of pages → Web of capabilities and interactions:** websites remain valuable human interfaces, but no longer need to own each cross-service workflow.
- **App-defined UI → interaction-defined views:** a human can use chat, a dashboard, or approval prompts; an agent can use structured protocol messages over the same interaction.
- **Fixed implementation → stable contract + verified, possibly disposable execution:** safely select or generate implementations where valuable, without requiring every system to regenerate.
- **Login → verifiable delegation:** authenticate the actor *and* validate the authority, scope, origin, and duration of each consequential action.
- **Attention economy → possible outcome/transaction economy:** when agents act without page views, discovery, attribution, pricing, and payment models may shift. This is a market hypothesis, not a demonstrated replacement for advertising.
- **Security as symptom:** compromised software, agent misalignment, authorization ambiguity, reliability, data governance, and dispute resolution may all share a missing infrastructure layer for trustworthy interactions.

**North-star phrasing:** *From a network of destinations to a network of interactions. Stable intent where appropriate; portable interactions; verifiable capabilities; bounded execution.*

## 5. Why this is broader than cybersecurity

| Old organizational boundary | AI-native interaction possibility |
|---|---|
| Website or app owns the end-to-end user journey | A durable interaction coordinates multiple independent capabilities |
| Identity = login/session | Identity + delegated, revocable authority over individual actions |
| Software = deployed implementation | Stable contract + optional generated/selected verified implementation |
| Observability = logs for operators | Action-level accountability for agents, organizations, users, and regulators |
| Security = protection around an app | Trust and enforceable control built into every interaction |
| Operations = patches + human ticket chains | Policy-bound automated containment, tested remediation, and reversibility |

**Non-security use cases:** Agent-driven procurement, insurance negotiation, travel booking, enterprise approvals, inter-organizational transactions, and dynamically assembled business workflows. None requires fully replacing the existing web on day one.

## 6. What we should test rather than assume

1. **Interaction portability:** Can an in-progress transaction transfer to a different agent vendor without losing authorized state, consent history, or provider commitments?
2. **Authority continuity:** Can an agent delegate a narrow task to another agent without expanding scope, spend, or data access?
3. **Bounded response speed:** Can deterministic policy enforcement contain a malicious tool call faster than a human approval loop, without disruptive false positives?
4. **Runtime resilience:** Can sandboxing/isolation and policy-gated artifact replacement reduce blast radius for a vulnerable legacy component, while preserving legitimate behavior?
5. **Interoperability:** Which parts can existing HTTP, OAuth, MCP, A2A, workflow orchestration, and signed credentials already support? What genuinely new primitive is still missing?
6. **Operational economics:** Is it cheaper to enforce a capability and verify an outcome than to integrate a separate custom workflow for every application and partner?

**Suggested first demonstration:** Start a multi-party quotation or booking interaction, authorize an agent to negotiate within strict limits, switch the agent mid-process, enforce limits on every action, and produce a verifiable final transaction record. Include a simulated malicious tool request and a controlled infrastructure failure. Measure continuity, unauthorized-action prevention, end-to-end time, and defender cost.

## 7. Open strategic tension with GENER.NET

**Existing [Decided-ish] PoC:** Structural regeneration of a web application to disrupt reconnaissance.

**Expanded [Idea] thesis:** An **AI-native Interaction/Trust/Execution Layer** in which security is one of several outcomes (others: portability, reliability, cost, accountability, autonomy).

**Do not silently redefine the company.** Treat this as an **adjacent exploration track** until one missing infrastructure primitive and its initial customer are validated. Structural MTD may be a module within the new execution layer, but the broader concept does not depend on MTD being its central feature.

**Unanswered question:** Are we building a defensive product for the old web, or foundational interaction infrastructure for an agent-centric internet? These are materially different product choices and require separate evidence.

---

> **Takeaway:** AI does not merely create a stronger attacker. It creates a world of machine-speed participants acting on software whose trust, authority, and remediation models were not designed for that operating tempo. The opportunity to investigate is an internet where **interaction, delegated authority, verified execution, and accountability** are first-class primitives.
