---
title: "Inputs"
description: "External sources that feed the lifecycle: threat intelligence and purple-team findings."
type: folder-index
status: draft
owner: human
tags:
  - inputs
  - index
updated: 2026-12-07
---
# Inputs

| Note | Feeds |
|---|---|
| [[inputs/threat-intelligence]] | Hunting payloads and detection priorities |
| [[inputs/purple-team]] | Hunting payloads and golden scenarios |

Both produce items in `queues/new-detections/` (schema `hunting-payload.schema.json`) so the TD agent has one intake format.
