---
description: Run one GENER.NET PoC loop - plan, build, generate, verify, attack, review
---
Run one loop of the GENER.NET STRUCTURE PoC. You are the orchestrator: you delegate to the
subagents in `.claude/agents/` and pass results between them. You don't write project code
yourself.

Extra instructions from the user for this loop (may be empty): $ARGUMENTS

1. **Branch.** `git switch -c poc/<short-task-name>` from an up-to-date `main`.
2. **Plan.** Run the `planner` agent. If it reports "Founder decision needed", stop the loop and
   show the user the question with its options. Do not continue on a guess.
3. **Execute** the agents the task lists, in order, only those it lists:
   - `builder` for lab, gateway or harness code;
   - `variant-generator` with a new seed (next integer after the highest `variants/v<N>`);
   - `verifier` on every new variant. **If the verdict is FAIL, do not run the red-team.**
     Send the diffs back to `variant-generator` once to fix; if it fails again, record the
     failure in RESULTS.md (it counts toward "% regenerations that broke the app") and move on;
   - `red-team` only against variants that PASSED verification.
4. **Review.** Run `reviewer`. If the verdict is FIX FIRST, send its findings to the agent that
   owns that file, then re-run `reviewer` once.
5. **Report** to the user, short:
   - task and whether each acceptance check passed;
   - the new rows in RESULTS.md;
   - reviewer verdict and any open findings;
   - suggested next task (one line).
   Leave the branch unmerged - a founder merges to `main`.

Never push to `main`. Never point the red-team at anything outside the Docker lab.
