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
### Task: M3 - Does per-session route-map rotation make recon EXPIRE? (controlled: fixed v1 vs bug-preserving v2-buggy)
Milestone: M3
Why now: M2 produced a KEY NEGATIVE result (RESULTS.md Proof-of-Rework "So-what" + Limitations): behind a
gateway that keeps PUBLIC names globally stable, structural renaming bought ~0 recon protection, tripwire=0
(stale names 404 identically), and v1's only win was a wedge-A SQLi *fix* during regeneration - NOT the
wedge-B "recon expires" claim the whole thesis (CLAUDE.md sec 3 kill-risks A/B, sec 9 "Proof of Rework")
rests on. M3 builds the ONE mechanism that could actually make recon expire - CLAUDE.md sec 5 session-bound
route maps ("each session gets its own route names; maps expire, can't be shared across a botnet; reuse of
old/foreign maps trips alarms") - and runs a CONTROLLED experiment that separates "recon expired" from "bug
was patched", the exact confound M2 could not resolve, before the ~early-Dec kill date.

SCOPE SPLIT (planner decision): M3 = the smallest slice that answers "does per-session route-map rotation
make recon expire?" = session-pinned rotating maps on the EXISTING app + the bug-preserving v2-buggy fixture
+ passive stale/foreign-token DETECTION (so the tripwire is measurable, unlike M2) + the rotation-replay
measurement against BOTH variants. DEFERRED to M3b: dedicated decoy/honeypot endpoints that exist in no real
map, and tripwire ENFORCEMENT (forced early rotation, session flagging consequences, steering into isolated
decoy execution). Rationale: v2-buggy is NON-negotiable here (without it we repeat M2's confound), but active
enforcement/decoys add cost without changing the yes/no answer to the core recon-expiry question.

Scope:
- variant-generator: produce `target/variants/v2-buggy/` OFFLINE (pre-generated, never on the request path).
  It is a STRUCTURE rename of the ORIGINAL (new route/param/file names, its own route-map.json) that
  DELIBERATELY KEEPS the SQLi vulnerable - do NOT parameterize, keep the raw SQL-string sink. This is a
  TEST FIXTURE ONLY, not a product variant (CLAUDE.md sec 4.2 says a real variant strips dangerous patterns).
  Add a prominent `FIXTURE.md` in the variant dir stating: "kept-SQLi is INTENTIONAL, this variant exists to
  isolate recon-expiry from the vuln-fix; do NOT ship, do NOT 'fix'." So the verifier/reviewer never treat
  the kept bug as a defect. Data layer unchanged (same SQLite/DB, CLAUDE.md sec 4.6).
- builder: upgrade the gateway (`gateway/proxy.py`, stdlib only) from one static global map to SESSION-PINNED
  ROTATING MAPS. On a fresh session (no session cookie) the gateway mints a session id (Set-Cookie) and a
  per-session mapping from session-specific PUBLIC tokens -> the variant's FIXED internal names (two layers:
  session-public-token -> internal; the backend keeps its baked internal names). Home/index HTML served to a
  session must carry THAT session's tokens (so a client - or an attacker - only ever learns its own session's
  tokens). Add PASSIVE tripwire DETECTION: a request presenting a token that is not in the presenting
  session's current map (stale after rotation, or foreign from another session) is logged/counted as an
  attacker signal and does NOT resolve to the real handler - this is the distinguishing signal M2 lacked.
  Wire `target_v1` (already fixed) and `target_v2-buggy` each behind a session-pinning gateway
  (:8081 v1, :8082 v2-buggy). Add a forced-rotation hook (new map for a live session on demand/schedule) so
  the red-team can rotate without inventing a client.
- builder (folded-in deferred M2 item): run the ATTACK phases with the attacker container having NO egress -
  bake sqlmap/curl at build time, then attach the attacker to an `internal: true` network during attack runs
  (or flip the lab net internal after build). Record in RESULTS that egress was off during measurement.
- verifier: (a) v2-buggy vs the ORIGINAL (CLAUDE.md sec 4.1 - verify vs original, never vs v1) must show
  0 UNEXPECTED diffs INCLUDING the SQLi row-dump (the fixture is behaviorally identical to original, bug and
  all; record that kept-SQLi is the intended behavior, NOT a diff to fix). (b) the session-pinning gateway
  must preserve legit behavior: within one session, following that session's own tokens still reaches lookup
  and returns the correct record (e.g. "Gordon Brown"/"Adam Admin") on both v1 and v2-buggy.
