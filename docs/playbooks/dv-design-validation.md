---
title: "DV: design validation"
description: "Procedure for designing scenarios independently of the detection."
type: playbook
status: draft
owner: human
tags:
  - playbook
updated: 2026-12-07
---
# DV: design validation

**Agent:** DV

## Steps

1. Validate the request; reject test data.
2. Phase 1: from intent and ATT&CK, design positive, benign lookalike, evasion, and absence cases without reading the query.
3. Phase 2: read the query; add boundary, window-edge, and entity cases.
4. Confirm every table exists in `lab/tables/`; if not, propose it and stop.
5. Write scenarios to `lab/scenarios/generated/` with rationales; validate against the schema.
6. At elevated assurance, mark one scenario as holdout.

## Done when

Scenarios validate and meet the assurance floor.
