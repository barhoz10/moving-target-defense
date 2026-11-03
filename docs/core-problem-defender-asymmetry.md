# Core Problem: Creating Defender Asymmetry Against AI Attack Agents

> **Status:** [Idea] — research synthesis, not a product decision.  
> **Date:** 2026-11-02 · **Working branch:** `research/core-problem-infiboy`  
> **Purpose:** Define the problem, identify where AI agents may change attack economics, and specify how to validate a real defender advantage.

## Executive summary (one minute)

**Core problem.** Organizations must keep internet-facing applications and APIs available even when they contain unknown or unpatched vulnerabilities. AI agents may reduce the expertise, time, and cost required to investigate and exploit some of those weaknesses. Organizational processes for discovery, prioritization, remediation, and deployment do not necessarily accelerate at the same rate.

**The gap we need to prove.** Can adaptive, autonomous attackers exploit this exposure window in ways existing defenses fail to prevent adequately?

**Defense principle.** We do not need to beat the agent at being "smarter." We need to **change the conditions for successful exploitation**: invalidate valuable attacker knowledge, enforce actual capabilities and permissions, constrain repeated probing, and limit the impact of a compromise.

**Critical caveat.** Changing a URL, parameter name, or code structure is not the same as removing a vulnerability. Semantically capable agents may rediscover the new path; authorization bugs may survive every variant.

---

## 1. What is changing — and what is not

| Dimension | Working observation / hypothesis | Implication for defenders |
|---|---|---|
| Attacker capability | Reconnaissance, experimentation, and iteration can be partially automated | More attempts per unit of effort, **not** guaranteed compromise |
| Attack surface | Applications, APIs, integrations, and AI features increase system complexity | Harder to inventory and remediate every exposed path |
| Defender response time | Finding, reviewing, fixing, and deploying changes takes time | An **exposure window** remains even in functioning security programs |
| Attack economics | The marginal cost of exploring a target may fall | Exploiting more weaknesses may become economically feasible |

**Claims we must not make without evidence:** "Anyone with no experience can break into a well-protected app"; "existing security controls no longer work"; or "AI has already increased successful breaches by a specific factor."

**Narrower, defensible claim:** Some security tasks previously dependent on specialist labor may become more accessible, faster, or cheaper through agents. The real-world effects on breach rates, exploitability, and costs still need measurement.

## 2. Which parts of today's defense model may erode?

The main failure mode may not be a single security product. It may be the **implicit assumption that finding and exploiting a vulnerability is sufficiently difficult or slow for defenders to remediate it first**.

| Control or process | What may erode | What remains valuable |
|---|---|---|
| Vulnerability management | Time-to-fix may lag faster exploration and exploitation | Discovery, prioritization, and effective patching |
| Periodic penetration testing | Point-in-time visibility versus continuous adversarial probing | Deep expert testing, validation, and remediation |
| WAF / bot defenses | Attack patterns and observable blocking rules may be learned and adapted to | Correctly enforced rules, attempt limits, behavioral analysis |
| SOC / incident response | Human decision cycles may lag compressed attack chains | Telemetry, detection, and automated containment |
| Correct access control, isolation, cryptography | **Not inherently bypassed** by a more capable agent | Enforced trust boundaries and real authorization |

**Litmus test:** If a mechanism only makes a weakness harder to *discover*, AI-driven exploration might erode its value. If it enforces a condition the attacker cannot infer or satisfy merely by observing the system—for example, a valid scoped authorization—its value may persist.

## 3. Six possible mechanisms for defender asymmetry

A useful asymmetry is a **cheap, safe, enforceable defender action** that forces significant additional attacker effort or reduces the value of attacker success, without materially harming legitimate users.

| Mechanism | What it forces the attacker to do | When it is meaningful | Main limitation |
|---|---|---|---|
| **Knowledge expiry / MTD** — change attack-relevant properties in a controlled way | Revalidate assumptions or rebuild a plan | Rotation invalidates an actual exploit path or substantial preparation | Cheap rediscovery; cosmetic changes are not security |
| **Capability enforcement** — permissions scoped to identity, resource, action, context, and time | Obtain real authority rather than only knowing an endpoint | Server-side enforcement uses trustworthy authorization data | Authorized-session abuse; costly business-logic integration |
| **Contextual exposure** — expose only required capabilities in each context | Operate within a smaller allowed action set | An enforcing gateway cannot be bypassed through direct service access | Merely hiding endpoints provides no security boundary |
| **Exploration friction** — attempt budgets, step-up verification, limited diagnostic feedback | Spend more resources on repeated probing | Attempts can be linked reliably to an identity/session/resource | Botnets, disposable identities, customer friction, defender cost attacks |
| **Deception** — isolated decoys, canaries, and honeytokens | Reveal reconnaissance or expend effort on false leads | Interacting with a decoy is a strong, low-false-positive signal | Agents may identify decoys; does not replace enforcement |
| **Compartmentalization** — isolation, least privilege, and data boundaries | Cross additional trust boundaries after an initial foothold | Compromising one component does not expose other services, secrets, or data | Operational complexity; shared credentials can defeat isolation |

