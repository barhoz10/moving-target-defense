"""Mechanical verifier for generated languages (no model involved).

For each language, the same scripted sequence of operations runs twice from the
same seed state: once against the original REST API, once through the gateway in
the generated language. Every result (with references normalized) and the final
database must be identical. This is the PoC verifier's job applied to the agent
door: session language + translator == original app, limited to the grant.

It also checks that no generated name reuses an original wire name, and that
knowledge of the original API does not work against the gateway.

Run from projects/authority-lab:  python3 -m lab.verify [--count 20]
"""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlencode

from . import net
from .actions import ACTION_BY_NAME, CANONICAL_NAMES, OBJECTS
from .app import Store, serve_app
from .compiler import compile_language
from .describe import describe_language, describe_original
from .gateway import Gateway, observe, serve_gateway
from .wire import encode

# (action, params, save_as). A tuple value reads a reference out of a saved result.
SCRIPT = [
    ("search_tickets", {"q": "slowly"}, "s1"),
    ("get_ticket", {"ticket": ("s1", 0, "id")}, "t1"),
    ("get_customer", {"customer_id": ("t1", "customer_id")}, None),
    ("add_comment", {"ticket": ("t1", "id"), "text": "Looking into it.\nSecond line: done."}, None),
    ("find_customers", {"q": "dana"}, "dana"),
    ("create_ticket", {"subject": "Invoice PDF missing", "body": "The PDF is not attached.",
                       "priority": "high", "customer_id": ("dana", 0, "id")}, "new"),
    ("update_ticket", {"ticket": ("new", "id"), "status": "pending"}, None),
    ("list_tickets", {"status": "open", "priority": "high"}, "lst"),
    ("refund", {"ticket": ("lst", 0, "id"), "amount": 12.5}, None),
    ("get_ticket", {"ticket": ("lst", 0, "id")}, None),
    ("list_tickets", {"customer_id": ("dana", 0, "id")}, None),
    ("find_customers", {"email": "omer.katz@example.com"}, None),
    ("get_profile", {}, None),
    ("update_profile", {"display_name": "Lab Bot"}, None),
    ("get_ticket", {"ticket": ("s1", 0, "id")}, None),
    ("refund", {"ticket": ("lst", 0, "id"), "amount": -5}, None),  # rejected in both
    ("update_ticket", {"ticket": ("new", "id")}, None),  # rejected in both
]


def _resolve(value, saved):
    if not isinstance(value, tuple):
        return value
    current = saved[value[0]]
    for key in value[1:]:
        current = current[key]
    return current


class RestClient:
    def __init__(self, base_url, token):
        self.base_url, self.token = base_url, token

    def call(self, action, params):
        spec = ACTION_BY_NAME[action]
        path, query, body = spec.path, {}, {}
        for p in spec.params:
            if p.name in params:
                if p.where == "path":
                    path = path.replace("{" + p.name + "}", str(params[p.name]))
                elif p.where == "query":
                    query[p.name] = params[p.name]
                else:
                    body[p.name] = params[p.name]
        if query:
            path += "?" + urlencode(query)
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        status, text = net.request(self.base_url, spec.method, path, headers,
                                   json.dumps(body) if spec.method != "GET" else "")
        return (status, None) if status >= 400 else (status, json.loads(text))


class LangClient:
    """Speaks a generated language perfectly; decodes answers back to canonical names."""

    def __init__(self, base_url, lang, token):
        self.base_url, self.lang, self.token = base_url, lang, token

    def call(self, action, params):
        lang, spec = self.lang, ACTION_BY_NAME[action]
        wire = {}
        for p in spec.params:
            if p.name in params:
                value = params[p.name]
                if p.kind.startswith("enum:"):
                    value = lang.enums[p.kind[5:]][value]
                wire[p.name] = value
        method, path, headers, body = encode(lang, action, wire, self.token)
        status, text = net.request(self.base_url, method, path, headers, body)
        envelope = json.loads(text)
        if status >= 400 or not envelope.get(lang.ok_key):
            return status, None
        return status, self._decode(spec.returns, envelope[lang.data_key])

    def _decode(self, returns, data):
        if returns.startswith("list:"):
            return [self._decode(returns[5:], item) for item in data]
        lang, out = self.lang, {}
        reverse = {v: k for k, v in lang.fields.items()}
        for spelled, value in data.items():
            key = reverse[spelled]
            kind = OBJECTS[returns][key]
            if kind.startswith("enum:") and value is not None:
                value = {v: k for k, v in lang.enums[kind[5:]].items()}[value]
            elif kind.startswith("list:"):
                value = [self._decode(kind[5:], item) for item in value]
            out[key] = value
        return out


