# Frontend architecture

**Stack:** React 18 · TypeScript (strict) · Vite · React Router · TanStack Query (server state) · React Hook Form + zod · Tailwind CSS + Radix primitives · react-i18next · Workbox + Dexie (rider offline) · Vitest + Testing Library + Playwright.

## One app, four portals ([ADR-0004](../05-adr/0004-single-react-app-role-portals.md))

```
apps/web/src/
  portals/
    customer/   cook/   rider/   ops/      # route trees, lazy-loaded; no imports between portals
  shared/
    ui/          # design-system components
    api/         # generated typed client + TanStack Query hooks
    lib/         # money (paise→₹), dates (IST), i18n, auth
  app/           # router, providers, role guards
packages/shared/ # zod schemas, enums, constants shared with the API
```

Routes: `/` customer · `/cook` · `/rider` · `/ops` (finance under `/ops/finance`). A role guard redirects users to their portal. Each portal is code-split so a rider never downloads the ops console.

## State and data
- **Server state:** TanStack Query (cache, retries, invalidation). No server data in global stores.
- **Forms:** React Hook Form with the shared zod schemas, so FE and BE validate identically.
- **Client state:** local component state; a tiny store (Zustand) only for auth/session and UI preferences.
- **Money/time:** only via `shared/lib/money` and `shared/lib/time`; never format manually.

## Rider offline design
- Service worker (Workbox) caches the app shell and today's route data when the rider starts the day.
- Every action (picked up, delivered, box returned, problem) is written to an **IndexedDB outbox** (Dexie) with a client `event_id`, then synced when online (retry with backoff, plus on app foreground).
- UI shows per-action state: **Saved on phone → Synced** (and **Failed – tap to retry**). This fixes "rider doesn't know if it got marked".
- App updates apply on next app open, never mid-route.

## Cross-cutting
- **Responsive:** customer/cook/rider mobile-first; ops desktop-first with dense tables.
- **Live updates:** ops board polls every 15–30 s via TanStack Query ([ADR-0011](../05-adr/0011-polling-for-live-updates.md)).
- **i18n:** all strings via keys from day one (English first; Hindi/Marathi ready).
- **Accessibility:** WCAG 2.1 AA; large tap targets for riders and cooks.
- **Errors/loading:** every screen defines loading, empty, error and offline states ([03-ux](../03-ux/README.md)).
- **Performance budget (suggested):** rider portal ≤ 150 KB gzipped initial JS; customer portal LCP < 2.5 s on mid-range Android over 4G.
