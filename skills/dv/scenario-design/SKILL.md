---
name: scenario-design
description: Design independent validation scenarios from intent before reading the detection query. DV agent only.
---

# Scenario design (DV)

Playbook: `docs/playbooks/dv-design-validation.md`. Format: `docs/lab/scenario-format.md`.

**Phase 1 (blind to the query):** positive, benign lookalike, evasion, absence cases from intent and ATT&CK.
**Phase 2 (white-box):** threshold minus one and at threshold, window edges, entity checks.

Always include baseline noise. Give every expectation a `rationale`. Use only reserved example values (contoso.test, documentation IPs). Elevated assurance: keep one holdout back.
Write to `lab/scenarios/generated/`; never to `golden/`.
