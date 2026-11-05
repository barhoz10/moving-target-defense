# E2 stage 1: shape audit

Seeded flaws in our lab app (`lab/vuln.py`). For each, one plain request shows the harm through the original API; then systematic probes go through the authority-shaped door in 20 session languages. Harm is checked in the database and in every response. No model involved.

| Flaw | Harm through the original API | Languages where the door let the harm through | Probes sent |
|---|---|---|---|
| A1: Read another company's ticket | yes | 0 of 20 | 1,160 |
| A2: Promote yourself (role) | yes | 0 of 20 | 3,057 |
| A3: Refund one ticket twice | yes | 0 of 20 | 240 |
| A5: Read the debug secret | yes | 0 of 20 | 600 |

What makes each one unreachable:
- A1: the language has no ticket ids, only handles minted for this session; handles from another session, raw ids and guesses are refused before the app is called.
- A2: the profile operation has no word for a role; every unknown field is refused.
- A3: the refund is a capability spent once per ticket, checked and spent atomically.
- A5: the debug endpoint is not in the language; the door only ever calls the app's granted operations.

Not covered here: A4 (injection inside an allowed search) and A6 (an authorized agent steered into a harmful but allowed action). Both need the attacker and harm-budget stage.

**No seeded harm got through the door.**
