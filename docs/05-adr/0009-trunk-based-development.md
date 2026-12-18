# ADR-0009: Trunk-based development with squash merges
- **Status:** Proposed
- **Date:** 2026-12-17
- **Deciders:** Product & Engineering

## Context
Small team, frequent releases, need to avoid long-lived branch drift while protecting a daily operational service.

## Decision
Short-lived branches (≤ 2 days) off protected `main`, squash-merged via PR with CI green and review. Releases are tags on `main`. Feature flags hide incomplete work. No long-lived develop/release branches.

## Consequences
Fast integration, simple history, easy rollback. Requires discipline with flags and small PRs.

## Alternatives considered
GitFlow: ceremony and merge pain not justified for this team size.
