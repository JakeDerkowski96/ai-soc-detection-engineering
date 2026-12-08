---
title: "01 Intake and data readiness"
description: "Decide whether a detection is feasible per tenant before any KQL is written."
type: lifecycle-stage
status: draft
owner: human
tags:
  - lifecycle
updated: 2026-12-07
---
# 01 Intake and data readiness

**Owner:** TD agent, with DV consulted on lab representability

## Purpose

Most detections fail for lack of data, not bad KQL. This stage confirms the threat is worth detecting and that the required data exists, is parsed, and is retained in every target tenant.

## Inputs

- Hunting payload or Jira ticket
- [[multitenancy/applicability-matrix]]
- Threat intelligence or purple-team finding

## Steps

1. Confirm the technique mapping and the threat scenario in one sentence.
2. List `required_tables` and check each against the applicability matrix for every target tenant.
3. Check retention covers any baseline window, and that the needed columns are populated and parsed.
4. Estimate alert volume from existing data where possible; note the cost of high-volume tables.
5. Check the lab can represent the behaviour (table in `lab/tables/`); if not, request it.
6. Record a go, no-go, or partial-go decision per tenant in the validation request.

## Exit criteria

- Every required table is `yes` for each target tenant, or the exclusions are written down
- Lab representability confirmed or a catalog request filed

## Multitenant considerations

Readiness is per tenant. A `partial-go` is normal: the detection deploys only where data exists.

## Automation hooks

Scheduled per-tenant table inventory feeding the applicability matrix; a script that checks a detection's `required_tables` against the matrix.
