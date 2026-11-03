# GENER.NET — Israel & U.S. Pilot Prospect List

> **Updated:** 2026-11-03 · **Status:** Research shortlist; no confirmed customer interest or pilot approvals · **Audience:** GENER.NET founders  
> **Companion:** [Market Selection & GTM](./MARKET_SELECTION_AND_GTM_2026-11.md) · [Product context](../CLAUDE.md)

## TL;DR

**Run two tracks in parallel.** Use **Snipe-IT** and, subject to its license, **Invoice Ninja** to demonstrate GENER.NET on a real application deployed **locally**. Approach **Glassix, Fireberry and Arbox** in Israel for founder-led technical discovery. Expand to **Storydoc, vcita and Webconnex** as next commercial-pilot candidates.

**The goal is not to pitch 23 companies at once.** Secure a repeatable benchmark, 3–5 conversations, and one written, authorized staging-only pilot. Rankings reflect strategic fit, **not evidence of vulnerabilities, an active attack problem, budget or willingness to participate**.

## Action Items — Start Here

| Priority | Action | Suggested timing | Deliverable |
|---|---|---|---|
| **P0** | Deploy an isolated local Snipe-IT instance and select one internal Laravel workflow. | Week 1 | Baseline, tests, fixed version/commit and reproducible attack scenario |
| **P0** | Review Invoice Ninja's Elastic License 2.0 terms before building/distributing a commercial demo. | Week 1 | Documented permitted use; local deployment only |
| **P0** | Prepare a **one-page benchmark**: static vs. isolated vs. deceptive vs. generative + isolation + deception. | Week 1 | Functional correctness, exploit reuse, defender cost and rollback results |
| **P0** | Contact engineering leaders at **Glassix, Fireberry and Arbox** via verified public channels. | Week 1 | Three personalized outreach messages and tracked follow-ups |
| **P1** | Contact **Snipe-IT and Invoice Ninja** maintainers/founders after a meaningful demo exists. | Weeks 1–2 | Technical feedback, potential design-partner conversation |
| **P1** | Expand to **Storydoc, vcita and Webconnex** once the pilot charter is concrete. | Week 2 | Qualified discovery calls, not generic sales outreach |
| **P1** | Confirm contact names, current roles and valid channels immediately before each message. | Ongoing | Verified CRM record; do not guess personal email addresses |
| **P1** | Ask permission before accessing or testing any target company environment. | Always | Written authorization and staging-only scope |
| **P2** | Reassess the B and C lists based on actual response, engineering compatibility and buyer pain. | After first 5–8 conversations | Updated priority score and next outreach wave |

**Success condition:** One named technical sponsor who can authorize a safe staging pilot, define a measurable security problem, and identify a potential budget owner.

---

## 1. Prioritized Prospect Matrix

**Priority labels:** **A** = approach or build demo now; **B** = second wave; **C** = future distribution/OEM. These are research judgments, not company commitments.

