# GENER.NET — Living Strategic Risk Register

> **Status:** [Idea] / operational tracker, not an approved pivot. **Created:** 2026-11-03. **Review:** every Monday (Asia/Jerusalem), beginning 2026-11-09. **Tracking issue:** [#12](https://github.com/barhoz10/moving-target-defense/issues/12). **Research:** [draft PR #3](https://github.com/barhoz10/moving-target-defense/pull/3).

## TL;DR
Track 20 outstanding strategic, engineering, security, economic and market risks. Highest-level concerns: (1) Web-centric defenses may miss agent/tool actions; (2) an attacker can avoid LLM token costs; (3) valid credentials and permissions can still be misused; (4) implementation diversity may not reduce harmful outcomes. Ratings are provisional judgments, not validated likelihoods. The five PR #3 founder decisions remain **open**.

## Action Items
1. Review all Critical risks before approving the Phase 1 problem, mission, leading direction, STRUCTURE-first PoC or a [Decided] status.
2. Benchmark scripts, tool-assisted agents and LLM-only agents against the same *authorized* lab objectives; separate structural diversity from independent action-policy enforcement.
3. Validate deployment feasibility and urgent buyer pain in five or more discovery interviews; assign accountable owners to risk IDs.
4. Record evidence and status changes weekly in this file and [Issue #12](https://github.com/barhoz10/moving-target-defense/issues/12).

## Risk Index

| ID | Severity | Failure mode | Validation / warning sign | Response candidate |
|---|---|---|---|---|
| R01 | Critical | Web-centric architecture loses relevance as direct agent/tool actions grow | Test Web versus agent/API workflows in buyer interviews | Evaluate action-level controls |
| R02 | Critical | Token-cost friction is bypassed by scripting, local tools and caching | Compare LLM-only, scripted and hybrid agents at fixed objective/budget | Do not rely on tokens as a mandatory cost |
| R03 | Critical | Authorized agent performs harmful business actions | Test delegated action permissions using owned sandbox workflows | Independent contextual action authorization |
| R04 | Critical | Structural rotation fails against semantic attackers | Compare objective success, not only exploit-script replay | Keep structure rotation as experimental arm |
| R05 | Critical | Generated variants retain common authorization defects | Cross-variant security-invariant and shared-defect tests | Independent rules and policy enforcement |
| R06 | Critical | Generated variants create new functional or security defects | Differential and stateful tests including rollbacks | Offline validation and controlled rollout |
| R07 | High | Attack traffic exhausts defender compute or regeneration budget | Compare full attacker/defender resource consumption | Cost ceilings; no AI on live critical path |
| R08 | High | Zero-information failures leak via timing or outcomes | Measure real information leakage and user debugging impact | Reduce useful leakage, avoid impossible absolute claims |
| R09 | Critical | Gateway can be bypassed via internal services | Map and test all authorized execution paths | Enforce policy at resource/action boundary |
| R10 | Critical | Cost-per-attempt metric improves without reducing real damage | Measure harmful objective success at fixed budget | Promote objective outcomes and legitimate use metrics |
| R11 | High | Experiment mixes security-rule effects with diversity effects | Use baseline, rule-only, diversity-only, combined arms | Isolate causal variables |
| R12 | Critical | Customers reject code rewriting or invasive integration | Validate deployment approval and integration path in interviews | Shadow mode / narrow deployable wedge |
| R13 | High | Existing security providers commoditize chosen solution | Check current agent authorization, IAM, API security vendors | Find measurable unmet need and channel |
| R14 | High | Agent-native vision expands into an unbuildable infrastructure project | Demonstrate one missing primitive and one paying customer | Keep Direction D as research only |
| R15 | High | Deception creates false positives or is ignored by attackers | Test adaptive agents and legitimate traffic | Isolated optional decoys, not core enforcement |
| R16 | Critical | No reachable buyer has urgent budgeted pain | Five or more structured problem interviews | Target narrow paid pilot |
| R17 | High | Stable public APIs preserve the attacker's known surface | Compare public contract exposure versus changed internals | Enforce stable boundary independently |
| R18 | High | Rotation harms tracing, debugging, caching and reliability | Test p95, incident response, rollback, trace mapping | Stable observability and safe rollback |
| R19 | High | Unapproved ideas are promoted to founder decisions | Check PR #3 approvals and DECISIONS.md evidence | Explicit founder sign-off required |
| R20 | Critical | Reference security model itself contains incorrect rules | Test ownership, delegation, stale permissions and negative cases | Human-reviewed invariants and independent checks |

## Status and ownership
- **Every entry currently:** `Open — hypothesis` (except R19: `Open — governance`); **Owner:** TBD; **Evidence:** initial document review only; **Next review:** 2026-11-09.
- **Critical:** can invalidate the thesis, prevent safe deployment, or block a viable business. **High:** important risk requiring evidence or mitigation before commitment.
- Permitted statuses: `Open`, `Testing`, `Mitigating`, `Accepted`, `Closed`. Accepted/Closed require an accountable owner, evidence link and written justification.
- On each change add: risk ID, date, owner, before/after severity and status, evidence URL, measured finding, next action and review date. Do not erase previous findings; keep stable IDs.

## Research controls and decision rules
- **Primary success:** reduction in unauthorized or harmful objective completion at a fixed, comparable attacker budget; also measure legitimate-workflow success, false positives, p95 latency and *total* defender expense. Cost ratios, tokens, request counts, exploit transfer and replay success are secondary.
- Control for mixed causes: compare baseline, security-rules-only, diversity-only and combined security controls. Include script and tool-assisted attackers, not merely LLMs.
- Do not assume the agent-native internet has replaced Web apps; this is a market scenario to validate.
- Proposed **Direction D (verified action/capability enforcement)** is an unapproved comparison track, not a product pivot. Evaluate existing standards and vendors before claiming a new protocol is needed.
- Keep all five decisions in PR #3 marked [Idea] unless explicitly agreed by founders and recorded under repo decision rules.
- Tests must use owned or explicitly authorized isolated environments. Do not claim results without linked proof.

## Updates
1. Every Monday review latest `CLAUDE.md`, `AGENTS.md`, [PR #3](https://github.com/barhoz10/moving-target-defense/pull/3), commits, issues, test reports, customer discovery and relevant verified external evidence.
2. Update the row/status and append a dated review entry below with evidence, changed IDs and next actions. If nothing changed, record **No substantive change** with the sources checked.
3. Add new risks as R21+; retain old IDs; reference duplicates. Significant new experiments, customer evidence, security incidents, competitor moves or founder decisions warrant an immediate review.
4. Cross-link tracked actions in [Issue #12](https://github.com/barhoz10/moving-target-defense/issues/12). Changes are not automatic unless a scheduled review actually runs and commits the update.

## Review History
### 2026-11-03 — Initial risk assessment
- 20 risks documented; 11 Critical, 9 High. Initial evidence: PR #3 and project documents, not measured tests.
- Owners unassigned; no claims of completed tests, buyer approval or agreed pivot.
- Next review: 2026-11-09.
