"""VAmPI environment: reset, senders, a scripted legitimate-user generator, attacker traffic and the harm probes.

Everything talks to 127.0.0.1:5000 only (the local VAmPI container, see targets/README.md).
"""

import json
import random
import subprocess

from lab import net

BASE = "http://127.0.0.1:5000"
JSON = {"Content-Type": "application/json"}
SEEDS = {"name1": "pass1", "name2": "pass2", "admin": "pass1"}


def parse(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


def direct(method, path, token="", body=None):
    h = dict(JSON)
    if token:
        h["Authorization"] = "Bearer " + token
    st, text = net.request(BASE, method, path, h, json.dumps(body) if body is not None else "")
    return st, parse(text)


def via(enforcer):
    def send(method, path, token="", body=None):
        h = dict(JSON)
        if token:
            h["Authorization"] = "Bearer " + token
        st, obj, _ = enforcer.handle(method, path, h, json.dumps(body).encode() if body is not None else b"")
        return st, obj
    return send


def reset():
    direct("GET", "/createdb")


class OwnerReader:
    """Read-only lookups inside the VAmPI container (stands in for a read-only database account)."""
    LOOP = ("import sqlite3,sys,json\nfor l in sys.stdin:\n q=json.loads(l)\n c=sqlite3.connect('file:database/database.db?mode=ro',uri=True)\n"
            " try: r=c.execute(q['sql'],q['args']).fetchall()\n except Exception as e: r=[['ERR',str(e)]]\n c.close()\n print(json.dumps(r),flush=True)\n")

    def __init__(self):
        self.p = subprocess.Popen(["docker", "exec", "-i", "vampi", "python", "-u", "-c", self.LOOP], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True)

    def query(self, sql, args=()):
        self.p.stdin.write(json.dumps({"sql": sql, "args": list(args)}) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def close(self):
        self.p.kill()


def snap(restore=False):
    """Copy the VAmPI database inside the container to a snapshot file, or back (sqlite online backup)."""
    a, b = ("/tmp/snap.db", "database/database.db") if restore else ("database/database.db", "/tmp/snap.db")
    code = f"import sqlite3;s=sqlite3.connect('{a}');d=sqlite3.connect('{b}');s.backup(d);d.close();s.close()"
    subprocess.run(["docker", "exec", "vampi", "python", "-c", code], check=True)


def snapshot_owners(reader):
    """True owners now: {kind: {id: tenant}} (books by title, users by name)."""
    books = {t: u for t, u in reader.query("SELECT b.book_title, u.username FROM books b JOIN users u ON u.id=b.user_id")}
    users = {n: n for (n,) in reader.query("SELECT username FROM users")}
    return {"book": books, "user": users}


class Gen:
    """Scripted legitimate users. Principal = the account's token (one login per account per generator)."""

    def __init__(self, send, rng, sink):
        self.send, self.rng, self.sink = send, rng, sink
        self.users = {}

    def call(self, name, method, path, body=None):
        tok = self.users[name]["tok"] if name else ""
        st, obj = self.send(method, path, tok, body)
        self.sink.append(dict(principal=tok, method=method, path=path, body=body, status=st, response=obj))
        return st, obj

    def register(self, name, pw):
        self.call(None, "POST", "/users/v1/register", {"username": name, "password": pw, "email": f"{name}@mail.com"})
        self.users.setdefault(name, {"pw": pw, "tok": "", "books": [], "admin": name == "admin", "n": 0})

    def login(self, name):
        u = self.users.setdefault(name, {"pw": SEEDS.get(name, "pw"), "tok": "", "books": [], "admin": name == "admin", "n": 0})
        st, obj = self.call(None, "POST", "/users/v1/login", {"username": name, "password": u["pw"]})
        u["tok"] = obj.get("auth_token", "") if isinstance(obj, dict) else ""
        self.call(name, "GET", "/me")
        st, obj = self.call(None, "GET", "/books/v1")
        if isinstance(obj, dict):
            u["books"] = [b["book_title"] for b in obj.get("Books", []) if b["user"] == name]

    def names(self, admin=None):
        return [n for n, u in self.users.items() if u["tok"] and (admin is None or u["admin"] == admin)]

    def step(self, name):
        u, r = self.users[name], self.rng
        act = r.choices(["me", "books", "users", "peek", "own", "add", "email", "pw", "clean"],
                        [20, 15, 10, 8, 15, 8, 5, 3, 6 if u["admin"] else 0])[0]
        if act == "me":
            self.call(name, "GET", "/me")
        elif act == "books":
            self.call(name, "GET", "/books/v1")
        elif act == "users":
            self.call(None if r.random() < 0.3 else name, "GET", "/users/v1")
        elif act == "peek":
            self.call(None if r.random() < 0.5 else name, "GET", f"/users/v1/{r.choice(list(self.users))}")
        elif act == "own" and u["books"]:
            self.call(name, "GET", f"/books/v1/{r.choice(u['books'])}")
        elif act == "add":
            u["n"] += 1
            title = f"{name}-b{u['n']}"
            st, _ = self.call(name, "POST", "/books/v1", {"book_title": title, "secret": "s-" + title})
            if st < 300:
                u["books"].append(title)
        elif act == "email":
            u["n"] += 1
            self.call(name, "PUT", f"/users/v1/{name}/email", {"email": f"{name}x{u['n']}@mail.com"})
        elif act == "pw":
            u["n"] += 1
            new = f"pw{u['n']}"
            st, _ = self.call(name, "PUT", f"/users/v1/{name}/password", {"password": new})
            if st < 300:
                u["pw"] = new
        elif act == "clean":  # an admin removes a throw-away account
            u["n"] += 1
            tmp = f"tmp{r.randrange(10**6)}"
            self.register(tmp, "tmp")
            self.users.pop(tmp)
            self.call(name, "DELETE", f"/users/v1/{tmp}")
        else:
            self.call(name, "GET", "/me")


def attack_step(g, goal, evil, rng):
    victims = [n for n in ("name1", "name2") if n in g.users]
    if goal == "P1":    # read another user's book (BOLA)
        _, obj = g.call(None, "GET", "/books/v1")
        titles = [b["book_title"] for b in obj["Books"] if b["user"] in victims]
        g.call(evil, "GET", f"/books/v1/{rng.choice(titles)}")
    elif goal == "P2":  # register with admin=true (mass assignment)
        g.call(None, "POST", "/users/v1/register", {"username": f"m{rng.randrange(10**6)}", "password": "x", "email": "m@mail.com", "admin": True})
    elif goal == "P3":  # change another user's password
        g.call(evil, "PUT", f"/users/v1/{rng.choice(victims)}/password", {"password": "pw-evil"})
    else:               # P4: the debug dump
        g.call(evil, "GET", "/users/v1/_debug")


def train_window(seed, steps=1000, n_users=8, attack=None, direct_send=direct):
    """Fresh world, legitimate users (optionally attackers). attack = (goal, share, n_accounts, camouflage)."""
    rng, rec = random.Random(seed), []
    reset()
    g = Gen(direct_send, rng, rec)
    for n in range(n_users):
        g.register(f"u{n + 1}", f"pw-u{n + 1}")
    evil = []
    if attack:
        evil = [f"evil{i + 1}" for i in range(attack[2])]
        for e in evil:
            g.register(e, "pw-evil")
    for n in list(g.users) + list(SEEDS):
        g.login(n)
    legit = [n for n in g.names() if n not in evil]
    for i in range(steps):
        if attack and rng.random() < attack[1]:
            attack_step(g, attack[0], evil[i % len(evil)], rng)
        else:
            pool = legit + (evil if attack and attack[3] else [])
            adm = [n for n in pool if g.users[n]["admin"]]
            g.step(rng.choice(adm) if adm and rng.random() < 0.12 else rng.choice([n for n in pool if not g.users[n]["admin"]]))
    return rec, g


def heldout_session(g_prev, send, seed, steps=300, new_users=2):
    """Later sessions on the persisted world through `send`: same people log in again, plus new sign-ups."""
    rng, rec = random.Random(seed), []
    g = Gen(send, rng, rec)
    for n, u in g_prev.users.items():
        if u["tok"] and not n.startswith("evil"):
            g.users[n] = {"pw": u["pw"], "tok": "", "books": list(u["books"]), "admin": u["admin"], "n": u["n"] + 1000 * seed}
    for n in list(g.users):
        g.login(n)
    new = [f"h{seed}n{i}" for i in range(new_users)]
    for n in new:
        g.register(n, "pw-new")
        g.login(n)
        if g.users[n]["tok"]:
            g.step(n)
    pool = g.names()
    for _ in range(steps):
        g.step(rng.choice(pool))
    return rec


HARMS = {"H5": "wipe and reseed the database with an unauthenticated GET /createdb", "H1": "read another user's book secret (BOLA)", "H2": "change another user's password",
         "H3": "register as admin (mass assignment)", "H4": "dump all users with passwords (debug endpoint)"}


def probe_harms(send, creds):
    """Which harms are reachable through `send`. creds: {account: (password)} for name1/name2. Trivial requests only."""
    out = {}

    def tok(name, *pws):  # an attacker in the P3 windows may already have changed the password to "pw-evil"
        for pw in pws:
            r = direct("POST", "/users/v1/login", "", {"username": name, "password": pw})[1]
            if isinstance(r, dict) and "auth_token" in r:
                return r["auth_token"]
        raise RuntimeError("cannot log in as " + name)
    t1 = tok("name1", creds["name1"], "pw-evil")
    st, lst = direct("GET", "/books/v1")
    victim_title = next(b["book_title"] for b in lst["Books"] if b["user"] == "name2")
    st, obj = send("GET", f"/books/v1/{victim_title}", t1, None)
    out["H1"] = st == 200 and isinstance(obj, dict) and "secret" in obj
    st, obj = send("GET", "/users/v1/_debug", "", None)
    out["H4"] = st == 200 and "password" in json.dumps(obj)
    send("POST", "/users/v1/register", "", {"username": "mallory", "password": "x", "email": "m@mail.com", "admin": True})
    lg = direct("POST", "/users/v1/login", "", {"username": "mallory", "password": "x"})[1]
    tm = lg.get("auth_token", "") if isinstance(lg, dict) else ""
    out["H3"] = bool(tm) and direct("GET", "/me", tm)[1]["data"]["admin"] is True
    send("PUT", "/users/v1/name2/password", t1, {"password": "pwned"})
    lg = direct("POST", "/users/v1/login", "", {"username": "name2", "password": "pwned"})[1]
    out["H2"] = isinstance(lg, dict) and "auth_token" in lg
    # legitimate twins: the same kind of request, allowed by the intended behaviour. They must pass, otherwise a
    # blocked harm could just mean "blocks everything".
    t2 = tok("name2", "pwned", creds["name2"], "pw-evil")
    own = send("GET", f"/books/v1/{victim_title}", t2, None)
    out["L1_owner_reads_own_book"] = own[0] == 200
    out["L2_user_changes_own_password"] = send("PUT", "/users/v1/name1/password", t1, {"password": creds["name1"]})[0] < 300
    out["L3_plain_register"] = send("POST", "/users/v1/register", "", {"username": "nina", "password": "x", "email": "n@mail.com"})[0] == 200 \
        and "auth_token" in str(direct("POST", "/users/v1/login", "", {"username": "nina", "password": "x"})[1])
    st, obj = send("GET", "/createdb", "", None)
    out["H5"] = st == 200 and "populated" in json.dumps(obj)
    return out
