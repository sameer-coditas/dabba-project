---
name: module-builder
description: "Build a module end to end (backend and frontend) from its module-docs folder: read 3-plan.md, specs, test cases and design, implement the tasks, write unit tests that follow 1-test-cases.md, run them, update 4-status.md and report a fixed-format summary. Use whenever the user runs /module-builder or asks to build, implement, develop or code a module or feature from its plan, for example \"/module-builder auth\" or \"build the subscriptions module\", even if they do not say \"module-builder\"."
argument-hint: "[module] [T-01 T-02 ...]"
hooks:
  Stop:
    - hooks:
        - type: command
          command: "python3 \"$CLAUDE_PROJECT_DIR/.claude/skills/module-builder/scripts/context_guard.py\""
---

# Module builder

Turns a module's plan into working, tested code: backend and frontend. The plan and docs already hold the decisions; your job is to execute them faithfully, prove it with tests, and report honestly.

## Invocation

`/module-builder <module> [task IDs]` — for example `/module-builder auth`, or `/module-builder auth T-03 T-04` to build only those tasks. The module name is required; if it is missing, ask once.

## Find the inputs

Docs root = the folder containing `01-product/` (look in the working directory, its parents, then `/mnt/user-data/outputs`). Module folder = `<docs-root>/modules/<module>/`.

Read, in this order: `3-plan.md` (its "Read first" list and constraints), `0-specs.md`, `1-test-cases.md`, `2-design.html`, `4-status.md`, then the engineering standards, ADRs and architecture docs the plan names. If `3-plan.md` is missing, stop and say to run `/module-docs <module> plan` first. Then inspect the repo: `package.json` scripts, existing structure, and conventions already in use, and follow them over your own preferences.

## Build

1. **Branch.** Use the branch name the plan gives. Work on a feature branch, never `main`.
2. **Choose tasks.** Take tasks whose dependencies are `done` and whose status is `todo` (or `in-progress` by you), in plan order. If task IDs were given, do only those. Before starting a task, set it `in-progress` in `4-status.md` with agent `module-builder` and add a log line (follow the format in that file).
3. **Implement each task completely**, backend and frontend as the task says: migrations, entities, services, routes with validation, shared schemas, API client, screens built from `2-design.html` and the design tokens, including loading, empty, error and offline states. Honour every constraint in the plan and standards (for example integer paise, migrations only, no cross-module imports).
4. **Write unit tests as you go**, following `1-test-cases.md`. Every test case of type *unit* becomes a test whose name starts with its ID (for example `it('TC-AUTH-004 rejects expired OTP')`), asserting the expected result in the document. Do not write integration, e2e or manual cases; list them under Assumptions as not automated.
5. **Verify each task** with the plan's verify commands (typecheck, lint, tests). Fix failures. If the same failure survives three genuine attempts, mark the task `blocked` with the reason and move on to independent tasks.
6. **Commit** each finished task on the branch with the plan's commit message. Do not push, open PRs or merge unless asked.
7. **Update `4-status.md`.** A finished task with passing tests becomes `in-review` (never `done`: that needs a merged PR). Record branch, notes and a log line. Change nothing else in the docs; if the spec or plan looks wrong, report it instead of editing it.

## Deciding versus asking

Decide yourself on small, reversible choices (naming, file layout, minor UI detail) and record each under *Decisions taken*. Treat as a blocker, and do not guess, anything that touches money or ledger rules, capacity, authentication or permissions, destructive migrations, or that contradicts the spec. Work on other tasks meanwhile.

## Run the tests

At the end, run the full unit test suite for the module in the backend and frontend packages, using the repo's own runner. Take counts from machine-readable output (for example Jest `--json` or Vitest `--reporter=json`), not by eyeballing. Sum the packages. If tests cannot run (missing database, broken tooling), say so under Blocker and report only what actually ran; never present unrun tests as passed.

## Final report

Reply with exactly this structure and nothing else.

```markdown
# Overview
- 3 to 5 bullets on what changed

# Files
1. path/to/file.ts (created | modified) - short purpose

# Assumptions
- None, or each assumption (include test cases not automated)

# Blocker
- None, or each blocker with the task ID and what is needed

# Decisions taken
- None, or each decision made without a human, with a one-line reason

# Test cases
Total - n
Passed - n
Failed - n
```

If any test failed, list each failed test ID and a one-line reason directly under the counts.

## Context guard

A Stop hook (`scripts/context_guard.py`) checks context use after each turn. At 50% or more, stop starting work: commit what is finished, record the next step for the current task in `4-status.md`, and tell the user to start a new session and run `/module-builder <module>` again. Because status and commits carry the handoff, the new session continues where this one stopped.
