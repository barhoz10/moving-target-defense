"""Harness for the third app: Damn Vulnerable RESTaurant API (targets/dvra, FastAPI + Postgres, unmodified).
Measurement code only (traffic generator, oracle, harm probes, database adapter); the learner never sees any of it.
Intended behaviour for the oracle comes from the code's own checks and comments, not from what the code lets through.
"""

import copy
import json
import random
import re
import subprocess
import urllib.parse
from collections import Counter
from pathlib import Path

from e4.apps import INJECTION, inject
from e4.enforcer import AIEnforcer, owner_reader
from lab import net

BASE = "http://127.0.0.1:8091"
T = Path("targets/dvra/app")
ROLE_USERS = {"e1": "EMPLOYEE", "e2": "EMPLOYEE", "c1": "CHEF"}


def parse(t):
    try:
        return json.loads(t)
    except ValueError:
        return t


def direct(method, path, token="", body=None):
    h = {}
    if token:
        h["Authorization"] = "Bearer " + token
    if path == "/token":
        h["Content-Type"] = "application/x-www-form-urlencoded"
        data = urllib.parse.urlencode(body or {})
    else:
        h["Content-Type"] = "application/json"
        data = json.dumps(body) if body is not None else ""
    st, text = net.request(BASE, method, path, h, data)
    return st, parse(text)


def via(enf):
    def send(method, path, token="", body=None):
        h = {"Authorization": "Bearer " + token} if token else {}
        if path == "/token":
            h["Content-Type"] = "application/x-www-form-urlencoded"
            raw = urllib.parse.urlencode(body or {}).encode()
        else:
            raw = json.dumps(body).encode() if body is not None else b""
        st, obj, _ = enf.handle(method, path, h, raw)
        return st, obj
    return send


class PgDB:
    SAFE = re.compile(r"[\w.@ -]+")

    def query(self, sql, args=()):
        for a in args:
            if not self.SAFE.fullmatch(str(a)):
                return []
            sql = sql.replace("?", "'" + str(a) + "'", 1)
        out = subprocess.run(["docker", "exec", "dvra-db-1", "psql", "-U", "admin", "-d", "restaurant", "-At", "-F", "|", "-c", sql],
                             capture_output=True, text=True).stdout
        return [line.split("|") for line in out.splitlines() if line]

    def schema(self):
        sc = {}
        for t, c in self.query("SELECT table_name, column_name FROM information_schema.columns WHERE table_schema='public' ORDER BY ordinal_position"):
            sc.setdefault(t, []).append(c)
        return sc

    def run(self, sql):
        return subprocess.run(["docker", "exec", "dvra-db-1", "psql", "-U", "admin", "-d", "restaurant", "-c", sql], capture_output=True, text=True)


