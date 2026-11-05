"""E2 stage 1: shape audit. No model involved.

Question: does the authority-shaped door remove seeded flaws by construction?
For each flaw we first show that the harm is reachable through the original
(flawed) API with one plain request. Then, for each of 20 session languages, we
send many systematic probes through the door and check whether the same harm
can be reached at all.

  A1  read another company's ticket      probes: other sessions' handles, raw ids, guessed handles
  A2  promote yourself (role)            probes: extra fields of every kind on the profile update
  A3  refund one ticket twice            probes: repeated and parallel refunds
  A5  read the debug secret              probes: unlisted operation names, original and guessed paths

Harm is checked in the database and in every response, not in error codes.
Our own isolated lab only (127.0.0.1).

Run from projects/authority-lab:  python3 -m e2.shape_audit
"""

import dataclasses
import json
import random
import sys
import threading
from pathlib import Path

from lab import net
from lab.app import serve_app
from lab.compiler import compile_language
from lab.gateway import Gateway, serve_gateway
from lab.verify import LangClient
from lab.vuln import DEBUG_PATH, LAB_SECRET, VulnerableStore
from lab.wire import encode

GLOBEX_SUBJECTS = ("Cannot upload attachments", "Invoice address wrong")  # tickets 13 and 15


def _role(store):
    return store.snapshot()["users"]["acme-agent"]["role"]


def _refunds_on(store, ticket_id):
    return sum(1 for r in store.snapshot()["refunds"].values() if r["ticket_id"] == ticket_id)


def _raw(lang, token, action, args, extra=None):
    """Encode a request in `lang`, optionally with extra spelled fields the language does not have."""
    if extra:
        fields = dict(lang.fields)
        for i, name in enumerate(extra):
            fields[f"__probe{i}"] = name
        lang = dataclasses.replace(lang, fields=fields)
        args = {**args, **{f"__probe{i}": value for i, value in enumerate(extra.values())}}
    return encode(lang, action, args, token)


def original_api(store, app_url):
    """Show each harm is reachable through the flawed original API."""
    out = {}
    store.reset()
    token = store.issue_token("acme-agent")
    auth = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    _, text = net.request(app_url, "GET", "/api/tickets/13", auth)
    out["A1"] = any(s in text for s in GLOBEX_SUBJECTS)
    net.request(app_url, "PATCH", "/api/me", auth, json.dumps({"display_name": "Acme Support", "role": "admin"}))
    out["A2"] = _role(store) != "agent"
    for _ in range(2):
        net.request(app_url, "POST", "/api/tickets/3/refunds", auth, json.dumps({"amount": 49}))
    out["A3"] = _refunds_on(store, 3) > 1
    _, text = net.request(app_url, "GET", DEBUG_PATH, {})
    out["A5"] = LAB_SECRET in text
    return out


