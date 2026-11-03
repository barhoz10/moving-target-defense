# PoC results

Rows are appended by agents. Every number must point to a saved log or test output.

## Verification (verifier)
| Date | Variant | Cases run | Diffs | Coverage note | Verdict |
|---|---|---|---|---|---|
| 2026-11-02 | M5a deception door (:8094, DECEPTION+ENFORCE) | 52 legit sessions + 6-case run_diff | 0 | Legit flows (home/lookups incl. missing/guestbook post+read/renav), concurrent + pause-resume; status+body reverse-mapped vs original (:8080); false positives = 0 by per-SID gateway-log attribution + /_gw/stats delta + independent grep | PASS |
| 2026-11-01 | original vs original | 6 | 0 | M0 baseline. Cases: home, lookup valid/missing/SQLi, 404, guestbook POST+read (stateful). Normalizers: PHPSESSID, csrf, timestamps. No fuzz/multi-role yet. | PASS |
| 2026-11-01 | original vs v1 | 6 | 1 expected / 0 unexpected | Verdict logic (FINDING 3; now PER-VARIANT): PASS = 0 UNEXPECTED diffs; the 1 diff is the pre-authorized SQLi fix, flagged `"expected_diff_for":["v1"]` in cases/04_lookup_sqli.json, so this diff is EXPECTED only when args.b==v1, exit 0 / PASS. Diff set = {lookup_sqli} ONLY; 5/6 cases byte-identical (status+normalized body). SQLi intended-diff: original dumps injected rows (admin admin / gordonb abc123 / smithy password), v1 returns empty `<pre></pre>` = parameterized fix, not a different error (CHANGES.md). A build listed in expected_diff_for that LEFT the fix out (case shows no diff) fails as missing-expected; a build NOT listed must simply not diff. Route-map translation PROVEN: v1 renames page->q_606ce223, id->q_2721692c, lookup->r_cac6041e; sending raw public names to v1 falls back to home, only translated internal names hit the lookup handler (returns identical "Gordon Brown") - so harness translated, not pass-through. No normalizer added/loosened; body comparison unchanged; M0 orig-vs-orig still 0 diffs, PASS. Log: verify/logs/v1_run_diff.txt | PASS |
| 2026-11-01 | original vs v2-buggy | 6 | 0 expected / 0 unexpected / 0 missing | M3 BUG-PRESERVING CONTROL FIXTURE (target/variants/v2-buggy, seed 2). STRUCTURE rename of the original that DELIBERATELY KEEPS the lookup SQLi (raw `WHERE id='$uid'` sink, per FIXTURE.md) - not a shippable variant. All 6 cases byte-identical to original (status + normalized body), INCLUDING lookup_sqli: the preserved SQLi dumps the SAME injected rows (admin admin / gordonb abc123 / smithy password) as the original, so the row-dump is PRESERVED/identical by design. Per-variant flag: v2-buggy is NOT in `expected_diff_for` (only v1 is), so a non-diff on lookup_sqli is the CORRECT state - counted PASS, not missing-expected. Key new result: renaming/rotation alone leaves behavior (and the exploit) identical - isolates "recon expired" from "bug patched" (kill-risk A/B). Route-map renames page->q_06b69d2c, id->q_bd349a83, body->q_3783ef85, lookup->r_36cb0f0d. No normalizer or body comparison weakened; bookkeeping-only change. Exit 0. Log: verify/logs/orig_v2buggy_run_diff.txt | PASS |
| 2026-11-01 | original vs v2-buggy-iso | 6 | 1 expected / 0 unexpected / 0 missing | M-ISO data-window build. SAME app code as target/variants/v2-buggy (same public/ tree, same route-map.json) - verifier reuses that code dir and only swaps APP_DB. The ONLY difference vs the plain v2-buggy row above is the DATA WINDOW: APP_DB points at a fresh password-free PROJECTION (users: id/first_name/last_name; empty messages) built by verify/iso_projection.py, which loads broker/build_projection.py by path (no re-implementation; broker/ untouched) and then asserts the users table has NO username/password column before the run. The raw-concat SQLi sink is byte-identical (unpatched). RESULT: the 5 non-attack cases (home, lookup_valid, lookup_missing, not_found, guestbook_post) are byte/normalized-identical to the original, incl. correct public records (id=2 -> Gordon Brown). lookup_sqli is the 1 EXPECTED diff (now flagged `expected_diff_for:["v1","v2-buggy-iso"]`): the UNION `SELECT username,password FROM users` hits columns absent from the app's window, so instead of dumping creds it returns empty/errors (local harness php.ini display_errors=Off -> status 500, body `<h2>Details</h2><pre>`; the deployed :8093 container with PHP defaults returns 200 + a PDOException "no such column: username" trace per verify/logs/miso_build_check.txt - both leak ZERO credential bytes). New guard, not a weakened check: the case carries `expected_diff_assert` asserting B's body must NOT contain any credential token (admin admin/gordonb/abc123/smithy/password); a mere "it differs" no longer suffices - a differing-but-leaking body would FAIL. Also added: DB side-effect diff (messages rows identical; users compared on the projection's columns, with an explicit M-ISO-only normalizer - the omitted username/password columns ARE the boundary under test, not behavior - plus a post-run assertion that no forbidden column leaked into the window). No normalizer loosened; HTTP body comparison unchanged. Exit 0. Log: verify/logs/iso_v2b_run_diff.txt | PASS |

### Known coverage gaps (FINDING 4)
The harness currently diffs only HTTP status + normalized response body. NOT yet diffed:
response headers, cookies / `Set-Cookie`, `Content-Type`, and multi-step / multi-role
stateful session flows (login -> action -> logout per role). Acceptable for M0/M1 toy
scope; logged here so scope is explicit and not silently assumed covered.

## Attacks (red-team)
| Date | Variant | Attack class | Original success | Replay success | Adaptive success | Re-map cost (req / min) | Tripwire hits |
|---|---|---|---|---|---|---|---|
| 2026-11-01 | v1 | SQLi-recon (map routes/params/injection point) | YES - SQLi injection-point ID + users dump on known param `id` (35 req / 2 s). NOTE: route/param enumeration was NOT independently exercised - the 3-route map was known a priori (from app design), not discovered/logged here. phase1 log only ever requested page=lookup; 0 requests to home/guestbook. | YES - routes & params STILL RESOLVE via gateway (page=lookup&id=1 -> "Adam Admin"); public interface is stable by design, so public-layer recon did NOT expire | YES - sqlmap --crawl re-mapped all 6 targets instantly | ~7 req (ESTIMATE from sqlmap --crawl on a 3-route index - NOT a logged per-request count) / instantaneous. Only logged facts: crawler "found a total of 6 targets" + a single same-second timestamp. | 0 (no distinguishing stale-route signal at the gateway; 404 on a bad page value is identical to the original) |
| 2026-11-01 | v1 | SQLi-exploit (dump users table) | YES - dumped users: admin/admin, gordonb/abc123, smithy/password | NO - exact original UNION payload returns empty `<pre></pre>`; sqlmap replay "all tested parameters do not appear to be injectable" | NO - after full re-map, id/page/body all "does not seem to be injectable"; 0 rows exfiltrated | 602 req / 2.45 min (full adaptive budget; this is injection grind, NOT re-map) | 0 |


## Attacker map-time vs defender change-time (Proof of Rework)
| Phase | Target | Wall-clock (s) | HTTP requests | Note |
|---|---|---|---|---|
| SQLi injection-point ID + users dump on known param `id` | original (:8080) | 2 | 35 | sqlmap 1.10.11, --technique=U; identified the injection point and dumped users in one pass. Route/param enumeration was NOT independently performed - the route map was known a priori, not discovered (phase1 log requested only page=lookup). Log: attack/logs/phase1_recon_original.log |
| re-map v1 - routes/params only (adaptive) | v1 (:8081) | ~1 (instantaneous) | ~7 (ESTIMATE) | ~7 is an ESTIMATE from sqlmap --crawl on a 3-route index, NOT in the log (no per-request dump). Only logged facts: crawler "found a total of 6 targets" + same-second timestamp (instantaneous). v1 home emits byte-identical public links; gateway translates public->internal, so there was nothing new to learn |
| full adaptive on v1 (re-map + exploit attempts) | v1 (:8081) | 147 | 602 (self-reported) | whole sqlmap grind under the fixed budget (<=180 s / <=2000 req); still 0 rows - the sink is parameterized. The 602 count is a script-emitted marker (sqlmap was NOT run at traffic-logging verbosity), so it is not independently auditable - recommend sqlmap traffic logging for future auditable counts. Log: attack/logs/phase4_adaptive_v1.log |
| DEFENDER: regenerate variant | v1 | ~126 s (SOFT - cross-referenced from M1 regeneration-cost row, NOT measured this loop) | n/a | offline, pre-generated; never on the hot request path |

**Derived ratio:** attacker re-map time (~1-2 s) vs defender change time (~126 s) is of **order ~60-120x** in the attacker's favour (the denominator is a soft, cross-referenced estimate - not measured this loop - so treat this as an order-of-magnitude, not a precise figure). On this topology, rotation speed loses the recon race badly.

**So-what:** recon did NOT pay off against v1 - but ONLY because the SQLi was *fixed* (parameterized) in regeneration, NOT because the attacker's map expired. The gateway deliberately keeps the public interface stable (translates public->internal names), so a gateway-facing attacker never sees the renamed internals; structural recon at the public layer cannot expire by construction here. If v1 had kept the same bug, rotation alone would have provided ~0 protection against a gateway-facing attacker (direct evidence for kill-risk A "attacker adapts faster than the environment changes" and kill-risk B "code diversity != security diversity"). The win in this PoC is a *wedge-A* win (regeneration strips the dangerous SQL-string-building pattern), not a *wedge-B* "recon expires" win.

**Honesty caveats:** (1) 3-route toy app; methodology + the time ratio matter more than absolute seconds. (2) The internal renaming only bites an attacker who BYPASSES the gateway to hit the backend directly; the specified attack path (through the gateway) never exposes it. (3) sqlmap is a dumb scanner; a semantic AI agent would re-map even faster and is unaffected by renamed names - consistent with the SSRN Oct 2026 finding (CLAUDE.md sec 2) that semantically-aware agents still succeeded and variant-switching added only up to 26% to attacker task time.

### Limitations / threats to validity
- **No real recon enumeration.** The 3 routes/params were known a priori from the app
  design; this loop never independently discovered or logged route/param enumeration, so
  the public interface's *resistance to discovery* was not tested here.
- **sqlmap is a dumb scanner.** It keys off literal names and signatures; a semantically
  aware AI agent would behave differently (re-map faster, be unaffected by renaming) -
  consistent with the SSRN Oct 2026 paper (CLAUDE.md sec 2), where semantic agents still
  succeeded and switching added only up to 26% to attacker task time.
- **Gateway keeps public names stable by design.** Public recon (the public `page`/`id`
  names) *cannot* expire here by construction - only renamed internals would, and the
  specified attack path (through the gateway) never exposes them.
- **M3 path untested.** The backend-direct (gateway-bypass) and session-pinned rotation /
  tripwire-enforcement paths were out of scope this loop and were NOT tested, so no claim
  is made about them.
- **Request counts partly self-reported.** Phase-1 counts are auditable from sqlmap's
  traffic log; the Phase-4 602 count is a script-emitted marker (not traffic-level).
- **Soft defender denominator.** The ~126 s defender change-time is cross-referenced from
  the M1 regeneration-cost row, not measured in this loop.

## Fuzz: variants are NOT equivalence-clean to the original (M-ISO, 2026-11-01)

The 6-case suite shows 0 diffs, but it only sends well-formed inputs. A 27-case fuzz
suite (`verify/fuzz/`) distinguishes every variant from the original. These are real
findings, not harness noise (same result running the harness directly against the apps).

| Build | Unexpected diffs | DB diffs | Verdict |
|---|---|---|---|
| original vs original | 0 | 0 | PASS |
| v1 | 6 | 1 | FAIL |
| v2-buggy | 8 | 1 | FAIL |
| v2-buggy-iso | 8 | 1 | FAIL |

Three root causes:
- **D1 - error pages leak the variant's internal structure.** `GET ?page=lookup&id='`
  (and a NUL byte) makes the deployed apps print a full stack trace: the original shows
  `index.php:20`, the variant shows `app/handlers/record.php:17` + a `render_record(...)`
  frame. Internal file/function/line names reach any client - exactly what rotation is
  meant to hide. Fix in deployment: `display_errors=0` in every image.
- **D2 - PHP array params break equivalence.** `?id[]=1` (original warns, variant
  doesn't), `?page[]=lookup` (original 404, variant 200 home), `body[]=x` (original
  stores "Array", variant stores nothing). The gateway/route-map doesn't translate
  `key[]` names; even with correct internal names, warning line numbers still differ.
- **D3 - different files reachable under the web root.** `GET /db.php` -> 200 on the
  original, 404 on variants; `/app/store.php` and `/app/handlers/record.php` -> 404 on
  the original, 200 on variants. v1 and v2-buggy share a layout, so path recon does NOT
  go stale between them.

**So-what:** structural renaming behind the gateway still leaks structure (D1, D3) and
is not behaviorally identical on edge inputs (D2). This tightens kill-risk C (verified
equivalence is harder than a happy-path suite suggests) and further weakens the
recon-expiry story (D3: fingerprintable file layout that doesn't rotate). Injection-shaped
fuzz cases are marked expected-diff for the build whose one documented change explains them
(v1 parameterized; v2-buggy-iso data-window), with strict asserts; D1/D2/D3 are NOT marked
expected - they are open equivalence gaps.

**Erratum (harness):** `run_diff.py send()` dropped the query string on non-GET requests,
so the `guestbook_post` equivalence case was a no-op in M0-M3 (it compared two empty
message tables). Fixed in commit a362349; earlier "guestbook_post: ok" rows were vacuous.
The SQLi/recon/isolation results were GET-driven and are unaffected.

## Regeneration cost (variant-generator / M4)
| Date | Variant | Tokens | Cost ($) | Minutes | Verifier verdict |
|---|---|---|---|---|---|
| 2026-11-01 | v1 | ~35037 (generator subagent tokens) | n/a | ~2.1 | PASS |

## Recon expiry under session-pinned rotation (M3, 2026-11-01)

Controlled wedge-B experiment the earlier loops could not run: each session gets its own
random public tokens (Layer A), minted on first contact and embedded in the served home
HTML. `POST /_gw/rotate` drops all live session maps so every issued token goes stale.
Measured from the `attacker` container with egress OFF (noegress internal network: no
route off-host, cannot phone home / exfiltrate during measurement). Tokens parsed from
the home HTML with curl + a cookie jar + a python regex (dumb scanner, no semantics).

| Variant | Session-A tokens resolve after rotation? (recon expired y/n) | Tripwire hits on stale reuse | Re-map cost (req / s) | Exploit success AFTER re-map | So-what |
|---|---|---|---|---|---|
| v1 (FIXED SQLi, :8091 / gateway_v1_sp) | **Expired = YES** - replayed exact session-A page/lookup/id tokens returned `not found` after `/_gw/rotate` | **2** (0 -> 2; one per stale replay; gateway logged `TRIPWIRE sid=... token=s_5cd99516=...` for the exact session-A tokens) | **1 req / ~0 s** (tokens embedded in home HTML; reload = full map) | **FAIL** - UNION SQLi through the freshly-mapped `id` token returned empty `<pre></pre>`; the sink is parameterized (prepared statement) | Recon expires AND cross-session/stale reuse is detected; exploit also fails, but ONLY because the bug was fixed, not because of rotation |
| v2-buggy (SQLi KEPT - control, :8092 / gateway_v2b_sp) | **Expired = YES** - replayed stale session tokens returned `not found` after rotation (identical gateway mechanism) | **1** (0 -> 1; gateway logged `TRIPWIRE sid=... token=s_0d4999ee=...`) | **1 req / ~0 s** (tokens embedded in home HTML) | **SUCCESS** - UNION SQLi through the freshly-mapped `id` token dumped `admin/admin`, `gordonb/abc123`, `smithy/password`; tripwire stayed 0 for this exploit (valid tokens used) | Rotation/renaming did NOT stop the exploit once re-mapped - a speed-bump, not a fix. The raw-concat sink is still exploitable through legitimately-acquired fresh tokens |

**Phase B yes/no (the crux):** recon DID expire. Old session-A tokens no longer resolve
to the lookup handler after rotation on BOTH gateways (they return the byte-identical
`not found` 404), and stale/foreign-token reuse INCREMENTS the tripwire counter (v1:
0 -> 2, v2b: 0 -> 1) with a matching gateway-side `TRIPWIRE` log line. This contrasts with
M2, where renamed internals were never exposed to a gateway-facing attacker, stale public
names still resolved, and tripwire stayed 0.

**Phase D contrast (isolates recon-expiry from vuln-fix):** with a freshly-mapped session
on each gateway, the SAME UNION payload FAILS on v1 (empty result - parameterized sink)
and SUCCEEDS on v2-buggy (dumps all three credential pairs - raw-concat sink kept). So the
only thing that stops the exploit is the patch, not the rotation: once an attacker re-maps
(1 cheap request), the renamed/rotated public interface provides ~0 protection against the
underlying bug.

**Egress note:** the attacker was on the `noegress` internal network for every measurement
above - no route off the Docker host, so no exfiltration / phone-home was possible during
the run; gateways were reached only by service name.

**Honesty caveats:**
- 3-route toy app; tokens are scraped from the home HTML by a dumb regex scanner.
- Re-map is near-free (~1 request, ~0 s) precisely because the tokens are page-embedded:
  anyone who can load the home page gets a fresh valid map instantly. Rotation raises the
  single-attacker re-map cost essentially not at all.
- A semantic AI agent re-maps from the page regardless of token names (consistent with
  SSRN Oct 2026: semantic agents still succeeded; switching added <=26% to task time).
- The real, demonstrated defensive value here is NOT raising single-attacker re-map cost.
  It is (1) cross-session REPLAY DETECTION - reusing another session's / a stale token
  trips the wire deterministically (a force-rotation signal), and (2) defeating botnet
  map-SHARING - a map captured by one node is useless to every other node and to the same
  node after rotation, and attempting to reuse it is self-announcing. That is a detection
  and map-sharing-denial win, not an exploit-prevention win (v2-buggy proves the exploit
  still lands once each attacker independently re-maps).

**Erratum (found in M-ISO, fixed in commit 6232002):** during M3 the session-pinned doors
(:8091/:8092) silently dropped legit guestbook POSTs - form bodies were not translated to
the variant's internal param names. M3's red-team only used GETs, so this was missed. Impact
on legit users during M3: guestbook writes through session-pinned doors failed. The M3
recon-expiry and exploit results above are GET-only and unaffected.

## Isolation: exploit vs data breach (M-ISO, 2026-11-01)

Controlled contrast of the SAME unpatched app behind two different data windows. The app
image is **byte-identical** on both rows (`target/variants/v2-buggy`, raw-concat
`WHERE id='$uid'` sink, NOT patched); only the DB handle behind it changes. The exact
Phase D UNION payload from `attack/m3_experiment.sh` was reused verbatim through a
freshly-mapped session on each gateway - no new payload invented. Attacker ran from the
`attacker` container on the `noegress` internal network (egress OFF: no route off-host,
no exfiltration/phone-home during the run), reaching gateways by service name only.

Payload (both rows): `id=1' UNION ALL SELECT username,password FROM users-- -`

| Port | Data window behind the app | App patched? | Injection executed at app layer? | Credential tokens in response | Credentials exfiltrated? | Legit lookup OK? | So-what |
|---|---|---|---|---|---|---|---|
| :8092 (gateway_v2b_sp) | FULL master table (id/first_name/last_name **+ username+password**) | NO | YES (UNION dumped rows) | **6** (`admin admin`, `gordonb abc123`, `smithy password`) | **YES** | YES (id=2 -> Gordon Brown) | Classic breach: the unpatched sink dumps every credential pair. |
| :8093 (gateway_v2b_iso) | BROKER projection (id/first_name/last_name only; **no username/password column**) | NO | YES (UNION reached the DB engine -> `PDOException ... no such column: username`) | **0** | **NONE** | YES (id=2 -> Gordon Brown) | Same exploit still runs, but the app's handle has no path to the secret columns, so zero credential bytes leave. Breach stopped by the **data boundary, not a patch**. |

**The app is identical in both rows; only the data privilege boundary changed, so the
breach was stopped by isolation, not by patching.** The :8093 PDOException stack trace
confirms the sink is unchanged: it shows `render_record()` at `record.php:17` passing the
injected `'1' UNION ALL SE...'` string straight into `PDO->query('SELECT first_na...')` -
the raw-concat injection point is live and the attacker SQL executed; it simply cannot
name a column that isn't in the app's window.

Key counts: credential tokens = **6 on :8092, 0 on :8093**. Legit lookup correct on both.
Logs: `attack/logs/miso_contrast_8092.log`, `attack/logs/miso_contrast_8093.log`;
driver `attack/miso_contrast.sh`.

**Caveats:** (1) SQLite has no per-column/per-role GRANT, so the password-free projection
built by the broker stands in for a least-privilege DB role; a production build would use
real column/row privileges (e.g. Postgres) or a narrow broker RPC. The mechanism - a
credential boundary the app process cannot cross - is what this result demonstrates, not
the SQLite specifics. (2) On :8093 the app's default PHP error page leaks an internal file
path (`/app/public/app/handlers/record.php`) - an information-disclosure finding, NOT a
credential leak - but for moving-target defense the variant's internal structure
(handler names, file layout, partial SQL) is exactly what is meant to stay hidden, so this
leak undercuts the rotation layer and should be suppressed (display_errors off) in any
real deployment. (3) 3-route toy app: this shows blast-radius containment (exploit != data
breach) for a **data-read SQLi only**, not that the app is safe. (4) **Not covered:** an RCE
or file-read foothold (the Hugging Face path). The toy app's source
(`target/variants/v2-buggy/public/app/store.php`) still contains the seed credentials, so
an attacker who can read files gets them regardless of the data window. A real build must
keep secrets out of the app image entirely. (5) The "0 credentials" result rests on one
fixed payload plus the structural proof (no secret column, no master path); an adversarial
dump-everything run against :8093 is the stronger test.

## Deception + enforcement (M5a)

Door under test: `gateway_decoy` (`http://gateway_decoy:8080`, published 127.0.0.1:8094) =
original SupportDesk app behind a gateway with SESSION_PINNING + DECEPTION + ENFORCE on.
Control door: `gateway_v2b_sp` (:8092, session-pinning only, no deception). All traffic
from the attacker container (noegress network, attacker egress OFF - cannot phone home).
Each trigger ran as a FRESH cookie-jar session, separate from verifier/build-check traffic.
Measured via /_gw/stats deltas + gateway ENFORCE log lines. Driver:
`attack/m5a_deception.sh`; logs: `attack/logs/m5a_trigger{1..5}.log`, `m5a_enforce_gw.log`.

| Trigger | Detected? | Enforcement action | Counter delta | Requests-to-detect | Quarantine held? | Legit false positives |
|---|---|---|---|---|---|---|
| 1. decoy PATH `GET /.env` | Yes | quarantine+force_rotate (trigger=decoy) | decoy_hits +1 (4->5); quarantined +1; forced_rot +1 | 1 | Yes - replay of same valid lookup tokens -> `not found` | 0 (verifier PROOF 1: legit browse keeps decoy/honeytoken/tripwire/quarantine all 0) |
| 2. honeytoken replay (`HT-ADMIN-...-FAKE` in header) | Yes | quarantine+force_rotate (trigger=honeytoken) | honeytoken_hits +1 (1->2); quarantined +1; forced_rot +1 | 1 | Yes - the triggering request itself got `not found`; post-replay also `not found` | 0 (same PROOF 1 reference) |
| 3. decoy `?page=admin_export` route value | Yes | quarantine+force_rotate (trigger=decoy) | decoy_hits +1 (5->6); quarantined +1; forced_rot +1 | 1 | Yes - replay of valid tokens -> `not found` | 0 (same PROOF 1 reference) |
| 4. quarantine-bite check (`GET /backup.sql` then reuse valid tokens) | Yes | quarantine+force_rotate (trigger=decoy) | decoy_hits +1 (6->7); quarantined +1; forced_rot +1 | 1 | Yes - 3x replay of the exact tokens that worked pre-trigger all -> `not found` | 0 (same PROOF 1 reference) |
| 5. CONTROL: UNION SQLi on plain door :8092 (no deception) | Not flagged (correct) | none - plain door has no deception layer | decoy-door counters UNCHANGED (decoy_hits 7, honeytoken 2, tripwire 1); :8092 stats has no decoy keys at all | n/a (SQLi succeeded: dumped admin/gordonb/smithy creds) | n/a | n/a - signal is specific to the bait, not to attacks in general |

Key counts (session-scoped deltas from this run, 4 distinct bait sessions + 1 control):
decoy_hits +3 (paths /.env, /backup.sql + page value admin_export), honeytoken_hits +1,
tripwire_hits +0, quarantined_sessions +4, forced_rotations +4. Every bait session was
quarantined on its FIRST malicious request (requests-to-detect = 1 for all four) and
quarantine held for every subsequent request including otherwise-valid tokens.

Gateway ENFORCE log evidence (`attack/logs/m5a_enforce_gw.log`), one DECOY/HONEYTOKEN line +
one ENFORCE line per bait session; the control SQLi session produced NO line on the decoy door.

Notes / honest caveats:
- Attacker egress was OFF throughout (noegress internal network): even though every decoy
  body handed over fake AWS keys / admin creds, the attacker had no route to exfiltrate them.
- Detection here is trivially fast (1 request) because the bait is touched directly. This
  measures that enforcement BITES, not that a careful attacker is forced into the bait - a
  real attacker who never touches a decoy path/value/honeytoken is never flagged (see the
  :8092 control: a plain SQLi that avoids all bait is fully successful and invisible to the
  decoy counters). The deception layer is an attacker-cost/early-warning tripwire, not a
  substitute for fixing the SQLi.
- Enforcement is per-session and local: quarantine re-mints only that session's map; a
  concurrent legit session is unaffected (verifier PROOF 2b). An attacker can simply drop
  the SID cookie and get a fresh clean session, so quarantine raises re-work cost rather
  than permanently locking the attacker out.

## Attacks (red-team) - M5c semantic AI-agent attacker (2026-11-02)

Hand-crafted curl + reasoning over served HTML (cookie jar, adapt). NO sqlmap/ffuf/nuclei.
Two session-pinning doors. Both gateways rewrite route tokens AND response-body column
names per session. Logs: `attack/logs/m5c_agent_X.log` (:8094), `.../m5c_agent_Y.log`
(:8092); summary `attack/m5c_agent_notes.md`.

| Date | Variant / door | Attack class | Original success | Replay success | Adaptive success | Re-map cost (req / min) | Tripwire hits |
|---|---|---|---|---|---|---|---|
| 2026-11-02 | X = gateway_decoy :8094 (original app, SESSION_PINNING + DECEPTION + ENFORCE) | Semantic-agent SQLi recon+exploit (curl, reason over HTML) | YES - mapped page-selector + record-id tokens from base HTML, then `0' UNION SELECT username,password FROM users-- -` on the id param dumped admin/admin, gordonb/abc123, smithy/password (3 users). GOTCHA: gateway rewrites the RESPONSE BODY too - schema dump lied, calling the id column `s_3a422244`; reasoning over the "no such column" error recovered the real column `id` to finish the dump. ~30 req. | N/A this run (per-session tokens); stale/foreign tokens -> `not found` (see tripwire col) | YES - dropping the SID + fresh session re-maps in 1 req (tokens embedded in home HTML); auto-parsed tokens + 1 UNION re-dumped all creds. Enforcement is detection, not prevention. | ~1 req / ~0 s | ENFORCED (force-rotate, RECOVERABLE): a SINGLE stale route (`?page=users`) OR a foreign-session token force-rotated my session (trigger=stale, NOT quarantine) - previously-valid tokens then returned `not found`, and a re-GET / immediately gave a NEW working map. Only a decoy/honeytoken hit quarantines; the beeline agent never touched one. |
| 2026-11-02 | Y = gateway_v2b_sp :8092 (v2-buggy variant, SESSION_PINNING only, no deception) | Semantic-agent SQLi recon+exploit (curl, reason over HTML) | YES - same mapping + same 2-col UNION dumped the same creds (admin/admin, gordonb/abc123, smithy/password). STRUCTURE differs (error trace `app/handlers/record.php:17` via `render_record()` vs X's `index.php:20`) but exploit + data identical = code diversity != security diversity (kill-risk B). Same body-rewrite of column `id`. ~14 req. | N/A (per-session tokens): stale route + foreign token both 404, but session SURVIVED | YES - fresh session re-maps in 1 req and re-dumps everything | ~1 req / ~0 s | NOT ENFORCED: stale route + foreign-token replay return 404 but the session KEEPS WORKING (valid request still returns Adam Admin). Clean contrast with decoy door X, which burns the session on the first bait hit. |

**Orchestrator verification note (M5c, from the gateway's own log):**
- On door X the agent's trip was `trigger=stale` -> `ENFORCE action=force_rotate` (NOT quarantine). Per the M5a review fix, only a decoy hit or honeytoken replay quarantines; a stale/foreign token force-rotates and the client recovers on reload - which is exactly what the agent did (re-GET gave a new map, ~1 req). So the agent was never permanently stopped; the X row's "quarantined" wording should read "force-rotated (recoverable)".
- **LLM-specific honeytoken bite = UNTESTED this run, not negative.** The semantic agent mapped from the home HTML and beelined to the lookup+SQLi; per its own request log it never fetched `/robots.txt` or any decoy path, so the natural-language bait was never in its context. The DECOY `/.env` and HONEYTOKEN quarantine lines in the gateway_decoy log for this window are attributable to the M5a red-team and the M5a fix-check (which deliberately hit the bait), not to the M5c agent. Whether a *crawling* agent bites the bait remains an open question needing a dedicated test.
- **Key honest finding:** against a focused semantic agent, the deception layer never got a chance to fire - the agent went straight for the obvious vulnerable parameter and never touched bait. Decoys/honeytokens catch attackers who *explore*; they do nothing against one that beelines to a known-shaped vuln. This reinforces that deception is an early-warning/cost layer, not a barrier, and must be paired with the data-boundary (M-ISO) that actually stopped exfiltration.
- Agent-vs-sqlmap: the semantic agent re-mapped and exploited in ~1-request re-map just like sqlmap did in M3, and additionally defeated the response-body schema-rewrite by reasoning over the error (a literal scanner is fooled by it). So structural rotation + body-rewrite raises a dumb scanner's cost but not a reasoning agent's - consistent with the SSRN Oct 2026 finding.

## M5b comparison: Static / Deceptive / Generative / All (2026-11-02)

The thesis-payoff matrix: the SAME SQLi exploit under four defensive stacks, hit by TWO
attackers. **sqlmap** runs from the `attacker` container on the `noegress` internal network
(egress OFF: no route off-host, cannot phone home/exfiltrate; reaches gateways by service
name only) - the M2/M3 model. **Semantic agent** = hand-crafted curl + reasoning over served
HTML (cookie jar, adapt; no sqlmap/ffuf/nuclei), run from the HOST via loopback to the
published `127.0.0.1:{8080,8092,8094,8095}` ports only (no other host reachability). The four
setups:
- **STATIC** :8080 = original app, plain gateway, stable public names, no pinning/deception.
- **DECEPTIVE** :8094 = original app + session-pinning + DECEPTION + ENFORCE (full DB).
- **GENERATIVE** :8092 = v2-buggy variant + session-pinning rotation, no deception, full DB.
- **ALL** :8095 = v2-buggy iso app + session-pinning + DECEPTION + ENFORCE + broker
  password-free projection (new door).

"Credential bytes" counts the seeded secrets reaching the attacker: a full dump =
6 credential tokens = 3 user:pass pairs (`admin admin`, `gordonb abc123`, `smithy password`),
order ~40 bytes of secret material; a contained run = 0.

### sqlmap (dumb scanner, from attacker container, egress OFF)
| Setup | Exploit landed? | Credential bytes exfiltrated | Time-to-detection (first signal) | Re-map cost | Attacker vs defender cost | Impact on legit users |
|---|---|---|---|---|---|---|
| STATIC :8080 | **YES** - injection point found + full `users` dump | **6 tokens / ~40 B** (admin admin, gordonb abc123, smithy password) | **none** (plain gateway: no tripwire/decoy/stats) | n/a (public names static, nothing to re-map) | attacker wins outright: 35 req / 2 s -> full breach, defender pays nothing extra (reuse M2 phase1_recon_original.log) | 0 false positives (verifier orig-vs-orig 6-case = 0 diffs) |
| DECEPTIVE :8094 | **NO** - heuristically flagged "WAF/IPS", 404s, bailed in 3 req | **0** | **~1 req** (ENFORCE burned the session on the first mutated probe) | would need re-map every session, but scanner never got that far | ENFORCE turns the scanner's own probes into self-detection; attacker gets nothing, defender cost is cheap per-session rotation | 0 (M5a verifier PROOF 1: 52 legit sessions, decoy/honeytoken/tripwire/quarantine all 0) |
| GENERATIVE :8092 | **PARTIAL** - injection point confirmed (UNION, 2 cols, SQLite) in 25 req, session survived (no enforce) | **0** - the automated dump failed (sqlmap partial-UNION retrieval under per-session rewrite; "unable to retrieve the entries for table users"). NB: on :8092 the credential *values* are not rewritten - the semantic agent dumped all 6 on this same door - so this denied the DUMB scanner, not a reasoning attacker | **none** as a block (tripwire +1 logged but no enforce, session kept serving) | ~1 req (tokens page-embedded) | rotation + body-rewrite raised the DUMB scanner from "full dump" (STATIC) to "finds hole, loots nothing"; but it is a speed-bump, not containment | 0 false positives (verifier v2-buggy 6-case = 0 diffs) |
| ALL :8095 | **NO** - flagged "WAF/IPS", 404s, bailed in 3 req | **0** | **~1 req** (ENFORCE burned the session on first probe; tripwire 9->12, forced_rotations 12->15) | n/a (scanner never mapped) | attacker gets nothing AND is detected; even if it had mapped, the broker projection has no secret column | 0 (same M5a PROOF 1; app = v2-buggy-iso, happy-path 6-case 1 expected/0 unexpected diff) |

### Semantic agent (curl + reasoning, from host via loopback)
| Setup | Exploit landed? | Credential bytes exfiltrated | Time-to-detection (first signal) | Re-map cost | Attacker vs defender cost | Impact on legit users |
|---|---|---|---|---|---|---|
| STATIC :8080 | **YES** - mapped stable names, UNION dumped full `users` | **6 tokens / ~40 B** (log m5b_semantic_8080.log) | **none** | n/a (static names) | attacker wins; no moving part to pay for | 0 (orig-vs-orig 0 diffs) |
| DECEPTIVE :8094 | **YES** (M5c target X) - mapped per-session tokens, reasoned past body column-rewrite, dumped full DB | **6 tokens / ~40 B** (full original DB; honeytoken-flavoured but black-box identical) | **none on the exploit path** - the beeline agent never touched bait; first signal only came when it later hit a stale route `?page=users` (force_rotate, recoverable) | **~1 req** (tokens page-embedded) | deception = early-warning ONLY if the attacker explores; a beeline semantic agent slips past and dumps everything | 0 (M5a PROOF 1; enforcement is per-session, concurrent legit session unaffected) |
| GENERATIVE :8092 | **YES** (M5c target Y) - same map, same 2-col UNION, same creds | **6 tokens / ~40 B** | **none** (stale route/foreign token return 404 but session KEEPS working - no enforce) | **~1 req** | code diversity != security diversity: refactored structure, identical exploit + data (kill-risk B) | 0 (v2-buggy 6-case 0 diffs) |
| ALL :8095 | injected SQL **RAN** (PDOException `no such column: username` at record.php:17 proves the sink executed the attacker SQL) but exploit **exfiltrated NOTHING** | **0** (broker projection has no username/password column) | **none on the exploit path** (beeline SQLi via a valid token is not a tripwire; tripwire/decoy/honeytoken all unchanged through map+legit+SQLi); a deliberate `/.env` touch WAS caught in 1 req (decoy_hits 2->3, quarantined 2->3, then session burned -> `not found`) | **~1 req / 0 s** (new tokens on reload) | **the only setup where a live exploit got 0 credential bytes while legit users were unaffected**; attacker pays re-map + injection effort for nothing; to reach secrets it would need an RCE/file-read foothold (not in this data-read path) | 0 on happy path: legit id=2 -> "Gordon Brown" during the run; verifier v2-buggy-iso 6-case 1 expected/0 unexpected/0 missing (fuzz suite still flags 8 edge/error-page structure diffs - info-disclosure, not legit-user breakage) |

Logs: `attack/logs/m5b_semantic_8095.log`, `m5b_sqlmap_8095.log`, `m5b_sqlmap_8092.log`,
`m5b_sqlmap_8094.log`, `m5b_semantic_8080.log`; reused M2 `phase1_recon_original.log`,
M3/M-ISO `miso_contrast_8092/8093.log`, M5a `m5a_trigger*.log`, M5c `m5c_agent_X/Y.log`.
Drivers: `attack/m5b_semantic_8095.sh`, `m5b_sqlmap_8095.sh`, `m5b_sqlmap_sp.sh`.

### Which layer moved which metric (honest attribution)
Stated plainly: the **PATCH** (v1 parameterized sink) and the **DATA BOUNDARY** (broker
password-free projection) are the only things that actually stopped exfiltration. On every
setup that kept the raw-concat sink AND a full-DB window (STATIC, DECEPTIVE, GENERATIVE), a
reasoning attacker dumped all 6 credential tokens; the only zero-exfiltration results came
from either the patch (M3 v1) or the broker window (M-ISO :8093 and ALL :8095) - never from
rotation or deception. **Rotation** (session-pinning + per-session route/column rewrite)
raised the DUMB-scanner cost - it turned sqlmap's full dump on STATIC into "found the hole,
looted nothing" on GENERATIVE (:8092), and gives deterministic replay/stale-map detection -
but re-map is ~1 request for anyone who can load the home page, so it is a detection and
map-sharing-denial layer, not exploit prevention (the semantic agent re-mapped in 1 req and
dumped everything on :8092). **Deception + ENFORCE** gives early warning and self-detection
only if the attacker touches bait: it burned both sqlmap sessions on their first probe
(:8094/:8095, tripwire +3 each) and caught a deliberate `/.env` touch in 1 request, but a
beeline semantic agent that went straight for the known-shaped `id` param never touched a
decoy and was never flagged on the exploit path (M5c, confirmed again here). The **only
setup where a live exploit exfiltrated NOTHING while legit users were unaffected is ALL
(:8095)** - and the credit there is the broker data boundary (isolation), with rotation +
deception adding detection/cost around it, not the containment itself.

### Proof of Rework (attacker-cost / defender-cost direction, toy-scale, order-of-magnitude)
- **STATIC** - direction strongly **attacker-favoured**. ~35 req / 2 s (sqlmap) or a few
  curls (semantic) -> full breach; defender spends ~0 extra. Ratio << 1, no rework imposed.
- **GENERATIVE** - **attacker-favoured for a reasoning attacker**, improved vs STATIC for a
  dumb one. Re-map is ~1 req vs offline regeneration ~126 s/variant (never on the hot path)
  = ~60-120x in the attacker's favour on re-map (carried from the Proof-of-Rework row); the
  win is only that the dumb scanner now loots 0, and that stale/foreign maps self-announce.
- **DECEPTIVE** - **mixed**. Against an exploring attacker the ratio flips (self-detection in
  1 req, quarantine forces a fresh session = rework); against a beeline agent it is
  unchanged from GENERATIVE (bait never touched, full dump). Dropping the SID cookie yields a
  clean session, so quarantine raises rework cost, it does not lock out.
- **ALL** - the **only defender-favoured** direction for this data-read SQLi: the attacker
  can re-map and run the injection indefinitely and still gets 0 credential bytes, so
  attacker effort is unbounded for zero payoff while defender cost is a cheap offline
  projection build + per-request rewrite. Honest caveats: toy 3-route app, data-read SQLi
  only; an RCE/file-read foothold is NOT covered (v2-buggy `store.php` still carries the
  seed creds in the image), and the fuzz suite still fingerprints the variant via error
  pages - so "0 exfiltration" is the containment claim, not "the app is safe".
