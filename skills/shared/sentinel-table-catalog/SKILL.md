---
name: sentinel-table-catalog
description: Look up which Sentinel tables the lab can simulate and their key columns. Use before designing a detection or scenario that depends on a table.
---

# Sentinel table catalog

The lab's sandbox tables are defined in `lab/tables/*.json` (logical name, sandbox name, columns). That folder is the single source of truth: Bicep and the generator both read it.

- Check the catalog before writing a scenario. If a table is missing, do not substitute another; propose a new catalog file (DV) or request it (TD) and stop.
- Reserved sandbox columns: `LabRunId`, `LabScenarioId`, `LabStepId`, `LabRole`, `TimeGenerated`. Authors cannot set them.
- Whether a workspace has a table is checked by `sentinel-dac plan` (see `docs/detection-deployment.md`).
