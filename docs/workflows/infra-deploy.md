---
title: "infra-deploy workflow"
description: "Manually triggered sandbox deployment: a plan job, then an apply job that waits behind a required-reviewer environment."
type: reference
status: draft
owner: human
tags:
  - workflows
  - infra
updated: 2026-12-09
---
# `infra-deploy`

File: `.github/workflows/infra-deploy.yml`. The only workflow that changes Azure. Manual trigger only.

## Purpose

Apply the sandbox Bicep (workspace, Sentinel onboarding, custom tables, ingestion rule) after a human has reviewed the plan.

## Triggers

| Event | Filter |
|---|---|
| `workflow_dispatch` | None. No inputs |

Dispatch takes whichever branch you choose in the Actions UI. See the warning about restricting that.

## Permissions

| Scope | Value | Why |
|---|---|---|
| `GITHUB_TOKEN` | `contents: read`, `id-token: write` | Checkout; OIDC token |
| Azure identity (plan job) | Whatever `lab-sandbox` holds | What-if only |
| Azure identity (apply job) | Whatever `lab-sandbox-deploy` holds: **Contributor** on the sandbox resource group, plus **User Access Administrator** (or RBAC Administrator) when `LAB_INGEST_PRINCIPAL_ID` is set | Create resources; assign the ingestion role |

Because each job names its own environment, each can use a **different** `AZURE_CLIENT_ID`. Use that: keep the write-capable identity only in `lab-sandbox-deploy`.

## Concurrency

Group `infra-deploy`, `cancel-in-progress: false`. Deployments queue; they are never cancelled midway.

## Jobs

### `plan` (15 min, environment `lab-sandbox`)

`azure/login`, then `az deployment group what-if` against `infra/parameters/sandbox.bicepparam` with `--result-format ResourceIdOnly`. Writes only the change counts to the run summary (`## Plan: Create: 2, Modify: 1`).

### `apply` (30 min, environment `lab-sandbox-deploy`, needs `plan`)

The environment's **required reviewers are the approval gate**: the job does not start until a reviewer approves. Then `azure/login` and `az deployment group create` with the same parameter file, `--output none`.

Deployment outputs (workspace ID, endpoints) are deliberately **not printed**: on a public repo the run log is public and those values fingerprint the environment. Read them yourself:

```bash
az deployment group show --resource-group "$RG" --name <deployment> --query properties.outputs
```

Then store them as environment variables on `lab-sandbox` ([[deployment]]).

## Required setup

- Environment `lab-sandbox-deploy` with **required reviewers**, ideally with self-approval disabled.
- Variables on each environment: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `LAB_RESOURCE_GROUP`, `LAB_INGEST_PRINCIPAL_ID`.
- Federated credentials on the Entra app for each environment's subject (`repo:<owner>/<repo>:environment:<name>`).

## When it fails

| Symptom | Likely cause | Fix |
|---|---|---|
| `apply` never starts | Approval pending, or reviewers not configured | Approve, or configure the environment. If no reviewers are set the job runs unattended |
| `AuthorizationFailed` creating role assignments | The identity lacks User Access Administrator | Grant it, or leave `LAB_INGEST_PRINCIPAL_ID` empty and assign the role by hand |
| Deployment conflict | Another deployment in flight | Wait; the concurrency group queues runs |
| Table schema rejected | A `lab/tables/*.json` change that Azure will not apply in place | Read the error; some column changes need a new table |

Re-run from the Actions tab. A failed apply can be re-run; Bicep deployments are incremental.

## Warnings

- **The reviewer approves on counts only.** The plan summary shows how many resources change, not which. On a public repo this is deliberate, but it means the approval gate is weaker than it looks. Before approving, read the what-if in [[workflows/infra-whatif]] on the PR (private repos) or run it locally.
- **Any branch can be dispatched.** Restrict the `lab-sandbox-deploy` environment to deploy from `main` only (Settings > Environments > Deployment branches), so unreviewed code cannot reach the apply job.
- **Unset reviewers fail open.** GitHub runs a job straight through an environment with no required reviewers. Check the setting after creating the environment.

Related: [[workflows/README|Workflows overview]], [[workflows/infra-whatif]], [[lab/environment-iac]], [[deployment]].
