# AGENTS.md

Instructions for any AI coding agent (Codex, Claude Code, Cursor, etc.) working in this repo.

## Read first
- **`CLAUDE.md`** is the single source of truth for project context: the idea (GENER.NET,
  AI-driven moving target defense for web apps), prior art, risks, architecture, decisions
  and open questions. Read it before doing anything. Despite its name, it applies to all agents.
- **`docs/`** holds long-form source documents (thesis, PRD, research notes). Open them only
  when the task needs the detail.

## Editing project context
When adding, editing or reviewing context (CLAUDE.md, docs/, DECISIONS.md), follow
**`.claude/skills/gener-net-context/SKILL.md`**. Key rules:
- Merge new facts into the right section of CLAUDE.md; don't append at the end.
- Mark status: `[Decided]`, `[Decided-ish]`, `[Idea]`. Don't promote an idea to a decision
  unless a founder says so; log real decisions in `DECISIONS.md`.
- Summaries in CLAUDE.md, full originals in `docs/`.
- Flag conflicts as open questions instead of silently choosing.
- Never commit secrets, passwords, API keys or tokens.

## Repo layout
- `CLAUDE.md` - project context (source of truth)
- `AGENTS.md` - this file (pointer for all agents)
- `docs/` - source documents
- `projects/` - code, one folder per project; each project may have its own README/AGENTS.md
- `.claude/skills/` - shared skills (Agent Skills format, works in Claude Code and Codex)

## Keep in sync
Do not duplicate CLAUDE.md content here. If the layout or rules change, update CLAUDE.md
and the skill first, then adjust the pointers in this file.
