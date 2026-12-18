# ADR-0004: One React app with four role-based portals
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Four user groups need different experiences: customer, cook, rider (offline, mobile) and ops/finance (dense desktop). A small team benefits from shared components and one deployment.

## Decision
A single Vite React app with four lazy-loaded route trees (`/`, `/cook`, `/rider`, `/ops`). Portals never import each other; shared code lives in `shared/`. Role guards route users to their portal.

## Consequences
Shared design system, one deploy, easy cross-portal consistency. Code-splitting keeps the rider bundle small. If a portal diverges, it can be split into its own app because the boundaries already exist.

## Alternatives considered
Four separate apps: duplicated setup and slower delivery now. One undifferentiated app: bundle bloat and tangled code.
