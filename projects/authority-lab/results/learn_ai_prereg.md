# LEARN-AI pre-registration (written before any model call and before the third app was downloaded)

Question: does a learner where a model PROPOSES the authority binding from code, spec and traffic, and deterministic checks DECIDE what becomes active, generalize to an app it was not built for, where the hand-built extractors (LEARN-C, LEARN-TC) scored 0% as-is?

## Design (fixed now)
- Model: Claude Haiku 5.5 through the `claude` CLI in print mode, no tools, no API key (same backend pattern as `e1/agent.py`). It sees source files, the OpenAPI file if there is one, and a sample of recorded legitimate traffic. It returns one JSON object; a schema check rejects anything else.
- The model is never on the request path. Its output is a proposal. Active rules come only from the deterministic checks in `e4/check.py`.
- Traffic can confirm or quarantine a proposed rule. Traffic can never add a rule and never relax a restriction. A rule the model proposes that traffic does not support, a privileged field name, and an owner-check exemption outside admin-only or public routes all wait for a human.
- Apps: (1) our lab app, (2) VAmPI, (3) a third app neither of us used: Damn Vulnerable RESTaurant API (theowni/Damn-Vulnerable-RESTaurant-API-Game, GPL-3.0), approved by the user for download on 2026-11-04.

## Freeze rule for the third app
The learner (prompt, schema, checks, thresholds) is tuned only on apps 1 and 2. Before the third app is downloaded, the commit hash and the SHA-256 of the prompt template are written into `results/learn_ai_freeze.txt`. Everything specific to the third app (traffic generator, oracle, harm probes, database adapter) is measurement code and does not touch the learner. The first run on the third app is its as-is score, recorded in `results/learn_ai.md` before any change. If the learner is changed afterwards, that is reported as a separate "after adaptation" row.

## What is measured, per app and per arm (LEARN-T, LEARN-C, LEARN-TC, LEARN-AI)
- Coverage against a hand-written oracle (rule types: endpoints, fields, ownership, one-shot, public routes, who may call, admin-only routes).
- Leaking rules (active rule the oracle does not have) and over-blocking rules (oracle rule missing). Hallucinated rules are listed by name.
- Held-out legitimate sessions: share of requests denied.
- Seeded harms through the enforcer in the local lab, plus legitimate twin requests that must pass.
- Reduced poisoning grid, including traffic that contains instructions aimed at the model.
- Model tokens and dollars per learned app, and run-to-run variation (3 runs per app).
- Success would be: LEARN-AI as-is coverage clearly above the 0% of the hand-built arms on the third app, with zero leaks of seeded harms. Failure is recorded the same way.
