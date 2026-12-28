---
title: "Production readiness gates and noise budgets"
description: "What a reviewer must be able to verify before a rule is approved, with proposed noise budgets."
type: standard
status: draft
owner: human
tags:
  - standards
  - quality
updated: 2026-12-28
---
# Production readiness gates and noise budgets

Record pass, fail or pending with evidence for the exact commit and workspace. Passing CI leaves the production decision open.

| Gate | What the reviewer must be able to verify |
|---|---|
| Purpose and ownership | Owner, severity rationale, response urgency, triage notes, and whether Content hub already covers it |
| Data readiness | `meta.yml` requirements hold; a known event is present; watchlists are current |
| KQL and schedule | Ingestion lag and runtime measured; adjacent runs show no gaps or duplicates; threshold boundaries and null identifiers tested |
| Entity mapping | Entities populated in a real sandbox alert, not only projected |
| Events and incidents | Grouping exercised with two related events and one unrelated |
| Detection evidence | Required positives fire and negatives stay quiet; a known event traced to its alert |
| Recovery | Rollback revision recorded; canary ran at Informational severity |

## Proposed noise budgets

Defaults for discussion; the owner and SOC set the final figure per workspace before replay.

- **Alert quality:** at most 5% false alerts, FP / (TP + FP), among classified alerts.
- **Event-level false positives:** at most 1%, FP / (FP + TN), where labelled negatives exist.
- **Sample:** 30 representative days and at least 30 classified alerts. Report unknowns.
- **Rare events:** record insufficient sample or a time-limited risk acceptance. Zero alerts does not show fidelity.
- **Disposition:** block promotion on a failed fixture, missing telemetry, an exceeded budget or an unexplained missed positive.

## Tuning discipline

Baseline the current revision first, check telemetry health before blaming the query, change the narrowest layer (predicate, schedule, grouping, entity or automation), then compare old and new on the same data and account for every lost match.
