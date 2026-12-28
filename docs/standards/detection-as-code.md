---
title: "Detection as code"
description: "How detections live in git: layout, schema, CI, versioning, and the no-portal-edits rule."
type: standard
status: draft
owner: human
tags:
  - standards
updated: 2026-12-28
---
# Detection as code

## Principles

- If it is not in the repo, it does not exist. No portal edits; a portal change is invisible and invalidates everything the repo claims.
- Detections are files that validate against `schemas/detection.schema.json`; CI rejects anything else.
- Every change goes through a PR, the `validate` and `lab-validation` workflows, and a human approval.

## Layout

```text
detections/<type>/DET-NNNN-<slug>/     type: scheduled, nrt, hunting, defender
  rule.yml    what the rule is
  query.kql   the KQL
  meta.yml    what a workspace needs, and targeting overrides
```

Where a rule deploys is decided by `meta.yml`, never by its path ([[multitenancy/content-tiers]]).

## Versioning

Semantic versioning per detection: patch for wording and non-behavioural fixes, minor for behaviour-preserving improvements or new parameters with the same defaults, major for changes that alter what fires by default. Any change to the query or a default requires re-validation.

## Status lifecycle

`draft` then `validating` then `approved` then `deployed`, and finally `retired`. Only a human merge moves `validating` to `approved`.

## CI

| Check | Where |
|---|---|
| Schema validation | `sentinel-lab validate --kind detection detections/` in `validate` |
| Lab validation | `lab-validation` workflow, sandbox, verdict must be `pass` |
| KQL syntax | Microsoft's parser over every `.kql` file, in `validate` |
| Declared dependencies | `sentinel-dac check`: `meta.yml` must match what the query reads |
| Secret scan | gitleaks in `validate` |
| Drift detection | Daily `drift-detect` workflow ([[detection-deployment]]) |

## Secrets and identifiers

None in detections. Tenants appear as aliases. Watchlist contents are referenced by name, never inlined with real values.
