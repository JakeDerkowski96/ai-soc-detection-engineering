---
title: "Data boundaries"
description: "What the shared TD and DV agents may read and write across tenants. Replaces per-tenant agent isolation."
type: standard
status: draft
owner: human
tags:
  - multitenancy
  - standard
updated: 2026-12-07
---
# Data boundaries

Tenants overlap, so the agents are **shared**, not isolated per tenant ([[decisions/0004-shared-agents-across-tenants]]). Boundaries now concern *what leaves the repo and what an agent may write*, not which tenant an agent may see.

| Boundary | Rule |
|---|---|
| Identifiers in the repo | No real tenant, workspace, subscription, or user identifiers. Tenants appear as aliases. |
| Tenant tags on outputs | Every detection, override, and report states the tenants it applies to, so scope is explicit and reviewable. |
| Write scope | Agents write only to their own paths ([[agents/shared-kb-and-skills#Path ownership|path ownership]]). |
| Production data | Agents use synthetic data in the lab. Production tuning evidence is summarised (counts, patterns), not copied as raw events. |
| Publication | The dashboard shows tenant aliases, never names ([[decisions/0005-pages-data-sanitization]]). |

> [!warning] Confirm before relying on cross-tenant reads
> If the tenants belong to different customers, check that your data-handling terms allow tuning evidence from one to inform decisions about another. If they are all within one organization, this is not a concern.
