# detections/

Detections as code: one YAML file per analytics rule, validated against `schemas/detection.schema.json`. Owned by the TD agent; every change needs a passing DV report and a human approval.

| Folder | Tier | Applies to |
|---|---|---|
| `global/` | global | Every tenant that has the required data |
| `tenant-class/` | tenant-class | Tenants sharing a trait |
| `tenant-specific/` | tenant-specific | One or a few named tenants |

File name: `DET-NNNN-<kebab-slug>.yaml`; the folder must match `tenancy.tier`. Rules: `docs/standards/detection-as-code.md`, `docs/multitenancy/content-tiers.md`. Validate with `sentinel-lab validate --kind detection detections/`.
