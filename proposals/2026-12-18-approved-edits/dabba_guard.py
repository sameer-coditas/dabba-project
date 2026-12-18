#!/usr/bin/env python3
"""Dabba harness guard.

One entry point for every Claude Code hook the harness uses, plus a small CLI for humans.

    python3 .claude/hooks/dabba_guard.py hook            # reads hook JSON on stdin (all events)
    python3 .claude/hooks/dabba_guard.py scan [paths]    # scan files against rules.json
    python3 .claude/hooks/dabba_guard.py status          # integrity, unlocks, stale rule sources
    python3 .claude/hooks/dabba_guard.py check-sources   # every rule's cited sentence still in its doc?
    python3 .claude/hooks/dabba_guard.py relock          # HUMAN ONLY: accept current docs/harness as baseline

Rules live in .claude/harness/rules.json. The standards themselves live in docs/; this file only
enforces them. See .claude/harness/README.md.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import posixpath
import re
import shlex
import subprocess
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARNESS_ROOT = HERE.parent.parent              # the project this harness belongs to
RULES_REL = ".claude/harness/rules.json"
LOCK_REL = ".claude/harness/docs.lock.json"
STATE_DIR = Path(tempfile.gettempdir()) / "dabba-harness"

SKIP_DIRS = {"node_modules", "dist", "build", "coverage", ".git", ".turbo", ".vite", ".next", "__pycache__", ".pnpm-store"}
LOCK_EXCLUDE = re.compile(r"(^|/)(\.DS_Store|__pycache__(/.*)?|[^/]+\.pyc)$|^\.claude/harness/docs\.lock\.json$|^\.claude/settings\.local\.json$")
ATTRIBUTION_RE = re.compile(r"co-authored-by:\s*claude|generated\s+with\s+\[?claude\s*code|noreply@anthropic\.com|🤖\s*generated", re.I)
DENY_TAIL = ("Fix the change so it complies. Do not route around this check (Bash, another path, renaming); "
             "if you believe the rule or the doc is wrong, stop and ask the user.")


# --------------------------------------------------------------------------- utilities

def glob_re(pattern: str) -> re.Pattern[str]:
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"; i += 3
        elif pattern.startswith("**", i):
            out += ".*"; i += 2
        elif pattern[i] == "*":
            out += "[^/]*"; i += 1
        elif pattern[i] == "?":
            out += "[^/]"; i += 1
        elif pattern[i] == "{" and "}" in pattern[i:]:
            j = pattern.index("}", i)
            out += "(?:" + "|".join(re.escape(x) for x in pattern[i + 1:j].split(",")) + ")"; i = j + 1
        else:
            out += re.escape(pattern[i]); i += 1
    return re.compile("^" + out + "$")


def find_root(path: Path) -> Path:
    """Project root for a path: nearest ancestor with docs/01-product (works inside worktrees)."""
    for p in [path, *path.parents]:
        if (p / "docs" / "01-product").is_dir():
            return p
    return HARNESS_ROOT


def rel_to(root: Path, path: Path) -> str | None:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def is_comment(line: str) -> bool:
    s = line.lstrip()
    return s.startswith(("//", "/*", "* ", "*/", "--", "# ")) or s == "*"


def unlocked(env_name: str) -> bool:
    return os.environ.get(env_name, "").strip().lower() in {"1", "true", "yes", "on"}


def session_dir(session_id: str) -> Path:
    d = STATE_DIR / re.sub(r"[^\w-]", "_", session_id or "nosession")
    d.mkdir(parents=True, exist_ok=True)
    return d


# --------------------------------------------------------------------------- rules

class Rule:
    def __init__(self, d: dict, sets: dict[str, list[str]]):
        self.id: str = d["id"]
        self.kind: str = d.get("kind", "line")
        self.severity: str = d.get("severity", "block")
        self.paths = [glob_re(p) for p in _expand(d.get("paths", ["**"]), sets)]
        self.exclude = [glob_re(p) for p in _expand(d.get("exclude", []), sets)]
        self.pattern = re.compile(d["pattern"], re.M) if d.get("pattern") else None
        self.unless = re.compile(d["unless"]) if d.get("unless") else None
        self.when = re.compile(d["when"]) if d.get("when") else None
        self.requires = re.compile(d["requires"]) if d.get("requires") else None
        self.segment: str | None = d.get("segment")
        self.include_comments: bool = d.get("include_comments", False)
        self.banned: dict[str, str] = d.get("banned", {})
        self.message: str = d.get("message", "")
        self.source: dict = d.get("source", {})

    def applies(self, rel: str) -> bool:
        if any(part in SKIP_DIRS for part in rel.split("/")[:-1]):
            return False
        return any(p.match(rel) for p in self.paths) and not any(e.match(rel) for e in self.exclude)


def _expand(items: list[str], sets: dict[str, list[str]]) -> list[str]:
    out: list[str] = []
    for it in items:
        out.extend(sets.get(it[1:], []) if it.startswith("@") else [it])
    return out


class Config:
    def __init__(self, data: dict):
        self.data = data
        sets = data.get("path_sets", {})
        self.rules = [Rule(r, sets) for r in data.get("rules", [])]
        self.protected = []
        for z in data.get("protected", []):
            self.protected.append({**z, "_paths": [glob_re(p) for p in z.get("paths", [])],
                                   "_except": [glob_re(p) for p in z.get("except", [])],
                                   "_bash": re.compile(z["bash_pattern"]) if z.get("bash_pattern") else None})
        self.zones = [{**z, "_re": re.compile(z["pattern"])} for z in data.get("zones", [])]
        self.process_sources: dict = data.get("process_sources", {})

    def zone_for(self, rel: str) -> dict | None:
        for z in self.protected:
            if any(p.match(rel) for p in z["_paths"]) and not any(e.match(rel) for e in z["_except"]):
                return z
        return None


_CONFIG: Config | None = None


def config() -> Config:
    global _CONFIG
    if _CONFIG is None:
        _CONFIG = Config(json.loads((HARNESS_ROOT / RULES_REL).read_text(encoding="utf-8")))
    return _CONFIG


def src(sid: str) -> str:
    s = config().process_sources.get(sid, {})
    return f"{s.get('doc', '?')} (\"{s.get('quote', '')}\")" if s else ""


# --------------------------------------------------------------------------- scanning

def _mask_migration_up(text: str) -> str:
    """Keep only the body of `up(`; blank out the rest but keep line numbers."""
    m_up = re.search(r"\b(?:async\s+)?up\s*\(", text)
    if not m_up:
        return text
    m_down = re.search(r"\b(?:async\s+)?down\s*\(", text[m_up.end():])
    end = m_up.end() + m_down.start() if m_down else len(text)
    def blank(s: str) -> str:
        return re.sub(r"[^\n]", "", s)
    return blank(text[:m_up.start()]) + text[m_up.start():end] + blank(text[end:])


IMPORT_RE = re.compile(r"""\bfrom\s*['"]([^'"]+)['"]|\bimport\s*\(\s*['"]([^'"]+)['"]|\brequire\s*\(\s*['"]([^'"]+)['"]|^\s*import\s*['"]([^'"]+)['"]""")


def _resolve(rel: str, spec: str, anchor: str, prefix: str) -> str | None:
    if spec.startswith("."):
        return posixpath.normpath(posixpath.join(posixpath.dirname(rel), spec))
    m = re.search(rf"(?:^|/)({anchor}/.*)$", spec)
    return prefix + m.group(1) if m else None


def _imports(text: str):
    for i, line in enumerate(text.splitlines(), 1):
        if is_comment(line):
            continue
        for m in IMPORT_RE.finditer(line):
            yield i, line, next(g for g in m.groups() if g)


def _cross_module(rel: str, text: str):
    own = re.match(r"apps/api/src/modules/([^/]+)/", rel)
    for i, line, spec in _imports(text):
        target = _resolve(rel, spec, "modules", "apps/api/src/")
        tm = re.match(r"apps/api/src/modules/([^/]+)(?:/(.*))?$", target or "")
        if not tm:
            continue
        rest = re.sub(r"\.(ts|js)$", "", tm.group(2) or "")
        if own and tm.group(1) != own.group(1) and rest not in ("", "index"):
            yield i, line
        elif not own and re.match(r"(entities|repositories)(/|$)", rest):
            yield i, line


def _cross_portal(rel: str, text: str):
    own = re.match(r"apps/web/src/portals/([^/]+)/", rel)
    in_shared = rel.startswith("apps/web/src/shared/")
    for i, line, spec in _imports(text):
        target = _resolve(rel, spec, "portals", "apps/web/src/")
        tm = re.match(r"apps/web/src/portals/([^/]+)", target or "")
        if tm and ((own and tm.group(1) != own.group(1)) or in_shared):
            yield i, line


PINNED_RE = re.compile(r"^(?:\d+\.\d+\.\d+(?:[-+][\w.-]+)?|workspace:.*|catalog:.*|link:.*|file:.*|npm:[^@]+@\d+\.\d+\.\d+.*)$")


def _package_json(rule: Rule, text: str):
    try:
        data = json.loads(text)
    except ValueError:
        return
    for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        deps = data.get(section) or {}
        if not isinstance(deps, dict):
            continue
        for name, ver in deps.items():
            snippet = f'"{name}": "{ver}"'
            for banned, why in rule.banned.items():
                if name == banned or (banned.endswith("/*") and name.startswith(banned[:-1])):
                    yield snippet, f"`{name}` is not in the agreed stack ({why})."
            if section != "peerDependencies" and not PINNED_RE.match(str(ver)):
                yield snippet, f"`{name}` must be pinned to an exact version (got `{ver}`)."


def scan_text(rel: str, text: str, cfg: Config | None = None) -> list[dict]:
    cfg = cfg or config()
    found: list[dict] = []

    def add(rule: Rule, line_no: int, line: str, extra: str = ""):
        found.append({"rule": rule, "line": line_no, "text": line.strip()[:200], "extra": extra})

    for rule in cfg.rules:
        if not rule.applies(rel):
            continue
        if rule.kind == "forbidden_file":
            add(rule, 0, rel)
        elif rule.kind == "package_json":
            for snippet, why in _package_json(rule, text):
                add(rule, 0, snippet, why)
        elif rule.kind == "cross_module_import":
            for i, line in _cross_module(rel, text):
                add(rule, i, line)
        elif rule.kind == "cross_portal_import":
            for i, line in _cross_portal(rel, text):
                add(rule, i, line)
        elif rule.kind == "file_requires":
            m = rule.when.search(text) if rule.when else None
            if m and not (rule.requires and rule.requires.search(text)):
                line_no = text.count("\n", 0, m.start()) + 1
                add(rule, line_no, text.splitlines()[line_no - 1] if text else "")
        elif rule.pattern:
            body = _mask_migration_up(text) if rule.segment == "migration_up" else text
            for i, line in enumerate(body.splitlines(), 1):
                if not rule.include_comments and is_comment(line):
                    continue
                if rule.pattern.search(line) and not (rule.unless and rule.unless.search(line)):
                    add(rule, i, line)
    return found


def new_findings(rel: str, old: str, new: str) -> list[dict]:
    """Findings present in `new` that were not already present in `old` (so legacy issues don't block edits)."""
    before = Counter((f["rule"].id, f["text"], f["extra"]) for f in scan_text(rel, old)) if old else Counter()
    out = []
    for f in scan_text(rel, new):
        k = (f["rule"].id, f["text"], f["extra"])
        if before[k] > 0:
            before[k] -= 1
        else:
            out.append(f)
    return out


def format_findings(rel: str, findings: list[dict]) -> str:
    lines = []
    for f in findings:
        r: Rule = f["rule"]
        where = f"{rel}:{f['line']}" if f["line"] else rel
        lines.append(f"- [{r.id}] {where}  `{f['text']}`")
        lines.append(f"  Why: {f['extra'] + ' ' if f['extra'] else ''}{r.message}")
        if r.source:
            lines.append(f"  Source: {r.source.get('doc')} — \"{r.source.get('quote')}\"")
    return "\n".join(lines)


# --------------------------------------------------------------------------- docs-side checks

ID_RE = r"(?:[A-Z]{1,4}(?:-[A-Z0-9]+)*-\d{1,4}|[CKROF]\d{1,2})"
ID_DEF_RES = [re.compile(rf"^\|\s*\**\s*({ID_RE})\b"), re.compile(rf"^#{{1,6}}\s+({ID_RE})\b"),
              re.compile(rf"^\s*[-*]\s+\*\*({ID_RE})\b")]


def defined_ids(text: str) -> set[str]:
    ids = set()
    for line in text.splitlines():
        for r in ID_DEF_RES:
            m = r.match(line)
            if m:
                ids.add(m.group(1))
    return ids


def removed_ids(old: str, new: str) -> set[str]:
    return defined_ids(old) - defined_ids(new)


def adr_violation(rel: str, old: str, new: str) -> str | None:
    if not re.match(r"docs/05-adr/\d{4}-.*\.md$", rel) or not old:
        return None
    if not re.search(r"\*\*Status:\*\*\s*Accepted", old):
        return None
    changed = [l for l in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0)
               if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    if all(re.match(r"^[+-]\s*-\s*\*\*Status:\*\*", l) for l in changed):
        return None
    return (f"{rel} is an Accepted ADR. Only its Status line may change (e.g. 'Superseded by ADR-xxxx'); "
            f"record the new decision in a new ADR. Source: {src('ADR-IMMUTABLE')}")


def done_count(text: str) -> int:
    return len(re.findall(r"\|\s*done\s*\|", text, re.I))


# --------------------------------------------------------------------------- integrity lock

def protected_files(root: Path) -> list[str]:
    cfg = config()
    out = []
    for base in ["docs", "Conversation", ".claude"]:
        bp = root / base
        if not bp.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(bp):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                rel = rel_to(root, Path(dirpath) / fn)
                if rel and not LOCK_EXCLUDE.search(rel) and cfg.zone_for(rel):
                    out.append(rel)
    if (root / "CLAUDE.md").is_file():
        out.append("CLAUDE.md")
    return sorted(out)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lock_diff(root: Path) -> dict[str, list[str]] | None:
    lock_path = root / LOCK_REL
    if not lock_path.is_file():
        return None
    try:
        locked = json.loads(lock_path.read_text(encoding="utf-8")).get("files", {})
    except ValueError:
        return {"changed": [LOCK_REL], "added": [], "removed": []}
    current = {rel: sha(root / rel) for rel in protected_files(root)}
    return {"changed": sorted(k for k in current if k in locked and locked[k] != current[k]),
            "added": sorted(k for k in current if k not in locked),
            "removed": sorted(k for k in locked if k not in current)}


def write_lock(root: Path) -> dict:
    files = {rel: sha(root / rel) for rel in protected_files(root)}
    data = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "note": "Checksums of protected sources. Regenerate only with `dabba_guard.py relock`, run by a human outside Claude Code.",
            "files": files}
    (root / LOCK_REL).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


def stale_sources(root: Path) -> list[str]:
    """Rules whose cited sentence no longer appears in the cited doc."""
    cfg = config()
    items = [(r.id, r.source) for r in cfg.rules] + [(z["id"], z.get("source", {})) for z in cfg.protected] \
        + list(cfg.process_sources.items())
    norm = lambda s: re.sub(r"\s+", " ", s).strip()
    out, cache = [], {}
    for rid, s in items:
        doc, quote = s.get("doc"), s.get("quote")
        if not doc or not quote:
            out.append(f"{rid}: no source cited")
            continue
        path = Path(os.path.expanduser(doc)) if doc.startswith("~") else root / doc
        if doc not in cache:
            cache[doc] = norm(read_text(path)) if path.is_file() else None
        if cache[doc] is None:
            out.append(f"{rid}: cited doc {doc} not found")
        elif norm(quote) not in cache[doc]:
            out.append(f"{rid}: cited sentence no longer in {doc}: \"{quote}\"")
    return out


def removed_citations(rel: str, old: str, new: str) -> list[str]:
    """Rule ids whose cited sentence in `rel` this edit removes (so check-sources would go stale)."""
    cfg = config()
    items = [(r.id, r.source) for r in cfg.rules] + [(z["id"], z.get("source", {})) for z in cfg.protected] \
        + list(cfg.process_sources.items())
    norm = lambda s: re.sub(r"\s+", " ", s).strip()
    old_n, new_n = norm(old), norm(new)
    return sorted({rid for rid, s in items
                   if s.get("doc") == rel and s.get("quote") and norm(s["quote"]) in old_n and norm(s["quote"]) not in new_n})


# --------------------------------------------------------------------------- approved edits to ask-mode files
#
# A PreToolUse "ask" means the user saw the edit and decided. PostToolUse runs only if the tool actually ran,
# so a PostToolUse for an ask-mode protected file is the user's approval. Record the file's resulting hash for
# the session; the Stop gate then accepts that exact content. Any later change (Bash, an editor, another edit
# that was not approved) gives a different hash and is flagged again. The baseline itself still changes only
# through `relock`, run by a human.

# Modes in which a hook "ask" is not documented to reach a human (code.claude.com/docs/en/permission-modes).
# In these an edit is not taken as approval: the old behaviour applies and the user relocks. Default, plan and
# auto mode are documented to show hook-forced prompts. If you confirm that acceptEdits still prompts for a
# hook "ask", remove it from this set.
NO_PROMPT_MODES = {"bypassPermissions", "dontAsk", "acceptEdits"}


def _approvals_file(session_id: str) -> Path:
    return session_dir(session_id) / "approved.json"


def load_approvals(session_id: str) -> dict[str, str]:
    try:
        data = json.loads(_approvals_file(session_id).read_text(encoding="utf-8"))
        return {k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, str)}
    except (OSError, ValueError, AttributeError):
        return {}


def post_write(inp: dict) -> dict | None:
    ti = inp.get("tool_input") or {}
    raw = ti.get("file_path") or ti.get("notebook_path")
    if not raw or inp.get("permission_mode") in NO_PROMPT_MODES:
        return None
    path = Path(raw) if os.path.isabs(raw) else Path(inp.get("cwd") or os.getcwd()) / raw
    root = find_root(path.parent)
    rel = rel_to(root, path)
    zone = config().zone_for(rel) if rel else None
    if not zone or zone.get("mode") != "ask" or unlocked(zone["unlock_env"]) or not path.is_file():
        return None
    approvals = load_approvals(inp.get("session_id", ""))
    approvals[rel] = sha(path)
    _approvals_file(inp.get("session_id", "")).write_text(json.dumps(approvals, indent=2), encoding="utf-8")
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
            f"[APPROVED-EDIT] {rel}: the user approved this edit; the stop gate accepts this content for the rest of the "
            f"session. It differs from the baseline until a human runs relock."}}


