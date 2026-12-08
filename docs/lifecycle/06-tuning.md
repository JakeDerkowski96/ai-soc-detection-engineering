---
title: "06 Tuning"
description: "Reduce false positives and fix misses through parameter and watchlist changes, validated before they ship."
type: lifecycle-stage
status: draft
owner: human
tags:
  - lifecycle
updated: 2026-12-07
---
# 06 Tuning

**Owner:** TD agent, validated by DV agent

## Purpose

Keep detections accurate as environments change, without forking rules per tenant.

## Inputs

- Jira tuning item with evidence
- Analyst closure classifications ([[lifecycle/08-response-handoff-and-feedback]])

## Steps

1. Gather evidence: counts, tenants, entities, closure reasons.
2. Choose scope with the decision table ([[agents/td-agent#Decision table: tuning scope]]).
3. Change a parameter, watchlist, or logic; version bump if logic or default changes.
4. Submit a validation request with the regression flag; DV re-runs all scenarios and adds one that reproduces the false positive.
5. Merge through the normal gate; deploy through the rings; close the Jira item.

## Exit criteria

- `pass` report on the new version
- Jira item closed with a link to the PR

## Multitenant considerations

Prefer the narrowest scope that fits the evidence, but promote to a wider scope when the same pattern appears across tenants.

## Automation hooks

The dashboard's tuning queue reads Jira; the TD agent opens PRs referencing the Jira key.
