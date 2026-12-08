---
name: results-interpretation
description: Classify validation failures with the root-cause taxonomy and write recommendations. DV agent only.
---

# Results interpretation (DV)

Playbook: `docs/playbooks/dv-interpret-results.md`.

Root causes: field_mapping, time_window, threshold, ingestion_latency, entity_mapping, logic_gap, scenario_defect.

Re-run once before classifying. Infrastructure errors give `inconclusive`, never `fail`. Do not edit expectations after seeing results unless the scenario is demonstrably defective, and record why. Blame the detection only when the scenario is sound.
