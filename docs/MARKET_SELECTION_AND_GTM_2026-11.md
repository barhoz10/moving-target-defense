# GENER.NET — Market Selection and Go-to-Market Strategy

> **Updated:** 2026-11-03 · **Status:** Research recommendation, not an approved founder decision · **Product:** Generative Moving Target Defense  
> **Companion:** [Israel and U.S. pilot prospects](./PILOT_PROSPECTS_IL_US_2026-11.md) · **Product context:** [CLAUDE.md](../CLAUDE.md), [The Generated Internet](./THE_GENERATED_INTERNET.md), [MVP PRD v1.2](./GENER-NET-PRD-v1-2.md)

## TL;DR

**Start with B2B SaaS / application-owning mid-market companies, not B2C, mass-market WordPress, or bank-sized enterprises.** Target organizations that own a first-party web application, have a development team and staging environment, and can authorize a small, measurable security experiment.

**First product wedge:** verified, behavior-preserving diversification of **one isolated web component**, combined with isolation and deception. Position it as **Verified Adaptive Application Defense**, not as automatic vulnerability elimination or full-site regeneration.

**First distribution channel:** founder-led technical outreach, with reproducible demonstrations on locally deployed software. Expand into technical content, security partners and eventually MSP/MSSP, hosting and OEM only after repeatable deployments.

**Most important validation:** Does generative diversity add measurable protection **beyond** conventional controls and static isolation/deception, without breaking users or costing more than the threat it mitigates?

## Action Items — Start Here

| Priority | Action | Owner | Evidence of completion |
|---|---|---|---|
| **P0** | **Resolve MVP scope:** choose structure-first component diversification vs. full PHP-to-React/FastAPI conversion. | Founders + engineering | One agreed pilot architecture and an explicit v0 exclusion list |
| **P0** | **Build a reproducible four-arm benchmark** on one locally controlled app: static; static + isolation; static + isolation + deception; generative + isolation + deception. | Engineering | Comparable attack results, regression tests, deployment cost and rollback log |
| **P0** | **Interview 15–20 buyers/champions** (CTO, VP Engineering, AppSec) in the selected ICP. | Founders | Recorded pain, alternatives, deployment objections, buying process and willingness to pay |
| **P1** | **Approach the first eight prospects** in the [prospect list](./PILOT_PROSPECTS_IL_US_2026-11.md). | Founders | Five substantive technical conversations; no unapproved tests of third-party systems |
| **P1** | **Define a staging-only pilot charter** with one component, 1–3 workflows, explicit authorization and success/stop criteria. | Engineering + security | Written scope, customer owner, synthetic data and rollback plan |
| **P1** | **Test paid-pilot pricing** only after discussing operational value and implementation cost. | Founders | At least two explicit price/approval conversations, ideally one paid pilot |
| **P2** | **Revisit partners/hosting and enterprise** after 3–5 repeatable installations. | Founders | Installation playbook with limited customer-specific engineering |

**Decision gate:** Do not expand scope or claim product-market fit until an authorized pilot demonstrates incremental value, reliable behavioral equivalence, and an identifiable customer budget.

---

## 1. The Product We Are Actually Evaluating

GENER.NET aims to change selected internal application implementations over time while preserving legitimate behavior and stable external contracts. The current design includes offline variant generation, independent verification, gateway-based routing, rollback, and potentially deception and least-privilege isolation.

The repository [product context](../CLAUDE.md) describes an **early-validation project** with a SupportDesk / Transform Defense Lab demonstration. It favors **STRUCTURE-first** experiments. By contrast, [PRD v1.2](./GENER-NET-PRD-v1-2.md) calls for broader PHP-to-React/FastAPI conversion. That difference is an **open scope conflict**, not evidence that full-stack conversion is already production-ready.

**Possible advantages to test:** structural reconnaissance becomes stale, some exploits are harder to reuse, suspicious sessions trigger useful deception telemetry, and isolated components have reduced blast radius.

**Do not claim without evidence:** that route rotation fixes SQL injection, IDOR/BOLA, credential stuffing, logic flaws, or vulnerable PHP runtimes. The same semantic vulnerability can survive in all variants. A sophisticated attacker may remap the changed application. The verifier, not the language model, must determine what can safely deploy.

### Initial commercial positioning

> **Verified Adaptive Application Defense:** behavior-preserving implementation diversity, isolation and deception for selected web-application components, evaluated against measurable attack and reliability outcomes.

This is a **proposed positioning statement**, not a category with proven demand.

## 2. Market Evidence — What It Supports and What It Does Not

