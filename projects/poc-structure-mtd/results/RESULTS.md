# PoC results

Rows are appended by agents. Every number must point to a saved log or test output.

## Verification (verifier)
| Date | Variant | Cases run | Diffs | Coverage note | Verdict |
|---|---|---|---|---|---|
| 2026-11-01 | original vs original | 6 | 0 | M0 baseline. Cases: home, lookup valid/missing/SQLi, 404, guestbook POST+read (stateful). Normalizers: PHPSESSID, csrf, timestamps. No fuzz/multi-role yet. | PASS |
| 2026-11-01 | original vs v1 | 6 | 1 expected / 0 unexpected | Verdict logic (FINDING 3): PASS = 0 UNEXPECTED diffs; the 1 diff is the pre-authorized SQLi fix, flagged `expected_diff` in cases/04_lookup_sqli.json, so exit 0 / PASS. Diff set = {lookup_sqli} ONLY; 5/6 cases byte-identical (status+normalized body). SQLi intended-diff: original dumps injected rows (admin admin / gordonb abc123 / smithy password), v1 returns empty `<pre></pre>` = parameterized fix, not a different error (CHANGES.md). A variant that LEFT the SQLi in (expected-diff case shows no diff) fails on a variant comparison; harmless on the orig-vs-orig identity baseline. Route-map translation PROVEN: v1 renames page->q_606ce223, id->q_2721692c, lookup->r_cac6041e; sending raw public names to v1 falls back to home, only translated internal names hit the lookup handler (returns identical "Gordon Brown") - so harness translated, not pass-through. No normalizer added/loosened; body comparison unchanged; M0 orig-vs-orig still 0 diffs, PASS. Log: verify/logs/v1_run_diff.txt | PASS |

### Known coverage gaps (FINDING 4)
The harness currently diffs only HTTP status + normalized response body. NOT yet diffed:
response headers, cookies / `Set-Cookie`, `Content-Type`, and multi-step / multi-role
stateful session flows (login -> action -> logout per role). Acceptable for M0/M1 toy
scope; logged here so scope is explicit and not silently assumed covered.

## Attacks (red-team)
| Date | Variant | Attack class | Original success | Replay success | Adaptive success | Re-map cost (req / min) | Tripwire hits |
|---|---|---|---|---|---|---|---|

## Regeneration cost (variant-generator / M4)
| Date | Variant | Tokens | Cost ($) | Minutes | Verifier verdict |
|---|---|---|---|---|---|
| 2026-11-01 | v1 | ~35037 (generator subagent tokens) | n/a | ~2.1 | PASS |
