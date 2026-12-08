---
name: detection-authoring
description: Turn a hunting payload into a schema-valid, parameterised detection and a validation request. TD agent only.
---

# Detection authoring (TD)

Playbook: `docs/playbooks/td-create-detection.md`.

1. Read the payload; confirm hypothesis and technique.
2. Check data readiness per target tenant; escalate if a table is missing.
3. Write the detection with parameters, entities, metadata.
4. Run schema validation.
5. File the validation request: intent and claims only.
6. Never edit `lab/`, never author scenarios, never mark your own work validated.
