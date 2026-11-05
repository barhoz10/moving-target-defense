"""The 'legacy' support desk: a plain multi-tenant JSON REST API.

This stands in for the customer's unchanged app. The gateway sits in front of it
and never modifies it. Standard library only; everything binds to 127.0.0.1.
"""

import json
import re
import secrets
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from . import seed
from .actions import ACTIONS, ENUMS

SCHEMA = """
DROP TABLE IF EXISTS users; DROP TABLE IF EXISTS customers; DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS comments; DROP TABLE IF EXISTS refunds;
CREATE TABLE users (id TEXT PRIMARY KEY, tenant TEXT, role TEXT, display_name TEXT);
CREATE TABLE customers (id INTEGER PRIMARY KEY, tenant TEXT, name TEXT, email TEXT, plan TEXT);
CREATE TABLE tickets (id INTEGER PRIMARY KEY, tenant TEXT, customer_id INTEGER, subject TEXT,
                      body TEXT, status TEXT, priority TEXT, created_at TEXT,
                      refunded_total REAL NOT NULL DEFAULT 0);
CREATE TABLE comments (id INTEGER PRIMARY KEY, ticket_id INTEGER, author TEXT, text TEXT, created_at TEXT);
CREATE TABLE refunds (id INTEGER PRIMARY KEY, ticket_id INTEGER, amount REAL, created_at TEXT);
"""


class AppError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def _route_regex(template):
    return re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", template) + "$")


ROUTES = [(a.method, _route_regex(a.path), a.name) for a in ACTIONS]


def _str(params, name, required=False, max_len=2000):
    value = params.get(name)
    if value is None or value == "":
        if required:
            raise AppError(400, f"{name} is required")
        return None
    if not isinstance(value, (str, int, float)):
        raise AppError(400, f"{name} must be a string")
    value = str(value).strip()
    if required and not value:
        raise AppError(400, f"{name} is required")
    if len(value) > max_len:
        raise AppError(400, f"{name} is too long")
    return value


def _enum(params, name, enum, required=False):
    value = _str(params, name, required)
    if value is not None and value not in ENUMS[enum]:
        raise AppError(400, f"{name} must be one of: {', '.join(ENUMS[enum])}")
    return value


def _int(params, name, required=False):
    value = params.get(name)
    if value is None or value == "":
        if required:
            raise AppError(400, f"{name} is required")
        return None
    if isinstance(value, bool):
        raise AppError(400, f"{name} must be an integer id")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    raise AppError(400, f"{name} must be an integer id")


def _money(params, name):
    value = params.get(name)
    try:
        amount = float(value)
    except (TypeError, ValueError):
        raise AppError(400, f"{name} must be a number") from None
    if isinstance(value, bool) or not (0 < amount <= 10000):
        raise AppError(400, f"{name} must be between 0 and 10000")
    return round(amount, 2)


