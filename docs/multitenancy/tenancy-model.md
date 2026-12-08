---
title: "Tenancy model"
description: "The workspace and access model for the multitenant Sentinel estate. Awaiting your decision details."
type: adr-input
status: scaffold
owner: human
tags:
  - multitenancy
  - adr
updated: 2026-12-07
---
# Tenancy model

> [!todo] Needs your input
> This note is the structural decision the rest of multitenancy depends on. Fill the blanks, then record the decision as an ADR from [[templates/adr]].

## Questions to settle

| Question | Options | Consequence |
|---|---|---|
| Workspace layout | One workspace per tenant, or consolidated workspaces | Drives isolation, cost, and whether cross-workspace queries are needed |
| Cross-tenant access | Azure Lighthouse, direct guest access, or a central SOC tenant | Determines RBAC and who can deploy content |
| Content distribution | Per-tenant repository connections, or a central pipeline pushing to each | Drives the deployment ring design in [[lifecycle/04-deployment]] |
| Where incidents are worked | Per tenant, or a unified queue | Affects entity mapping and response handoff |

## Assumptions used in this scaffold

- Each simulated tenant in the lab is one workspace (alias `a`, `b`).
- Detections deploy by a central pipeline; tenant-specific behaviour comes from parameters and watchlists, not forked rules.
- Cross-workspace analytics rules are avoided where a per-workspace rule works, because limits and cost differ.

## To confirm before relying on this note

Limits on cross-workspace queries and on rule counts per workspace change; check current Microsoft documentation before designing around a number.
