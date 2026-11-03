---
name: gener-net-context
description: Use when adding, editing, merging or reviewing project context (CLAUDE.md, docs/, decision log) in the GENER.NET GitHub repo barhoz10/moving-target-defense.
---

# GENER.NET project context manager

Repo: `barhoz10/moving-target-defense` (private). Two founders share context through this repo - one works with Claude, the other with Codex.

> This skill exists in two identical copies: `.claude/skills/gener-net-context/SKILL.md` (Claude Code) and `.agents/skills/gener-net-context/SKILL.md` (Codex). Whenever you change one, make the same change to the other in the same commit.

## Repo layout
- `CLAUDE.md` - the single short source of truth: current state, decisions, ideas, open questions. Numbered sections.
- `docs/` - long-form source documents (PRDs, thesis docs, research notes, partner drafts), stored verbatim.
- `DECISIONS.md` - append-only decision log (create it if missing): `YYYY-MM-DD - decision - why - who`.
- `projects/` - code, one folder per project.

## Before editing
1. Read the current `CLAUDE.md` from the repo (the latest version on `main`, never a cached or attached copy) - the partner may have changed it.
2. Read every new input fully (pasted notes, links, attached files). Inputs may be in Hebrew or English; write CLAUDE.md in English.

## Editing rules for CLAUDE.md
- **Merge, don't append.** Put each new fact in the section it belongs to (prior art -> section 2, risks -> section 3, architecture -> 4, customers -> 6, validation -> 9, open questions -> 10). Only add a new section if nothing fits.
- **Mark status:** `[Decided]` = agreed direction, `[Decided-ish]` = leaning, `[Idea]` = still open. Never upgrade an Idea to Decided unless the user says it was decided; when they do, also add a line to `DECISIONS.md`.
- **Keep it short.** Summarize long material in a few lines in CLAUDE.md, and store the full original in `docs/` with a pointer from CLAUDE.md (section "Reference docs").
- **Links:** strip tracking params (e.g. `?utm_source=...`).
- **Conflicts:** if new input contradicts an existing decision or another doc, don't silently pick one - record it under Open questions and tell the user.
- **Unknowns:** if a link or item's relevance is unclear, add it as "to review" rather than inventing a description.
- **Never** put secrets, passwords, API keys or tokens in any file.
- Update the status line at the top when the project stage changes.

## Staying in sync with `main` (every agent, Claude Code and Codex)
`main` is the shared source of truth and the context hub. Before and after any research or
context work, sync with it so a founder starting fresh always finds the latest context there.

**At the START of any task (before researching or editing):**
1. `git fetch origin` and read the latest `main` (never a cached/attached copy).
2. Bring your working branch up to date with `main` (`git merge origin/main`), so you start
   from the partner's latest context. Resolve any conflict now (see "Handling conflicts").
3. If you are about to start research, the context is then already present locally - do not
   re-derive what `main` already records.

**At the END of any task (after editing):**
1. Commit with a clear message and push your branch.
2. Make sure a PR into `main` exists and is updated (open one if missing) so the work flows
   back to the hub. Keep speculative work as `[Idea]` behind the PR for the partner to review.
3. Low-risk context that only records state (status lines, summaries, reference-doc links,
   decision-log entries both founders already agreed) may be merged to `main` promptly so the
   hub stays current; anything that changes direction waits for the partner in the PR.
4. **Verify after every push** (see below).

## Handling conflicts
- A conflict means the partner changed the same lines. Never silently pick one side.
- For `CLAUDE.md` section 12 (reference docs) and the Open-questions list, **keep both sides**
  (union) - these only accumulate.
- For a changed fact, decision or status line, **do not auto-resolve**: keep both versions,
  record the clash under CLAUDE.md "Open questions", and tell the user.
- After resolving, re-run the verify step before reporting done.

## Pushing changes
1. Prefer git: if the repo is attached to the session with push access, clone, edit, commit with a clear message, push to `main`.
2. Otherwise use the GitHub web UI in the browser (user is signed in as `barhoz10`):
   - Replace or add files via `https://github.com/barhoz10/moving-target-defense/upload/main[/subfolder]` by setting the file input (`#upload-manifest-files-input`) with a DataTransfer of File objects, then fill `#commit-summary-input` and click "Commit changes". Uploading a file with an existing name overwrites it.
   - Avoid pasting into the in-browser code editor (easy to leave stray text).
3. **Verify after every push:** fetch `/raw/main/<path>` and compare a SHA-256 of the content with the local file. Fix any mismatch before reporting done.

## Collaborators
- Partner: GitHub user `infiBoy`. Adding/removing people requires GitHub's sudo confirmation, which only the user can complete - ask them to approve, then continue.

## Reporting back
Tell the user briefly: which sections changed and why, which files were added to `docs/`, any conflicts or gaps found (truncated sources, missing attachments). Don't paste the whole file back.
