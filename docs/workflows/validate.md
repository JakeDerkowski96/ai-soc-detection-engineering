---
title: "validate workflow"
description: "The required PR check: Python lint, types, security and tests; schema and docs-index checks; Bicep lint; secret scan; failure notification."
type: reference
status: draft
owner: human
tags:
  - workflows
  - ci
updated: 2026-12-09
---
# `validate`

File: `.github/workflows/validate.yml`. The required status check. It uses no cloud credentials.

## Purpose

Fail a pull request early, and cheaply, for anything wrong that does not need the sandbox: style, types, insecure code, broken tests, malformed detections or scenarios, a stale docs index, Bicep that does not compile, or a committed secret.

## Triggers

| Event | Filter |
|---|---|
| `pull_request` | Base branch `main` |
| `push` | Branch `main` |

No path filter, so it runs on every change. A newer push to the same ref cancels the run in progress (`concurrency: validate-<ref>`).

## Permissions

| Scope | Value | Why |
|---|---|---|
| `GITHUB_TOKEN` | `contents: read` | Checkout only |
| Azure identity | none | No `azure/login` step |
| Secrets used | `GITHUB_TOKEN`, optionally `TEAMS_WEBHOOK_URL` | gitleaks needs the token; the webhook is for notifications |

## Jobs

All five jobs run in parallel except `notify`, which waits for the other four.

### `python`: lint, types, security, tests (15 min)

Installs `.[dev]` on Python 3.13, then runs five checks. Each step has `continue-on-error`, so **all five always run** and you see every failure in one pass. A final `Summary` step writes a results table to the run summary and fails the job if any check was not `success`.

| Check | Command | Catches |
|---|---|---|
| ruff check | `ruff check .` | Lint (E, F, I, B, UP, S, SIM rules) |
| ruff format | `ruff format --check .` | Formatting |
| mypy | `mypy` | Types, strict mode |
| bandit | `bandit -q -r src scripts` | Insecure patterns |
| pytest | `pytest --cov=sentinel_lab --cov-report=term-missing` | Test failures, coverage gaps |

### `content`: schemas, docs index, site build (10 min)

Installs the package only (no dev extras). Same run-everything-then-summarise pattern.

| Check | Command | Catches |
|---|---|---|
| KQL syntax (separate `kql` job) | `scripts/Test-KqlSyntax.ps1` | A `.kql` file Microsoft's parser rejects |
| Dependencies | `sentinel-dac check` | `meta.yml` that disagrees with the query |
| Detections | `sentinel-lab validate --kind detection detections/` | A detection that breaks `schemas/detection.schema.json` |
| Scenarios | `sentinel-lab validate --kind scenario lab/scenarios/` | A bad scenario |
| Hunting payloads | `sentinel-lab validate --kind hunting-payload queues/new-detections/` | A bad queue item |
| Docs index | `python scripts/build_docs_index.py --check` | `docs/README.md` out of date |
| Site build | `python scripts/build_site_data.py` | The dashboard data cannot be built |

This job checks **shape only**. It does not run the KQL safety check or any scenario; that happens in [[workflows/lab-validation]].

### `iac`: Bicep lint and Checkov (10 min)

| Check | Blocking? | Notes |
|---|---|---|
| `az bicep build` on `infra/main.bicep` and `build-params` on the sandbox parameters | Yes | The job fails if either does not compile |
| `checkov -d infra --framework bicep --soft-fail` | **No** | Soft-fail is on while first findings are triaged. The row in the run summary shows `success` even when Checkov reports findings; read the step log |

Remove `--soft-fail` once the findings are triaged to make Checkov blocking.

### `secrets`: gitleaks (10 min)

Full-history checkout (`fetch-depth: 0`), then `gitleaks/gitleaks-action`. No summary table; read the job result. The action is free for personal accounts and needs a licence key for organisations.

### `notify`: failure notification (5 min)

Runs only if another job failed (`if: always() && contains(needs.*.result, 'failure')`). Posts an adaptive card to Microsoft Teams with the repo, branch, actor, per-job results and a run link. If `TEAMS_WEBHOOK_URL` is not set it prints a message and exits successfully, so the notification never fails a run. A cancelled job does not count as a failure.

## Reproduce locally

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && bandit -q -r src scripts && pytest --cov=sentinel_lab
sentinel-lab validate --kind detection detections/
python scripts/build_docs_index.py --check     # rerun without --check to fix
```

## When it fails

| Symptom | Likely cause | Fix |
|---|---|---|
| `docs index is stale` | A note was added, renamed or had its title, status or description changed | Run `python scripts/build_docs_index.py` and commit `docs/README.md` |
| `ruff format` fails | Unformatted code | `ruff format .` |
| `detections match schema` fails | Missing field or bad value in a detection | Run `sentinel-lab validate --kind detection <file>` for the exact path and message |
| `bicep build` fails | Bicep syntax or parameter-file error | `az bicep build --file infra/main.bicep` locally |
| gitleaks fails | A secret-shaped string in the diff or history | Remove it, rotate the credential, and note that history rewrites are needed for a pushed secret |

Re-run from the Actions tab (**Re-run failed jobs**) once fixed; pushing a new commit also re-runs.

## Notes and limits

- Actions are referenced by tag with `TODO(pin)`; pin them per [[operations]].
- The branch-protection check names are the job names above; see [[workflows/README|the overview]].
- `iac` downloads Bicep at run time, so it needs network access to Microsoft.

Related: [[workflows/README|Workflows overview]], [[standards/quality-assurance]]. Contribution rules are in `CONTRIBUTING.md` at the repository root.
