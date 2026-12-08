---
title: "Operations"
description: "Routine operational tasks: pinning actions, rotating, drift checks, queue hygiene."
type: runbook
status: draft
owner: human
tags:
  - runbook
updated: 2026-12-07
---
# Operations

## Pin GitHub Actions

Workflows reference actions by tag with a `TODO(pin)` marker. Pin each to a full commit SHA:

```bash
pip install --user pinact   # or use the pinact release binary
pinact run
```

Dependabot keeps pins current. Do this before relying on the pipeline.

## Routine

| Task | Cadence | How |
|---|---|---|
| Review Dependabot PRs | Weekly | PRs |
| Check dashboard data freshness | Weekly | `pages` workflow runs every 6 hours |
| Purge sandbox data | Automatic | 30-day retention |
| Review stale queue items | Monthly | Dashboard tabs |
| Review applicability matrix | At each ring | [[multitenancy/applicability-matrix]] |

## Adding a table, scenario, or detection

See [[lab/environment-iac#Adding a table]], [[lab/scenario-format]], and [[playbooks/td-create-detection]].
