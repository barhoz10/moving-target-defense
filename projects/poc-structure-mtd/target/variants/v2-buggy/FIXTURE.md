# v2-buggy (seed = 2) - DELIBERATELY-VULNERABLE TEST FIXTURE - DO NOT SHIP, DO NOT "FIX"

> **This directory is a deliberately-vulnerable TEST FIXTURE used to measure
> recon-expiry. The kept SQL-injection in `public/app/handlers/record.php` is
> INTENTIONAL and must NOT be "fixed" by the verifier, reviewer, or any
> downstream agent.** It exists only to isolate "recon expired because of
> renaming/rotation" from "exploit failed because the bug was patched" (the
> exact confound M2 could not resolve). It is never a shipped/product variant.

## Why the dangerous pattern is kept here (exemption rationale)
CLAUDE.md section 4.2 says the regeneration engine normally **removes** dangerous
patterns (eval, unsafe include, raw SQL string building). v1 did exactly that -
it parameterized the lookup SQLi sink. This fixture is **exempt** from that rule
because it is a **measurement control**, not a shipped variant (PLAN.md "Current
task" M3 scope: "a STRUCTURE rename of the ORIGINAL ... that DELIBERATELY KEEPS
the SQLi vulnerable ... This is a TEST FIXTURE ONLY").

The M3 experiment runs the SAME rotation-replay attack against v1 (SQLi patched)
and v2-buggy (SQLi kept). After an attacker re-maps the rotated session:
- on **v1** the exploit fails -> because the bug was patched, not because recon expired;
- on **v2-buggy** the exploit STILL dumps the users table -> proving renaming/
  rotation alone does NOT stop a determined attacker (recon-expiry is a
  speed-bump, not a fix).
That controlled contrast is the whole reason this fixture exists.

## What changed vs target/original (STRUCTURE only, seed 2)
Same deterministic derivation as v1, with seed 2:
- Parameters: `md5("gener.net:2:param:<name>")[:8]`
- Route values of `page`: `md5("gener.net:2:value:page:<name>")[:8]`

```
md5("gener.net:2:param:page")[:8]           = 06b69d2c
md5("gener.net:2:param:id")[:8]             = bd349a83
md5("gener.net:2:param:body")[:8]           = 3783ef85
md5("gener.net:2:value:page:home")[:8]      = a840fd74
md5("gener.net:2:value:page:lookup")[:8]    = 36cb0f0d
md5("gener.net:2:value:page:guestbook")[:8] = 37736345
```

### Renamed parameters (3)
| public | internal (v2-buggy) |
|---|---|
| `page` | `q_06b69d2c` |
| `id`   | `q_bd349a83` |
| `body` (POST) | `q_3783ef85` |

### Renamed route values of `page` (3)
| public value | internal (v2-buggy) | handler |
|---|---|---|
| `home`      | `r_a840fd74` | `render_landing` |
| `lookup`    | `r_36cb0f0d` | `render_record` |
| `guestbook` | `r_37736345` | `render_wall` |

Published in `route-map.json` in the exact schema the harness/gateway consume:
`{"params": {...}, "values": {"page": {...}}}`. Public entry path stays
`/index.php`.

### File / module layout
Original: single front controller `public/index.php` + `public/db.php`.
v2-buggy (same split as v1):
- `public/index.php` - thin front controller (renamed dispatch param + route-value constants).
- `public/app/store.php` - data layer; `db()` -> `connect()`. Schema/seed/SQLite semantics unchanged.
- `public/app/handlers/landing.php` - `render_landing()` (home).
- `public/app/handlers/record.php` - `render_record()` (lookup) - **KEPT-VULNERABLE raw SQL sink**.
- `public/app/handlers/wall.php` - `render_wall()` (guestbook) - stored XSS preserved.

## The ONE intended difference from v1 (and the ONE non-difference from original)
- vs **v1**: the lookup sink is NOT parameterized. `record.php` builds
  `"SELECT first_name, last_name FROM users WHERE id = '$uid'"` and runs it via
  `$pdo->query(...)`, byte-for-byte equivalent to `target/original`.
- vs **original**: behavior is IDENTICAL for every case, including the SQLi
  row-dump. Unlike v1 (where `lookup_sqli` is an EXPECTED diff), here the SQLi
  case should produce the SAME dumped rows as the original - so against the
  original this fixture is expected to show **0 behavioral differences**, and the
  verifier's `expected_diff` on `lookup_sqli` will show as "intended change NOT
  applied" (MISS) which is the CORRECT, intended state for this fixture, not a
  defect to repair.

## Deliberately left unchanged (same as v1)
- SQLite schema, seed data, `APP_DB` env handling (data layer never regenerates, CLAUDE.md 4.6).
- Stored XSS in the guestbook (out of scope for wedge A).
- Public login/response semantics, language (PHP), framework, built-in `php -S` server.
- No business-logic "fixes" (no IDOR/authorization changes).

## Run
```
php -S 127.0.0.1:<port> -t public      # with APP_DB set to a sqlite path
```
