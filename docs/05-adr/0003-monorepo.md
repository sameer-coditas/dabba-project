# ADR-0003: Monorepo with pnpm workspaces
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
API and web share types, zod schemas and enums. Changes often span both.

## Decision
One repository: `apps/api`, `apps/web`, `packages/shared`. pnpm workspaces; one CI pipeline with path filters.

## Consequences
Atomic cross-stack changes and a single source of truth for validation. CI must stay fast (cache, affected-only runs).

## Alternatives considered
Separate repos: version drift and duplicated types.
