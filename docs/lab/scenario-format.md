---
title: "Scenario format"
description: "Field-by-field guide to authoring a scenario file, with authorship and expectation rules."
type: reference
status: draft
owner: human
tags:
  - lab
  - reference
updated: 2026-12-07
---
# Scenario format

The contract is `schemas/scenario.schema.json`. An annotated example is in `examples/scenario.annotated.yaml`; a template is in [[templates/README|templates]].

## Authorship

| `kind` | `authored_by` | Location | Who edits |
|---|---|---|---|
| `golden` | `human` | `lab/scenarios/golden/` | Humans only. The anchor against shared blind spots. |
| `generated` | `dv-agent` | `lab/scenarios/generated/` | DV agent. The TD agent never authors scenarios. |

## Top level

| Field | Notes |
|---|---|
| `scenario_id` | `SCN-` plus uppercase letters, digits, hyphens |
| `target_detections` | Every ID listed needs an expectation |
| `seed` | Makes jitter deterministic |
| `ingestion_wait` | Timeout and poll interval; defaults 600s and 30s |

## Steps

Each step emits `count` events into one logical table.

| Field | Notes |
|---|---|
| `role` | `baseline`, `attack`, `noise`, `evasion` |
| `table` | Logical name; the catalog maps it to the sandbox table |
| `start_offset_seconds` | Zero or negative, relative to run time |
| `interval_seconds`, `jitter_seconds` | Spacing and seeded non-negative jitter |
| `fields` | Column values. `{i}` is the event index, `{run_id}` the run ID. A list cycles by index. |

Authors cannot set `TimeGenerated` or the `Lab*` columns, and columns must exist in the sandbox table. The generator rejects violations with the step name.

## Expectations

| Field | Notes |
|---|---|
| `expect` | `fire` or `no_fire` |
| `min_results` | For `fire`; default 1 |
| `max_results` | For `no_fire`; default 0 |
| `expected_values` | Column to value that must appear in at least one result row |
| `rationale` | Why this outcome is correct. Required in practice: it is how reviewers audit the scenario. |

## Good scenarios

- Test one idea, name it in the title, and say in `rationale` why the outcome is right.
- Include baseline events so the detection is exercised against noise.
- Pair every positive with a benign lookalike and the boundary cases around each threshold.
