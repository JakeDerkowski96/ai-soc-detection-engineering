---
title: "Multitenancy"
description: "How the detection program handles many Sentinel tenants: model, content tiers, applicability, data boundaries."
type: folder-index
status: draft
owner: human
tags:
  - multitenancy
  - index
updated: 2026-12-07
---
# Multitenancy

The estate is multitenant Microsoft Sentinel with **overlapping tenants** (shared traits, shared threats). Detections are mostly shared, with some specific to one or more tenants.

| Note | Read it for |
|---|---|
| [[multitenancy/tenancy-model]] | The structural decision: workspaces, access, cross-tenant limits |
| [[multitenancy/content-tiers]] | Global, tenant-class, and tenant-specific content, and how tuning works across them |
| [[multitenancy/applicability-matrix]] | Which detections can run where, given each tenant's data |
| [[multitenancy/data-boundaries]] | What the shared agents may read and write across tenants |

Because tenants overlap, one TD agent and one DV agent serve all of them and learn across tenants ([[decisions/0004-shared-agents-across-tenants]]).
