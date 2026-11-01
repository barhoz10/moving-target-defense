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
### Task: M1 v1 - first STRUCTURE variant (renamed routes/params/layout + SQLi parameterized), verifier PASS
Milestone: M1
Why now: M0 proved the harness is trustworthy (original-vs-original = 0 diffs), so a non-zero
diff is now meaningful. M1 is the first real test of the moat and kill-risk C (does regeneration
silently break behavior?) and kill-risk B (code diversity that still preserves behavior). Until
one verified variant exists, every downstream metric (attack-expiry M2, rotation M3, FAIL rate
M4) is blocked.
Scope:
- `target/variants/v1/` - a STRUCTURE regeneration of `target/original/`: renamed route paths,
  renamed query/body parameter names, and a reorganized module/file layout. Same language (PHP),
  same framework, same SQLite schema and data (data layer does NOT regenerate, CLAUDE.md 4.6).
  Behavior identical to the original for all mapped endpoints EXCEPT the known SQLi sink, which is
  rewritten to a parameterized query (dangerous pattern removed, CLAUDE.md 4.2). The stored-XSS
  field stays as-is (out of scope for wedge A).
- `target/variants/v1/route-map.json` - stable public name -> v1 internal name, for every route
  and renamed parameter, in the same format the M0 gateway already loads. The gateway translates
  public requests to v1 internal names; no request path code change (regeneration stays offline).
- `target/variants/v1/CHANGES.md` - what was renamed/moved and the SQLi fix, so the diff is auditable.
- Verifier runs the existing harness `verify/run_diff.py --a original --b v1` over the M0 case set,
  with v1 served behind the gateway using its route-map so public cases reach the renamed internals.
Out of scope: rotation / session pinning / tripwires (M3), any second variant or automation (M4),
any attack replay or red-team (M2), tech-stack change, deception, touching the DB schema/data,
and fixing the stored-XSS. One variant only.
Acceptance checks:
- [ ] `docker compose up -d` serves v1 behind the gateway; `curl` of a stable public route returns
  the same app response as the original (route-map translation resolves to the renamed v1 route).
- [ ] `python verify/run_diff.py --a original --b v1` runs all M0 cases and reports 0 behavioral
  diffs on non-attack cases (status + normalized body equal). Save the log under `verify/`.
- [ ] The run exercises route-map translation: at least one case shows the public route/param name
  differs from the v1 internal name (assert via route-map.json), proving the gateway translated
  rather than passed through. Verifier notes this in the Coverage column.
- [ ] The SQLi case input that returned injected rows against the original returns no injected
  rows against v1 (parameterized), recorded as an intended, explained difference - not a silent
  regression - in RESULTS.md and CHANGES.md.
- [ ] RESULTS.md verification table gets the `original vs v1` row (cases run, diffs, coverage note
  incl. route-map translation + the SQLi intended-diff, PASS/FAIL verdict).
- [ ] RESULTS.md regeneration-cost table gets the v1 row (tokens / $ / minutes / verifier verdict).
Agents: variant-generator (produce v1 + route-map.json + CHANGES.md), then verifier
(run_diff original vs v1, route-map-translation check, RESULTS.md rows).
Founder decision needed: none (target = DVWA family and wedge A = injection already decided/logged).
