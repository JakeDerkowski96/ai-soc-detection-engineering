---
title: "KPIs, KRIs and maturity"
description: "Metrics that show whether the program works, their data sources, and a maturity model."
type: reference
status: draft
owner: human
tags:
  - governance
  - kpi
updated: 2026-12-07
---
# KPIs, KRIs and maturity

## KPIs

| KPI | Definition | Source |
|---|---|---|
| First-pass validation rate | Detections passing at the first DV cycle | `lab/reports/` |
| Cycles to pass | Mean TD to DV cycles per detection | Reports and validation requests |
| Time to tune | Jira item opened to PR merged | Jira, git |
| False-positive share | Items classed false positive over all closed, per detection and tenant | Closure classifications |
| Coverage | Prioritised ATT&CK techniques with at least one validated, deployed detection | `detections/`, reports |
| Queue age | Median age of new-detection and tuning items | Queues, Jira |

## KRIs

| KRI | Why it matters |
|---|---|
| Deployed detections with no passing report for the current version | Unverified logic in production |
| Tenants missing a required table for a deployed detection | Silent blind spots |
| Detections with zero alerts for an abnormal period | Possibly broken |
| Golden scenarios per detection = 0 | No human-anchored evidence |

## Maturity model

| Level | Description |
|---|---|
| 1 Ad hoc | Detections created in the portal; no tests |
| 2 Managed | Detections in git; schema-validated |
| 3 Validated | Independent lab validation gates every change (target of this repo) |
| 4 Measured | KPIs drive tuning; coverage is tracked against a threat model |
| 5 Adaptive | Agents propose changes from telemetry within guardrails |

The dashboard computes the counts it can from the repo ([[lab/architecture]]); the rest need the sources above.