**Engineering constraint:** AI can generate or select defensive strategies **off the request path**. The online enforcement mechanism should be deterministic, inexpensive, auditable, and hard to weaponize into a denial-of-service or cost-exhaustion attack.

## 4. Emerging product direction [Idea — not decided]

A **protective layer in front of an existing, potentially vulnerable application** could reduce the ability to turn vulnerabilities into business impact while a patch is pending:

1. **Enforcing gateway:** validates identity, permissions, target resources, and context; internal services must not be reachable around it.
2. **Contextual capabilities:** exposes only authorized, potentially short-lived actions for the current user/workflow—not just hidden URLs.
3. **Selective MTD:** rotates among verified variants only where a meaningful increase in exploitation effort can be demonstrated.
4. **Deception and telemetry:** uses isolated decoys to detect reconnaissance and inform controlled responses.
5. **Isolation:** limits the damage from successful compromise of any single component.

**Potential tension with the current project plan:** The repository currently favors `STRUCTURE-first` regeneration. This research raises the possibility that **capability enforcement and trust boundaries** create more value than structural rotation alone. **No product decision is being changed here.** Compare approaches experimentally before choosing the initial wedge.

### Where this approach does not automatically work

- **BOLA / IDOR and business-logic bugs:** If a gateway does not know which user can access which object, it cannot independently enforce that relationship.
- **Single-step exploits:** Slow rotation may not help where exploitation requires no prior reconnaissance.
- **Shared semantic flaws:** The same vulnerability can be reproduced in every regenerated implementation. **Code diversity does not guarantee vulnerability diversity.**
- **Public API contracts:** Interfaces used by external clients must remain stable; they cannot simply disappear or change for every request.

## 5. Falsifiable research hypotheses

| ID | Hypothesis | Evidence against it |
|---|---|---|
| H1 | Agents materially improve efficiency of multi-step attacks in selected scenarios | Negligible improvement over a conventional baseline at a comparable budget |
| H2 | Part of their success depends on accumulating knowledge that a defender can invalidate | Agents succeed just as efficiently without reconnaissance, or remap almost for free |
| H3 | Verified structural rotation imposes significant attacker rework | Rotation adds only one discovery call or negligible delay |
| H4 | Dynamic capability enforcement reduces successful exploitation even when the vulnerability is known | The attacker can still reach the same forbidden outcome with an apparently valid context |
| H5 | The net defender advantage is positive | Operational costs, latency, errors, or legitimate-user disruption outweigh security benefits |

## 6. Decision experiment — before product investment

**Environment:** Authorized, isolated test applications with known weaknesses. Include separate scenarios for reconnaissance-heavy, multi-step exploitation **and** for direct or semantic/business-logic exploits. The existing SupportDesk demo is a possible starting point.

**Compare the same attacker agents under equivalent time, compute, and attempt budgets across three configurations:**

1. **Baseline:** Existing conventional defenses, static application.
2. **Rotation only:** Identical defenses plus verified `STRUCTURE` changes.
3. **Layered defense:** Identical defenses plus contextual capabilities, isolation, and deception; add targeted MTD where justified.

**Measure:** Attack objective success at fixed budget; time to successful compromise; attacker requests/tokens/compute cost; fraction of reconnaissance findings and exploits that survive switching; defender operating cost; false positives; p95 latency; and completion of legitimate user workflows.

**Supporting metric:** `DAR = incremental attacker cost / incremental defender cost` (Defender Asymmetry Ratio, **proposed study metric**, not an industry standard). Use comparable cost units. A high ratio is insufficient if the attack still succeeds at low cost, or if users are harmed.

**Possible kill criteria (set thresholds before testing):** No meaningful reduction in attack success; trivial rediscovery; vulnerabilities persisting across all variants; unacceptable latency, error rates, or operating cost; or an attacker who can trigger expensive defense operations on demand.

## 7. Decisions that remain open

- What is the first **wedge**: mitigating exploitability during the patching window, or disrupting multi-step autonomous reconnaissance?
- Which **vulnerability family** can we protect against without modifying application code?
- What authoritative information about identities, resource ownership, and business workflows can the gateway obtain?
- Do we keep the planned `STRUCTURE-first` PoC and add a capability-enforcement comparison arm?
- What are acceptable latency, availability, and customer-friction budgets for a measurable security gain?

## 8. Project context and further reading

- [Project context and risks](../CLAUDE.md) — especially sections 3, 4, 8, 9, and 10.
- [The Generated Internet](THE_GENERATED_INTERNET.md) — Proof of Rework, deception, isolation, attack economics.
- [SupportDesk PoC notes](generative-security-poc-notes.md) — existing experimental environment (legacy Hebrew source).
- [Service-Preserving Generative MTD (2026)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7611201) — structural change and semantic-agent adaptation, as summarized in project context.
- [NIST Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final) · [OWASP API1:2023 — BOLA](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/) — authorization and enforcement principles.

> **Bottom line:** Our goal is not merely to make applications less predictable. It is to make **attacker knowledge and repeated probing less useful**, and to make **a local compromise less valuable**, at a low cost to the defender.
