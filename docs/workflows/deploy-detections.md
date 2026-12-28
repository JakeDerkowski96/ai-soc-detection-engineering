---
title: "Workflow: deploy-detections and drift-detect"
description: "When the deployment and drift workflows run and what they do."
type: reference
status: draft
owner: human
tags:
  - workflows
updated: 2026-12-28
---
# Workflow: deploy-detections and drift-detect

| Workflow | Trigger | Does |
|---|---|---|
| `deploy-detections` | Push to `main` touching `detections/` or `src/sentinel_dac/`; by hand | Inventory and plan, then apply after `sentinel-deploy` approval |
| `drift-detect` | Daily 06:17 UTC; by hand | Reports portal edits to deployed rules |

Both succeed with a "not configured" summary until `SENTINEL_TARGETS` exists. Setup and permissions: [[detection-deployment]].
