# ADR-0011: Ops live board uses polling (SSE later)
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Ops needs a near-real-time board of ~2,000 daily meals. Updates within 15–30 seconds are acceptable.

## Decision
Use TanStack Query polling every 15–30 s against read-optimised endpoints. Revisit Server-Sent Events if latency needs tighten or load grows.

## Consequences
Simplest to build and operate, works through any proxy. Slightly stale data and more requests; acceptable at this scale.

## Alternatives considered
WebSockets/SSE now: more infrastructure and failure modes for little benefit.
