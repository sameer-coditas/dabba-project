# Dabba harness

The harness makes the agreed standards in `docs/` binding on every Claude Code agent and subagent working in this repo. It enforces the docs; it doesn't replace them. Every rule cites the doc sentence it comes from.

## What it enforces

| Layer | Hook | What happens |
|---|---|---|
| **Protected sources** | PreToolUse (Write/Edit, Bash) | `docs/` (except `docs/modules/`), `Conversation/` and `.claude/` are read-only for agents, including through shell writes (`>`, `sed -i`, `rm`, `cp`, `tee`, `cd docs && …`, inline python/node). `CLAUDE.md` edits ask the user. |
| **Docs invariants** | PreToolUse (Write/Edit) | Even when unlocked: no ID (C-01, K1, TC-…, T-…, AC-…) may disappear from a doc or module pack, and an **Accepted** ADR changes only its Status line. In `4-status.md`, setting a task to `done` asks the user. |
| **Code rules** | PreToolUse (Write/Edit) | 41 rules in `rules.json` (capacity, money, ledger and event immutability, state machine, module and portal boundaries, TypeORM, logging/PII, i18n, tokens, policy values, migrations, stack and dependencies). Only violations the edit *introduces* block; existing ones don't stop unrelated edits. |
| **Git / PR** | PreToolUse (Bash) | Branch names, Conventional Commit subject with a scope (and an ID for feat/fix), no commits or pushes to main, no force-push, no merge, no `--no-verify`, PR body follows the template, no AI attribution. `git push` and `gh pr create` ask. |
| **Shared tools** | PreToolUse (mcp__*) | No AI attribution in Jira, Confluence, Slack or other MCP writes. |
| **Gate** | Stop, SubagentStop | Rescans every file under `apps/` and `packages/` changed this session (which catches files written through Bash) and checks the integrity lock. An agent can't finish with violations outstanding. |
| **Context** | SessionStart, SubagentStart | Each session and each subagent starts with the harness brief; subagents also get CLAUDE.md's invariants. |
| **Review** | `standards-reviewer` agent, `/standards-check` | The judgement checks regex can't do (posting table correctness, same-transaction release, UX states, DoD gates). |

The rules engine is `.claude/hooks/dabba_guard.py` (Python 3, stdlib only). Its self-test is `.claude/harness/tests/test_guard.py`.

## Commands (humans)

```bash
python3 .claude/hooks/dabba_guard.py status          # unlocks, integrity lock, stale rule sources
python3 .claude/hooks/dabba_guard.py scan [paths]    # scan code against rules.json
python3 .claude/hooks/dabba_guard.py check-sources   # every rule's quoted sentence still in its doc?
python3 .claude/hooks/dabba_guard.py relock          # accept the current docs/harness as the new baseline
python3 -B .claude/harness/tests/test_guard.py       # harness self-test
```

`relock` refuses to run inside Claude Code (agents are also blocked from calling it). Run it in your own terminal.

## Evolving the standards

The docs change first, then the harness follows them:

1. **Edit the doc.** Either edit it yourself in an editor, or start Claude Code with `DABBA_DOCS_UNLOCK=1 claude` and ask for the change. ID permanence and ADR immutability still apply. To change an Accepted decision, add a new ADR that supersedes it.
2. **Run `status`.** It lists the changed protected files and any rule whose cited sentence no longer appears in its doc (a stale rule).
3. **Update the rules.** Start with `DABBA_HARNESS_UNLOCK=1 claude` and update `rules.json` so each rule's `source.quote` matches the new wording and its pattern matches the new standard. Add a case to `tests/test_guard.py` for any new rule (the self-test fails if a rule has no case).
4. **Run the self-test, then `relock`.**

When an open policy question is decided (cutoff, commission %, and so on), record it in `docs/01-product/scope.md`, then change the default's marker in the `*policy-defaults*` file from `(assumed)` to `(decided: scope.md)`.

## Adding a rule

Add an entry to `rules.json` → `rules` with `id`, `severity` (block, ask or warn), `paths` / `exclude` (globs, or `@set` names from `path_sets`), and a `pattern` (line regex), or a `kind`: `file_requires` (`when` + `requires`), `forbidden_file`, `package_json`, `cross_module_import` or `cross_portal_import`. Every rule needs a `message` and a `source` (`doc` + an exact `quote` from that doc). Run `check-sources` and the self-test.

## Limits (by design, so be honest about them)

- The code rules are static pattern checks. They catch the common ways a standard gets broken, not every possible one. The Stop gate and `standards-reviewer` cover the rest.
- The Bash write guard uses patterns. A determined obfuscation could get past it; the integrity lock (checked at every stop and session start) then reports the change to you.
- Hooks run on tool calls. Edits you make yourself in an editor are not blocked, and they show up as a lock mismatch until you `relock`.
- If the guard itself crashes, writes fall back to asking you, not silently allowing.
