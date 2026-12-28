---
title: "infra-whatif workflow"
description: "Previews what a PR would change in the sandbox infrastructure, so a human reads it before anything is applied."
type: reference
status: draft
owner: human
tags:
  - workflows
  - infra
updated: 2026-12-09
---
# `infra-whatif`

File: `.github/workflows/infra-whatif.yml`. A read-only preview. It never changes Azure.

## Purpose

When a PR changes the sandbox Bicep or the table catalog, show what would be created, modified or deleted, so the reviewer sees the infrastructure effect next to the code change. The apply step is a separate, manual workflow: [[workflows/infra-deploy]].

## Triggers

| Event | Filter |
|---|---|
| `pull_request` to `main` | Paths: `infra/**`, `lab/tables/**` |

`lab/tables/**` is included because the Bicep loads the table definitions from those JSON files ([[lab/environment-iac]]). A newer push to the same ref cancels the run in progress.

## Permissions

| Scope | Value | Why |
|---|---|---|
| `GITHUB_TOKEN` | `contents: read`, `id-token: write` | Checkout; OIDC token |
| Azure identity | Entra app via OIDC federation | No stored credential |
| Azure roles | The workflow comment says **Reader** on the sandbox resource group is sufficient | See the warning below |

## Environment and variables

Environment `lab-sandbox` (same as [[workflows/lab-validation]]). Variables: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `LAB_RESOURCE_GROUP`, `LAB_INGEST_PRINCIPAL_ID`. `LAB_INGEST_PRINCIPAL_ID` is read by `infra/parameters/sandbox.bicepparam` through `readEnvironmentVariable`; it defaults to empty, which skips the role assignments.

## Jobs

### `whatif` (15 min)

1. Checkout, `azure/login`.
2. `az deployment group what-if` against `infra/parameters/sandbox.bicepparam` with `--result-format ResourceIdOnly`, saved to `whatif.json`.
3. Count changes by type (`Create`, `Modify`, `Delete`, and so on) with `jq`.
4. Write the run summary:
   - **Private repo:** the counts plus the full change list.
   - **Public repo:** the counts only, with a note to run the what-if locally for details. A full what-if lists resource names and IDs, which fingerprint the environment. The check reads `github.event.repository.private`.

## Output

The run summary only. Nothing is uploaded or commented on the PR.

## When it fails

| Symptom | Likely cause | Fix |
|---|---|---|
| Waiting | Approval pending on `lab-sandbox` | A reviewer approves |
| `azure/login` fails | Federation subject or variables wrong | [[deployment]] |
| Authorization error on `what-if` | The identity lacks the what-if permission | See the warning |
| Bicep compile error | Template error | `az bicep build --file infra/main.bicep`; `validate` catches this first |
| "No changes" when you expected some | Variables point at a different resource group | Check `LAB_RESOURCE_GROUP` |

Run it locally for full detail:

```bash
az deployment group what-if --resource-group "$RG" --parameters infra/parameters/sandbox.bicepparam
```

## Warnings

- **Possible permission mismatch (verify).** What-if needs the `Microsoft.Resources/deployments/whatIf/action` permission on the scope. I do not believe the built-in Reader role includes it, though I have not tested this. Confirm against current Microsoft Learn before relying on the comment in the workflow.
- **One identity for two jobs.** This workflow and `lab-validation` both read `AZURE_CLIENT_ID` from the `lab-sandbox` environment, but the lab identity is meant to hold only Monitoring Metrics Publisher and Log Analytics Reader ([[workflows/lab-validation]]). Either what-if fails, or that identity gets wider than documented. Give what-if its own environment or its own identity with the narrowest role that works.

Related: [[workflows/README|Workflows overview]], [[workflows/infra-deploy]], [[lab/environment-iac]].
