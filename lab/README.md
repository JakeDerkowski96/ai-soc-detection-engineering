# lab/

Everything the detection lab consumes and produces, apart from code (`src/sentinel_lab/`) and infrastructure (`infra/`).

| Folder | Contents | Owner |
|---|---|---|
| `tables/` | Sandbox table definitions (JSON); single source of truth for Bicep and the generator | Human |
| `scenarios/golden/` | Human-authored scenarios | Human |
| `scenarios/generated/` | DV-agent-authored scenarios | DV agent |
| `reports/validation/` | Validation reports (JSON, schema-valid) | DV agent |

Flow: scenarios plus a detection go through the runner, which writes a report. See `docs/lab/architecture.md`.
