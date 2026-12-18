# ADR-0006: Double-entry ledger in integer paise
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Finance reported month-end books not tallying across advances, refunds and cook payouts. Customers prepay and only pay for delivered meals; faults must be charged to the responsible party.

## Decision
All money movement is recorded as immutable double-entry journals (debits = credits) with unique idempotency keys. Amounts are integer paise. Corrections are reversing journals. Charge happens on delivery from a prepaid wallet **(assumed)**. Closed periods reject postings.

## Consequences
Every rupee is traceable and reconcilable; fault split is expressible (cook/rider/platform). Needs careful design and tests; reports must read the ledger, never mutate balances.

## Alternatives considered
Balance columns on wallets: fast but unauditable and prone to drift.