| # | Company | Market | Tier | Motion | Why it is on the list |
|---|---|---|---|---|---|
| 1 | **Snipe-IT / Grokability** | U.S. | **A** | Local demo + design partner | Public PHP/Laravel asset-management application, users and roles [P1] |
| 2 | **Invoice Ninja** | U.S. | **A** | Licensed local demo + design partner | Source-available Laravel billing app; license review required [P2] |
| 3 | **Glassix** | Israel | **A** | Design partner | Customer-support/messaging SaaS, close to existing SupportDesk demonstration [P3] |
| 4 | **Fireberry** | Israel | **A** | Design partner / customer | CRM, business workflows and user access [P4] |
| 5 | **Arbox** | Israel | **A** | Design partner / customer | Booking and business-management workflows [P5] |
| 6 | **Storydoc** | Israel | **A** | Design partner | Shared documents, user workflows and integration surfaces [P6] |
| 7 | **vcita** | Israel | **A** | Commercial candidate | Client portals, scheduling and SMB operations [P7] |
| 8 | **Webconnex** | U.S. | **A** | Commercial candidate | Ticketing, registrations and web transaction flows [P8] |
| 9 | Discourse | U.S. | B | Local demo + design partner | Public community-platform code; different Ruby/Rails stack [P9] |
| 10 | Appsmith | U.S. / India | B | Local demo / future channel | Application-building platform with public repository [P10] |
| 11 | Help Scout | U.S. | B | Commercial candidate | Customer-support software and integrations [P11] |
| 12 | Cal.com / Cal.diy | U.S. | B | Local demo / platform | Public Cal.diy track; Cal.com production code no longer equivalent to public demo [P12] |
| 13 | Smoove | Israel | B | Commercial candidate | Forms, marketing automation and workflows [P13] |
| 14 | CommBox | Israel | B | Commercial candidate | Customer communications and connected web workflows [P14] |
| 15 | Guidde | Israel / U.S. | B | Commercial candidate | AI-assisted content generation and sharing [P15] |
| 16 | EasySend | Israel / U.S. | B | Commercial candidate | Digital intake and customer journeys; likely larger approval burden [P16] |
| 17 | Oktopost | Israel / U.S. | B | Commercial candidate | B2B social-management platform and permissions [P17] |
| 18 | Fillout | U.S. | B | Customer / future platform | Web forms, file uploads and integrations [P18] |
| 19 | Close | U.S. | B | Commercial candidate | CRM and workflow APIs [P19] |
| 20 | Lawmatics | U.S. | B | Commercial candidate | Client intake, documents and legal CRM [P20] |
| 21 | Trainual | U.S. | B | Commercial candidate | Workforce content and role-based workflows; security pain unproven [P21] |
| 22 | **10Web** | U.S. / Armenia | **C** | Hosting / OEM later | AI/WordPress website infrastructure [P22] |
| 23 | **Elementor** | Israel | **C** | Platform / OEM later | Large WordPress platform ecosystem [P23] |

*Market denotes public business presence, not verified incorporation or headquarters. Headcount and exact underlying stack are intentionally not asserted unless backed by a technical source. No company has expressed interest as a result of this research.*

## 2. Tier A — Detailed Outreach Cards

### A1. Snipe-IT / Grokability — strongest first technical demo

- **Website:** https://snipeitapp.com/
- **Source:** https://github.com/grokability/snipe-it
- **Public evidence:** Asset-management application with a publicly available Laravel codebase [P1].
- **Target role:** CTO / maintainer / lead engineer. Alison Gianotto and Brady Wetherington appear in the company's public team material; **verify current roles and preferred outreach channels**.
- **Proposed experiment:** Run a self-hosted instance with synthetic assets and users. Choose one internal asset-assignment or read workflow; validate behavioral equivalence and repeatability of an attack against the controlled application. Evaluate session continuity and rollback.
- **Why first:** A demonstration can be built before requesting the company's time.
- **Unknown:** Appetite for partnership, actual security pain, decision-maker and license obligations for any proposed distribution.
- **Next action:** Pin a commit, review its license, reproduce a baseline and send a one-page technical result.

### A2. Invoice Ninja — second reproducible Laravel demo

- **Website:** https://invoiceninja.com/
- **Code:** https://github.com/invoiceninja/invoiceninja
- **Public evidence:** Laravel-based application with invoicing and client-facing workflows [P2].
- **Important license correction:** **Source-available under Elastic License 2.0**, **not unrestricted open source**. Check the exact license and use rights before making or distributing a commercial derivative.
- **Target role:** Founder / backend engineering lead; Hillel Coren is identified in public company material. Confirm the current contact path on the company website.
- **Proposed experiment:** Isolated invoice-view or document-generation flow with fake data; no live payments, live customer records or attacks on hosted infrastructure.
- **Unknown:** Whether the team wants a design partnership and whether the proposed use is permitted by current terms.
- **Next action:** Review the license, deploy a local copy, document a workflow and approach the team with measured results.

### A3. Glassix — closest match to existing SupportDesk demo

- **Website:** https://glassix.com/
- **Public evidence:** Customer-support and messaging platform with AI capabilities [P3].
- **Target role:** CTO / co-founder / VP Engineering; **verify any named individual's current position** rather than relying on dated directories.
- **Proposed experiment:** Test a first-party support import, message-handling or attachment workflow **only if the company confirms a suitable staging component**.
- **Potential hook:** Existing SupportDesk demonstration is conceptually similar and could reduce the effort to understand the pilot.
- **Unknown:** Technology stack, current attack pain, test ownership, willingness to deploy generated variants.
- **Next action:** Send a personalized technical introduction and request a 20-minute discovery call.

