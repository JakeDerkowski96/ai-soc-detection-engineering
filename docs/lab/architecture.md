---
title: "Lab architecture"
description: "End-to-end flow from scenario file to verdict, with component responsibilities."
type: architecture
status: draft
owner: human
tags:
  - lab
  - architecture
updated: 2026-12-07
---
# Lab architecture

```mermaid
flowchart LR
    S[Scenario YAML] --> G[Generator]
    G -->|events with Lab* markers| I[Ingest: Logs Ingestion API]
    I --> DCE[DCE] --> DCR[DCR] --> T[(Sandbox custom tables)]
    T --> W[Wait until queryable]
    D[Detection YAML] --> R[Rewrite KQL to run-scoped tables]
    W --> Q[Run query]
    R --> Q
    Q --> E[Evaluate expectations]
    E --> V[Verdict + report JSON]
    V --> P[Run summary / PR / dashboard]
```

## Components

| Component | Code | Responsibility |
|---|---|---|
| Table catalog | `lab/tables/*.json`, `tables.py` | Single source of truth for sandbox table shapes; maps logical names (`SigninLogs`) to sandbox tables (`SigninLogs_CL`) |
| Generator | `generator.py` | Deterministic events from a scenario; stamps `Lab*` markers; enforces event cap |
| Backend | `backend.py` | Ingest and query; refuses non-allowlisted workspaces before any network call |
| Runner | `runner.py` | Executes scenarios, waits for ingestion, evaluates, decides verdict |
| Report | `report.py` | Schema-valid JSON, markdown for run summaries |
| CLI | `cli.py` | `validate`, `generate`, `inject`, `validate-detection` |

## Key design decisions

- **Run-scoped queries.** The runner rewrites every logical table reference in the detection's KQL to `(SigninLogs_CL | where LabRunId == "<run>")`, so earlier runs in the same workspace cannot contaminate results ([[decisions/0003-custom-tables-for-synthetic-ingestion]]).
- **Two speeds.** The current runner executes the detection's KQL directly (fast inner loop). A full scheduled-rule end-to-end test (alert, incident, entity mapping) is planned as a slower gate.
- **Deterministic generation.** Same scenario, seed, run ID, and time give identical events, so any failure reproduces.
- **Backend protocol.** The runner depends on an interface, so its logic is unit-tested with a fake and does not need Azure.

## Status

Written and unit-tested; **not yet proven against a live workspace**. The first end-to-end run is on the dashboard's build progress list.
