---
title: "Purple-team integration"
description: "How purple-team exercises produce payloads and golden scenarios. Outline; your drafts will replace it."
type: process
status: scaffold
owner: human
tags:
  - inputs
  - purple-team
updated: 2026-12-07
---
# Purple-team integration

> [!todo] Awaiting your draft
> This is a skeleton.

## Flow

1. Purple team runs an emulation (for example an Atomic Red Team test) against the lab or a controlled tenant.
2. Capture the resulting telemetry and what was and was not detected.
3. **Missed behaviours** become hunting payloads (source `purple-team`).
4. **Captured telemetry shapes** inform golden scenarios, written by a human, so tests reflect real attacker artefacts rather than the agents' assumptions.
5. Re-run after a detection ships to confirm it fires on the emulation.

## Why this matters

Purple-team-derived scenarios are the best defence against the TD and DV agents sharing blind spots: they come from outside both agents.
