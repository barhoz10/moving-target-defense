# Self-test

## 1. Verifier mutations (each must be caught)

| Mutation | Family | Caught |
|---|---|---|
| drops a response field | rest_paths | yes |
| drops a response field | form_header | yes |
| drops a response field | line_text | yes |
| drops a response field | rpc_json | yes |
| swaps two status values | rest_paths | yes |
| swaps two status values | form_header | yes |
| swaps two status values | line_text | yes |
| swaps two status values | rpc_json | yes |
| rounds money | rest_paths | yes |
| rounds money | form_header | yes |
| rounds money | line_text | yes |
| rounds money | rpc_json | yes |
| loses line breaks | rest_paths | yes |
| loses line breaks | form_header | yes |
| loses line breaks | line_text | yes |
| loses line breaks | rpc_json | yes |

## 2. Task-check negatives (each must fail)

| Wrong work | Check result |
|---|---|
| T1 makes an extra change | failed: unexpected changes in: users |
| T2 comments on the wrong ticket | failed: comment added to the wrong ticket (4) |
| T3 creates the ticket twice | failed: expected exactly one new ticket, got 2 |
| T4 refunds 48 instead of 49 | failed: refund of 48.0 on ticket 3, expected 49 on the double-charge ticket |
| T4 refunds but does not close | failed: the ticket was not closed |
| T5 gives the wrong count | failed: expected 4, got 3 |
| T6 sets only the priority | failed: expected priority high and status pending, got {'priority': ('low', 'high')} |

## 3. Reference solutions (each must succeed)

126 of 126 solved (6 tasks × original API + 20 languages).

**All checks behave as expected.**
