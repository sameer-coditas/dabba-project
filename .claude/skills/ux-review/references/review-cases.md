# Review cases

Severity: **Blocker** (unsafe or unusable, e.g. allergen risk or rider cannot tell if work is saved), **Major** (breaks a requirement, state or accessibility need), **Minor** (polish, consistency).
Result per case: **Pass**, **Fail**, **N/A** (with reason) or **Not verified** (could not be checked; never counted as a pass).
`Script` shows which `inspect_design.py` field gives evidence; the rest is judgement from reading the HTML and the docs.

## Coverage and traceability
| ID | Check | Severity | Evidence |
|---|---|---|---|
| UXR-01 | Every screen the spec or `03-ux/screen-specs.md` lists for this module exists as a `screen-<ID>` section | Major | Script `screens` vs spec |
| UXR-02 | Each screen cites the requirement IDs it satisfies; every UI-facing Must requirement is covered by some screen | Major | Script `requirement_ids` vs spec |
| UXR-03 | Key flows from `03-ux/ux-flow.md` are represented and every step has a screen or state | Major | Read |
| UXR-04 | Each screen contains the content and actions its screen spec lists | Major | Read vs screen-specs |

## States and feedback
| ID | Check | Severity | Evidence |
|---|---|---|---|
| UXR-05 | Each screen shows loading, empty and error states where they apply | Major | Script `states` |
| UXR-06 | Rider screens show offline and the sync badge states (Saved on phone, Synced, Failed - tap to retry) | Blocker | Script `sync_badge`, `offline` |
| UXR-07 | Cutoff-related screens show the cutoff time and the consequence of acting before or after it | Major | Script `cutoff` + read |
| UXR-08 | Destructive actions and ops overrides state the consequence and ask for confirmation or a reason | Major | Read |
| UXR-09 | The user can always tell what is happening (statuses, timers, progress) | Major | Read |
| UXR-10 | Error messages say what happened and how to recover | Major | Read |

## Design system
| ID | Check | Severity | Evidence |
|---|---|---|---|
| UXR-11 | Colours come from tokens; no hard-coded colours outside `:root` | Minor | Script `css.hard_coded_*`, `inline_style_colors` |
| UXR-12 | Token values and scales match `03-ux/design-system.md` | Minor | Read vs design-system |
| UXR-13 | The same component uses the same markup and classes everywhere | Minor | Read |
| UXR-14 | Status chips follow the defined mapping and pair colour with icon and text | Major | Read vs design-system |
| UXR-15 | Money shows as rupees, times as IST, in the documented format | Minor | Script `rupee_symbol_used` + read |

## Accessibility
| ID | Check | Severity | Evidence |
|---|---|---|---|
| UXR-16 | Text contrast is at least 4.5:1 (3:1 for large text) in light and dark | Major | Script `contrast_below_4_5`, `token_contrast_below_4_5` |
| UXR-17 | Colour is never the only signal | Major | Read |
| UXR-18 | Tap targets are at least 48 px for rider/cook screens and 40 px for ops | Major | Script `tap_target_heights` |
| UXR-19 | Inputs have labels, icon-only buttons have names, images have alt text | Major | Script `a11y` |
| UXR-20 | Focus is visible and controls are real buttons or links | Major | Script `focus_style`, `outline_removed` + read |
| UXR-21 | `lang` and viewport meta present; headings do not skip levels | Minor | Script `has_lang`, `has_viewport`, `heading_skips` |
| UXR-22 | Motion respects `prefers-reduced-motion` when animation is used | Minor | Script `animations`, `reduced_motion` |

## Usability
| ID | Check | Severity | Evidence |
|---|---|---|---|
| UXR-23 | Rider and cook screens have one clear primary action | Major | Script `primary_buttons` + read |
| UXR-24 | Allergen and diet information is prominent and distinct wherever food is shown | Blocker | Read |
| UXR-25 | Labels are short and plain, free of jargon, and suitable for translation | Minor | Read |
| UXR-26 | Navigation has no dead ends; the user can go back or cancel | Minor | Read |
| UXR-27 | Layout suits the surface: about 360 px mobile for customer, cook and rider, desktop for ops, no sideways scrolling | Major | Read CSS; Not verified if not rendered |

## Content and technical
| ID | Check | Severity | Evidence |
|---|---|---|---|
| UXR-28 | Content is realistic and taken from the spec: no lorem ipsum, TODO or TBD | Minor | Script `content` |
| UXR-29 | The file is self-contained: no external scripts, fonts, images or network calls | Major | Script `external`, `css_external_urls` |
| UXR-30 | No browser storage is used | Minor | Script `js.browser_storage` |
| UXR-31 | Dark mode is supported | Minor | Script `css.dark_mode` |

## Verdict rule
- **FAIL:** any Blocker or Major case failed.
- **PASS WITH FINDINGS:** only Minor cases failed.
- **PASS:** no failures.
Cases marked Not verified are listed in the summary; if more than a quarter of cases are Not verified, say the verdict is provisional.
