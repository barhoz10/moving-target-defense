# GENER.NET — Daily Execution Log

> **Timezone:** Asia/Jerusalem · **Repo:** `barhoz10/moving-target-defense` · **Status:** Operational tracker, not a founder decision record.  
> **Source of truth:** [Project context](../CLAUDE.md) · [Market / GTM plan](./MARKET_SELECTION_AND_GTM_2026-11.md) · [Pilot prospects](./PILOT_PROSPECTS_IL_US_2026-11.md)

## TL;DR

Each morning, select the **three highest-leverage, achievable tasks** based on the latest project documentation, code, commits, issues, decisions and open blockers. Each night, record **up to three verified advances** made that day, with evidence. Plans, research hypotheses and unapproved decisions are **not** completed work.

## Action Items — Start Here

- **Today's priorities:** [2026-11-03 — Morning Plan](#2026-11-03--morning-plan).
- **Today's progress:** [2026-11-03 — Night Review](#2026-11-03--night-review) (pending the nightly check).
- **Team:** Resolve the outstanding scope/wedge choice, get a measurable controlled benchmark underway, and validate the first design-partner conversations; see the evidence and owner-specific deliverables below.

## Morning — Top 3 Tasks

### 2026-11-03 — Morning Plan

1. **P0 — Agree and record the v0 technical scope.** Resolve the open tension between a **STRUCTURE-first, one-component pilot** and the broader PHP-to-React/FastAPI PRD. Choose one workflow and one attack class; write the explicit v0 exclusions and who approved the choice. **Done when:** a short, founder-reviewed scope note or an explicitly documented unresolved decision exists. **Basis:** [Project context §8–10](../CLAUDE.md), [GTM action items](./MARKET_SELECTION_AND_GTM_2026-11.md).
2. **P0 — Lock a reproducible, safe four-arm experiment.** Choose a locally controlled test app/component (SupportDesk or local Snipe-IT), establish the baseline, and specify the **static / static+isolation / +deception / generative+isolation+deception** comparison, including functional/role regression, exploit reuse, attacker rework, defender cost, latency and rollback. **Done when:** an executable experiment plan and baseline setup are committed; no third-party testing without authorization. **Basis:** [GTM benchmark](./MARKET_SELECTION_AND_GTM_2026-11.md), [pilot plan](./PILOT_PROSPECTS_IL_US_2026-11.md).
3. **P0 — Prepare three qualified Israeli design-partner approaches.** Verify current public contact channels and prepare personalized technical discovery messages for **Glassix, Fireberry and Arbox**. Track each prospect's hypothesis, owner, intended next step and whether outreach was actually sent. **Done when:** three verified, ready-to-send messages and a status log exist; do not mark meetings as booked without evidence. **Basis:** [Pilot prospects and outreach](./PILOT_PROSPECTS_IL_US_2026-11.md).

## Night — Top 3 Progress

### 2026-11-03 — Night Review

_Pending the evening evidence review. No progress is asserted in advance._

## Update Rules

1. Keep both sections above. For each local date, create or replace exactly one **Morning Plan** entry with the top **three** prioritized tasks, and exactly one **Night Review** entry with **up to three** supported advances. Keep past dates; place the newest date first under its section.
2. Before editing, read the latest `CLAUDE.md`, relevant `docs/` files, repo activity (commits/PRs/issues) and this tracker on the default branch. Follow `AGENTS.md` and its project-context guidelines. Reassess tasks daily rather than blindly carrying them forward.
3. Morning tasks require a clear output, acceptance test, and link to their basis. Explicitly call unresolved scope choices **open** rather than making a decision for the founders.
4. Nightly progress must cite evidence (commit / PR / issue / changed document / specific user-confirmed external milestone). Distinguish **documentation**, **engineering evidence**, **customer discovery**, and **founder decisions**. Never infer that outreach was sent, a pilot exists, a test passed, or money was received from a plan alone.
5. When fewer than three advances are verifiable, record only those, with a brief **No further verified progress** note if appropriate. Clearly list unfinished or blocked morning tasks without rebranding them as wins.
6. Use English for all GitHub content. Make small, idempotent commits, preserve prior entries and other contributors' edits, and verify each saved file. Never include secrets or suggest unauthorized security testing.
