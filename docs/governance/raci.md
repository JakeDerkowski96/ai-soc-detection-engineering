---
title: "RACI"
description: "Who is responsible, accountable, consulted, and informed for each activity. Roles are placeholders for your org."
type: reference
status: scaffold
owner: human
tags:
  - governance
updated: 2026-12-07
---
# RACI

R = responsible, A = accountable, C = consulted, I = informed.

| Activity | TD agent | DV agent | Detection engineer (human) | SOC analysts | Program owner |
|---|---|---|---|---|---|
| Triage hunting payloads | R | I | A | C | I |
| Draft and tune detections | R | C | A | C | I |
| Design scenarios, run validation | C | R | A | I | I |
| Golden scenarios | I | C | R | C | A |
| Approve and merge | I | I | R | I | A |
| Deploy to tenants | I | I | R | I | A |
| Respond to alerts and classify closures | I | I | C | R | A |
| Lab infrastructure | I | C | R | I | A |
| KPIs and reporting | C | C | R | C | A |

> [!todo] Needs your input
> Replace the human roles with the real ones and add named owners.
