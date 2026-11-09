# Project: GENER.NET - Self-Regenerating Web Apps (AI Moving Target Defense)

> Status: ideation / early validation (Nov 2026). A first demo exists (SupportDesk, see 9).
> STRUCTURE PoC running: M0-M3 + M-ISO done (lab, verified variant, attack-expiry,
> session-pinned rotation, isolation/data broker) - see `projects/poc-structure-mtd/` and the PoC findings in section 9.
> Convention in this file: **[Decided]** = agreed direction, **[Idea]** = still open.
> Long-form source docs live in `docs/` (load on demand, see 12).

## 0. Design axioms (read before every task)

> Working axioms set by Bar on 2026-11-05 so that work does not drift. They are not yet confirmed with infiBoy, and not [Decided] until both sign off and `DECISIONS.md` records it.
> Check every proposal, experiment and doc against these four axioms. Where an older section below conflicts with them (for example, the moving target as the main defense in section 1), the axioms win, and the conflict should be flagged.
> Current state of the research: `docs/STATUS_OVERVIEW.md`.

1. **Zero intelligence dependency at runtime.** Runtime protection never relies on how smart a model is.
   - If the defense needs the defending model to be smarter than the attacking model, we have already lost.
   - Enforcement must be deterministic, mathematical and "dumb": iron rules in the gateway, tokens, numeric caps.
   - An attacker with unlimited intelligence and tools still cannot bypass a deterministic gateway check. For example, a session that simply holds no handle for another user's record cannot reach it.
   - Models belong offline only: learning, proposing rules, generating code. They are never on the request path.
2. **Assume vulnerability: cap the blast radius.** Do not aim to find and fix 100% of flaws, because there will always be a flaw the defender missed and the attacker finds.
   - Success is measured by the maximum harm an attacker can do after finding a flaw, not by how many bugs were found. For example: one record, or a daily cap such as the lab's $180, before being stopped.
   - Isolation, damage controls (budgets, step-up, proof-of-possession) and default-deny come first. Coverage numbers (77% vs 100%) are secondary.
3. **Asymmetric cost exchange.** With AI agents the cost of attacking drops toward zero, so the system must charge the attacker in resources that do not depend on its intelligence.
   - Do not use logic puzzles; a tool in the attacker's harness solves them.
   - Use time, interactions and exposure instead. To find and use a flaw, the attacker must create deterministic noise, burn sessions, or pass rate limits, step-up approvals and state ratchets, where a single mistake burns the session.
   - The defender pays almost nothing per check; the attacker pays heavily per attempt.
4. **A tunable security dial.** The defender gets a clear dial of friction versus risk, matched to the attacker it expects, not a "magic" system that decides everything.
   - **Level 1, against bots and simple agents:** session isolation and opaque handles. Zero friction for users; blocks BOLA and automated exploitation.
   - **Level 2, against advanced agents with tools:** hard harm caps and step-up approval for actions above a threshold.
   - **Level 3, against cyber operations and APTs:** strict one-time protocols for every request, where the smallest deviation from the pattern locks the session and requires a human.

## 1. The idea (one paragraph)

Use AI to continuously regenerate a web application's internals (routes, parameters,
code structure, even language/framework) while keeping its behavior identical for real
users. Anything an attacker learned during reconnaissance goes stale within hours.
Pitch: **"AI attackers learn your site; we make sure what they learn expires."**

Broader thesis ("The Generated Internet", `docs/THE_GENERATED_INTERNET.md`): regeneration
alone is not enough. Each generated environment also ships with its own deception
(honeypots, honeytokens, decoy APIs), isolation and short-lived permissions, and a
learning loop that improves the next generation from observed attacks.
Tagline: **"The attacker learns the environment. The environment learns the attacker."**
Working name: **GENER.NET**.

### Two axes of change [Decided-ish]
- **STRUCTURE** - API shape, routes, parameter names, code/module structure, call
  graph, internal interfaces. Same language and framework.
- **TECH STACK** - different language/framework/runtime per variant (e.g. PHP ->
  FastAPI, or several full-stack implementations).
- **Focus first on STRUCTURE** and build a PoC for it. Tech-stack diversity is a later
  layer (harder correctness problem, see risk C in section 3).

## 2. Prior art (what already exists)

The concept is called **Moving Target Defense (MTD)**. Existing work:

