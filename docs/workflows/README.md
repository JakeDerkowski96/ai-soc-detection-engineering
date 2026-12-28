---
title: "GitHub Actions workflows"
description: "What each of the six workflows does, when it runs, what it needs, and how they fit together on a pull request."
type: reference
status: draft
owner: human
tags:
  - workflows
  - ci
updated: 2026-12-28
---
# GitHub Actions workflows

Six workflows live in `.github/workflows/`. Each has its own note in this folder, written from the workflow file itself. If the two disagree, the YAML wins; fix the note.

| Workflow | Runs when | Does what | Touches Azure? | Gate |
|---|---|---|---|---|
| [[workflows/validate\|validate]] | Every PR to `main`, and every push to `main` | Lint, types, security scan, tests, schema checks, docs index check, site build, Bicep lint, secret scan | No | Required check |
| [[workflows/deploy-detections\|deploy-detections, drift-detect]] | Push to `main`, daily, or by hand | Plans, deploys after approval, reports drift |
| [[workflows/lab-validation\|lab-validation]] | PR touching `detections/`, `lab/scenarios/`, `lab/tables/`, `src/`; or by hand | Runs every scenario for the changed detections against the **sandbox** workspace; fails unless the verdict is `pass` | Yes (OIDC) | Required for detection changes |
| [[workflows/infra-whatif\|infra-whatif]] | PR touching `infra/` or `lab/tables/` | Shows what the Bicep would change in the sandbox | Yes (OIDC, read) | Advisory; a human reads it |
| [[workflows/infra-deploy\|infra-deploy]] | By hand only | Plans, waits for approval, then deploys the sandbox Bicep | Yes (OIDC, write) | Approval environment |
| [[workflows/pages\|pages]] | Push to `main` touching dashboard inputs; every 6 hours; by hand | Syncs the Jira tuning queue, builds the dashboard, deploys it to GitHub Pages | No | None |
| [[workflows/release\|release]] | A `v*` tag is pushed | Checks the tag matches `pyproject.toml`, builds the package, creates a GitHub release | No | None |

## How a pull request moves through them

```mermaid
flowchart TD
    PR[PR opened to main] --> V[validate]
    PR -->|detections, scenarios, tables, src| L[lab-validation]
    PR -->|infra, tables| W[infra-whatif]
    L -.->|sandbox approval| E1{{lab-sandbox environment}}
    W -.-> E1
    V --> M[Merge to main]
    L --> M
    M --> V2[validate on push]
    M -->|dashboard inputs| P[pages]
    M -.->|you decide| D[infra-deploy, manual]
    D -.->|approval| E2{{lab-sandbox-deploy environment}}
    M -.->|you tag| R[release]
```

- `validate` is the only workflow that runs on every PR. The others are path-filtered, so a docs-only PR runs `validate` alone.
- A scenario or runner change re-validates **every** detection, not just changed ones, because a changed test can change any detection's verdict.
- Nothing here deploys detections to Sentinel. Detection deployment is a separate, human-approved step ([[lifecycle/04-deployment]]).

## Identities and environments

No workflow stores an Azure client secret. Azure access is OIDC federation through `azure/login`, and the values live as **environment secrets** (masked in logs, never committed).

| Environment | Used by | Intended identity and rights | Protection |
|---|---|---|---|
| `lab-sandbox` | `lab-validation`, `infra-whatif`, `infra-deploy` (plan job) | See the warning below | Required reviewers (per the workflow comments) |
| `lab-sandbox-deploy` | `infra-deploy` (apply job) | Contributor on the sandbox resource group, plus User Access Administrator when `LAB_INGEST_PRINCIPAL_ID` is set | Required reviewers: the approval gate |
| `github-pages` | `pages` (deploy job) | None (GitHub-managed) | n/a |

Secrets the Azure-facing workflows read: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `LAB_RESOURCE_GROUP`, `LAB_INGEST_PRINCIPAL_ID`, `LAB_SANDBOX_WORKSPACE_IDS`, `LAB_WORKSPACE_ID`, `LAB_DCE_ENDPOINT`, `LAB_DCR_IMMUTABLE_ID`. Meanings: [[configuration]].

## Status checks to require in branch protection

Require these exact job names from `validate`:

- `python (lint, types, security, tests)`
- `content (schemas, site build)`
- `iac (bicep lint, checkov)`
- `secret scan (gitleaks)`

Do **not** require `lab-validation` or `infra-whatif` as status checks directly. They are path-filtered, and a required check that never runs leaves a PR stuck on "expected". Gate detection changes by review (see [[governance/approval-gates]]) or add an always-running aggregator job first.

## Known gaps

Found while writing these notes. Each is also called out in the note for the workflow it affects.

| # | Gap | Where | Impact |
|---|---|---|---|
| 1 | One variable set, two jobs' needs. `lab-validation` and `infra-whatif` both read `AZURE_CLIENT_ID` from `lab-sandbox`, but the lab identity is meant to hold only Monitoring Metrics Publisher and Log Analytics Reader | [[workflows/infra-whatif]] | Either what-if fails, or the lab identity gets wider than documented. Use a separate environment or identity for what-if |
| 2 | `git diff --name-only` includes deleted files, so a PR that deletes a detection sends a missing path to the runner | [[workflows/lab-validation]] | Deleting a detection fails the gate. Fix: add `--diff-filter=d` |
| 3 | `.github/CODEOWNERS` still says `@OWNER` | `CODEOWNERS` | "Require code owner review" will block merges or silently require no one. Replace with your handle |
| 4 | `JIRA_ALIAS_SALT` is read by `pages` but is in no header comment, `.env.example` or [[configuration]] | [[workflows/pages]] | Tenant aliases are unsalted if it is unset, so they are guessable |
| 5 | `infra-deploy` shows reviewers change counts only, not the changes | [[workflows/infra-deploy]] | Approval is given with less information than the gate implies |
| 6 | `release` does not require `validate` to have passed on the tagged commit | [[workflows/release]] | A tag on a red commit still publishes |
| 7 | Actions are referenced by tag, not commit SHA (`TODO(pin)` in every file) | All | Known; tracked in [[operations]] |
| 8 | A scheduled workflow on a public repo is disabled after 60 days without repo activity | [[workflows/pages]] | The 6-hourly dashboard refresh can stop silently |

## Related

[[deployment]] (wiring GitHub), [[operations]] (pinning, drift), [[lab/environment-iac]], [[lifecycle/03-validation-and-testing]], [[troubleshooting]].
