---
title: "02 Development"
description: "Author the detection file to standard: logic, parameters, entities, metadata."
type: lifecycle-stage
status: draft
owner: human
tags:
  - lifecycle
updated: 2026-12-28
---
# 02 Development

**Owner:** TD agent

## Purpose

Turn the payload's suggested query into a production detection that is parameterised, tagged, and reviewable.

## Inputs

- Readiness decision from stage 01
- [[standards/kql-standards]]
- [[standards/naming-and-metadata]]

## Steps

1. Create `detections/<type>/DET-NNNN-<slug>/` with `rule.yml`, `query.kql` and `meta.yml`.
2. Write the KQL with tunables as `let` parameters at the top and declare them under `parameters`.
3. Project the entity columns and fill `entity_mappings`.
4. Set severity, tactics, techniques, schedule, and trigger with a one-line rationale each.
5. Run `sentinel-lab validate --kind detection` and the KQL checklist.
6. File the validation request (intent, expected behaviours, limitations, evasion worries; no test data).

## Exit criteria

- Schema-valid detection file
- KQL standards checklist passes
- Validation request filed

## Multitenant considerations

State requirements in `meta.yml` and tune with overrides ([[multitenancy/content-tiers]]); never fork a rule to tune it.

## Automation hooks

Pre-commit hook running schema validation; CI `validate` workflow.
