---
title: "Deployment guide"
description: "How to stand up the lab, wire GitHub, and publish the dashboard, in order."
type: runbook
status: draft
owner: human
tags:
  - runbook
updated: 2026-12-07
---
# Deployment guide

1. **Create the repo** and push. Replace `@OWNER` in `.github/CODEOWNERS`.
2. **Sandbox infra:** follow [[lab/environment-iac]]. Record outputs as GitHub environment variables (see [[configuration]]), never in files.
3. **OIDC:** create an Entra app registration with federated credentials for the `lab-sandbox` and `lab-sandbox-deploy` environments. Grant the roles in `infra/README.md`. Store client, tenant, and subscription IDs as environment variables.
4. **Environments:** `lab-sandbox` (validation), `lab-sandbox-deploy` (required reviewer for infrastructure apply).
5. **Branch protection:** require `validate` and, for detection paths, `lab-validation`.
6. **Pages:** Settings, Pages, source "GitHub Actions". Pages sites are public; read [[decisions/0005-pages-data-sanitization]].
7. **Jira (optional):** set `JIRA_*` variables and the API token secret; otherwise the dashboard uses sample data.
8. **Pin actions** to commit SHAs ([[operations#Pin GitHub Actions]]).
9. **First live run:** run `sentinel-lab validate-detection` for DET-0001 and compare against expectations; update the build progress file.
