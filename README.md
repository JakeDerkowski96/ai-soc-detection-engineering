# ai-soc-detection-engineering

Detection engineering for a multitenant Microsoft Sentinel estate, run by two AI agents under human governance: a **TD agent** that creates and tunes detections as code, and a **DV agent** that owns a sandboxed detection lab and independently validates every change. Includes an Obsidian knowledge base, a Python lab runner, Bicep infrastructure, GitHub Actions, and a GitHub Pages dashboard.

> Status: scaffold. The lab code is unit-tested but has not yet run against a live workspace. See the dashboard's build progress.

## What's here

| Path | Contents | Why it exists at the top level |
|---|---|---|
| `docs/` | Obsidian vault: the shared knowledge base | Standard |
| `src/`, `tests/`, `infra/`, `scripts/`, `examples/`, `.github/` | Code, tests, Bicep, operational scripts, examples, CI | Standard |
| `detections/` | Detections as code, by rule type; `meta.yml` decides where each deploys | The product of the TD agent; reviewed like source |
| `lab/` | Table catalog, scenarios, validation reports | Data the lab runs on and produces; owned by different parties than `src/` |
| `queues/` | Hunting payloads waiting for triage | Work items the TD agent consumes |
| `schemas/` | JSON Schemas for every contract | Contracts shared by agents, CI, and the runner |
| `skills/` | Packaged agent skills (shared, TD, DV) | Loaded by agents; separate from human-facing docs |
| `site/` | GitHub Pages dashboard | Static front end, built by CI |

Every folder has a README. Start with [docs/README.md](docs/README.md).

## Prerequisites

- Python 3.11+, Azure CLI with Bicep, Git
- A dedicated **sandbox** Azure subscription or resource group (never production)
- GitHub repository with Actions; optionally Jira Cloud for the tuning queue

## Permissions

| Who | Role | Scope | Reason |
|---|---|---|---|
| Deploying human or pipeline | Contributor (+ User Access Administrator for role assignments) | Sandbox resource group | Deploy `infra/` |
| Lab runner | Monitoring Metrics Publisher; Log Analytics Reader | DCR; sandbox workspace | Ingest and query synthetic data |
| Detection inventory and drift | Microsoft Sentinel Reader | Each target resource group | Read tables, watchlists, rules |
| Detection deployment | Microsoft Sentinel Contributor | Each target resource group | Create and update analytics rules |
| Actions | OIDC federated identity, `permissions:` set per workflow | Environments `lab-sandbox`, `lab-sandbox-deploy` | No stored Azure secrets |
| Jira sync | Read-only API token | Project(s) in `JIRA_JQL` | Dashboard tuning queue |

Details: [infra/README.md](infra/README.md), [docs/configuration.md](docs/configuration.md).

## Usage

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env                       # fill with sandbox values; never commit
pytest && ruff check . && mypy
sentinel-dac check
sentinel-lab validate --kind detection detections/
sentinel-lab validate-detection --detection detections/scheduled/DET-0001-password-spray-success \
  --scenarios-dir lab/scenarios --dry-run
```

Deploy the sandbox and wire GitHub: [docs/deployment.md](docs/deployment.md).

## Deploying detections

Each rule's `meta.yml` states what a workspace needs; `sentinel-dac` deploys it only where that is true. See [docs/detection-deployment.md](docs/detection-deployment.md). Some parts are adapted from other projects: see [NOTICE](NOTICE).

## Documentation

| Start here | |
|---|---|
| [docs/00-overview/README.md](docs/00-overview/README.md) | Scope, goals, glossary |
| [docs/agents/README.md](docs/agents/README.md) | TD and DV agents and their protocol |
| [docs/lab/README.md](docs/lab/README.md) | The detection lab |
| [docs/architecture.md](docs/architecture.md) | System overview |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md): Conventional Commits, `<type>/<kebab>` branches, squash merge, PR template. The repo is public-by-default portfolio work: generic patterns only, no environment identifiers.

## License

MIT, see [LICENSE](LICENSE).
