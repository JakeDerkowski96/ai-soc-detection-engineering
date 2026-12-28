---
title: "TD: create a detection"
description: "Procedure for turning a hunting payload into a validated detection."
type: playbook
status: draft
owner: human
tags:
  - playbook
updated: 2026-12-28
---
# TD: create a detection

**Agent:** TD

## Steps

1. Pick a payload from `queues/new-detections/`; confirm the hypothesis and technique.
2. Check readiness ([[lifecycle/01-intake-and-data-readiness]]); stop and escalate if data is missing.
3. Create the rule folder with parameters, entities and `meta.yml` requirements ([[standards/naming-and-metadata]]).
4. Run `sentinel-dac check`, then report the 30-day fire count. A rule that would flood the queue is fixed before validation.
5. Write the validation request from [[templates/validation-request]]; quote `git_ref`.
6. Commit on `feat/<slug>`, push, and notify DV.
7. Act on the report; at most three cycles.
8. Open the PR with the report link and the QA checklist.

## Done when

The latest report is `pass` and the PR is open.
