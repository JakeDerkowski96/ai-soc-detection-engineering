---
title: "DV: interpret results"
description: "Procedure for classifying failures and issuing recommendations."
type: playbook
status: draft
owner: human
tags:
  - playbook
updated: 2026-12-07
---
# DV: interpret results

**Agent:** DV

## Steps

1. For each failed or errored scenario, compare expectation, observed rows, and the rewritten query.
2. Assign a root cause from the taxonomy ([[agents/dv-agent#Interpreting results]]).
3. Separate defects in the detection from defects in the scenario or the lab.
4. Write a concrete recommendation per finding.
5. Issue the verdict; send to TD; handle a challenge per [[agents/interaction-protocol#Contesting a verdict]].

## Done when

Every non-pass result has a root cause and a recommendation.
