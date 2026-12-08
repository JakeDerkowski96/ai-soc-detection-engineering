---
title: "07 Retirement"
description: "Remove detections that no longer earn their cost, without losing what was learned."
type: lifecycle-stage
status: scaffold
owner: human
tags:
  - lifecycle
updated: 2026-12-07
---
# 07 Retirement

**Owner:** Human decision, TD agent prepares

## Purpose

Stale detections add noise and cost. Retirement is a deliberate, recorded decision.

## Inputs

- Evidence of obsolescence: replaced technique, no true positives over a long window, persistent cost without value

## Steps

1. Propose retirement with the evidence and the replacement, if any.
2. Human approves.
3. Set `status: retired`; remove from every tenant through the pipeline.
4. Keep the detection file, its scenarios, and the last report; they document why it existed.
5. Note the retirement in the changelog.

## Exit criteria

- No tenant still runs the rule
- File retained with `status: retired` and a reason

## Multitenant considerations

Retire per tier: a tenant-specific rule can retire without touching global content.

## Automation hooks

Scheduled report of detections with no true positive in N days and no recent validation.
