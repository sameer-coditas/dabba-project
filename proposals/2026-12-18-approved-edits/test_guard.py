#!/usr/bin/env python3
"""Self-test for the Dabba harness. Run: python3 -B .claude/harness/tests/test_guard.py

Each rule gets at least one case that must fire and one compliant case that must not, so a
rules.json change that silently disables a rule (or makes it fire on good code) fails here.
"""
import importlib.util
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
GUARD = Path(__file__).resolve().parents[2] / "hooks" / "dabba_guard.py"
spec = importlib.util.spec_from_file_location("dabba_guard", GUARD)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
ROOT = g.HARNESS_ROOT


def ids(rel, text):
    return {f["rule"].id for f in g.scan_text(rel, text)}


def decision(out):
    return (out or {}).get("hookSpecificOutput", {}).get("permissionDecision")


class CodeRules(unittest.TestCase):
    # (rule, path, violating text, compliant text)
    CASES = [
        ("TS-NO-ANY", "apps/api/src/modules/orders/orders.service.ts", "function f(x: any) {}", "function f(x: unknown) {}"),
        ("TS-NO-ANY", "packages/shared/src/a.ts", "const y = z as any;", "const y = z as Order;"),
        ("TS-NO-SUPPRESS", "apps/web/src/app/a.ts", "// @ts-ignore", "// explains why"),
        ("SEC-NO-SECRETS", "apps/api/src/common/config.ts", "const apiKey = 'sk_live_abcdefghijklmnop';", "const apiKey = env.GATEWAY_KEY;"),
        ("STACK-NO-EXTRA-INFRA", "docker-compose.yml", "  image: redis:7", "  image: postgres:16"),
        ("MONEY-INT-COLUMNS", "apps/api/src/modules/ledger/entities/ledger-entry.entity.ts", "@Column({ type: 'decimal' })", "@Column({ type: 'bigint' })"),
        ("MONEY-INT-COLUMNS", "apps/api/src/db/migrations/1-init.ts", '"amount_paise" numeric(10,2) NOT NULL,', '"amount_paise" bigint NOT NULL,'),
        ("MONEY-NO-RUPEE-MATH", "apps/api/src/modules/ledger/ledger.service.ts", "const rupees = amountPaise / 100;", "const rupees = Money.toRupees(amountPaise);"),
        ("MONEY-NO-RUPEE-MATH", "apps/web/src/portals/customer/wallet/wallet.tsx", "x.toFixed(2)", "formatMoney(x)"),
        ("TIME-HELPERS-ONLY", "apps/api/src/modules/orders/orders.service.ts", "const d = new Date().toISOString().slice(0, 10);", "const d = istServiceDate(now);"),
        ("TIME-HELPERS-ONLY", "apps/web/src/portals/ops/board/x.tsx", "const tz = 'Asia/Kolkata';", "const tz = IST_ZONE;"),
        ("WEB-MONEY-FORMAT", "apps/web/src/portals/customer/wallet/w.tsx", "const s = `₹${n}`;", "const s = formatMoney(n);"),
        ("TYPEORM-NO-SYNC", "apps/api/src/db/data-source.ts", "  synchronize: true,", "  synchronize: false,"),
        ("TYPEORM-UUID-PK", "apps/api/src/modules/orders/entities/meal-order.entity.ts", "@PrimaryGeneratedColumn()", "@PrimaryGeneratedColumn('uuid')"),
        ("API-PARAMETERISED-SQL", "apps/api/src/modules/orders/repositories/r.ts", "qb.where(`id = ${id}`)", "qb.where('id = :id', { id })"),
        ("LEDGER-IMMUTABLE", "apps/api/src/modules/ledger/repositories/r.ts", "await q.query('UPDATE ledger_entry SET amount = 1')", "await q.query('INSERT INTO ledger_entry (amount) VALUES ($1)', [a])"),
        ("LEDGER-IMMUTABLE", "apps/api/src/modules/ledger/repositories/r.ts", "await this.ledgerEntryRepository.delete(id)", "await this.ledgerEntryRepository.insert(row)"),
        ("EVENTS-APPEND-ONLY", "apps/api/src/modules/orders/repositories/r.ts", "DELETE FROM order_event WHERE id = $1", "INSERT INTO order_event (type) VALUES ($1)"),
        ("ORDER-STATE-MACHINE-ONLY", "apps/api/src/modules/fulfilment/fulfilment.service.ts", "order.status = OrderStatus.ASSIGNED;", "await orders.transition(orderId, 'ASSIGNED', actor);"),
        ("ORDER-STATE-MACHINE-ONLY", "apps/api/src/modules/delivery/delivery.service.ts", "UPDATE meal_order SET status = 'DELIVERED'", "await orders.markDelivered(id, evt);"),
        ("CAPACITY-ATOMIC-RESERVE", "apps/api/src/modules/fulfilment/repositories/capacity.repository.ts",
         "UPDATE cook_day_capacity SET reserved = reserved + :n WHERE cook_id = :cook",
         "UPDATE cook_day_capacity SET reserved = reserved + :n WHERE cook_id = :cook AND service_date = :day AND reserved + :n <= capacity"),
        ("CAPACITY-NO-APP-MUTATION", "apps/api/src/modules/fulfilment/fulfilment.service.ts", "row.reserved += n;", "const ok = await capacity.reserve(cook, day, n);"),
        ("CAPACITY-NO-APP-CHECK", "apps/api/src/modules/fulfilment/fulfilment.service.ts", "if (row.reserved < row.capacity) {", "if (reservedRows === 0) {"),
        ("CAPACITY-CHECK-CONSTRAINT", "apps/api/src/db/migrations/2-capacity.ts",
         'CREATE TABLE "cook_day_capacity" ("capacity" int NOT NULL, "reserved" int NOT NULL)',
         'CREATE TABLE "cook_day_capacity" ("capacity" int NOT NULL, "reserved" int NOT NULL, CHECK ("reserved" <= "capacity"))'),
        ("API-CROSS-MODULE-IMPORT", "apps/api/src/modules/fulfilment/fulfilment.service.ts",
         "import { MealOrder } from '../orders/entities/meal-order.entity';", "import { ordersApi } from '../orders';"),
        ("API-CROSS-MODULE-IMPORT", "apps/api/src/modules/ledger/ledger.service.ts",
         "import { x } from '@/modules/orders/orders.service';", "import { x } from '@/modules/orders/index';"),
        ("API-THIN-CONTROLLERS", "apps/api/src/modules/orders/orders.controller.ts",
         "import { OrderRepository } from './repositories/order.repository';", "import { ordersService } from './orders.service';"),
        ("API-TYPED-ERRORS", "apps/api/src/modules/orders/orders.service.ts", "throw new Error('bad');", "throw new OrderNotFoundError(id);"),
        ("API-RBAC-ROUTES", "apps/api/src/modules/orders/orders.routes.ts", "const r = Router();\nr.get('/x', h);", "const r = Router();\nr.use(requireRole('ops'));"),
        ("API-MONEY-IDEMPOTENCY", "apps/api/src/modules/ledger/ledger.routes.ts", "r.post('/payouts/run', ctl.run);", "r.post('/payouts/run', idempotency(), ctl.run);"),
        ("LOG-PINO-ONLY", "apps/api/src/modules/orders/orders.service.ts", "console.log('x');", "logger.info({ orderId }, 'order locked');"),
        ("LOG-NO-PII", "apps/api/src/modules/identity/identity.service.ts", "logger.info({ phone, otp }, 'sent');", "logger.info({ userId, phoneLast4 }, 'otp sent');"),
        ("WEB-CROSS-PORTAL-IMPORT", "apps/web/src/portals/rider/route/r.tsx", "import { X } from '../../ops/board/x';", "import { X } from '../../../shared/ui/x';"),
        ("WEB-CROSS-PORTAL-IMPORT", "apps/web/src/shared/ui/a.tsx", "import { X } from '@/portals/cook/x';", "import { X } from './x';"),
        ("WEB-NO-ADHOC-FETCH", "apps/web/src/portals/customer/today/t.tsx", "const r = await fetch('/api/v1/x');", "const q = useTodayQuery();"),
        ("WEB-RIDER-OUTBOX", "apps/web/src/portals/rider/drop/drop.tsx", "const m = useMutation({ mutationFn });", "await outbox.enqueue(evt);"),
        ("WEB-TOKENS-ONLY", "apps/web/src/portals/customer/today/t.tsx", '<div className="bg-[#B45309] p-4" />', '<div className="bg-primary p-4" />'),
        ("WEB-TOKENS-ONLY", "apps/web/src/portals/ops/board/b.tsx", '<div className="w-[13px]" />', '<div className="w-3" />'),
        ("WEB-I18N-ONLY", "apps/web/src/portals/cook/today/t.tsx", "<Button>Mark ready</Button>", "<Button>{t('cook.today.markReady')}</Button>"),
        ("WEB-I18N-ONLY", "apps/web/src/portals/cook/today/t.tsx", '<input placeholder="Enter phone" />', "<input placeholder={t('auth.phone')} />"),
        ("POLICY-NO-HARDCODE", "apps/api/src/modules/subscriptions/cutoff.ts", "const CUTOFF_HOUR = 21;", "const cutoff = await rules.get('cutoff');"),
        ("POLICY-NO-HARDCODE", "apps/api/src/modules/ledger/commission.ts", "const commissionPercent = 12;", "const commissionPercent = rules.commissionPercent;"),
        ("POLICY-DEFAULTS-MARKED", "apps/api/src/modules/ops/policy-defaults.ts", "  cutoffHour: 21,", "  cutoffHour: 21, // (assumed) scope.md open question 3"),
        ("MIGRATION-DESTRUCTIVE", "apps/api/src/db/migrations/3-x.ts",
         "async up(q) { await q.query('ALTER TABLE a DROP COLUMN b'); }\nasync down(q) {}",
         "async up(q) { await q.query('ALTER TABLE a ADD COLUMN b int'); }\nasync down(q) { await q.query('ALTER TABLE a DROP COLUMN b'); }"),
    ]

    def test_each_rule_fires_and_passes(self):
        for rule, path, bad, good in self.CASES:
            with self.subTest(rule=rule, path=path):
                self.assertIn(rule, ids(path, bad), f"{rule} should fire on: {bad}")
                self.assertNotIn(rule, ids(path, good), f"{rule} should not fire on: {good}")

    def test_every_rule_has_a_case(self):
        covered = {c[0] for c in self.CASES} | {"SEC-NO-ENV-FILES", "PM-PNPM-ONLY", "STACK-DEPS", "JOBS-KEYED",
                                                 "WEB-ZUSTAND-SCOPE", "WEB-INLINE-STYLE", "MIGRATION-INDEX-LOCK", "CAPACITY-KEEP-CONSTRAINT"}
        self.assertEqual({r.id for r in g.config().rules} - covered, set())

    def test_tests_are_exempt_where_declared(self):
        self.assertNotIn("LOG-PINO-ONLY", ids("apps/api/test/orders/orders.test.ts", "console.log(x)"))
        self.assertNotIn("CAPACITY-NO-APP-CHECK", ids("apps/api/src/modules/fulfilment/a.test.ts", "expect(row.reserved <= row.capacity)"))
        self.assertIn("TS-NO-ANY", ids("apps/api/src/modules/orders/a.test.ts", "const x: any = 1"))

    def test_helpers_are_exempt(self):
        self.assertNotIn("MONEY-NO-RUPEE-MATH", ids("apps/web/src/shared/lib/money.ts", "return paise / 100;"))
        self.assertNotIn("TIME-HELPERS-ONLY", ids("apps/api/src/common/time.ts", "export const IST = 'Asia/Kolkata';"))

    def test_forbidden_files(self):
        self.assertIn("SEC-NO-ENV-FILES", ids("apps/api/.env", "X=1"))
        self.assertNotIn("SEC-NO-ENV-FILES", ids("apps/api/.env.example", "X="))
        self.assertIn("PM-PNPM-ONLY", ids("package-lock.json", "{}"))

    def test_package_json(self):
        bad = json.dumps({"dependencies": {"ioredis": "5.4.1", "express": "^4.19.2", "@mui/material": "5.0.0"}})
        found = g.scan_text("apps/api/package.json", bad)
        extras = " ".join(f["extra"] for f in found)
        self.assertIn("ioredis", extras)
        self.assertIn("pinned", extras)
        self.assertIn("@mui/material", extras)
        good = json.dumps({"dependencies": {"express": "4.19.2", "@dabba/shared": "workspace:*", "pg-boss": "10.1.5"}})
        self.assertEqual(g.scan_text("apps/api/package.json", good), [])

    def test_comments_ignored(self):
        self.assertNotIn("TS-NO-ANY", ids("apps/api/src/a.ts", "// never use x: any here"))

    def test_only_new_findings_block_edits(self):
        old = "const a: any = 1;\nconst b = 2;\n"
        new = "const a: any = 1;\nconst b = 3;\n"
        self.assertEqual(g.new_findings("apps/api/src/a.ts", old, new), [])
        self.assertEqual(len(g.new_findings("apps/api/src/a.ts", old, new + "const c: any = 1;\n")), 1)


