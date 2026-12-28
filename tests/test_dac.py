"""Detections as code: dependency checks, targeting, deployment and drift."""

from __future__ import annotations

import copy
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from sentinel_dac.azure import AzureClient
from sentinel_dac.cli import main
from sentinel_dac.deploy import apply_plan, rule_body
from sentinel_dac.drift import absorb, find_drift
from sentinel_dac.inventory import collect
from sentinel_dac.kql import check_rule, render_query
from sentinel_dac.planner import build_plan, decide, effective, resource_id, unknown_aliases
from sentinel_lab.exceptions import (
    ConfigError,
    IngestionError,
    QueryError,
    SchemaValidationError,
)
from sentinel_lab.rules import Rule, load_rule, load_rules

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"
NOW = datetime(2026, 12, 28, tzinfo=UTC)
SPRAY = ROOT / "detections" / "scheduled" / "DET-0001-password-spray-success"
EMERGENCY = ROOT / "detections" / "scheduled" / "DET-0002-emergency-access-signin"
TARGET = {
    "alias": "contoso",
    "subscription_id": "s",
    "resource_group": "g",
    "workspace_name": "w",
    "workspace_id": "i",
}


def approved(folder: Path = SPRAY, **deployment: Any) -> Rule:
    rule = load_rule(folder, SCHEMAS)
    meta = copy.deepcopy(rule.meta)
    meta["deployment"].update(deployment)
    return Rule(rule.path, {**rule.spec, "status": "approved"}, meta, rule.query)


def workspace(**changes: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "alias": "contoso",
        "tags": [],
        "tables": {
            "SigninLogs": {
                "columns": [
                    "TimeGenerated",
                    "Id",
                    "UserId",
                    "UserPrincipalName",
                    "AADTenantId",
                    "IPAddress",
                    "IsInteractive",
                    "ResultType",
                ],
                "last_seen": NOW.isoformat(),
            }
        },
        "watchlists": {"EmergencyAccounts": {"search_key": "ObjectId", "items": 2}},
        "functions": [],
        "rules": {},
    }
    return {**base, **changes}


def inventory(*workspaces: dict[str, Any]) -> dict[str, Any]:
    return {"collected_at": NOW.isoformat(), "workspaces": list(workspaces)}


def test_committed_rules_declare_what_they_read() -> None:
    rules = load_rules(ROOT / "detections", SCHEMAS)
    assert rules
    assert [p for r in rules for p in check_rule(r)] == []


def test_undeclared_table_and_watchlist_are_reported() -> None:
    rule = load_rule(SPRAY, SCHEMAS)
    query = rule.query + "\n| union AuditLogs\n| where X in (_GetWatchlist('Vips'))"
    problems = " ".join(check_rule(Rule(rule.path, rule.spec, rule.meta, query)))
    assert "AuditLogs" in problems and "Vips" in problems


def test_wrong_type_folder_is_rejected(tmp_path: Path) -> None:
    folder = tmp_path / "nrt" / SPRAY.name
    shutil.copytree(SPRAY, folder)
    with pytest.raises(SchemaValidationError, match="scheduled"):
        load_rule(folder, SCHEMAS)


def test_render_query_applies_values_and_refuses_unknown_names() -> None:
    query = "let lookback = 1h;\nlet n = 10;\nlet who = 'a';\nT"
    out = render_query(query, {"lookback": "6h", "n": 25, "who": 'x\\y"z'})
    assert "let lookback = 6h;" in out and "let n = 25;" in out
    assert 'let who = "x\\\\y\\"z";' in out
    with pytest.raises(SchemaValidationError, match="missing"):
        render_query(query, {"missing": 1})


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"tables": {}}, "does not exist"),
        ({"tables": {"SigninLogs": {"columns": [], "last_seen": NOW.isoformat()}}}, "column"),
        ({"watchlists": {}}, "watchlist EmergencyAccounts does not exist"),
        ({"watchlists": {"EmergencyAccounts": {"search_key": "ObjectId", "items": 0}}}, "empty"),
    ],
)
def test_unmet_requirement_is_not_deployed(changes: dict[str, Any], reason: str) -> None:
    decision = decide(approved(EMERGENCY), workspace(**changes), NOW)
    assert decision.action == "ineligible"
    assert reason in " ".join(decision.reasons)


def test_stale_data_is_not_deployed() -> None:
    later = NOW + timedelta(days=30)
    assert decide(approved(), workspace(), later).action == "ineligible"


def test_targeting_modes() -> None:
    bare = workspace(tables={})
    assert decide(approved(), workspace(), NOW).action == "deploy"
    assert decide(approved(exclude=["contoso"]), workspace(), NOW).action == "excluded"
    explicit = approved(mode="explicit", include=["contoso"])
    assert decide(explicit, bare, NOW).action == "blocked"
    assert decide(explicit, workspace(alias="fabrikam"), NOW).action == "excluded"
    deployed = workspace(tables={}, rules={resource_id("DET-0001"): {}})
    assert decide(approved(), deployed, NOW).action == "stale"
    assert decide(approved(), workspace(error="x"), NOW).action == "unavailable"
    assert decide(load_rule(SPRAY, SCHEMAS), workspace(), NOW).action == "excluded"  # draft


