---
name: ux-review
description: "Review a module's UX design (2-design.html in its module-docs folder) against a fixed set of review cases (spec and screen coverage, states, design-system conformance, accessibility, usability, self-containment) and write ux-report.md with a verdict, a meaningful summary, per-case results and findings. Use whenever the user runs /ux-review or asks to review, audit, check or critique a module's design or UX, for example \"/ux-review auth\" or \"is the subscriptions design ready for build?\", even if they do not say \"ux-review\"."
argument-hint: "[module]"
---

# UX Review

Reviews what was designed, finds gaps against the spec and design system, and records an honest verdict. You are the reviewer, not the designer: report problems and fixes, but never edit the design or the other docs.

## Invocation

`/ux-review <module>`, for example `/ux-review auth`. If the module is missing, use the one being discussed or ask once.

## Inputs

Docs root = the folder containing `01-product/` (look in the working directory, its parents, then `/mnt/user-data/outputs`). Module folder = `<docs-root>/modules/<module>/`.

Required: `2-design.html`. If it is missing, stop and say to run `/module-docs <module> design` first.
Read for comparison: `0-specs.md` (screens, requirement IDs, rules), `03-ux/screen-specs.md` (this module's screens), `03-ux/design-system.md` (tokens, status mapping, patterns), `03-ux/ux-flow.md` (flows). If one is missing, mark the cases that depend on it Not verified and say why.

## Method

1. Run `python3 scripts/inspect_design.py <module folder>/2-design.html` (path relative to this skill's folder). It returns measurements: screens and the states each shows, contrast ratios, tap target sizes, unlabeled controls, hard-coded colours, external requests and more.
2. Read `2-design.html` yourself for everything the script cannot judge: whether content matches the screen specs, whether flows are complete, whether messages help, whether allergen information stands out.
3. Evaluate every case in `references/review-cases.md`. Give each a result with evidence: the screen ID or selector and, where useful, the measured value. Never pass a case without evidence; if you could not check it (for example real rendering or layout at 360 px), mark it Not verified.
4. If a headless browser is available (Playwright, Chromium), you may render the screens at the surface's width to check layout; if not, say in the report that rendering was not done.
5. Work out the verdict with the rule in `references/review-cases.md`.

## Write `ux-report.md`

Save it in the module folder, replacing any previous report. Use this structure:

```markdown
---
module: <module>
doc: ux-report
design: 2-design.html
reviewed: YYYY-MM-DD
verdict: PASS | PASS WITH FINDINGS | FAIL
---
# <Module> · UX report

## Summary
**Verdict: FAIL** (state it in bold at the top; say plainly when the design failed.)
Three to six sentences a busy reader can act on: what was reviewed (screens, flows), the overall quality, what is strong, the findings that block or matter most and why they matter to users, and the recommended next step. Then a counts table: Pass, Fail, N/A, Not verified, with Fail split by Blocker, Major, Minor.

## Findings
Ordered Blocker, Major, Minor. One block each:
### F-01 · <short title> · Blocker | Major | Minor
- **Case:** UXR-xx
- **Where:** screen ID or selector
- **Evidence:** what was seen or measured
- **Impact:** what it does to the user
- **Fix:** the specific change to make
(If there are no findings, write "No findings.")

## Results by case
| Case | Check | Severity | Result | Evidence or note |
|---|---|---|---|---|

## Screen coverage
| Screen | In spec | In design | States shown | Requirements cited |
|---|---|---|---|---|

## Scope and limits
What was reviewed, how (static analysis, reading, rendering or not), and what was not verified.
```

Keep findings specific and actionable; merge duplicates (one finding for "no labels on four inputs", not four findings). Do not pad: a clean design gets a short report.

## Finish

Reply briefly: the verdict, the counts, the top findings (at most three), and the path to `ux-report.md`. Do not paste the whole report.
