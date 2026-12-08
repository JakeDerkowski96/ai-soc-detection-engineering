---
title: "08 Response handoff and feedback"
description: "Make detections usable by analysts and feed their judgement back into tuning."
type: lifecycle-stage
status: scaffold
owner: human
tags:
  - lifecycle
updated: 2026-12-07
---
# 08 Response handoff and feedback

**Owner:** SOC analysts and TD agent

## Purpose

A detection is only as good as the alert an analyst receives. Handoff quality (entities, context, links) and closure feedback drive both response speed and tuning.

## Inputs

- Detection output columns
- Incident and automation configuration

## Steps

1. Map entities so incidents link accounts, hosts, and IPs correctly.
2. Write the alert name and description to say what happened and what to check first.
3. Attach enrichment through automation (for example asset or user context) where it helps triage.
4. Require a closure classification (true positive, benign positive, false positive) with a reason.
5. Aggregate classifications per detection and tenant; open Jira tuning items past agreed thresholds.

## Exit criteria

- Entity mappings verified by validation
- Closure classifications flow into KPIs

## Multitenant considerations

Closure reasons often reveal tenant-specific benign patterns; tag them by tenant alias.

## Automation hooks

Scheduled query summarising closure classifications; automatic Jira item when a detection's false-positive share crosses the threshold.
