# 3-plan.md

Purpose: a plan a Claude Code agent (or several in parallel) can pick up and execute without asking questions. Derived from spec, tests, design and the engineering standards.

## Template
```markdown
---
module: <module>
doc: plan
spec: 0-specs.md
tests: 1-test-cases.md
design: 2-design.html
updated: YYYY-MM-DD
---
# <Module> · Development plan

## Goal
One or two sentences: what "module complete" means.

## Read first
Relative paths agents must read before coding: this module's specs, tests, design, `../../04-engineering/coding-standards.md`, `definition-of-done.md`, `branching-strategy.md`, `pr-guidelines.md`, the relevant ADRs, `02-architecture/be-architecture.md` and/or `fe-architecture.md`.

## Constraints
The rules that most often cause rework, copied from the standards (for example integer paise only, migrations only, no cross-module imports, shared zod schemas, idempotent jobs, branch and commit naming, PR size). Add module-specific constraints.

## Agent protocol
1. Pick a task whose dependencies are `done` in `4-status.md`; set it `in-progress` with your agent name before starting.
2. Work only on that task's branch and files; don't edit other tasks.
3. Run the task's verify commands; satisfy the Definition of Done.
4. Update `4-status.md` (status, branch/PR, note) when you finish or block. If blocked, say why and what is needed.

## Tasks
### T-01 · <title>
- **Depends on:** none | T-xx
- **Parallel-safe:** yes | no (conflicts with T-xx)
- **Goal:** one sentence
- **Files (expected):** paths to create or change
- **Steps:** numbered, concrete
- **Acceptance:** AC IDs from the spec
- **Tests:** TC IDs to write or make pass
- **Verify:** exact commands (typecheck, lint, tests for this module)
- **Branch / commit:** `feat/<module>-t01-<slug>` · `feat(<module>): ...`
- **Gates:** money | migration | capacity | offline | jobs (as applicable)

## Risks and open questions
Anything an agent must not guess; link to spec open questions.

## Change log

## Notes (manual)
```

## Rules
- Order tasks by dependency: schema/migrations → domain services and rules → API → jobs → API client → UI → e2e tests → hardening and docs.
- Each task fits one PR (about 400 lines or less, one purpose). Split anything bigger.
- Every AC and every P0 test case is covered by some task; list uncovered ones under risks.
- The plan holds no status. Status lives only in `4-status.md`.
- IDs `T-nn` are permanent. On update, add new tasks at the end, edit tasks that haven't started, and for tasks already `in-progress` or `done` change nothing except adding a clearly marked follow-up task.
- Use commands that exist in the repo (check `package.json`/scripts); if the repo isn't available, say which commands are assumed.
