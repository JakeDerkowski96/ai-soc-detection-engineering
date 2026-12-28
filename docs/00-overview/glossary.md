---
title: "Glossary"
description: "Shared vocabulary used across the knowledge base, for humans and LLMs."
type: reference
status: draft
owner: human
tags:
  - overview
  - glossary
updated: 2026-12-28
---
# Glossary

| Term | Meaning |
|---|---|
| TD agent | Threat Detection engineer agent; creates and tunes detections |
| DV agent | Detection Validation agent; owns the lab and issues verdicts |
| Detection | One analytics rule: a folder under `detections/<type>/` with `rule.yml`, `query.kql`, `meta.yml` |
| Hunting payload | A candidate detection in `queues/new-detections/`: hypothesis, query, events, considerations |
| Scenario | Synthetic activity plus expected detection outcomes |
| Golden scenario | Human-authored scenario; the agents cannot edit it |
| Generated scenario | Scenario authored by the DV agent |
| Validation request | TD to DV handoff: intent and claims, no test data |
| Validation report | DV output: verdict, per-scenario results, coverage |
| Verdict | `pass`, `fail`, or `inconclusive` |
| Assurance | `standard` or `elevated`; sets the minimum evidence |
| Holdout | A scenario whose detail is withheld until merge (elevated assurance) |
| Requirement | A prerequisite in `meta.yml` that a workspace must meet before a rule deploys there |
| Override | Tenant or class value for a detection parameter; the way to tune without forking |
| Applicability matrix | Which tables each tenant ingests |
| Sandbox | The isolated Log Analytics lab environment |
| Run ID | Unique ID stamped on every event in one scenario execution |
| TP, FN, FP, TN | True positive, false negative, false positive, true negative |
| DCE / DCR | Data collection endpoint / rule, the Logs Ingestion API path |
| Ring | A deployment stage (canary, pilot, general) |