| Evidence | Commercial signal | Limitation |
|---|---|---|
| Gartner forecast **$244B** in worldwide information-security spending for 2026 [S1] | Large security budgets exist | This is **not GENER.NET's TAM** |
| Verizon DBIR 2026 identified vulnerability exploitation as an initial access vector in about **31%** of studied breaches [S2] | Software exploitation remains material | Does not establish that regeneration mitigates those incidents |
| IANS research reported about **70%** of surveyed CISOs consolidating or having consolidated security tooling [S3] | Buyers expect evidence before adding another product | Not a measured GENER.NET buying objection |
| Cloudflare and Wordfence offer low-cost website-security tiers [S4,S5] | The bottom end of SMB is highly price-sensitive | Not comparable in architecture or scope |
| DataDome publishes an Essentials tier around **$3,830/month** [S6] | Some customers pay meaningful amounts for automated-abuse defense | Not a comparable GENER.NET price benchmark |
| October 2026 generative-MTD preprint evaluated 60 valid variants on two applications and demonstrated failure of stale structural mappings [S7] | The technical hypothesis is experimentally plausible in a limited setting | Semantically aware attacks were not necessarily stopped; not proof for production deployments |
| USENIX Security 2025 examined deception techniques for malicious LLM agents [S8] | Deception may complement diversification | Research results do not validate our specific product |

**Market sizing discipline:** Do not present overall cybersecurity spend, WordPress install base, or bot-management revenue as our reachable market. Build a bottom-up SAM from organizations with a suitable app, accessible test environment, credible pain, purchasing authority and a repeatable installation path.

## 3. Segment Choice

Scores below are **internal strategic judgments (1–5)** for this product stage, not survey data or a statistical market model.

| Segment | Potential pain | Ability to pay | Pilot access | Current fit | Recommendation |
|---|---:|---:|---:|---:|---|
| B2C consumers | 1 | 1 | 2 | 1 | Do not pursue |
| Brochure websites / micro-SMB | 2 | 1 | 4 | 2 | Defer |
| Application-owning SMB | 3 | 3 | 4 | 3 | Secondary experiment |
| **B2B SaaS / mid-market** | **4** | **4** | **3** | **4** | **Primary beachhead** |
| Mid-sized fintech / insurtech | 5 | 4 | 2 | 3 | Second wave |
| Large banks / enterprise | 5 | 5 | 1 | 2 | Discovery now, deployment later |
| MSP / MSSP / hosting | 4 | 3 | 2 | 2 | Future distribution |
| AI app-building platforms | 3 | 3 | 3 | 2 | Long-term OEM / platform option |

### Why this order?

**B2C:** End users usually do not control the application code or execution environment required by GENER.NET.

**Micro-SMB / WordPress:** Abundant installations but lower contract value, cheaper security substitutes, heterogeneous plugin stacks and potentially expensive verification. A conversion kit could work later if installation and maintenance become almost fully automated.

**B2B SaaS mid-market:** These companies usually own the application, can supply an engineering sponsor and staging environment, and may have meaningful application-security budgets without enterprise-length procurement. We still need to **validate pain and willingness to pay**.

**Mid-market fintech:** Attractive security stakes, but data sensitivity and supplier review create added friction. Better after an independent technical result.

**Enterprise:** Large budgets but long approval cycles and significant concerns about generated code, responsibility and production safety. Keep a discovery path open; do not design the initial product around a bank procurement process.

## 4. Ideal Customer Profile (ICP)

| Dimension | Initial filter |
|---|---|
| Business | B2B SaaS or business-critical web portal; roughly **30–500 employees** as a working filter, not a hard rule |
| Engineering | Owns backend and deployment; roughly 5–50 engineers; accountable QA/DevOps owner |
| Application | Authenticated first-party web app, private APIs, user/business data and reproducible user flows |
| Environment | Staging, tests/CI, observable requests, and ability to deploy an isolated component |
| Stack | Prefer a stack already covered by the proof of concept; PHP/Laravel is a useful demo path but **must not be assumed** at any prospect |
| Trigger | Demonstrable automated-abuse/exploit exposure, customer security pressure, or high costs of defending vulnerable application components |
| Budget owner | CTO / VP Engineering / Head of Security / CISO, varying with company size |
| Technical champion | AppSec engineer, security architect, platform or backend lead |
| Exclusions for v0 | Payment core, production identity authority, unversioned public APIs, absent regression tests, no rollback, no written testing authorization |
| Regions | Israel for fast founder-led discovery; U.S. for the market and publicly deployable demo applications |

