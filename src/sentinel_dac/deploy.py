"""Turn a plan into Sentinel analytics rules.

Required permissions: Microsoft Sentinel Contributor on each target resource group.

Nothing is ever deleted: a rule that no longer qualifies is reported as stale.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

from sentinel_dac.azure import RULES_API, RULES_PREVIEW_API, AzureClient, sentinel_url
from sentinel_dac.planner import Decision, effective, fingerprint, resource_id
from sentinel_lab.exceptions import ConfigError, LabError
from sentinel_lab.rules import Rule

log = logging.getLogger(__name__)


def rule_body(settings: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """Build the ARM request body and choose the API version.

    Args:
        settings: Output of planner.effective.

    Returns:
        (body, api_version).
    """
    techniques = settings["techniques"]
    props: dict[str, Any] = {
        "displayName": settings["name"],
        "description": settings["description"].strip(),
        "severity": settings["severity"].capitalize(),
        "enabled": settings["enabled"],
        "query": settings["query"],
        "tactics": settings["tactics"],
        "techniques": sorted({t.split(".")[0] for t in techniques}),
        "suppressionEnabled": False,
        "suppressionDuration": "PT5H",
    }
    subs = sorted(t for t in techniques if "." in t)
    if subs:
        props["subTechniques"] = subs
    if settings["type"] == "scheduled":
        props.update(
            queryFrequency=settings["schedule"]["query_frequency"],
            queryPeriod=settings["schedule"]["query_period"],
            triggerOperator=settings["trigger"]["operator"],
            triggerThreshold=settings["trigger"]["threshold"],
        )
    if settings.get("entity_mappings"):
        props["entityMappings"] = [
            {
                "entityType": m["entity_type"],
                "fieldMappings": [
                    {"identifier": i["identifier"], "columnName": i["column_name"]}
                    for i in m["identifiers"]
                ],
            }
            for m in settings["entity_mappings"]
        ]
    kind = "NRT" if settings["type"] == "nrt" else "Scheduled"
    version = RULES_PREVIEW_API if subs or kind == "NRT" else RULES_API
    return {"kind": kind, "properties": props}, version


def apply_plan(
    client: AzureClient | None,
    plan: Sequence[Decision],
    rules: list[Rule],
    targets: list[dict[str, Any]],
    *,
    dry_run: bool,
) -> tuple[int, int]:
    """Deploy every ``deploy`` decision.

    Args:
        client: Azure client; may be None for a dry run.
        plan: Reviewed decisions.
        rules: Rules as currently checked out.
        targets: Entries from the targets file.
        dry_run: Report only.

    Returns:
        (deployed or would deploy, failed).

    Raises:
        ConfigError: If the plan no longer matches the repository or targets. All
            entries are checked before anything is written.
    """
    by_id = {r.id: r for r in rules}
    by_alias = {t["alias"]: t for t in targets}
    wanted = [d for d in plan if d.action == "deploy"]
    for decision in wanted:
        rule = by_id.get(decision.rule_id)
        if rule is None or decision.workspace not in by_alias:
            raise ConfigError(f"Plan refers to unknown {decision.rule_id}/{decision.workspace}.")
        if fingerprint(rule, decision.workspace) != decision.fingerprint:
            raise ConfigError(f"{rule.id} changed since the plan was made; plan again.")

    done = failed = 0
    for decision in wanted:
        settings = effective(by_id[decision.rule_id], decision.workspace)
        body, version = rule_body(settings)
        label = f"{decision.rule_id} -> {decision.workspace}"
        if dry_run:
            log.info("[dry-run] would deploy %s (api %s)", label, version)
            done += 1
            continue
        if client is None:
            raise ConfigError("A client is required unless dry_run is set.")
        url = sentinel_url(
            by_alias[decision.workspace],
            f"alertRules/{resource_id(decision.rule_id)}",
            version,
        )
        try:
            client.request("PUT", url, body)
        except LabError as exc:
            log.error("FAILED %s: %s", label, exc)
            failed += 1
        else:
            log.info("deployed %s", label)
            done += 1
    return done, failed
