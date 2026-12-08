---
title: "Scope and goals"
description: "What the AI-enabled detection engineering program covers, its goals, non-goals, and where the original 16 sections went."
type: overview
status: draft
owner: human
tags:
  - overview
updated: 2026-12-07
---
# Scope and goals

## Scope

Threat detection engineering for a **multitenant Microsoft Sentinel** estate: how detections are sourced, built, validated, deployed, tuned, and retired, with two AI agents (TD and DV) working under human governance.

## Goals

1. Every detection is code, versioned, and independently validated before deployment.
2. A sandboxed lab proves detections against synthetic activity.
3. A TD agent creates and tunes detections to standard; a DV agent leads validation and interprets results.
4. Tuning happens through parameters and overrides across overlapping tenants, not forks.
5. Progress and queues are visible on a dashboard.

## Non-goals

- Replacing analyst judgement or autonomous production deployment.
- Incident response procedures (only the handoff from detection is in scope).
- Real customer or production data in any test.

## Success looks like

A new hunting payload becomes a validated, deployed, monitored detection with a passing report, a human approval, and no portal edits.

## Where the original 16 sections went

| Original section | Now |
|---|---|
| Strategy | [[architecture]], this note |
| Development | [[lifecycle/02-development]] |
| Validation, Testing, Quality Assurance | [[lifecycle/03-validation-and-testing]], [[standards/quality-assurance]] |
| Deployment | [[lifecycle/04-deployment]] |
| Monitoring | [[lifecycle/05-monitoring]] |
| Tuning | [[lifecycle/06-tuning]] |
| Retirement | [[lifecycle/07-retirement]] |
| Analytics | [[governance/kpis-and-coverage]] |
| Intelligence, Threat Intelligence Integration | [[inputs/threat-intelligence]] |
| Purple Team Integration | [[inputs/purple-team]] |
| Automation | [[standards/detection-as-code]] |
| Governance | [[governance/README\|governance]] |
| AI-Augmented Operations | [[agents/README\|agents]], [[governance/ai-guardrails]] |
| (new) Intake and data readiness | [[lifecycle/01-intake-and-data-readiness]] |
| (new) Response handoff | [[lifecycle/08-response-handoff-and-feedback]] |
| (new) Multitenancy | [[multitenancy/README\|multitenancy]] |
