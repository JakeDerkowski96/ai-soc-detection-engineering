---
title: "Validation request (template)"
description: "Fields of the TD to DV validation request; the YAML contract is in schemas/."
type: template
status: draft
owner: human
tags:
  - template
updated: 2026-12-07
---
# Validation request (template)

Contract: `schemas/validation-request.schema.json`. Example: `examples/validation-request.example.yaml`.

- **detection_id / git_ref:** quote `git_ref`.
- **intent:** one sentence.
- **expected_behaviours:** what should fire.
- **known_limitations:** what it will not catch.
- **evasion_considerations:** ways an attacker could slip past.
- **assurance:** `standard` or `elevated`.
- **iteration:** 1 to 3; **regression:** true for tuning.

Do **not** include test data. The schema has no field for it.
