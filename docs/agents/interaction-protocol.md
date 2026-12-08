---
title: "TD and DV interaction protocol"
description: "How the TD and DV agents hand work to each other: states, message contracts, information barrier, iteration limits, contested verdicts."
type: protocol
status: draft
owner: human
tags:
  - agents
  - protocol
updated: 2026-12-07
---
# TD and DV interaction protocol

## Principles

1. **Separation of duties.** Authoring (TD) and validation (DV) are separate agents with separate write paths.
2. **Information barrier.** TD shares intent and claims; DV designs tests independently ([[agents/dv-agent#The information barrier]]).
3. **Everything through git.** Handoffs are commits and files that match schemas; PR comments carry discussion. No side channels.
4. **Humans decide.** Merge, deploy, contested verdicts, and infrastructure changes need a person.

## Lifecycle states

```mermaid
stateDiagram-v2
    [*] --> Draft: TD drafts detection
    Draft --> ValidationRequested: TD files validation request
    ValidationRequested --> Validating: DV accepts request
    Validating --> Pass
    Validating --> Fail
    Validating --> Inconclusive
    Fail --> Revising: TD reads report
    Inconclusive --> Validating: DV fixes lab or re-runs
    Revising --> ValidationRequested: TD resubmits (max 3 cycles)
    Revising --> Escalated: cycle limit or contested
    Pass --> HumanReview
    HumanReview --> Merged: approved
    HumanReview --> Revising: changes requested
    Merged --> Deployed: ring rollout
    Deployed --> Monitoring
    Monitoring --> Tuning: Jira tuning item
    Tuning --> ValidationRequested
    Escalated --> [*]
```

## Sequence: new detection

```mermaid
sequenceDiagram
    participant Q as Queue (hunting payload)
    participant TD as TD agent
    participant DV as DV agent
    participant L as Lab (sentinel-lab)
    participant H as Human
    Q->>TD: payload
    TD->>TD: draft detection, static checks
    TD->>DV: validation request (intent, claims; no test data)
    DV->>DV: phase 1 scenarios (blind to query)
    DV->>DV: phase 2 scenarios (white-box)
    DV->>L: validate-detection
    L-->>DV: raw results and report
    DV->>DV: classify root causes
    DV-->>TD: validation report (verdict)
    alt pass
        TD->>H: PR with report link
        H-->>TD: approve and merge
    else fail
        TD->>TD: revise (general rationale required)
        TD->>DV: resubmit (iteration + 1)
    end
```

## Message contracts

| Message | From to | Schema | Notes |
|---|---|---|---|
| Validation request | TD to DV | `validation-request.schema.json` | `iteration` 1 to 3; no test data field exists |
| Validation report | DV to TD and humans | `validation-report.schema.json` | `generated_by` is `sentinel-lab` until the DV agent annotates, then `dv-agent` |
| Scenario | DV to lab | `scenario.schema.json` | `kind: generated`, `authored_by: dv-agent` |
| Proposal to extend lab | DV to human | PR touching `lab/tables/` and `infra/` | Human review required |
| Hunting payload | any to TD | `hunting-payload.schema.json` | Lives in `queues/new-detections/` |

## Rules

| Rule | Why |
|---|---|
| TD never edits `lab/`; DV never edits `detections/` | Enforced by `.github/CODEOWNERS` and (planned) a CI path check |
| DV reads the query only after phase 1 scenarios exist | Preserves independence |
| Every resubmission re-runs all scenarios | Catches regressions |
| A logic change needs a general rationale | Blocks overfitting to a scenario |
| Maximum three TD to DV cycles | Stops loops; then a human decides |
| Infra errors yield `inconclusive`, not `fail` | A broken lab is not evidence about a detection |
| Elevated assurance keeps one holdout back until merge | Detects overfitting |

## Tuning loop

```text
Jira item -> TD tuning proposal -> validation request (regression=true)
          -> DV re-runs all existing scenarios + adds a scenario reproducing the FP
          -> report -> PR referencing the Jira key -> human merge -> ring rollout
```

The agents do not write to Jira in this version; a human moves the ticket.

## Contesting a verdict

If the TD agent believes a failing verdict is wrong (for example the scenario is defective):

1. TD files a challenge as a PR comment naming the scenario, the claim, and evidence.
2. DV re-examines; if it agrees it classifies `scenario_defect`, fixes the scenario, and re-runs.
3. If they still disagree, a human adjudicates. Neither agent may override the other.

## Escalation triggers

Missing table in a target tenant; three failed cycles; contested verdict that DV does not accept; lab cannot represent the behaviour; any safety refusal from the runner; ambiguous benign vs malicious evidence.

## Merge gate

Required before a human merges a detection change: `validate` workflow green, `lab-validation` workflow `pass` at the detection's assurance level, and one human approval. See [[governance/approval-gates]].
