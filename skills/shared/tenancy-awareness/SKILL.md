---
name: tenancy-awareness
description: Choose targeting requirements and tuning scope across overlapping Sentinel tenants. Use when deciding where a detection or a tuning change belongs.
---

# Tenancy awareness

Docs: `docs/multitenancy/`.

| Evidence | Action |
|---|---|
| One tenant, tenant-specific behaviour | `meta.yml` override for that alias, with a reason |
| Shared trait across tenants | Same override per alias; `requires.workspace_tags` if only a class should run it |
| 3+ tenants or logic flaw | Global change, version bump |
| False negative | Logic fix plus a new scenario |

Tune by parameters and watchlists, never by forking a rule. Declare prerequisites in `meta.yml`; `sentinel-dac plan` decides where a rule can run. Refer to tenants by alias only.
