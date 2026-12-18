# Scope & Requirements

> **Source:** Dabba discovery call. The call ended early, so open questions are at the bottom of this file. Items marked **(assumed)** were not said on the call and need confirmation.

## Users

| Role | Surface | Goal |
|---|---|---|
| Customer (office worker, student, flatmates, family) | Customer portal (mobile-first) | Get lunch daily, adjust easily |
| Cook | Cook portal (mobile-first) | Cook what she can, get paid weekly |
| Rider | Rider portal (PWA, offline-first) | Pick up, deliver, return boxes |
| Ops / support (Rahul's team) | Ops console (desktop-first) | Run the day, fix exceptions |
| Finance (Shatakshi) | Finance section of ops console | Books tally to the rupee |

## Scope & requirements

**Launch scale:** 2,000 subscribers; **15 or 50 cooks (unclear, see Open questions below)**. Design for 50+ cooks and a few thousand meals/day. **Platform:** web app now (React + TypeScript SPA, Node/Express/PostgreSQL API); native apps are later.

**Phase** column maps to the [roadmap](roadmap.md).

### Customer
| ID | Requirement | Phase |
|---|---|---|
| C-01 | Find cooks serving my location; filter by diet/allergens, cuisine, rating | 1 |
| C-02 | Subscribe monthly (days, portions, start date) and pay in advance | 1 |
| C-03 | Dietary profile: allergens (e.g. peanut), Jain, no onion/no garlic. Menu items carry matching tags; incompatible cooks/meals are not offered | 1 |
| C-04 | Shared subscription: several eaters/portions under one subscription (flatmates, family) | 2 |
| C-05 | Skip a day, pause a date range (holidays), redirect one day's delivery to another address (e.g. other office) | 2 |
| C-06 | Cutoff rules: changes accepted until the cutoff; after it, a limited emergency exception (policy open, see Open questions below) | 2 |
| C-07 | Charge only for delivered meals; skipped/failed meals return to wallet or are refunded | 2 |
| C-08 | "Today" view with live status: confirmed → ready → picked up → delivered | 2 |
| C-09 | Report late/wrong/missing meal and receive fair compensation | 3 |
| C-10 | Rate meal and cook | 4 |
| C-11 | One free trial per real person (guard against repeats: one pilot user did 4) | 3 |
| C-12 | Refer a friend and earn a reward (reward undecided) | 4 |

### Cook
| ID | Requirement | Phase |
|---|---|---|
| K-01 | Onboarding and kitchen profile (service area, diet capabilities) | 1 |
| K-02 | Publish weekly menu with diet/allergen tags | 1 |
| K-03 | Set max meals per day and days off. **System never assigns beyond it** | 1 |
| K-04 | Set own prices. Applies to new subscriptions/periods, not mid-paid period **(assumed)** | 1 |
| K-05 | Daily view: meals to cook, dietary notes; confirm; mark ready | 1 |
| K-06 | Declare unavailability (sick, gas cylinder, festival) | 2 |
| K-07 | Weekly payout statement; paid weekly | 3 |
| K-08 | See ratings and feedback | 4 |

### Fulfilment
| ID | Requirement | Phase |
|---|---|---|
| F-01 | Generate daily meal orders from active subscriptions, excluding skips/pauses, applying redirects | 1 |
| F-02 | Assign each meal to a cook by capacity, dietary compatibility, service area | 1 |
| F-03 | Automatic fallback when a cook is unavailable. If none is eligible: compensate customer and alert ops | 2 |
| F-04 | Ranking blends quality (ratings) with exposure for new cooks | 4 |

### Delivery
| ID | Requirement | Phase |
|---|---|---|
| D-01 | Delivery batches: multi-kitchen pickup, drop before the lunch deadline | 1 |
| D-02 | Rider app works offline; clearly shows "saved on phone" vs "synced" | 2 |
| D-03 | Per-address delivery instructions (e.g. leave at reception); record how it was handed over | 2 |
| D-04 | Steel box tracking: who holds which box; scan out/in; loss reporting | 2 |
| D-05 | Timestamp every handoff (ready, picked up, delivered) as dispute evidence | 1 |

### Ops
| ID | Requirement | Phase |
|---|---|---|
| O-01 | Live board of today's meals by status; replaces WhatsApp groups | 1 |
| O-02 | Proactive alerts (cook not confirmed, meal not picked up, rider offline, no fallback found) | 3 |
| O-03 | Manual overrides (reassign, cancel, compensate), all audited | 2 |
| O-04 | Incident handling: attribute fault (cook / rider / platform / customer) → cost bearer | 3 |
| O-05 | Configurable rules: cutoff, commission %, trial, compensation | 2 |
| O-06 | Directories: cooks, customers, riders | 1 |

### Finance
| ID | Requirement | Phase |
|---|---|---|
| P-01 | Collect advance payments online | 1 |
| P-02 | Double-entry ledger: every rupee (advance, refund, commission, payout, compensation) traceable | 1 |
| P-03 | Commission on every delivered meal | 1 |
| P-04 | Weekly cook payouts | 3 |
| P-05 | Refunds, credits and compensation posted against whoever bears the cost | 3 |
| P-06 | Month-end reconciliation (ledger vs gateway vs payouts), variance report, period lock | 3 |

### Non-functional
- **Money correctness:** integer paise, immutable ledger, idempotent payment handling.
- **Reliability:** the daily order/assignment run must be idempotent and monitored; a failure must alert, not silently skip.
- **Offline:** rider flows tolerate no network and duplicate/late syncs.
- **Performance:** ~2,000+ meals/day; peaks around the cutoff and the 11:30–13:00 delivery window.
- **Security & privacy:** role-based access, PII protection (addresses, phones), audit trail on every override and money movement.
- **Time:** all business dates in IST; timestamps stored in UTC.
- **Accessibility/language:** mobile-first, readable outdoors, ready for Hindi/Marathi **(assumed)**.

### Out of scope for v1 **(assumed)**
Native mobile apps · breakfast/dinner · multiple cities · in-app chat · automatic route optimisation · third-party delivery partners · cook advertising/promotions.

## Open questions & assumptions

**To ask on the next call**
1. **Scale:** "fifteen cooks, two thousand subscribers", then Rahul said "fifty". 2,000 subscribers over 15 cooks is ~130 meals per home cook, which seems too high. Which is it?
2. **Deadline** ("can we get it by…" was cut off) and team size/budget.
3. **Cutoff:** what time? Per cook or global? What happens after it when someone has a fever ("who pays for the sabzi?" was left unresolved)?
4. **Commission:** percentage, and whether flat or tiered.
5. **Compensation rules:** how much for late / wrong / missing, and the fault split when cook and rider blame each other.
6. **Referral reward** and free-trial length/limits (what counts as "same person": phone, address, payment method, device?).
7. **Payments:** gateway, UPI/cards, wallet refunds, what happens to unused balance when a subscription ends.
8. **Boxes:** deposit, loss charge, who owns the steel boxes.
9. **Rider model:** employees or gig; own phones?
10. **Compliance:** food-safety licensing for home cooks, GST on commission **(not discussed)**.
11. **Notifications:** WhatsApp, SMS or both?
12. **Service area/cities** for launch.

**Assumptions made in these docs:** lunch only; charge-on-delivery from a prepaid wallet; subscription prices lock for the paid period; Hindi/Marathi readiness; GitHub for source control and CI.

**Transcript terms interpreted** (auto-generated transcript): "home books" = home cooks · "launch" = lunch · "permission" = commission · "writers" = riders · "jane" = Jain · "paws" = pause · "bare the cost" = bear the cost.
