# System Architecture

Stack: **Node.js + Express + TypeScript**, **PostgreSQL + TypeORM**, **React + TypeScript**. Decisions are recorded in [05-adr](../05-adr/README.md).

## Architecture drivers

What the call demands of the design:

| Need (from the call) | Design response |
|---|---|
| Prepaid money; books must tally to the rupee | Double-entry ledger, integer paise, idempotent payments ([ADR-0006](../05-adr/0006-double-entry-ledger.md)) |
| Never push a cook beyond capacity | Capacity reserved atomically in the DB ([ADR-0007](../05-adr/0007-hard-capacity-cap-in-db.md)) |
| Cutoffs, daily runs, weekly payouts | Scheduled, idempotent background jobs ([ADR-0005](../05-adr/0005-postgres-only-jobs.md)) |
| Cook unavailable → system handles it | Assignment + fallback engine with ops escalation |
| Rider in a no-network basement | Offline-first rider PWA with an event outbox ([ADR-0008](../05-adr/0008-offline-first-rider-pwa.md)) |
| Know before the customer calls | Exception-detector job + ops alerts |
| Rider vs kitchen blame each other | Immutable, timestamped order events as evidence |
| ~2,000 subscribers, small team | Modular monolith, one database, no Redis/microservices ([ADR-0002](../05-adr/0002-modular-monolith.md)) |

## System architecture

```mermaid
flowchart LR
  subgraph Browser
    C[Customer portal]
    K[Cook portal]
    R[Rider portal PWA]
    O[Ops and Finance portal]
  end
  CDN[Static hosting / CDN] --> Browser
  Browser -->|HTTPS REST /api/v1| API[Express API]
  API --> DB[(PostgreSQL)]
  W[Worker process - pg-boss jobs] --> DB
  API --> PAY[Payment gateway]
  W --> PAY
  W --> MSG[SMS / WhatsApp provider]
  API --> OBJ[Object storage - photos, proof]
  API --> GEO[Geocoding / maps]
```

**Runtime units** (one codebase, two processes from the same image):
- `web`: static React build on a CDN.
- `api`: Express HTTP server, stateless, horizontally scalable.
- `worker`: pg-boss job runner (daily run, fallback sweep, payouts, reconciliation, notifications).
- `postgres`: managed instance, daily backups + point-in-time recovery.

**Environments:** local (docker-compose: Postgres) → staging (prod-like, test gateway keys) → production. Single region in India.

**Daily cycle** (all times configurable; defaults are placeholders until the cutoff is decided (see [open questions](../01-product/scope.md#open-questions--assumptions))):

| Step | What happens |
|---|---|
| 1. Cutoff | Skips/pauses/redirects close. Planned orders lock. |
| 2. Assign | Each order → eligible cook, reserving capacity atomically. |
| 3. Cook confirm | Cook confirms by deadline. Unconfirmed or "unavailable" → fallback. |
| 4. Fallback sweep | Reassign to another eligible cook; if none, mark failed, compensate, alert ops. |
| 5. Batching | Group orders into rider batches (multi-kitchen pickup, drop before lunch). |
| 6. Delivery | Ready → picked up → delivered (events, possibly synced late from offline). |
| 7. Close of day | Delivered meals post to the ledger; incidents opened for failures. |
