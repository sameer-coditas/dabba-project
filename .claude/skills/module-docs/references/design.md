# 2-design.html

Purpose: reviewable designs for the module's screens, derived from `0-specs.md`, `03-ux/screen-specs.md` and `03-ux/design-system.md`.

## Requirements for the file
- **One self-contained HTML file.** Inline CSS and JS; no external scripts, fonts, images or network calls (system font stacks only; icons as inline SVG or text).
- **Tokens from the design system** as CSS variables on `:root` (colours, type scale, spacing, radius, tap targets), with dark values under `prefers-color-scheme: dark`. No hard-coded colours outside the variables.
- No browser storage. Interactivity is limited to what aids review (state switcher, tabs).
- Realistic content taken from the spec (real labels, plausible values in ₹, IST times), never lorem ipsum.

## Structure
1. **Header:** module name, updated date, sources, requirement/screen IDs covered.
2. **Flow:** the module's key flow(s) from `ux-flow.md` drawn as inline SVG or styled steps.
3. **Screens:** one section per screen ID, in a device frame (mobile ~360 px for customer/cook/rider, desktop for ops/finance). Each has:
   - the default state as the main mock;
   - a state switcher for **loading, empty, error, offline** (and cutoff-passed, failed, etc. where the spec defines them);
   - annotations naming the requirement IDs and business rules each element satisfies.
4. **Components used:** the design-system components this module needs, with variants.
5. **Accessibility and content notes:** contrast, tap targets, label text, i18n keys to create.
6. **Change log** at the bottom.

## Rules
- Cover every screen the spec lists; if a screen is missing in `screen-specs.md`, add it to the spec's open questions rather than inventing behaviour.
- Reuse the same component markup across screens so the design reads as a system.
- Rider screens must show the sync badge states; cutoff-related screens must show the cutoff and consequence text.
- On update, change only the affected screens and the change log; keep section anchors stable (`#screen-<ID>`).
