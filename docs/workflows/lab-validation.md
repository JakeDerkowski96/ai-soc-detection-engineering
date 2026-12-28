---
title: "lab-validation workflow"
description: "The detection validation gate: runs scenarios for changed detections against the sandbox workspace and fails the PR unless every verdict is pass."
type: reference
status: draft
owner: human
tags:
  - workflows
  - lab
updated: 2026-12-09
---
# `lab-validation`

File: `.github/workflows/lab-validation.yml`. The detection gate. It runs the deterministic runner (`sentinel-lab`); it does **not** author scenarios or interpret results. The [[agents/dv-agent|DV agent]] does that in its own commits ([[agents/interaction-protocol]]).

## Purpose

Prove, before merge, that each changed detection fires on the scenarios that should trigger it and stays quiet on the ones that should not, using synthetic data in the sandbox workspace only.

## Triggers

| Event | Filter |
|---|---|
| `pull_request` to `main` | Paths: `detections/**`, `lab/scenarios/**`, `lab/tables/**`, `src/**` |
| `workflow_dispatch` | Optional input `detection`: one detection file; empty validates all |

Environment variables are not exposed to PRs from forks, so the gate only works for branches in this repository.

## Permissions

| Scope | Value | Why |
|---|---|---|
| `GITHUB_TOKEN` | `contents: read`, `id-token: write` | Checkout; mint the OIDC token for `azure/login` |
| Azure identity | Entra app via OIDC federation | No stored credential |
| Azure roles | **Monitoring Metrics Publisher** on the lab DCR; **Log Analytics Reader** on the sandbox workspace | Ingest synthetic events; query them back. Nothing else |
| Secrets used | optionally `TEAMS_WEBHOOK_URL` | Failure notification |

The runner also refuses to ingest into any workspace not on `LAB_SANDBOX_WORKSPACE_IDS` ([[lab/safety-controls]]).

## Environment and variables

Environment `lab-sandbox`, configured with required reviewers. Variables (none committed): `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `LAB_SANDBOX_WORKSPACE_IDS`, `LAB_WORKSPACE_ID`, `LAB_DCE_ENDPOINT`, `LAB_DCR_IMMUTABLE_ID`. Meanings: [[configuration]].

Because the job names an environment with required reviewers, **every run waits for approval**.

## Concurrency

Group `lab-sandbox`, `cancel-in-progress: false`. One run at a time, queued not cancelled, because two runs sharing one workspace would interleave their ingestion waits and produce false "did not fire" results.

## Jobs

### `validate`: validate detections in the sandbox (90 min)

1. Checkout with full history (needed for the diff), Python 3.13, `pip install -e .`.
2. `azure/login` with the OIDC variables.
3. **Select detections.** Writes `selected.txt`:
   - If the `detection` input is set: that file.
   - Else on a PR: changed rule folders from `git diff --name-only origin/<base>...HEAD -- detections/`; otherwise every rule that has a scenario.
   - If the list is empty (only a scenario, table or runner changed), **all** detections. A changed test can change any detection's verdict.
4. **Run lab validation.** For each selected file:

   ```text
   sentinel-lab validate-detection --detection <file> --scenarios-dir lab/scenarios \
     --report-dir lab/reports/validation --git-ref $GITHUB_SHA --verbose
   ```

   The loop does not stop at the first failure; it counts detections with a non-zero exit and fails the step if the count is above zero.
5. **Upload reports** (always) as the `validation-reports` artifact.

What the runner does per scenario: checks the detection's KQL with the safety check (refusing it before anything is ingested; see [[standards/kql-standards]]), generates synthetic events, ingests them, waits for them to become queryable, runs the rewritten query, and compares rows to the scenario's expectation.

### `notify`: failure notification (5 min)

Posts to Teams if `validate` failed and `TEAMS_WEBHOOK_URL` is set; otherwise exits quietly.

## Exit codes and what they mean

`validate-detection` exits with one of these. The loop treats **any non-zero** as a failure, so only `0` passes.

| Code | Meaning |
|---|---|
| 0 | Verdict `pass`: every expectation met and the assurance floor satisfied |
| 1 | The lab itself could not run: bad configuration, a required table with no sandbox mapping, a malformed file |
| 2 | Verdict `fail`: at least one expectation was not met (checked first) |
| 3 | Verdict `inconclusive`: a scenario errored before producing evidence (ingestion timeout, query failure, oversized result), **or** the detection has no scenarios, **or** it has fewer positive, negative or golden scenarios than its assurance level requires |
| 4 | Safety refusal: non-sandbox target, denied KQL construct, or a table not in `meta.yml` tables |

A new detection with no scenarios therefore fails the gate with exit 3. That is intended: an infrastructure problem or missing evidence is not evidence the detection works.

## Output

Each detection's report is rendered into the run summary and written to `lab/reports/validation/`. The `validation-reports` artifact holds the written files. The workflow does **not** commit them. Treat both as public: on a public repository anyone with a GitHub account can read the run and download the artifact, so reports must contain only synthetic data and generic text ([[lab/synthetic-data-standard]]).

## When it fails

| Symptom | Likely cause | Fix |
|---|---|---|
| Waiting indefinitely | Approval pending on `lab-sandbox` | A reviewer approves the run |
| Exit 2 (`fail`) | Detection missed a positive scenario, or fired on a negative | Read the report; fix the detection or contest the scenario per the protocol |
| Exit 3 (`inconclusive`) | A scenario errored, the detection has no scenarios, or it is below its assurance floor | Read the verdict reason at the top of the report; add scenarios or re-run for transient errors |
| Exit 4 | The KQL uses a table not in `meta.yml` tables, or a denied construct | Fix the query; see Safety checks in [[standards/kql-standards]] |
| Exit 1 | Configuration error, e.g. a `meta.yml` tables entry with no `lab/tables/*.json` | Add the table definition and redeploy `infra/` |
| `azure/login` fails | OIDC federation subject or variables wrong | See [[deployment]] |
| "Events did not become queryable" | Ingestion latency beyond the scenario timeout; recorded as an errored scenario, so exit 3 | Re-run; raise the scenario's `timeout_seconds` if it recurs |
| Fork PR fails at login | Variables are not exposed to forks | Push the branch to this repository |

Re-run from the Actions tab, or trigger by hand with the `detection` input to test one file.

## Known issues

- **Deleting a detection fails the gate.** `git diff --name-only` lists deleted files, so the runner is handed a path that no longer exists. Fix: add `--diff-filter=d` to that command.
- **Path-filtered.** Do not make it a required status check; see [[workflows/README|the overview]].
- The identity also appears to be reused by [[workflows/infra-whatif]], which needs rights this one should not have.

Related: [[workflows/README|Workflows overview]], [[lifecycle/03-validation-and-testing]], [[playbooks/dv-run-validation]].
