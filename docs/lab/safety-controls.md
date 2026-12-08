---
title: "Safety controls"
description: "The controls that keep the lab from touching production or leaking real data, and where each is enforced."
type: standard
status: draft
owner: human
tags:
  - lab
  - safety
updated: 2026-12-07
---
# Safety controls

| Control | Enforced where | Failure it prevents |
|---|---|---|
| Workspace allowlist (`LAB_SANDBOX_WORKSPACE_IDS`) | `safety.assert_sandbox_target`, called before any network use | A wrong variable pointing the lab at production |
| Synthetic markers required | `safety.assert_synthetic` before upload | Unidentifiable, unpurgeable data |
| Event cap (`LAB_MAX_EVENTS`) | `generator.generate_events` | Runaway ingestion cost |
| Reserved fields locked | Generator | Authors forging run IDs or timestamps |
| Future-dated events rejected | Generator | Results depending on wall-clock timing |
| Dedicated sandbox subscription | Infra convention | Blast radius |
| Local auth disabled, RBAC only | Bicep workspace module | Shared-key access |
| Minimal roles for the lab principal | Bicep role assignments | Over-privileged automation |
| 30-day retention | Bicep | Long-lived synthetic data |
| Dry-run on every state-changing command | CLI `--dry-run` | Surprise writes |
| Safety refusals exit with code 4 | CLI | Silent continuation |
| Public-repo hygiene (no IDs in source) | `.env.example`, CI secret scan | Environment fingerprints in git |

## Rules for agents

- Never change the allowlist or work around a refusal. A safety refusal is an escalation to a human.
- Never ingest anything that is not generated from a validated scenario.
- Never copy production data, even anonymised, into a scenario without a human decision recorded in an ADR.
