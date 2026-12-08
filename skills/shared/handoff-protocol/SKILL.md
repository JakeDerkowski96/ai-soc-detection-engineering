---
name: handoff-protocol
description: The TD and DV handoff contract as a checklist. Use whenever submitting or receiving a validation request or report.
---

# Handoff protocol

Full spec: `docs/agents/interaction-protocol.md`.

**TD sends** a validation request (`schemas/validation-request.schema.json`): intent, expected behaviours, limitations, evasion considerations, assurance, iteration. **No test data.** Quote `git_ref` in YAML: an all-digit SHA otherwise parses as an integer and fails the schema.

**DV returns** a validation report (`schemas/validation-report.schema.json`) with verdict, per-scenario results, root causes, recommendations.

Rules: max 3 cycles then escalate; every resubmission re-runs all scenarios; logic changes need a general rationale; infrastructure errors are `inconclusive`; contested verdicts go to a human.
