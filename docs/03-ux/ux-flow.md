# UX flows

## Customer: subscribe
```mermaid
flowchart TD
  A[Open app] --> B[Verify phone OTP]
  B --> C[Set location]
  C --> D[Browse cooks nearby]
  D --> E[Open cook: weekly menu, diet tags, price]
  E --> F[Choose plan: days, portions, start date]
  F --> G[Confirm diet/allergens and delivery instructions]
  G --> H{Eligible for free trial?}
  H -->|Yes| I[Start trial]
  H -->|No| J[Pay in advance]
  I --> K[Today screen]
  J --> K
```

## Customer: skip, pause, redirect
```mermaid
flowchart TD
  A[Calendar] --> B[Pick date or range]
  B --> C{Action}
  C -->|Skip or Pause| D[Show cutoff and credit amount]
  C -->|Redirect| E[Pick other address]
  D --> F{Before cutoff?}
  E --> F
  F -->|Yes| G[Confirm. Credit shown in wallet]
  F -->|No| H[Explain cutoff. Offer emergency request]
  H --> I[Request goes to policy or ops]
```

## Cook: daily
```mermaid
flowchart TD
  A[Open Today] --> B[See meals to cook and diet notes]
  B --> C{Can cook today?}
  C -->|Yes| D[Confirm]
  C -->|No| E[Mark unavailable: sick, gas, festival]
  E --> F[See that fallback is being arranged]
  D --> G[Cook]
  G --> H[Mark ready]
```

## Rider: deliver (offline-safe)
```mermaid
flowchart TD
  A[Start day: route cached] --> B[Pick up at kitchen 1..n]
  B --> C[Confirm count and boxes out]
  C --> D[Go to drop]
  D --> E{Access allowed?}
  E -->|Yes| F[Hand over]
  E -->|Reception only| G[Leave at reception, note name]
  E -->|Blocked| H[Report problem]
  F --> I[Mark delivered, collect empty box]
  G --> I
  I --> J[Saved on phone]
  J --> K{Network?}
  K -->|Yes| L[Synced]
  K -->|No| M[Queued, retry automatically]
```

## Ops: exception handling
```mermaid
flowchart TD
  A[Alert: cook not confirmed / not picked up / no fallback] --> B[Open exception queue]
  B --> C[Open order timeline]
  C --> D{Action}
  D --> E[Reassign cook]
  D --> F[Contact rider or cook]
  D --> G[Compensate customer]
  G --> H[Open incident, attribute fault, set cost bearer]
```

## Finance: month-end
```mermaid
flowchart TD
  A[Open reconciliation] --> B[Ledger vs gateway vs payouts]
  B --> C{Variance is zero?}
  C -->|No| D[Drill into differences, post corrections]
  D --> B
  C -->|Yes| E[Approve and lock period]
  E --> F[Export reports]
```