**A qualified pilot needs:** a real problem, a component boundary, written authorization, an engineering sponsor, synthetic/test data, explicit acceptance criteria, and a plausible path to budget.

## 5. The Wedge and Pilot Offer

**Sell a narrow result, not a sweeping architecture replacement.**

> We evaluate whether verified changes to selected internal application implementations, combined with isolation and deception, reduce automated exploit reuse while preserving the customer experience.

- Protect **one internal component** with **1–3 key workflows**.
- Keep external URLs, login flows, client APIs, webhooks and integration contracts stable.
- Generate and verify variants **offline**; never put unreviewed AI execution on the live request path.
- Use a gateway to route sessions and a tested rollback path.
- Maintain an independent authorization/data boundary.
- Leave uncovered routes unchanged until they are mapped and verified.
- Do not claim generic remediation of authentication, authorization or runtime vulnerabilities.

**Specific caution:** The October 2026 PHP2Shell disclosure [S9] illustrates interpreter/runtime risk. Changing API names does not patch a vulnerable PHP runtime; patching or an independently validated non-vulnerable implementation is still required.

## 6. Go-to-Market Channel Sequence

1. **Founder-led technical sales — now.** Build a focused list, contact CTOs/AppSec leaders, learn the real pain and negotiate a small, staging-only experiment. Fastest route to product learning and a first paid commitment.
2. **Developer demonstrations — alongside sales.** Run reproducible examples on locally controlled, appropriately licensed software. Publish methodology, regression results and limitations, not just a flashy attack video.
3. **Open technical content / GitHub — after evidence.** A safe Defense Lab or benchmark can help technical champions evaluate the approach. A developer's interest does not equal purchasing authority.
4. **Pentest / red-team partners — after an independent result.** Third-party evaluation can provide credibility, but do not turn the business into a custom pentesting agency.
5. **MSSP / MSP and hosting — after repeatability.** Best when onboarding is routine, multi-tenant handling is safe and support does not require the founders every time.
6. **Cloud marketplaces / OEM — after demand and product maturity.** These may simplify procurement and scaling; they do not create product-market fit.

### Initial pricing hypotheses — not validated market prices

| Offer | Working range to test | Caveat |
|---|---|---|
| First design-partner study | Free or low-cost with clear reciprocity | Only if strong access to evidence and a named sponsor |
| **Paid pilot** | **$5,000–$15,000** | Scope, implementation effort and decision-maker must justify it |
| Annual mid-market subscription | **$18,000–$60,000 per protected application/unit** | Hypothesis for willingness-to-pay interviews, **not observed GENER.NET ACV** |
| Enterprise / platform | Not priced at this stage | Needs proven economics, security posture and deployability |

**Economic test:** Model installation hours, per-variant build/verification cost, runtime cost, support burden, potential attacker-induced cost spikes, and customer-perceived benefit before treating an ACV range as sustainable.

## 7. Experimental Design and Success Metrics

**Compare four groups, not only three:**

1. **Static:** ordinary baseline and standard existing controls.
2. **Static + isolation:** tests least-privilege/blast-radius benefit.
3. **Static + isolation + deception:** isolates the added deception value.
4. **Generative + isolation + deception:** measures the **incremental** benefit of implementation diversity.

All attack tests must be explicitly authorized and isolated; use the same attacker tasks, budgets, seeds where relevant, valid user flows and measurement window.

| Measurement | Why it matters |
|---|---|
| Attack success rate under equal budget | Outcome, not a count of variant rotations |
| Exploit reuse across generations | Direct test of structural-diversity hypothesis |
| Attacker re-mapping time/tokens/cost | Measures "proof of rework" |
| Defender compute/LLM/runtime expense | Detects upside-down economics or DoS-by-cost |
| Functional / role-based regression | Verifies legitimate user and authorization correctness |
| p50/p95 latency and availability | Captures customer-experience cost |
| Session persistence and rollback time | Makes safe production adoption plausible |
| Incidents of state/data divergence | Captures unacceptable behavioral drift |

**Research targets already present in the repository:** at least 2× attacker rework or ~50% reduction in attack success at equal budgets, with <20% added median latency. These are **proposed targets, not achieved results**, and must not override critical functional or authorization failures.

**Stop the pilot** for any critical auth/data regression, unbounded cost, broken rollback, unauthorized access or unacceptable workflow degradation.

## 8. 30/60/90-Day Execution Plan

