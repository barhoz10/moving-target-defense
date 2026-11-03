# Reframe: Authority Over Outcome, Not Cost Over Effort

> **Status:** [Idea] — reframe in response to partner review, 2026-11-03. **Branch:** `research/core-problem-bar`
> **Supersedes the center of gravity of** the cost-per-attempt lens (now a section of `PROBLEM.md`). Cost economics stays as a *secondary* lens, not the headline.

## The partner's three critiques (accepted)

1. **We defined the problem through the attacker, not through the harm.** The goal is not to make the attacker work hard. It is to prevent a harmful outcome **even when the attacker operates with enormous efficiency**. Making attacks expensive is a means, and it fails if the attacker still succeeds cheaply.

2. **"Raise the attacker's cost" rests on a fragile assumption.** We assumed the attacker's cost is model tokens. But an agent uses tokens only for planning and runs the actual work through scripts, local code, specialized tools and parallel actions that cost ≈0. **A token tax taxes only the already-cheap part.** Our own PoC showed this: the semantic agent re-mapped in ~1 request and beelined to the vuln.

3. **We focused on how the software is implemented, not on the authority to act.** In a world where agents operate services on behalf of people and organizations, the central question is not how the code is written, but **who is allowed to perform which action, on whose behalf, under what conditions, and with what consequences.** Code diversity does not touch this.

## Why the critiques hold — our own evidence

- **PoC bottom line:** "Only the patch and the data boundary (isolation) stopped exfiltration. The moving target is a detection/cost layer, not a barrier." → critique 3: the authority/data boundary won, not the implementation.
- **Cost-baseline review:** output tokens dominate the *model* cost, but that is only the planning slice; execution runs cheap. → critique 2.
- **Denial-of-wallet (AgentDoS):** an imposed token tax can be turned back on us. → critique 2.

## The shift in center of gravity

The economic equation (cost per attempt) drops from headline to **secondary metric**. The new headline is outcome- and authority-centric:

> **A capable attacker — even operating with enormous efficiency — should be unable to achieve a harmful outcome, because they lack the authority to perform the action, not merely because the path is hard to find.**

This reorders the project, it does not discard it:

| Layer | Old role | New role |
|---|---|---|
| **Capability / authority enforcement** (who may do what, for whom, under which conditions) | one lever among five | **the load-bearing wall** |
| **Isolation / data boundaries** (limit the blast radius) | lever 5, "partner, don't lead" | **co-load-bearing** (PoC-proven) |
| **Diversity / regeneration** (structure, stack) | the core thesis | **a cost/detection layer around the wall** |
| **Cost / deception / token tax** | the headline | **secondary: raise cost and detect, never the barrier** |

This merges the two research tracks: infiBoy's defender-asymmetry and interaction/authority docs move to the center; the monoculture/diversity work becomes supporting structure.

## The one question the product lives or dies on

Authority enforcement requires the gateway to know **who owns which object and who may do what**. That is powerful, but it implies deep integration with the customer's business logic — exactly what `CLAUDE.md` flagged as "costly and invasive." Diversity, by contrast, promised to work **without touching the customer's code**.

> **Central open question: how do we enforce authority without requiring the customer to wire us into their business logic?**

Candidate directions to investigate (not decided):
- **Learn ownership from traffic:** infer user→resource relationships by observing authenticated sessions (as API-discovery tools already map endpoints).
- **Bind session to resource at the gateway:** issue scoped, short-lived capabilities at login/authZ time, so the gateway enforces "this session may touch these objects" without re-deriving business rules.
- **Data broker / projection:** the PoC's M-ISO window — the data layer exposes only what the current context is entitled to, enforced independently of the app (proven to cut 6 leaked creds → 0).
- **Authority as a contract, not code reading:** the customer declares policies (who/what/conditions) once; the gateway enforces them. Connects to the interaction-internet "delegated authority" primitive in `ai-native-interaction-internet-interview-insights.md`.
- **Zero-knowledge proof of authority (ZKP):** an actor attaches to each action a cryptographic proof that it holds a valid capability for *this action on this resource at this time*, under a policy the customer defined. The gateway **verifies the proof without learning the full authorization policy and without reading the data**. This directly serves the central question (enforce authority without business-logic integration) and strengthens critique 1: without a valid proof the action is simply denied — the harmful outcome is prevented, not merely made expensive, regardless of attacker efficiency.

### ZKP direction — what to work out (open)

This is the primary candidate to develop. Points to settle:
- **The statement being proven.** Likely form: "identity I holds authority A over resource R at time T, under policy P." Who establishes the R↔owner binding remains the real source-of-truth question; ZKP proves the statement without disclosure, it does not invent the ground truth.
- **ZKP vs. signed capabilities.** Where is full zero-knowledge actually needed, versus a signed, attenuable capability token (macaroons / Biscuit / UCAN) being sufficient? Define the specific value the ZK property adds beyond a signed grant (e.g., hiding the policy, the delegation chain, or the identity from the verifier).
- **Delegation chains.** Proving that authority passed down an agent→agent→human chain with attenuation only (no escalation), without revealing the chain.
- **Cost and kill-risk D.** Who pays proof-generation cost; ensure an attacker cannot force us to generate expensive proofs on demand (cost-exhaustion). Verification must stay cheap and deterministic on the hot path.
- **Trust model.** Who holds the proving key/secret; what happens if an agent is compromised (ZKP proves knowledge of a secret, so the problem shifts to protecting that secret).
- **Regeneration angle (secondary):** proving a generated variant preserves behavior without revealing its code — connects to the verifier and the equivalence certificate.

## What this changes in the plan

- **Keep** the exploit-transfer experiment (it still tests whether diversity adds a real cost layer), but **demote** it from "proves the thesis" to "sizes a supporting layer."
- **Add** as the priority experiment arm: **capability/authority enforcement** — can a gateway stop a known-vuln exploit (e.g., BOLA/IDOR, the double-refund) by authority alone, with minimal business-logic integration? This is the PoC's M-ISO, generalized. Test both a signed-capability version and a ZKP version, and compare what the ZK property buys.
- **Reframe the mission** (see `PROBLEM.md`): harm-prevention and authority first; cost/diversity as supporting layers.

## Related docs

- `PROBLEM.md` — shared problem doc; its "Secondary lens: attack economics" section holds the cost-per-attempt framing.
- `core-problem-defender-asymmetry.md` — capability enforcement, six mechanisms (now central).
- `ai-native-interaction-internet-interview-insights.md` — delegated authority primitive.
- `cost-baseline-literature.md` — why token tax taxes only the cheap part; denial-of-wallet.
- PoC `projects/poc-structure-mtd/SUMMARY.md` (PR #2) — isolation/data boundary was the only thing that stopped exfiltration.
