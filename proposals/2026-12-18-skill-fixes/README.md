# Proposal: skill and harness fixes (2026-12-18)

Status: **proposed, not applied.** Every file under `.claude/` here mirrors the path it replaces. Agents can't write `.claude/`, so you apply it.

## How to apply

1. Review the changes below. To diff each file yourself, run: `diff -ru .claude proposals/2026-12-18-skill-fixes/.claude`.
2. In your own terminal (not Claude Code), run `bash proposals/2026-12-18-skill-fixes/apply.sh`. It copies the files, removes the two old per-skill guards and `.DS_Store` files, then runs the harness self-test and `check-sources`.
3. In `CLAUDE.md` line 45, change ``(`scripts/context_guard.py`)`` to ``(`.claude/scripts/context_guard.py`, shared)``. You can make this edit yourself, or ask Claude; the harness asks for your OK on CLAUDE.md edits.
4. Run `python3 .claude/hooks/dabba_guard.py relock`. This also updates the lock entries for the two deleted guard copies.
5. Optional: if you use a 1M-context model, add `"env": { "DABBA_CONTEXT_WINDOW": "1000000" }` to `.claude/settings.json`.

Nothing here touches `docs/`, `rules.json` or `dabba_guard.py`.

## Changes

| # | File | Change | Why |
|---|---|---|---|
| 1 | `.claude/scripts/context_guard.py` (new, shared) | One guard for both skills, taking the skill name as an argument (`module-builder` / `module-docs`). Window size comes from `DABBA_CONTEXT_WINDOW`, else a model id containing `1m`, else 200k. Threshold is `DABBA_CONTEXT_THRESHOLD`; the old `MODULE_DOCS_*` names are still read. | The old guard assumed 200k until usage passed 200k, so on a 1M model it handed off at about 10% real use. The two copies were also near-duplicates. Tested: a 200k model fires at 120k (60%); with `[1m]` it doesn't fire at 120k; an unknown skill name exits quietly. |
| 2 | `skills/module-builder/SKILL.md` | **Step 4:** writes every test case the task's `Tests:` field owns (unit, integration on real Postgres, property with fast-check, and e2e for the plan's e2e task); only manual cases go under Assumptions. **Step 5 (new):** if the task's `Gates:` line names a risky area, the matching Definition of Done gate tests are required; a missing test case is reported as a blocker, never given an invented ID. **Step 7 (new):** runs the standards check (scan + `standards-reviewer`). **Step 9:** `in-review` only when tests pass, gate tests ran and the standards verdict is PASS or PASS WITH FINDINGS (Minor only); otherwise `blocked` with the reason. Report: one extra Overview bullet for the standards verdict (the structure is otherwise unchanged). Also: points to the harness, the docs root is `$CLAUDE_PROJECT_DIR/docs`, and open policy questions are listed as blockers. | Before this, the skill forbade integration tests, so ledger and capacity tasks could reach `in-review` without the tests the Definition of Done requires. It also never ran `/standards-check`, which CLAUDE.md requires. |
| 3 | `skills/module-docs/references/tests.md` | Adds the `property` test type, and says each gate case must appear in the plan task whose `Gates:` it covers. | Change 2 needs both. |
| 4 | `skills/module-docs/SKILL.md` | Uses the shared guard; docs root is `$CLAUDE_PROJECT_DIR/docs`. | Changes 1 and 7. |
| 5 | `skills/ux-review/SKILL.md` | Absolute script path; docs root is `$CLAUDE_PROJECT_DIR/docs`. | "Relative to this skill's folder" failed whenever the working directory was the project root. |
| 6 | `agents/standards-reviewer.md` | Reuses scan output when the caller passes it; Bash is limited to read-only use. | The scan was running twice. Limiting Bash is an instruction only (see follow-up B). |
| 7 | `harness/README.md` | Changes "40 rules" to 41. | The README didn't match `rules.json`. |
| — | cleanup (in `apply.sh`) | Deletes the old per-skill `context_guard.py` copies and the `.DS_Store` files. | |

## Not included: needs your decision or a separate change

- **A. Dependent tasks wait for a merge.** `module-builder` only starts a task when its dependencies are `done`, and only a merged PR makes them `done`. Should it be allowed to build on an `in-review` branch when you ask for it explicitly? This is your call; I haven't changed it.
- **B. Harness guard false positives (`dabba_guard.py`), both seen in this session:**
  1. Reading the user-global `~/.claude/projects/...` was denied as "writing inside .claude/". `cd ~/.claude … 2>/dev/null` matched the protected-zone check. The check should resolve paths against the project root and ignore redirects to `/dev/null`.
  2. A heredoc whose text contained the words "git commit" was denied by GIT-COMMIT-FORMAT, which parsed `import sys` as the commit subject. The commit check should only fire when `git commit` is an actual command, not text inside a heredoc or quoted string.

  These are code changes with regression tests in `tests/test_guard.py`, done under `DABBA_HARNESS_UNLOCK=1`. Hard enforcement of the reviewer's read-only Bash (for example, the guard denying writes under `apps/` when `agent_type == standards-reviewer`) could go in the same change.
- **C. Branch name mismatch:** the plan template uses `feat/<module>-t01-<slug>`, but `branching-strategy.md` says `feat/<issue>-short-slug`. Fixing it needs either a doc change or an issue tracker. Your call.
- **D. New skills** (`/foundation`, `/doc-change`, `/harness-sync`, `/trace`, `/roadmap-status`, `/bugfix`, `/pr-prep`) would be separate proposals. `/foundation` comes first, because every module depends on what it builds.
