---
title: "Synthetic data standard"
description: "Rules every synthetic event must follow so it is safe, identifiable, and reproducible."
type: standard
status: draft
owner: human
tags:
  - lab
  - standard
updated: 2026-12-07
---
# Synthetic data standard

## Markers (mandatory)

Every event carries four columns the generator sets and authors cannot override:

| Column | Meaning |
|---|---|
| `LabRunId` | Unique per execution; used to scope queries and to purge |
| `LabScenarioId` | Which scenario produced it |
| `LabStepId` | Which step |
| `LabRole` | `baseline`, `attack`, `noise`, or `evasion` |

`safety.assert_synthetic` refuses to upload any record missing them.

## Values

| Kind | Use | Never use |
|---|---|---|
| Domains and accounts | `contoso.test`, `example.com`, `*.test` | Real domains, real user principal names |
| IPv4 | Documentation ranges `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` | Real or routable addresses |
| Hostnames | `host01.contoso.test` | Real hostnames |
| GUIDs | Freshly generated | IDs copied from any real tenant |
| Secrets, tokens, keys | Nothing | Anything that looks like a credential |

## Time

Offsets are relative to run time and never positive. Future-dated events are rejected: they fall outside realistic query windows and would make results depend on when the run happens to execute.

## Volume

`LAB_MAX_EVENTS` (default 20,000) caps a single scenario. Retention is 30 days, so synthetic data expires on its own; there is no delete API for individual records in the common path.

## Realism

Baseline noise matters: a detection that passes on a clean table and fails amid ordinary activity has not been tested. Positive scenarios should include baseline events from other users and IPs.
