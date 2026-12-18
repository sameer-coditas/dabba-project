# ADR-0005: PostgreSQL-only: pg-boss for jobs, no Redis in v1
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Daily generation, cutoff locking, fallback sweeps, payouts and reconciliation need reliable scheduled and queued jobs. Volume is low.

## Decision
Use pg-boss (queue and cron on PostgreSQL). No Redis or message broker in v1. Jobs are idempotent and keyed by (job, service_date, scope).

## Consequences
One fewer system to run and back up; jobs can enlist in the same transaction as data changes. Throughput is lower than Redis-based queues, which is acceptable at this scale; revisit if volume grows 10x.

## Alternatives considered
BullMQ + Redis: extra infrastructure. Cron in the API process: unreliable with multiple instances.
