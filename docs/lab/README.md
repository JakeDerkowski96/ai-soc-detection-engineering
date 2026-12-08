---
title: "Detection lab"
description: "Index of the detection lab notes: what it is, how it is built, and the safety rules."
type: folder-index
status: draft
owner: human
tags:
  - lab
  - index
updated: 2026-12-07
---
# Detection lab

The lab turns a detection and a set of scenarios into evidence. It ingests synthetic events into a **sandbox** Log Analytics workspace, runs the detection's KQL against only that run's data, and produces a schema-valid validation report. The [[agents/dv-agent|DV agent]] runs it; humans own its infrastructure.

| Note | Read it for |
|---|---|
| [[lab/architecture]] | End-to-end flow and components |
| [[lab/environment-iac]] | The Bicep sandbox and how to deploy it |
| [[lab/synthetic-data-standard]] | What synthetic data must (and must not) look like |
| [[lab/scenario-format]] | Authoring scenarios |
| [[lab/ingestion-pipeline]] | Logs Ingestion API, latency, native-table limits |
| [[lab/safety-controls]] | The controls that keep the lab away from production |

Code lives in `src/sentinel_lab/`, infrastructure in `infra/`, table shapes in `lab/tables/`, scenarios in `lab/scenarios/`, reports in `lab/reports/validation/`.
