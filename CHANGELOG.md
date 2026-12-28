# Changelog

All notable changes are recorded here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- **Breaking:** rules are folders under `detections/<type>/` (`rule.yml`, `query.kql`,
  `meta.yml`). `tenancy` and `required_tables` moved out of the rule; tier folders
  are gone. See ADR 0006.

### Added
- `sentinel-dac`: dependency check, workspace inventory, requirement-based plan,
  deployment with per-workspace parameter overrides, and drift detection.
- KQL syntax gate using Microsoft's parser; `deploy-detections` and `drift-detect`
  workflows.
- DET-0002 (emergency access sign-in, draft), password spray comparison queries,
  production readiness gates, and 30-day fire count and tuning guardrails for the TD skills.
- Initial scaffold: Obsidian knowledge base (`docs/`), TD and DV agent specs and
  interaction protocol, shared/TD/DV skills, JSON schemas, `sentinel_lab` Python
  package (generator, ingestion, runner, reports, CLI), sandbox Bicep, GitHub
  Actions workflows, and the GitHub Pages lab dashboard.
- KQL safety checks (`assert_query_safe`, `assert_row_cap`): the lab refuses queries
  that reach outside `required_tables` before ingesting anything, and treats an
  oversized result as an error instead of a verdict. See the Safety checks section of
  `docs/standards/kql-standards.md`.
