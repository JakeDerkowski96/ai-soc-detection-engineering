# skills/

Packaged instructions the TD and DV agents load before acting. Each skill is a folder with a `SKILL.md` (frontmatter `name`, `description`, then the instructions). They are short checklists that point to the full notes in `docs/`, so the vault stays the single source of truth.

| Folder | Used by | Skills |
|---|---|---|
| `shared/` | TD and DV | kql-standards, sentinel-table-catalog, detection-metadata, mitre-mapping, handoff-protocol, tenancy-awareness |
| `td/` | TD only | detection-authoring, detection-tuning, hunting-payload-triage |
| `dv/` | DV only | scenario-design, lab-operations, results-interpretation |

Ownership and change rules: `docs/agents/shared-kb-and-skills.md`. Skills change by PR with human approval.
