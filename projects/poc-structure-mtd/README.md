# poc-structure-mtd

STRUCTURE-first moving-target-defense PoC (see root `CLAUDE.md`, sections 1, 4 and 9).

- `PLAN.md` - milestones, open decisions, current task
- `results/RESULTS.md` - verification, attack and cost measurements
- `target/original/` - the unmodified vulnerable app (never edited)
- `target/variants/v<seed>/` - generated variants, each with `route-map.json` and `CHANGES.md`
- `verify/` - equivalence harness (verifier owns it)
- `attack/` - attacker memory and logs (red-team owns it)

## Running a loop
In Claude Code, from the repo root: `/poc-loop` (optionally with extra instructions, e.g.
`/poc-loop focus on SQLi only`). The loop works on a `poc/*` branch and never pushes to `main`.

The agents are Claude Code subagents in `.claude/agents/`. Codex doesn't load them; a founder
using Codex can still read the agent files as role prompts.

Lab safety: everything runs in Docker on an internal network bound to 127.0.0.1. The
red-team agent is restricted to that lab.
