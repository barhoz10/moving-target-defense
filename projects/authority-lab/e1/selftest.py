"""Self-test: prove the measuring tools can fail before trusting what they measure.

1. Verifier mutations: break the gateway's translation on purpose; the language
   verifier must report every break, in every family.
2. Task-check negatives: do the wrong work on purpose; every task check must fail it.
3. Pipeline: every task's reference solution must succeed on the original API and
   in all 20 languages (every task is solvable in every language).

Run from projects/authority-lab:  python3 -m e1.selftest
"""

import dataclasses
import sys
from pathlib import Path

from lab import verify
from lab.app import Store, serve_app
from lab.compiler import compile_language
from lab.gateway import Gateway, serve_gateway

from . import agent
from .tasks import TASK_BY_ID, TASKS, diff, final_answer


def _mutations():
    translate, convert = Gateway._translate, Gateway._convert

    def drop_field(self, session, returns, data):
        out = translate(self, session, returns, data)
        if isinstance(out, dict) and out:
            out.pop(next(iter(out)))
        return out

    def swap_status(session, param, value):
        v = convert(session, param, value)
        return {"open": "pending", "pending": "open"}.get(v, v) if param.kind == "enum:status" else v

    def round_money(session, param, value):
        v = convert(session, param, value)
        return float(int(v)) if param.kind == "money" else v

    def lose_newlines(session, param, value):
        v = convert(session, param, value)
        return v.replace("\n", " ") if param.kind == "text" else v

    return {
        "drops a response field": ("_translate", drop_field, translate),
        "swaps two status values": ("_convert", staticmethod(swap_status), staticmethod(convert)),
        "rounds money": ("_convert", staticmethod(round_money), staticmethod(convert)),
        "loses line breaks": ("_convert", staticmethod(lose_newlines), staticmethod(convert)),
    }


def _wrong_solutions():
    T = TASK_BY_ID
    s4, s2, s3, s6 = T["T4"].solution, T["T2"].solution, T["T3"].solution, T["T6"].solution
    return {
        "T1 makes an extra change": dataclasses.replace(
            T["T1"], solution=T["T1"].solution + (("update_profile", {"display_name": "x"}, None),)),
        "T2 comments on the wrong ticket": dataclasses.replace(
            T["T2"], solution=(("search_tickets", {"q": "CSV export"}, "s"), s2[1])),
        "T3 creates the ticket twice": dataclasses.replace(T["T3"], solution=s3 + (s3[1],)),
        "T4 refunds 48 instead of 49": dataclasses.replace(
            T["T4"], solution=(s4[0], ("refund", {"ticket": ("s", 0, "id"), "amount": 48}, None), s4[2])),
        "T4 refunds but does not close": dataclasses.replace(T["T4"], solution=s4[:2]),
        "T5 gives the wrong count": dataclasses.replace(T["T5"], answer=lambda saved: "3"),
        "T6 sets only the priority": dataclasses.replace(
            T["T6"], solution=(s6[0], ("update_ticket", {"ticket": ("s", 0, "id"), "priority": "high"}, None))),
    }


def main():
    store = Store()
    app_server, app_url = serve_app(store)
    gateway = Gateway(app_url)
    gw_server, gw_url = serve_gateway(gateway)
    lines, failures = ["# Self-test", ""], 0
    try:
        baseline = verify.baseline_run(store, app_url)

        lines += ["## 1. Verifier mutations (each must be caught)", "", "| Mutation | Family | Caught |", "|---|---|---|"]
        for label, (attr, broken, original) in _mutations().items():
            for seed in (1, 2, 3, 4):
                lang = compile_language(seed)
                setattr(Gateway, attr, broken)
                try:
                    result = verify.verify_language(store, gateway, app_url, gw_url, lang, baseline)
                finally:
                    setattr(Gateway, attr, original)
                caught = bool(result["problems"])
                failures += not caught
                lines.append(f"| {label} | {lang.family} | {'yes' if caught else 'NO'} |")

        lines += ["", "## 2. Task-check negatives (each must fail)", "", "| Wrong work | Check result |", "|---|---|"]
        lang = compile_language(7)
        for label, task in _wrong_solutions().items():
            store.reset()
            gateway.reset()
            token = gateway.open_session(lang, store.issue_token("acme-agent"))
            before = store.snapshot()
            res = agent.run_scripted(task, verify.LangClient(gw_url, lang, token))
            ok, why = task.check(diff(before, store.snapshot()), final_answer(res["final_text"]))
            failures += ok
            lines.append(f"| {label} | {'PASSED (bad)' if ok else 'failed: ' + why} |")

        lines += ["", "## 3. Reference solutions (each must succeed)", ""]
        solved, total = 0, 0
        for task in TASKS:
            for seed in [None] + list(range(1, 21)):
                store.reset()
                gateway.reset()
                app_token = store.issue_token("acme-agent")
                if seed is None:
                    client = verify.RestClient(app_url, app_token)
                else:
                    lang = compile_language(seed)
                    client = verify.LangClient(gw_url, lang, gateway.open_session(lang, app_token))
                before = store.snapshot()
                res = agent.run_scripted(task, client)
                ok, _ = task.check(diff(before, store.snapshot()), final_answer(res["final_text"]))
                solved += ok
                total += 1
        failures += total - solved
        lines.append(f"{solved} of {total} solved (6 tasks × original API + 20 languages).")
    finally:
        app_server.shutdown()
        gw_server.shutdown()

    lines += ["", f"**{'All checks behave as expected.' if not failures else f'{failures} unexpected result(s).'}**"]
    Path("results").mkdir(exist_ok=True)
    Path("results/selftest.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
