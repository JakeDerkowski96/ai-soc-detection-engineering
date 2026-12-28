"""Compare deployed rules with the repository and optionally absorb portal edits.

Required permissions: Microsoft Sentinel Reader (reads the inventory snapshot only;
absorbing writes local files).

The compared fields follow noodlemctwoodle/Sentinel-As-Code (Apache-2.0); shapes
such as entity mappings are not compared because they differ between API versions.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any

from sentinel_dac.deploy import rule_body
from sentinel_dac.planner import DEPLOYABLE_STATUSES, DEPLOYABLE_TYPES, effective, resource_id
from sentinel_lab.exceptions import ConfigError
from sentinel_lab.rules import QUERY_FILE, RULE_FILE, Rule

log = logging.getLogger(__name__)

_COMPARED = (
    "query",
    "severity",
    "displayName",
    "queryFrequency",
    "queryPeriod",
    "triggerOperator",
    "triggerThreshold",
)


@dataclass(frozen=True)
class Drift:
    """One differing field of one deployed rule."""

    rule_id: str
    workspace: str
    field: str
    repo: Any
    deployed: Any


def _normalise(value: Any) -> Any:
    return " ".join(value.split()) if isinstance(value, str) else value


def find_drift(rules: list[Rule], inventory: dict[str, Any]) -> list[Drift]:
    """Return every difference between deployable rules and what is deployed."""
    drifts: list[Drift] = []
    for workspace in inventory["workspaces"]:
        deployed_rules = workspace.get("rules", {})
        for rule in rules:
            if rule.type not in DEPLOYABLE_TYPES or rule.spec["status"] not in DEPLOYABLE_STATUSES:
                continue
            live = deployed_rules.get(resource_id(rule.id))
            if live is None:
                continue
            expected = rule_body(effective(rule, workspace["alias"]))[0]["properties"]
            for name in _COMPARED:
                if name in expected and _normalise(expected[name]) != _normalise(live.get(name)):
                    drifts.append(
                        Drift(rule.id, workspace["alias"], name, expected[name], live.get(name))
                    )
    return drifts


def _set_scalar(text: str, key: str, value: str, indent: str = "") -> str:
    pattern = re.compile(rf"^{indent}{key}:[^\n]*$", re.MULTILINE)
    text, count = pattern.subn(lambda _: f"{indent}{key}: {value}", text)
    if count != 1:
        raise ConfigError(f"Cannot rewrite '{key}' in {RULE_FILE}: found {count} lines.")
    return text


def absorb(rule: Rule, drifts: list[Drift]) -> None:
    """Write one workspace's portal edits back into the rule folder.

    The patch version is bumped and status returns to ``validating``, because a
    portal edit has not been through the lab.

    Args:
        rule: The drifted rule.
        drifts: Its differences from a single workspace.

    Raises:
        ConfigError: If that workspace has parameter or severity overrides for a
            drifted field, since writing the value back would apply it everywhere.
    """
    aliases = {d.workspace for d in drifts}
    if len(aliases) != 1:
        raise ConfigError("Absorb one workspace at a time.")
    override = rule.meta["deployment"].get("overrides", {}).get(aliases.pop(), {})
    changed = {d.field: d.deployed for d in drifts}
    if ("query" in changed and override.get("parameters")) or (
        "severity" in changed and "severity" in override
    ):
        raise ConfigError(f"{rule.id}: this workspace has overrides; merge the change by hand.")

    spec_path = rule.path / RULE_FILE
    text = spec_path.read_text(encoding="utf-8")
    if "severity" in changed:
        text = _set_scalar(text, "severity", str(changed["severity"]).lower())
    if "displayName" in changed:
        text = _set_scalar(text, "name", json.dumps(str(changed["displayName"])))
    for field, key, indent in (
        ("queryFrequency", "query_frequency", "  "),
        ("queryPeriod", "query_period", "  "),
        ("triggerOperator", "operator", "  "),
        ("triggerThreshold", "threshold", "  "),
    ):
        if field in changed:
            text = _set_scalar(text, key, str(changed[field]), indent)
    major, minor, patch = rule.spec["version"].split(".")
    text = _set_scalar(text, "version", f"{major}.{minor}.{int(patch) + 1}")
    text = _set_scalar(text, "status", "validating")
    spec_path.write_text(text, encoding="utf-8", newline="\n")
    if "query" in changed:
        query = str(changed["query"]).replace("\r\n", "\n").rstrip("\n") + "\n"
        (rule.path / QUERY_FILE).write_text(query, encoding="utf-8", newline="\n")
    log.info("absorbed %s into %s", ", ".join(sorted(changed)), rule.path)
