---
title: "Quality assurance checklist"
description: "The checklist a reviewer (or agent) applies to every detection change."
type: checklist
status: draft
owner: human
tags:
  - standards
  - qa
updated: 2026-12-28
---
# Quality assurance checklist

This is the QA *standard*; the QA *evidence* is produced in [[lifecycle/03-validation-and-testing]].

| # | Check | Evidence |
|---|---|---|
| 1 | Detection file is schema-valid and in the correct tier folder | CI `validate` |
| 2 | Intent is one sentence and matches the logic | Description |
| 3 | Techniques and tactics are correct and specific | [[standards/naming-and-metadata]] |
| 4 | KQL meets [[standards/kql-standards]] | Checklist in the PR |
| 5 | Thresholds are parameters with documented defaults | `parameters` block |
| 6 | Entity mappings exist and are verified | Validation report entity cases |
| 7 | `meta.yml` requirements match the query and hold in target workspaces | `sentinel-dac plan`, [[standards/production-readiness]] |
| 8 | Validation report is `pass` at the required assurance for this exact version | Report link |
| 9 | Benign lookalike and boundary cases are covered | Report coverage |
| 10 | Expected false-positive sources are stated, with a tuning path | PR description |
| 11 | Severity has a rationale | PR description |
| 12 | Response guidance exists in the alert description | Detection description |
| 13 | No secrets or real identifiers | gitleaks and review |

A failing check blocks merge. A waived check needs a written reason in the PR and a human's approval.
