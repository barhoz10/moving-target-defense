# Competitor Map by Lever

> **Status:** [Idea] — research snapshot, 2026-11-03. **Branch:** `research/core-problem-bar`
> Organized by the five levers of the attack equation in [`PROBLEM.md`](PROBLEM.md) (secondary lens: attack economics). Items marked *(from memory)* were not re-verified in this pass.

## Summary

- **Nobody is built around the equation itself.** Each player holds one lever: Kasada (cost), Cloudflare (deception), Guardsquare/Jscrambler (diversity), Kai/Reco/Rein (permissions). No one sells the attacker/defender cost ratio as the product.
- **Almost everything works on the client side or against bots.** PoW, mazes and polymorphism live in the browser or mobile app. An attack agent talking directly to the API bypasses all of them.
- **No one taxes the LLM agent's tokens.** PoW charges CPU; agents pay in tokens — the larger multiplier is unclaimed.
- **Warning:** research shows LLM agents already detect and avoid classic honeypots. Deception alone won't be enough.
- **Most dangerous player: Cloudflare** — AI maze, PoW, bot detection and >50B AI-crawler requests/day on its network. If it aims this at attack agents, it gets there fast.

## Lever 1 — Raise cost per attempt (PoW / compute)

| Player | What | Limitation |
|---|---|---|
| **Kasada** | Asymmetric proof-of-work so attacks cost too much; attacker pays CPU instead of defender paying bandwidth; difficulty reportedly rises with abusive volume | Browser/bot level only; no independent evaluation of the real cost increase found |
| **Anubis** (open source) | Hashcash-style PoW before access; adopted mainly by Git forges and FOSS projects | Requires JavaScript; cost to real users (LWN chose not to deploy) |
| Cloudflare Turnstile, Friendly Captcha *(from memory)* | Challenge / PoW-based bot friction | Browser level |

## Lever 2 — Failed attempts teach nothing (deception)

| Player | What | Limitation |
|---|---|---|
| **Cloudflare AI Labyrinth** | Sends suspected crawlers into AI-generated decoy pages to waste their compute instead of blocking (blocking tips them off) | Aimed at scrapers, not attack agents |
| Thinkst Canary, Acalvio, CounterCraft *(from memory)* | Classic deception / honeytokens | Internal networks; not designed against LLMs |
| Research & open source on anti-LLM deception (e.g., agent-honeypot, LLM honeypots; Ayzenshteyn et al. USENIX '25 in `CLAUDE.md`) | Decoys, fingerprinting and traps for LLM agents | No funded companies found; papers show agents learning to spot honeypots |

## Levers 3–4 — Lower P(success) and stop knowledge transfer (diversity)

| Player | What | Limitation |
|---|---|---|
| **Guardsquare** | Compiler-based polymorphism per mobile build — no single reusable playbook | Mobile client only |
| **Jscrambler** | Polymorphic JavaScript obfuscation per build/run | Client-side web only |
| Shape/F5, Morphisec, Polyverse | See `CLAUDE.md` section 2 | Frontend / endpoint memory / interpreter scrambling |
| — | **No company found doing backend code diversity with behavioral verification** | The gap remains open |

## Lever 5 — Success is worth less (isolation / permissions)

Crowded and well funded in 2026: **Kai** ($125M, agent-driven containment/remediation), **Corma** ($60M seed, defensive foundation model), **Reco** ($55M, agent access mapping), **Rein Security** ($25M Series A, runtime guardrails for agents). Mostly securing the organization's own agents and access, not taxing external attack agents.

## Sources

- Kasada: https://www.kasada.io/?p=3363
- Anubis (LWN): https://lwn.net/Articles/1028558
- Cloudflare AI Labyrinth: https://blog.cloudflare.com/nl-nl/ai-labyrinth · https://the-decoder.com/cloudflare-unveils-ai-maze-to-trap-unwanted-web-crawlers/
- LLM pentesting vs. honeypots: https://arxiv.org/abs/2609.08093 · https://arxiv.org/pdf/2609.26555 · https://github.com/alizafarbati/agent-honeypot
- Guardsquare: https://www.guardsquare.com/blog/polymorphic-mobile-app-protection
- Jscrambler: https://jscrambler.com/blog/polymorphic-obfuscation-web-application-security/
- Kai: https://siliconangle.com/2026/03/11/cybersecurity-startup-kai-raises-125m-build-agent-driven-ai-security-platform/
- Corma: https://www.calcalistech.com/ctechnews/article/h1cwzhvigg
- Reco: https://techcrunch.com/2026/09/29/reco-raises-55m-as-ai-agent-security-startups-crowd-the-market/
- Rein Security: https://www.prnewswire.com/news-releases/rein-security-raises-25-million-to-secure-the-ai-agents-enterprises-build-and-stop-the-ones-that-attack-them-302901591.html
