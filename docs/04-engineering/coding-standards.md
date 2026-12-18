# Coding standards

## Common
- TypeScript `strict`; **no `any`** (use `unknown` + narrowing); no unused code.
- ESLint + Prettier enforced in CI; format on save.
- Naming: `camelCase` variables/functions, `PascalCase` types/components, `kebab-case` files, `SCREAMING_SNAKE` constants.
- Small functions, early returns, no hidden side effects. Comments explain *why*, not *what*.
- **Money:** integer paise only; never `number` arithmetic on rupees with decimals. Use the `Money` helpers.
- **Time:** store `timestamptz` UTC; business dates as `date` in IST; use the shared time helpers only.
- Config via environment, validated at startup (zod). No secrets in the repo.
- Commits: [Conventional Commits](https://www.conventionalcommits.org) (`feat:`, `fix:`, `chore:`, `refactor:`, `test:`, `docs:`).
- Dependencies: justify additions in the PR; pin versions; keep updated.

## Backend
- Layering: `routes → controller → service → repository`; controllers stay thin; **business rules live in services**.
- Validate all input with zod at the boundary; never trust client data.
- Errors: throw typed `AppError` subclasses with stable codes; one error middleware maps them to RFC 7807.
- **TypeORM:** schema changes **only via migrations** (`synchronize: false` always); one repository layer per module; no cross-module entity imports; explicit transactions for multi-step writes; no N+1 (use joins/`relations` deliberately); add indexes in migrations for queried columns; snake_case column names; UUID primary keys.
- Any write that changes money, capacity or order state runs in a **transaction** and writes an `order_event`/journal.
- Jobs and money endpoints are idempotent.
- Logging: pino, JSON, include request/job id; never log OTPs, tokens, full phone/address.

## Frontend
- Function components and hooks; one component per file; feature folders under each portal; **no imports between portals**.
- Server data only via the generated API client + TanStack Query; no ad-hoc `fetch`.
- Forms: React Hook Form + shared zod schema.
- Strings via i18n keys; money/dates via shared helpers.
- Every screen implements loading, empty, error (and offline for rider) states.
- Accessibility: semantic HTML, labels, keyboard support; test with Testing Library by role/label.
- Styling: Tailwind with design tokens only; no magic colours or sizes.

## Testing
| Level | Scope | Tooling |
|---|---|---|
| Unit | Domain rules: cutoff, capacity, state machine, trial eligibility, fault split, ledger postings | Jest/Vitest |
| Integration | API + real PostgreSQL (no DB mocks) | Supertest + CI Postgres |
| Property/invariant | Journals always balance; capacity never exceeded under concurrency | Jest + fast-check |
| Component | Key UI states | Testing Library |
| E2E smoke | Subscribe, skip before cutoff, cook confirm, rider deliver **offline then sync**, month-end | Playwright |

Coverage guide: ≥ 80 % on services/domain code, ledger and capacity branches fully covered. Fix a bug → add a regression test first.
