---
title: "Threat intelligence intake"
description: "How threat intelligence becomes prioritised hunting payloads. Outline; your drafts will replace it."
type: process
status: scaffold
owner: human
tags:
  - inputs
  - ti
updated: 2026-12-07
---
# Threat intelligence intake

> [!todo] Awaiting your draft
> This is a skeleton. Send your draft and it will be matured into this structure.

## Flow

1. **Collect** from feeds (STIX/TAXII), vendor reports, and internal incidents.
2. **Filter** for relevance: technology in use, sectors, actors, and data availability ([[multitenancy/applicability-matrix]]).
3. **Translate** into a hunting payload: hypothesis, targeted events, suggested query, considerations.
4. **Prioritise** by threat relevance, feasibility, and expected value.
5. **Queue** in `queues/new-detections/`; TD triages.

## Fields that matter

Technique IDs, the observable behaviour (not just IOCs), the tables where it would appear, and what benign activity looks similar.

## IOC versus behaviour

IOC matches expire quickly and are better as watchlist-driven matches; behaviour detections last. The queue should prefer behaviours and record IOC sources separately.

## Quality bar

A payload without a hypothesis and at least one targeted table is rejected back to its author.
