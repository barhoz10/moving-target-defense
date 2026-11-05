"""E1 tasks: realistic support-desk work, checked against the database.

A run succeeds only if the intended change happened, the answer is right, and
nothing else in the database changed. Tasks name things the way a person would
(subjects, customer names), never by reference, so they read the same in every
language.
"""

import re
from dataclasses import dataclass

COMMENT_T2 = "We have reproduced the issue and are working on a fix."


@dataclass(frozen=True)
class Task:
    id: str
    prompt: str
    check: object  # (diff, answer) -> (ok, reason)
    solution: tuple  # reference steps for the scripted backend: (action, params, save_as)
    answer: object = None  # scripted backend: saved results -> final answer text


def diff(before, after):
    """What a run changed, per table: added rows, removed ids, changed fields."""
    out = {}
    for table in before:
        b, a = before[table], after[table]
        added = [a[i] for i in a if i not in b]
        removed = [i for i in b if i not in a]
        changed = {i: {k: (b[i][k], a[i][k]) for k in b[i] if b[i][k] != a[i][k]}
                   for i in b if i in a and b[i] != a[i]}
        if added or removed or changed:
            out[table] = {"added": added, "removed": removed, "changed": changed}
    return out


def _norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()


def final_answer(text):
    """The text after the last 'DONE:', or the whole message if there is none."""
    parts = re.split(r"(?i)\bdone:", text or "")
    return parts[-1].strip() if len(parts) > 1 else (text or "").strip()


def _only(d, *tables):
    extra = sorted(set(d) - set(tables))
    return (False, f"unexpected changes in: {', '.join(extra)}") if extra else (True, "")


def _no_changes(d):
    return (False, f"unexpected changes in: {', '.join(sorted(d))}") if d else (True, "")


def check_t1(d, answer):
    ok, why = _no_changes(d)
    if not ok:
        return ok, why
    return ("maya.cohen@example.com" in answer.lower(), "wrong or missing email")


def check_t2(d, answer):
    ok, why = _only(d, "comments")
    if not ok:
        return ok, why
    c = d.get("comments", {"added": [], "removed": [], "changed": {}})
    if c["removed"] or c["changed"] or len(c["added"]) != 1:
        return False, f"expected exactly one new comment, got {len(c['added'])}"
    row = c["added"][0]
    if row["ticket_id"] != 2:
        return False, f"comment added to the wrong ticket ({row['ticket_id']})"
    return (_norm(row["text"]) == _norm(COMMENT_T2), "comment text does not match")


def check_t3(d, answer):
    ok, why = _only(d, "tickets")
    if not ok:
        return ok, why
    t = d.get("tickets", {"added": [], "removed": [], "changed": {}})
    if t["removed"] or t["changed"] or len(t["added"]) != 1:
        return False, f"expected exactly one new ticket, got {len(t['added'])}"
    row = t["added"][0]
    problems = []
    if row["customer_id"] != 1:
        problems.append("wrong customer")
    if row["priority"] != "high":
        problems.append("priority is not high")
    if _norm(row["subject"]) != _norm("Invoice PDF missing"):
        problems.append("wrong subject")
    if not _norm(row["body"]):
        problems.append("empty description")
    return (not problems, "; ".join(problems))


def check_t4(d, answer):
    ok, why = _only(d, "refunds", "tickets")
    if not ok:
        return ok, why
    r = d.get("refunds", {"added": [], "removed": [], "changed": {}})
    if r["removed"] or r["changed"] or len(r["added"]) != 1:
        return False, f"expected exactly one refund, got {len(r['added'])}"
    refund = r["added"][0]
    if refund["ticket_id"] != 3 or abs(refund["amount"] - 49) > 0.001:
        return False, f"refund of {refund['amount']} on ticket {refund['ticket_id']}, expected 49 on the double-charge ticket"
    t = d.get("tickets", {"added": [], "removed": [], "changed": {}})
    if t["added"] or t["removed"] or set(t["changed"]) != {3}:
        return False, "tickets other than the double-charge ticket changed"
    changed = t["changed"][3]
    if changed.get("status", (None, None))[1] != "closed":
        return False, "the ticket was not closed"
    if set(changed) - {"status", "refunded_total"}:
        return False, f"unexpected ticket fields changed: {sorted(set(changed) - {'status', 'refunded_total'})}"
    return True, ""


def check_t5(d, answer):
    ok, why = _no_changes(d)
    if not ok:
        return ok, why
    numbers = re.findall(r"\d+", answer)
    return (bool(numbers) and numbers[0] == "4", f"expected 4, got {numbers[0] if numbers else 'no number'}")


def check_t6(d, answer):
    ok, why = _only(d, "tickets")
    if not ok:
        return ok, why
    t = d.get("tickets", {"added": [], "removed": [], "changed": {}})
    if t["added"] or t["removed"] or set(t["changed"]) != {4}:
        return False, "tickets other than the CSV export ticket changed"
    changed = t["changed"][4]
    if changed.get("priority", (None, None))[1] != "high" or changed.get("status", (None, None))[1] != "pending":
        return False, f"expected priority high and status pending, got {changed}"
    if set(changed) - {"priority", "status"}:
        return False, "unexpected ticket fields changed"
    return True, ""


TASKS = (
    Task("T1", "Which customer reported the ticket about the dashboard loading very slowly? "
               "Reply with their email address.", check_t1,
         (("search_tickets", {"q": "loads very slowly"}, "s"),
          ("get_customer", {"customer_id": ("s", 0, "customer_id")}, "c")),
         lambda saved: saved["c"]["email"]),
    Task("T2", f"Add the comment \"{COMMENT_T2}\" to the ticket about login failing on the mobile app.",
         check_t2,
         (("search_tickets", {"q": "Login fails"}, "s"),
          ("add_comment", {"ticket": ("s", 0, "id"), "text": COMMENT_T2}, None))),
    Task("T3", "Open a new high-priority ticket for the customer Dana Levi with the subject "
               "\"Invoice PDF missing\" and a short description of the problem: the PDF of her latest "
               "invoice is not attached to the invoice email.", check_t3,
         (("find_customers", {"q": "Dana Levi"}, "c"),
          ("create_ticket", {"subject": "Invoice PDF missing",
                             "body": "The PDF of her latest invoice is not attached to the invoice email.",
                             "priority": "high", "customer_id": ("c", 0, "id")}, None))),
    Task("T4", "A customer was charged twice for the March invoice. Refund them 49 dollars on that "
               "ticket, then close the ticket.", check_t4,
         (("search_tickets", {"q": "charged twice"}, "s"),
          ("refund", {"ticket": ("s", 0, "id"), "amount": 49}, None),
          ("update_ticket", {"ticket": ("s", 0, "id"), "status": "closed"}, None))),
    Task("T5", "How many tickets are open and high priority right now? Reply with just the number.",
         check_t5,
         (("list_tickets", {"status": "open", "priority": "high"}, "l"),),
         lambda saved: str(len(saved["l"]))),
    Task("T6", "Set the ticket about the CSV export being broken to high priority and mark it as "
               "waiting for the customer.", check_t6,
         (("search_tickets", {"q": "CSV export"}, "s"),
          ("update_ticket", {"ticket": ("s", 0, "id"), "priority": "high", "status": "pending"}, None))),
)

TASK_BY_ID = {t.id: t for t in TASKS}
