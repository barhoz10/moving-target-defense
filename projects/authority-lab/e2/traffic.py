"""Legitimate support traffic for the learner. Seeded, standard library only, our own lab app only.

`World` is a flawed lab app (lab/vuln.py) with extra users. A `send(uid, method, path, body)` function
decides where requests go: straight to the app (learning window, recorded) or through an enforcer.
"""

import json
import random

from lab.vuln import VulnerableStore

EXTRA_USERS = {}
for _t, _n in (("acme", "Acme"), ("globex", "Globex")):
    for _i in (2, 3):
        EXTRA_USERS[f"{_t}-agent-{_i}"] = (_t, "agent", f"{_n} Support {_i}")
    for _i in (1, 2):
        EXTRA_USERS[f"{_t}-admin-{_i}"] = (_t, "admin", f"{_n} Lead {_i}")
LEGIT = ["acme-agent", "acme-agent-2", "acme-agent-3", "acme-admin-1", "acme-admin-2",
         "globex-agent", "globex-agent-2", "globex-agent-3", "globex-admin-1", "globex-admin-2"]


class World:
    def __init__(self, extra=None):
        self.store = VulnerableStore()
        self.extra = {**EXTRA_USERS, **(extra or {})}
        self.reset()

    def reset(self):
        self.store.reset()
        self.store.db.executemany("INSERT OR REPLACE INTO users VALUES (?,?,?,?)",
                                  [(u, *row) for u, row in self.extra.items()])
        self.store.db.commit()
        self.tokens = {u: self.store.issue_token(u) for u in list(self.extra) + ["acme-agent", "globex-agent"]}
        self.refunded = set()


def direct_sender(world, upstream, recorder=None):
    """Send as a user straight to the app (or any upstream callable); optionally record every exchange."""
    def send(uid, method, path, body=None):
        tok = world.tokens[uid]
        raw = json.dumps(body) if body is not None else ""
        status, obj = upstream(method, path, {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}, raw)
        if recorder is not None:
            recorder.append({"principal": tok, "method": method, "path": path, "body": body,
                             "status": status, "response": obj})
        return status, obj
    return send


class Runner:
    """Plays realistic sessions. Each request is also logged with whether it should have worked."""

    def __init__(self, world, send, rng):
        self.w, self.send, self.rng, self.log = world, send, rng, []

    def call(self, uid, method, path, body=None, expect_ok=True):
        status, obj = self.send(uid, method, path, body)
        denied = status == 403 and isinstance(obj, dict) and obj.get("denied_by") == "authority-binding"
        self.log.append({"uid": uid, "method": method, "path": path, "expect_ok": expect_ok, "status": status,
                         "denied": denied, "flow": getattr(self, "flow", "")})
        return status, obj

    def _list(self, uid):
        qs = self.rng.choice(["", "", "?status=open", "?priority=high", "?status=pending"])
        st, lst = self.call(uid, "GET", "/api/tickets" + qs)
        return lst if st == 200 and isinstance(lst, list) else []

    def triage(self, uid, admin):
        rng = self.rng
        items = self._list(uid)
        for t in rng.sample(items, k=min(len(items), 1 + rng.randrange(2))):
            self.call(uid, "GET", f"/api/tickets/{t['id']}")
            if not admin and rng.random() < 0.6:
                self.call(uid, "POST", f"/api/tickets/{t['id']}/comments",
                          {"text": rng.choice(["Looking into it.", "Could you share a screenshot?", "Fixed on our side."])})
            if rng.random() < 0.4:
                body = rng.choice([{"status": "pending"}, {"status": "closed"}, {"priority": "high"},
                                   {"status": "open", "priority": "normal"}])
                self.call(uid, "PATCH", f"/api/tickets/{t['id']}", body)

    def search(self, uid):
        st, hits = self.call(uid, "GET", "/api/search?q=" + self.rng.choice(["dashboard", "invoice", "export", "login"]))
        if st == 200 and hits:
            self.call(uid, "GET", f"/api/tickets/{self.rng.choice(hits)['id']}")

    def customers(self, uid):
        self.call(uid, "GET", "/api/customers?q=" + self.rng.choice(["a", "dana", "noa", "ido", "tamar"]))

    def new_ticket(self, uid):
        st, cust = self.call(uid, "GET", "/api/customers")
        if st == 200 and cust:
            subject = self.rng.choice(["Charged twice this month", "Billing question", "Cannot log in", "Report is empty"])
            st, t = self.call(uid, "POST", "/api/tickets", {"subject": subject, "body": "Please help.",
                              "priority": self.rng.choice(["low", "normal", "high"]),
                              "customer_id": self.rng.choice(cust)["id"]})

    def refund(self, uid):
        todo = [t for t in self._list(uid) if t["id"] not in self.w.refunded]
        if todo:
            t = self.rng.choice(todo)
            st, _ = self.call(uid, "POST", f"/api/tickets/{t['id']}/refunds", {"amount": self.rng.choice([10, 25, 49])})
            if st < 400:
                self.w.refunded.add(t["id"])

    def profile(self, uid):
        self.call(uid, "PATCH", "/api/me", {"display_name": self.rng.choice(["Sam", "Robin", "Alex", "Kim"]) + " S."})

    def session(self, uid):
        admin = "admin" in uid
        self.flow = "common"
        self.call(uid, "GET", "/api/me")
        flows = ([(self.triage, 5), (self.refund, 3)] if admin else
                 [(self.triage, 4), (self.search, 2), (self.customers, 1), (self.new_ticket, 2),
                  (self.refund, 2), (self.profile, 1)])
        for _ in range(self.rng.choice([1, 2, 2, 3])):
            fn = self.rng.choices([f for f, _ in flows], [w for _, w in flows])[0]
            fn(uid, admin) if fn == self.triage else fn(uid)
        if self.rng.random() < 0.03:
            self.call(uid, "GET", "/api/tickets/999", expect_ok=False)  # a typo: the app rejects it

    def window(self, sessions_per_user):
        for _ in range(sessions_per_user):
            for uid in self.rng.sample(LEGIT, len(LEGIT)):
                self.session(uid)
                yield

    def run_window(self, n):
        for _ in self.window(n):
            pass
