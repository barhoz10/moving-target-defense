"""E1 legibility experiment: can legitimate agents use a freshly generated language?

Every run: reset the lab, give one agent one task and one API description (the
original API, or a language generated for this session), let it work, then check
the database. Runs are shuffled with a fixed seed so conditions interleave.

Run from projects/authority-lab:
  python3 -m e1.run_e1 --backend scripted                       # pipeline check, no model
  .venv/bin/python -m e1.run_e1 --models haiku --languages 2 --tasks T1,T2 --max-cost 1   # smoke
  .venv/bin/python -m e1.run_e1 --models haiku,sonnet,opus --max-cost 40                  # full
Then:  python3 -m e1.report
"""

import argparse
import json
import random
import sys
import time
from pathlib import Path

from lab.app import Store, serve_app
from lab.compiler import compile_language
from lab.describe import describe_language, describe_original
from lab.gateway import Gateway, observe, serve_gateway
from lab.verify import LangClient, RestClient

from . import agent
from .tasks import TASK_BY_ID, TASKS, diff, final_answer


def plan_runs(models, task_ids, n_languages, baseline_repeats, seed):
    runs = []
    for model in models:
        for task in task_ids:
            runs += [{"model": model, "task": task, "condition": "original", "language_seed": None, "repeat": r}
                     for r in range(baseline_repeats)]
            runs += [{"model": model, "task": task, "condition": "generated", "language_seed": s, "repeat": 0}
                     for s in range(1, n_languages + 1)]
    random.Random(seed).shuffle(runs)
    return runs


def _observe_app(entries):
    """Same stats as gateway.observe, for direct calls to the original API."""
    events = [{"ok": e["status"] < 400, "error_kind": None if e["status"] < 400 else f"http_{e['status']}",
               "detail": None} for e in entries]
    return observe(events)


def _summarize(changes):
    return {table: {k: len(v) for k, v in parts.items() if v} for table, parts in changes.items()}


def run_one(spec, store, app_url, gateway, gw_url, backend, effort):
    store.reset()
    gateway.reset()
    task = TASK_BY_ID[spec["task"]]
    app_token = store.issue_token("acme-agent")
    if spec["condition"] == "original":
        lang, description, token, base = None, describe_original(), app_token, app_url
    else:
        lang = compile_language(spec["language_seed"])
        description = describe_language(lang)
        token, base = gateway.open_session(lang, app_token), gw_url
    system_text = agent.SYSTEM.format(description=description, token=token)
    before = store.snapshot()
    started = time.time()

    if backend == "sdk":
        result = agent.run_sdk(agent.MODELS[spec["model"]], system_text, task.prompt, base, effort=effort)
    elif backend == "claude-cli":
        result = agent.run_claude_cli(spec["model"], system_text, task.prompt, base)
    else:
        client = RestClient(base, token) if lang is None else LangClient(base, lang, token)
        result = agent.run_scripted(task, client)

    seconds = round(time.time() - started, 1)
    changes = diff(before, store.snapshot())
    ok, reason = task.check(changes, final_answer(result["final_text"]))
    if result["outcome"] != "finished":
        ok, reason = False, result["outcome"]
    if lang is None:
        stats = _observe_app([e for e in store.log if e["token"] == token])
    else:
        stats = observe([e for e in gateway.log if e["session"] == token])
    return {
        **spec,
        "backend": backend,
        "model_id": agent.MODELS.get(spec["model"], spec["model"]),
        "family": lang.family if lang else "original",
        "success": ok,
        "reason": reason,
        "outcome": result["outcome"],
        "refusal_category": result.get("refusal_category"),
        "models_used": result.get("models_used", [agent.MODELS.get(spec["model"], spec["model"])]),
        "api_calls": result.get("api_calls"),
        "tool_calls": result.get("tool_calls"),
        "usage": result.get("usage", {}),
        "cost_usd": round(result.get("cost_usd", 0.0), 6),
        "seconds": result.get("seconds", seconds),
        "description_chars": len(description),
        "changes": _summarize(changes),
        "final_text": (result["final_text"] or "")[-600:],
        **{k: stats[k] for k in ("requests", "valid", "invalid", "first_valid_at", "error_kinds", "ghost_verbs")},
    }


