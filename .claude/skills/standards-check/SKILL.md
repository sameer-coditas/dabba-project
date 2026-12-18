---
name: standards-check
description: "Check code or a module against Dabba's agreed standards in docs/: runs the harness's static scan, then the read-only standards-reviewer agent for invariants, ADRs, DoD gates and UX specs. Reports only, edits nothing. Use when the user runs /standards-check, or asks whether something follows the standards, is ready for review or in-review, or meets the Definition of Done, for example \"/standards-check orders\" or \"is the ledger module up to standard?\"."
argument-hint: "[module | paths...]"
---

# Standards check

1. **Scope.** If the argument names a module (one of identity, catalog, subscriptions, orders, fulfilment, delivery, incidents, ledger, notifications, ops, audit), the paths are `apps/api/src/modules/<module>/`, the web portal folders that use it, and `docs/modules/<module>/`. Otherwise use the paths given. With no argument, use everything under `apps/` and `packages/`. If none of those exist yet, say there is no code to check and stop.
2. **Static scan.** Run `python3 .claude/hooks/dabba_guard.py scan <paths>` and keep its output.
3. **Review.** Start the `standards-reviewer` agent with the scope, the scan output, and the task or requirement IDs if they are known. Wait for its report.
4. **Report.** Reply with the verdict, the counts by severity, the top three findings with file:line and doc citations, and anything not verified. Don't fix anything unless the user asks. If findings need a doc change or a policy decision, say so: agents cannot edit `docs/`.

Use this before moving a task to `in-review` in `4-status.md`, and before opening a PR.
