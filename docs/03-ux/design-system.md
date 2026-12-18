# Design system

**Feel:** warm, trustworthy, home-style. Plain language. Calm by default, unmistakable when something needs attention.

## Principles
1. **Show status, not guesswork.** Every meal, sync and payment shows a state.
2. **Always show consequences before confirming** (cutoff, credit, who is affected).
3. **Colour is never the only signal.** Pair with icon and text.
4. **Built for hands and sunlight.** Riders and cooks: big targets, high contrast, one primary action per screen.
5. **Fewer words, no jargon.** Short labels; translatable strings only.

## Tokens (starting values; verify contrast in implementation)
| Token | Value | Use |
|---|---|---|
| `color.primary` | `#B45309` | Primary buttons, links (white text ≥ 4.5:1) |
| `color.primary-soft` | `#FEF3C7` | Highlights, selected rows |
| `color.success` | `#15803D` | Delivered, synced, balanced |
| `color.warning` | `#A16207` | At risk, near cutoff |
| `color.danger` | `#B91C1C` | Failed, blocked, imbalance |
| `color.info` | `#1D4ED8` | In progress, neutral notices |
| `color.text` / `muted` / `border` / `bg` | `#111827` / `#4B5563` / `#D1D5DB` / `#FFFFFF` | Base neutrals |
| Font | Inter + Noto Sans Devanagari fallback | |
| Type scale | 12 / 14 / 16 / 20 / 24 / 32 | Body default 16 (rider/cook ≥ 16) |
| Spacing | 4 px base: 4, 8, 12, 16, 24, 32, 48 | |
| Radius | 8 (controls), 12 (cards) | |
| Min tap target | 48 px (rider/cook), 40 px (ops) | |
| Breakpoints | 360 / 768 / 1280 | Mobile-first, ops desktop-first |

## Components
Button (primary/secondary/danger, loading) · Input, OTP input, Select, Date/range picker · Diet tag (Veg, Jain, No onion-garlic, Contains peanut…) · Status chip · Money display (₹, from paise) · Cutoff countdown · Sync badge · Bottom sheet (mobile) · Modal · Toast · Empty state · Skeleton · Data table (sort, filter, export) · Timeline (order events) · Stat card · Banner (offline, degraded) · Calendar grid.

## Patterns
- **Meal status chip:** Planned (grey) · Locked (blue) · Assigned (blue) · Confirmed (blue) · Ready (amber) · Picked up (amber) · Delivered (green) · Skipped (grey) · Reassigning (amber, "Finding another cook") · Failed (red) · Compensated (grey/green).
- **Sync badge (rider):** `Saved on phone` (amber, clock icon) → `Synced` (green, check) → `Failed – tap to retry` (red).
- **Cutoff:** every skip/pause/redirect shows "Changes close at {time}" with a countdown; after cutoff the action becomes "Request emergency change".
- **Money:** always shows what is charged, credited or refunded and why, in plain words.
- **Diet safety:** allergens use a distinct high-contrast tag and appear on cook, customer and rider screens.
- **Destructive actions:** confirm with consequence text; ops overrides require a reason (audited).
- **Empty/loading/error/offline** states are mandatory for every screen.

## Content and accessibility
Simple English now, strings in i18n files for Hindi/Marathi later · 24-hour or 12-hour times follow device locale · WCAG 2.1 AA · focus visible, labels on all inputs, screen-reader names on icon buttons · respect reduced motion.