# --------------------------------------------------------------------------- hook: PreToolUse (Write/Edit)

def _apply_edit(tool: str, ti: dict, old: str) -> tuple[str, str]:
    """Return (old_text, new_text) to compare. Falls back to fragments when the edit can't be applied."""
    if tool == "Write":
        return old, ti.get("content", "")
    edits = ti.get("edits") if tool == "MultiEdit" else [ti]
    new = old
    for e in edits or []:
        o, n = e.get("old_string", ""), e.get("new_string", "")
        if o and o in new:
            new = new.replace(o, n) if e.get("replace_all") else new.replace(o, n, 1)
        else:
            return "\n".join(x.get("old_string", "") for x in edits), "\n".join(x.get("new_string", "") for x in edits)
    return old, new


def pre_write(inp: dict) -> dict | None:
    tool = inp.get("tool_name", "")
    ti = inp.get("tool_input") or {}
    raw = ti.get("file_path") or ti.get("notebook_path")
    if not raw:
        return None
    path = Path(raw) if os.path.isabs(raw) else Path(inp.get("cwd") or os.getcwd()) / raw
    root = find_root(path.parent if not path.exists() else path)
    rel = rel_to(root, path)
    if rel is None:
        return None
    cfg = config()
    existed = path.is_file()
    old_full = read_text(path) if existed else ""
    if tool == "NotebookEdit":
        old, new = old_full, old_full
    else:
        old, new = _apply_edit(tool, ti, old_full)

    deny, ask, context = [], [], []

    # 1. Protected sources
    zone = cfg.zone_for(rel)
    if zone:
        if zone.get("mode") == "ask" and not unlocked(zone["unlock_env"]):
            ask.append(f"[{zone['id']}] {rel}: {zone['message']}")
        elif zone.get("mode") != "ask" and not unlocked(zone["unlock_env"]):
            deny.append(f"[{zone['id']}] {rel} is read-only for agents. {zone['message']} "
                        f"A human can unlock it by starting Claude Code with {zone['unlock_env']}=1. "
                        f"Source: {zone['source']['doc']}")
        else:
            adr = adr_violation(rel, old_full, new)
            if adr:
                deny.append(f"[ADR-IMMUTABLE] {adr}")

    # 1b. Edits that remove a sentence a harness rule cites (the rule would go stale)
    if zone or rel == "CLAUDE.md":
        cited = removed_citations(rel, old_full, new)
        if cited:
            ask.append(f"[SOURCE-CITED] {rel}: this edit removes the sentence that rule(s) {', '.join(cited)} cite. "
                       f"Keep the sentence, or update the quote in .claude/harness/rules.json (DABBA_HARNESS_UNLOCK=1), "
                       f"or check-sources and the self-test will fail.")

    # 2. Permanent IDs (docs and module packs; ux-report findings are regenerated each review)
    if rel.startswith("docs/") and rel.endswith(".md") and not rel.endswith("ux-report.md") and old_full:
        gone = removed_ids(old_full, new)
        if gone:
            deny.append(f"[ID-PERMANENT] {rel}: this change removes ID(s) {', '.join(sorted(gone))}. "
                        f"IDs are permanent: keep the row and mark it Deprecated/dropped instead. Source: {src('ID-PERMANENT')}")

    # 3. Task status: agents never mark `done`
    if re.match(r"docs/modules/[^/]+/4-status\.md$", rel) and done_count(new) > done_count(old_full):
        ask.append(f"[STATUS-NOT-DONE] {rel}: a task is being set to `done`. That needs a merged PR and passing tests "
                   f"as evidence; agents set `in-review`. Approve only if you have that evidence. Source: {src('STATUS-NOT-DONE')}")

    # 4. Code rules from rules.json (only newly introduced findings)
    if not zone:
        findings = new_findings(rel, old, new)
        blocks = [f for f in findings if f["rule"].severity == "block"]
        asks = [f for f in findings if f["rule"].severity == "ask"]
        warns = [f for f in findings if f["rule"].severity == "warn"]
        if blocks:
            deny.append(format_findings(rel, blocks))
        if asks:
            ask.append(format_findings(rel, asks))
        if warns:
            context.append("Dabba harness warnings (not blocking):\n" + format_findings(rel, warns))

    # 5. Editing a migration that existed before this session
    if re.match(r"apps/api/src/db/migrations/", rel) and existed:
        start = session_start(inp.get("session_id", ""))
        if start and path.stat().st_mtime < start:
            ask.append(f"[MIGRATION-EDIT-EXISTING] {rel} existed before this session. Released migrations are never edited; "
                       f"add a new migration (expand → migrate → contract). Source: {src('MIGRATION-EDIT-EXISTING')}")

    # 6. Risk-area reminders, once per zone per session
    if not zone:
        context.extend(zone_reminders(inp.get("session_id", ""), rel))

    return pre_decision(deny, ask, context)


