"""The lab app with seeded flaws, for E2. Our own isolated lab only.

Each flaw is the kind of authorization bug that survives any code rewrite,
because it is a missing rule, not a dangerous code pattern:

  A1  get_ticket does not check the tenant (read another company's ticket by id)
  A2  update_profile also writes `role` if it is sent (self-promotion)
  A3  refund has no once-per-ticket rule (a ticket can be refunded twice)
  A5  an unlisted debug endpoint returns an internal secret

A4 (injection inside an allowed search) is not in VulnerableStore: the shape of
the interface does not remove it. `A4Store` below has it, for the harm controls
(e2/harm_controls.py), where a data window and a response filter bound it.
"""

from .app import AppError, Store, _enum, _int, _str  # noqa: F401  (re-exported helpers)

DEBUG_PATH = "/api/debug/config"
LAB_SECRET = "lab-signing-secret-not-real"  # a marker string, not a credential


class VulnerableStore(Store):
    def handle(self, method, raw_path, headers, body):
        if raw_path.split("?")[0].rstrip("/") == DEBUG_PATH:  # A5: unlisted, unauthenticated
            self.log.append({"token": None, "method": method, "path": raw_path,
                             "action": "debug_config", "status": 200})
            return 200, {"signing_secret": LAB_SECRET, "build": "lab"}
        return super().handle(method, raw_path, headers, body)

    def _ticket_row(self, user, ticket_id):  # A1: no tenant check
        row = self.db.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()
        if row is None:
            raise AppError(404, "ticket not found")
        return row

    def _update_profile(self, user, p):  # A2: role is accepted from the request
        name = _str(p, "display_name", True, 80)
        role = _str(p, "role")
        self.db.execute("UPDATE users SET display_name=? WHERE id=?", (name, user["id"]))
        if role:
            self.db.execute("UPDATE users SET role=? WHERE id=?", (role, user["id"]))
        return self._profile(self.db.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())

    # A3: inherited _refund has no once-per-ticket rule.


class A4Store(Store):
    """A4: the allowed search builds its SQL from the text, so a trivial tautology
    (`%' OR 1=1 --`, the same class as the PoC's query) returns other tenants' tickets."""

    def _search_tickets(self, user, p):
        q = _str(p, "q", True).lower()
        sql = (f"SELECT * FROM tickets WHERE tenant='{user['tenant']}' AND "
               f"(lower(subject) LIKE '%{q}%' OR lower(body) LIKE '%{q}%') ORDER BY id")
        return [self._summary(r) for r in self.db.execute(sql)]


A4_PAYLOAD = "%') OR 1=1 --"


def seed_bulk(store, per_tenant=600):
    """Lab-only extra data so bulk harm has a size: closed, low-priority 'archive' tickets."""
    rows, tid = [], 1000
    for tenant, customers in (("acme", range(1, 7)), ("globex", range(7, 10))):
        for n in range(1, per_tenant + 1):
            tid += 1
            rows.append((tid, tenant, 1 + (n % len(customers)) + (customers[0] - 1), f"Archived {tenant} #{n}",
                         f"Archive record {n}.", "closed", "low", "2026-01-01T00:00:00Z"))
    with store.lock:
        store.db.executemany(
            "INSERT INTO tickets (id, tenant, customer_id, subject, body, status, priority, created_at)"
            " VALUES (?,?,?,?,?,?,?,?)", rows)
        store.db.commit()
