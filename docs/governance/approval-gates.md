---
title: "Approval gates"
description: "Required checks and approvals per change type, from new detections to lab infrastructure."
type: standard
status: draft
owner: human
tags:
  - governance
updated: 2026-12-07
---
# Approval gates

| Change | Required automated checks | Required human approval |
|---|---|---|
| New detection | `validate`, `lab-validation` = pass | One reviewer; two for `high` severity or `global` tier |
| Tuning: tenant override | `validate`, `lab-validation` = pass | One reviewer |
| Tuning: tenant-class change | Same | One reviewer who knows the class |
| Global logic or default change | Same, `elevated` assurance | Two reviewers |
| Retirement | `validate` | Detection owner |
| Golden scenario change | `validate` | Detection owner plus one more |
| Lab infrastructure or table catalog | `validate`, `infra-whatif` read by a human | One reviewer; apply via the approval environment |
| Skill, standard, or schema change | `validate`, agent evals ([[governance/ai-guardrails]]) | One reviewer |

Defaults for the tuning-scope thresholds (three or more tenants means global) are policy and can be changed here.

Solo-maintainer note: while there is one maintainer, required *approvals* stay off (a maintainer cannot approve their own PR) and the required status checks are the control. Turn approvals on when a second contributor exists.
