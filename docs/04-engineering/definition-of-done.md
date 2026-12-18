# Definition of Done

## Every story
- [ ] Acceptance criteria met and demoed on staging
- [ ] Code reviewed and merged via PR (CI green)
- [ ] Unit tests for business rules; integration tests for API/DB behaviour
- [ ] Loading, empty, error (and offline for rider) states implemented
- [ ] Validation on both client and server (shared zod schemas)
- [ ] Permissions checked (RBAC) and tested
- [ ] No new lint, type or accessibility violations
- [ ] Logging added for important decisions; no PII in logs
- [ ] Migrations are reversible-safe (expand/contract) and tested on a copy of staging data
- [ ] Docs/ADR updated if behaviour or a decision changed
- [ ] Feature flag in place if it must be dark-launched

## Extra gates
| Area | Additional "done" criteria |
|---|---|
| **Money / ledger** | Every posting balances (debits = credits); idempotency key tested with duplicate requests; two reviewers; reconciliation test added |
| **Capacity / assignment** | Concurrency test proves capacity cannot be exceeded |
| **Rider / offline** | Tested with network off, flaky network, duplicate and late sync; sync state visible to user |
| **Jobs** | Idempotent (re-run safe), alerts on failure, runnable manually by ops/dev |
| **Migrations** | Backward compatible with the previous release; no long table locks |

## Every release
Staging smoke test passed · daily-run dry run passed · ledger imbalance check = 0 · rollback plan written · release notes published.
