---
title: "Naming and metadata"
description: "ID, file name, naming, severity, tactic and technique conventions for detections."
type: standard
status: draft
owner: human
tags:
  - standards
  - metadata
updated: 2026-12-28
---
# Naming and metadata

| Field | Rule |
|---|---|
| `id` | `DET-` plus four digits, assigned sequentially, never reused |
| Folder name | `detections/<type>/DET-NNNN-<kebab-slug>/` |
| `type` | `scheduled`, `nrt`, `hunting`, `defender`; must match the parent folder |
| `name` | Sentence case, describes the behaviour ("Password spray followed by successful sign-in from the same IP") |
| `version` | Semantic version |
| `status` | `draft`, `validating`, `approved`, `deployed`, `retired` |
| `severity` | `informational`, `low`, `medium`, `high`; rationale in the PR |
| `tactics` | Sentinel tactic names without spaces (for example `CredentialAccess`) |
| `techniques` | ATT&CK IDs such as `T1110.003`; use the most specific sub-technique that fits |
| `owner` | `td-agent` or a person |
| Hunting payload `id` | `HUNT-` plus four digits |
| Scenario `id` | `SCN-` plus uppercase letters, digits, hyphens |
| Report `id` | `VR-<detection id>-<UTC timestamp>` (generated) |

### Severity guide

| Severity | Use when |
|---|---|
| high | Strong indicator of compromise or active attack needing prompt response |
| medium | Suspicious behaviour that usually needs investigation |
| low | Weak signal useful for correlation or hunting |
| informational | Context for analysts; not for paging |
