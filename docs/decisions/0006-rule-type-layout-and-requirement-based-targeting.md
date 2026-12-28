---
title: "ADR 0006: Organise rules by type; target them by requirements"
description: "Decision record: rule folders by type, and deployment decided by each rule's meta.yml against live workspace inventory."
type: adr
status: draft
owner: human
tags:
  - adr
updated: 2026-12-28
---
# ADR 0006: Organise rules by type; target them by requirements

**Status:** Accepted

## Context

Folders named after tenancy tiers encoded a deployment destination in a rule's path. Workspaces change (connectors added, tables dropped, watchlists emptied), so a path goes stale silently and moving a rule rewrites its history.

## Decision

- Rules live in `detections/<rule type>/DET-NNNN-<slug>/` as `rule.yml`, `query.kql`, `meta.yml`.
- `meta.yml` lists prerequisites: tables and columns, data freshness, watchlists, functions, workspace tags.
- `deployment.mode: auto` deploys wherever every requirement is observed; `explicit` names workspaces, and unmet requirements block instead of being skipped.
- Per-workspace differences are `overrides` with a reason, replacing tenant tiers and tenant-specific folders. A tenant class is a workspace tag.
- Fail closed: an unreadable workspace is `unavailable`, never "requirement absent". Nothing is deleted automatically; a deployed rule that no longer qualifies is reported as `stale`.

## Consequences

- Onboarding a workspace is one targets entry, with no content change.
- Targeting depends on inventory quality. Freshness uses the `Usage` table, which lags by hours.
- A genuinely different rule for one tenant is a new detection with `mode: explicit`.

## Alternatives considered

- Tier folders: rejected (hard-coded, stale as workspaces change).
- Data connector status as the prerequisite: rejected; recent data in the needed columns is the direct evidence.
