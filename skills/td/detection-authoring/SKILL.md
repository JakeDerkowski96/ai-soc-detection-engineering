---
name: detection-authoring
description: Turn a hunting payload into a schema-valid, parameterised detection and a validation request. TD agent only.
---

# Detection authoring (TD)

Playbook: `docs/playbooks/td-create-detection.md`.

1. Read the payload; confirm hypothesis and technique.
2. Check data readiness per target tenant; escalate if a table is missing.
3. Write `rule.yml`, `query.kql` and `meta.yml` under `detections/<type>/`.
4. Run `sentinel-dac check`.
5. Report the 30-day fire count before going further; if it is absurd, tighten the logic and say what you gave up. If you cannot measure it, say so; never estimate.
6. Confirm every mapped entity column is populated, not only projected.
7. File the validation request: intent and claims only.
8. Never edit `lab/`, never author scenarios, never mark your own work validated.
