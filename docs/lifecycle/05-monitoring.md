---
title: "05 Monitoring"
description: "Watch deployed detections for health problems and behavioural drift."
type: lifecycle-stage
status: scaffold
owner: human
tags:
  - lifecycle
updated: 2026-12-07
---
# 05 Monitoring

**Owner:** Platform team and TD agent

## Purpose

A detection can fail silently: the rule errors, the connector stops, or alerts drop to zero. Monitoring turns silence into a signal.

## Inputs

- Rule execution health
- Ingestion health per table per tenant
- Alert and incident volume

## Steps

1. Track rule failures, delays, and disabled rules per tenant.
2. Alert when a required table stops ingesting; the detection is blind until it resumes.
3. Alert on volume anomalies per detection: a sudden drop is as important as a spike.
4. Open a Jira tuning item for sustained false-positive rates or degraded health.

## Exit criteria

- Every deployed detection has health, ingestion, and volume checks
- Anomalies reach a person or a Jira item

## Multitenant considerations

Baselines are per tenant; a volume that is normal in one tenant is an incident in another.

## Automation hooks

Enable Sentinel health monitoring and query its health tables; scheduled job writes the dashboard's metrics.
