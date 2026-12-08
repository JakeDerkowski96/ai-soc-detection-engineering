# Changelog

All notable changes are recorded here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Initial scaffold: Obsidian knowledge base (`docs/`), TD and DV agent specs and
  interaction protocol, shared/TD/DV skills, JSON schemas, `sentinel_lab` Python
  package (generator, ingestion, runner, reports, CLI), sandbox Bicep, GitHub
  Actions workflows, and the GitHub Pages lab dashboard.
- KQL safety checks (`assert_query_safe`, `assert_row_cap`): the lab refuses queries
  that reach outside `required_tables` before ingesting anything, and treats an
  oversized result as an error instead of a verdict. See the Safety checks section of
  `docs/standards/kql-standards.md`.
