#!/usr/bin/env python3
"""Stop hook for the module-builder skill.

When the session has used more than 50% of the context window, ask Claude to save a
handoff to 4-status.md and tell the user to start a new session. Hooks cannot open a
new session themselves, so this is the closest safe behaviour.

Env overrides: MODULE_DOCS_CONTEXT_WINDOW (default 200000), MODULE_DOCS_CONTEXT_THRESHOLD (default 0.5).
"""
import json, os, sys, tempfile

def last_usage(path):
    used = None
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get("type") != "assistant":
                    continue
                u = (msg.get("message") or {}).get("usage")
                if u:
                    used = (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                            + u.get("cache_read_input_tokens", 0) + u.get("output_tokens", 0))
    except OSError:
        return None
    return used

def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if data.get("stop_hook_active"):          # already continuing because of this hook
        return 0
    used = last_usage(data.get("transcript_path", ""))
    if not used:
        return 0
    window = int(os.environ.get("MODULE_DOCS_CONTEXT_WINDOW", "200000"))
    if used > window:                          # larger window (for example 1M) in use
        window = 1_000_000
    threshold = float(os.environ.get("MODULE_DOCS_CONTEXT_THRESHOLD", "0.5"))
    pct = used / window
    if pct < threshold:
        return 0
    marker = os.path.join(tempfile.gettempdir(), f"module-builder-ctx-{data.get('session_id', 'x')}")
    if os.path.exists(marker):                 # remind once per session
        return 0
    open(marker, "w").close()
    reason = (
        f"Context is about {pct:.0%} full ({used:,} of {window:,} tokens). Do not start new tasks. "
        "1) Commit finished work, then update 4-status.md for the module you are building: task statuses, branch, "
        "the exact next step for the task in progress, any blockers, and a log line. "
        "2) Then tell the user to start a new session (/clear or a fresh `claude` session) and resume "
        "with /module-builder <module>. Keep this reply short."
    )
    print(json.dumps({"decision": "block", "reason": reason,
                      "systemMessage": f"module-builder: context {pct:.0%} full. Saving handoff, then start a new session."}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
