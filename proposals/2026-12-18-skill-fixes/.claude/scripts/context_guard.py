#!/usr/bin/env python3
"""Shared Stop hook for skills that hand off through 4-status.md (module-builder, module-docs).

    python3 "$CLAUDE_PROJECT_DIR/.claude/scripts/context_guard.py" <skill>

When the session has used at least the threshold share of the context window, ask Claude to save a
handoff to 4-status.md and tell the user to start a new session. Hooks cannot open a new session
themselves, so this is the closest safe behaviour.

Context window, in order of precedence:
  1. DABBA_CONTEXT_WINDOW (tokens), e.g. set to 1000000 in .claude/settings.json "env" for 1M models.
  2. The model id in the transcript: "1m" in it (e.g. "claude-opus-5-5[1m]") means 1,000,000.
  3. 200,000; raised to 1,000,000 if usage is already above 200,000.
Without (1) or (2) a 1M session is measured against 200k, so the guard fires early (at ~10% real use).
That is the safe direction (handoff too early, never too late); set (1) to remove it.

Threshold: DABBA_CONTEXT_THRESHOLD (default 0.5). The old MODULE_DOCS_* variables are still read.
"""
import json
import os
import sys
import tempfile

SKILLS = {
    "module-builder": {
        "save": ("1) Commit finished work, then update 4-status.md for the module you are building: task statuses, "
                 "branch, the exact next step for the task in progress, any blockers, and a log line."),
        "resume": "/module-builder <module>",
    },
    "module-docs": {
        "save": ("1) Update 4-status.md for every module you are working on: current status, agent, branch/PR, "
                 "what is in progress, the exact next step, and any blockers, plus a log line."),
        "resume": "/module-docs <module> status",
    },
}
DEFAULT_WINDOW = 200_000
LARGE_WINDOW = 1_000_000


def env(name: str, legacy: str, default: str) -> str:
    return os.environ.get(name) or os.environ.get(legacy) or default


def last_usage(path: str) -> tuple[int | None, str]:
    used, model = None, ""
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get("type") != "assistant":
                    continue
                m = msg.get("message") or {}
                model = m.get("model") or model
                u = m.get("usage")
                if u:
                    used = (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                            + u.get("cache_read_input_tokens", 0) + u.get("output_tokens", 0))
    except OSError:
        return None, ""
    return used, model


def window_for(used: int, model: str) -> int:
    explicit = env("DABBA_CONTEXT_WINDOW", "MODULE_DOCS_CONTEXT_WINDOW", "")
    if explicit.isdigit():
        return int(explicit)
    if "1m" in model.lower():
        return LARGE_WINDOW
    return LARGE_WINDOW if used > DEFAULT_WINDOW else DEFAULT_WINDOW


def main(argv: list[str]) -> int:
    skill = argv[1] if len(argv) > 1 else ""
    spec = SKILLS.get(skill)
    if not spec:
        print(f"context_guard: unknown skill {skill!r}; expected one of {', '.join(SKILLS)}", file=sys.stderr)
        return 0
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if data.get("stop_hook_active"):          # already continuing because of this hook
        return 0
    used, model = last_usage(data.get("transcript_path", ""))
    if not used:
        return 0
    window = window_for(used, model)
    threshold = float(env("DABBA_CONTEXT_THRESHOLD", "MODULE_DOCS_CONTEXT_THRESHOLD", "0.5"))
    pct = used / window
    if pct < threshold:
        return 0
    marker = os.path.join(tempfile.gettempdir(), f"{skill}-ctx-{data.get('session_id', 'x')}")
    if os.path.exists(marker):                 # remind once per session
        return 0
    open(marker, "w").close()
    reason = (
        f"Context is about {pct:.0%} full ({used:,} of {window:,} tokens). Do not start new work. "
        f"{spec['save']} "
        "2) Then tell the user to start a new session (/clear or a fresh `claude` session) and resume "
        f"with {spec['resume']}. Keep this reply short."
    )
    print(json.dumps({"decision": "block", "reason": reason,
                      "systemMessage": f"{skill}: context {pct:.0%} full. Saving handoff, then start a new session."}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
