# The Problem: Attack Attempts Are Cheap, and Teach the Attacker

> **Status:** [Idea] — anchor problem statement, solution-free. **Date:** 2026-11-03 · **Branch:** `research/core-problem-bar`
> **Rule:** we fall in love with the problem, not the solution. Every concept (regeneration, Proof of Work, deception, …) is a tool judged only by how much it moves the equation below.

## Problem statement

> **An attack attempt costs the attacker almost nothing — and even a failed attempt teaches them something. AI makes attempts nearly free and endlessly parallel. The advantage has moved to the attacker; we need to move it back to the defender.**

## The economics

An attacker keeps going as long as:

```
P(success) × value of target  >  number of attempts × cost per attempt
```

- **AI drove cost per attempt toward zero** and made the number of attempts effectively unlimited and parallel.
- **The attacker needs one success; the defender must withstand every attempt.**
- **A failed attempt is not a loss — it is information.** Error messages, response differences and timing make the next attempt better.
- **Knowledge is reusable.** What works on one target often works on many (software monoculture is the multiplier), so the attacker's cost is amortized across targets.

Each attempt is cheap, informative and worth making even when it fails.

## The levers (every variable in the equation)

| Lever | How | Candidate tools |
|---|---|---|
| **Raise cost per attempt** | Charge the attacker compute or tokens for every step | Proof of Work, token tax |
| **Failed attempts teach nothing** | No feedback, or misleading feedback | Feedback starvation, deception |
| **Lower P(success) per attempt** | What worked yesterday doesn't work today | Code regeneration, rotation |
| **Knowledge doesn't transfer** | What was learned on one target is worthless on the next | Unique verified deployment per customer |
| **Success is worth less** | Breaking one component yields little | Isolation, least privilege |

## Insight: AI attackers are the most taxable attackers

A classic script really does cost ~0 per attempt. **An LLM agent pays for every step in tokens** — for every response it reads and every decision it makes. AI introduced a per-step cost that the defender can multiply: each response costs us microseconds of CPU and costs the agent tokens.

Build only on structural LLM properties, not temporary ones:
- **Structural (likely to persist):** every observation must be processed (cost > 0); reliance on learned priors; reasoning from text in the environment; slow per step relative to software.
- **Temporary (improve every year):** context-window size, hallucination rate, price per token. A token tax must therefore scale with how much the attacker reads, not be a fixed amount.

## Metrics

- **Primary:** cost ratio per attempt = attacker cost per attempt ÷ defender cost per attempt. Today it favors the attacker; the goal is to invert it by a factor X.
- **Secondary:** attacker cost per successful compromise — catches the case where each attempt is expensive but the attacker still succeeds cheaply overall.
- Supporting: information gained per failed attempt; share of attacker knowledge that transfers to a new variant or target.

## Why this framing

- **Solution-free** — tools move variables; none is the identity of the company.
- **Measurable** — cost per attempt can be computed on both sides.
- **Customer-independent** — the customer comes next: whoever this equation hurts most.
- **Explains "why now"** — AI flipped the equation, which opens a window to flip it back.

## Open questions

- What is the real attacker cost per attempt today, for scripts vs. LLM agents, and the defender cost per attempt (inspection, logging, alert triage)?
- Which lever gives the largest change in the ratio per unit of defender effort?
- How much information does a typical failed attempt leak, and how much of it can be removed without hurting legitimate users?
- Who is hurt most by this equation — that is the first customer.

## Related docs

- [`core-problem-defender-asymmetry.md`](core-problem-defender-asymmetry.md) — patching window, six asymmetry mechanisms.
- [`core-problem-bar.md`](core-problem-bar.md) — monoculture as multiplier, non-transferable exploits.
- [`variant-generation-and-verification.md`](variant-generation-and-verification.md) and [`experiment-exploit-transfer.md`](experiment-exploit-transfer.md) — one tool (regeneration) and how to test it.
