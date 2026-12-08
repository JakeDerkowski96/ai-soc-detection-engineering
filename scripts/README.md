# scripts/

Operational scripts, run locally or by workflows. Each has a header block, `--help`, and clear exit codes.

| Script | Does | Used by |
|---|---|---|
| `sync_jira.py` | Pull Jira items (allowlisted fields, tenant aliasing) into `build/` | `pages` workflow |
| `build_site_data.py` | Assemble dashboard JSON and copy `site/` to `build/site/` | `pages` workflow |
| `build_docs_index.py` | Regenerate (or `--check`) the vault index in `docs/README.md` | `validate` workflow |

Reasoning for a top-level `scripts/` directory: these are operational, not part of the importable `sentinel_lab` package.