def test_typo_in_a_workspace_alias_is_reported() -> None:
    assert unknown_aliases([approved(exclude=["contso"])], inventory(workspace()))


def test_override_changes_what_is_deployed() -> None:
    override = {"reason": "Shared egress address", "parameters": {"failedUserThreshold": 40}}
    rule = approved(overrides={"contoso": override})
    assert "let failedUserThreshold = 40;" in effective(rule, "contoso")["query"]
    assert "let failedUserThreshold = 10;" in effective(rule, "fabrikam")["query"]


def test_rule_body_shape() -> None:
    body, version = rule_body(effective(approved(), "contoso"))
    assert body["kind"] == "Scheduled" and version.endswith("preview")  # has a sub-technique
    assert body["properties"]["techniques"] == ["T1110"]
    assert body["properties"]["entityMappings"][0]["fieldMappings"][0]["columnName"]


class RecordingClient(AzureClient):
    def __init__(self) -> None:
        super().__init__(token_for=lambda scope: "t")
        self.calls: list[tuple[str, str]] = []

    def request(self, method: str, url: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        self.calls.append((method, url))
        return {}


def test_dry_run_writes_nothing_and_apply_writes_once() -> None:
    rule = approved()
    plan = build_plan([rule], inventory(workspace()))
    client = RecordingClient()
    assert apply_plan(client, plan, [rule], [TARGET], dry_run=True) == (1, 0)
    assert client.calls == []
    assert apply_plan(client, plan, [rule], [TARGET], dry_run=False) == (1, 0)
    assert [m for m, _ in client.calls] == ["PUT"]


def test_failed_write_is_counted() -> None:
    class Failing(RecordingClient):
        def request(self, method: str, url: str, body: Any = None) -> dict[str, Any]:
            raise IngestionError("boom")

    rule = approved()
    plan = build_plan([rule], inventory(workspace()))
    assert apply_plan(Failing(), plan, [rule], [TARGET], dry_run=False) == (0, 1)


def test_plan_is_refused_if_the_rule_changed() -> None:
    plan = build_plan([approved()], inventory(workspace()))
    changed = approved()
    changed.spec["severity"] = "low"
    with pytest.raises(ConfigError, match="plan again"):
        apply_plan(RecordingClient(), plan, [changed], [TARGET], dry_run=False)


def test_token_is_never_sent_to_another_host() -> None:
    client = AzureClient(token_for=lambda scope: "t")
    with pytest.raises(QueryError, match="Refusing"):
        client.request("GET", "https://management.azure.com.evil.invalid/x")


def test_unreadable_workspace_is_unavailable_not_empty() -> None:
    class Denied(RecordingClient):
        def list_all(self, url: str) -> list[dict[str, Any]]:
            raise QueryError("403 for /subscriptions/secret")

    snapshot = collect(Denied(), [TARGET], [approved()])
    entry = snapshot["workspaces"][0]
    assert "secret" not in entry["error"] and "tables" not in entry
    assert build_plan([approved()], snapshot)[0].action == "unavailable"


def test_portal_edit_is_found_and_absorbed(tmp_path: Path) -> None:
    folder = tmp_path / "scheduled" / SPRAY.name
    shutil.copytree(SPRAY, folder)
    rule = approved(folder)
    live = dict(rule_body(effective(rule, "contoso"))[0]["properties"])
    assert find_drift([rule], inventory(workspace(rules={resource_id(rule.id): live}))) == []
    live.update(severity="Low", query="SigninLogs\n| take 1", triggerThreshold=5)
    drifts = find_drift([rule], inventory(workspace(rules={resource_id(rule.id): live})))
    assert {d.field for d in drifts} == {"severity", "query", "triggerThreshold"}
    absorb(rule, drifts)
    updated = load_rule(folder, SCHEMAS)
    assert updated.spec["severity"] == "low" and updated.spec["trigger"]["threshold"] == 5
    assert updated.spec["version"] == "0.1.1" and updated.spec["status"] == "validating"
    assert updated.query == "SigninLogs\n| take 1\n"


def test_absorb_refuses_to_globalise_an_override(tmp_path: Path) -> None:
    override = {"reason": "Shared egress address", "parameters": {"failedUserThreshold": 40}}
    rule = approved(overrides={"contoso": override})
    live = dict(rule_body(effective(rule, "contoso"))[0]["properties"])
    live["query"] = "SigninLogs | take 1"
    drifts = find_drift([rule], inventory(workspace(rules={resource_id(rule.id): live})))
    with pytest.raises(ConfigError, match="override"):
        absorb(rule, drifts)


def test_cli_check_passes_and_fails_cleanly(tmp_path: Path) -> None:
    assert main(["check"]) == 0
    assert main(["check", "--detections", str(tmp_path)]) == 1
