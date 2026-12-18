# 05 · Architecture Decision Records (ADR)

An ADR records one significant decision: the context, the choice, and its consequences. They are short and immutable. To change a decision, add a new ADR that **supersedes** the old one.

**Statuses:** `Proposed` → `Accepted` → (`Superseded by ADR-xxxx` | `Deprecated`).
Everything except ADR-0001 is **Proposed**, so please review and flip to Accepted or change.

## Index
| # | Decision | Status |
|---|---|---|
| [0001](0001-core-tech-stack.md) | Core stack: Node/Express/TS, PostgreSQL + TypeORM, React/TS | Accepted |
| [0002](0002-modular-monolith.md) | Modular monolith, not microservices | Proposed |
| [0003](0003-monorepo.md) | Monorepo with pnpm workspaces | Proposed |
| [0004](0004-single-react-app-role-portals.md) | One React app with four role-based portals | Proposed |
| [0005](0005-postgres-only-jobs.md) | PostgreSQL-only: pg-boss for jobs, no Redis in v1 | Proposed |
| [0006](0006-double-entry-ledger.md) | Double-entry ledger in integer paise | Proposed |
| [0007](0007-hard-capacity-cap-in-db.md) | Cook capacity is a hard cap enforced in the database | Proposed |
| [0008](0008-offline-first-rider-pwa.md) | Offline-first rider PWA with idempotent event outbox | Proposed |
| [0009](0009-trunk-based-development.md) | Trunk-based development with squash merges | Proposed |
| [0010](0010-authentication.md) | Phone OTP for field users; password + MFA for staff | Proposed |
| [0011](0011-polling-for-live-updates.md) | Ops live board uses polling (SSE later) | Proposed |

## Template
Copy to `NNNN-short-title.md`:

```markdown
# ADR-NNNN: Title
- **Status:** Proposed | Accepted | Superseded by ADR-xxxx
- **Date:** YYYY-MM-DD
- **Deciders:** names

## Context
What forces and constraints led to this decision?

## Decision
What we will do.

## Consequences
Good, bad and follow-ups.

## Alternatives considered
Option: why not.
```
