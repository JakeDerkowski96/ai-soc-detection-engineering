---
title: "Detection deployment and drift"
description: "Set up and run sentinel-dac: inventory, plan, deploy, drift."
type: guide
status: draft
owner: human
tags:
  - deployment
updated: 2026-12-28
---
# Detection deployment and drift

`sentinel-dac` matches rules to workspaces. It has not yet run against a live workspace; it is unit-tested against fakes.

## Permissions

| Identity | Role | Scope | Used by |
|---|---|---|---|
| `sentinel-read` | Microsoft Sentinel Reader | Each target workspace's resource group | inventory, plan, drift |
| `sentinel-deploy` | Microsoft Sentinel Contributor | Each target workspace's resource group | deploy |

## Setup

1. Create two Entra apps with GitHub OIDC federation, one per environment, and assign the roles above.
2. Create environments `sentinel-read` and `sentinel-deploy`; add required reviewers to `sentinel-deploy`.
3. In each, set the secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` and `SENTINEL_TARGETS` (see `examples/targets.example.yaml`). Same names, different values per environment. While `SENTINEL_TARGETS` contains `REPLACE_ME`, runs report "not configured" and succeed.

The repository is public, so plans and summaries are too. Use aliases that identify nobody.

## Run locally

```bash
az login
sentinel-dac check
sentinel-dac inventory --targets targets.local.yml --out inventory.local.json
sentinel-dac plan --inventory inventory.local.json --out plan.local.json
sentinel-dac deploy --targets targets.local.yml --plan plan.local.json --dry-run
```

`*.local.*` files are gitignored.

## Plan actions

| Action | Meaning | Needs a human |
|---|---|---|
| `deploy` | Every requirement met | No |
| `ineligible` | Auto mode, requirement not met | No |
| `excluded` | Status is not `approved`/`deployed`, or meta.yml keeps it out | No |
| `blocked` | Explicitly targeted, requirement not met | Yes |
| `stale` | Deployed, but no longer qualifies. Not removed | Yes |
| `unavailable` | Workspace could not be read | Yes |

`deploy` refuses a plan if any planned rule changed since it was made.

## Drift

`sentinel-dac drift --inventory inventory.local.json` compares query, severity, name and schedule. Entity mappings are not compared. To take one workspace's portal edit into the repo, add `--absorb <alias>`: the patch version is bumped and status returns to `validating`. It refuses when that workspace has an override on the changed field.

## Limits

- Only `scheduled` and `nrt` rules deploy. Watchlists, functions and tables are checked, not created.
- Incident grouping and custom details are not yet part of `rule.yml`.
- Sub-techniques and NRT rules use a preview API version (`2025-07-01-preview`).
- Freshness comes from the `Usage` table, which lags by hours.
