---
title: "Targeting and overrides"
description: "How meta.yml decides where a rule deploys, and how to tune per workspace without forking."
type: standard
status: draft
owner: human
tags:
  - multitenancy
  - standard
updated: 2026-12-28
---
# Targeting and overrides

A rule's path says what it **is**. Its `meta.yml` says what it **needs** and, through overrides, how it differs per workspace ([[decisions/0006-rule-type-layout-and-requirement-based-targeting]]).

```yaml
requires:
  tables:
    - name: SigninLogs
      columns: [UserPrincipalName, IPAddress, ResultType]
      freshness_days: 3          # default 7
  watchlists:
    - alias: EmergencyAccounts
      search_key: ObjectId       # empty lists block unless allow_empty: true
  functions: [_Im_Authentication]
  workspace_tags: [regulated]    # replaces tenant classes
deployment:
  mode: auto                     # or explicit, with include: [alias]
  exclude: [fabrikam]
  overrides:
    contoso:
      reason: Shared egress address inflates distinct-user counts.
      parameters:
        failedUserThreshold: 40
```

| Need | Mechanism |
|---|---|
| Different threshold in one workspace | `overrides.<alias>.parameters` |
| Disable or re-grade in one workspace | `overrides.<alias>.enabled` / `severity` |
| Only a class of workspaces | `requires.workspace_tags` |
| Known benign entities | A watchlist the query reads |
| Genuinely different logic | A new detection with `mode: explicit` |

Every override needs a `reason`. A parameter override rewrites the matching `let name = ...;` line, so each parameter must have exactly one. An override is a behaviour change: validate each value in use.
