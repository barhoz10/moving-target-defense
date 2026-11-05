# Variant Generation and Behavioral Verification

> **Status:** [Idea] — design note, not a product decision. **Date:** 2026-11-03 · **Branch:** `research/core-problem-bar`
> **Context:** how to produce verified variants for the space-axis thesis in [`core-problem-bar.md`](core-problem-bar.md), and how to know they behave the same. Applied in [`experiment-exploit-transfer.md`](experiment-exploit-transfer.md).

## Executive summary (one minute)

A **variant** is a different implementation with the same observable behavior for legitimate users. Change what exploits depend on; keep what users see.

**Generation:** extract a spec with explicit security rules → pick a reproducible "diversity genome" → generate test-first, endpoint by endpoint → verify → sign → deploy behind a translation gateway.

**Verification is the moat.** General program equivalence is undecidable (Rice's theorem), so we do not prove it for arbitrary code. We compare **at the observable boundary** — independent of language or runtime — and stack layers of evidence into a signed **equivalence certificate** per variant.

**Core principle:** verify every output, not the generator (translation validation). We never need to trust the LLM, only the deterministic checker.

---

## Part A — Generation

### A1. Define "same behavior" (the contract)

Must stay identical:
- HTTP responses on legitimate traffic (status, body, relevant headers), after normalization.
- Database effects and external side effects (emails, webhooks, payments).
- **Explicit security rules** (invariants), e.g., "a user reads only their own tenant's tickets", "a refund is issued at most once".

**Subtlety:** on *malicious* inputs the variant should **not** match the original — that difference is the defense. Equivalence is checked on legitimate traffic; security rules are checked on all inputs.

### A2. The diversity ladder

| Level | What changes | Example | Exploits that stop transferring |
|---|---|---|---|
| **L0 Names** | Routes, parameters, fields | `/api/tickets/search?q=` → `/v/kx9/find?term=` | Recon, hard-coded exploit scripts |
| **L1 Code structure** | Module layout, control flow, data-access style | Raw SQL → query builder → ORM; early vs. local validation | Injection sinks move or vanish |
| **L2 Libraries** | Template engine, parser, HTTP client, auth library | Jinja2 → Mako → no templates; PyYAML → strict JSON-only import | Library CVEs |
| **L3 Runtime / language** | Language, framework, runtime | FastAPI → Go → Rust | Runtime CVEs (PHP2Shell) |
| **L4 Architecture** | Trust boundaries, sandboxing | Import parser in a Wasm sandbox with no network or secrets | Lateral movement; footholds lose value |
| **L5 Algorithm** | How a requirement is implemented | Authz in middleware vs. data layer vs. both | Some logic bugs (partial) |

STRUCTURE-first covers L0–L1. Anti-monoculture value is mostly at L2–L4.

### A3. Pipeline

1. **Spec extraction.** Merge code, OpenAPI, recorded traffic and existing tests into one spec; an LLM drafts and a human approves **explicit security rules**. Side benefit: once "own tenant only" is a tested rule, an IDOR present in the original is caught in every variant.
2. **Diversity genome.** A seed selects one option per dimension, stored as a reproducible, auditable, signable recipe:
   ```
   language=go  framework=chi  db_access=sqlc  templates=none
   yaml=disabled  route_scheme=random-words  authz=middleware+data-layer
   error_style=generic  module_split=by-domain  sandbox=import-parser-in-wasm
   ```
   Banned in every recipe: `eval`, string-built SQL, unsafe deserialization (`pickle`, unsafe YAML), stack-trace leakage.
3. **Test-first generation per endpoint.** An agent writes one endpoint → runs contract tests → fixes → next. Cheap, supports partial regeneration, contains mistakes.
4. **Verification** (Part B). Any difference on legitimate traffic → rejected.
5. **Sign and deploy** behind a gateway that maps stable public names to internal names. Database schema stays fixed behind an adapter.

### A4. Independence: variants that don't share bugs

Hardest problem (kill-risk B; N-version programming showed independent versions often share faults).
- **Different model families.**
- **Different spec renderings:** short prose, detailed prose, tests-only.
- **Forced design diversity:** require a different algorithm or a different location for each check.
- **Variants as a bug detector:** if two variants disagree on an input, at least one is wrong. Offline this finds bugs; at runtime, running two variants side by side and comparing outputs can detect exploitation (research area: multi-variant execution environments, MVEE).

### A5. Cost: combinatorial assembly

No need to regenerate whole apps per customer. If each module has several verified implementations behind the same internal interface, combine them: 10 modules × 3 versions = 3¹⁰ ≈ 59,000 unique apps from 30 generated modules. Per-customer uniqueness at near-zero marginal generation cost; verification focuses on module interfaces plus end-to-end checks of each assembly.

---

## Part B — Verification: knowing behavior is the same across different software mechanisms

### B1. Compare at the boundary, not the code

```
same request ──► Original ──► response + DB delta + outbound calls ─┐
             └─► Variant  ──► response + DB delta + outbound calls ─┴─► diff
```

Language and runtime don't matter at this boundary. Precedent: differential testing of independent implementations of one spec — **Csmith** (PLDI 2011) found hundreds of GCC/LLVM bugs; **Frankencerts** (IEEE S&P 2014) found certificate-validation discrepancies across TLS libraries.

### B2. Layers of evidence

1. **Deterministic harness** (otherwise diffs are noise): frozen clock, fixed RNG seed, injected ID generator, identical DB snapshot, recorded/mocked outbound calls. **Normalization rules** for cross-language noise: JSON key and header order, number formatting, Unicode, error wording (mapped to equivalence classes), ordering of unordered results.
2. **State comparison:** DB snapshot diff and outbound-call log after every request.
3. **Sequences, not single requests:** model-based (stateful property) testing generates random operation sequences from a state model, including concurrent ones (catches races like double refunds).
4. **Input coverage:** recorded real traffic; schema-driven fuzzing from OpenAPI (e.g., Schemathesis); boundary values; LLM-written edge cases; **coverage-guided per variant** — each variant has its own branches, so each gets its own coverage target.
5. **Executable reference model:** a small, slow, obviously-correct model of business logic + security rules; every variant is compared against it, not only against the original ("golden model", as in hardware verification; Amazon S3 ShardStore, SOSP 2021, used lightweight formal methods with reference-model conformance checking).
6. **Formal methods where they pay:** authorization decisions, parsers, money-moving logic — symbolic execution or bounded model checking on these small parts only.
7. **Translation validation:** check each output instead of proving the generator correct (Pnueli et al., 1998).
8. **Production shadowing:** mirror live traffic to the variant before it serves anyone and compare (Twitter's **Diffy**; GitHub's **Scientist**). Diffy's trick: run **two copies of the current version** to learn normal noise and flag only differences beyond it. Then canary rollout with automatic rollback.

### B3. The product artifact: equivalence certificate

Not "proven identical" — a **signed, measurable certificate** per variant, e.g.:

> 2,000 recorded requests · 50,000 generated sequences · 94% branch coverage · all 12 security rules hold · 0 differences across 1.2M shadowed requests · 3 critical functions formally checked

This is what a CISO can approve.

**Moat:** what accumulates — traffic and edge-case corpora, cross-language normalization rules, per-customer reference models, certificate history. A generator can be copied quickly; years of verification data cannot.

### B4. Where it stays hard

- **Rare features** absent from traffic → passthrough: unmapped code is not rotated.
- **Concurrency and timing**, including timing side channels that differ by runtime.
- **Language-inherent differences:** floating point, encodings, regex engines, date parsing.
- **A wrong spec:** if the reference model is wrong, every variant faithfully matches the wrong behavior → security rules need human sign-off.

## Open questions

- What branch-coverage and shadow-traffic thresholds make a certificate acceptable to a buyer?
- Can the reference model be derived semi-automatically from traffic + code, or must it be hand-written per customer?
- How much does combinatorial assembly weaken independence (shared modules = shared bugs)?
- Is runtime multi-variant comparison affordable on the hot path, or only for sampled / high-risk requests (kill-risk D)?