| Window | Activities | Decision-quality output |
|---|---|---|
| **Days 1–30** | One reproducible controlled app demo; 15–20 buyer/champion interviews; 20–30 qualified accounts | Five real pains identified; at least two technical-pilot conversations |
| **Days 31–60** | Four-arm experiments; 3–5 technical reviews; obtain formal pilot scope | Repeatable evidence; one or two written pilot proposals/LOIs |
| **Days 61–90** | One to three authorized pilots; test price and implementation effort | At least one credible budget decision or conditional paid commitment |
| **After day 90** | Standardize installer, rollback, security pack and partner motion | A second deployment does not require a bespoke rebuild |

These are **execution goals**, not forecast conversion rates.

### Required discovery questions

1. Which attacks or abusive workflows are materially costly today? What evidence supports that?
2. What have you already tried—WAF, rate limits, patching, API security, bot protection—and what still fails?
3. Can you isolate an owned component in staging and run representative tests?
4. Would your organization deploy verified AI-produced components at all? Under what approval and liability requirements?
5. What independent benchmark would justify an incremental security budget?
6. Who owns the decision, and how long does security/vendor review take?

## 9. Risks, Kill Criteria and Unresolved Decisions

| Risk | Why it could invalidate the wedge | Test |
|---|---|---|
| Structure changes but attacks still succeed | Attacks exploit semantic flaws or rapidly remap | Four-arm benchmark with adaptive attackers |
| All variants inherit the same bug | Code diversity is not security diversity | Differential security tests and independent policy enforcement |
| Regeneration breaks the business | One incorrect result can outweigh any defense gain | Contract, state, role and traffic-replay tests |
| Defender spends more than attacker | Regeneration becomes a cost-exhaustion target | Offline generation and bounded runtime costs |
| Buyers refuse generated code in production | A technically promising tool is unbuyable | Ask during discovery; request staging approval first |
| Every onboarding is custom | Service-heavy economics prevent scale | Time-to-onboard and second-customer repeatability |

**Founder decisions still open:**

- [ ] Confirm structure-first **vs.** full-stack conversion for the first customer-facing product.
- [ ] Choose the exact protected component and attack class for the benchmark.
- [ ] Approve the initial B2B SaaS ICP and whether PHP/Laravel gets explicit priority.
- [ ] Set non-negotiable staging/authorization/data-safety rules.
- [ ] Define a technical kill date and measurable continuation criteria.
- [ ] Validate price and purchasing authority before making market-size claims.

## 10. Corrections to Earlier Discussion

| Previously implied | Corrected interpretation |
|---|---|
| "Rotating apps prevents SQLi, IDOR or credential stuffing" | Rotation alone does **not** fix persistent semantic or authorization vulnerabilities. |
| "PHP2Shell proves dynamic routes solve runtime flaws" | Runtime vulnerabilities require patching or separately validated alternatives. |
| "$244B is GENER.NET's market" | It is a **broad security-spend forecast**, not the product's TAM. |
| "WordPress volume automatically means ideal customers" | Fit depends on ownership, safe deployment, economics and proof of value. |
| "Full-stack conversion is already the MVP" | The repo contains conflicting scope ideas; structure-first is the safer initial validation path. |
| "$18K–$60K is market-proven ACV" | It is only a proposed price range for customer interviews. |
| "We have already proven security ROI" | No verified commercial pilot or controlled production-scale result is documented. |

## Sources

- **[S1]** Gartner, *Forecast Analysis: Information Security, Worldwide, 2026* (2026-02-05): https://www.gartner.com/en/documents/7408930
- **[S2]** Verizon, *2026 Data Breach Investigations Report*: https://www.verizon.com/about/news/breach-industry-wide-dbir-finds
- **[S3]** IANS / Artico Search, *2025 Security Software & Services Benchmark*: https://www.ians.com/insights/ciso-leadership/2025-security-software-and-services-benchmark-report
- **[S4]** Cloudflare pricing: https://www.cloudflare.com/plans/
- **[S5]** Wordfence Premium pricing: https://www.wordfence.com/products/wordfence-premium/
- **[S6]** DataDome pricing: https://datadome.co/pricing/
- **[S7]** Yoon & Kim, *Service-Preserving Generative Moving Target Defense for Web Applications* (2026 preprint): https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7611201
- **[S8]** Ayzenshteyn, Weiss & Mirsky, USENIX Security 2025: https://www.usenix.org/conference/usenixsecurity25/presentation/ayzenshteyn
- **[S9]** Singapore CSA, *Critical Vulnerabilities in PHP (PHP2Shell)* (2026-10-21): https://www.csa.gov.sg/alerts-and-advisories/alerts/al-2026-151/

---

**Status disclaimer:** This is a research-backed working strategy, **not** evidence of product-market fit, a customer agreement or verified protection levels. Market assumptions and pricing require direct customer validation.
