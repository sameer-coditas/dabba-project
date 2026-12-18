# ADR-0008: Offline-first rider PWA with idempotent event outbox
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Riders work in basements with no network; today the app hangs and they cannot tell if a delivery was saved. Fault disputes need reliable timestamps.

## Decision
Rider portal is a PWA. Service worker caches the shell and the day's route. Each action is a client-generated event stored in IndexedDB and synced with retries. Server de-duplicates by `event_id`, stores client and server times, accepts late events. UI always shows Saved on phone / Synced / Failed.

## Consequences
Riders can always complete work and see its status. Requires careful conflict and ordering rules and API backward compatibility across app versions.

## Alternatives considered
Online-only with spinner: current problem. Native app: slower to deliver now; revisit later.
