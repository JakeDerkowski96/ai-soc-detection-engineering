---
title: "Sandbox environment (IaC)"
description: "How the sandbox is defined in Bicep, what it creates, and how to deploy it safely."
type: runbook
status: draft
owner: human
tags:
  - lab
  - iac
updated: 2026-12-07
---
# Sandbox environment (IaC)

## What gets created

Per simulated tenant alias (default `a` and `b`):

| Resource | Name pattern | Purpose |
|---|---|---|
| Log Analytics workspace | `log-detlab-<alias>-sandbox` | Holds synthetic data; local auth disabled |
| Sentinel onboarding | on the workspace | Lets analytics rules run for end-to-end tests |
| Data collection endpoint | `dce-detlab-<alias>-sandbox` | Logs Ingestion API entry point |
| Custom tables | `SigninLogs_CL`, `AuditLogs_CL` | Sandbox stand-ins loaded from `lab/tables/*.json` |
| Data collection rule | `dcr-detlab-<alias>-sandbox` | Routes each stream to its table, no transformation |
| Role assignments (optional) | on the DCR and workspace | Monitoring Metrics Publisher and Log Analytics Reader for the lab principal |

Two aliases exist so the lab can exercise cross-workspace behaviour and tenant-specific content later. Region is a single value for all resources: the DCE, DCR, and workspace must share a region.

## Deploy

1. Create a dedicated sandbox subscription or resource group (never production).
2. Set `LAB_INGEST_PRINCIPAL_ID` to the object ID of the principal that will run the lab (the OIDC app in Actions). Leave empty to skip role assignments.
3. Run `az deployment group what-if` and read it. Then `az deployment group create`. Or use the `infra-whatif` and `infra-deploy` workflows (apply sits behind an approval environment).
4. Read the outputs with `az deployment group show` (workspace ID, ingestion endpoint, DCR immutable ID) and set them as the `LAB_*` environment variables. Do not commit them.

## Required permissions

See `infra/README.md` for the full table. In short: Contributor on the sandbox resource group, plus User Access Administrator on it only when assigning roles.

## Adding a table

1. Add `lab/tables/<Name>_CL.json` (logical name, sandbox name, columns).
2. Append it to `tableDefs` in `infra/modules/ingestion.bicep`.
3. Redeploy. The generator and the deployed schema now agree because they read the same file.
