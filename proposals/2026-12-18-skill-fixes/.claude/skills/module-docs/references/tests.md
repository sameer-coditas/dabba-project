# 1-test-cases.md

Purpose: test cases traced to every acceptance criterion in `0-specs.md`, ready to turn into automated tests.

## Template
```markdown
---
module: <module>
doc: test-cases
spec: 0-specs.md
updated: YYYY-MM-DD
---
# <Module> · Test cases

## 1. Coverage matrix
| Requirement | AC | Test cases |
|---|---|---|

## 2. Test data and setup
Fixtures, roles, clock/timezone assumptions (IST, cutoff time), feature flags.

## 3. Test cases
### <Area>
| ID | Title | AC | Type | Priority | Preconditions | Steps | Expected |
|---|---|---|---|---|---|---|---|
IDs: `TC-<MOD>-nnn`. Type: unit | integration | property | e2e | manual (property = fast-check, for invariants such as "journals balance" and "capacity never exceeded under concurrency"). Priority: P0 (money, capacity, promise at risk) to P3.

## 4. Automation map
Where each group should live (for example `apps/api/test/<module>/...`, Playwright spec names) and what tooling it uses.

## 5. Change log

## Notes (manual)
```

## Rules
- Every AC has at least one case; every case points back to an AC. The matrix must show no gaps.
- Always consider: happy path, boundaries (just before/after a cutoff), permissions (every role), duplicates and idempotency, concurrency, negative input, failure of dependencies, empty/error UI states.
- Add the gate-specific cases the Definition of Done requires: ledger journals balance, capacity never exceeded under concurrency, rider offline/late/duplicate sync, jobs safe to re-run, migrations backward compatible. Include only those that apply to this module, and list each in the plan task whose `Gates:` it covers (`/module-builder` blocks a gated task without them).
- Expected results are observable and specific (values, states, error codes), not "works correctly".
- Keep IDs stable; if a case becomes obsolete, mark it `Deprecated`, don't delete.
