---
title: "Agents"
description: "What the TD and DV agents are, and how the files in this folder fit together."
type: folder-index
status: draft
owner: human
tags:
  - agents
  - index
updated: 2026-12-07
---
# Agents

The detection program is run by two specialised agents that deliberately cannot do each other's job.

| Agent | Short name | Job | Spec |
|---|---|---|---|
| Threat Detection engineer | TD | Creates and tunes detections as code | [[agents/td-agent\|TD agent]] |
| Detection Validation | DV | Owns the detection lab; designs scenarios, runs validation, interprets results, issues verdicts | [[agents/dv-agent\|DV agent]] |

## How the pieces fit

- [[agents/interaction-protocol|Interaction protocol]] defines the handoffs, states, message contracts, and who may touch which paths. Read it before changing either agent.
- [[agents/shared-kb-and-skills|Shared KB and skills]] defines what both agents read in common (this vault, the shared skills) and what each owns alone.
- The agents exchange work through git (commits, PRs, files that match the JSON schemas in `schemas/`), never through side channels, so every decision is reviewable.

## Why two agents

An agent that writes a detection and its own test data shares blind spots with itself: the tests pass because they encode the same assumptions. Separating authoring (TD) from validation (DV), plus a human-authored golden scenario set, is the control. See [[decisions/0001-two-agent-separation|ADR 0001]].

One agent of each kind serves all tenants. Tenants overlap, so cross-tenant learning is a feature, not a risk ([[decisions/0004-shared-agents-across-tenants|ADR 0004]]).
