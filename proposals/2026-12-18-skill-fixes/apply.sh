#!/usr/bin/env bash
# Applies the 2026-12-18 skill fixes. HUMAN ONLY: run in your own terminal, not from Claude Code
# (the harness blocks agents from writing .claude/). Review README.md and the diffs first.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$ROOT"

FILES=(
  .claude/scripts/context_guard.py
  .claude/skills/module-builder/SKILL.md
  .claude/skills/module-docs/SKILL.md
  .claude/skills/module-docs/references/tests.md
  .claude/skills/ux-review/SKILL.md
  .claude/agents/standards-reviewer.md
  .claude/harness/README.md
)

for f in "${FILES[@]}"; do
  mkdir -p "$(dirname "$f")"
  cp "$HERE/$f" "$f"
  echo "updated $f"
done

# The per-skill copies are replaced by the shared .claude/scripts/context_guard.py
rm -f .claude/skills/module-builder/scripts/context_guard.py .claude/skills/module-docs/scripts/context_guard.py
rmdir .claude/skills/module-builder/scripts .claude/skills/module-docs/scripts 2>/dev/null || true
find .claude docs -name .DS_Store -delete

python3 -B .claude/harness/tests/test_guard.py
python3 .claude/hooks/dabba_guard.py check-sources
echo
echo "Applied. Check 'git diff' (or the diffs in README.md), then run:"
echo "  python3 .claude/hooks/dabba_guard.py relock"
