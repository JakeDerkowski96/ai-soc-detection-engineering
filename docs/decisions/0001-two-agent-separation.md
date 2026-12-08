---
title: "ADR 0001: Separate TD and DV agents"
description: "Decision record: Separate TD and DV agents."
type: adr
status: draft
owner: human
tags:
  - adr
updated: 2026-12-07
---
# ADR 0001: Separate TD and DV agents

**Status:** Accepted

## Context

An agent that writes both a detection and its tests shares blind spots with itself, so tests pass because they encode the same assumptions.

## Decision

Two agents with disjoint write paths. TD owns `detections/`. DV owns generated scenarios and reports and issues the verdict. Humans own golden scenarios. TD sends intent only; DV designs scenarios blind to the query first.

## Consequences

- Higher assurance and an auditable independent verdict.
- More handoffs and a protocol to maintain ([[agents/interaction-protocol]]).
- Path ownership must be enforced (CODEOWNERS now, CI path check planned).

## Alternatives considered

- One agent doing both: rejected (shared blind spots).
- Human-only validation: rejected (does not scale, but humans keep golden scenarios and adjudication).
