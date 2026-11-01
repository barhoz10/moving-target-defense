# PoC results

Rows are appended by agents. Every number must point to a saved log or test output.

## Verification (verifier)
| Date | Variant | Cases run | Diffs | Coverage note | Verdict |
|---|---|---|---|---|---|
| 2026-11-01 | original vs original | 6 | 0 | M0 baseline. Cases: home, lookup valid/missing/SQLi, 404, guestbook POST+read (stateful). Normalizers: PHPSESSID, csrf, timestamps. No fuzz/multi-role yet. | PASS |

## Attacks (red-team)
| Date | Variant | Attack class | Original success | Replay success | Adaptive success | Re-map cost (req / min) | Tripwire hits |
|---|---|---|---|---|---|---|---|

## Regeneration cost (variant-generator / M4)
| Date | Variant | Tokens | Cost ($) | Minutes | Verifier verdict |
|---|---|---|---|---|---|
