---
title: "Detection lifecycle"
description: "The eight stages a detection passes through, in order, with owners."
type: folder-index
status: draft
owner: human
tags:
  - lifecycle
  - index
updated: 2026-12-07
---
# Detection lifecycle

```mermaid
flowchart LR
    A[01 Intake and data readiness] --> B[02 Development]
    B --> C[03 Validation and testing]
    C --> D[04 Deployment]
    D --> E[05 Monitoring]
    E --> F[06 Tuning]
    F --> C
    E --> G[07 Retirement]
    E --> H[08 Response handoff and feedback]
    H --> F
```

| Stage | Owner | Note |
|---|---|---|
| 01 | TD (DV consulted) | [[lifecycle/01-intake-and-data-readiness]] |
| 02 | TD | [[lifecycle/02-development]] |
| 03 | DV | [[lifecycle/03-validation-and-testing]] |
| 04 | Human-approved pipeline | [[lifecycle/04-deployment]] |
| 05 | Platform and TD | [[lifecycle/05-monitoring]] |
| 06 | TD, validated by DV | [[lifecycle/06-tuning]] |
| 07 | Human with TD | [[lifecycle/07-retirement]] |
| 08 | SOC analysts and TD | [[lifecycle/08-response-handoff-and-feedback]] |

Cross-cutting concerns (governance, quality assurance, analytics, automation) are **standards**, not stages: see [[standards/README|standards]] and [[governance/README|governance]]. Inputs to the lifecycle (threat intelligence, purple teaming) are in [[inputs/README|inputs]].
