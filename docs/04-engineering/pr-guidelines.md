# PR guidelines

## Author
- **Small:** aim for ≤ 400 changed lines; one purpose per PR. Split refactors from behaviour changes.
- **Title:** Conventional Commit style, e.g. `feat(subscriptions): skip a day before cutoff (C-05)`.
- Link the issue, requirement ID and screen ID.
- Self-review the diff first. Use a **draft PR** early for feedback.
- Add screenshots/screen recording for UI; show offline behaviour for rider changes.
- State **how it was tested** and any risk (money, migrations, jobs, capacity).

## Reviewers
- First response within **1 working day**; aim to finish within 2.
- **One approval** normally; **two** for ledger/money, migrations, auth, capacity/assignment.
- Check: correctness against acceptance criteria · edge cases (cutoff boundaries, duplicates, offline) · security/permissions · transaction and idempotency · tests meaningful · naming and readability · migration safety · UX states.
- Be specific and kind. Prefix non-blocking comments with `nit:`. Approve when only nits remain.
- The author resolves threads; the reviewer re-checks changes. No "LGTM" without reading.

## Merge
Author merges after approval and green CI. Delete the branch. Never merge a red build or an unresolved blocking comment.

## Template (`.github/pull_request_template.md`)
```markdown
## What & why
<!-- Problem and solution in 2–3 lines. Link: issue, requirement ID (e.g. C-05), screen ID -->

## How I tested
- [ ] Unit  - [ ] Integration  - [ ] Manual on staging  - [ ] Offline (rider changes)

## Screenshots / recording
<!-- UI changes -->

## Risk & rollout
- [ ] Touches money/ledger  - [ ] Migration  - [ ] Job/schedule  - [ ] Capacity/assignment
- Feature flag: <name or n/a> · Rollback: <how>

## Checklist
- [ ] Meets Definition of Done  - [ ] Docs/ADR updated  - [ ] No PII in logs
```