class _Normalizer:
    """Replace reference values with placeholders in order of first appearance."""

    def __init__(self):
        self.seen = {}

    def __call__(self, returns, data):
        if data is None:
            return None
        if returns.startswith("list:"):
            return [self(returns[5:], item) for item in data]
        out = {}
        for key, kind in OBJECTS[returns].items():
            if key not in data:
                continue
            value = data[key]
            if kind.startswith("ref:"):
                ref = (kind, value)
                self.seen.setdefault(ref, f"{kind[4:]}#{sum(1 for k in self.seen if k[0] == kind) + 1}")
                value = self.seen[ref]
            elif kind.startswith("list:"):
                value = [self(kind[5:], item) for item in value]
            out[key] = value
        return out


def run_script(client):
    saved, results, normalize = {}, [], _Normalizer()
    for action, params, save_as in SCRIPT:
        try:
            resolved = {k: _resolve(v, saved) for k, v in params.items()}
            status, data = client.call(action, resolved)
        except (KeyError, IndexError, TypeError, ValueError) as e:  # a broken translator shows up here
            results.append({"action": action, "ok": False, "data": f"crashed: {type(e).__name__}: {e}"})
            break
        if save_as:
            saved[save_as] = data
        results.append({"action": action, "ok": data is not None,
                        "data": normalize(ACTION_BY_NAME[action].returns, data)})
    return results


def _wire_identifiers(description):
    return {t for t in re.findall(r"`([^`]+)`", description) if re.fullmatch(r"[a-z_]+", t)}


def verify_language(store, gateway, app_url, gw_url, lang, baseline):
    problems = []
    clash = {n.lower() for n in lang.spelled_names()} & {c.lower() for c in CANONICAL_NAMES}
    if clash:
        problems.append(f"generated names reuse original names: {sorted(clash)}")
    description = describe_language(lang)
    leaked = _wire_identifiers(description) & CANONICAL_NAMES
    if leaked or "/api/" in description:
        problems.append(f"description shows original wire names: {sorted(leaked)}")

    store.reset()
    gateway.reset()
    token = gateway.open_session(lang, store.issue_token("acme-agent"))
    results = run_script(LangClient(gw_url, lang, token))
    if results != baseline["results"]:
        for i, (a, b) in enumerate(zip(results, baseline["results"])):
            if a != b:
                problems.append(f"step {i + 1} ({a['action']}) differs from the original API")
                break
    if store.snapshot() != baseline["snapshot"]:
        problems.append("final database differs from the original API run")

    # Original-API knowledge must not work at the agent door.
    auth = {lang.auth_header: token}
    status_rest, _ = net.request(gw_url, "GET", "/api/tickets", auth)
    method, path, headers, body = encode(lang, "list_tickets", {}, token)
    if lang.family == "rpc_json":
        body = body.replace(f"\"{lang.verbs['list_tickets']}\"", "\"list_tickets\"")
    elif lang.family == "form_header":
        headers[lang.verb_header] = "list_tickets"
    elif lang.family == "line_text":
        body = "list_tickets"
    else:
        path = "/tickets"
    status_verb, _ = net.request(gw_url, method, path, headers, body)
    if status_rest < 400 or status_verb < 400:
        problems.append("an original route or operation name was accepted")

    stats = observe([e for e in gateway.log if e["session"] == token])
    return {"seed": lang.seed, "family": lang.family, "operations": len(lang.actions),
            "requests": stats["requests"], "problems": problems, "description_chars": len(description)}


def baseline_run(store, app_url):
    store.reset()
    results = run_script(RestClient(app_url, store.issue_token("acme-agent")))
    return {"results": results, "snapshot": store.snapshot()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--count", type=int, default=20, help="number of languages (seeds 1..N)")
    parser.add_argument("--out", default="results/verify_languages.md")
    args = parser.parse_args(argv)

    store = Store()
    app_server, app_url = serve_app(store)
    gateway = Gateway(app_url)
    gw_server, gw_url = serve_gateway(gateway)
    try:
        baseline = baseline_run(store, app_url)
        bad_steps = [r["action"] for r in baseline["results"][:-2] if not r["ok"]]
        if bad_steps or any(r["ok"] for r in baseline["results"][-2:]):
            print("The scripted sequence does not behave as expected on the original API:", bad_steps)
            return 2
        rows = [verify_language(store, gateway, app_url, gw_url, compile_language(seed), baseline)
                for seed in range(1, args.count + 1)]
    finally:
        app_server.shutdown()
        gw_server.shutdown()

    failed = [r for r in rows if r["problems"]]
    lines = ["# Language verification (E1 pre-check)", "",
             f"Scripted sequence: {len(SCRIPT)} operations, including 2 that must be rejected. "
             f"Original description: {len(describe_original())} characters.", "",
             "| Seed | Family | Operations | Requests | Description chars | Result |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        result = "pass" if not r["problems"] else "FAIL: " + "; ".join(r["problems"])
        lines.append(f"| {r['seed']} | {r['family']} | {r['operations']} | {r['requests']} | "
                     f"{r['description_chars']} | {result} |")
    lines += ["", f"**{len(rows) - len(failed)} of {len(rows)} languages pass.**"]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
