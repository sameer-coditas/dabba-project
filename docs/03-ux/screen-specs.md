# Screen specs

Legend: **S** = states to design beyond the happy path (L loading, E empty, Err error, Off offline).

## Customer (mobile-first)
| ID | Screen | Content & actions | Notes / S |
|---|---|---|---|
| C1 | Sign in | Phone, OTP, resend | Err wrong OTP, rate-limited |
| C2 | Location | Detect or enter address, confirm | Out-of-area message |
| C3 | Cook list | Cards: cook, rating, diet tags, price, distance, availability; filters (diet, allergens) | E no cooks nearby; L |
| C4 | Cook detail | Weekly menu, tags, price, rating, capacity availability, Subscribe | Sold-out state |
| C5 | Plan setup | Days, portions/eaters, start date, diet/allergens, delivery instructions (e.g. reception) | Incompatible diet warning |
| C6 | Checkout | Summary, trial or advance payment, wallet use | Payment failure, retry safe (idempotent) |
| C7 | Today (home) | Today's meal status timeline, rider ETA if available, next meals, cutoff countdown, quick skip | L, Err, no meal today |
| C8 | Calendar | Month grid showing delivered/planned/skipped/paused/redirected | |
| C9 | Change sheet | Skip, Pause range, Redirect to address; cutoff + credit preview; confirm | After-cutoff → emergency request |
| C10 | Wallet | Balance, credits, refunds, statement lines with reasons | E no transactions |
| C11 | Report issue | Pick meal, issue type (late/wrong/missing), photo optional, submit | Shows expected resolution |
| C12 | Rate meal | Stars + tags + comment | Appears after delivery |
| C13 | Profile | Diet/allergens, addresses, eaters, language, refer a friend | |

## Cook (mobile-first)
| ID | Screen | Content & actions | Notes / S |
|---|---|---|---|
| K1 | Sign in & kitchen profile | OTP, name, area, diet capabilities | |
| K2 | Today | Meals count, per-diet breakdown, notes (allergens), Confirm, Mark ready | Confirm deadline countdown |
| K3 | Weekly menu | Edit items per day, tags, photo | Publish warning for changes inside cutoff |
| K4 | Capacity & days off | Max meals/day, days off calendar | Cannot reduce below already-reserved meals without warning |
| K5 | Prices | Edit price per item/plan | Explains it applies to new periods |
| K6 | Mark unavailable | Reason (sick/gas/festival), date(s), see impact | Confirms fallback is being arranged |
| K7 | Payouts | Weekly statement: meals, amounts, commission, deductions with reasons | E none yet |
| K8 | Ratings | Average, recent feedback | |

## Rider (mobile, offline-first, one-hand use)
| ID | Screen | Content & actions | Notes / S |
|---|---|---|---|
| R1 | My route | Batch: ordered pickups then drops; progress; **always-visible sync status** | Off banner; cached |
| R2 | Pickup | Kitchen, meal count, diet/allergen flags, boxes out, Confirm pickup | Count mismatch → report |
| R3 | Drop | Address, floor/desk, delivery instructions, Mark delivered, receiver name/photo (optional), collect empty box | Reception-only mode; Off: saves locally |
| R4 | Problem | Can't access, customer unreachable, box lost; reason + note | Works offline |
| R5 | Boxes | Boxes held, to return, scan in/out | |
| R6 | Outbox | Pending/failed actions with retry | Never blocks work |

## Ops console (desktop-first)
| ID | Screen | Content & actions | Notes / S |
|---|---|---|---|
| O1 | Live board | Today's meals by status columns/counts, exception badge, cook confirmation progress, rider progress | Auto-refresh 15–30 s |
| O2 | Exceptions queue | Sorted by urgency and deadline: cook not confirmed, not picked up, no fallback, rider offline | Assign owner, snooze |
| O3 | Order detail | Timeline of events with server/client times, customer/cook/rider, actions: reassign, cancel, compensate | Reason required, audited |
| O4 | Fallback console | Candidate cooks by capacity/diet/area, one-click reassign | Shows why others are ineligible |
| O5 | Incidents | List, detail, fault attribution (cook/rider/platform/customer), cost bearer, compensation amount | Evidence timestamps shown |
| O6 | Cooks | Directory, capacity calendar, ratings, status | |
| O7 | Customers & subscriptions | Search, subscription state, wallet, history | |
| O8 | Riders & routes | Batches, rider status, last sync time | |
| O9 | Boxes | Inventory by holder, overdue returns, loss | |
| O10 | Rules | Cutoff, commission %, trial rules, compensation rules; changes audited | Versioned |

## Finance (inside ops console)
| ID | Screen | Content & actions | Notes / S |
|---|---|---|---|
| F1 | Ledger explorer | Search journals/accounts, drill to source order/payment | Read-only |
| F2 | Payouts | Weekly run, preview per cook, approve, export | Idempotent run |
| F3 | Reconciliation | Gateway settlements vs ledger, unmatched items | |
| F4 | Month-end close | Variance report (must be ₹0), approve, lock period, export | Locked periods immutable |
| F5 | Refunds & compensation | Register by bearer and reason | |
