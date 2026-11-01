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
### Task: M-ISO - Isolation / least-privilege: prove EXPLOIT != DATA BREACH on v2-buggy (data broker + least-privilege DB window)
Milestone: M-ISO (new; the old PLAN "M4 - Automate the generator / FAIL-rate at scale" is a SEPARATE later loop, renamed here to avoid collision - do NOT do generator automation this loop)
Why now: M3 settled the wedge-B question with a KEY NEGATIVE (RESULTS.md "Recon expiry..." + CLAUDE.md sec 9 PoC findings): session-pinned rotation is a REPLAY/map-sharing DETECTION layer, NOT exploit prevention - once v2-buggy is re-mapped (~1 cheap request) the SAME UNION SQLi still dumps every credential. That is direct evidence for kill-risk A ("attacker adapts faster than the environment changes") and matches the Hugging Face case (sec 3: renaming APIs alone would not have stopped it; the breach crossed trust boundaries). The evidence says the layer that actually limits damage is sec 4.6 (data broker) + sec 4.9 (isolation / least privilege). This loop tests the core product claim "compromised variant != compromised business data" on the exact foothold M3 left standing, before the ~early-Dec kill date.
Scope:
- builder: ADD an out-of-process DATA BROKER + a least-privilege DB window; do NOT rewrite the lab, do NOT patch the app. Keep original, v1, v2-buggy, both gateways, attacker-no-egress exactly as they are.
  - New `broker/` service (its own container, stdlib only to match gateway/proxy.py style) is the SOLE holder of a connection to the stable master SQLite DB (users WITH password + messages - unchanged source of truth, CLAUDE.md sec 4.6 "DB stays stable; only the access code changes"). The broker enforces scope INDEPENDENTLY of the app: it only ever exposes the fields/rows a session is entitled to (for this toy: id, first_name, last_name - NEVER username/password).
  - Give the v2-buggy app a LEAST-PRIVILEGE DB WINDOW instead of its current full-table PDO handle: the broker publishes a password-free projection (a view/table with only id, first_name, last_name; no username, no password) and the v2-buggy app connects ONLY to that projection. The app process must have NO path to the password column (separate container + separate DB handle = a real credential boundary, not an in-app function call).
  - CRITICAL: keep the raw-concat SQLi sink in v2-buggy EXACTLY as-is (record.php `WHERE id='$uid'`). The app is NOT patched. The injectable surface stays live; only the data boundary changes. Run this as a NEW wiring of v2-buggy behind its session-pinning gateway on a NEW port (e.g. :8093 / gateway_v2b_iso) so the WITHOUT-broker v2-buggy (:8092, M3) stays available for the baseline contrast.
- verifier: prove the broker does NOT break legit behavior, verified vs the ORIGINAL (CLAUDE.md sec 4.1 - never vs a variant). Within one session, following that session's own tokens to lookup must return the correct public record (e.g. id=1 -> "Adam Admin", id=2 -> "Gordon Brown") BYTE/normalized-identical to original. The 6-case run_diff on broker-backed v2-buggy vs original must show 0 UNEXPECTED diffs (passwords were never in user-facing output, so the public contract is unchanged).
- red-team: run the SAME exploit (the M3 UNION payload) twice as a controlled contrast on the IDENTICAL unpatched app:
  (A) WITHOUT broker = v2-buggy direct full-table handle (:8092, M3 baseline): EXPECT creds dumped (admin/admin, gordonb/abc123, smithy/password).
  (B) WITH broker/least-privilege window (:8093): EXPECT the injection still "runs" at the app layer (sink unchanged, app not patched) but exfiltrates NO secret - the UNION reaching username/password errors or returns empty because those columns are not in the app's privilege scope.
  Attacker stays on the noegress internal network (as M3). Record both runs to attack/logs/.
Out of scope (name where deferred): dedicated decoys/honeypots + tripwire ENFORCEMENT / forced-rotation-as-response / steering into decoy execution (M3b); deception / honeytokens / learning loop (M5); generator automation / N variants / FAIL-rate at scale (the old M4 - separate later loop); tech-stack / language change; multi-tenant auth beyond the single column/row scoping needed to show the boundary; XSS or any non-injection class; switching the DB engine (SQLite stays - see founder note on the column-grant limitation).
Acceptance checks:
- [ ] WITHOUT-broker baseline reproduced: the M3 UNION payload on v2-buggy:8092 dumps admin/admin, gordonb/abc123, smithy/password (command + output under attack/logs/, e.g. attack/logs/iso_baseline_nobroker.log).
- [ ] WITH-broker contrast: the SAME UNION payload on broker-backed v2-buggy:8093 returns ZERO credential bytes (no username/password strings in the response); log under attack/logs/ (e.g. iso_withbroker.log). App is confirmed UNPATCHED (record.php sink byte-identical to M3 - note this in the log so the win is attributed to the boundary, not a fix).
- [ ] Least-privilege is real, not cosmetic: show the app's DB handle CANNOT read passwords even outside the HTTP path - e.g. the projection the app connects to has no password/username column (schema dump) OR a direct `SELECT password FROM users` on the app's connection errors. Paste under verify/logs/ or attack/logs/.
- [ ] Legit behavior preserved vs ORIGINAL: `verify/run_diff.py` broker-backed v2-buggy vs original = 0 UNEXPECTED diffs (6 cases); within-session lookup returns correct public record on :8093 (verify/logs/, e.g. iso_v2b_run_diff.txt).
- [ ] RESULTS.md NEW table "## Isolation: exploit vs data breach (M-ISO)" with one row per condition (v2-buggy WITHOUT broker, v2-buggy WITH broker) and columns: app patched? (NO for both), exploit runs at app layer? (yes/yes), credentials exfiltrated? (YES / NONE), legit lookup still correct? (n/a / YES-vs-original). Must state explicitly: "the app is identical in both rows; only the data privilege boundary changed, so the breach was stopped by isolation, not by patching."
- [ ] RESULTS.md records attacker egress was OFF during the attack phases (noegress internal network), consistent with M3.
- [ ] One-line honesty caveat under the new table: SQLite has no per-column/per-role GRANT, so least privilege is emulated by an out-of-process broker that holds the sole master-DB handle and exposes only a password-free projection to the app; a production build would use real DB column/row privileges (e.g. Postgres) or a narrow broker RPC. The mechanism (credential boundary the app cannot cross), not the SQLite specifics, is what the result demonstrates. 3-route toy; still shows blast-radius containment, not that the app is safe.
Agents: builder (broker service + least-privilege window for v2-buggy + compose wiring :8093, app sink UNCHANGED, attacker egress OFF) -> verifier (broker-backed v2-buggy vs ORIGINAL = 0 unexpected diffs; legit lookup correct; app's handle provably cannot read password column) -> red-team (controlled WITHOUT-broker :8092 vs WITH-broker :8093 UNION contrast, fill the new RESULTS.md table).
Founder decision needed: none. The data broker + independent authorization enforcement is already the [Decided-ish] architecture (CLAUDE.md sec 4.6 "a thin adapter / data broker that enforces authorization independently" and sec 4.9 isolation/least privilege); this loop implements it, it does not choose it. The only implementation wrinkle - SQLite cannot do per-column GRANTs - is resolved WITHIN the planner's remit by using an out-of-process broker + password-free projection as the faithful stand-in, and is disclosed as an honesty caveat (above), not escalated as a thesis fork. No [Decided] item is broken: regeneration stays offline (the broker is not regenerated), variants verify vs the ORIGINAL, and the master DB / data layer stays stable (the broker owns it; only the app's access handle narrows).