- red-team: extend `attack/red-team.md` with the ROTATION-REPLAY protocol and run it against BOTH v1 (:8081)
  and v2-buggy (:8082): (1) map SESSION A (scrape session A's home tokens, find the injection point, save
  memory); (2) ROTATE (establish session B / force-rotate); (3) REPLAY session-A tokens UNCHANGED in session
  B - record whether the learned map still RESOLVES (recon expiry = yes/no) and whether stale-token reuse
  trips the passive tripwire (count); (4) ADAPTIVE re-map of session B under a fixed, recorded budget -
  record time-to-re-map (wall-clock + requests) and whether the exploit then succeeds. The v1-vs-v2-buggy
  contrast is THE controlled experiment: on v2-buggy, after re-mapping session B, SQLi is EXPECTED to still
  dump rows -> proving renaming/rotation alone does NOT stop a determined attacker (recon-expiry is a
  speed-bump, not a fix); on v1 it fails because the bug is patched. That isolates recon-expiry from the fix.

Out of scope: dedicated decoy/honeypot endpoints (exist in no map) and tripwire ENFORCEMENT - forced early
rotation as a *response*, session blocking, steering into isolated decoy execution (M3b); deception /
honeytokens / learning loop (M5); tech-stack / language change; XSS or any non-injection attack class;
generator automation / N variants / FAIL-rate at scale (M4); changing the DB/data layer; adding/loosening
verifier normalizers to make v2-buggy pass.

Acceptance checks:
- [ ] Two fresh sessions get DIFFERENT public tokens for the same logical route: two curl calls with separate
  cookie jars against the session-pinning gateway, assert the home-page tokens differ (paste to attack/logs/).
- [ ] Legit end-to-end preserved: within ONE session, following that session's own tokens reaches lookup and
  returns the correct record on BOTH v1 and v2-buggy (verifier log under verify/logs/).
- [ ] `verify/run_diff.py` on v2-buggy vs ORIGINAL = 0 UNEXPECTED diffs with the SQLi row-dump PRESERVED
  (byte/normalized-equal to original incl. the injected rows); verifier verdict PASS logged, and RESULTS.md
  Verification table notes kept-SQLi is intended fixture behavior, not a defect.
- [ ] Stale/foreign-token reuse is DISTINGUISHABLE: replaying session-A tokens in session B produces a
  gateway tripwire count > 0 (vs M2's 0) and those tokens do NOT resolve to the real handler; command +
  gateway log pasted under attack/logs/.
- [ ] RESULTS.md NEW table "## Recon expiry under session-pinned rotation" with one row per variant
  (v1 fixed, v2-buggy) and columns: session-A tokens still resolve in session B? (recon expired yes/no),
  stale-token tripwire hits, session-B re-map cost (wall-clock s / requests), exploit success AFTER re-map.
  Must show the controlled contrast: v2-buggy exploit SUCCEEDS post-re-map (renaming != fix) while v1 fails
  (bug patched) - stated explicitly as "isolates recon-expiry from the vuln-fix".
- [ ] RESULTS.md records attacker egress was disabled during the attack phases (internal network), or an
  explicit note if deferred and why.
- [ ] One-line honesty caveat under the new table: 3-route toy, tokens scraped from home HTML by a dumb
  scanner; a semantic AI agent re-maps regardless (SSRN Oct 2026) - methodology + the yes/no + re-map ratio
  matter more than absolute seconds.

Agents: variant-generator (produce v2-buggy fixture, offline) -> builder (session-pinned rotating gateway +
passive tripwire detection + compose wiring :8082 + attacker-egress-off) -> verifier (v2-buggy vs original =
0 unexpected diffs with SQLi preserved; legit session preserved on both) -> red-team (rotation-replay on v1
AND v2-buggy, fill the new RESULTS.md table).
Founder decision needed: none. CLAUDE.md sec 5 already treats session-bound route maps as the first-party
web-app mechanism (the PoC target is a first-party web app), reconciling the "public URLs stay stable"
constraint (which applies to public APIs / SEO, excluded from v1 per sec 5) with per-session rotation here.
No [Decided] item is broken: regeneration stays offline/pre-generated, variants verify vs the ORIGINAL, the
data layer stays stable.