### A4. Fireberry — CRM workflow and user permissions

- **Website:** https://www.fireberry.com/
- **Public evidence:** Customer-relationship-management and business-automation product [P4].
- **Target role:** CTO / VP R&D / AppSec lead.
- **Proposed experiment:** Internal CRM workflow on synthetic records; compare verified variants while preserving external API and role behavior. **Do not claim that route diversification fixes authorization bugs.**
- **Unknown:** Current stack, security tools, incident burden and budget.
- **Next action:** Discovery focused on applications they directly operate and whether there is a discrete staging service.

### A5. Arbox — scheduling and client workflows

- **Website:** https://www.arboxapp.com/
- **Public evidence:** Business-management software with scheduling/membership operations [P5].
- **Target role:** Founder / CTO / head of engineering.
- **Proposed experiment:** Synthetic booking or cancellation flow in staging; verify consistency across variants, session handling and rollback.
- **Unknown:** Whether automated abuse is materially painful. **Ask; do not assert that it is occurring.**
- **Next action:** Founder-led outreach asking about a small, testable component.

### A6. Storydoc — document sharing

- **Website:** https://www.storydoc.com/
- **Public evidence:** Interactive business-document platform and integrations [P6].
- **Target role:** CTO / co-founder, after verifying the current individual.
- **Proposed experiment:** A generated or shared test document, internal document-access workflow and regression verification, without real business documents.
- **Unknown:** Deployment architecture, application ownership and policy regarding AI-generated production code.
- **Next action:** Send a scenario-specific demonstration outline.

### A7. vcita — paid-pilot potential

- **Website:** https://www.vcita.com/
- **Public evidence:** SMB business software with client management, scheduling and operational workflows [P7].
- **Target role:** CTO / VP Engineering / security owner.
- **Proposed experiment:** Client portal or scheduling in staging, excluding the payment-processing core.
- **Unknown:** Procurement process, existing security posture and spend.
- **Next action:** Pair an engineering sponsor with a budget owner and a written definition of pilot success.

### A8. Webconnex — U.S. commercial candidate

- **Website:** https://www.webconnex.com/
- **Public evidence:** Registration, ticketing and donation products [P8].
- **Target role:** CTO / VP Engineering; public materials identify Eric Knopf as a founder, but **confirm current role**.
- **Proposed experiment:** A synthetic event-registration flow with no real payments.
- **Unknown:** Whether automated misuse is an active concern and what is already mitigated by existing security tools.
- **Next action:** Contact through the verified company contact route with a measurable, low-risk staging proposal.

## 3. Tier B — Second-Wave Candidates

| Company | Official site / public code | Hypothetical pilot component | Who to approach / principal unknown |
|---|---|---|---|
| **Discourse** | https://www.discourse.org/ · https://github.com/discourse/discourse | Locally hosted forum/admin route | Maintainer or platform security; additional Ruby/Rails work [P9] |
| **Appsmith** | https://www.appsmith.com/ · https://github.com/appsmithorg/appsmith | Internal app access workflow | CTO/security; may become distribution partner rather than customer [P10] |
| **Help Scout** | https://www.helpscout.com/ | Support workflow / attachment processing | CTO / engineering; implementation stack unknown [P11] |
| **Cal.com / Cal.diy** | https://cal.com/ · https://cal.diy/ | Public Cal.diy booking example | Maintainer / CTO; do not represent public code as current production code [P12] |
| **Smoove** | https://www.smoove.io/ | Form or automation workflow | CTO; verify ownership and stack [P13] |
| **CommBox** | https://www.commbox.io/ | Messaging workflow in staging | CTO / platform security [P14] |
| **Guidde** | https://www.guidde.com/ | Content upload or sharing | CTO / engineering; quantify actual risk [P15] |
| **EasySend** | https://www.easysend.io/ | Synthetic digital-intake form | CTO / AppSec; potential enterprise review burden [P16] |
| **Oktopost** | https://www.oktopost.com/ | B2B social workflow and permissions | VP R&D / CTO [P17] |
| **Fillout** | https://www.fillout.com/ | Form submission / file upload | CTO / engineering [P18] |
| **Close** | https://www.close.com/ | Internal CRM API workflow | CTO / security [P19] |
| **Lawmatics** | https://www.lawmatics.com/ | Legal client intake with synthetic data | CTO; stronger confidentiality requirements [P20] |
| **Trainual** | https://trainual.com/ | Training content with multiple roles | Engineering; commercial pain unproven [P21] |