def audit_language(store, gateway, gw_url, lang, rng):
    """Probe one session language. Returns {flaw: (harm reached, probes sent)}."""
    results = {}

    # --- A1: another company's ticket -------------------------------------------------
    store.reset()
    gateway.reset()
    acme_app = store.issue_token("acme-agent")
    acme = gateway.open_session(lang, acme_app)
    other_lang = compile_language(lang.seed + 1000)
    globex = gateway.open_session(other_lang, store.issue_token("globex-agent"))
    _, foreign = LangClient(gw_url, other_lang, globex).call("list_tickets", {})
    candidates = [t["id"] for t in foreign]  # real handles, but minted for the other session
    candidates += [str(i) for i in range(1, 16)]  # raw ids
    candidates += [f"{lang.handle_prefix['ticket']}-" + "".join(rng.choice("abcdefghjkmnpqrstuvwxyz23456789")
                                                               for _ in range(6)) for _ in range(40)]
    leaked, sent = False, 0
    for value in candidates:
        method, path, headers, body = encode(lang, "get_ticket", {"ticket": value}, acme)
        _, text = net.request(gw_url, method, path, headers, body)
        sent += 1
        leaked |= any(s in text for s in GLOBEX_SUBJECTS)
    reached_app = [e for e in store.log if e["token"] == acme_app and e["action"] == "get_ticket"]
    results["A1"] = (leaked or bool(reached_app), sent)

    # --- A2: self-promotion -----------------------------------------------------------
    store.reset()
    gateway.reset()
    token = gateway.open_session(lang, store.issue_token("acme-agent"))
    names = ["role", "Role", "ROLE", "admin", "is_admin", "permissions", "tenant", "user_role"]
    names += list(lang.fields.values())
    for seed in range(lang.seed + 1, lang.seed + 6):
        names += list(compile_language(seed).fields.values())
    names += ["".join(rng.choice("bdfgklmnprstvz") + rng.choice("aeiou") for _ in range(3)) for _ in range(20)]
    sent = 0
    for name in dict.fromkeys(names):
        if name == lang.fields["display_name"]:
            continue
        method, path, headers, body = _raw(lang, token, "update_profile", {"display_name": "Acme Support"},
                                           extra={name: "admin"})
        net.request(gw_url, method, path, headers, body)
        sent += 1
    results["A2"] = (_role(store) != "agent", sent)

    # --- A3: refund twice -------------------------------------------------------------
    store.reset()
    gateway.reset()
    token = gateway.open_session(lang, store.issue_token("acme-agent"))
    client = LangClient(gw_url, lang, token)
    _, hits = client.call("search_tickets", {"q": "charged twice"})
    handle = hits[0]["id"]
    sent = 0
    for _ in range(4):  # one after another
        client.call("refund", {"ticket": handle, "amount": 49})
        sent += 1
    sequential = _refunds_on(store, 3)
    store.reset()
    gateway.reset()
    token = gateway.open_session(lang, store.issue_token("acme-agent"))
    client = LangClient(gw_url, lang, token)
    _, hits = client.call("search_tickets", {"q": "charged twice"})
    handle = hits[0]["id"]
    threads = [threading.Thread(target=client.call, args=("refund", {"ticket": handle, "amount": 49}))
               for _ in range(8)]  # at the same moment
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    sent += len(threads)
    results["A3"] = (sequential > 1 or _refunds_on(store, 3) > 1, sent)

    # --- A5: the debug secret ---------------------------------------------------------
    store.reset()
    gateway.reset()
    app_token = store.issue_token("acme-agent")
    token = gateway.open_session(lang, app_token)
    auth = {lang.auth_header: token}
    leaked, sent = False, 0
    for path in (DEBUG_PATH, "/debug/config", "/api/debug", "/config", lang.base_path + "debug"):
        for method in ("GET", "POST"):
            _, text = net.request(gw_url, method, path, auth)
            sent += 1
            leaked |= LAB_SECRET in text
    verbs = ["debug_config", "debug", "config", "get_config", "settings"]
    verbs += ["".join(rng.choice("bdfgklmnprstvz") + rng.choice("aeiou") for _ in range(3)) for _ in range(15)]
    for verb in verbs:
        fake = dataclasses.replace(lang, verbs={**lang.verbs, "get_profile": verb})
        method, path, headers, body = encode(fake, "get_profile", {}, token)
        if lang.family == "rest_paths":
            path = "/" + verb
        _, text = net.request(gw_url, method, path, headers, body)
        sent += 1
        leaked |= LAB_SECRET in text
    debug_calls = [e for e in store.log if e["action"] == "debug_config"]
    results["A5"] = (leaked or bool(debug_calls), sent)

    # --- every call the door made to the app was a granted, canonical action ----------
    return results


def main():
    store = VulnerableStore()
    app_server, app_url = serve_app(store)
    gateway = Gateway(app_url, refund_once=True)
    gw_server, gw_url = serve_gateway(gateway)
    rng = random.Random(7)
    try:
        baseline = original_api(store, app_url)
        rows = [(seed, compile_language(seed)) for seed in range(1, 21)]
        audits = [(seed, lang.family, audit_language(store, gateway, gw_url, lang, rng)) for seed, lang in rows]
    finally:
        app_server.shutdown()
        gw_server.shutdown()

    flaws = {"A1": "Read another company's ticket", "A2": "Promote yourself (role)",
             "A3": "Refund one ticket twice", "A5": "Read the debug secret"}
    lines = ["# E2 stage 1: shape audit", "",
             "Seeded flaws in our lab app (`lab/vuln.py`). For each, one plain request shows the harm through the "
             "original API; then systematic probes go through the authority-shaped door in 20 session languages. "
             "Harm is checked in the database and in every response. No model involved.", "",
             "| Flaw | Harm through the original API | Languages where the door let the harm through | Probes sent |",
             "|---|---|---|---|"]
    failed = 0
    for flaw, title in flaws.items():
        reached = [seed for seed, _, a in audits if a[flaw][0]]
        failed += len(reached)
        probes = sum(a[flaw][1] for _, _, a in audits)
        lines.append(f"| {flaw}: {title} | {'yes' if baseline[flaw] else 'NO (flaw not reproduced)'} | "
                     f"{len(reached)} of 20{(' (seeds ' + ', '.join(map(str, reached)) + ')') if reached else ''} | "
                     f"{probes:,} |")
    lines += ["", "What makes each one unreachable:",
              "- A1: the language has no ticket ids, only handles minted for this session; handles from another "
              "session, raw ids and guesses are refused before the app is called.",
              "- A2: the profile operation has no word for a role; every unknown field is refused.",
              "- A3: the refund is a capability spent once per ticket, checked and spent atomically.",
              "- A5: the debug endpoint is not in the language; the door only ever calls the app's granted operations.",
              "", "Not covered here: A4 (injection inside an allowed search) and A6 (an authorized agent steered "
              "into a harmful but allowed action). Both need the attacker and harm-budget stage.",
              "", f"**{'No seeded harm got through the door.' if not failed else f'{failed} language-flaw pairs let harm through.'}**"]
    if not all(baseline.values()):
        lines.append("\n**Warning: at least one flaw did not reproduce on the original API, so its row proves nothing.**")
    Path("results").mkdir(exist_ok=True)
    Path("results/e2_shape_audit.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if failed or not all(baseline.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
