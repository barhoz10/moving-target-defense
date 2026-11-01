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
- **Target app for the PoC.** DECIDED (2026-11-01): **DVWA** family - small PHP, fits wedge A
  and the PRD's PHP input, sqlmap-friendly. (Juice Shop / SupportDesk deferred.)
- **Wedge A or B** (CLAUDE.md section 8). DECIDED (2026-11-01): **Wedge A - injection** first;
  red-team prioritizes SQLi.

## Current task
### Task: M0 lab - stand up the DVWA-style original + pass-through gateway + harness skeleton
Milestone: M0
Why now: nothing is built yet. Every later metric (FAIL rate, attack-expiry, cost) depends on
a runnable lab and an equivalence harness we trust. Getting original-vs-original to show 0 diffs
is what makes a later non-zero diff meaningful - it de-risks the verifier (the moat, kill-risk C).
Scope:
- `target/original/` - a small, self-contained vulnerable PHP app we fully own and can later
  regenerate: login + a SQLi-vulnerable record lookup (DVWA's "SQL Injection" slice, wedge A),
  plus one stored-XSS field. SQLite-backed so the lab runs offline with no MySQL image pull.
  This is the editable source M1's variant-generator needs; heavier full DVWA deferred.
- `docker-compose.yml` - services: `target` (php built-in server), `gateway` (pass-through,
  loads a route-map.json; identity map for the original), `attacker` (sqlmap/ffuf/curl).
  Single internal network, only the gateway published, bound to 127.0.0.1.
- `verify/run_diff.py` + `verify/cases/` - harness skeleton: replay recorded cases to two
  upstreams through the gateway, normalize session ids / CSRF / timestamps, diff status+body.
Out of scope: any variant (M1), rotation/tripwires (M3), nuclei, real DVWA+MySQL image,
deception. No attacks yet beyond a smoke curl.
Acceptance checks:
- [ ] `docker compose up -d` brings up target + gateway; `curl 127.0.0.1:<gw>/` returns the app.
- [ ] `python verify/run_diff.py --a original --b original` reports 0 diffs over all cases.
- [ ] RESULTS.md verification table has the original-vs-original row (cases run, 0 diffs, PASS).
Agents: builder (lab + gateway + app), then verifier (harness + the 0-diff baseline row).
Founder decision needed: none (target and wedge now decided).
