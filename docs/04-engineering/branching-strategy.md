# Branching strategy

**Trunk-based development** with short-lived branches ([ADR-0009](../05-adr/0009-trunk-based-development.md)).

```
main ──●────●────●────●────●──▶   (always deployable, protected)
        \  /      \  /
         feat/…    fix/…           (live ≤ 2 days, squash-merged)
tag v2026.12.17.1 ──▶ hotfix/…     (only if a hotfix must branch from a release)
```

| Rule | Detail |
|---|---|
| Base branch | `main`, protected: PR required, CI green, ≥ 1 approval, no direct push, no force-push |
| Branch names | `feat/<issue>-short-slug`, `fix/<issue>-…`, `chore/…`, `docs/…`, `hotfix/<issue>-…` |
| Lifetime | ≤ 2 days; split work or use a feature flag instead of long branches |
| Merge method | **Squash merge**; squashed title is a Conventional Commit |
| Rebase | Keep up to date with `main` before merging |
| Releases | Tag `main`; no long-lived `develop` or `release` branches |
| Hotfix | Branch from `main` (or the release tag if `main` has moved), PR, fast review, tag, deploy |
