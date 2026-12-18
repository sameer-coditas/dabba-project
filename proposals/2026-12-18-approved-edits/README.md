# Proposal: approved edits don't block Stop (2026-12-18)

Status: **proposed, not applied.** Tested: `run_tests.py` passes all 31 tests (the existing 26 plus 5 new ones) against the proposed guard.

## Problem

`CLAUDE.md` is an ask-mode protected file. Before this change, an edit you approved still made the Stop gate say "revert your change now", and it kept blocking every stop until you ran `relock`. Files you changed outside Claude Code before a session started (for example a `/export` into `Conversation/`) blocked every stop in the same way.

## What changes

| Behaviour | Before | After |
|---|---|---|
| Agent edits `CLAUDE.md`, you approve the prompt | Stop blocks: "revert" | Stop passes, with a one-time note: "changed with your approval … relock when ready" |
| Content changes again after that approval (Bash, editor, unapproved edit) | blocks | **still blocks**: approval is tied to the exact content hash |
| Edit in `docs/`, `Conversation/`, `.claude/` | denied before it happens | unchanged: deny zones are never approvable (only the `*_UNLOCK` variables open them, as before) |
| Protected file last modified **before** the session started | blocks every stop | one-time note, not blocking (the session-start brief still reports it) |
| Protected file **deleted** | blocks | still blocks (a deleted file has no timestamp to prove when it went) |
| Edit removes a sentence a rule cites (my STATUS-NOT-DONE mistake today) | not noticed until `check-sources` | the edit prompt says `[SOURCE-CITED]` and names the rule |
| Baseline | changes only by `relock` | unchanged: approvals last for the session only and never change `docs.lock.json` |

## How it works

- **New PostToolUse hook** (`settings.json`) on Write/Edit/MultiEdit/NotebookEdit. PostToolUse runs only when the tool actually ran. For an ask-mode file, that means you approved the prompt. The guard records `{file: sha256}` in the session's state folder.
- **The Stop gate** skips lock differences whose current hash matches a recorded approval. It also skips files last modified before the session started. Both are reported once as a `systemMessage`, not a block.
- **Permission modes:** approval is recorded only where a hook "ask" is documented to reach you: default, plan and auto mode. In `bypassPermissions`, `dontAsk` and `acceptEdits` the docs don't say a prompt is shown, so nothing is recorded and the old behaviour applies (`NO_PROMPT_MODES` in the guard). If you confirm `acceptEdits` still prompts for a hook "ask", remove it from that set.

## Known limits

- An approval lasts for the session. A new session reports the file at start until you `relock`, as before.
- The "changed before this session" rule trusts file timestamps. An agent that got past the Bash guard could also reset a timestamp. That needs the same obfuscation the README's Limits section already describes, and the session-start integrity line still reports the file.
- Not fixed here, still open from the earlier proposal: the Bash guard treats any path containing `/.claude/` as the project's `.claude/` (it blocked reading `~/.claude/...` and a scratch folder), and it parses the words "git commit" inside heredoc text as a real commit.

## Apply

1. Review `dabba_guard.diff`, `test_guard.diff`, `settings.diff`.
2. In your own terminal: `bash proposals/2026-12-18-approved-edits/apply.sh`. It runs the proposed tests first, installs the 3 files, then runs the self-test and `check-sources`.
3. Restart Claude Code so the PostToolUse hook loads, then run `python3 .claude/hooks/dabba_guard.py relock`.
4. Optional: update `.claude/harness/README.md` § "What it enforces" Gate row to mention approved edits. It isn't included here.
