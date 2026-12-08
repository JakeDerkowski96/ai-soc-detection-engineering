# infra/

Bicep for the detection-lab sandbox: per simulated tenant alias, a Log Analytics workspace with Sentinel onboarded, a data collection endpoint, custom tables, a data collection rule, and optional role assignments for the lab principal. Reference: `docs/lab/environment-iac.md`.

| Path | Contents |
|---|---|
| `main.bicep` | Resource-group-scope entry point; one module set per alias |
| `modules/workspace.bicep` | Workspace (local auth disabled) |
| `modules/sentinel-onboarding.bicep` | Sentinel onboarding state |
| `modules/ingestion.bicep` | DCE, tables (from `lab/tables/*.json`), DCR, role assignments |
| `parameters/sandbox.bicepparam` | Sandbox parameters; principal ID read from `LAB_INGEST_PRINCIPAL_ID` |

## Permissions

| Action | Least-privilege role | Scope | Reason |
|---|---|---|---|
| Deploy resources | Contributor | Sandbox resource group | Create workspace, DCE, DCR, tables |
| Create role assignments | User Access Administrator | Sandbox resource group | Contributor cannot assign roles; only needed when `LAB_INGEST_PRINCIPAL_ID` is set |
| Lab runtime ingestion | Monitoring Metrics Publisher | Each DCR | Logs Ingestion API |
| Lab runtime queries | Log Analytics Reader | Each sandbox workspace | Read run results |

## Usage

```bash
az bicep build --file infra/main.bicep          # lint and compile
az deployment group what-if -g <rg> -f infra/main.bicep -p infra/parameters/sandbox.bicepparam
az deployment group create  -g <rg> -f infra/main.bicep -p infra/parameters/sandbox.bicepparam
```

Read the what-if output before applying. Use the dedicated sandbox subscription; never production. Naming and tags follow CAF-style conventions (`<abbr>-<workload>-<alias>-<env>`); verify them against your organisation's standard.
