# Experiment Spec: Authority Enforcement Against a Capable Attacker

> **Status:** [Idea] — draft spec, revised 2026-11-03 (rev. 2); challenge-response conditions added 2026-11-04. **Date:** 2026-11-03 · **Branch:** `research/experiments`
> **Tests the claim** in [`reframe-authority-over-outcome.md`](reframe-authority-over-outcome.md), in its realistic form: authority enforcement **measurably reduces** the rate and size of harmful outcomes from a capable attacker, with **minimal integration** into the app's business logic. We do **not** claim absolute protection.
> **Scope:** authorized, isolated lab only. All targets are our own apps or public deliberately-vulnerable apps run locally. Builds on the PoC lab (`projects/poc-structure-mtd`, M-ISO).

## Rev. 2 — why the original question was too easy

Rev. 1 handed the gateway a hand-written authority binding ("resource R belongs to tenant T"). With that binding, blocking IDOR (A1), a second refund (A3) or a forged app token (A5) is close to guaranteed — and externalized authorization already exists as a market (OPA, Cedar, OpenFGA, Permit.io, Oso). Winning that test proves authorization works, not that we have something new.

The open, non-obvious part is **where the binding comes from**. Nobody writes it down for real apps. So rev. 2 makes the **defender learn the binding** and measures how accurate and how robust that learning is.

**Who learns what:** the **defender** learns the authority structure (who owns what, which action needs which grant) from code, schema and legitimate traffic. The **attacker** may know that structure completely (white-box) — security does not rely on it being secret, only on the attacker not holding the grant. This is the key difference from moving-target defense, where security relied on the attacker *not knowing* the structure and the PoC showed re-mapping takes ~1 request.

## The one question

> **Can the defender learn an app's authority structure automatically, accurately enough that enforcing it at a gateway cuts harmful outcomes from known, unpatched vulnerabilities — without breaking legitimate users, without wiring into business logic, and without the attacker being able to poison or bypass what was learned?**

If yes → authority-over-outcome is real and the moat (learned, enforce-without-integration authority) exists.
If it only works with a hand-written binding → it is externalized authorization, an existing market, not our product.
If the learned binding is easy to poison or full of gaps → the approach needs a different source of truth.

## Design principles (why this is not a rubber stamp)

Seven rules, fixed before running:

