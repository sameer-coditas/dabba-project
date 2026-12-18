# 4-status.md

Purpose: the entry for every task in `3-plan.md` and its latest status, with an append-only history of who did what. Several agents may update it.

## Template
```markdown
---
module: <module>
doc: status
plan: 3-plan.md
updated: YYYY-MM-DD HH:MM
---
# <Module> · Status

## Summary
todo: n · in-progress: n · blocked: n · in-review: n · done: n · dropped: n

## Tasks
| Task | Title | Status | Agent | Branch / PR | Started | Updated | Notes |
|---|---|---|---|---|---|---|---|

## Activity log
Append-only. One line per change, newest last.
- YYYY-MM-DD HH:MM · T-03 · <agent> · in-progress → in-review · PR #12 · note
```

Status values: `todo`, `in-progress`, `blocked`, `in-review`, `done`, `dropped`.

## Updating
- **Sync from the plan** (default run): add every plan task missing here as `todo`; a task removed from the plan becomes `dropped` with a note, never deleted. Refresh titles; leave status, agent and notes alone. Recompute the summary.
- **Single-task update** (`/module-docs <module> status T-03 in-review "PR #12"`): change that row's status and notes, set the agent (from the arguments, else the current agent's name, else `claude`), set Started the first time it goes in-progress, update Updated, and append a log line.
- Every change to a row gets a log line; the log is never edited or reordered.
- Don't mark a task `done` without evidence (merged PR or commit, tests passing). If the repo is available, check branches and commits and suggest updates for the user to confirm rather than silently changing statuses.
- A task cannot be `in-progress` while a dependency is not `done`; flag it instead of changing it.
- Keep the file to current rows plus the log; `## Notes (manual)` is untouched.