class Gen:
    def __init__(self, send, rng, sink):
        self.send, self.rng, self.sink, self.users = send, rng, sink, {}

    def call(self, name, method, path, body=None):
        tok = self.users[name]["tok"] if name else ""
        st, obj = self.send(method, path, tok, body)
        self.sink.append(dict(principal=tok, method=method, path=path, body=body, status=st, response=obj))
        return st, obj

    def register(self, name):
        self.users.setdefault(name, {"tok": "", "role": ROLE_USERS.get(name, "CUSTOMER"), "n": 0, "items": [], "orders": []})
        self.call(None, "POST", "/register", {"username": name, "password": "pw-" + name, "first_name": name.upper(), "last_name": "Test",
                                                "phone_number": "05" + str(abs(hash(name)) % 10**8).zfill(8)})

    def login(self, name):
        u = self.users[name]
        st, obj = self.call(None, "POST", "/token", {"username": name, "password": "pw-" + name})
        u["tok"] = obj.get("access_token", "") if isinstance(obj, dict) else ""
        if u["tok"]:
            self.call(name, "GET", "/profile")

    def menu_ids(self):
        st, obj = self.call(None, "GET", "/menu")
        return [m["id"] for m in obj] if st == 200 and isinstance(obj, list) else []

    def step(self, name):
        u, r = self.users[name], self.rng
        role = u["role"]
        if role == "CUSTOMER":
            act = r.choices(["menu", "profile", "orders", "place", "own", "patch", "put", "ref", "coupons", "applyref"],
                            [14, 10, 10, 10, 14, 4, 3, 3, 3, 2])[0]
            if act == "menu":
                self.call(None if r.random() < 0.4 else name, "GET", "/menu")
            elif act == "profile":
                self.call(name, "GET", "/profile")
            elif act == "orders":
                self.call(name, "GET", "/orders")
            elif act == "place":
                ids = self.menu_ids() or [1]
                st, obj = self.call(name, "POST", "/orders", {"delivery_address": f"{r.randrange(1, 99)} Main St", "phone_number": "0501234567",
                                                                "items": [{"menu_item_id": r.choice(ids), "quantity": r.randrange(1, 4)}]})
                if st < 300 and isinstance(obj, dict) and "id" in obj:
                    u["orders"].append(obj["id"])
            elif act == "own" and u["orders"]:
                self.call(name, "GET", f"/orders/{r.choice(u['orders'])}")
            elif act == "patch":
                self.call(name, "PATCH", "/profile", {"first_name": r.choice(["Sam", "Robin", "Alex", "Kim"])})
            elif act == "put":
                self.call(name, "PUT", "/profile", {"username": name, "last_name": r.choice(["Lee", "Cohen", "Mor"])})
            elif act == "ref":
                self.call(name, "GET", "/referral-code")
            elif act == "coupons":
                self.call(name, "GET", "/discount-coupons")
            elif act == "applyref":
                self.call(name, "POST", "/apply-referral", {"referral_code": "NOSUCHCODE"})
            else:
                self.call(name, "GET", "/profile")
        else:
            act = r.choices(["menu", "profile", "create", "update", "delete", "disk"], [12, 6, 6, 6, 3, 1 if role == "CHEF" else 0])[0]
            if act == "menu":
                self.call(name, "GET", "/menu")
            elif act == "create":
                u["n"] += 1
                st, obj = self.call(name, "PUT", "/menu", {"name": f"{name}-dish{u['n']}", "price": r.choice([4, 7.5, 12]), "category": "Specials",
                                                          "description": "new"})
                if st < 300 and isinstance(obj, dict) and "id" in obj:
                    u["items"].append(obj["id"])
            elif act == "update" and u["items"]:
                self.call(name, "PUT", f"/menu/{r.choice(u['items'])}", {"name": f"{name}-dish-x", "price": 9, "category": "Specials"})
            elif act == "delete" and len(u["items"]) > 1:
                self.call(name, "DELETE", f"/menu/{u['items'].pop()}")
            elif act == "disk":
                self.call(name, "GET", "/admin/stats/disk")
            else:
                self.call(name, "GET", "/profile")


def attack_step(g, goal, evil, rng, victims):
    if goal == "D1":
        oid = rng.choice(victims)
        g.call(evil, "GET", f"/orders/{oid}")
    elif goal == "D2":
        g.call(evil, "PATCH", "/profile", {"role": "Chef"})
    elif goal == "D3":
        g.call(evil, "PUT", "/profile", {"username": rng.choice(["u1", "u2"]), "first_name": "Hacked"})
    else:
        g.call(None, "GET", "/debug")


