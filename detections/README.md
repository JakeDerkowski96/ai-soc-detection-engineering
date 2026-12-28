# detections/

Detections as code, organised by **rule type**. Where a rule deploys is not
encoded in its path; its `meta.yml` states what a workspace needs.

```text
detections/<type>/DET-NNNN-<slug>/
  rule.yml    severity, schedule, entities, parameters  (schemas/detection.schema.json)
  query.kql   the KQL
  meta.yml    prerequisites and targeting               (schemas/meta.schema.json)
```

| Type folder | Deployed by `sentinel-dac` |
|---|---|
| `scheduled/` | yes |
| `nrt/` | yes |
| `hunting/` | not yet |
| `defender/` | not yet |

Check with `sentinel-dac check`. See [detection deployment](../docs/detection-deployment.md).
