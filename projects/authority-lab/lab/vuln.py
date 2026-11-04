"""The lab app with seeded flaws, for E2. Our own isolated lab only.

Each flaw is the kind of authorization bug that survives any code rewrite,
because it is a missing rule, not a dangerous code pattern:

  A1  get_ticket does not check the tenant (read another company's ticket by id)
  A2  update_profile also writes `role` if it is sent (self-promotion)
  A3  refund has no once-per-ticket rule (a ticket can be refunded twice)
  A5  an unlisted debug endpoint returns an internal secret

A4 (injection inside an allowed search) is left out of this stage: the shape of
the interface does not remove it; the data broker bounds it (PoC M-ISO).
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
