---
title: "TD: tune a detection"
description: "Procedure for resolving a Jira tuning item."
type: playbook
status: draft
owner: human
tags:
  - playbook
updated: 2026-12-28
---
# TD: tune a detection

**Agent:** TD

## Steps

1. Read the Jira item and collect evidence (counts, tenants, entities).
2. Choose scope with the decision table ([[agents/td-agent#Decision table: tuning scope]]).
3. Change the parameter, watchlist, or logic; bump the version if needed. State which behaviour the change stops detecting. Follow [[standards/production-readiness#Tuning discipline|tuning discipline]].
4. File a validation request with `regression: true`.
5. Read the report; if it passes, open a PR referencing the Jira key.
6. After merge, a human moves the Jira item.

## Done when

PR merged with a passing report and the Jira item closed.
