"""Runner outcomes, verdict rules, and report persistence."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from sentinel_lab.exceptions import ScenarioError
from sentinel_lab.report import build_report, render_markdown, write_report
from sentinel_lab.runner import (
    ScenarioResult,
    decide_verdict,
    evaluate,
    run_scenario,
    wait_for_ingestion,
)
from sentinel_lab.scenario import Expectation, Scenario
from sentinel_lab.tables import TableCatalog
from tests.conftest import FakeBackend

FIRE_ROW = {"IPAddress": "203.0.113.50", "UserPrincipalName": "user3@contoso.test"}


def _run(
    scenario: Scenario, detection: dict[str, Any], catalog: TableCatalog, backend: FakeBackend
) -> list[ScenarioResult]:
    return run_scenario(
        detection,
        scenario,
        backend,
        catalog,
        max_events=1000,
        timespan=timedelta(hours=24),
        sleep=lambda _s: None,
    )


def test_positive_scenario_that_fires_is_tp(
    positive: Scenario, detection: dict, catalog: TableCatalog
) -> None:
    backend = FakeBackend(rows=[FIRE_ROW])
    (result,) = _run(positive, detection, catalog, backend)
    assert (result.outcome, result.classification) == ("pass", "TP")
    assert backend.queries and "LabRunId ==" in backend.queries[0]


def test_positive_scenario_that_stays_silent_is_fn(
    positive: Scenario, detection: dict, catalog: TableCatalog
) -> None:
    (result,) = _run(positive, detection, catalog, FakeBackend(rows=[]))
    assert (result.outcome, result.classification) == ("fail", "FN")
    assert result.root_cause == "unclassified"


def test_negative_scenario_that_fires_is_fp(
    negative: Scenario, detection: dict, catalog: TableCatalog
) -> None:
    (result,) = _run(negative, detection, catalog, FakeBackend(rows=[FIRE_ROW]))
    assert (result.outcome, result.classification) == ("fail", "FP")


def test_fire_with_wrong_entity_fails(
    positive: Scenario, detection: dict, catalog: TableCatalog
) -> None:
    wrong = {"IPAddress": "198.51.100.9", "UserPrincipalName": "x@contoso.test"}
    (result,) = _run(positive, detection, catalog, FakeBackend(rows=[wrong]))
    assert result.outcome == "fail"
    assert "expected values" in result.notes


def test_ingestion_timeout_is_an_error_not_a_fn(
    positive: Scenario, detection: dict, catalog: TableCatalog
) -> None:
    quick = Scenario(**{**positive.__dict__, "timeout_seconds": 0, "poll_interval_seconds": 1})
    (result,) = _run(quick, detection, catalog, FakeBackend(land=False))
    assert (result.outcome, result.root_cause) == ("error", "ingestion_latency")


def test_scenario_without_expectation_for_detection_is_rejected(
    positive: Scenario, detection: dict, catalog: TableCatalog
) -> None:
    other = {**detection, "id": "DET-9999"}
    with pytest.raises(ScenarioError):
        _run(positive, other, catalog, FakeBackend())


def test_wait_for_ingestion_polls_until_visible() -> None:
    calls = {"n": 0}

    class Eventually(FakeBackend):
        def count_rows(self, table: str, run_id: str) -> int:
            calls["n"] += 1
            return 5 if calls["n"] >= 3 else 0

    assert wait_for_ingestion(Eventually(), {"T_CL": 5}, "r", 600, 1, sleep=lambda _s: None)
    assert calls["n"] == 3


def test_evaluate_boundaries() -> None:
    assert evaluate(Expectation("DET-0001", "fire", min_results=2), [{}, {}])[0] == "pass"
    assert evaluate(Expectation("DET-0001", "no_fire", max_results=1), [{}])[0] == "pass"
    assert evaluate(Expectation("DET-0001", "no_fire"), [{}])[0] == "fail"


def _result(kind: str, expect: str, outcome: str = "pass") -> ScenarioResult:
    cls = {"fire": "TP", "no_fire": "TN"}[expect] if outcome == "pass" else "ERROR"
    return ScenarioResult("S", kind, expect, outcome, cls, 0, "r", "none")


def test_verdict_rules() -> None:
    assert decide_verdict([], "standard")[0] == "inconclusive"
    assert (
        decide_verdict([_result("golden", "fire"), _result("golden", "no_fire")], "standard")[0]
        == "pass"
    )
    assert (
        decide_verdict([_result("golden", "fire")], "standard")[0] == "inconclusive"
    )  # no negative case
    assert (
        decide_verdict([_result("generated", "fire"), _result("generated", "no_fire")], "standard")[
            0
        ]
        == "inconclusive"
    )  # no golden
    assert (
        decide_verdict(
            [_result("golden", "fire", "error"), _result("golden", "no_fire")], "standard"
        )[0]
        == "inconclusive"
    )
    failing = ScenarioResult("S", "golden", "fire", "fail", "FN", 0, "r", "unclassified")
    assert decide_verdict([failing, _result("golden", "no_fire")], "standard")[0] == "fail"
    two_each = [_result("golden", "fire")] * 2 + [_result("golden", "no_fire")] * 2
    assert decide_verdict(two_each, "elevated")[0] == "pass"
    assert decide_verdict(two_each[:3], "elevated")[0] == "inconclusive"


def test_report_is_schema_valid_and_persisted(
    positive: Scenario,
    negative: Scenario,
    detection: dict,
    catalog: TableCatalog,
    schemas_dir: Path,
    tmp_path: Path,
) -> None:
    results = _run(positive, detection, catalog, FakeBackend(rows=[FIRE_ROW]))
    results += _run(negative, detection, catalog, FakeBackend(rows=[]))
    report = build_report(
        detection,
        results,
        [positive, negative],
        assurance="standard",
        git_ref="abc1234",
        now=datetime(2026, 12, 7, 12, 0, 0, tzinfo=UTC),
    )
    assert report["verdict"] == "pass"
    assert report["report_id"] == "VR-DET-0001-20261207T120000Z"
    path = write_report(report, tmp_path, schemas_dir)
    assert path.exists() and path.parent.name == "DET-0001"
    assert "PASS" in render_markdown(report)
