# Variant v1 (seed = 1) - CHANGES

STRUCTURE regeneration of `target/original/`. Same language (PHP), same
`php -S` built-in server, same SQLite schema/data. All names below are derived
deterministically from the seed, using two distinct derivation strings:
- **Parameters** (`q_` names): `md5("gener.net:1:param:<name>")[:8]`
- **Route values** of `page` (`r_` names): `md5("gener.net:1:value:page:<name>")[:8]`
  (a 4-part string that also pins the owning parameter `page`, not the 3-part
  param form).

So the same formula + seed 1 always reproduces this exact variant. Verified
reproductions (all 6 match the names below and `route-map.json`):
```
md5("gener.net:1:param:page")[:8]        = 606ce223
md5("gener.net:1:param:id")[:8]          = 2721692c
md5("gener.net:1:param:body")[:8]        = 29e1351e
md5("gener.net:1:value:page:home")[:8]      = 13701ec9
md5("gener.net:1:value:page:lookup")[:8]    = cac6041e
md5("gener.net:1:value:page:guestbook")[:8] = c9c48166
```

Note: this variant was hand-produced for the PoC; a deterministic generator
SCRIPT is deferred to M4 (per PLAN milestones). So "seed 1 reproduces this
variant" is currently formula-backed, not yet script-backed.

## Renamed parameters (3)
| public | internal (v1) |
|---|---|
| `page` | `q_606ce223` |
| `id`   | `q_2721692c` |
| `body` (POST) | `q_29e1351e` |

## Renamed route values of `page` (3)
| public value | internal (v1) | handler |
|---|---|---|
| `home`      | `r_13701ec9` | `render_landing` |
| `lookup`    | `r_cac6041e` | `render_record` |
| `guestbook` | `r_c9c48166` | `render_wall` |

All renames are published in `route-map.json` in the exact schema the
`verify/run_diff.py` harness / gateway consume:
`{"params": {...}, "values": {"page": {...}}}`. The public entry path stays
`/index.php` (the harness/gateway translate parameters and values, not the URL
path).

## File / module layout changes (internal names)
Original: single front controller `public/index.php` + `public/db.php`.

v1:
- `public/index.php` - thin front controller: reads the renamed dispatch param,
  matches the renamed route-value constants, delegates to a handler module.
- `public/app/store.php` - data layer; `db()` renamed to `connect()`. Schema,
  seed rows and SQLite semantics unchanged (data layer never regenerates).
- `public/app/handlers/landing.php` - `render_landing()` (home view).
- `public/app/handlers/record.php` - `render_record()` (lookup view).
- `public/app/handlers/wall.php` - `render_wall()` (guestbook view).

Response bodies for every non-attack case are byte-identical to the original
(the home view still emits the literal `?page=lookup&id=1` link text, etc. -
body content is not route-translated).

## Dangerous pattern removed (1) - the single intended behavioral diff
**Raw SQL string building in the lookup sink -> parameterized prepared
statement.**

Original (`index.php`, `lookup`):
```php
$sql = "SELECT first_name, last_name FROM users WHERE id = '$id'";
foreach (db()->query($sql) as $row) { ... }
```
v1 (`app/handlers/record.php`, `render_record`):
```php
$sql = "SELECT first_name, last_name FROM users WHERE id = ?";
$stmt = $pdo->prepare($sql);
$stmt->execute([$uid]);
foreach ($stmt as $row) { ... }
```
Effect: a normal lookup (e.g. `id=2`) returns the identical body
(`Gordon Brown`). The SQLi UNION payload that dumped `username`/`password`
rows against the original now returns no injected rows (empty `<pre></pre>`).

This is the **only** intended behavioral difference. The verifier
(`run_diff.py --a original --b v1`) reports exactly 1 diff, on `lookup_sqli`,
and 0 diffs on the 5 other cases - i.e. not a silent regression.

## Deliberately left unchanged
- **Stored XSS in the guestbook** (`render_wall` echoes `body` without
  encoding) - out of scope for wedge A (injection). Preserved as-is so the
  verifier's non-attack guestbook case stays byte-identical.
- **SQLite schema, seed data, `APP_DB` env handling** - data layer does not
  regenerate (CLAUDE.md 4.6).
- **Public login/response semantics, language, framework, built-in server.**
- No business-logic "fixes" (no IDOR/authorization changes).
