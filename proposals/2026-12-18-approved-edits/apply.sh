#!/usr/bin/env bash
# Installs the approved-edits fix. HUMAN ONLY: run in your own terminal, not from Claude Code.
# Review README.md and the three .diff files first.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$ROOT"

python3 -B "$HERE/run_tests.py"                       # proposed tests against the proposed guard, before installing

cp "$HERE/dabba_guard.py" .claude/hooks/dabba_guard.py
cp "$HERE/test_guard.py"  .claude/harness/tests/test_guard.py
cp "$HERE/settings.json"  .claude/settings.json
echo "installed guard, self-test and settings"

python3 -B .claude/harness/tests/test_guard.py
python3 .claude/hooks/dabba_guard.py check-sources
echo
echo "Done. Restart Claude Code so the new PostToolUse hook loads, then run:"
echo "  python3 .claude/hooks/dabba_guard.py relock"
