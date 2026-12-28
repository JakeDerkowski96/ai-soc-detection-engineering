---
name: detection-metadata
description: Fill detection file fields correctly: IDs, names, severity, tactics, techniques, status, type. Use when creating or reviewing a detection YAML.
---

# Detection metadata

Contract: `schemas/detection.schema.json`. Rules: `docs/standards/naming-and-metadata.md`.

- `id` is `DET-NNNN`, sequential, never reused; folder is `detections/<type>/DET-NNNN-<slug>/` holding `rule.yml`, `query.kql`, `meta.yml`.
- `status` moves `draft`, `validating`, `approved`, `deployed`, `retired`; only a human merge sets `approved`.
- Give a one-line rationale for severity in the PR.
- Validate: `sentinel-lab validate --kind detection detections/`.
