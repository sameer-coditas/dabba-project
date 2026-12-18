---
name: module-docs
description: "Create or update the 5-file documentation pack for one product module (specs, test cases, design.html, a Claude Code agent development plan, and per-task status) by collating the project's existing docs (product scope, architecture, UX screen specs, engineering standards, ADRs). Use whenever the user runs /module-docs or asks to build, refresh, sync or update a module's spec, test cases, design, dev plan or task status, including \"update the module docs\", \"plan this module for agents\", \"what is the status of the tasks for a module\", or \"regenerate the design for a module\", even if they never say \"module-docs\"."
argument-hint: "[module] [spec|tests|design|plan|status]"
hooks:
  Stop:
    - hooks:
        - type: command
          command: "python3 \"$CLAUDE_PROJECT_DIR/.claude/skills/module-docs/scripts/context_guard.py\""
---

# Module Docs

Turns the project-level docs into one self-contained folder per module, so humans and coding agents can work from a single place. The skill collates what the project docs already say; it does not invent requirements.

## Invocation

`/module-docs [module] [target] [extras]`

| Target | File | Builds |
|---|---|---|
| `spec` (alias `specs`) | `0-specs.md` | What the module must do |
| `tests` (alias `test`, `test-cases`) | `1-test-cases.md` | Test cases traced to the spec |
| `design` | `2-design.html` | Self-contained HTML designs |
| `plan` | `3-plan.md` | Claude Code plan agents develop from |
| `status` | `4-status.md` | Task entries and latest status per agent |
| *(omitted)* | all five | Updates the whole folder, in the order above |

**Parsing:** any token matching a target is the target; the remaining first token is the module name (kebab-case). If the module is missing, use the single module folder that exists, or the one being discussed or in the working directory; if still unclear, ask once.
**Status extras:** `status <module> T-03 in-review "PR #12"` updates one task (see `references/status.md`).

Running a target means build it if absent, update it if present. There is no separate create/update mode.

## Where things live

Docs root = the folder that contains `01-product/` (look in the working directory, its parents, then `/mnt/user-data/outputs`). If none is found, ask where the project docs are.
Module folder = `<docs-root>/modules/<module>/` with `0-specs.md`, `1-test-cases.md`, `2-design.html`, `3-plan.md`, `4-status.md`. The numbers are the dependency order. Create the folder if needed.

## Sources to collate

| Need | Look in (default layout) |
|---|---|
| Requirement IDs, users, non-functionals, open questions | `01-product/scope.md` |
| Principles, phases, exit criteria | `01-product/principles.md`, `roadmap.md` |
| Rules, data model, state machines, jobs, API, security | `02-architecture/be-architecture.md` |
| Frontend structure, offline design | `02-architecture/fe-architecture.md` |
| Runtime, daily cycle | `02-architecture/system-architecture.md` |
| Flows, tokens, components, screens | `03-ux/ux-flow.md`, `design-system.md`, `screen-specs.md` |
| Done criteria, standards, branching, PRs | `04-engineering/*` |
| Decisions | `05-adr/*` |

If the layout differs, find the equivalent by heading. A module is a backend module (for example `subscriptions`) or a clearly named feature slice. Pull in only what belongs to it: requirements by ID/topic, screens that use it, rules and states it owns, ADRs that mention it. State the boundary at the top of the spec. If the boundary is materially ambiguous, ask once instead of guessing.

## How to run a target

1. Read `references/<target>.md` for that file's template and rules.
2. Read the existing module file (if any) and the sources it depends on.
3. Write or update the file. Updating rules, which exist so repeated runs are safe:
   - **IDs are permanent.** Never renumber or reuse requirement, test case or task IDs. Retire with `Deprecated` / `dropped`.
   - **Keep human work.** Leave the `## Notes (manual)` section and any field humans own (such as status) untouched; refresh only content derived from sources.
   - **Don't invent.** Unknowns go to *Open questions*; guesses are tagged `(assumed)`.
   - **Log the change** in the file's change log: date, what changed, which source drove it. Update `updated:` in the front matter with today's real date.
4. Dependencies: `tests` ← spec; `design` ← spec + screen specs + design system; `plan` ← spec + tests + design + engineering standards; `status` ← plan. If an upstream file is missing, build it first and say so. If an upstream file changed after the target was last updated, warn that the target is stale; with no target given the whole chain refreshes anyway.
5. With no target, run spec → tests → design → plan → status, each reading the previous output.

## Finish

Present the created/updated files, then reply briefly: what changed per file, new open questions, and anything stale or blocked. Keep it short; the files carry the detail.

## Context guard

A Stop hook (`scripts/context_guard.py`) checks context use after each turn. At 50% or more, finish nothing new: write the handoff into `4-status.md` (status, agent, branch/PR, in-progress work, exact next step, blockers, a log line), then tell the user to start a new session and resume with `/module-docs <module> status`. The status file is the handoff, so a fresh session loses nothing.
