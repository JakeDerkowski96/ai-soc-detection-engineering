---
title: "pages workflow"
description: "Builds the lab dashboard from the repo and an optional Jira tuning queue, and publishes it to GitHub Pages every six hours and on relevant pushes."
type: reference
status: draft
owner: human
tags:
  - workflows
  - dashboard
updated: 2026-12-09
---
# `pages`

File: `.github/workflows/pages.yml`. Publishes the static dashboard in `site/`. It uses no Azure credentials.

## Purpose

Keep the dashboard current: build progress, new detections waiting in the queue, validation runs, and (optionally) the Jira tuning queue.

## Triggers

| Event | Filter |
|---|---|
| `push` to `main` | Paths: `site/**`, `queues/**`, `detections/**`, `lab/**`, `docs/**`, `schemas/**`, `scripts/**` |
| `schedule` | `17 */6 * * *` (every six hours, at minute 17), to refresh the Jira queue |
| `workflow_dispatch` | None |

## Permissions

| Scope | Value | Why |
|---|---|---|
| `GITHUB_TOKEN` (workflow) | `contents: read` | Checkout |
| `GITHUB_TOKEN` (`deploy` job) | `pages: write`, `id-token: write` | Publish to Pages; Pages deployment OIDC |
| Azure identity | none | |
| Secrets | `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_ALIAS_SALT` (all optional) | Jira sync and tenant aliasing |
| Variables | `JIRA_BASE_URL`, `JIRA_JQL`, `JIRA_REDACT_TENANTS` (default `true`) | Jira sync |

Use a **read-only** Jira token scoped to Browse projects on the tuning project only.

## Concurrency

Group `pages`, `cancel-in-progress: false`. Deployments queue.

## Jobs

### `build` (10 min)

1. Checkout, Python 3.13, `pip install -e .`.
2. **Sync Jira tuning queue:** `python scripts/sync_jira.py --out build/data/tuning-queue.json`. Skips cleanly when Jira is not configured. Without `JIRA_JQL` the site shows clearly labelled **sample data** from `site/data/sample/`.
3. **Build site:** `python scripts/build_site_data.py --out build/site --data-dir build/data`. Reads detections, queue items and validation reports from the repo and writes the static site.
4. **Summary:** a table of the data sources (tuning queue source, number of new detections, number of validation reports).
5. `configure-pages`, then `upload-pages-artifact` from `build/site`.

### `deploy` (10 min, environment `github-pages`)

`actions/deploy-pages`. The environment URL is the published site address.

## Required setup

- **Settings > Pages > Source = GitHub Actions**, once.
- Optional Jira secrets and variables as above.

## What gets published, and who can see it

**GitHub Pages sites are public** even for private repositories, unless your plan supports private Pages. Everything the build puts in `build/site` is world-readable. Tenant names are replaced with stable aliases by default (`JIRA_REDACT_TENANTS=true`). Review what you publish; the reasoning is in [[decisions/0005-pages-data-sanitization]].

## When it fails

| Symptom | Likely cause | Fix |
|---|---|---|
| `deploy` fails with a Pages error | Pages source not set to GitHub Actions | Settings > Pages |
| Site shows "sample data" | `JIRA_JQL` not set | Set it, or accept the sample |
| `sync_jira` fails | Bad token, wrong base URL, or JQL error | Run `python scripts/sync_jira.py --dry-run -v` locally with the same values |
| Dashboard stops refreshing | Scheduled workflows are disabled after 60 days without repo activity on public repos | Push a commit or re-enable under Actions |
| Build step fails | A malformed report or detection | `python scripts/build_site_data.py -v` locally |

## Warnings

- **`JIRA_ALIAS_SALT` is undocumented elsewhere.** `scripts/sync_jira.py` reads it, but it is not in the workflow's header comment, `.env.example` or [[configuration]]. When it is unset, tenant aliases are computed with an empty salt and so are guessable by anyone who knows a tenant name. Set it to a long random value and add it to [[configuration]].
- **Scheduled runs only fire from the default branch.**

Related: [[workflows/README|Workflows overview]], [[deployment]], [[operations]].
