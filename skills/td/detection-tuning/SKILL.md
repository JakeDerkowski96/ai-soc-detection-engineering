---
name: detection-tuning
description: Resolve a Jira tuning item by choosing scope and changing parameters, watchlists, or logic, then requesting regression validation. TD agent only.
---

# Detection tuning (TD)

Playbook: `docs/playbooks/td-tune-detection.md`.

1. Collect evidence: counts, tenants, entities, closure reasons.
2. Choose scope with the decision table (see tenancy-awareness).
3. Change the narrowest thing that fixes it; bump the version if logic or defaults change.
4. Validation request with `regression: true`.
5. **Anti-overfitting:** never change logic only to satisfy a specific scenario; state the general rationale.
6. PR references the Jira key.
