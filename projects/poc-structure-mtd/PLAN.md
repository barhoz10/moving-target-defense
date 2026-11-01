# PoC: STRUCTURE moving-target defense

Goal (CLAUDE.md section 9, step 2): regenerate a vulnerable web app's STRUCTURE with an LLM,
verify each variant behaves like the original, and measure whether attacker knowledge
expires. Kill date for the idea: ~early Dec 2026.

Driven by the agent team in `.claude/agents/`. One loop = `/poc-loop` in Claude Code.

## Headline metrics (filled in `results/RESULTS.md`)
- % of regenerations that broke the app (verifier FAIL rate)
- % of attacks broken: replayed recon/exploits that stop working on a variant
- Attacker re-map cost on a variant (requests, time) vs original
- Cost per regeneration (tokens / $ / minutes)

## Milestones
- **M0 - Lab.** docker-compose: target (original), gateway (pass-through + route-map support),
  `attacker` container (sqlmap, ffuf, nuclei), all on an internal network, bound to 127.0.0.1.
  Verify harness skeleton running against original-vs-original (must show 0 diffs).
- **M1 - First variant.** `variant-generator` produces v1; verifier PASS.
- **M2 - Does knowledge expire?** red-team baseline on original, replay on v1, adaptive round.
- **M3 - Rotation.** gateway pins sessions to a variant, rotates on schedule, drains old
  sessions, tripwire on stale-route hits.
- **M4 - Automate.** script the generator (API + seed), produce N variants unattended, report
  FAIL rate and cost per variant.
- **M5 - Toward the 3-app experiment** (CLAUDE.md section 9, step 3): add deception
  (honeytokens, decoy routes) and compare Static vs Generative.

## Open founder decisions (planner will stop on these)
- **Target app for the PoC.** Options: DVWA (small PHP, fits wedge A and the PRD's PHP input,
  sqlmap-friendly), OWASP Juice Shop (Node, larger, many vuln classes, slower to regenerate),
  SupportDesk demo (ours, FastAPI, but the code isn't in the repo yet).
- **Wedge A or B** (CLAUDE.md section 8) - decides which attack class red-team prioritizes.

## Current task
_(empty - the planner writes here)_
