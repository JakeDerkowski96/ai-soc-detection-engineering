---
title: "ADR 0004: One TD and one DV agent for all tenants"
description: "Decision record: One TD and one DV agent for all tenants."
type: adr
status: draft
owner: human
tags:
  - adr
updated: 2026-12-28
---
# ADR 0004: One TD and one DV agent for all tenants

**Status:** Accepted

## Context

Tenants overlap, so many detections and tuning patterns apply to several of them. Per-tenant agents would duplicate work and hide cross-tenant patterns.

## Decision

One TD and one DV agent serve every tenant. Scope is explicit in each rule's `meta.yml` and in workspace tags ([[decisions/0006-rule-type-layout-and-requirement-based-targeting]]), and boundaries are about what is written and published ([[multitenancy/data-boundaries]]).

## Consequences

- Cross-tenant learning (three tenants with the same false positive suggests a global fix).
- Requires confirming data-handling terms if tenants belong to different customers.

## Alternatives considered

- Agent per tenant: rejected (duplication, no shared learning).