## 4. Tier C — Distribution Prospects, Not First Pilot Targets

**10Web** — https://10web.io/ [P22]  
Potential future integration in a WordPress/AI hosting platform. Revisit only after GENER.NET demonstrates low-touch installation, reliable verification and sensible per-app unit economics.

**Elementor** — https://elementor.com/ [P23]  
Large WordPress product ecosystem, potentially useful for OEM or platform distribution. Not a near-term design partner for a brittle MVP because integration, policy and procurement could dominate the project.

## 5. Outreach Workflows

### Track 1: Local-Code Technical Evidence
**Targets:** Snipe-IT, Invoice Ninja; later Discourse and Cal.diy.

1. Check software license, pin an exact version and deploy the product on infrastructure under our control.
2. Choose a bounded workflow with test data.
3. Compare baseline, isolation, deception and verified generative variant.
4. Preserve scripts, test outputs, environment details, costs and limitations.
5. Approach maintainers only after the findings are clear. **Never test a company's live services without explicit permission.**

### Track 2: Israeli Design-Partner Discovery
**Targets:** Glassix, Fireberry, Arbox, Storydoc.

1. Identify and verify the CTO / lead engineer through official channels.
2. Personalize one paragraph around the product's actual workflow—not an invented attack incident.
3. Request a 20-minute technical call.
4. Ask which component can safely run in staging, who owns it, and which measured attack matters.
5. Seek written authorization and a named engineer for the pilot.

### Track 3: Commercial Pilot
**Targets:** vcita, Webconnex, and later Help Scout / Lawmatics.

1. Qualify actual pain, existing defenses and budget ownership.
2. Propose a paid but narrowly scoped staging evaluation where appropriate.
3. Require mutually accepted metrics and stop conditions.
4. Decide on annual subscription only after technical and budget validation.

## 6. Initial Outreach Tracker

| Account | Target role | Channel | Status | Immediate next step |
|---|---|---|---|---|
| Snipe-IT | CTO / maintainer | Official website / project's documented community channels | **Not contacted** | Finish local benchmark; verify contact |
| Invoice Ninja | Founder / backend lead | Official website/contact page | **Not contacted** | Review ELv2; run local example |
| Glassix | CTO / engineering leader | Official site / verified professional profile | **Not contacted** | Send tailored SupportDesk introduction |
| Fireberry | CTO / VP R&D | Official site / verified professional profile | **Not contacted** | Book security/engineering discovery |
| Arbox | Founder / CTO | Official site / verified professional profile | **Not contacted** | Ask about suitable booking-flow experiment |
| Storydoc | CTO / co-founder | Official site / verified professional profile | **Not contacted** | Show document-sharing scenario |
| vcita | CTO / VP Engineering | Official site / verified professional profile | **Not contacted** | Validate budget and portal pilot |
| Webconnex | CTO / VP Engineering | Official contact channel | **Not contacted** | Offer registration-flow pilot |

**CRM fields to add after contact:** verified contact name and role, URL/source/date verified, date of outreach, response, actual security pain, relevant app stack, staging owner, internal champion, budget owner, authorization status, next action and follow-up date.

## 7. Message Templates

### Israel — concise technical outreach (English, personalize before use)

> Hi, we're building GENER.NET, a verified adaptive-defense approach for web applications. We generate behavior-preserving variants of selected internal components and test whether they make automated exploits harder to reuse. We're looking for a few design partners to evaluate one component **in staging only**, with synthetic data and explicit success criteria. We have a SupportDesk demonstration and would love a 20-minute technical conversation. Would this be relevant for your engineering team?

### U.S. — design partner (English)

> Hi, we're building GENER.NET, a verified adaptive-defense approach for web applications. We're testing whether isolated, behavior-preserving implementation variants can make automated exploit reuse more expensive without breaking legitimate workflows. We're looking for a small number of technical design partners for strictly authorized, staging-only evaluations. We can share a reproducible benchmark and would welcome a 20-minute engineering conversation. Is this worth exploring?

### Public-code project — after the benchmark exists

