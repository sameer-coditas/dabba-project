# Release strategy

## Environments and pipeline
| Env | Deploys | Data |
|---|---|---|
| local | developer machine (docker-compose Postgres) | seed data |
| staging | every merge to `main`, automatically | anonymised/synthetic; gateway in test mode |
| production | manual approval of a tagged release | real |

**CI on every PR:** install → lint → typecheck → unit tests → integration tests (real Postgres service container) → build → migration check on an empty DB → Playwright smoke (key flows).
**CD:** merge to `main` → build image once → deploy staging → smoke tests → (approval) → same image to production → migrations → smoke → alert watch.

## Versioning and tags
Calendar versions: `vYYYY.MM.DD.N` (e.g. `v2026.12.17.1`). One tag = one immutable image, promoted unchanged staging → production.

## Deploy windows (driven by the delivery day)
- **Normal releases:** working days after lunch delivery is complete and before the cutoff (e.g. 15:00–18:00 IST). **Placeholder times; confirm once cutoff is decided.**
- **No deploys** during the cutoff lock, assignment, pickup or delivery windows, or during payout runs and month-end close.
- **Hotfix** to protect money or a delivery is allowed any time with ops informed first.

## Safe changes
- **Feature flags** (DB/env based) for risky features; dark-launch then enable for pilot cooks/customers first.
- **Database:** expand → migrate → contract across separate releases. Migrations run before the new app version and must be compatible with the old one.
- **Rider PWA:** new versions activate on next app open, never mid-route; the API stays backward compatible for ≥ 2 releases because riders may be offline on an old version.
- **Rollout:** pilot cohort → all cooks in an area → all.

## Rollback and monitoring
- **Rollback:** redeploy the previous image (DB changes are backward compatible, so no down-migration needed). Feature flag off is the first response.
- **After release (24 h):** error rate, API latency, job success, queue depth, ledger imbalance = 0, rider sync failure rate.
- **Incidents:** declare, fix forward or roll back, write a blameless post-mortem, add a test.
