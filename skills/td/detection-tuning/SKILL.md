---
name: detection-tuning
description: Resolve a Jira tuning item by choosing scope and changing parameters, watchlists, or logic, then requesting regression validation. TD agent only.
---

# Detection tuning (TD)

Playbook: `docs/playbooks/td-tune-detection.md`.

1. Collect evidence: counts, tenants, entities, closure reasons.
2. Choose scope with the decision table (see tenancy-awareness).
3. Change the narrowest thing that fixes it; bump the version if logic or defaults change.
4. State explicitly which class of activity the change stops detecting. Tuning changes how loudly a rule fires, not what it is meant to detect.
5. Never change `id`; do not change entity mappings to reduce noise.
6. Validation request with `regression: true`.
7. **Anti-overfitting:** never change logic only to satisfy a specific scenario; state the general rationale.
8. PR references the Jira key.