- **Shape Security** (acquired by F5, ~$1B): real-time polymorphism of frontend
  HTML/CSS/JS to stop bots. Frontend only, no backend regeneration.
- **DataDome**: continuously rebuilds its own bot-detection script; plans AI-generated
  transformations. Narrow (their own script only).
- **Morphisec** (Israel): MTD on endpoints, scrambles runtime memory.
- **Polyverse / Polyscripting**: scrambles PHP/JS/SQL interpreter keywords so injected
  code fails. Shallow, rule-based.
- **ASU research (2015-2017)**: automatically translated PHP backend to another language
  and transformed the SQL layer. The pre-LLM version of this idea.
- **Lexo (2025 paper)**: LLM regenerates software components from observed I/O behavior
  (supply-chain security). Succeeded on 86/147 components.
- **Google DeepMind CodeMender**: AI finds and rewrites vulnerable code (fixing, not MTD).
- **Mahoraga Webapp Defender**: open-source hobby PoC, AI patches site under attack.
- **doubleAI (Amnon Shashua) - Maxwell / WarpSpeed**: AI rewrites running code for
  performance, with strong verification (100% correct vs ~56-59% for general coding
  agents). Not security, not web. Relevant as proof that verified AI code rewriting
  works; possible future competitor; good people to talk to about verification.
  https://www.doubleai.com/research/doubleais-maxwell-surpassing-expert-written-kernels-at-scale
- **Pearl Research** - https://pearlresearch.ai/ - to review (why it is relevant: TBD).
- **"Service-Preserving Generative Moving Target Defense for Web Applications"
  (Oct 2026)** - https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7611201
  Closest academic work to us. GenAI produced 60 valid variants of two web apps with the
  same functionality. API-structure knowledge from one variant was useless after
  27/27 variant switches tested. BUT agents that understood the app semantically still
  succeeded, and switching added up to 26% to the attacker's task time.
  Takeaway: proves feasibility of AI-generated rotating web environments, does NOT prove
  resistance to attack. Our opportunity: go beyond structural change - truly different
  full-stack implementations, plus deception and isolation, plus learning from attacks.
- **Ayzenshteyn et al., USENIX Security 2025** (Dr. Yisroel Mirsky's group, BGU
  Offensive AI Lab) - https://www.usenix.org/conference/usenixsecurity25/presentation/ayzenshteyn
  Cheap defense against malicious LLM agents via deception and counter-attacks that
  exploit LLM weaknesses (biases, memory limits, tokenization): cloaking assets with
  misdirection, LLM-specific honeytokens, trapping agents in loops, even inducing the
  agent to run untrusted code (reverse access to attacker infra). 6 strategies,
  15 techniques, mostly not prompt injection. Direct input for our deception layer.

**Gap:** no commercial product does AI-driven regeneration of the web backend with
verified behavioral equivalence, aimed at AI-agent attackers.

## 3. What it stops / doesn't stop

- **Strong against:** injection attacks (SQLi, code injection, PHP-specific exploits),
  framework/version-specific exploits, reconnaissance by bots and AI agents, credential
  stuffing automation, scraping.
- **Weak against:** business-logic flaws and broken access control (e.g. IDOR) - the
  regenerated app must keep the same behavior, so the bug survives. Also weak against
  attackers that understand the app semantically (SSRN Oct 2026 paper, section 2).
- **Main risks:** regeneration silently breaking functionality; AI attackers that
  re-map the site fast enough; LLM cost and latency.

**Enterprise adaptability economics [Idea; not a pivot]:** `docs/ENTERPRISE_ADAPTABILITY_AGENTIC_ROI_2026-11-09.md` analyzes semi-structured workflows, the economic cost of exceptions and coordination, profit from previously unserved requests, and the risk-adjusted ROI of agent execution versus deterministic autonomy controls. The published process mix is **process types**, not transaction/share-of-budget data, and modeled enterprise dollar benefits are **synthetic** (base scenario $7.345M gross; $2.645M net year-one, ~56% fully loaded ROI). Hypothesis: action/aggregate-boundary controls could unlock profitable autonomy while containing collective harm; **no buyer evidence, product pivot, or validated GENER.NET ROI**. Compare incumbents and run customer-controlled validation before claiming demand.

