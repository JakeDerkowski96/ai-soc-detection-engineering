---
title: "Shared knowledge base and skills"
description: "What both agents read in common, what each owns alone, and the path-ownership table that keeps their duties separate."
type: reference
status: draft
owner: human
tags:
  - agents
  - skills
  - reference
updated: 2026-12-07
---
# Shared knowledge base and skills

## Shared knowledge base

The whole vault is the common knowledge base and both agents may read all of it. The notes they lean on most:

| Topic | Note |
|---|---|
| What a good detection is | [[standards/detection-as-code]], [[standards/kql-standards]], [[standards/quality-assurance]] |
| Naming and metadata | [[standards/naming-and-metadata]] |
| Tenancy | [[multitenancy/tenancy-model]], [[multitenancy/content-tiers]], [[multitenancy/applicability-matrix]] |
| Lab facts | [[lab/architecture]], [[lab/synthetic-data-standard]], [[lab/scenario-format]] |
| Vocabulary | [[00-overview/glossary]] |

## Shared skills

Skills are packaged instructions an agent loads before acting. They live in `skills/`.

| Skill | Purpose |
|---|---|
| `skills/shared/kql-standards` | KQL conventions both agents apply and check |
| `skills/shared/sentinel-table-catalog` | Which tables exist, key columns, sandbox equivalents |
| `skills/shared/detection-metadata` | Detection file fields and ID rules |
| `skills/shared/mitre-mapping` | Technique and tactic tagging rules |
| `skills/shared/handoff-protocol` | The TD and DV contract in checklist form |
| `skills/shared/tenancy-awareness` | Tier selection, overrides, applicability |

TD-only: `detection-authoring`, `detection-tuning`, `hunting-payload-triage`. DV-only: `scenario-design`, `lab-operations`, `results-interpretation`.

## Path ownership

| Path | TD agent | DV agent | Human |
|---|---|---|---|
| `detections/**` | write | read | review and approve |
| `queues/new-detections/**` | status updates | read | create, triage |
| `lab/scenarios/generated/**` | read after verdict | write | review |
| `lab/scenarios/golden/**` | read | propose by PR | write |
| `lab/reports/**` | read | write | read |
| `lab/tables/**`, `infra/**` | none | propose by PR | write |
| `schemas/**`, `docs/standards/**`, `docs/governance/**` | none | none | write |
| `skills/shared/**` | propose by PR | propose by PR | write |
| `skills/td/**` | propose by PR | none | write |
| `skills/dv/**` | none | propose by PR | write |
| `.github/**` | none | none | write |

Enforcement today: `.github/CODEOWNERS` (human review routes by path). Planned: a CI check that fails a PR when a commit by one agent touches the other's paths (tracked on the dashboard).

## Changing a skill

Skills change by PR with human approval, like code. A skill change that alters behaviour needs an entry in `CHANGELOG.md`.
