---
title: "ADR 0003: Custom `_CL` tables for synthetic data"
description: "Decision record: Custom `_CL` tables for synthetic data."
type: adr
status: draft
owner: human
tags:
  - adr
updated: 2026-12-07
---
# ADR 0003: Custom `_CL` tables for synthetic data

**Status:** Accepted, with an open question

## Context

The Logs Ingestion API accepts custom tables and only selected built-in tables. Tables such as `SigninLogs` may not accept direct ingestion.

## Decision

Create custom `<Name>_CL` tables with matching columns and rewrite detection KQL at run time to run-scoped queries on them ([[lab/ingestion-pipeline]]).

## Consequences

- Works regardless of native-table support and isolates runs by `LabRunId`.
- Tests logic, not the connector's real parsing.
- Textual rewrite is a fragility; KQL standards forbid table names as identifiers.

## Alternatives considered

- Ingest into native tables where supported: preferable per table if confirmed.
- Per-table functions aliasing logical names: heavier.

## Open question

Verify, per table, whether direct ingestion is supported ([[lab/ingestion-pipeline#Native tables are the main risk]]). Revisit this ADR after the first live run.
