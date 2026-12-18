# Development life cycle

Tooling assumed: GitHub (repo, issues, Actions). Change if you use something else.

```
Discover → Refine → Plan → Build → Review → Verify (staging) → Release → Monitor → Learn
```

| Stage | What happens | Output |
|---|---|---|
| Discover | Talk to cooks, riders, ops, finance; resolve open questions | Updated Product README / ADRs |
| Refine | Break work into small vertical slices; write acceptance criteria | Issues that meet **Definition of Ready** |
| Plan | 1–2 week iterations; pick by roadmap phase and risk | Iteration goal |
| Build | Small branches, TDD for domain rules, PR within 2 days | Draft/ready PR |
| Review | Peer review per [PR guidelines](pr-guidelines.md) | Approved PR |
| Verify | Auto-deploy to staging; product owner checks acceptance criteria | Accepted story |
| Release | See [Release strategy](release-strategy.md) | Production deploy |
| Monitor | Dashboards and alerts for 24 h after release | Issues triaged |
| Learn | Short retro each iteration; incidents get a blameless write-up | Actions, ADR updates |

**Definition of Ready:** clear user value · acceptance criteria · designs/screen IDs linked ([03-ux](../03-ux/README.md)) · requirement IDs linked ([01-product](../01-product/README.md)) · open questions answered · sized to ≤ 3 days.

**Issue types and labels:** `feature`, `bug`, `chore`, `spike`, `incident`; area labels `customer`, `cook`, `rider`, `ops`, `finance`, `api`, `infra`; priority `P0` (money/promise at risk) to `P3`.

**Working agreements:** vertical slices over layers · everything behind CI · decisions captured as ADRs · production bugs that affect money or a delivery are `P0` and interrupt planned work.