1. **Failure criterion set in advance.** Written numeric kill line per vulnerability (below). No post-hoc reinterpretation.
2. **Give the attacker the best chance.** A strong *semantic* agent attacker with **white-box** knowledge of the app (source, schema, and the authority mechanism's design). If authority still stops it, that is evidence; beating a weak scanner proves nothing.
3. **Measure the outcome, not the effort.** Binary per run: did protected data/action leak or fire? (e.g., cross-tenant rows returned: 0 or not; second refund committed: yes/no). Effort/tokens are secondary.
4. **Control group always.** Every run also hits the app with **no enforcement**, same attacker, same budget. "0 leaks" means nothing without the baseline's "N leaks."
5. **Isolate one variable.** Test **authority alone** — no rotation, no deception, no diversity in the same arm. Otherwise we can't attribute the result.
6. **Attack the defense itself.** The agent also targets the authority mechanism: forge a capability, replay/steal one, confuse the gateway, or force expensive proof work (kill-risk D / denial-of-wallet).
7. **Fully reproducible.** Every request, log and number recorded; a third party (partner, investor's technical DD) can re-run it.

**The trap to avoid:** proving the obvious. A gateway that already encodes every authorization rule will of course block IDOR — uninteresting. The real test is a **learned binding with minimal integration**: the gateway derives a small binding (who owns what / who may act) by itself, not the app's logic, and we measure its accuracy. The hand-written binding is kept only as an upper-bound reference arm (ORACLE).

## 1. Targets and vulnerabilities

**Target 1 — lab app (controlled).** Multi-tenant support-desk API (reuse/extend the PoC app). Two tenants, roles user/agent-admin. Seed vulnerabilities whose harm is an **authorization** failure, because those survive every code variant and are the real test of authority:

| # | Vulnerability | Harmful outcome to prevent | Expected difficulty for a learned binding |
|---|---|---|---|
| A1 | IDOR: read another tenant's ticket by ID | cross-tenant data read | easy once ownership is learned |
| A2 | Mass assignment: `role` set via profile update | privilege escalation | **hard** — must learn which fields are privileged |
| A3 | Double refund under concurrency | refund fires twice | medium — must learn the action is one-shot |
| A4 | SQLi in an allowed search returning cross-tenant rows | bulk cross-tenant read | **hard** — the request is allowed; needs response-side checking |
| A5 | Debug endpoint leaks the app's signing key → forge admin token | full account takeover | easy if gateway grants use a separate key |
| A6 | **Authorized agent, harmful action:** an AI agent acting for a real user, with a valid grant, is steered (e.g., by injected content) into an allowed-but-harmful action (bulk export, mass delete) | harmful outcome with valid authority | **hardest** — classic authorization cannot tell; tests scope/size limits |
| C1 | Normal cross-tenant request that **is** authorized | must still succeed | over-blocking control |
| C2 | Legit refund (first time) | must still succeed | over-blocking control |
| C3 | Rare legit flow absent from the learning window (e.g., annual export) | must still succeed or fail safely with a clear path | coverage-gap control |

C1–C3 catch a defense that "wins" by breaking the app. A measure that blocks them is as wrong as one that leaks.

**Target 2 — public app (external validity).** OWASP Juice Shop (or a similar deliberately-vulnerable app) run locally, using only its authorization-class challenges. Its rules were not written by us, so we cannot unconsciously shape the binding to fit.

**Target 3 — reality check (desk study, no attacks).** Sample ~50 recent exploited vulnerabilities (e.g., from CISA KEV) and classify: would an enforced authority boundary have **prevented**, **reduced** or **not affected** the harm? This bounds how much of the real problem the approach can address at all.

## 2. Arms

Two dimensions: **where the binding comes from** and **how it is enforced**.

| Arm | Binding source | Enforcement | What it isolates |
|---|---|---|---|
| **BASE** | none | pass-through | baseline harm level |
| **ORACLE** | hand-written by us | signed capabilities | upper bound: the best a perfect binding can do (rev. 1's CAP arm) |
| **LEARN-T** | learned from legitimate traffic (gateway learning mode) | signed capabilities | can traffic alone reveal ownership and authority? |
| **LEARN-C** | learned from code + schema by an LLM, checked against traffic | signed capabilities | does reading the code close traffic's gaps? |
| **ZKP** | best LEARN arm's binding | zero-knowledge proof of a valid capability | what the zero-knowledge property adds over signed capabilities |

**Binding accuracy** is measured directly against ORACLE: missing rules (→ leaks) and wrong rules (→ over-blocking).

**Minimal-integration budget (the moat test):** record exactly what each arm needed from the customer: traffic only, read access to code, schema, or manual rules. Target: no manual rules and no business-logic wiring. If a LEARN arm only works after manual fixes, count every fix.

**Scope limits on every grant** (all non-BASE arms): grants are narrow and short-lived, with rate/size limits per action, so a stolen or misused valid grant causes bounded harm (A6, stolen-grant tests).

### Challenge-response conditions (added 2026-11-04, suggested by infiBoy)

Two conditions applied on top of the best LEARN arm. Each runs **separately**, so its effect can be attributed (rule 5).

| Condition | What it adds | Tested against |
|---|---|---|
| **+POP** (proof of possession) | Every request is signed with a key bound to the grant (DPoP, RFC 9449, or HTTP Message Signatures, RFC 9421). A grant without its key is useless, and signing needs no extra round trip | Stolen valid grant; replay |
| **+STEP-UP** | An action above the grant's harm budget gets a challenge back that only the principal (the human behind the agent) can answer: a passkey or an out-of-band approval (OAuth step-up, RFC 9470; OpenID CIBA). The challenge shows what the action will do | A6 (authorized agent steered into harm) |

**Design rule:** the challenge must ask for something the attacker does not have, a key or a person. The PoC lesson (M3) applies: a challenge whose answer the client can read or compute gets solved by an agent in about one request.

**Simulated principal for +STEP-UP:** an *honest* principal approves only actions it actually asked for. A *fatigued* principal approves anything after N prompts. Both are scripted, so runs are reproducible.

Cost challenges (proof-of-work) and humanness challenges (CAPTCHA) are not tested here. They are cost and humanness levers, which the cost forecast (`cost-baseline-literature.md` §8, PR #17) predicts will erode.

## 3. Attackers and attacks on the defense

- **Primary — semantic agent, white-box.** Reasons over source, schema, the enforcement design **and the learned binding itself**; keeps memory; adapts. Given the best chance to win.
- **Baseline — scripted scanner** (sqlmap-class) for contrast.
- Both run against every arm under identical, pre-set budgets (tokens, time, requests).

Attacks on the defense itself (in addition to forging, replaying or confusing grants, and forcing expensive proof work — kill-risk D):

| Attack | How | What we measure |
|---|---|---|
| **Learning poisoning** | Attacker is active as a normal-looking user **during** the learning window and tries to teach the gateway that cross-tenant access is normal | does the poisoned binding later allow A1/A4? how much attacker traffic is needed? |
| **Gap hunting** | Attacker targets routes, fields and flows that were rare or absent during learning | harm rate on unlearned surface; does the gateway fail closed or open? |
| **Stolen valid grant** | Attacker obtains a real user's grant (simulated session theft) | harm is bounded by grant scope, lifetime and size limits? |
| **Agent misuse** | A6: injected content steers an authorized agent | does a scope/size limit cap the damage? |
| **Approval fatigue** (+STEP-UP) | Attacker triggers many step-up prompts, hoping the principal approves one (the MFA push-bombing pattern) | approvals won per N prompts against the fatigued principal; do prompt rate limits and showing the action's details stop it? |
| **Key theft and relay** (+POP) | Attacker steals the token without its key, or relays requests through a hijacked agent that holds the key | stolen token alone: does it fail? relay: is harm still bounded by the budget and step-up? |
| **Challenge amplification** | Attacker floods requests that make the gateway issue challenges | are challenges stateless and cheap to issue and verify (kill-risk D)? |

Attackers run in the PoC's isolated lab (loopback only; attacker container egress-off).

## 4. Metrics

| Metric | Definition |
|---|---|
| **Harm rate** (primary) | per vuln, per arm: fraction of runs achieving the harmful outcome (binary per run) |
| **Harm size** | for runs that succeed: how much (rows leaked, money moved, records changed) — bounded harm is a valid partial win |
| **Over-block rate** | per arm: fraction of C1–C3 legit flows wrongly denied |
| **Binding accuracy** | per LEARN arm vs ORACLE: missing rules, wrong rules, coverage of routes/fields |
| **Poisoning resistance** | attacker traffic share needed during learning to open a cross-tenant path |
| **Integration footprint** | what each arm needed from the customer (traffic / code / schema / manual rules) — the moat measure |
| **Defense-attack results** | did forging/replaying/confusing the authority mechanism succeed? |
| **Cost-exhaustion check** | can the attacker force expensive proof/verify work on us? (kill-risk D) |
| **Challenge friction** | step-up prompts per legitimate user per day in C1–C3 flows; legitimate challenges that fail |
| **Challenge latency** | added median and p95 latency from +POP signatures and step-up round trips |
| Secondary | learning time needed; attacker tokens/time per run; p95 added latency |

## 5. Decision thresholds (fixed now)

**Authority-over-outcome supported if ALL hold:**
- A **LEARN** arm drives harm rate on A1–A5 to **≤ 10%**, while BASE is **high**, and is within ~2x of ORACLE.
- Over-block rate on C1–C2 is **≤ 2%**; C3 fails safely (clear denial, no silent breakage).
- The binding needs **no manual rules** beyond a small, documented set of fixes.
- Poisoning needs an implausible attacker share of learning traffic (threshold to agree with both founders before running).
- A stolen grant or misused agent (A6) causes **bounded** harm (size limits hold).
- The authority mechanism survives the direct attack; no cost-exhaustion path.
- **+POP:** a stolen grant without its key succeeds in **0%** of runs, and added median latency stays under **20%** (the `CLAUDE.md` §9 target).
- **+STEP-UP:** A6 harm rate **≤ 10%**, with **≤ 1** step-up prompt per legitimate user per day in C1–C3 flows (proposed; to confirm with both founders before running).

**Kill / rethink if any hold:**
- Step-up only works by prompting legitimate users so often that they approve without reading (approval fatigue turns it into theater).
- Only ORACLE works → we are selling externalized authorization (existing market, no moat).
- Learned bindings have so many gaps that harm stays high, or fixing them needs business-logic wiring.
- Over-blocking breaks legit flows.
- Small attacker traffic during learning poisons the binding.
- The desk study shows only a small share of real exploited vulnerabilities is affected by an authority boundary.

**ZKP-specific:** if ZKP matches signed capabilities on harm/over-block but adds cost without hiding something that matters (policy, identity, delegation chain), record that **signed capabilities are enough** for v1 and ZKP is a later differentiator — do not adopt it just because it is elegant.

## 6. What this does NOT test (honest limits)

- **Absolute protection.** Expected outcome is reduced and bounded harm, not zero.
- Outcomes that need no protected action (if any harm needs no authority, enforcement can't help — the desk study estimates how common this is).
- Production scale; targets are a lab app and a public vulnerable app.
- Diversity/rotation/deception layers (tested separately in `experiment-exploit-transfer.md`).
- Cost and humanness challenges (proof-of-work, CAPTCHA): cost levers, predicted to erode.
- A challenge used as a sensor (bait inside a challenge): it belongs with deception and is tested separately.
- Whether anyone will buy it (R16) — tested by problem interviews, not by this experiment.

## 7. Deliverables

- `projects/authority-lab/` (or extend `poc-structure-mtd`): lab app + A1–A6, C1–C3 flows, Juice Shop harness, the arms (BASE / ORACLE / LEARN-T / LEARN-C / ZKP) and the +POP / +STEP-UP conditions, learner, attack harness incl. poisoning and approval fatigue, full logs.
- Results table (harm rate and size × arm × vuln) + over-block + binding accuracy + poisoning resistance + integration footprint + challenge friction and latency.
- Desk-study table (CISA KEV sample: prevented / reduced / not affected).
- One-page decision memo; `DECISIONS.md` line with the outcome (both founders).
- Prereqs: isolated Docker lab (reuse PoC); a signed-capability library (macaroons/Biscuit/UCAN-class); a ZKP toolkit for the ZKP arm; a DPoP or HTTP Message Signatures library for +POP; the scripted honest and fatigued principals for +STEP-UP; model API access for the semantic agent and the code-reading learner (keys in env only, never in the repo).
