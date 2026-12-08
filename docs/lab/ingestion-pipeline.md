---
title: "Ingestion pipeline"
description: "How synthetic events reach the workspace, why latency matters, and the native-table limitation with the chosen workaround."
type: reference
status: draft
owner: human
tags:
  - lab
  - ingestion
updated: 2026-12-07
---
# Ingestion pipeline

## Path

Events go through the Logs Ingestion API: the client authenticates with Entra ID (`DefaultAzureCredential`), posts to the data collection endpoint, and the data collection rule routes each stream (`Custom-<table>`) to its table. The principal needs **Monitoring Metrics Publisher** on the DCR and **Log Analytics Reader** on the workspace.

## Native tables are the main risk

The Logs Ingestion API supports custom tables and only *selected* built-in Azure tables. Whether a given Sentinel table (for example `SigninLogs`) accepts direct ingestion is listed per table in Microsoft's table feature reference (the "Ingestion API support" row); check it before assuming. See [[decisions/0003-custom-tables-for-synthetic-ingestion]].

**Chosen approach:** use custom `_CL` tables with matching column names, and have the runner rewrite the detection's table references to run-scoped queries on them. Costs: the rewrite is textual (word-boundary), so detections must not use a table name as an identifier elsewhere ([[standards/kql-standards]]), and the lab proves the logic, not the connector's real parsing.

**Alternatives** if a table does support direct ingestion, or if rewriting proves fragile: ingest into the native table with the markers in a custom column, or deploy per-table functions that alias the logical name to the sandbox table.

## Latency

Ingestion is asynchronous; data is typically queryable within minutes but not instantly. The runner polls `count` per run until every table shows its expected rows or the scenario's timeout elapses. A timeout produces an `error` result (`ingestion_latency`) and an `inconclusive` verdict, never a false "did not fire".

## Platform constraints to remember

- DCE, DCR, and workspace must be in the same region.
- Custom table names end in `_CL`; reserved column names include `TenantId`, `Type`, `id`, `Title`, `UniqueId`, `_ResourceId`, `_SubscriptionId`.
- The legacy HTTP Data Collector API is superseded by the Logs Ingestion API; do not use it here.
