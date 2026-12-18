# 0-specs.md

Purpose: the single source of truth for what the module does, written so tests, design and plan can all be derived from it.

## Template
```markdown
---
module: <module>
doc: specs
status: draft            # draft | review | approved
sources: [01-product/scope.md, 02-architecture/be-architecture.md, ...]
updated: YYYY-MM-DD
---
# <Module> · Specs

## 1. Purpose and scope boundary
One paragraph. **In scope:** ... **Out of scope / owned by other modules:** ...

## 2. Users and surfaces
Who uses it, through which portal.

## 3. Requirements
| ID | Requirement | Priority | Phase | Source |
|---|---|---|---|---|
Use the project's own IDs (for example C-05) as `Source`; if the project has none, use `REQ-<MOD>-nn`. Priority: Must / Should / Could.

## 4. Acceptance criteria
For each requirement, one or more `AC-<ID>-n` in Given / When / Then form. Every requirement has at least one.

## 5. Business rules
`BR-nn`: cutoffs, capacity, money, eligibility, fault attribution. Cite the source doc.

## 6. Domain model
Entities and key fields, states and allowed transitions, invariants.

## 7. API and events
Endpoint · role · idempotency · errors. Jobs and events the module emits or consumes.

## 8. UX references
Screen IDs and flows from `03-ux` (link, don't copy).

## 9. Non-functional and gates
Relevant gates from the Definition of Done (money, capacity, offline, jobs, migrations), performance, security.

## 10. Dependencies
Other modules and external services.

## 11. Decisions
Linked ADRs.

## 12. Open questions and assumptions
Numbered, with who can answer.

## 13. Change log
| Date | Change | Source |

## Notes (manual)
Never edited by the skill.
```

## Rules
- Requirements are testable statements, one behaviour each. No implementation detail beyond what the architecture docs already decide.
- Copy facts from the sources; when sources conflict, list the conflict under open questions.
- Link instead of duplicating long content (screen specs, ADRs).
