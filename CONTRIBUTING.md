# Contributing

## Portable-repo rule

This repository is meant to be cloned into any organization's environment. It
contains **generic, independently authored patterns only**. Never commit:

- employer-specific detections, tenant or customer names, or proprietary process
- tenant, subscription, workspace, or resource IDs, real hostnames, or user
  principal names (all synthetic data uses reserved example domains such as
  `contoso.test`)
- anything derived from an employer's internal systems

The sandbox only ever receives synthetic events. See
[docs/lab/safety-controls.md](docs/lab/safety-controls.md).

## Workflow

1. Branch from `main`: `<type>/<short-kebab-description>` where type is one of
   `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `infra`.
2. Commit with [Conventional Commits](https://www.conventionalcommits.org/):
   `type(scope): imperative subject` (72 chars max). Non-trivial changes need a
   body explaining *why*.
3. Open a PR with: what changed, why, how it was verified, permissions impact,
   breaking changes. Squash merge only.
4. CI (`validate.yml`) must pass. Changes under `detections/` also run the lab
   validation gate (`lab-validation.yml`).

## Who edits what

Path ownership is part of the design (separation of duties between the TD and
DV agents). The table lives in
[docs/agents/shared-kb-and-skills.md](docs/agents/shared-kb-and-skills.md) and
is enforced through `.github/CODEOWNERS`.

## Local setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest && sentinel-dac check
```
