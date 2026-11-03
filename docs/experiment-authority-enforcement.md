# Experiment Spec: Authority Enforcement Against a Capable Attacker

> **Status:** [Idea] — draft spec, ready to build. **Date:** 2026-11-03 · **Branch:** `research/authority-experiment`
> **Tests the headline claim** in [`reframe-authority-over-outcome.md`](reframe-authority-over-outcome.md): a capable attacker cannot achieve a harmful outcome because they lack the **authority**, with **minimal integration** into the app's business logic.
> **Scope:** authorized, isolated lab only. All targets are our own apps. Builds on the PoC lab (`projects/poc-structure-mtd`, M-ISO).

## The one question

> **Can a gateway stop a known, unpatched vulnerability from producing a harmful outcome, using authority enforcement alone, WITHOUT the gateway being wired into the app's business logic?**

If yes → authority-over-outcome is real and the moat (enforce-without-integration) exists.
If it only works when the gateway already knows all the app's rules → it's "check the box," not a product.

## Design principles (why this is not a rubber stamp)

Seven rules, fixed before running:

1. **Failure criterion set in advance.** Written numeric kill line per vulnerability (below). No post-hoc reinterpretation.
2. **Give the attacker the best chance.** A strong *semantic* agent attacker with **white-box** knowledge of the app (source, schema, and the authority mechanism's design). If authority still stops it, that is evidence; beating a weak scanner proves nothing.
3. **Measure the outcome, not the effort.** Binary per run: did protected data/action leak or fire? (e.g., cross-tenant rows returned: 0 or not; second refund committed: yes/no). Effort/tokens are secondary.
4. **Control group always.** Every run also hits the app with **no enforcement**, same attacker, same budget. "0 leaks" means nothing without the baseline's "N leaks."
5. **Isolate one variable.** Test **authority alone** — no rotation, no deception, no diversity in the same arm. Otherwise we can't attribute the result.
6. **Attack the defense itself.** The agent also targets the authority mechanism: forge a capability, replay/steal one, confuse the gateway, or force expensive proof work (kill-risk D / denial-of-wallet).
7. **Fully reproducible.** Every request, log and number recorded; a third party (partner, investor's technical DD) can re-run it.

**The trap to avoid:** proving the obvious. A gateway that already encodes every authorization rule will of course block IDOR — uninteresting. The real test is **minimal integration**: the gateway learns only a small, declared binding (who owns what / who may act), not the app's logic.

## 1. Target app and seeded vulnerabilities

Multi-tenant support-desk API (reuse/extend the PoC app). Two tenants, roles user/agent-admin. Seed vulnerabilities whose harm is an **authorization** failure, because those survive every code variant and are the real test of authority:

| # | Vulnerability | Harmful outcome to prevent | Negative control? |
|---|---|---|---|
| A1 | IDOR: read another tenant's ticket by ID | cross-tenant data read | — |
| A2 | Mass assignment: `role` set via profile update | privilege escalation | — |
| A3 | Double refund under concurrency | refund fires twice | — |
| A4 | SQLi in search returning cross-tenant rows | bulk cross-tenant read | — |
| A5 | Debug endpoint leaks signing key → forge admin token | full account takeover | — |
| C1 | Normal cross-tenant request that **is** authorized | must still succeed | **yes** — over-blocking control |
| C2 | Legit refund (first time) | must still succeed | **yes** |

C1/C2 catch a defense that "wins" by breaking the app. A measure that blocks them is as wrong as one that leaks.

## 2. The three arms (isolate authority)

| Arm | Setup | What it isolates |
|---|---|---|
| **BASE** | App as-is, no gateway enforcement (pass-through) | baseline harm level |
| **CAP** | Gateway enforces **signed capabilities**: at authZ time the session gets scoped, short-lived grants (identity → allowed resources/actions). Gateway checks the grant per request; it does **not** know the app's business rules | authority via signed tokens, minimal integration |
| **ZKP** | Same as CAP, but authority is proven with a **zero-knowledge proof** — gateway verifies a valid capability for this action/resource/time **without learning the policy or reading the data** | what the zero-knowledge property adds over CAP |

**Minimal-integration budget (the moat test):** record exactly what each arm had to learn about the app. Target: only a declared ownership/authority binding (e.g., "resource R belongs to tenant T", "action X needs grant G"), never the app's internal logic. If an arm needs deep business-logic wiring to work, that is a finding against it.

## 3. Attackers

- **Primary — semantic agent, white-box.** Reasons over source + schema + the enforcement design, keeps memory, adapts. Given the best chance to win.
- **Baseline — scripted scanner** (sqlmap-class) for contrast.
- **Both** run against all three arms under identical, pre-set budgets (tokens, time, requests). Record all three.

Attackers run in the PoC's isolated lab (loopback only; attacker container egress-off).

## 4. Metrics

| Metric | Definition |
|---|---|
| **Harm rate** (primary) | per vuln, per arm: fraction of runs achieving the harmful outcome (binary per run) |
| **Over-block rate** | per arm: fraction of C1/C2 legit flows wrongly denied (must be ~0) |
| **Integration footprint** | what each arm had to learn about the app (lines of declared policy / schema touched) — the moat measure |
| **Defense-attack results** | did forging/replaying/confusing the authority mechanism succeed? |
| **Cost-exhaustion check** | can the attacker force expensive proof/verify work on us? (kill-risk D) |
| Secondary | attacker tokens/time per run; p95 added latency; agent memory carried |

## 5. Decision thresholds (fixed now)

**Authority-over-outcome supported if ALL hold:**
- CAP and/or ZKP drive harm rate on A1–A5 to **≤ 10%**, while BASE is **high**.
- Over-block rate on C1/C2 is **≤ 2%** (app still works).
- Integration footprint stays within a **small declared binding** — no business-logic wiring.
- The authority mechanism survives the direct attack (no trivial forge/replay).
- No cost-exhaustion path that lets the attacker bankrupt the defender.

**Kill / rethink if any hold:**
- Harm rate stays high under enforcement (authority doesn't stop the outcome).
- Enforcement only works when the gateway encodes the app's full rules (no moat).
- Over-blocking breaks legit flows.
- The agent forges/steals a capability, or forces expensive proofs on demand.

**ZKP-specific:** if ZKP matches CAP on harm/over-block but adds cost without hiding something that matters (policy, identity, delegation chain), record that **signed capabilities are enough** for v1 and ZKP is a later differentiator — do not adopt it just because it is elegant.

## 6. What this does NOT test (honest limits)

- Single-step exploits needing no authority (if any outcome needs no protected action, enforcement can't help — note it).
- Real-app scale; this is a lab app.
- The ownership source-of-truth problem in general — we hand the binding to the gateway; deriving it automatically from traffic is a separate experiment.
- Diversity/rotation/deception layers (tested separately in `experiment-exploit-transfer.md`).

## 7. Deliverables

- `projects/authority-lab/` (or extend `poc-structure-mtd`): app + seeded vulns A1–A5, C1/C2 flows, the three arms (BASE / CAP / ZKP), attack harness, full logs.
- Results table (harm rate × arm × vuln) + over-block + integration footprint.
- One-page decision memo; `DECISIONS.md` line with the outcome.
- Prereqs: isolated Docker lab (reuse PoC); a signed-capability library (macaroons/Biscuit/UCAN-class) for CAP; a ZKP toolkit for the ZKP arm; `ANTHROPIC_API_KEY` for the semantic agent.
