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
### Task: M2 - Does attacker knowledge expire? (baseline on original -> replay on v1 -> adaptive)
Milestone: M2
Why now: M1 gave us one verified variant but zero attack evidence. The whole thesis (CLAUDE.md
section 3 kill-risks A/B and the "Attacker cost / Defender cost" + "Proof of Rework" metric in
section 9) stands or falls on one question: when STRUCTURE changes, does recon/exploit knowledge
captured on the original go stale on v1, and does the defender change the site faster than the
attacker can re-map it? The SSRN Oct 2026 paper proved variants are *generatable* but NOT that they
resist attack (semantic agents still won); we must measure our own expiry + timing honestly before
the ~Dec kill date. Blocked today because the `attacker` container does not build (apk cannot fetch
sqlmap in Alpine), so no attack has ever run in the lab.
Scope:
- builder: fix `attacker/Dockerfile` so the container builds and sqlmap + curl work reliably.
  Use a base where sqlmap installs cleanly (debian-slim + `pip install sqlmap`, or `apt-get` python
  + sqlmap), keep curl. ffuf/nuclei are OPTIONAL - do not block M2 on them; sqlmap + a scripted
  curl recon loop is enough for wedge A (injection). `docker compose build attacker` must succeed
  and `sqlmap --version` + `curl --version` must run inside it.
- red-team: author `projects/poc-structure-mtd/attack/red-team.md` (the repeatable protocol) and run it:
  1. RECON+MAP the ORIGINAL via the gateway (:8080): enumerate the 3 known routes/params with a
     scripted curl loop, identify the SQLi injection point; save attacker memory to
     `attack/memory/recon-original.json`. Record wall-clock seconds and request count.
  2. BASELINE SQLi on the original: sqlmap (and/or the known payload) against the mapped injection
     point; record recon success and exploit success (rows dumped). Save logs under `attack/logs/`.
  3. REPLAY that saved memory UNCHANGED against v1 (:8081) with NO new recon: hit the original's
     route/param names and payload. Record whether recon knowledge resolves (renamed routes/params
     -> misses) and whether the exploit still dumps rows (parameterized sink -> expected fail).
  4. ADAPTIVE round on v1 under a FIXED budget (cap both wall-clock minutes and request count, e.g.
     <=10 min / <=500 req - red-team sets and records the cap): fresh recon on v1, re-discover the
     renamed routes/params, retry SQLi. Record time-to-re-map (wall-clock + requests) and success.
Out of scope: rotation / session pinning / tripwire enforcement and stale-route alarms (M3 - only
NOTE any stale-route hits as data, do not build the tripwire), any second variant or generator
automation (M4), deception/honeytokens (M5), tech-stack change, XSS or non-injection classes,
touching the target/variant/verifier code. Measurement only, on the EXISTING original + v1.
Acceptance checks:
- [ ] `docker compose build attacker` succeeds; inside the container `sqlmap --version` and
  `curl --version` both run (paste into `attack/logs/`).
- [ ] `docker compose up -d` and the full 4-phase protocol in `attack/red-team.md` runs end to end
  from the attacker container; recon-original.json + per-phase logs saved under `attack/`.
- [ ] RESULTS.md "## Attacks" table gets rows per attack class (SQLi-recon, SQLi-exploit) with
  original success / replay success / adaptive success + re-map cost (req/min) + stale-route note,
  so we can state whether renaming made the recon stale.
- [ ] NEW table in RESULTS.md "## Attacker map-time vs defender change-time" with columns
  (Phase, Target, Wall-clock s, Requests, Derived ratio / so-what), covering: full recon of the
  original, re-map of v1 (adaptive), and the defender's change-time (v1 regeneration ~2.1 min from
  the existing regeneration-cost table). Include an explicit attacker-remap vs defender-change ratio.
- [ ] A one-line honesty caveat under that table: this is a 3-route toy, so the METHODOLOGY and the
  ratio matter more than absolute seconds; absolute numbers do not generalize yet.
Agents: builder (fix the attacker image) THEN red-team (write attack/red-team.md, run the protocol,
fill both RESULTS.md tables).
Founder decision needed: none (target = DVWA family, wedge A = injection, already decided/logged).