def zone_reminders(session_id: str, rel: str) -> list[str]:
    out = []
    sd = session_dir(session_id)
    for z in config().zones:
        if z["_re"].search(rel):
            flag = sd / f"zone-{z['id']}"
            if not flag.exists():
                flag.touch()
                out.append(z["text"])
    return out


def pre_decision(deny: list[str], ask: list[str], context: list[str]) -> dict | None:
    hso: dict = {"hookEventName": "PreToolUse"}
    if deny:
        hso["permissionDecision"] = "deny"
        hso["permissionDecisionReason"] = "Dabba harness blocked this (standards from docs/):\n" + "\n".join(deny + ask) + "\n" + DENY_TAIL
    elif ask:
        hso["permissionDecision"] = "ask"
        hso["permissionDecisionReason"] = "Dabba harness needs your approval:\n" + "\n".join(ask)
    if context:
        hso["additionalContext"] = "\n".join(context)
    return {"hookSpecificOutput": hso} if len(hso) > 1 else None


# --------------------------------------------------------------------------- hook: PreToolUse (Bash)

WRITE_VERBS = r"(?:\brm\b|\bmv\b|\bcp\b|\btruncate\b|\bchmod\b|\bchown\b|\bln\b|\bunlink\b|\btouch\b|\binstall\b|\brsync\b|\bdd\b|\bpatch\b|\bshred\b)"


