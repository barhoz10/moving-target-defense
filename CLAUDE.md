__TEST__# Project: Self-Regenerating Web Apps (AI Moving Target Defense)

> Status: ideation / early validation (Nov 2026). Nothing is built yet.
> Convention in this file: **[Decided]** = agreed direction, **[Idea]** = still open.

## 1. The idea (one paragraph)

Use AI to continuously regenerate a web application's internals (routes, parameters,
code structure, even language/framework) while keeping its behavior identical for real
users. Anything an attacker learned during reconnaissance goes stale within hours.
Pitch: **"AI attackers learn your site; we make sure what they learn expires."**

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

**Gap:** no commercial product does AI-driven regeneration of the web backend with
verified behavioral equivalence, aimed at AI-agent attackers.

## 3. What it stops / doesn't stop

- **Strong against:** injection attacks (SQLi, code injection, PHP-specific exploits),
  framework/version-specific exploits, reconnaissance by bots and AI agents, credential
  stuffing automation, scraping.
- **Weak against:** business-logic flaws and broken access control (e.g. IDOR) - the
  regenerated app must keep the same behavior, so the bug survives.
- **Main risks:** regeneration silently breaking functionality; AI attackers that
  re-map the site fast enough; LLM cost and latency.

## 4. Architecture [Idea]

Two halves: an offline pipeline that produces/validates variants, and a runtime.

### Pipeline
1. **Source of truth** - original code, tests, API contract, recorded real traffic.
   Every variant is checked against this, never against the previous variant
   (prevents drift accumulating across generations).
2. **Regeneration engine** - LLM + random seed produce variant N: new route names,
   parameter names, file layout, possibly different language/framework; removes
   dangerous patterns (eval, unsafe include, raw SQL string building).
3. **Verifier** - THE CORE / MOAT. Differential testing (same inputs to original and
   variant, compare outputs), traffic replay, fuzzing, generated hard test cases.
   Any behavioral difference -> variant rejected.

### Runtime
4. **Gateway** - in front of everything. Pins each session to one variant; holds a
   translation table (stable public name -> current internal name).
5. **Live variant** - rotates on a schedule; old variant keeps serving its existing
   sessions until they drain.
6. **Data layer** - does NOT regenerate. DB stays stable; only the access code changes
   via a thin adapter.
7. **Tripwires** - requests to stale routes or decoy endpoints = near-certain attacker
   signal. Flag the session and force early rotation.

### What must stay stable
Public URLs (bookmarks, SEO), login flow, APIs used by mobile apps/partners, database.
=> Realistic design moves the **internals behind a stable front door**. The stable
parts remain attack surface to defend conventionally.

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
  (2) backend regeneration, which incumbents don't do.
- **[Idea] Suggested first segment:** fintech / banking web portals (Israel = easy access).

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
  harder to prove (adaptive agents may just re-map).

## 9. Validation plan / next steps

1. **Narrow** to one layer + one attack class (pick wedge A or B).
2. **PoC (1-2 weeks):** take DVWA or OWASP Juice Shop -> LLM regenerates it ->
   verify with tests + traffic replay -> attack original vs variants with sqlmap and an
   AI pentest agent. Measure: % attacks broken, % regenerations that broke the app,
   cost per regeneration.
3. **Buyer conversations (10-15, in parallel):** AppSec leads / CISOs.
   - Would you let this run on production? On which apps?
   - Which attacks does your WAF/bot vendor not stop?
   - What would you need to see to trust it?
4. **Expert conversations:** doubleAI (verification), an offensive-AI researcher
   (e.g. BGU Offensive AI Lab) on whether AI attackers adapt.
5. **Kill date ~early Dec 2026:** drop the idea if the PoC can't stop real attacks
   without breaking the app, or buyers refuse to run it on production.

## 10. Open questions

- Wedge A or B?
- How fast must rotation be to beat an adaptive AI attacker's re-mapping?
- Can verification reach near-100% equivalence on real web apps (not toy apps)?
- Regeneration cost per variant at production scale; partial/targeted regeneration?
- Will customers allow AI-rewritten code on production at all?

## 11. Team workflow

- Two founders, each using their own Claude. Shared context lives in a shared Notion
  "project brain" page + this repo file.
- Main page = short current state; details on sub-pages, loaded on demand.
- Update by **merging into existing sections, not appending**; keep a separate decision
  log; mark ideas vs decisions; clean up every 1-2 weeks.
- No secrets, passwords or API keys in Notion or this file.
