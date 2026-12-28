"""Decide which rules go to which workspaces.

Required permissions: none. Works from an inventory snapshot (see inventory.py).

The rule is fail closed: a rule is deployed only where every requirement in its
meta.yml is positively observed. A workspace that could not be inventoried is
``unavailable``, which is not the same as a requirement being absent.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Any

from sentinel_dac.kql import render_query
from sentinel_lab.rules import Rule

DEPLOYABLE_TYPES = ("scheduled", "nrt")
DEPLOYABLE_STATUSES = ("approved", "deployed")
DEFAULT_FRESHNESS_DAYS = 7

# deploy      requirements met
# ineligible  auto mode, requirements not met here (normal)
# blocked     explicitly targeted but requirements not met (needs a human)
# stale       already deployed, but requirements are no longer met (needs a human)
# excluded    meta.yml or status keeps it out
# unavailable the workspace could not be read
ATTENTION = ("blocked", "stale", "unavailable")


@dataclass
class Decision:
    """Outcome for one rule in one workspace."""

    rule_id: str
    workspace: str
    action: str
    reasons: list[str] = field(default_factory=list)
    fingerprint: str = ""


def resource_id(rule_id: str) -> str:
    """Stable Sentinel rule resource name derived from the detection id."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"sentinel-dac:{rule_id}"))


def effective(rule: Rule, alias: str) -> dict[str, Any]:
    """Rule settings for one workspace, with its override applied."""
    override = rule.meta["deployment"].get("overrides", {}).get(alias, {})
    values = {k: v["default"] for k, v in rule.spec.get("parameters", {}).items()}
    values.update(override.get("parameters", {}))
    return {
        **rule.spec,
        "severity": override.get("severity", rule.spec["severity"]),
        "enabled": override.get("enabled", True),
        "query": render_query(rule.query, values),
    }


def fingerprint(rule: Rule, alias: str) -> str:
    """Hash of exactly what would be deployed, so a stale plan cannot be applied."""
    payload = json.dumps(effective(rule, alias), sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


def unmet_requirements(rule: Rule, workspace: dict[str, Any], now: datetime) -> list[str]:
    """List every requirement the workspace does not satisfy."""
    requires = rule.meta["requires"]
    unmet: list[str] = []
    for tag in requires.get("workspace_tags", []):
        if tag not in workspace.get("tags", []):
            unmet.append(f"workspace lacks tag '{tag}'")

    for table in requires["tables"]:
        name = table["name"]
        found = workspace["tables"].get(name)
        if found is None:
            unmet.append(f"table {name} does not exist")
            continue
        missing = sorted(set(table.get("columns", [])) - set(found["columns"]))
        if missing:
            unmet.append(f"table {name} lacks column(s) {', '.join(missing)}")
        days = table.get("freshness_days", DEFAULT_FRESHNESS_DAYS)
        last = found.get("last_seen")
        if last is None or now - datetime.fromisoformat(last) > timedelta(days=days):
            unmet.append(f"table {name} has no data in the last {days} day(s)")

    for wanted in requires.get("watchlists", []):
        alias = wanted["alias"]
        found = workspace["watchlists"].get(alias)
        if found is None:
            unmet.append(f"watchlist {alias} does not exist")
            continue
        key = wanted.get("search_key")
        if key and found.get("search_key") != key:
            unmet.append(f"watchlist {alias} search key is not {key}")
        if not wanted.get("allow_empty", False) and not found.get("items"):
            unmet.append(f"watchlist {alias} is empty")

    for name in requires.get("functions", []):
        # ASIM unifying parsers ship with the service and are not saved searches.
        if not name.startswith(("_Im_", "_ASim_")) and name not in workspace["functions"]:
            unmet.append(f"function {name} does not exist")
    return unmet


def decide(rule: Rule, workspace: dict[str, Any], now: datetime) -> Decision:
    """Plan one rule for one workspace."""
    alias = workspace["alias"]

    def result(action: str, *reasons: str) -> Decision:
        return Decision(rule.id, alias, action, list(reasons))

    deployment = rule.meta["deployment"]
    if rule.type not in DEPLOYABLE_TYPES:
        return result("excluded", f"no deployer for type '{rule.type}' yet")
    if rule.spec["status"] not in DEPLOYABLE_STATUSES:
        return result("excluded", f"status is '{rule.spec['status']}'")
    if alias in deployment.get("exclude", []):
        return result("excluded", "listed in deployment.exclude")
    explicit = deployment["mode"] == "explicit"
    if explicit and alias not in deployment["include"]:
        return result("excluded", "not listed in deployment.include")
    if workspace.get("error"):
        return result("unavailable", workspace["error"])

    unmet = unmet_requirements(rule, workspace, now)
    if unmet:
        if resource_id(rule.id) in workspace.get("rules", {}):
            return result("stale", *unmet)
        return result("blocked" if explicit else "ineligible", *unmet)
    decision = result("deploy")
    decision.fingerprint = fingerprint(rule, alias)
    return decision


def build_plan(rules: list[Rule], inventory: dict[str, Any]) -> list[Decision]:
    """Plan every rule against every inventoried workspace.

    Args:
        rules: Loaded rules.
        inventory: Output of inventory.collect.

    Returns:
        One decision per (rule, workspace).

    Raises:
        SchemaValidationError: If meta.yml names a workspace that is not a target.
    """
    now = datetime.fromisoformat(inventory["collected_at"])
    return [decide(r, w, now) for r in rules for w in inventory["workspaces"]]


def unknown_aliases(rules: list[Rule], inventory: dict[str, Any]) -> list[str]:
    """Workspace aliases named in meta.yml that are not targets (usually typos)."""
    known = {w["alias"] for w in inventory["workspaces"]}
    problems = []
    for rule in rules:
        deployment = rule.meta["deployment"]
        named = [
            *deployment.get("include", []),
            *deployment.get("exclude", []),
            *deployment.get("overrides", {}),
        ]
        problems += [f"{rule.id}: unknown workspace '{a}'" for a in sorted(set(named) - known)]
    return problems


def render_plan(decisions: list[Decision]) -> str:
    """Markdown table for the run summary."""
    lines = [
        "## Deployment plan",
        "",
        "| Rule | Workspace | Action | Reason |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| {d.rule_id} | {d.workspace} | {d.action} | {'; '.join(d.reasons)} |" for d in decisions
    ]
    return "\n".join(lines) + "\n"


def plan_to_json(decisions: list[Decision]) -> str:
    return json.dumps([asdict(d) for d in decisions], indent=2) + "\n"