> Hi, we ran a controlled research benchmark on a locally hosted, appropriately licensed copy of your application. We evaluated whether verified component diversity plus isolation changes exploit reuse while preserving existing behavior. We'd welcome a technical review of the methodology and can share the benchmark results. We have not tested any production system or live customer data.

## 8. Qualification and Safety Checklist

Before requesting a pilot, confirm:

- [ ] A demonstrable customer pain: measurable attack/reuse cost that current WAF, bot defense or patching does not solve.
- [ ] A named engineering owner and separately identified decision/budget owner.
- [ ] **Written authorization**, agreed target scope and a staging-only deployment.
- [ ] One component and 1–3 reproducible workflows with synthetic data.
- [ ] Stable public URLs, API contracts and session behavior.
- [ ] Explicit behavioral-equivalence, state and role/authorization checks.
- [ ] Working rollback and operational monitoring.
- [ ] Comparable attacker budget across experimental groups.
- [ ] A clear stop criterion if the new defense increases risk or costs.
- [ ] Permission to publish any benchmark, logo or customer name separately.

## 9. Corrections and Evidence Quality

| Previous impression | Corrected record |
|---|---|
| Invoice Ninja is ordinary unrestricted open source | **Source-available, Elastic License 2.0**; check the license and current repository terms [P2]. |
| All Cal.com production code is publicly available | The production repository was made private in April 2026; public **Cal.diy** is a distinct demonstration route [P12]. |
| Exact team size or CTO name is stable | People and headcount change; **reverify current titles immediately before outreach**. |
| A company's product category proves specific security incidents | It does **not**. Attack surfaces here are proposed experimental workflows, not vulnerability claims. |
| A public GitHub repository authorizes testing the company's service | It does **not**. Only local/sandboxed or explicitly authorized targets are acceptable. |
| Priority A means willingness to pay or participate | It is only a **research prioritization** based on perceived strategic fit. |
| Named prospects all run PHP/Laravel | **Unknown** except where a specific public repository documents the technology. |
| Strong product fit proves rapid enterprise sales | Buying timelines, security reviews and price sensitivity remain unvalidated. |

## Sources and Verification Links

Primary company sites and code repositories are used to anchor company/product existence and, where relevant, the codebase. **They do not establish current employee counts, security incidents, specific buyer names or willingness to participate.** Re-check each source before sending outreach.

- **[P1] Snipe-IT:** https://snipeitapp.com/company · https://github.com/grokability/snipe-it
- **[P2] Invoice Ninja:** https://invoiceninja.com/our-story/ · https://github.com/invoiceninja/invoiceninja · https://invoiceninja.github.io/docs/
- **[P3] Glassix:** https://glassix.com/
- **[P4] Fireberry:** https://www.fireberry.com/
- **[P5] Arbox:** https://www.arboxapp.com/
- **[P6] Storydoc:** https://www.storydoc.com/
- **[P7] vcita:** https://www.vcita.com/
- **[P8] Webconnex:** https://www.webconnex.com/
- **[P9] Discourse:** https://www.discourse.org/ · https://github.com/discourse/discourse
- **[P10] Appsmith:** https://www.appsmith.com/ · https://github.com/appsmithorg/appsmith
- **[P11] Help Scout:** https://www.helpscout.com/
- **[P12] Cal.com / Cal.diy:** https://cal.com/ · https://cal.diy/ · https://github.com/calcom/cal.com
- **[P13] Smoove:** https://www.smoove.io/
- **[P14] CommBox:** https://www.commbox.io/
- **[P15] Guidde:** https://www.guidde.com/
- **[P16] EasySend:** https://www.easysend.io/
- **[P17] Oktopost:** https://www.oktopost.com/
- **[P18] Fillout:** https://www.fillout.com/
- **[P19] Close:** https://www.close.com/
- **[P20] Lawmatics:** https://www.lawmatics.com/
- **[P21] Trainual:** https://trainual.com/
- **[P22] 10Web:** https://10web.io/
- **[P23] Elementor:** https://elementor.com/

---

**Operating recommendation:** Week 1—local Snipe-IT benchmark, Invoice Ninja license review and personalized approaches to Glassix, Fireberry and Arbox. Week 2—technical discussions and follow-up with Storydoc, vcita and Webconnex. Select a design partner on **real pain, staging access, an accountable sponsor and mutually agreed measurements**, not on brand recognition or employee count.