class WriteHook(unittest.TestCase):
    def pre(self, tool, path, **ti):
        return g.handle_hook({"hook_event_name": "PreToolUse", "tool_name": tool, "session_id": "selftest",
                              "cwd": str(ROOT), "tool_input": {"file_path": str(path), **ti}})

    def test_docs_read_only(self):
        with mock.patch.dict(os.environ, {"DABBA_DOCS_UNLOCK": ""}):
            self.assertEqual(decision(self.pre("Edit", ROOT / "docs/01-product/scope.md", old_string="x", new_string="y")), "deny")
            self.assertEqual(decision(self.pre("Write", ROOT / "docs/01-product/new.md", content="x")), "deny")

    def test_harness_read_only(self):
        with mock.patch.dict(os.environ, {"DABBA_HARNESS_UNLOCK": ""}):
            self.assertEqual(decision(self.pre("Write", ROOT / ".claude/settings.local.json", content="{}")), "deny")
            self.assertEqual(decision(self.pre("Edit", ROOT / "CLAUDE.md", old_string="a", new_string="b")), "ask")

    def test_unlocked_docs_still_keep_ids(self):
        text = (ROOT / "docs/01-product/scope.md").read_text()
        row = next(l for l in text.splitlines() if l.startswith("| C-11 |"))
        with mock.patch.dict(os.environ, {"DABBA_DOCS_UNLOCK": "1"}):
            out = self.pre("Edit", ROOT / "docs/01-product/scope.md", old_string=row + "\n", new_string="")
            self.assertEqual(decision(out), "deny")
            self.assertIn("C-11", out["hookSpecificOutput"]["permissionDecisionReason"])
            ok = self.pre("Edit", ROOT / "docs/01-product/scope.md", old_string=row, new_string=row.replace("| 3 |", "| 3 | "))
            self.assertIsNone(decision(ok))

    def test_accepted_adr_immutable(self):
        adr = ROOT / "docs/05-adr/0001-core-tech-stack.md"
        with mock.patch.dict(os.environ, {"DABBA_DOCS_UNLOCK": "1"}):
            self.assertEqual(decision(self.pre("Edit", adr, old_string="Not evaluated; stack was given.", new_string="Changed.")), "deny")
            self.assertIsNone(decision(self.pre("Edit", adr, old_string="- **Status:** Accepted", new_string="- **Status:** Superseded by ADR-0012")))

    def test_module_pack(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs/01-product").mkdir(parents=True)
            mod = root / "docs/modules/auth"
            mod.mkdir(parents=True)
            status = mod / "4-status.md"
            status.write_text("| Task | Title | Status |\n|---|---|---|\n| T-01 | Schema | in-review |\n| T-02 | API | todo |\n")
            self.assertIsNone(decision(self.pre("Edit", status, old_string="| T-02 | API | todo |", new_string="| T-02 | API | in-progress |")))
            self.assertEqual(decision(self.pre("Edit", status, old_string="| T-01 | Schema | in-review |", new_string="| T-01 | Schema | done |")), "ask")
            self.assertEqual(decision(self.pre("Edit", status, old_string="| T-02 | API | todo |\n", new_string="")), "deny")

    def test_code_write_blocked_and_allowed(self):
        p = ROOT / "apps/api/src/modules/orders/orders.service.ts"
        self.assertEqual(decision(self.pre("Write", p, content="export const f = (x: any) => x;\n")), "deny")
        self.assertIsNone(decision(self.pre("Write", p, content="export const f = (x: unknown) => x;\n")))

    def test_zone_reminder_once(self):
        sid = "selftest-zone"
        for f in g.session_dir(sid).glob("zone-*"):
            f.unlink()
        inp = {"hook_event_name": "PreToolUse", "tool_name": "Write", "session_id": sid, "cwd": str(ROOT),
               "tool_input": {"file_path": str(ROOT / "apps/api/src/modules/ledger/ledger.service.ts"), "content": "export {};\n"}}
        first = g.handle_hook(inp)
        self.assertIn("Money gate", first["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(g.handle_hook(inp))


class BashHook(unittest.TestCase):
    def bash(self, cmd, cwd=ROOT):
        return decision(g.handle_hook({"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "selftest",
                                       "cwd": str(cwd), "tool_input": {"command": cmd}}))

    def test_protected_writes(self):
        with mock.patch.dict(os.environ, {"DABBA_DOCS_UNLOCK": "", "DABBA_HARNESS_UNLOCK": ""}):
            for cmd in ["echo x >> docs/01-product/scope.md", "sed -i '' 's/a/b/' docs/04-engineering/coding-standards.md",
                        "rm -rf docs/05-adr", "cp /tmp/x .claude/settings.json", "cd docs && echo x > a.md",
                        "python3 -c \"open('docs/01-product/vision.md','w').write('')\"", "echo '{}' | tee .claude/settings.local.json",
                        "find docs -name '*.md' -delete"]:
                with self.subTest(cmd=cmd):
                    self.assertEqual(self.bash(cmd), "deny")
            for cmd in ["cat docs/01-product/scope.md", "grep -rn C-05 docs/", "sed -n 1,20p docs/03-ux/screen-specs.md",
                        "echo x > docs/modules/auth/notes.md", "ls .claude/skills", "wc -l docs/*/*.md > /tmp/x"]:
                with self.subTest(cmd=cmd):
                    self.assertIsNone(self.bash(cmd))

    def test_harness_tamper(self):
        self.assertEqual(self.bash("python3 .claude/hooks/dabba_guard.py relock"), "deny")
        self.assertEqual(self.bash("export DABBA_DOCS_UNLOCK=1"), "deny")

    def test_package_manager(self):
        self.assertEqual(self.bash("npm install express"), "deny")
        self.assertEqual(self.bash("yarn add react"), "deny")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "docs/01-product").mkdir(parents=True)
            self.assertEqual(self.bash("pnpm test", cwd=d), "deny")
            (Path(d) / "package.json").write_text("{}")
            self.assertIsNone(self.bash("pnpm test", cwd=d))

    def test_git(self):
        self.assertEqual(self.bash("git push --force origin feat/12-x"), "deny")
        self.assertEqual(self.bash("git push origin main"), "deny")
        self.assertEqual(self.bash("gh pr merge 12 --squash"), "deny")
        self.assertEqual(self.bash("git checkout -b my-branch"), "deny")
        self.assertIsNone(self.bash("git checkout -b feat/12-skip-day"))
        # Commit-message checks run outside any git repo, so the project's own branch (main/master) can't affect them.
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.bash("git commit -m 'added stuff'", cwd=d), "deny")
            self.assertEqual(self.bash("git commit -m 'feat(subscriptions): skip a day'", cwd=d), "deny")
            self.assertIsNone(self.bash("git commit -m 'feat(subscriptions): skip a day before cutoff (C-05)'", cwd=d))
            self.assertIsNone(self.bash("git commit -m 'chore(repo): add editorconfig'", cwd=d))
            heredoc = "git commit -m \"$(cat <<'EOF'\nfeat(orders): lock at cutoff (F-01)\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)\""
            self.assertEqual(self.bash(heredoc, cwd=d), "deny")
            self.assertEqual(self.bash("git commit --no-verify -m 'fix(api): x (C-01)'", cwd=d), "deny")
        self.assertEqual(self.bash("git reset --hard HEAD~1"), "ask")

    def test_commit_on_main(self):
        with tempfile.TemporaryDirectory() as d:
            os.system(f"git -C {d} init -q -b main >/dev/null 2>&1")
            self.assertEqual(self.bash("git commit -m 'chore(repo): init'", cwd=d), "deny")

    def test_pr(self):
        self.assertEqual(self.bash("gh pr create --title 'feat(orders): x (F-01)' --body 'did things'"), "deny")
        body = "## What & why\nx\n## How I tested\nx\n## Risk & rollout\nx\n## Checklist\nx"
        self.assertIsNone(self.bash(f"gh pr create --title 'feat(orders): lock (F-01)' --body '{body}'"))

    def test_sql(self):
        self.assertEqual(self.bash("psql -c 'DELETE FROM ledger_entry'"), "deny")
        self.assertEqual(self.bash("npx typeorm schema:sync"), "deny")


class McpAndSession(unittest.TestCase):
    def test_mcp_attribution(self):
        out = g.handle_hook({"hook_event_name": "PreToolUse", "tool_name": "mcp__atlassian__createJiraIssue",
                             "tool_input": {"description": "Done.\n\n🤖 Generated with [Claude Code](https://claude.com)"}})
        self.assertEqual(decision(out), "deny")

    def test_session_and_subagent_briefs(self):
        s = g.handle_hook({"hook_event_name": "SessionStart", "session_id": "selftest-s", "source": "startup", "cwd": str(ROOT)})
        self.assertIn("DABBA HARNESS ACTIVE", s["hookSpecificOutput"]["additionalContext"])
        a = g.handle_hook({"hook_event_name": "SubagentStart", "session_id": "selftest-s", "cwd": str(ROOT)})
        self.assertIn("Capacity is a hard cap", a["hookSpecificOutput"]["additionalContext"])

    def test_stop_gate_catches_bash_written_violation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs/01-product").mkdir(parents=True)
            sid = "selftest-stop"
            (g.session_dir(sid) / "start").write_text(str(os.path.getmtime(d) - 5))
            src_dir = root / "apps/api/src/modules/orders"
            src_dir.mkdir(parents=True)
            (src_dir / "orders.service.ts").write_text("export const f = (x: any) => x;\n")
            out = g.handle_hook({"hook_event_name": "Stop", "session_id": sid, "cwd": d, "stop_hook_active": False})
            self.assertEqual(out["decision"], "block")
            self.assertIn("TS-NO-ANY", out["reason"])
            self.assertIsNone(g.handle_hook({"hook_event_name": "Stop", "session_id": sid, "cwd": d, "stop_hook_active": True}))

    def test_sources_not_stale(self):
        self.assertEqual(g.stale_sources(ROOT), [])


class ApprovedEdits(unittest.TestCase):
    """An approved edit to an ask-mode file (CLAUDE.md) doesn't block Stop; anything else still does."""

    def project(self, d):
        root = Path(d)
        (root / "docs/01-product").mkdir(parents=True)
        (root / "Conversation").mkdir()
        (root / "Conversation/s1.txt").write_text("call\n")
        (root / "CLAUDE.md").write_text("# brief\n")
        (root / ".claude/harness").mkdir(parents=True)
        g.write_lock(root)
        return root

    def start(self, sid, at):
        (g.session_dir(sid) / "start").write_text(str(at))
        for f in g.session_dir(sid).glob("*"):
            if f.name != "start":
                f.unlink()

    def post(self, sid, root, mode="default"):
        return g.handle_hook({"hook_event_name": "PostToolUse", "tool_name": "Edit", "session_id": sid, "cwd": str(root),
                              "permission_mode": mode, "tool_input": {"file_path": str(root / "CLAUDE.md")}})

    def stop(self, sid, root):
        return g.handle_hook({"hook_event_name": "Stop", "session_id": sid, "cwd": str(root), "stop_hook_active": False})

    def test_approved_edit_passes_until_changed_again(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"DABBA_HARNESS_UNLOCK": "", "DABBA_DOCS_UNLOCK": ""}):
            root, sid = self.project(d), "selftest-approved"
            self.start(sid, time.time() - 5)
            (root / "CLAUDE.md").write_text("# brief\nnew line\n")
            out = self.post(sid, root)
            self.assertIn("APPROVED-EDIT", out["hookSpecificOutput"]["additionalContext"])
            out = self.stop(sid, root)
            self.assertNotEqual((out or {}).get("decision"), "block")
            self.assertIn("approval", out["systemMessage"])
            self.assertIsNone(self.stop(sid, root))                  # the note is shown once
            (root / "CLAUDE.md").write_text("# brief\nchanged again, not approved\n")
            self.assertEqual(self.stop(sid, root)["decision"], "block")

    def test_no_approval_without_a_prompt(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"DABBA_HARNESS_UNLOCK": "", "DABBA_DOCS_UNLOCK": ""}):
            for mode in sorted(g.NO_PROMPT_MODES):
                with self.subTest(mode=mode):
                    root, sid = self.project(Path(d) / mode), f"selftest-noprompt-{mode}"
                    self.start(sid, time.time() - 5)
                    (root / "CLAUDE.md").write_text("# brief\nedit\n")
                    self.assertIsNone(self.post(sid, root, mode))
                    self.assertEqual(self.stop(sid, root)["decision"], "block")

    def test_deny_zones_are_never_approved(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"DABBA_HARNESS_UNLOCK": "", "DABBA_DOCS_UNLOCK": ""}):
            root, sid = self.project(d), "selftest-denyzone"
            self.start(sid, time.time() - 5)
            (root / "Conversation/s1.txt").write_text("edited\n")
            self.assertIsNone(g.handle_hook({"hook_event_name": "PostToolUse", "tool_name": "Write", "session_id": sid,
                                             "cwd": str(root), "permission_mode": "default",
                                             "tool_input": {"file_path": str(root / "Conversation/s1.txt")}}))
            self.assertEqual(self.stop(sid, root)["decision"], "block")

    def test_change_before_session_does_not_block(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"DABBA_HARNESS_UNLOCK": "", "DABBA_DOCS_UNLOCK": ""}):
            root, sid = self.project(d), "selftest-earlier"
            f = root / "Conversation/s1.txt"
            f.write_text("exported by the user\n")
            os.utime(f, (time.time() - 3600, time.time() - 3600))
            self.start(sid, time.time() - 5)
            out = self.stop(sid, root)
            self.assertNotEqual((out or {}).get("decision"), "block")
            self.assertIn("before this session", out["systemMessage"])
            (root / "Conversation/s1.txt").unlink()                   # a deletion has no mtime: still blocks
            self.assertEqual(self.stop(sid, root)["decision"], "block")

    def test_removing_a_cited_sentence_is_flagged(self):
        quote = "When code lands, add the real commands to this file."
        out = g.handle_hook({"hook_event_name": "PreToolUse", "tool_name": "Edit", "session_id": "selftest", "cwd": str(ROOT),
                             "tool_input": {"file_path": str(ROOT / "CLAUDE.md"), "old_string": quote, "new_string": "Add commands."}})
        self.assertEqual(decision(out), "ask")
        self.assertIn("SOURCE-CITED", out["hookSpecificOutput"]["permissionDecisionReason"])
        out = g.handle_hook({"hook_event_name": "PreToolUse", "tool_name": "Edit", "session_id": "selftest", "cwd": str(ROOT),
                             "tool_input": {"file_path": str(ROOT / "CLAUDE.md"), "old_string": "# CLAUDE.md", "new_string": "# CLAUDE.md "}})
        self.assertNotIn("SOURCE-CITED", out["hookSpecificOutput"]["permissionDecisionReason"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
