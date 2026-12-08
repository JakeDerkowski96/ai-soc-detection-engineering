---
title: "KQL standards"
description: "Rules for writing detection KQL so it is fast, tunable, testable in the lab, and readable."
type: standard
status: draft
owner: human
tags:
  - standards
  - kql
updated: 2026-12-07
---
# KQL standards

| Rule | Why |
|---|---|
| Filter on `TimeGenerated` first, using a `lookback` parameter | Cost and speed |
| Declare tunables as `let` parameters at the top | Tuning by override, not edit |
| Filter before `join`; keep the smaller side on the left | Performance and memory |
| Use `has` over `contains` where whole tokens suffice | Index use |
| `project` only needed columns early; always project the mapped entity columns | Cost and entity mapping |
| No `search`, no `find`, no wildcard `union` | Cost and unpredictability; enforced, see [Safety checks](#safety-checks) |
| Handle `ResultType` and similar codes as strings | Matches the schema |
| Never use a table name as a column, variable, or string literal | The lab rewrites table names textually ([[lab/ingestion-pipeline]]) |
| Comment non-obvious logic with *why* | Maintainability |
| No tenant, workspace, or user identifiers in the query | Portability; use watchlists |
| Deterministic output for the same input | Testability |

## Checklist for review

- [ ] Time filter first, parameterised window
- [ ] Parameters declared in the `parameters` block with defaults
- [ ] Entity columns projected and mapped
- [ ] No hardcoded identifiers; allowlists via watchlists
- [ ] Table names appear only as data sources
- [ ] Join sizes considered; filters applied before joins

## Safety checks

The lab refuses to run a query that reaches outside the tables its detection declares. The checks run in code (`sentinel_lab.safety`), not by review, and they apply to every query the lab sends, whether a human or the [[agents/td-agent|TD agent]] wrote it.

These checks are defence in depth. The boundary that matters is the identity: the lab runner holds Log Analytics Reader on the sandbox workspace only ([[lab/safety-controls]]). A query that slips past the checks still cannot read production.

| Control | Enforced by | On failure |
|---|---|---|
| Time bound | The `timespan` passed on every API call (hard limit). The `TimeGenerated` filter is a review checklist item above, not a code check | The API clamps the window |
| Denied constructs | `assert_query_safe`, before ingestion and again on the rewritten query | `SafetyError`; the run stops, nothing is ingested |
| Table allow-list | `assert_query_safe`, against the detection's `required_tables` (and the sandbox names after the rewrite) | `SafetyError` |
| Row cap | `assert_row_cap`, 10,000 rows | The scenario is an `error`, never a verdict. Results are not truncated, because a cut-down result makes a noisy detection look quiet |
| Query timeout | **Not enforced yet.** The query call sets no server timeout | n/a |
| Cost ceiling | **Not enforced.** Log Analytics does not bill analytics-tier queries per scan. Revisit if a lab table moves to a Basic or Auxiliary plan | n/a |

### Denied constructs

| Construct | Why |
|---|---|
| `externaldata`, `external_data` | Reads from an outside URL |
| `workspace()`, `app()`, `resource()`, `cluster()`, `database()` | Reaches another workspace, so breaks [[multitenancy/data-boundaries]] |
| `table()` | Names a table at run time, bypassing the allow-list |
| `search`, `find` | Scan unrelated tables |
| Wildcard `union` operands (`union *`, `union Sign*`) | Same, and unpredictable cost |
| `set` statements | Can change query limits such as truncation |
| Leading `.` (management commands) | Not queries; the Log Analytics query API does not run them, but refuse them anyway |
| `evaluate` with any plugin except `bag_unpack` and `pivot` | Other plugins take table arguments the check cannot see. Add a plugin to the list only after confirming it takes no table argument |
| A table at a pipeline source position that is not in `required_tables` or bound by `let` | The allow-list |
| Bracket-quoted names (`['T']`) at a source position | Would hide a table name from the check |

Anything the check cannot tokenise (an unterminated string, unbalanced brackets, an empty query) is refused. Failing open here would let code hide inside a malformed string.

### Limits of the check

It is a token heuristic, not a KQL parser. Know what it does not do:

- It does not expand saved functions, so a function that reads another table is invisible to it. The sandbox workspace has none; keep it that way.
- It finds table references by position (start of a statement, after `let x =`, a parenthesised subquery, `join`/`union` operands). A reference in an unusual position can be missed, and a bare column name in a source position can be flagged. The first is why the sandbox identity stays the real boundary. The second is fixed by binding the value with `let`.
- It matches names case-sensitively against `required_tables`, as KQL does for tables.

Tests: `tests/test_kql_safety.py`. When you find a query that should have been refused, add it there first.