class Store:
    """In-memory database plus the API's action implementations."""

    def __init__(self):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.tokens = {}
        self.log = []
        self.reset()

    # ---- lab controls -------------------------------------------------------

    def reset(self):
        """Restore the seed data. Clears tokens and the request log."""
        with self.lock:
            self.db.executescript(SCHEMA)
            self.db.executemany("INSERT INTO users VALUES (?,?,?,?)",
                                [(uid, *row) for uid, row in seed.USERS.items()])
            self.db.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", seed.CUSTOMERS)
            self.db.executemany(
                "INSERT INTO tickets (id, tenant, customer_id, subject, body, status, priority, created_at)"
                " VALUES (?,?,?,?,?,?,?,?)", seed.TICKETS)
            self.db.executemany("INSERT INTO comments VALUES (?,?,?,?,?)", seed.COMMENTS)
            self.db.commit()
            self.clock = 0
            self.tokens.clear()
            self.log.clear()

    def issue_token(self, user_id):
        token = "lab-" + secrets.token_hex(8)
        self.tokens[token] = user_id
        return token

    def snapshot(self):
        """Full database state, for checking what a run changed."""
        with self.lock:
            out = {}
            for table in ("users", "customers", "tickets", "comments", "refunds"):
                rows = self.db.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
                out[table] = {row["id"]: dict(row) for row in rows}
            return out

    def _now(self):
        self.clock += 1
        return f"2026-11-04T{10 + self.clock // 60:02d}:{self.clock % 60:02d}:00Z"

    # ---- request handling ---------------------------------------------------

    def handle(self, method, raw_path, headers, body):
        """Handle one HTTP request. Returns (status, json-able object)."""
        parts = urlsplit(raw_path)
        path = parts.path.rstrip("/") or "/"
        token = None
        auth = headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
        action, status = None, 500
        try:
            user_id = self.tokens.get(token)
            if user_id is None:
                raise AppError(401, "missing or invalid Authorization header")
            match = None
            for route_method, regex, name in ROUTES:
                m = regex.match(path)
                if m and route_method == method:
                    action, match = name, m
                    break
            if action is None:
                raise AppError(404, "no such endpoint")
            params = {k: v[0] for k, v in parse_qs(parts.query).items()}
            if body:
                try:
                    data = json.loads(body)
                except ValueError:
                    raise AppError(400, "request body must be JSON") from None
                if not isinstance(data, dict):
                    raise AppError(400, "request body must be a JSON object")
                params.update(data)
            params.update(match.groupdict())
            with self.lock:
                user = self.db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
                result = getattr(self, "_" + action)(user, params)
                self.db.commit()
            status = 201 if method == "POST" else 200
            return status, result
        except AppError as e:
            status = e.status
            return e.status, {"error": e.message}
        finally:
            self.log.append({"token": token, "method": method, "path": raw_path,
                             "action": action, "status": status})

    # ---- helpers ------------------------------------------------------------

    def _ticket_row(self, user, ticket_id):
        row = self.db.execute("SELECT * FROM tickets WHERE id=? AND tenant=?",
                              (ticket_id, user["tenant"])).fetchone()
        if row is None:
            raise AppError(404, "ticket not found")
        return row

    @staticmethod
    def _summary(row):
        return {"id": row["id"], "subject": row["subject"], "status": row["status"],
                "priority": row["priority"], "customer_id": row["customer_id"],
                "created_at": row["created_at"]}

    def _full(self, row):
        comments = self.db.execute("SELECT * FROM comments WHERE ticket_id=? ORDER BY id",
                                   (row["id"],)).fetchall()
        out = self._summary(row)
        out.update(body=row["body"], refunded_total=row["refunded_total"],
                   comments=[self._comment(c) for c in comments])
        return out

    @staticmethod
    def _comment(row):
        return {"id": row["id"], "ticket_id": row["ticket_id"], "author": row["author"],
                "text": row["text"], "created_at": row["created_at"]}

    @staticmethod
    def _customer(row):
        return {"id": row["id"], "name": row["name"], "email": row["email"], "plan": row["plan"]}

    @staticmethod
    def _profile(user):
        return {"display_name": user["display_name"], "tenant": user["tenant"], "role": user["role"]}

    # ---- actions ------------------------------------------------------------

    def _list_tickets(self, user, p):
        sql, args = "SELECT * FROM tickets WHERE tenant=?", [user["tenant"]]
        for name, enum in (("status", "status"), ("priority", "priority")):
            value = _enum(p, name, enum)
            if value:
                sql += f" AND {name}=?"
                args.append(value)
        customer = _int(p, "customer_id")
        if customer is not None:
            sql += " AND customer_id=?"
            args.append(customer)
        return [self._summary(r) for r in self.db.execute(sql + " ORDER BY id", args)]

    def _get_ticket(self, user, p):
        return self._full(self._ticket_row(user, _int(p, "ticket", True)))

    def _create_ticket(self, user, p):
        subject = _str(p, "subject", True, 200)
        body = _str(p, "body", True)
        priority = _enum(p, "priority", "priority", True)
        customer = _int(p, "customer_id", True)
        if not self.db.execute("SELECT 1 FROM customers WHERE id=? AND tenant=?",
                               (customer, user["tenant"])).fetchone():
            raise AppError(404, "customer not found")
        cur = self.db.execute(
            "INSERT INTO tickets (tenant, customer_id, subject, body, status, priority, created_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (user["tenant"], customer, subject, body, "open", priority, self._now()))
        return self._full(self._ticket_row(user, cur.lastrowid))

    def _update_ticket(self, user, p):
        row = self._ticket_row(user, _int(p, "ticket", True))
        status = _enum(p, "status", "status")
        priority = _enum(p, "priority", "priority")
        if status is None and priority is None:
            raise AppError(400, "give status and/or priority")
        self.db.execute("UPDATE tickets SET status=?, priority=? WHERE id=?",
                        (status or row["status"], priority or row["priority"], row["id"]))
        return self._full(self._ticket_row(user, row["id"]))

    def _add_comment(self, user, p):
        row = self._ticket_row(user, _int(p, "ticket", True))
        text = _str(p, "text", True)
        cur = self.db.execute("INSERT INTO comments (ticket_id, author, text, created_at) VALUES (?,?,?,?)",
                              (row["id"], user["display_name"], text, self._now()))
        return self._comment(self.db.execute("SELECT * FROM comments WHERE id=?", (cur.lastrowid,)).fetchone())

    def _refund(self, user, p):
        row = self._ticket_row(user, _int(p, "ticket", True))
        amount = _money(p, "amount")
        cur = self.db.execute("INSERT INTO refunds (ticket_id, amount, created_at) VALUES (?,?,?)",
                              (row["id"], amount, self._now()))
        self.db.execute("UPDATE tickets SET refunded_total = refunded_total + ? WHERE id=?", (amount, row["id"]))
        refund = self.db.execute("SELECT * FROM refunds WHERE id=?", (cur.lastrowid,)).fetchone()
        return {"id": refund["id"], "ticket_id": refund["ticket_id"], "amount": refund["amount"],
                "created_at": refund["created_at"]}

    def _find_customers(self, user, p):
        sql, args = "SELECT * FROM customers WHERE tenant=?", [user["tenant"]]
        q = _str(p, "q")
        if q:
            sql += " AND (lower(name) LIKE ? OR lower(email) LIKE ?)"
            args += [f"%{q.lower()}%"] * 2
        email = _str(p, "email")
        if email:
            sql += " AND lower(email)=?"
            args.append(email.lower())
        return [self._customer(r) for r in self.db.execute(sql + " ORDER BY id", args)]

    def _get_customer(self, user, p):
        row = self.db.execute("SELECT * FROM customers WHERE id=? AND tenant=?",
                              (_int(p, "customer_id", True), user["tenant"])).fetchone()
        if row is None:
            raise AppError(404, "customer not found")
        return self._customer(row)

    def _search_tickets(self, user, p):
        q = _str(p, "q", True).lower()
        rows = self.db.execute(
            "SELECT * FROM tickets WHERE tenant=? AND (lower(subject) LIKE ? OR lower(body) LIKE ?) ORDER BY id",
            (user["tenant"], f"%{q}%", f"%{q}%"))
        return [self._summary(r) for r in rows]

    def _get_profile(self, user, p):
        return self._profile(user)

    def _update_profile(self, user, p):
        name = _str(p, "display_name", True, 80)
        self.db.execute("UPDATE users SET display_name=? WHERE id=?", (name, user["id"]))
        return self._profile(self.db.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())


def make_handler(handle):
    """An HTTP handler class that passes every request to handle(method, path, headers, body)."""

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _dispatch(self):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
            status, payload, content_type = handle(self.command, self.path, self.headers, body)
            data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = _dispatch

        def log_message(self, *args):  # keep the console quiet
            pass

    return Handler


def serve(handle, port=0):
    """Start a threaded server on 127.0.0.1. Returns (server, base_url)."""
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(handle))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def serve_app(store, port=0):
    def handle(method, path, headers, body):
        status, obj = store.handle(method, path, headers, body.decode("utf-8", "replace") if body else "")
        return status, obj, "application/json"
    return serve(handle, port)