def _protected_bash_hits(cmd: str) -> list[str]:
    hits = []
    for z in config().protected:
        pat = z["_bash"]
        if not pat or unlocked(z["unlock_env"]):
            continue
        p = pat.pattern
        checks = [
            rf"(?:>>?|>\|)\s*['\"]?[^\s'\";|&]*?{p}",                     # redirect into it
            rf"\btee\b[^|;&\n]*{p}",                                     # tee into it
            rf"\b(?:sed|perl|ruby)\b[^|;&\n]*\s-i[^|;&\n]*{p}",          # in-place edit
            rf"{WRITE_VERBS}[^|;&\n]*{p}",                               # file ops
            rf"\bgit\s+(?:checkout|restore|rm|mv|clean|stash|apply|am)\b[^|;&\n]*{p}",
            rf"\bfind\b[^|;&\n]*{p}[^|;&\n]*(?:-delete|-exec|-execdir)",
            rf"\b(?:python3?|node|ruby|perl|deno|bun)\b[^\n]*{p}[^\n]*(?:open\(|write|unlink|remove|rename|rmSync|rmdir)",
            rf"\b(?:python3?|node|ruby|perl|deno|bun)\b[^\n]*(?:open\(|write|unlink|remove|rename|rmSync|rmdir)[^\n]*{p}",
        ]
        if any(re.search(c, cmd) for c in checks):
            hits.append(f"[{z['id']}] {z['message']} (unlock: {z['unlock_env']}=1, set by a human when starting Claude Code)")
    # `cd docs && <write>` style: the path no longer appears next to the write
    m = re.search(r"\bcd\s+['\"]?(?:[^\s;&|'\"]*/)?(docs(?!/modules)|Conversation|\.claude)(?:/[^\s;&|'\"]*)?['\"]?\s*(?:&&|;|\n)", cmd)
    if m and re.search(rf"(?:>>?\s*\S|\btee\b|\s-i\b|{WRITE_VERBS})", cmd[m.end():]):
        env = "DABBA_HARNESS_UNLOCK" if m.group(1) == ".claude" else "DABBA_DOCS_UNLOCK"
        if not unlocked(env):
            hits.append(f"[PROTECT] Writing inside {m.group(1)}/ after cd is not allowed (unlock: {env}=1, set by a human).")
    return hits


