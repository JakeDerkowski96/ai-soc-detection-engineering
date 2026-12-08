"""Generator determinism, guards, and query rewriting."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from sentinel_lab.exceptions import ConfigError, ScenarioError
from sentinel_lab.generator import generate_events
from sentinel_lab.scenario import Scenario
from sentinel_lab.tables import TableCatalog

NOW = datetime(2026, 12, 7, 12, 0, 0, tzinfo=UTC)


def test_events_are_stamped_and_counted(positive: Scenario, catalog: TableCatalog) -> None:
    events = generate_events(positive, "run1", NOW, catalog, 1000)
    rows = events["SigninLogs_CL"]
    assert len(rows) == 8 + 12 + 1
    assert all(r["LabRunId"] == "run1" and r["LabScenarioId"] == positive.scenario_id for r in rows)
    assert {r["LabRole"] for r in rows} == {"baseline", "attack"}
    assert rows[8]["UserPrincipalName"] == "user0@contoso.test"


def test_generation_is_deterministic(positive: Scenario, catalog: TableCatalog) -> None:
    first = generate_events(positive, "run1", NOW, catalog, 1000)
    second = generate_events(positive, "run1", NOW, catalog, 1000)
    assert first == second


def test_list_values_cycle(positive: Scenario, catalog: TableCatalog) -> None:
    rows = generate_events(positive, "run1", NOW, catalog, 1000)["SigninLogs_CL"][:4]
    assert [r["IPAddress"] for r in rows] == [
        "192.0.2.10",
        "192.0.2.11",
        "192.0.2.12",
        "192.0.2.10",
    ]


def test_event_cap_is_enforced(positive: Scenario, catalog: TableCatalog) -> None:
    with pytest.raises(ScenarioError, match="LAB_MAX_EVENTS"):
        generate_events(positive, "run1", NOW, catalog, 5)


def test_unknown_column_is_rejected(positive: Scenario, catalog: TableCatalog) -> None:
    step = replace(positive.steps[0], fields={"NotAColumn": "x"})
    bad = replace(positive, steps=[step])
    with pytest.raises(ScenarioError, match="NotAColumn"):
        generate_events(bad, "run1", NOW, catalog, 1000)


def test_reserved_field_is_rejected(positive: Scenario, catalog: TableCatalog) -> None:
    step = replace(positive.steps[0], fields={"LabRunId": "spoof"})
    with pytest.raises(ScenarioError, match="reserved"):
        generate_events(replace(positive, steps=[step]), "run1", NOW, catalog, 1000)


def test_future_dated_events_are_rejected(positive: Scenario, catalog: TableCatalog) -> None:
    step = replace(positive.steps[0], start_offset_seconds=-10, count=5, interval_seconds=60)
    with pytest.raises(ScenarioError, match="future"):
        generate_events(replace(positive, steps=[step]), "run1", NOW, catalog, 1000)


def test_unknown_logical_table_names_the_fix(catalog: TableCatalog) -> None:
    with pytest.raises(ConfigError, match="lab/tables"):
        catalog.get("DeviceProcessEvents")


def test_rewrite_scopes_every_table_reference(catalog: TableCatalog, detection: dict) -> None:
    rewritten = catalog.rewrite_query(detection["query"], "run-1")
    assert rewritten.count('(SigninLogs_CL | where LabRunId == "run-1")') == 2
    assert "SigninLogs\n" not in rewritten


def test_rewrite_rejects_unsafe_run_id(catalog: TableCatalog) -> None:
    with pytest.raises(ConfigError):
        catalog.rewrite_query("SigninLogs", 'x" | drop')