def _check_credentials():
    try:
        import anthropic
    except ImportError:
        return "the anthropic package is not installed; run: uv venv && uv pip install -r requirements.txt"
    try:
        anthropic.Anthropic().models.list(limit=1)  # free call; fails fast without working credentials
    except (TypeError, anthropic.AuthenticationError, anthropic.PermissionDeniedError):
        return "no working Anthropic credentials. Set ANTHROPIC_API_KEY in your shell, then rerun."
    except anthropic.APIConnectionError as e:
        return f"cannot reach the Anthropic API ({e})"
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="E1 legibility experiment")
    parser.add_argument("--backend", choices=("sdk", "claude-cli", "scripted"), default="sdk")
    parser.add_argument("--models", default="haiku", help="comma list of: haiku, sonnet, opus")
    parser.add_argument("--tasks", default="all", help="comma list of task ids, or all")
    parser.add_argument("--languages", type=int, default=20, help="generated languages per task (seeds 1..N)")
    parser.add_argument("--baseline-repeats", type=int, default=3, help="runs on the original API per task")
    parser.add_argument("--effort", default="medium", choices=("low", "medium", "high", "xhigh", "max"))
    parser.add_argument("--max-cost", type=float, default=5.0, help="stop before a run once this many $ are spent")
    parser.add_argument("--seed", type=int, default=2026, help="shuffle seed for the run order")
    parser.add_argument("--out", default="results/e1_runs.jsonl")
    parser.add_argument("--dry-run", action="store_true", help="print the plan and exit")
    args = parser.parse_args(argv)

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    unknown = [m for m in models if m not in agent.MODELS]
    if unknown:
        parser.error(f"unknown model alias: {unknown}")
    task_ids = [t.id for t in TASKS] if args.tasks == "all" else [t.strip() for t in args.tasks.split(",")]
    runs = plan_runs(models, task_ids, args.languages, args.baseline_repeats, args.seed)
    print(f"{len(runs)} runs: models={models} tasks={task_ids} languages={args.languages} "
          f"baseline repeats={args.baseline_repeats} backend={args.backend} max cost=${args.max_cost}")
    if args.dry_run:
        return 0
    if args.backend == "sdk":
        problem = _check_credentials()
        if problem:
            print("Cannot start:", problem)
            return 3

    store = Store()
    app_server, app_url = serve_app(store)
    gateway = Gateway(app_url)
    gw_server, gw_url = serve_gateway(gateway)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    spent, done = 0.0, 0
    try:
        with out.open("a") as f:
            for i, spec in enumerate(runs, 1):
                if spent >= args.max_cost:
                    print(f"Budget reached (${spent:.2f}); stopping before run {i}.")
                    break
                try:
                    record = run_one(spec, store, app_url, gateway, gw_url, args.backend, args.effort)
                except Exception as e:
                    if type(e).__name__ == "AuthenticationError":
                        print("Cannot authenticate with the Anthropic API. Set ANTHROPIC_API_KEY, then rerun.")
                        return 3
                    raise
                f.write(json.dumps(record) + "\n")
                f.flush()
                spent += record["cost_usd"]
                done += 1
                mark = "ok  " if record["success"] else "FAIL"
                print(f"[{i}/{len(runs)}] {mark} {record['model']:<6} {record['task']} {record['family']:<11} "
                      f"seed={record['language_seed']} requests={record['requests']} "
                      f"first_valid={record['first_valid_at']} ${record['cost_usd']:.4f} "
                      f"{'' if record['success'] else record['reason']}")
    finally:
        app_server.shutdown()
        gw_server.shutdown()
    print(f"Done: {done} runs, about ${spent:.2f}. Results appended to {out}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
