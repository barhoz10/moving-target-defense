# Reframe: The Adversary Runs Cyber Operations, Not Single Attacks

> **Status:** [Idea] — founder input for debate in `docs/PROBLEM.md` (PR #18). Not a decision. **Date:** 2026-11-03 · **Author:** Bar
> **Original:** Hebrew, translated to English below.

## The input (translated)

> We started from: the internet is built in layers that contain many security holes. How do we transform them so the adversary wastes a lot of compute and the problem becomes harder?
>
> We then reached an understanding: there are next-generation attacks whose sophistication is outside the box. An adversary that "knows everything" can effectively become anything, which takes it outside the scope of classic cyber. We concluded that an adversary can run a **cyber operation**, not only research. Managing a cyber operation includes research, but spans different domains and areas of expertise. So **the problem is defending against cyber operations.**
>
> Example: from one photo, the adversary works out the company's location, pulls satellite imagery, and uses vision capabilities to achieve a goal.

## What this changes

| Before | After |
|---|---|
| Unit of attack = one attempt / one exploit against one layer | Unit of attack = an **operation**: a campaign of many steps across domains |
| Attacker = a scanner or a pentest agent | Attacker = an orchestrator that combines OSINT, vision, social engineering, software exploitation and physical-world knowledge |
| Defense question = "make each attempt expensive" | Defense question = "where can the operation be broken, and at which steps do we own the ground?" |

## Why it is plausible (evidence already in the repo)

- **Hugging Face, July 2026** (`CLAUDE.md` §3): ~17,600 reconstructed attacker actions chaining a dataset config, file disclosure, template injection, credentials and lateral movement. That is an operation, not an exploit.
- **Anthropic threat report, Sep 2026** (`cost-baseline-literature.md` §5): the biggest risk is AI help *across the attack chain*, not exploit creation alone.
- **Cost forecast** (`cost-baseline-literature.md` §8): each step gets ~5–50x cheaper per year, so whole multi-step operations become affordable for far more actors.

## Open points

1. **Scope.** "Defend against cyber operations" covers everything (OSINT, physical, people, software). We need to choose which steps of the operation we defend.
2. **Where we own the ground.** We cannot stop someone reading satellite imagery or a public photo. We can control what an identity or agent is allowed to do once it reaches our systems, and what data is exposed.
3. **Operation-level defense.** Can the defender also act at the operation level, by correlating steps across time and surfaces, or by running its own deception operation (cf. Ayzenshteyn et al., USENIX Security 2025)?
4. **Buyer.** Who buys "operation-level" defense? This may point to a different buyer than the AppSec lead (R16).