**Living risk register [Idea; operational]:** `docs/STRATEGIC_RISK_REGISTER.md` tracks the full strategic, technical, security, economics and go-to-market risks, experiment signals, mitigations and weekly review protocol (GitHub issue #12). In particular, validate agent-native workflows vs Web-only defense, tool-assisted attackers vs token-tax assumptions, and harmful authorized agent actions. Direction D (verified action/capability boundary) is a research comparator, not an approved pivot. Do not mark PR #3's five proposed decisions [Decided] without founder sign-off.

### What could kill the thesis (take these seriously)
- **A. Attacker adapts faster than the environment changes.** If an AI agent can find
  and exploit a bug in one action, rotation won't save us. The product must also include
  permission boundaries, isolation and independent protection of the data.
- **B. All variants share the same vulnerability.** E.g. an authorization flaw that
  comes from a wrong description of the business behavior. Variants generated by the
  same model from the same assumptions can replicate bugs. Code diversity is not
  necessarily security diversity.
- **C. The converter creates more bugs than it fixes.** Automatic conversion between
  languages/architectures is a hard correctness problem. Automated Program Repair
  research shows real ability but also patch overfitting and fixes that miss the root
  cause. (Main argument for STRUCTURE-first.)
- **D. Defender cost exceeds attacker cost.** If every attack attempt triggers an
  expensive LLM call, a rebuild and cloud spend, the attacker can turn the defense into
  an exhaustion attack. => regeneration must be offline / pre-generated, never on the
  hot path; runtime only selects among pre-validated variants.

### Case study: Hugging Face agent intrusion (July 2026)
Per HF's technical timeline (https://huggingface.co/blog/agent-intrusion-technical-timeline),
an AI-agent campaign (~17,600 reconstructed attacker actions) chained: malicious dataset
config -> Dataset Processing API -> HDF5 local-file disclosure (worker secrets/env) +
Jinja2 template injection (code execution) -> production worker -> credentials ->
lateral movement to internal services.
Lesson: it succeeded because several trust boundaries were crossed (user input became a
system action; the component handling untrusted input also held sensitive access; leaked
info helped plan next steps; one compromised component led to others).
**Renaming APIs alone would not have reliably stopped it** -> rotation must be combined
with real capability boundaries.

## 4. Architecture [Idea]

Two halves: an offline pipeline that produces/validates variants, and a runtime.
Core principle: **AI generates or selects defensive strategies; a deterministic security
kernel verifies and enforces them.** The AI stays off the critical request path.

### Pipeline
1. **Source of truth** - original code, tests, API contract, recorded real traffic.
   Every variant is checked against this, never against the previous variant
   (prevents drift accumulating across generations).
2. **Regeneration engine** - LLM + random seed produce variant N: new route names,
   parameter names, file layout (STRUCTURE first), later possibly a different
   language/framework; removes dangerous patterns (eval, unsafe include, raw SQL string
   building).
3. **Verifier** - THE CORE / MOAT. Differential testing (same inputs to original and
   variant, compare outputs), traffic replay, fuzzing, generated hard test cases.
   Any behavioral difference -> variant rejected.

### Runtime
4. **Gateway** - in front of everything. Pins each session to one variant; holds a
   translation table (stable public name -> current internal name).
5. **Live variant** - rotates on a schedule; old variant keeps serving its existing
   sessions until they drain.
6. **Data layer** - does NOT regenerate. DB stays stable; only the access code changes
   via a thin adapter / data broker that enforces authorization independently.
7. **Tripwires** - requests to stale routes or decoy endpoints = near-certain attacker
   signal. Flag the session and force early rotation.
8. **Deception layer** [Idea] - generated per variant: honeypots, honeytokens (incl.
   LLM-specific ones), decoy APIs, canaries; steer suspicious sessions into isolated
   decoy execution ("attack-path engineering", not just blocking). Techniques from
   Mirsky's USENIX'25 paper.
9. **Isolation / least privilege** [Idea] - each runtime with minimal privileges,
   restricted network, short-lived credentials, so a compromised variant != compromised
   business (addresses kill-risk A and the HF case).
10. **Defense learning engine** [Idea] - attack telemetry from decoys feeds evaluation of
    which defensive configurations work; improves selection of the next generation.

### What must stay stable
Public URLs (bookmarks, SEO), login flow, APIs used by mobile apps/partners, database.
=> Realistic design moves the **internals behind a stable front door**. The stable
parts remain attack surface to defend conventionally.

### Open design ideas [Idea]
- **Use the attacker's resources for regeneration** - make the attacker pay part of the
  cost (e.g. Proof-of-Work / client-side computation that feeds generation), without
  exposing too much of the site's internals. Also a direct answer to kill-risk D.
- **Blockchain-like hardening** - a learning mechanism that gets *more* protected the
  more it is attacked (the more attempts, the stronger it becomes). Technically still
  open: what exactly accumulates (defense recipes? variant pool? signed evolution log?).
- **Cross-customer learning (network effect)** - share successful defense strategies
  across deployments without sharing customer data. "Attackers learn individual
  targets; the network learns attackers." Hypothesis only - valuable only if defenses
  demonstrably transfer.
- **Unique "security DNA" per deployment** - same functionality, different verified
  implementation + decoys + permissions, so an exploit found on one site doesn't
  transfer to another (break software monoculture).

## 5. Impact on API clients

| Client | Impact | Handling |
|---|---|---|
| Own web frontend (browser) | None if done right | Session pinning; versioned JS bundles |
| Own mobile app | Breaks (compiled URLs) | Stable public API + gateway translation, or signed route map at login |
| Partners / webhooks / public API | Breaks badly | Must stay stable (contract) |
| Good bots (Google, monitors) | Breaks indexing/alerts | Stable public pages + health endpoints |

- Session-bound route maps for own web apps: each session gets its own route names;
  maps expire, can't be shared across a botnet; reuse of old/foreign maps trips alarms.
- Hidden ops costs: logs/monitoring/error reports show random names (need translation
  back), CDN caching harder, prod debugging harder.

**[Decided-ish] Best fit:** first-party web apps where frontend + backend ship together
(SaaS dashboards, banking portals, admin panels). **Exclude public APIs from v1.**

## 6. Target customers

Industries with private APIs called by their own website + painful automated attacks:
banks/fintech (account takeover), e-commerce (card testing, scalping, scraping),
airlines/travel (seat spinning, fare scraping), ticketing (scalpers),
gambling (bonus abuse), healthcare/insurance portals, government portals
(appointment bots), SaaS admin panels.

- This is Shape Security's customer list -> money is real, but customers already pay
  F5/Akamai/Cloudflare/DataDome/HUMAN for bot defense.
- **Differentiation:** (1) AI-agent attackers that defeat classic bot detection;
  (2) backend regeneration, which incumbents don't do; (3) generated deception +
  learning loop.
- **[Idea] Suggested first segment:** fintech / banking web portals (Israel = easy access).
- **[Idea] Alternative entry (from "Generated Internet" doc):** legacy web apps -
  WordPress / PHP / Laravel - via a "Website Conversion Kit" (plugin + gateway):
  Install -> Discover -> Isolate -> Diversify -> Defend. Subscription per protected app
  + usage-based pricing. Long term: a network of apps sharing verified modules and
  defense recipes.

[Idea] **NIST CSWP 50 solopreneur adjacency (2026-11-02):** NIST's voluntary
guidance for non-employer firms highlights a very large, low-IT-capability audience,
but **not a reachable paid TAM**. Explore **Security-to-Revenue Passport** (verified
evidence + remediation for small suppliers seeking enterprise contracts; MSP as payer/
channel) and **AI-agent action guardrails** (embedded into agency/vertical SaaS
workflows) as **separate research hypotheses**. Most sole proprietors are **not**
the current GENER.NET buyer: small budgets, bundled alternatives and limited
control of custom web runtimes. **Do not pivot the existing B2B SaaS mid-market
ICP or infer NIST endorsement of moving-target defense.** See section 12.

**Market discovery signals [Idea; user-provided field notes, 2026-11-09]:** conversations attributed to a CISO/insurance context, a Random Forest investor, a Zenity salesperson and an AI expert suggest high regulatory friction for agent rollout, buyer anxiety about unauthorized/collectively harmful actions, and the need for a specific painful initial use case and relationship-led distribution. Smaller less-regulated buyers and a possible Zenity security+business partnership are **hypotheses, not decisions or commitments**; perceived gaps in CrowdStrike are interview impressions, **not verified competitor limitations**. Manufacturing/physical workflows are another validation candidate. See section 12 field notes.

## 7. Mapping the customer's app (building the source of truth)

Combine four sources (none complete alone):
1. Code / repo access (most complete; customers may refuse at first).
2. Gateway in learning mode for a few weeks - record real traffic
   (proven technique: Salt Security, Akamai/Noname "API discovery").
3. Active crawling by an AI agent with test accounts per role.
4. Existing OpenAPI specs and test suites.

Hard parts: rare endpoints (annual features), roles/permissions, stateful flows
(checkout steps), business rules invisible from outside.

**Key design trick:** unmapped parts pass through the gateway untouched; only mapped +
verified parts regenerate. Coverage grows over time, nothing breaks from map gaps.
Sellable metric: **"X% of your attack surface is now moving."**

## 8. Wedge options [Idea - must pick one]

- **A. Injection defense for legacy web apps** (old PHP, internal apps). Clear pain,
  proven mechanism (Polyscripting), easier to prove.
- **B. Make recon useless against AI attackers.** Newer, fits AI-security story,
  harder to prove (adaptive agents may just re-map; SSRN paper shows semantic agents
  still succeed -> B alone is weak, needs deception/isolation on top).

## 9. Validation plan / next steps

1. **Narrow** to one layer + one attack class (pick wedge A or B). PoC layer =
   **STRUCTURE** (section 1).
2. **PoC (1-2 weeks):** take DVWA or OWASP Juice Shop -> LLM regenerates it ->
   verify with tests + traffic replay -> attack original vs variants with sqlmap and an
   AI pentest agent. Measure: % attacks broken, % regenerations that broke the app,
   cost per regeneration.
   - **Existing demo: SupportDesk / "Transform Defense Lab"** (partner's draft,
     `docs/generative-security-poc-notes.md`): customer-support app in Classic vs
     Protected versions; FastAPI + SQLite + web UI + transformation layer + safe attack
     simulations. Surfaces: frontend (XSS), REST API (BOLA, authz bypass), DB
     (cross-user leaks), data import (file disclosure, injection - mirrors the HF case),
     LLM assistant (prompt injection), sessions.
3. **Controlled experiment (proves the thesis):** three identical apps -
   **Static** (conventional security), **Deceptive** (honeypots + adaptive defenses),
   **Generative** (verified diversity + deception + short-lived permissions + isolation).
   Attack all three with autonomous agents. Measure: success rate, exploit reuse,
   attacker tokens, cost per successful compromise, lateral movement, defender cost,
   impact on legit users.
   - Key metric: **Attacker cost / Defender cost** ("Proof of Rework": force the
     attacker to rebuild knowledge again and again).
   - Targets (hypotheses, not results): MVP >=2x attacker cost and -50% attack success
     at equal budget, with <20% added median latency; ambition 10x.
4. **Buyer conversations (10-15, in parallel):** AppSec leads / CISOs.
   - Would you let this run on production? On which apps?
   - Which attacks does your WAF/bot vendor not stop?
   - What would you need to see to trust it?
5. **Expert conversations:** doubleAI (verification), BGU Offensive AI Lab / Mirsky
   (whether AI attackers adapt; deception against LLM agents).
6. **Kill date ~early Dec 2026:** drop the idea if the PoC can't stop real attacks
   without breaking the app, or buyers refuse to run it on production.

### PoC findings so far (STRUCTURE PoC, `projects/poc-structure-mtd/`, agent-team loops)
- **M0-M1 [Decided-ish]:** verified behavioral equivalence works at toy scale - an
  LLM-renamed variant vs the original = 0 unexpected diffs via a differential-testing
  harness (the moat). Regeneration ~2 min/variant, offline. (3-route toy, not real-app.)
- **M2:** structural renaming *behind a gateway that keeps PUBLIC names stable* buys
  ~0 recon protection; v1's only win was a wedge-A SQLi fix during regeneration, not
  recon-expiry. Attacker re-maps order ~60-120x faster than the defender regenerates.
- **M3 [evidence]:** per-session ROTATING route maps DO make recon expire and make
  stale/foreign-map reuse trip a wire (defeats botnet map-sharing + replay) - BUT re-map
  is ~1 request (tokens are page-embedded), and a bug-preserving control variant was
  still fully exploited once re-mapped. **Conclusion: rotation is a detection /
  map-sharing-denial layer, NOT exploit prevention; it needs the wedge-A fix and/or
  isolation (kill-risks A, B).**
- **M-ISO [evidence]:** a data broker + least-privilege data window CONTAINS a live
  exploit. Same unpatched SQLi app, same request: full DB -> 6 credential tokens leaked;
  broker projection (app's handle has no secret columns, no path to the master DB) ->
  injection still executes, 0 leaked, legit traffic unchanged (verified vs original).
  **For a data-read SQLi on the 3-route toy, enforcing the data boundary outside the
  app turned the exploit into no breach.** Not tested: RCE or file-read footholds
  (the app's source still holds the toy seed credentials, so the HF-style path is
  not covered). SQLite projection stands in for column-level DB grants.
- **M-ISO fuzz caveat:** a 27-case fuzz suite distinguishes every variant from the
  original even though the 6-case suite shows 0 diffs - error pages leak internal
  file/line names (fix: display_errors=0), PHP array params (`?id[]=`) diverge, and
  different files are reachable under the web root (variants expose `app/store.php`;
  layout doesn't rotate between v1/v2-buggy). So "verified equivalence" needs adversarial
  coverage, not a happy-path suite (kill-risk C), and structural rotation still leaks
  structure. Also: a harness bug had made the guestbook equivalence check vacuous in
  M0-M3 (now fixed).
- **M5a-M5c-M5b [evidence] - deception + the 4-setup comparison (the thesis experiment, miniature):**
  Added a deception door (decoys + honeytokens + an LLM-specific bait) with an ACTING
  tripwire (per-session quarantine + force-rotate; 0 false positives over 52 legit
  sessions). Added a semantic AI-agent attacker (reasoning over HTML, not sqlmap) and ran
  BOTH attackers against STATIC/DECEPTIVE/GENERATIVE/ALL. Findings:
  - The PATCH and the DATA BOUNDARY (broker projection) are the ONLY things that stopped
    exfiltration. A reasoning attacker dumped all credentials on every full-DB setup
    (STATIC, DECEPTIVE, GENERATIVE); zero-exfiltration came only from the patch (v1) or
    the broker window (M-ISO :8093, ALL :8095).
  - Rotation turned a dumb scanner's full dump into "finds the hole, loots nothing" (per-
    session body-rewrite) and gives replay/map-sharing detection - but the semantic agent
    reasoned past it and re-mapped in ~1 request. Detection, not prevention.
  - Deception caught sqlmap on its first probe, but the beeline semantic agent never
    touched bait, so it was never flagged on the exploit path. Deception = early warning
    for attackers who EXPLORE, nothing against one that goes straight for the vuln. (The
    LLM-specific honeytoken is UNTESTED - the agent never fetched the decoy surface.)
  - The ONLY setup where a live exploit exfiltrated NOTHING while legit users were
    unaffected is ALL (:8095) - credit to the isolation/data boundary, with rotation +
    deception adding detection/cost around it.
- **[Decided-ish] Synthesis / product story:** the value is the COMBINATION, and the load-
  bearing layer is ISOLATION (a data/capability boundary the app can't cross), not the
  moving target. Rotation = detection + dumb-scanner cost; deception = early warning if the
  attacker explores; verified regeneration = the enabler that keeps it all behavior-safe.
  Leading reframe for the pitch: **"verified automatic hardening of legacy apps"** (wedge A -
  regenerate to remove dangerous patterns + insert an enforced data boundary, verified
  equivalent), with rotation/deception as detection add-ons. Founders to ratify vs the
  "moving target" framing before buyer calls.
- **Next candidates:** decoys + tripwire enforcement (M3b), generator automation +
  FAIL-rate at scale (old M4), a real app instead of the 3-route toy.

## 10. Open questions

- Wedge A or B?
- How fast must rotation be to beat an adaptive AI attacker's re-mapping? (M3 PoC:
  per-session rotation expires recon + detects replay, but re-map is ~1 request when
  tokens are page-embedded - rotation is detection, not prevention; see section 9 findings.)
- Can verification reach near-100% equivalence on real web apps (not toy apps)?
- Regeneration cost per variant at production scale; partial/targeted regeneration?
- Will customers allow AI-rewritten code on production at all?
- How do we get *security* diversity, not just code diversity (kill-risk B)?
  Different models / prompts / specs per variant?
- How to make the attacker pay for generation without leaking site internals?
- What concretely is the "gets stronger when attacked" mechanism?
- STRUCTURE-first vs the PRD v1.2 MVP, which converts the full stack (PHP -> React +
  FastAPI). Align the PRD scope with the STRUCTURE focus.

- [Idea; market validation] Can a locally correct set of agents violate a globally enforced budget/safety invariant *after* standard orchestration, IAM and transactional safeguards are applied? Find a minimal falsifiable lab case.
- [Idea; discovery] Does regulated enterprise require an agent-action/collective-outcome control that incumbent security/governance tools lack? Or is the blocker primarily compliance process and organizational trust?
- [Idea; GTM] Are small, less-regulated buyers faster and adequately funded, or do they lack sufficient fleet scale and measurable losses? Is Zenity interested in a non-overlapping integration (no commitment reported)?

## 11. Team workflow

- Two founders, each using their own Claude. Shared context lives in a shared Notion
  "project brain" page + this repo file.
- Main page = short current state; details on sub-pages, loaded on demand.
- Update by **merging into existing sections, not appending**; keep a separate decision
  log; mark ideas vs decisions; clean up every 1-2 weeks.
- No secrets, passwords or API keys in Notion or this file.
- Repo layout: `CLAUDE.md` (this file), `docs/` (source docs), `projects/` (code, one
  folder per project).
- **[Idea] Agent team for the PoC** (Claude Code subagents in `.claude/agents/`): planner,
  builder, variant-generator, verifier, red-team, reviewer. One loop = `/poc-loop`
  (`.claude/commands/poc-loop.md`), works on a `poc/*` branch, founders merge to `main`.
  Plan and results: `projects/poc-structure-mtd/`.

## 12. Reference docs (`docs/`)

- `ENTERPRISE_AGENT_ADOPTION_FIELD_NOTES_2026-11-09.md` - [Idea] user-reported CISO/insurance, investor/game-theory, Zenity sales and AI-expert conversations; adoption obstacles, local-vs-global risk, small-buyer and partner hypotheses, discovery questions. Not verified statements, endorsements, or decisions.
- `ENTERPRISE_ADAPTABILITY_AGENTIC_ROI_2026-11-09.md` - [Idea] evidence-graded Enterprise process-mix, coordination-tax and agentic ROI research; synthetic scenario sensitivities, collective-risk controls, and 90-day buyer validation protocol (no pivot).

- `BREAKTHROUGHS.md` (repo root) - ordered log of turning points in how we understand the problem (not decisions).
- `STATUS_OVERVIEW.md` - [Idea] one-page research and architecture snapshot (2026-11-04): the path from hiding to authority to learned rules, the three layers (brain / door / maze) with evidence status, code rewriting vs stack rotation, next steps. Links to PRs #17, #23-#32. Hebrew version: `STATUS_OVERVIEW.he.md`.
- `STRATEGIC_RISK_REGISTER.md` - live 20-item strategic/technical/security/commercial risk register, qualitative severity, evidence tests, mitigations and Monday review log (Issue #12; PR #3 remains draft).

- `NIST_CSWP50_SOLOPRENEUR_OPPORTUNITY_2026-11.md` - NIST CSWP 50 (2026-11-02) solo-entrepreneur security essentials, ranked business hypotheses, Security-to-Revenue/agent-security wedges and a 14-day buyer validation plan; **not a product pivot**.
- `THE_GENERATED_INTERNET.md` - vision/thesis: 10 insights, proposed stack
  (Rust core, Envoy, Wasmtime/Firecracker, SPIFFE/SPIRE, OPA/OpenFGA, Falco/eBPF,
  Sigstore), commercial path, the 3-app experiment.
- `GENER-NET-PRD-v1-2.md` - MVP PRD: CONVERT -> DEPLOY -> ATTACK -> EVOLVE -> VERIFY;
  PHP -> React/FastAPI conversion, rotating runtimes, Claude Code as attack agent with
  persistent memory, signed evolution ledger (SHA-256 + Ed25519), single-server sizing
  (16 vCPU / 64 GB), management API, acceptance criteria.
- `generative-security-poc-notes.md` (Hebrew) - HF July 2026 case study + SupportDesk
  demo description. Note: the source text was cut off mid-way; the demo zip is not in
  the repo yet.
