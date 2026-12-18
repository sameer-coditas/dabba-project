# Backend architecture

**Stack:** Node 22 LTS · Express · TypeScript (strict) · TypeORM + PostgreSQL 16 · zod (validation) · pg-boss (jobs) · pino (logs) · Jest/Vitest + Supertest.

## Modular monolith

Each module owns its tables and exposes a small public service API. Modules never import another module's entities or repositories.

| Module | Responsibility |
|---|---|
| `identity` | Users, roles, OTP/login, sessions |
| `catalog` | Cooks, kitchens, menus, dietary tags, prices, capacity & days off |
| `subscriptions` | Plans, eaters/portions, skips, pauses, redirects, trials, referrals |
| `orders` | Daily meal orders, lifecycle state machine, order events |
| `fulfilment` | Assignment, capacity reservation, fallback, ranking |
| `delivery` | Riders, batches, handoff proof, containers (steel boxes) |
| `incidents` | Issues, fault attribution, compensation decisions |
| `ledger` | Accounts, journals, payments, payouts, reconciliation, period close |
| `notifications` | SMS/WhatsApp/in-app messages, templates |
| `ops` | Dashboard read models, alerts, config/rules |
| `audit` | Append-only audit log of overrides and sensitive actions |

## Layering and folder structure

```
apps/api/src/
  modules/<module>/
    <module>.routes.ts        # Express routes, RBAC per route
    <module>.controller.ts    # thin: parse (zod) → call service → map response
    <module>.service.ts       # use cases and business rules (public API of the module)
    entities/                 # TypeORM entities (private to module)
    repositories/             # queries (private to module)
    jobs/                     # pg-boss handlers
    index.ts                  # exports the public service + types only
  common/                     # errors, middleware, logger, config, time (IST), money
  db/                         # data-source.ts, migrations/
  worker.ts  server.ts
```

Rules: `routes → controller → service → repository`. Business rules live in services, never in controllers or entities. Cross-module calls go through `index.ts`.

## Core data model

```mermaid
erDiagram
  USER ||--o{ SUBSCRIPTION : owns
  COOK ||--o{ MENU_ITEM : publishes
  COOK ||--o{ COOK_DAY_CAPACITY : has
  SUBSCRIPTION ||--o{ SUBSCRIPTION_CHANGE : has
  SUBSCRIPTION ||--o{ MEAL_ORDER : generates
  COOK ||--o{ MEAL_ORDER : cooks
  MEAL_ORDER ||--o{ ORDER_EVENT : logs
  DELIVERY_BATCH ||--o{ MEAL_ORDER : carries
  RIDER ||--o{ DELIVERY_BATCH : runs
  CONTAINER ||--o{ CONTAINER_MOVEMENT : tracked
  MEAL_ORDER ||--o{ INCIDENT : may_have
  JOURNAL ||--o{ LEDGER_ENTRY : contains
  ACCOUNT ||--o{ LEDGER_ENTRY : posts_to
```

Key notes:
- `meal_order` stores a **price and commission snapshot** at generation, plus `service_date` (IST `date`), `cook_id`, `address_snapshot`, `diet_snapshot`.
- `subscription_change` records skip / pause / redirect with the time it was made, so cutoff compliance is provable.
- `order_event` is **append-only** (type, server time, client time, actor, payload). It is the evidence for fault attribution.
- Money columns are integer paise. Dates are `date` (business) or `timestamptz` (instants).

## Order lifecycle

