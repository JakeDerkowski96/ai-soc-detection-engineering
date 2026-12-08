---
title: "DV: run validation"
description: "Procedure for executing a validation run safely."
type: playbook
status: draft
owner: human
tags:
  - playbook
updated: 2026-12-07
---
# DV: run validation

**Agent:** DV

## Steps

1. Confirm `LAB_*` variables point at the sandbox allowlist.
2. `sentinel-lab validate-detection <detection> --dry-run`.
3. Run for real; capture the exit code (0 pass, 2 fail, 3 inconclusive, 4 safety).
4. On code 4, stop and escalate; never edit the allowlist.
5. Re-run once on failure to separate flakiness from signal.
6. Store the report under `lab/reports/validation/`.

## Done when

A schema-valid report exists for this run.
