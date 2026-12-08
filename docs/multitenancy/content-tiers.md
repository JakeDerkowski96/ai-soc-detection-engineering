---
title: "Content tiers"
description: "Global, tenant-class, and tenant-specific detections; precedence; and tuning through overrides instead of forks."
type: standard
status: draft
owner: human
tags:
  - multitenancy
  - standard
updated: 2026-12-07
---
# Content tiers

## Tiers

| Tier | Applies to | Example | Where it lives |
|---|---|---|---|
| `global` | Every tenant that has the required data | Password spray then success | `detections/global/` |
| `tenant-class` | Tenants sharing a trait (compliance regime, licensing, workload) | Detection relying on a licensed feature | `detections/tenant-class/` |
| `tenant-specific` | One or a few named tenants | Detection of a tenant's bespoke application | `detections/tenant-specific/` |

The tier is declared in the detection's `tenancy` block and must match the folder.

## Precedence

When more than one definition could apply to a tenant: tenant-specific over tenant-class over global. A tenant-specific rule *replaces* the broader rule for that tenant only if it declares `replaces: <DET-ID>`; otherwise both run.

## Tuning without forking

A rule is tuned by changing **parameters** (thresholds, windows) and **watchlists** (allowlists, scope lists), never by copying the rule per tenant.

| Need | Mechanism |
|---|---|
| Different threshold for one tenant | Tenant override of the parameter |
| Same for a class | Tenant-class override |
| Exclude known benign entities | Per-tenant watchlist referenced by the query |
| Genuinely different logic | A new tenant-specific detection, with a stated reason |

Overrides are data with the same review and validation as code. The DV agent validates each distinct override value that is in use, because a threshold change is a behaviour change.

## Cross-tenant learning

Because tenants overlap, the TD agent compares false-positive patterns across tenants before choosing a scope ([[agents/td-agent#Decision table: tuning scope|decision table]]). Three or more tenants showing the same pattern is a signal for a global change.
