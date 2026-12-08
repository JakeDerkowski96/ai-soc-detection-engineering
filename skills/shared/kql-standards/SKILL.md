---
name: kql-standards
description: Apply and check KQL conventions for Sentinel detections: parameters, time filters, entities, lab-compatibility. Use when writing, reviewing, or validating detection queries.
---

# KQL standards

Full rules: `docs/standards/kql-standards.md`. Checklist:

1. Time filter first, using a `lookback` parameter.
2. Tunables are `let` parameters at the top and listed in the detection's `parameters` block.
3. Filter before `join`; smaller side on the left.
4. Prefer `has` over `contains`. The lab refuses `search`, `find`, wildcard `union`, `externaldata`, `workspace()`/`app()`/`resource()`/`cluster()`/`database()`/`table()`, `set`, and any table not in `required_tables`; see the Safety checks section of the full rules.
5. Project the mapped entity columns.
6. Table names appear only as data sources, never as columns, variables, or strings (the lab rewrites them textually).
7. No tenant, workspace, or user identifiers; use watchlists.
8. Treat `ResultType` as a string.