```mermaid
stateDiagram-v2
  [*] --> PLANNED
  PLANNED --> SKIPPED: customer skip or pause before cutoff
  PLANNED --> LOCKED: cutoff reached
  LOCKED --> ASSIGNED: cook assigned
  ASSIGNED --> CONFIRMED: cook confirms
  ASSIGNED --> REASSIGNING: cook unavailable or no confirmation
  CONFIRMED --> REASSIGNING: cook unavailable
  REASSIGNING --> ASSIGNED: fallback cook found
  REASSIGNING --> FAILED: no cook available
  CONFIRMED --> READY
  READY --> PICKED_UP
  PICKED_UP --> DELIVERED
  PICKED_UP --> FAILED: undeliverable
  FAILED --> COMPENSATED
  SKIPPED --> [*]
  DELIVERED --> [*]
  COMPENSATED --> [*]
```
Transitions are enforced in one `OrderStateMachine` in `orders.service`; every transition writes an `order_event`.

## Capacity (never overload a cook)

`cook_day_capacity(cook_id, service_date, capacity, reserved)` with `CHECK (reserved <= capacity)`.
Reservation is one atomic statement, so concurrent assignments cannot oversell:

```sql
UPDATE cook_day_capacity
SET reserved = reserved + :n
WHERE cook_id = :cook AND service_date = :day AND reserved + :n <= capacity;
-- 0 rows updated → cook is full, try the next eligible cook
```
Reassigning releases the old cook's reservation in the same transaction.

## Ledger (every rupee)

Double-entry: each `journal` has ≥2 `ledger_entry` rows whose debits equal credits. Entries are immutable; corrections are reversing journals. Each journal has a unique `idempotency_key`.

| Event | Debit | Credit |
|---|---|---|
| Advance paid ₹X | `gateway_clearing` | `customer_wallet:{id}` |
| Meal delivered (price P, commission c) | `customer_wallet:{id}` P | `cook_payable:{id}` P−c, `platform_commission` c |
| Skipped / failed meal | no posting (never charged) | |
| Compensation to customer, bearer = cook | `cook_payable:{id}` | `customer_wallet:{id}` |
| Compensation, bearer = rider | `rider_payable:{id}` | `customer_wallet:{id}` |
| Compensation, bearer = platform | `compensation_expense` | `customer_wallet:{id}` |
| Weekly cook payout | `cook_payable:{id}` | `gateway_clearing` |
| Wallet refund | `customer_wallet:{id}` | `gateway_clearing` |

Month-end close: reconcile ledger vs gateway settlements vs payouts, report variance, then lock the period (no postings into a closed period).

## Background jobs (pg-boss)

`generate-daily-orders` · `lock-at-cutoff` · `assign-orders` · `fallback-sweep` · `exception-detector` (every minute) · `build-batches` · `close-day-post-ledger` · `weekly-payouts` · `reconcile-gateway` · `send-notification`.
All jobs are idempotent (safe to re-run) and keyed by `(job, service_date, scope)`. Failures alert ops.

## API conventions

- REST, versioned `/api/v1`, grouped by portal: `/customer`, `/cook`, `/rider`, `/ops`, `/finance`; RBAC middleware per route group.
- zod validation at the boundary; OpenAPI generated from schemas; typed client generated for the frontend.
- Errors follow RFC 7807 (`application/problem+json`) with stable error codes.
- `Idempotency-Key` header required on payment and money-moving endpoints.
- **Rider sync:** `POST /rider/events:sync` accepts a batch of client-generated events `{event_id (uuid), type, client_time, payload}`. Server de-duplicates by `event_id`, stores both client and server time, accepts late events, and returns per-event status.
- Cursor pagination; rate limiting on OTP and public endpoints.

## Auth, security, observability

- **Auth:** phone OTP for customers, cooks, riders; email + password with MFA for ops/finance **(assumed, [ADR-0010](../05-adr/0010-authentication.md))**. Short-lived JWT access token + rotating refresh token in an httpOnly cookie.
- **Security:** RBAC, input validation, parameterised queries (TypeORM), secrets from environment/secret manager, PII minimised in logs, audit log for overrides and money actions, daily backups with tested restore.
- **Observability:** structured logs with request id, error tracking, metrics on job runs and queue depth, alerts for failed/late daily run, ledger imbalance (must be 0), and sync error spikes.
