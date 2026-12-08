---
name: tenancy-awareness
description: Choose a content tier and tuning scope across overlapping Sentinel tenants. Use when deciding where a detection or a tuning change belongs.
---

# Tenancy awareness

Docs: `docs/multitenancy/`.

| Evidence | Action |
|---|---|
| One tenant, tenant-specific behaviour | Tenant override |
| Shared trait across tenants | Tenant-class override |
| 3+ tenants or logic flaw | Global change, version bump |
| False negative | Logic fix plus a new scenario |

Tune by parameters and watchlists, never by forking a rule. Check the applicability matrix before assuming a table exists. Refer to tenants by alias only.
