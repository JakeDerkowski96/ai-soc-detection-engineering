---
title: "03 Validation and testing"
description: "Independent validation of a detection in the lab: assurance levels, evidence rules, regression, and the verdict."
type: lifecycle-stage
status: draft
owner: human
tags:
  - lifecycle
  - validation
updated: 2026-12-07
---
# 03 Validation and testing

**Owner:** DV agent. This stage replaces the separate "validation", "testing" and "quality assurance" sections in the original plan; the QA *checklist* lives in [[standards/quality-assurance]].

## Purpose

Produce independent evidence that a detection fires on what it claims and stays quiet on what it should not, before any tenant sees it.

## Inputs

- Detection file and the TD agent's validation request
- Golden scenarios (human) and any existing generated scenarios for this detection
- A working sandbox ([[lab/architecture]])

## Steps

1. Validate the request against the schema; reject it if it contains test data.
2. **Phase 1 design:** scenarios from intent and ATT&CK knowledge, blind to the query.
3. **Phase 2 design:** read the query; add boundary, window-edge, and entity cases.
4. Dry-run (`validate-detection --dry-run`), then run against the sandbox.
5. Interpret failures with the root-cause taxonomy ([[agents/dv-agent#Interpreting results]]).
6. Issue the report and verdict; TD revises or a human reviews a pass.
7. On every resubmission re-run **all** scenarios (regression).

## Two speeds

| Speed | What runs | When |
|---|---|---|
| Fast loop | The detection KQL against injected data (implemented) | Every iteration |
| Gate | The deployed scheduled rule end to end: alert, incident, entity mapping (planned) | Before approval |

## Assurance levels

| Level | Floor (positive / negative / golden) | Extras |
|---|---|---|
| `standard` | 1 / 1 / 1 | None |
| `elevated` | 2 / 2 / 1 | One holdout scenario withheld until merge. Use for high severity or broad tier. |

## Verdicts

| Verdict | Meaning |
|---|---|
| `pass` | All expectations met and the floor satisfied |
| `fail` | At least one expectation failed |
| `inconclusive` | Lab error, ingestion timeout, or evidence below the floor. Not evidence about the detection. |

## Exit criteria

- Latest report is `pass` at the required assurance for the exact detection version and git ref.
- No unresolved contested verdict.

## Multitenant considerations

Validate each *distinct override value in use*, not only the default, because a different threshold is different behaviour. Class-specific behaviours (shared NAT, noisy service accounts) get their own benign-lookalike scenarios.

## Automation hooks

`lab-validation` workflow runs on PRs touching detections, scenarios, tables, or the runner and fails the PR unless the verdict is `pass`.
