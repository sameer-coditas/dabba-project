# ADR-0001: Core tech stack
- **Status:** Accepted
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Web app first for customer, cook, rider and ops. The team chose a JavaScript/TypeScript stack end to end.

## Decision
Backend: Node.js + Express + TypeScript. Database: PostgreSQL with TypeORM. Frontend: React + TypeScript.

## Consequences
One language across the stack allows shared types and zod schemas. PostgreSQL gives transactions and constraints needed for money and capacity. TypeORM requires discipline: migrations only, explicit transactions.

## Alternatives considered
Not evaluated; stack was given.
