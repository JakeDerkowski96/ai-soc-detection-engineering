---
title: "Architecture"
description: "System overview: repo areas, agents, lab, pipelines, dashboard, and how data flows between them."
type: architecture
status: draft
owner: human
tags:
  - architecture
updated: 2026-12-28
---
# Architecture

```mermaid
flowchart TB
    subgraph Inputs
      TI[Threat intel] --> Q[queues/new-detections]
      PT[Purple team] --> Q
      JI[Jira tuning items]
    end
    subgraph Agents
      TD[TD agent]
      DV[DV agent]
    end
    Q --> TD
    JI --> TD
    TD -->|validation request| DV
    DV -->|report + verdict| TD
    TD --> DET[detections/]
    DV --> LAB[lab/ scenarios, reports]
    LAB --> RUN[sentinel-lab runner]
    RUN --> SB[(Sandbox workspaces)]
    DET --> CI[GitHub Actions]
    LAB --> CI
    CI --> PAGES[GitHub Pages dashboard]
    CI -->|approved| DEP[Tenant deployment rings]
```

## Areas of the repo

| Path | Role |
|---|---|
| `docs/` | Obsidian vault: the shared knowledge base |
| `skills/` | Packaged agent skills (shared, TD, DV) |
| `detections/` | Detections as code, by rule type |
| `queues/` | New-detection hunting payloads |
| `lab/` | Table catalog, scenarios, validation reports |
| `src/sentinel_lab/` | Lab code (Python) |
| `infra/` | Sandbox infrastructure (Bicep) |
| `schemas/` | JSON Schemas for every contract |
| `site/`, `scripts/` | GitHub Pages dashboard and its data builders |
| `.github/` | CI, validation, deployment, Pages |

## Principles

- Everything is a file in git; agents never hold state elsewhere.
- Contracts are schemas; CI enforces them.
- Separation of duties between authoring and validation.
- Synthetic data only, in a dedicated sandbox, behind an allowlist.
- Humans approve merge, deploy, infrastructure, and contested verdicts.
