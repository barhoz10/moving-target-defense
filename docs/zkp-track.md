# ZKP Track: Proving Authority Across Organizations

> **Status:** [Idea]. This is a research track for debate, not a decision. **Date:** 2026-11-04.
> **Related:** `docs/experiment-authority-enforcement.md` (the ZKP arm, PR #16), `docs/VISION_2027.md` §6 (the full stack, PR #20), lab results in PRs #23, #26, #28 and #29.

## TL;DR

1. **Privacy, not security.** Zero-knowledge proofs add privacy, not security. A signed capability already proves "this grant is real". A ZKP proves the same thing **without revealing** who the user is, what the policy says, or what else the agent may do.
2. **Within one organization, signatures are enough.** The door and the app belong to the same company, so there is nothing to hide from yourself. That covers most of what the lab has built.
3. **ZKP matters between organizations.** When an agent from company A acts inside company B, A has things to hide: its customers, its internal policy, and the shape of its permissions.
4. **Prove once per session, not on every request.** Verify the proof once, issue a short-lived session key bound to the grant, then sign each request with that key (+POP, already built: 4.5% added latency in the lab).
5. **Next step:** check for demand in the problem interviews, write this one-page spec, then run a small three-arm benchmark with a decision rule fixed in advance.

## 1. The scenario

An AI agent works for **company A**. It needs to perform an action at **company B**, for example opening a ticket, reading an order, or requesting a refund, through B's agent door.

**B needs to know:**
- the agent holds a valid grant from A for this action;
- the action is within the grant's harm budget (amount, rows, rate);
- the grant is current (not expired, not revoked).

**A wants B not to learn:**
- which user the agent acts for;
- A's internal policy (who in A may do what);
- the agent's other grants;
- the delegation chain inside A (who delegated to whom).

## 2. How it works at scale

```
Once per session (or when the agent crosses into another organization):
  agent ──► builds a proof: "I hold a grant from A for action X, within budget Y"
  door  ──► verifies the proof (once)
        ──► issues a short-lived session key bound to that grant

Every request after that:
  agent ──► signs the request with the session key   (+POP)
  door  ──► checks the signature                     (a fraction of a millisecond)
```

| Step | Who pays | Rough cost (to measure, see §4) |
|---|---|---|
| Building a proof | The agent, client side | Hundreds of milliseconds to seconds, depending on the scheme |
| Verifying a proof | The door, once per session | A few milliseconds for SNARKs such as Groth16 or PLONK, roughly constant in the policy size |
| Each later request | The door | Same as +POP |

**The scale risk is denial-of-wallet** (kill-risk D). An attacker can send many bogus proofs and make the door burn CPU verifying them. Mitigations to test:
- cheap checks before verification (rate limits, a basic identity check);
- caching proofs that were already verified;
- a per-source cap on verifications.

## 3. Threat model

| Attack | What we expect to stop it |
|---|---|
| Forged proof | Soundness of the proof system |
| Replay of a valid proof | Nonce or session binding; a short validity window |
| Stolen session key | +POP binding; a short key lifetime |
| Proof valid but grant revoked | Revocation check (an accumulator, or a short-lived grant) |
| Flood of bogus proofs | The pre-checks and caps in §2 |
| B learns more than intended | Measure what each scheme reveals (§4) |

## 4. Benchmark: three arms, one scenario

| Arm | Example library | What it hides |
|---|---|---|
| **Signed capability** (baseline) | Biscuit, macaroons | Nothing: B sees the whole grant |
| **Anonymous credentials** | BBS+ signatures, Privacy Pass | User identity; it can reveal only chosen attributes |
| **Full ZKP over the rule** | Noir, Circom (a SNARK circuit for "grant covers action X within budget Y") | Identity, policy and other grants |

**Measure in each arm:**
- what B can see (a checklist: user, policy, other grants, delegation chain);
- time to build a proof, time to verify one, and proof size;
- door CPU under a flood of bogus proofs;
- integration effort for the agent side and the door side;
- added friction for a legitimate agent.

**Setup:** two lab organizations. Company A issues grants; company B runs the existing agent door. The proof is checked at session opening, and the rest of the session uses +POP. Our own isolated lab only.

## 5. Decision rule (fixed before running)

- **Adopt ZKP for v1 only if both hold:**
  - it hides something that interviewed buyers said they must hide;
  - verification stays cheap under flood: door CPU stays bounded and legitimate sessions are unaffected.
- **If anonymous credentials hide enough:** prefer them, because they are simpler and more mature than full circuits.
- **Otherwise:** signed capabilities for v1, and ZKP as a later differentiator for cross-organization agents.

## 6. Demand check: questions for the problem interviews

1. Will your AI agents call systems of other organizations (partners, suppliers, customers), or receive calls from theirs?
2. When that happens, what must the other side not learn: the user, your policy, your other permissions?
3. Today, how do you prove to a partner that a request is allowed? What do you share to do that?
4. Would you accept a proof that reveals nothing but "this is allowed", instead of sharing your access lists?

If no interviewee needs this in the next year, ZKP stays a later bet. If several do, it moves up.

## Open questions

1. Which proof system: a SNARK with a trusted setup (Groth16), a universal one (PLONK), or a zkVM such as RISC Zero or SP1, where the rule is written in ordinary code?
2. How is a grant revoked without revealing which grant it was?
3. Can the learned authority model (PRs #26 and #29) be compiled into a circuit automatically?
4. Does a standard exist or emerge for cross-organization agent delegation (for example in agent-to-agent protocols) that we should align with?
