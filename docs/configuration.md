---
title: "Configuration reference"
description: "Every environment variable and where it is set."
type: reference
status: draft
owner: human
tags:
  - reference
  - config
updated: 2026-12-28
---
# Configuration reference

Copy `.env.example` to `.env` for local use (gitignored). In Actions, identifiers are **environment secrets** so public logs mask them. None belong in the repo.

| Environment | Secrets |
|---|---|
| `lab-sandbox` | `AZURE_*`, `LAB_*` |
| `lab-sandbox-deploy` | `AZURE_*`, `LAB_RESOURCE_GROUP`, `LAB_INGEST_PRINCIPAL_ID` |
| `sentinel-read`, `sentinel-deploy` | `AZURE_*`, `SENTINEL_TARGETS` |

`TEAMS_WEBHOOK_URL` is an optional repository secret.

| Variable | Purpose | Kind |
|---|---|---|
| `LAB_SANDBOX_WORKSPACE_IDS` | Comma-separated allowlist of sandbox workspace IDs | **Secret** |
| `LAB_WORKSPACE_ID` | Workspace to ingest into and query; must be in the allowlist | **Secret** |
| `LAB_DCE_ENDPOINT` | Data collection endpoint URL | **Secret** |
| `LAB_DCR_IMMUTABLE_ID` | DCR immutable ID | **Secret** |
| `LAB_MAX_EVENTS` | Per-scenario event cap (default 20000) | Variable |
| `LAB_TABLES_DIR`, `LAB_SCHEMAS_DIR` | Override catalog and schema locations | Variable |
| `LAB_INGEST_PRINCIPAL_ID` | Object ID for Bicep role assignments | **Secret** |
| `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_JQL` | Jira sync target and query | Variable |
| `JIRA_API_TOKEN` | Jira API token | **Secret** |
| `PAGES_TENANT_SALT` | Salt for tenant aliasing on the dashboard | **Secret** |

Azure authentication uses `DefaultAzureCredential`: Azure CLI locally, OIDC in Actions. No client secrets.
