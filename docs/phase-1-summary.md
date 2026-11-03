# Phase 1 Summary — Problem World, Mission, Solution Directions

> **Status:** Phase 1 closed 2026-11-03. Content is [Idea] unless marked otherwise. **Branch:** `research/core-problem-bar`
> **Phase 1 goal:** define the problem world, the startup's mission, and the directions for solving it.

## 1. The problem world

**Problem (solution-free):**

> An attack attempt costs the attacker almost nothing — and even a failed attempt teaches them something. AI makes attempts nearly free and endlessly parallel. The advantage has moved to the attacker.

**The equation.** An attacker keeps going while
`P(success) × value of target > number of attempts × cost per attempt`.

**Why it is getting worse:**
- AI drives cost per attempt toward zero and makes attempts unlimited and parallel.
- The attacker needs one success; the defender must withstand every attempt.
- Failed attempts leak information that improves the next one.
- **Software monoculture is the multiplier:** knowledge gained on one target works on many, so attacker cost is amortized across targets. LLMs are trained on that monoculture — their skill is largely pattern-matching against it.

**The opening:** LLM agents pay tokens for every step. AI introduced a per-step attacker cost that the defender can multiply.

Details: [`problem.md`](problem.md) · [`core-problem-bar.md`](core-problem-bar.md) · [`core-problem-defender-asymmetry.md`](core-problem-defender-asymmetry.md)

## 2. Mission

> **Return the advantage to the defender: make every attack attempt cost the attacker more than it costs us to absorb — and make what they learn worthless.**

**North-star metric:** attacker cost ÷ defender cost per attempt (invert it by a factor X).
**Guard metric:** attacker cost per successful compromise.
**Rule:** we fall in love with the problem, not the solution. Every tool is judged only by how much it moves the equation.

## 3. Solution directions

Five levers, each a variable in the equation:

| Lever | Candidate tools |
|---|---|
| Raise cost per attempt | Proof of Work, token tax |
| Failed attempts teach nothing | Feedback starvation, LLM-specific deception |
| Lower P(success) per attempt | Code regeneration, rotation |
| Knowledge doesn't transfer | Unique verified deployment per customer |
| Success is worth less | Isolation, least privilege |

Grouped into three product directions plus one foundation:

**Foundation — Attack-economics gateway.** A layer in front of the app (API level, not only browser) that measures cost per attempt on both sides and applies the levers. Makes the ratio visible and sellable.

**Direction A — Agent cost engine.** Server-side, API-level cost imposition aimed at LLM agents: scale the token cost of every observation (token tax), compute challenges where useful, and route suspected agents into an isolated decoy world. *Gap:* existing PoW/maze products are browser- or scraper-focused; nobody taxes agent tokens.

**Direction B — Zero-information failure.** Uniform responses and consistent misdirection so failed attempts teach nothing; LLM-specific deception that exploits structural LLM properties (priors, reasoning from text). *Gap:* classic honeypots are already detected by agents; needs prior inversion (unusual real system, typical-looking decoys).

**Direction C — Non-transferable software.** Verified unique variants per deployment so exploits and knowledge don't transfer (diversity genome, behavioral verification, equivalence certificate). *Gap:* no company does backend diversity with verified behavior.

**Lever 5 (isolation)** is crowded and well funded (Kai, Reco, Rein, Corma) → integrate or partner, don't lead with it.

Details: [`competitors.md`](competitors.md) · [`variant-generation-and-verification.md`](variant-generation-and-verification.md)

## 4. Competitive position (one paragraph)

Each existing player holds one lever (Kasada: cost; Cloudflare: deception; Guardsquare/Jscrambler: client-side diversity; Kai/Reco/Rein: permissions). None is built around the attacker/defender cost equation, almost all work client-side or against bots, and none taxes LLM agents' tokens. Biggest threat: Cloudflare, which already has an AI maze, PoW and massive AI-crawler traffic.

## 5. What Phase 1 did not settle

- Which direction (A, B, C or a combination) leads the first product.
- First customer: who is hurt most by the equation.
- Real numbers: attacker cost per attempt today (scripts vs. agents) and defender cost per attempt.
- Whether STRUCTURE-first remains the PoC, given the new framing (see `CLAUDE.md` section 10).
- Naming (shortlist discussed: Allele, Unseen; GENER.NET remains the working name).

## 6. Proposed Phase 2 — validate

1. **Measure the baseline:** attacker cost per attempt (tokens, time, requests) for an LLM agent vs. a script against our own lab app, and defender cost per attempt.
2. **Cheapest lever test first:** how much do token tax + zero-information failure move the ratio, before the heavier regeneration build.
3. **Exploit-transfer experiment** for Direction C ([`experiment-exploit-transfer.md`](experiment-exploit-transfer.md)).
4. **Problem interviews** (not pitches) to find who the equation hurts most.