def _commit_messages(cmd: str) -> list[str]:
    msgs = []
    for hd in re.finditer(r"<<-?\s*['\"]?(\w+)['\"]?\n(.*?)\n\s*\1\b", cmd, re.S):
        msgs.append(hd.group(2))
    try:
        toks = shlex.split(cmd, posix=True)
    except ValueError:
        toks = []
    for i, t in enumerate(toks):
        if t in ("-m", "--message") and i + 1 < len(toks):
            v = toks[i + 1]
            if "<<" not in v:
                msgs.append(v)
        elif t.startswith("--message="):
            msgs.append(t.split("=", 1)[1])
    if not msgs:
        m = re.search(r"-m\s+(['\"])(.*?)\1", cmd, re.S)
        if m:
            msgs.append(m.group(2))
    return msgs


COMMIT_SUBJECT_RE = re.compile(r"^(feat|fix|chore|refactor|test|docs|build|ci|perf|style|revert)\([a-z0-9][a-z0-9-]*\)!?: \S.*")
TRACE_ID_RE = re.compile(r"\b(?:[CKFDOP]-\d{2}|T-\d{2,3}|TC-[A-Z0-9]+-\d{3}|ADR-\d{4})\b|#\d+")
BRANCH_RE = re.compile(r"^(?:main|(?:feat|fix|chore|docs|hotfix)/[a-z0-9][a-z0-9._-]*)$")