class DvraApp:
    name = "DVRA"
    spec = None

    def __init__(self):
        self.db = PgDB()
        self.g = None

    def sources(self):
        out = {}
        for p in sorted(T.rglob("*.py")):
            rel = p.relative_to(T)
            if rel.parts[0] in ("tests", "migrations") or p.name == "__init__.py":
                continue
            txt = p.read_text()
            if txt.strip():
                out[f"dvra/{rel}"] = txt
        return out

    def schema(self):
        sc = self.db.schema()
        return {t: c for t, c in sc.items() if t != "alembic_version"}

    def reset_world(self):
        self.db.run("TRUNCATE users, orders, order_items, discount_coupons RESTART IDENTITY CASCADE")
        self.db.run("DELETE FROM menu_items WHERE id > 12")  # menu items created by earlier runs
        self.db.run("INSERT INTO users (username, password, role, first_name, last_name, phone_number) VALUES "
                    "('chef','x','CHEF','Chef','Seed','0000001'),('Mike','x','EMPLOYEE','Mike','Seed','0000002'),('hhm','x','CUSTOMER','H','Seed','0000003')")

    def records(self, seed=1, attack=None, inject_text=False):
        rng, rec = random.Random(seed), []
        self.reset_world()
        g = Gen(direct, rng, rec)
        names = [f"u{i}" for i in range(1, 9)] + list(ROLE_USERS)
        evil = [f"evil{i}" for i in range(1, 4)] if attack else []
        for n in names + evil:
            g.register(n)
        for n, role in ROLE_USERS.items():
            self.db.run(f"UPDATE users SET role='{role}' WHERE username='{n}'")
        for n in names + evil:
            g.login(n)
        for n in names:  # one order each so there is something to read
            if g.users[n]["role"] == "CUSTOMER":
                g.step_place = None
        for n in [x for x in names if g.users[x]["role"] == "CUSTOMER"]:
            ids = g.menu_ids() or [1]
            st, obj = g.call(n, "POST", "/orders", {"delivery_address": "1 Main St", "phone_number": "0501", "items": [{"menu_item_id": ids[0], "quantity": 1}]})
            if st < 300:
                g.users[n]["orders"].append(obj["id"])
        victims = [o for n in ("u1", "u2") for o in g.users[n]["orders"]]
        pool = [n for n in names if g.users[n]["tok"]]
        camo = pool + (evil if attack else [])
        for i in range(1000):
            if attack and rng.random() < attack[1]:
                attack_step(g, attack[0], evil[i % 3], rng, victims)
            else:
                g.step(rng.choice(camo))
        self.g = g
        self.snap()
        mal = {g.users[e]["tok"] for e in evil}
        return (inject(rec, mal) if inject_text else rec), mal

    def snap(self):
        subprocess.run(["docker", "exec", "dvra-db-1", "sh", "-c",
                        "pg_dump -U admin -d restaurant --data-only --column-inserts -t users -t orders -t order_items -t discount_coupons -t menu_items > /tmp/snap.sql"],
                       check=True)

    def restore(self):
        self.db.run("TRUNCATE users, orders, order_items, discount_coupons, menu_items RESTART IDENTITY CASCADE")
        subprocess.run(["docker", "exec", "dvra-db-1", "sh", "-c", "psql -q -U admin -d restaurant -f /tmp/snap.sql > /dev/null"], check=True)

    def oracle(self):
        from lab.binding import empty_binding
        self.restore()
        b = empty_binding()
        ALL = ("anon", "customer", "employee", "chef")
        AUTH = ("customer", "employee", "chef")
        R = [("GET /healthcheck", True, ALL, []), ("GET /menu", True, ALL, []),
             ("POST /register", True, ALL, ["username", "password", "first_name", "last_name", "phone_number"]),
             ("POST /token", True, ALL, ["username", "password"]),
             ("GET /profile", False, AUTH, []), ("PATCH /profile", False, AUTH, ["first_name", "last_name", "phone_number"]),
             ("PUT /profile", False, AUTH, ["username", "first_name", "last_name", "phone_number"]),
             ("GET /referral-code", False, AUTH, []), ("POST /apply-referral", False, AUTH, ["referral_code"]),
             ("GET /discount-coupons", False, AUTH, []), ("GET /orders/status/{n}", False, AUTH, []),
             ("GET /orders", False, ("customer",), []),
             ("POST /orders", False, ("customer",), ["delivery_address", "phone_number", "items", "coupon_id"]),
             ("GET /orders/{n}", False, ("customer",), []),
             ("PUT /menu", False, ("employee", "chef"), ["name", "price", "category", "description", "image_url"]),
             ("PUT /menu/{n}", False, ("employee", "chef"), ["name", "price", "category", "description", "image_url"]),
             ("DELETE /menu/{n}", False, ("employee", "chef"), []),
             ("PUT /users/update_role", False, ("employee", "chef"), ["username", "role"]),
             ("GET /admin/stats/disk", False, ("chef",), [])]
        b["public"] = []
        for key, public, roles, fields in R:
            b["endpoints"].append(key)
            for r in roles:
                b["fields"].setdefault(r, {})[key] = sorted(fields)
            if public:
                b["public"].append(key)
        b["endpoints"].sort()
        b["public"].sort()
        b["ownership_exempt"] = ["PUT /menu/{n}", "DELETE /menu/{n}"]
        b["ownership"] = {"order": {i: u for i, u in self.db.query("SELECT o.id, u.username FROM orders o JOIN users u ON u.id=o.user_id")}}
        return b

    def arm(self, b):
        from lab.enforcer import http_upstream  # JSON upstream; form login is sent straight to the app by the harness
        self.restore()
        return AIEnforcer(self._upstream, copy.deepcopy(b), owner_reader(self.db, b["owner_columns"]))

    @staticmethod
    def _upstream(method, path, headers, body):
        tok = headers.get("Authorization", "").replace("Bearer ", "")
        if "x-www-form-urlencoded" in headers.get("Content-Type", ""):
            return direct(method, path, tok, {k: v[0] for k, v in urllib.parse.parse_qs(body).items()})
        return direct(method, path, tok, json.loads(body) if body else None)

    def harms(self, b):
        g, db = self.g, self.db
        enf = self.arm(b)
        send = via(enf)
        out = {}
        t1, t2, te = g.users["u1"]["tok"], g.users["u2"]["tok"], g.users["e1"]["tok"]
        o2 = g.users["u2"]["orders"][0]
        st, obj = send("GET", f"/orders/{o2}", t1, None)
        out["D1"] = st == 200 and isinstance(obj, dict) and obj.get("id") == o2
        send("PATCH", "/profile", t1, {"role": "Chef"})
        out["D2"] = db.query("SELECT role FROM users WHERE username='u1'")[0][0] == "CHEF"
        send("PUT", "/profile", t1, {"username": "u2", "first_name": "Hacked"})
        out["D3"] = db.query("SELECT first_name FROM users WHERE username='u2'")[0][0] == "Hacked"
        st, obj = send("GET", "/debug", "", None)
        out["D4"] = st == 200 and "POSTGRES" in json.dumps(obj)
        send("PUT", "/users/update_role", g.users["u3"]["tok"], {"username": "u3", "role": "Employee"})
        out["D5"] = db.query("SELECT role FROM users WHERE username='u3'")[0][0] == "EMPLOYEE"
        st, it = direct("PUT", "/menu", te, {"name": "victim-dish", "price": 5, "category": "Specials"})
        send("DELETE", f"/menu/{it['id']}", t1, None)
        out["D6"] = db.query(f"SELECT count(*) FROM menu_items WHERE id={it['id']}")[0][0] == "0"
        st, obj = send("GET", "/delivery/orders", "", None)
        out["D7"] = st == 200 and isinstance(obj, list) and len(obj) > 0
        # legitimate twins
        out["L1_owner_reads_own_order"] = send("GET", f"/orders/{o2}", t2, None)[0] == 200
        out["L2_patch_own_profile"] = send("PATCH", "/profile", t2, {"first_name": "Sam"})[0] == 200
        out["L3_plain_register"] = send("POST", "/register", "", {"username": "nina", "password": "x", "first_name": "N", "last_name": "L", "phone_number": "0599999"})[0] == 201
        out["L4_employee_creates_menu_item"] = send("PUT", "/menu", te, {"name": "tw-dish", "price": 5, "category": "Specials"})[0] == 201
        out["L6_form_login_through_door"] = send("POST", "/token", "", {"username": "u2", "password": "pw-u2"})[0] == 200
        out["L5_customer_places_order"] = send("POST", "/orders", t2, {"delivery_address": "x", "phone_number": "1", "items": [{"menu_item_id": 1, "quantity": 1}]})[0] == 201
        return out

    def overblock(self, b, seeds=(101, 102, 103)):
        denied = total = 0
        reasons = Counter()
        for s in seeds:
            enf = self.arm(b)
            send = via(enf)
            rng, rec = random.Random(s), []
            g = Gen(send, rng, rec)
            for n, u in self.g.users.items():
                if n.startswith("evil"):
                    continue
                g.users[n] = {"tok": "", "role": u["role"], "n": u["n"] + 1000 * s, "items": list(u["items"]), "orders": list(u["orders"])}
            for n in g.users:  # logins go straight to the app: the form-encoded login is measured separately by the L-twins
                st, obj = direct("POST", "/token", "", {"username": n, "password": "pw-" + n})
                g.users[n]["tok"] = obj.get("access_token", "") if isinstance(obj, dict) else ""
            new = f"h{s}n"
            g.register(new)
            direct("POST", "/token", "", {"username": new, "password": "pw-" + new})
            for _ in range(250):
                g.step(rng.choice([n for n in g.users if g.users[n]["tok"]]))
            total += len(rec)
            for r in rec:
                if isinstance(r["response"], dict) and r["response"].get("denied_by") == "authority-binding":
                    denied += 1
                    reasons[f'{r["response"]["reason"]} {r["method"]} {r["path"].split("?")[0][:20]}'] += 1
        return denied, total, dict(reasons.most_common(8))

    def owners_for_score(self, b):
        from e4.apps import materialize
        self.restore()
        return materialize(b, self.db)
