# AI Leverage Plan — Using Frontier AI Tooling to Accelerate GENER.NET

> **Status:** [Idea] — operating plan, not a product decision. **Date:** 2026-11-03.
> **Principle:** tools multiply whatever is blocking us. Today the blockers are **one proof** (authority enforcement stops a capable attacker with minimal integration) and **one buyer** (R16 in `docs/STRATEGIC_RISK_REGISTER.md`). Every item below is ranked by whether it moves one of those two.
> **Guardrails:** attacks only against our own isolated lab; budget caps on every agent run; no secrets in prompts, logs or the repo.

## TL;DR

1. **Scale the software factory we already have** — the repo's agent team (planner, builder, variant-generator, verifier, red-team, reviewer) — with parallel sessions, git worktrees and overnight headless runs. Target: the authority experiment in ~3–4 days instead of ~10.
2. **Make the proof hard to argue with** — attack with several model families plus hybrid LLM + script/tool attackers (R02), at 1,000+ runs, on public benchmarks where possible.
3. **Don't build what exists** — open-source policy engines, capability tokens, ZKP toolkits, sandboxes and differential-testing tools per layer.
4. **Fund it with credits** — startup programs from model labs, clouds and NVIDIA. Verify current terms; amounts here are not claims.
5. **Point AI at the market risk too** — buyer discovery, interview analysis, competitor and risk-register monitoring. This is where most teams under-invest.

## 1. Software factory (multi-agent development)

| Lever | What it is | How we use it |
|---|---|---|
| Existing agent team | `.claude/agents/` roles: planner, builder, variant-generator, verifier, red-team, reviewer | Run the authority experiment (`experiment-authority-enforcement.md`) through it |
| Parallel sessions + worktrees | Several Claude Code sessions, each in its own git worktree | Gateway, attacker harness and verifier built concurrently with no file collisions |
| Headless / overnight runs | Claude Code runs without a UI on a scheduled task | "Run the experiment N times, collect results" overnight; report waiting in the morning |
| Claude Agent SDK | Build our own agents in code | A dedicated attacker agent with memory and tools; a dedicated verifier agent |
| `@claude` in GitHub | Claude GitHub App triggers an agent from an issue or PR comment | Either founder can turn an issue into a PR without opening a session |
| Always-on reviewer | Reviewer agent on every PR before merge | Enforces "no direction change merges without both founders" (R19) |

**Rule:** one human owner per running factory job; every result links its logs; reviewer must pass before merge.

## 2. Red team at scale (strengthens the proof)

- **Multiple model families as attackers** (e.g., Claude, GPT, Gemini and an open-weights model). A defense that holds across families is much stronger evidence than one that beats a single model.
- **Hybrid attacker** (R02): LLM plans, scripts and local tools execute. This is the realistic 2026 attacker and the first thing a technical investor will ask about.
- **Public benchmarks** where applicable (e.g., Cybench, XBOW-style challenge sets referenced in `cost-baseline-literature.md`) so numbers compare to the literature.
- **Volume:** 1,000+ runs per arm, not tens. Volume turns anecdotes into evidence.
- **Protect our own attackers:** red-team agents read attacker-controlled content and are exposed to prompt injection; run them sandboxed with egress off, as in the PoC.

## 3. Open-source building blocks (per layer)

| Layer | Candidates to evaluate |
|---|---|
| Authorization / policy | OPA, Cedar, OpenFGA |
| Signed, attenuable capabilities | Biscuit, macaroons, UCAN |
| Zero-knowledge proofs | Circom, Noir, halo2; zkVMs such as RISC Zero and SP1 (write the policy in ordinary code, get a proof) |
| Isolation / execution | Firecracker, gVisor, Wasmtime |
| Equivalence / differential testing | Hypothesis, Schemathesis, Diffy-style shadow comparison |
| Gateway | Envoy |

For each: check license, maturity, and the cost of verification on the hot path (kill-risk D). The ZKP arm should confirm proof generation and verification costs are acceptable before it is preferred over signed capabilities.

## 4. Money, credits and tokens

- **Model-lab startup programs** (Anthropic, OpenAI, Google) for API credits.
- **Cloud startup programs** (AWS Activate, Google for Startups, Microsoft for Startups); larger tiers usually come via an accelerator or VC.
- **NVIDIA Inception** for startup support and ecosystem access.
- **Action:** apply to all in one day; record what was granted in this file. Terms and amounts change — verify before relying on them.
- **Budget control:** hard spend caps per agent job and per day. Parallel agents can burn a large budget overnight — this is denial-of-wallet against ourselves.

## 5. NVIDIA-specific

- **Morpheus** — AI cybersecurity framework; evaluate for traffic analysis at the gateway.
- **NeMo Guardrails** — guardrails for agents; evaluate as both a building block and a **potential competitor** on the agentic side.
- **Local open-weights models on GPU** — cheaper attacker volume than thousands of API calls.

## 6. AI on the market side (R16 — the top risk)

| Use | Output |
|---|---|
| Buyer-discovery research agent | Target list: orgs hit by agent-driven attacks, practitioners writing about it, relevant funds |
| Interview analysis | Transcribe each problem interview; extract pains, quotes, patterns; after 10 interviews, an evidence-based pain map |
| Segment comparison | Run interviews in two segments in parallel — web-app security vs agentic security — and let evidence pick the market |
| Competitor monitoring | Weekly scheduled task on Cloudflare, Kai, Reco, Rein and others (R13) |
| Risk-register prep | Draft the weekly review of `STRATEGIC_RISK_REGISTER.md` for the founders to confirm |

## 7. Frontier labs and academia as partners

- Labs shipping agents need action-level authority enforcement for those agents — potential customers and research partners.
- If the authority experiment succeeds, it is publishable (e.g., USENIX Security, IEEE S&P); a paper is a strong fundraising asset.
- Academic labs (e.g., BGU Offensive AI Lab, listed in `CLAUDE.md`) multiply research capacity cheaply.

## 8. What not to do

- Don't scale the factory before there is something worth producing — one proof first.
- Don't chase every new tool — one or two per layer, used deeply.
- Don't let technical progress substitute for buyer evidence.
- Don't run attacks outside our own isolated lab.

## 9. Two-week plan

**Week 1**
- Factory: run the authority experiment through the agent team, in parallel worktrees.
- Market: 5 problem interviews, each analyzed by an agent.
- Enforcement: choose a capability or ZKP toolkit and build the enforcement arm.
- Funding: submit credit applications.

**Week 2**
- 1,000+ attack runs across several model families, including a hybrid attacker.
- 5 more interviews; compare web-app vs agentic segments.
- Results → founder decision → line in `DECISIONS.md`.

**Definition of done:** a measured harm-rate result for the authority experiment, a pain map from 10 interviews, and credits secured. Owners per item to be agreed by both founders.

## Open questions

- Owner for each item (TBD — both founders).
- Spend cap per day and per experiment.
- Which model families and benchmarks to include in the red team.
- Whether to apply to an accelerator to unlock larger credit tiers.