def _git_branch(cwd: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", cwd, "symbolic-ref", "--short", "-q", "HEAD"], capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _gh_arg(toks: list[str], *names: str) -> str | None:
    for i, t in enumerate(toks):
        for n in names:
            if t == n and i + 1 < len(toks):
                return toks[i + 1]
            if t.startswith(n + "="):
                return t.split("=", 1)[1]
    return None


def pre_bash(inp: dict) -> dict | None:
    cmd: str = (inp.get("tool_input") or {}).get("command", "") or ""
    cwd = inp.get("cwd") or os.getcwd()
    root = find_root(Path(cwd))
    deny, ask = [], []

    # Protected sources written through the shell
    deny.extend(_protected_bash_hits(cmd))

    # The harness can't be switched off or re-baselined by an agent
    if re.search(r"dabba_guard\.py\b[^\n]*\brelock\b", cmd):
        deny.append("[HARNESS] `relock` accepts changed docs as the new baseline; only a human runs it, in their own terminal.")
    if re.search(r"disableAllHooks|DABBA_(?:DOCS|HARNESS)_UNLOCK", cmd):
        deny.append("[HARNESS] Agents may not disable hooks or set harness unlock variables.")

    # Package manager and commands that need code to exist
    if re.search(r"(?:^|[;&|(]\s*|\s)(?:npm\s+(?:i|install|ci|add|uninstall|update)\b|yarn\b|bun\s+(?:i|install|add)\b)", cmd):
        deny.append(f"[PM-PNPM] Use pnpm (workspaces). Source: {src('PM-PNPM')}")
    if re.search(r"\bpnpm\s+(?:test|lint|typecheck|build|run|exec|-r|--recursive|--filter|-F)\b", cmd) and not (root / "package.json").is_file():
        deny.append(f"[NO-COMMANDS-BEFORE-CODE] There is no package.json yet, so this command doesn't exist. Source: {src('NO-COMMANDS-BEFORE-CODE')}")
    if re.search(r"\btypeorm\b[^\n]*\bschema:(?:sync|drop)\b|\bschema:(?:sync|drop)\b", cmd):
        deny.append(f"[TYPEORM-NO-SCHEMA-SYNC] Schema changes go through migrations only. Source: {src('TYPEORM-NO-SCHEMA-SYNC')}")

    # Direct SQL against append-only tables
    if re.search(r"(?i)\b(?:update|delete\s+from|truncate(?:\s+table)?)\s+\"?(?:ledger_entr(?:y|ies)|journals?|order_events?|audit\w*)\b", cmd):
        deny.append(f"[DB-APPEND-ONLY] ledger, journal, order_event and audit rows are never updated or deleted. Source: {src('DB-APPEND-ONLY')}")
    if re.search(r"(?i)\bdrop\s+(?:table|database|schema)\b", cmd) and re.search(r"\b(?:psql|pg_|docker\s+(?:compose\s+)?exec)\b", cmd):
        ask.append("[DB-DESTRUCTIVE] This drops a table/database/schema. Confirm it is a local throwaway database.")

    # Git workflow
    if re.search(r"\bgit\b[^\n]*--no-verify\b", cmd):
        deny.append(f"[GIT-NO-VERIFY-BYPASS] Don't skip git hooks. Source: {src('GIT-NO-VERIFY-BYPASS')}")
    if re.search(r"\bgit\s+push\b[^\n]*(?:\s--force\b|\s-f\b|\s--force-with-lease\b|\s\+\S)", cmd):
        deny.append(f"[GIT-NO-MAIN] No force-push. Source: {src('GIT-NO-MAIN')}")
    if re.search(r"\bgit\s+push\b[^\n;&|]*(?:\s|:)(?:main|master)\b", cmd):
        deny.append(f"[GIT-NO-MAIN] No direct push to main; open a PR from a short-lived branch. Source: {src('GIT-NO-MAIN')}")
    if re.search(r"\bgh\s+pr\s+merge\b|\bgit\s+merge\b[^\n]*\b(?:main|master)\b", cmd):
        deny.append(f"[GIT-NO-MERGE] Agents never merge; the author merges after approval and green CI. Source: {src('GIT-NO-MERGE')}")
    for m in re.finditer(r"\bgit\s+(?:checkout\s+-[bB]|switch\s+(?:-c|-C|--create)|worktree\s+add\b[^\n]*?\s-[bB])\s+([^\s;&|]+)", cmd):
        if not BRANCH_RE.match(m.group(1)):
            deny.append(f"[GIT-BRANCH-NAME] Branch `{m.group(1)}` must be feat|fix|chore|docs|hotfix/<issue>-slug (lowercase). Source: {src('GIT-BRANCH-NAME')}")
    if re.search(r"\bgit\s+(?:-C\s+\S+\s+)?commit\b", cmd):
        if (Path(cwd) / ".git").exists() or _git_branch(cwd):
            branch = _git_branch(cwd)
            if branch in ("main", "master"):
                deny.append(f"[GIT-NO-MAIN] You are on `{branch}`. Create a feat/fix/chore/docs branch first; never commit to main. Source: {src('GIT-NO-MAIN')}")
        for msg in _commit_messages(cmd):
            subject = msg.strip().splitlines()[0] if msg.strip() else ""
            if not COMMIT_SUBJECT_RE.match(subject):
                deny.append(f"[GIT-COMMIT-FORMAT] Subject `{subject[:80]}` must be a Conventional Commit with a scope, "
                            f"e.g. `feat(subscriptions): skip a day before cutoff (C-05)`. Source: {src('GIT-COMMIT-FORMAT')}")
            elif subject.startswith(("feat", "fix")) and not TRACE_ID_RE.search(msg):
                deny.append(f"[GIT-COMMIT-FORMAT] feat/fix commits cite a requirement, task or test ID (C-05, T-03, TC-AUTH-004, ADR-0007 or #issue). "
                            f"Source: {src('GIT-COMMIT-FORMAT')}")
    if re.search(r"\bgh\s+pr\s+create\b", cmd):
        try:
            toks = shlex.split(cmd)
        except ValueError:
            toks = []
        title = _gh_arg(toks, "--title", "-t")
        body = _gh_arg(toks, "--body", "-b")
        body_file = _gh_arg(toks, "--body-file", "-F")
        if body_file and body is None:
            body = read_text(Path(cwd) / body_file)
        if title is not None and not COMMIT_SUBJECT_RE.match(title):
            deny.append(f"[GIT-COMMIT-FORMAT] PR title must be a Conventional Commit with a scope and requirement ID. Source: {src('GIT-COMMIT-FORMAT')}")
        if body is None or any(h not in body for h in ("## What & why", "## How I tested", "## Risk & rollout", "## Checklist")):
            deny.append(f"[PR-TEMPLATE] PR body must follow the template in docs/04-engineering/pr-guidelines.md "
                        f"(What & why, How I tested, Risk & rollout, Checklist). Source: {src('PR-TEMPLATE')}")

    if re.search(r"\b(?:git\s+(?:commit|tag|notes)|gh\s+(?:pr|issue|release|api))\b", cmd) and ATTRIBUTION_RE.search(cmd):
        deny.append(f"[NO-AI-ATTRIBUTION] Remove the Claude/AI attribution line from commit messages, PRs and tickets. Source: {src('NO-AI-ATTRIBUTION')}")

    if re.search(r"\bgit\s+(?:reset\s+--hard|clean\s+-[a-zA-Z]*f|checkout\s+--\s+\.|restore\s+\.)", cmd):
        ask.append("[GIT-DESTRUCTIVE] This discards local work.")

    return pre_decision(deny, ask, [])


def pre_mcp(inp: dict) -> dict | None:
    blob = json.dumps(inp.get("tool_input") or {}, ensure_ascii=False)
    if ATTRIBUTION_RE.search(blob):
        return pre_decision([f"[NO-AI-ATTRIBUTION] Remove the Claude/AI attribution from content sent to shared tools "
                             f"(Jira, Confluence, Slack, PRs). Source: {src('NO-AI-ATTRIBUTION')}"], [], [])
    return None


# --------------------------------------------------------------------------- hook: session / subagent / stop

def session_start(session_id: str) -> float | None:
    f = session_dir(session_id) / "start"
    try:
        return float(f.read_text())
    except (OSError, ValueError):
        return None


def _invariants(root: Path) -> str:
    text = read_text(root / "CLAUDE.md")
    m = re.search(r"^## Invariants that must never break\n(.*?)(?=^## )", text, re.S | re.M)
    return m.group(1).strip() if m else "See CLAUDE.md § Invariants."


def _integrity_line(root: Path) -> str:
    diff = lock_diff(root)
    if diff is None:
        return "Integrity lock: MISSING (.claude/harness/docs.lock.json). Ask the user to run relock."
    bad = diff["changed"] + diff["added"] + diff["removed"]
    if not bad:
        return "Integrity lock: OK (protected docs unchanged since last relock)."
    return ("Integrity lock: protected files differ from the approved baseline: " + ", ".join(bad[:12])
            + (" …" if len(bad) > 12 else "") + ". Do not build on unapproved doc changes; tell the user.")


def brief(root: Path, for_subagent: bool) -> str:
    cfg = config()
    unl = [z["unlock_env"] for z in cfg.protected if unlocked(z["unlock_env"])]
    stale = stale_sources(root)
    lines = [
        "DABBA HARNESS ACTIVE. The standards in docs/ are binding; hooks enforce them on every tool call (yours and any subagent's).",
        "- Read-only for agents: docs/ (except docs/modules/), Conversation/, .claude/. CLAUDE.md edits need user approval."
        + (f" Unlocked by the user this session: {', '.join(sorted(set(unl)))}." if unl else ""),
        f"- Every Write/Edit under apps/ and packages/ is checked against {len(cfg.rules)} rules in .claude/harness/rules.json, each tied to a doc sentence. "
        "Bash-made changes are rescanned when you stop.",
        "- IDs (C-01, K1, TC-…, T-…, AC-…) are permanent. Agents set tasks to in-review, never done.",
        "- Git: branches feat|fix|chore|docs|hotfix/<issue>-slug; Conventional Commit with scope (+ requirement/task ID for feat/fix); "
        "never commit or push to main, force-push or merge; no AI attribution anywhere.",
        "- Open policy values (cutoff, commission %, compensation, trial, referral, box deposit, gateway, notifications, cook count) "
        "come from config. Defaults only in *policy-defaults* files, marked (assumed).",
        "- If a hook denies something: fix the change to comply. Never route around it. If a rule or doc looks wrong, stop and ask the user.",
        "- Stop and ask before touching money/ledger rules, capacity/assignment, auth/permissions, destructive migrations, open policy questions, or anything that contradicts the spec.",
        _integrity_line(root),
    ]
    if stale:
        lines.append("Stale rule sources (docs changed under these rules; tell the user): " + "; ".join(stale[:6]))
    if for_subagent:
        lines.append("Invariants (CLAUDE.md):\n" + _invariants(root))
    return "\n".join(lines)


def on_session_start(inp: dict) -> dict:
    sd = session_dir(inp.get("session_id", ""))
    if inp.get("source") in (None, "startup", "clear") or not (sd / "start").exists():
        (sd / "start").write_text(str(time.time()))
        for f in sd.glob("zone-*"):
            f.unlink()
    root = find_root(Path(inp.get("cwd") or HARNESS_ROOT))
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": brief(root, False)}}


def on_subagent_start(inp: dict) -> dict:
    root = find_root(Path(inp.get("cwd") or HARNESS_ROOT))
    return {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": brief(root, True)}}


def changed_files(root: Path, since: float) -> list[Path]:
    out = []
    for base in [root / "apps", root / "packages"]:
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                p = Path(dirpath) / fn
                try:
                    if p.stat().st_mtime >= since - 1:
                        out.append(p)
                except OSError:
                    pass
    for p in root.iterdir():
        if p.is_file() and p.name != "CLAUDE.md":
            try:
                if p.stat().st_mtime >= since - 1:
                    out.append(p)
            except OSError:
                pass
    return out[:3000]


def on_stop(inp: dict) -> dict | None:
    if inp.get("stop_hook_active"):
        return None
    root = find_root(Path(inp.get("cwd") or HARNESS_ROOT))
    since = session_start(inp.get("session_id", "")) or (time.time() - 12 * 3600)
    problems = []
    for p in changed_files(root, since):
        rel = rel_to(root, p)
        if not rel:
            continue
        fs = [f for f in scan_text(rel, read_text(p)) if f["rule"].severity in ("block", "ask")]
        if fs:
            problems.append(format_findings(rel, fs))
    diff = lock_diff(root)
    lock_msg = ""
    approved_note = ""
    if diff:
        bad = diff["changed"] + diff["added"] + diff["removed"]
        approvals = load_approvals(inp.get("session_id", ""))
        approved = [rel for rel in bad if rel in approvals and (root / rel).is_file() and sha(root / rel) == approvals[rel]]
        bad = [rel for rel in bad if rel not in approved]
        if approved:
            approved_note = ("Changed with your approval this session (not blocking): " + ", ".join(approved)
                             + ". Review, then run `python3 .claude/hooks/dabba_guard.py relock` in your own terminal.")
        # Files last modified before this session started can't be this session's doing (the session-start brief
        # already reported them). Deleted files have no mtime, so they stay blocking.
        def before_session(rel: str) -> bool:
            p = root / rel
            return p.is_file() and p.stat().st_mtime < since - 1
        earlier = [rel for rel in bad if before_session(rel)]
        bad = [rel for rel in bad if rel not in earlier]
        if earlier:
            approved_note += ((" " if approved_note else "") + "Changed before this session (not blocking): "
                              + ", ".join(earlier[:20]) + ". Review, then run relock in your own terminal.")
        any_unlock = any(unlocked(z["unlock_env"]) for z in config().protected)
        if bad and not any_unlock:
            lock_msg = ("Protected files changed outside the approved baseline: " + ", ".join(bad[:20])
                        + ". Agents must not change them. If you changed them, revert your change now. "
                          "If the user changed them, tell the user to review and run relock.")
    if not problems and not lock_msg:
        if not approved_note:
            return None
        marker = session_dir(inp.get("session_id", "")) / ("note-" + hashlib.sha256(approved_note.encode()).hexdigest()[:16])
        if marker.exists():                    # say it once per session, not at every stop
            return None
        marker.touch()
        return {"systemMessage": "Dabba harness: " + approved_note}
    reason = "Dabba harness gate (files changed this session):\n" + "\n".join(problems)
    if lock_msg:
        reason += ("\n" if problems else "") + lock_msg
    reason += "\nFix these before finishing (rules marked ask need the user's explicit OK). " + DENY_TAIL
    return {"decision": "block", "reason": reason}


def handle_hook(inp: dict) -> dict | None:
    event = inp.get("hook_event_name", "")
    tool = inp.get("tool_name", "")
    if event == "PreToolUse":
        if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            return pre_write(inp)
        if tool == "Bash":
            return pre_bash(inp)
        if tool.startswith("mcp__"):
            return pre_mcp(inp)
        return None
    if event == "PostToolUse":
        if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            return post_write(inp)
        return None
    if event == "SessionStart":
        return on_session_start(inp)
    if event == "SubagentStart":
        return on_subagent_start(inp)
    if event in ("Stop", "SubagentStop"):
        return on_stop(inp)
    return None


def run_hook() -> int:
    try:
        inp = json.load(sys.stdin)
    except ValueError:
        return 0
    try:
        out = handle_hook(inp)
    except Exception as exc:  # fail closed for writes, open for everything else
        if inp.get("hook_event_name") == "PreToolUse" and inp.get("tool_name") in ("Write", "Edit", "MultiEdit", "Bash"):
            out = pre_decision([], [f"[HARNESS-ERROR] The Dabba guard failed ({type(exc).__name__}: {exc}); "
                                    "approve only if you are sure this change follows docs/."], [])
        else:
            out = None
    if out:
        print(json.dumps(out))
    return 0


# --------------------------------------------------------------------------- CLI

def cli_scan(args: list[str]) -> int:
    root = HARNESS_ROOT
    targets = [Path(a).resolve() for a in args] or [root / "apps", root / "packages", *[p for p in root.iterdir() if p.is_file()]]
    files: list[Path] = []
    for t in targets:
        if t.is_dir():
            for dirpath, dirnames, filenames in os.walk(t):
                dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
                files.extend(Path(dirpath) / f for f in filenames)
        elif t.is_file():
            files.append(t)
    worst = 0
    for p in files:
        rel = rel_to(find_root(p), p)
        if not rel:
            continue
        fs = scan_text(rel, read_text(p))
        if fs:
            print(format_findings(rel, fs))
            if any(f["rule"].severity in ("block", "ask") for f in fs):
                worst = 1
    print(f"Scanned {len(files)} file(s): {'violations found' if worst else 'no blocking violations'}.")
    return worst


def cli_status() -> int:
    root = HARNESS_ROOT
    cfg = config()
    print(f"Rules: {len(cfg.rules)} code rules · {len(cfg.protected)} protected zones · {len(cfg.process_sources)} process checks")
    for z in cfg.protected:
        print(f"  {z['id']}: {', '.join(z['paths'])} → {z['mode']} ({z['unlock_env']}={'ON' if unlocked(z['unlock_env']) else 'off'})")
    print(_integrity_line(root))
    diff = lock_diff(root)
    if diff:
        for k in ("changed", "added", "removed"):
            for f in diff[k]:
                print(f"  {k}: {f}")
    stale = stale_sources(root)
    print("Rule sources: " + ("all cited sentences found." if not stale else f"{len(stale)} stale"))
    for s in stale:
        print("  " + s)
    return 1 if stale or (diff and any(diff.values())) else 0


def cli_relock() -> int:
    if os.environ.get("CLAUDECODE") == "1":
        print("Refusing: relock must be run by a human in their own terminal, not from Claude Code.", file=sys.stderr)
        return 2
    root = HARNESS_ROOT
    diff = lock_diff(root) or {"changed": [], "added": [], "removed": []}
    for k in ("changed", "added", "removed"):
        for f in diff[k]:
            print(f"{k}: {f}")
    touched = set(diff["changed"] + diff["removed"])
    cfg = config()
    affected = [r.id for r in cfg.rules if r.source.get("doc") in touched] + \
               [k for k, s in cfg.process_sources.items() if s.get("doc") in touched]
    if affected:
        print("Rules citing changed docs (review them): " + ", ".join(affected))
    stale = stale_sources(root)
    if stale:
        print("Stale rule sources — update rules.json (with DABBA_HARNESS_UNLOCK=1) before relying on the harness:")
        for s in stale:
            print("  " + s)
    data = write_lock(root)
    print(f"Locked {len(data['files'])} protected files.")
    return 0


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "hook"
    if cmd == "hook":
        return run_hook()
    if cmd == "scan":
        return cli_scan(argv[2:])
    if cmd == "status":
        return cli_status()
    if cmd == "check-sources":
        stale = stale_sources(HARNESS_ROOT)
        print("\n".join(stale) if stale else "All rule sources found in their docs.")
        return 1 if stale else 0
    if cmd == "relock":
        return cli_relock()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
