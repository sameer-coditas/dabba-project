# ADR-0002: Modular monolith, not microservices
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Launch scale is ~2,000 subscribers and a few thousand meals/day, with a small team. Money, capacity and order state need strong transactional consistency.

## Decision
Build one deployable backend with strict module boundaries (identity, catalog, subscriptions, orders, fulfilment, delivery, incidents, ledger, notifications, ops, audit). Modules interact only through public service APIs. A separate worker process runs jobs from the same codebase.

## Consequences
Simple to build, test, deploy and keep consistent; cross-module transactions are easy. Boundaries must be enforced by lint rules and review. A module can be extracted later if scale demands.

## Alternatives considered
Microservices: operational overhead and distributed transactions with no scale benefit. Unstructured monolith: faster at first, hard to evolve.
