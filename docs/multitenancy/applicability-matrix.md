---
title: "Applicability matrix"
description: "How each detection declares required tables and how that is checked against each tenant's data. Matrix contents are yours to supply."
type: reference
status: scaffold
owner: human
tags:
  - multitenancy
  - reference
updated: 2026-12-07
---
# Applicability matrix

A detection only works where its data exists. Each detection lists `required_tables`; this matrix records what each tenant actually ingests so the TD agent can tell, before writing a line of KQL, whether a detection is feasible per tenant.

> [!todo] Needs your input
> Fill the matrix with your tenants (use aliases, not real names, in this public-by-default repo) and the tables each one ingests.

## Matrix (template)

| Table | Tenant a | Tenant b | Tenant c | Notes |
|---|---|---|---|---|
| SigninLogs | yes | yes | no | Tenant c has no Entra ID P1 |
| AuditLogs | yes | yes | yes | |
| AADServicePrincipalSignInLogs | partial | yes | no | Needs the connector option enabled |
| (add rows) | | | | |

Values: `yes`, `no`, `partial` (explain), `unknown` (blocks work on detections that need it).

## How it is used

1. TD intake checks every `required_tables` entry against the target tenants. A `no` or `unknown` stops the work and escalates ([[agents/td-agent]]).
2. Deployment ([[lifecycle/04-deployment]]) skips tenants where a required table is `no`.
3. Retention matters too: a detection that baselines over 30 days needs 30 days of retention in every target tenant.

## Keeping it current

The matrix should be generated, not hand-maintained: a scheduled query per tenant that lists tables with recent data, written to a file in this repo by a pipeline. Until that exists, review it at each deployment ring.
