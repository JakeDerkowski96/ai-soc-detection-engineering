---
title: "04 Deployment"
description: "Roll an approved detection out to tenants in rings, with per-tenant applicability and rollback."
type: lifecycle-stage
status: scaffold
owner: human
tags:
  - lifecycle
updated: 2026-12-28
---
# 04 Deployment

**Owner:** Human-approved pipeline (TD prepares)

## Purpose

Get a validated detection into production tenants safely: canary first, skip tenants that lack the data, and be able to undo it.

## Inputs

- Merged detection at `approved` status
- [[multitenancy/applicability-matrix]]
- [[multitenancy/tenancy-model]] (decision pending)

## Steps

1. Run `sentinel-dac plan`, which resolves targets from `meta.yml` and live inventory ([[detection-deployment]]).
2. Deploy to the canary tenant; watch rule health and alert volume for the agreed soak period.
3. Promote to the pilot ring, then general release.
4. Record each deployment (tenant alias, version, time) so what runs where is auditable.
5. Set status `deployed` only when the last ring completes; otherwise keep `approved`.
6. Rollback: disable or revert the rule version in the affected ring, then open a tuning item.

## Exit criteria

- Detection live in all applicable tenants at one version
- Deployment record complete

## Multitenant considerations

Rings, soak periods, and the deployment mechanism depend on the tenancy-model decision. Workspaces that miss a requirement are skipped automatically. Rings and soak periods are not automated yet.

## Automation hooks

Pipeline step per ring; what-if (or equivalent) output in the run summary before apply; scheduled drift check comparing deployed rules to the repo.
