# ADR-0007: Cook capacity is a hard cap enforced in the database
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Pushing more meals than a cook can make cost two cooks in the pilot. Assignments and reassignments can happen concurrently.

## Decision
Maintain `cook_day_capacity(reserved, capacity)` with a CHECK constraint and reserve via a single conditional UPDATE. If no capacity, try another cook; if none, compensate the customer and alert ops. Capacity is never exceeded to keep the promise.

## Consequences
Overload is impossible by construction, even under concurrency. Some meals may be compensated rather than delivered; this is an intended trade-off.

## Alternatives considered
Soft limits with warnings: repeats the pilot failure. Application-level locks: error-prone.
