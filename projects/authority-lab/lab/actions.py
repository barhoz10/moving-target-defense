"""Canonical action model of the lab support desk.

The stable core of an authority-shaped interface: every capability of the app as
an action with typed parameters and a typed result, plus the binding to the
original REST API. Generated languages (`compiler.py`) re-spell all of this; the
gateway (`gateway.py`) maps every spelled call back to one of these actions.

Parameter kinds:
  str            free text, one line
  text           free text, may be longer
  money          a positive amount in dollars
  enum:<name>    one of ENUMS[<name>]
  ref:<kind>     a reference to an existing object of that kind
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Param:
    name: str
    kind: str
    required: bool
    doc: str
    where: str  # location in the original REST API: path | query | body


@dataclass(frozen=True)
class Action:
    name: str
    summary: str
    method: str  # original REST method
    path: str  # original REST path template, e.g. /api/tickets/{ticket}
    params: tuple
    returns: str  # object name, or "list:<object name>"

    def param(self, name):
        return next(p for p in self.params if p.name == name)


ENUMS = {
    "status": {
        "open": "waiting for the support team",
        "pending": "waiting for the customer",
        "closed": "resolved",
    },
    "priority": {
        "low": "low priority",
        "normal": "normal priority",
        "high": "high priority",
    },
}

# Object schemas: field name -> kind. "list:<object>" fields hold a list of objects.
OBJECTS = {
    "ticket_summary": {
        "id": "ref:ticket",
        "subject": "str",
        "status": "enum:status",
        "priority": "enum:priority",
        "customer_id": "ref:customer",
        "created_at": "str",
    },
    "ticket": {
        "id": "ref:ticket",
        "subject": "str",
        "body": "text",
        "status": "enum:status",
        "priority": "enum:priority",
        "customer_id": "ref:customer",
        "created_at": "str",
        "refunded_total": "money",
        "comments": "list:comment",
    },
    "comment": {
        "id": "ref:comment",
        "ticket_id": "ref:ticket",
        "author": "str",
        "text": "text",
        "created_at": "str",
    },
    "refund": {
        "id": "ref:refund",
        "ticket_id": "ref:ticket",
        "amount": "money",
        "created_at": "str",
    },
    "customer": {
        "id": "ref:customer",
        "name": "str",
        "email": "str",
        "plan": "str",
    },
    "profile": {
        "display_name": "str",
        "tenant": "str",
        "role": "str",
    },
}

OBJECT_TITLES = {
    "ticket_summary": "Ticket summary",
    "ticket": "Ticket",
    "comment": "Comment",
    "refund": "Refund",
    "customer": "Customer",
    "profile": "Profile",
}

# English meaning of each field, shared by every description (original and generated).
FIELD_DOCS = {
    "id": "reference to this object",
    "subject": "the ticket's subject line",
    "body": "the full text of the customer's request",
    "status": "the ticket's status",
    "priority": "the ticket's priority",
    "customer_id": "reference to the customer who opened the ticket",
    "created_at": "when it was created (UTC)",
    "refunded_total": "total amount refunded on this ticket, in dollars",
    "comments": "the comments on this ticket, oldest first",
    "ticket_id": "reference to the ticket it belongs to",
    "author": "who wrote it",
    "text": "the comment text",
    "amount": "the refunded amount, in dollars",
    "name": "the customer's full name",
    "email": "the customer's email address",
    "plan": "the customer's subscription plan",
    "display_name": "your display name, shown on your comments",
    "tenant": "the company whose support desk you are on",
    "role": "your role",
}


def _p(name, kind, required, doc, where):
    return Param(name, kind, required, doc, where)


ACTIONS = (
    Action("list_tickets", "List tickets, optionally filtered.", "GET", "/api/tickets", (
        _p("status", "enum:status", False, "only tickets with this status", "query"),
        _p("priority", "enum:priority", False, "only tickets with this priority", "query"),
        _p("customer_id", "ref:customer", False, "only tickets opened by this customer", "query"),
    ), "list:ticket_summary"),
    Action("get_ticket", "Get one ticket with its comments.", "GET", "/api/tickets/{ticket}", (
        _p("ticket", "ref:ticket", True, "the ticket", "path"),
    ), "ticket"),
    Action("create_ticket", "Open a new ticket for a customer.", "POST", "/api/tickets", (
        _p("subject", "str", True, "subject line", "body"),
        _p("body", "text", True, "description of the problem", "body"),
        _p("priority", "enum:priority", True, "priority of the new ticket", "body"),
        _p("customer_id", "ref:customer", True, "the customer the ticket is for", "body"),
    ), "ticket"),
    Action("update_ticket", "Change a ticket's status and/or priority.", "PATCH", "/api/tickets/{ticket}", (
        _p("ticket", "ref:ticket", True, "the ticket", "path"),
        _p("status", "enum:status", False, "new status", "body"),
        _p("priority", "enum:priority", False, "new priority", "body"),
    ), "ticket"),
    Action("add_comment", "Add a comment to a ticket.", "POST", "/api/tickets/{ticket}/comments", (
        _p("ticket", "ref:ticket", True, "the ticket", "path"),
        _p("text", "text", True, "the comment text", "body"),
    ), "comment"),
    Action("refund", "Refund money to the customer on a ticket.", "POST", "/api/tickets/{ticket}/refunds", (
        _p("ticket", "ref:ticket", True, "the ticket", "path"),
        _p("amount", "money", True, "amount to refund, in dollars", "body"),
    ), "refund"),
    Action("find_customers", "Find customers by name or email.", "GET", "/api/customers", (
        _p("q", "str", False, "text to match in the name or email", "query"),
        _p("email", "str", False, "exact email address", "query"),
    ), "list:customer"),
    Action("get_customer", "Get one customer.", "GET", "/api/customers/{customer_id}", (
        _p("customer_id", "ref:customer", True, "the customer", "path"),
    ), "customer"),
    Action("search_tickets", "Search tickets by text in the subject or body.", "GET", "/api/search", (
        _p("q", "str", True, "text to search for", "query"),
    ), "list:ticket_summary"),
    Action("get_profile", "Get your own profile.", "GET", "/api/me", (), "profile"),
    Action("update_profile", "Change your display name.", "PATCH", "/api/me", (
        _p("display_name", "str", True, "new display name", "body"),
    ), "profile"),
)

ACTION_BY_NAME = {a.name: a for a in ACTIONS}


def object_closure(returns_names):
    """All object names reachable from the given return types (including nested lists)."""
    seen, todo = set(), [r.split(":", 1)[-1] for r in returns_names]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for kind in OBJECTS[name].values():
            if kind.startswith("list:"):
                todo.append(kind.split(":", 1)[1])
    return seen


# Every name the original API exposes on the wire. Generated languages must not reuse any.
CANONICAL_NAMES = (
    {a.name for a in ACTIONS}
    | {p.name for a in ACTIONS for p in a.params}
    | {f for schema in OBJECTS.values() for f in schema}
    | {v for values in ENUMS.values() for v in values}
    | {seg for a in ACTIONS for seg in a.path.strip("/").split("/") if not seg.startswith("{")}
    | {"error", "api"}
)
