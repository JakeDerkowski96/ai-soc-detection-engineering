---
title: "Troubleshooting"
description: "Symptoms, causes, and fixes for the lab, CI, and dashboard."
type: runbook
status: draft
owner: human
tags:
  - runbook
updated: 2026-12-07
---
# Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Exit code 4 | Workspace not in allowlist or record missing markers | Check `LAB_SANDBOX_WORKSPACE_IDS`; do not bypass |
| `inconclusive`, `ingestion_latency` | Rows not queryable before timeout | Increase `ingestion_wait.timeout_seconds`; re-run |
| Ingestion 403 | Missing Monitoring Metrics Publisher on the DCR | Check role assignment and propagation delay |
| Ingestion 4xx on a table | Column not in DCR stream or table | Rebuild from `lab/tables/*.json`, redeploy |
| `git_ref` fails schema | All-digit SHA parsed as integer | Quote it: `git_ref: "0000000"` |
| Query returns nothing but rows exist | Table name used as identifier broke the rewrite | See [[standards/kql-standards]] |
| Dashboard shows sample data | Jira variables unset | Set `JIRA_*` or accept sample |
| Pages deploy skipped | Pages source not set to Actions | Settings, Pages |
| What-if output missing in run | Repo is public; full output withheld | Run locally or use a private repo |
