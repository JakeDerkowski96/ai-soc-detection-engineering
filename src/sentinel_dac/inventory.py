"""Snapshot what each target workspace actually has.

Required permissions: Microsoft Sentinel Reader on each workspace's resource group.

Only what the rules ask about is queried. Any failure marks the whole workspace
unavailable, so a permissions or network problem is never read as "not present".
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from sentinel_dac.azure import (
    RULES_API,
    RULES_PREVIEW_API,
    SEARCHES_API,
    TABLES_API,
    AzureClient,
    sentinel_url,
    workspace_url,
)
from sentinel_lab.exceptions import LabError
from sentinel_lab.rules import Rule

log = logging.getLogger(__name__)


def _tables(client: AzureClient, target: dict[str, Any], wanted: set[str]) -> dict[str, Any]:
    url = f"{workspace_url(target)}/tables?api-version={TABLES_API}"
    found: dict[str, Any] = {}
    for item in client.list_all(url):
        if item["name"] not in wanted:
            continue
        schema = item.get("properties", {}).get("schema", {})
        columns = [*schema.get("standardColumns", []), *schema.get("columns", [])]
        found[item["name"]] = {
            "columns": sorted({c["name"] for c in columns} | {"TimeGenerated"}),
            "last_seen": None,
        }
    if found:
        # Names come from the schema-validated meta.yml, so they are safe to embed.
        names = ", ".join(f'"{n}"' for n in sorted(found))
        kql = (
            f"Usage | where TimeGenerated > ago(90d) | where DataType in ({names}) "
            "| summarize LastSeen = max(TimeGenerated) by DataType"
        )
        for row in client.query(target["workspace_id"], kql):
            found[row["DataType"]]["last_seen"] = row["LastSeen"].replace("Z", "+00:00")
    return found


def _watchlists(client: AzureClient, target: dict[str, Any], wanted: set[str]) -> dict[str, Any]:
    if not wanted:
        return {}
    found: dict[str, Any] = {}
    for item in client.list_all(sentinel_url(target, "watchlists", RULES_API)):
        props = item.get("properties", {})
        alias = props.get("watchlistAlias")
        if alias not in wanted:
            continue
        rows = client.query(target["workspace_id"], f"_GetWatchlist('{alias}') | count")
        found[alias] = {"search_key": props.get("itemsSearchKey"), "items": rows[0]["Count"]}
    return found


def _functions(client: AzureClient, target: dict[str, Any], wanted: set[str]) -> list[str]:
    if not wanted:
        return []
    url = f"{workspace_url(target)}/savedSearches?api-version={SEARCHES_API}"
    aliases = {i.get("properties", {}).get("functionAlias") for i in client.list_all(url)}
    return sorted(wanted & {a for a in aliases if a})


def _rules(client: AzureClient, target: dict[str, Any]) -> dict[str, Any]:
    # The preview version is needed for NRT rules to appear in the list.
    items = client.list_all(sentinel_url(target, "alertRules", RULES_PREVIEW_API))
    return {i["name"]: {**i.get("properties", {}), "kind": i.get("kind")} for i in items}


def collect(
    client: AzureClient, targets: list[dict[str, Any]], rules: list[Rule]
) -> dict[str, Any]:
    """Inventory every target.

    Args:
        client: Azure client.
        targets: Entries from the targets file.
        rules: Rules whose requirements decide what to look for.

    Returns:
        A JSON-serialisable snapshot. It holds no subscription or workspace ids.
    """
    requires = [r.meta["requires"] for r in rules]
    tables = {t["name"] for q in requires for t in q["tables"]}
    watchlists = {w["alias"] for q in requires for w in q.get("watchlists", [])}
    functions = {f for q in requires for f in q.get("functions", [])}

    workspaces = []
    for target in targets:
        entry: dict[str, Any] = {"alias": target["alias"], "tags": target.get("tags", [])}
        try:
            entry.update(
                tables=_tables(client, target, tables),
                watchlists=_watchlists(client, target, watchlists),
                functions=_functions(client, target, functions),
                rules=_rules(client, target),
            )
        except (LabError, KeyError) as exc:
            log.error("Workspace %s could not be read: %s", target["alias"], exc)
            # Error text can embed resource ids, so it stays in the log only.
            entry["error"] = f"inventory failed ({type(exc).__name__}); see the log"
        workspaces.append(entry)
    return {"collected_at": datetime.now(UTC).isoformat(), "workspaces": workspaces}
