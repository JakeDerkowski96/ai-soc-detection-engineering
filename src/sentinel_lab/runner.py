"""Scenario execution and verdict logic.

Required permissions: those of the Backend in use (see backend.py).

The runner is deliberately mechanical: it executes scenarios and classifies each
outcome as TP/FN/FP/TN. It does not decide *why* a failure happened beyond what
it can observe; root-cause interpretation belongs to the DV agent (see
docs/playbooks/dv-interpret-results.md), which is why failures carry the
``unclassified`` root cause until the agent annotates them.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sentinel_lab.backend import Backend
from sentinel_lab.exceptions import IngestionError, QueryError, ScenarioError
from sentinel_lab.generator import generate_events
from sentinel_lab.safety import assert_query_safe, assert_row_cap, assert_synthetic
from sentinel_lab.scenario import Expectation, Scenario
from sentinel_lab.tables import TableCatalog

log = logging.getLogger(__name__)

# Minimum evidence before a pass is trusted: (positive cases, negative cases, golden cases).
ASSURANCE_FLOOR = {"standard": (1, 1, 1), "elevated": (2, 2, 1)}


@dataclass(frozen=True)
class ScenarioResult:
    """Outcome of one scenario expectation against one detection."""

    scenario_id: str
    kind: str
    expectation: str
    outcome: str
    classification: str
    observed_results: int
    run_id: str
    root_cause: str
    notes: str = ""


def new_run_id(scenario_id: str) -> str:
    """Create a unique run ID (also safe to embed in KQL; see TableCatalog.rewrite_query)."""
    return f"{scenario_id}-{uuid.uuid4().hex[:8]}"


def evaluate(expectation: Expectation, rows: list[dict[str, Any]]) -> tuple[str, str, str, str]:
    """Judge query rows against one expectation.

    Args:
        expectation: What the scenario says should happen.
        rows: Rows the detection query returned for this run's data.

    Returns:
        (outcome, classification, root_cause, notes).
    """
    observed = len(rows)
    if expectation.expect == "fire":
        if observed < expectation.min_results:
            return (
                "fail",
                "FN",
                "unclassified",
                (f"Expected >= {expectation.min_results} result(s), observed {observed}."),
            )
        missing = {
            column: value
            for column, value in expectation.expected_values.items()
            if not any(str(row.get(column)) == str(value) for row in rows)
        }
        if missing:
            return (
                "fail",
                "FN",
                "unclassified",
                (f"Fired, but no result row contained expected values: {missing}."),
            )
        return "pass", "TP", "none", ""

    if observed > expectation.max_results:
        return (
            "fail",
            "FP",
            "unclassified",
            (f"Expected <= {expectation.max_results} result(s), observed {observed}."),
        )
    return "pass", "TN", "none", ""


def wait_for_ingestion(
    backend: Backend,
    expected_by_table: dict[str, int],
    run_id: str,
    timeout_seconds: int,
    poll_interval_seconds: int,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> bool:
    """Poll until every table shows its expected row count for this run.

    Ingestion into Log Analytics is asynchronous (typically a few minutes), so
    querying immediately would turn latency into false "did not fire" results.

    Returns:
        True if all rows became queryable before the timeout.
    """
    deadline = clock() + timeout_seconds
    while True:
        counts = {t: backend.count_rows(t, run_id) for t in expected_by_table}
        if all(counts[t] >= n for t, n in expected_by_table.items()):
            return True
        if clock() >= deadline:
            log.warning(
                "Ingestion wait timed out for %s: have %s, want %s",
                run_id,
                counts,
                expected_by_table,
            )
            return False
        log.debug(
            "Waiting for ingestion of %s: have %s, want %s", run_id, counts, expected_by_table
        )
        sleep(poll_interval_seconds)


def run_scenario(
    detection: dict[str, Any],
    scenario: Scenario,
    backend: Backend,
    catalog: TableCatalog,
    *,
    max_events: int,
    timespan: timedelta,
    now: datetime | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> list[ScenarioResult]:
    """Execute one scenario against one detection.

    Service failures (ingestion/query) become ``error`` results so one flaky
    scenario does not hide the others. Safety and configuration errors propagate:
    they mean the run must stop, not be recorded.

    Returns:
        One result per expectation in the scenario that targets this detection.
    """
    detection_id = detection["id"]
    expectations = scenario.expectations_for(detection_id)
    if not expectations:
        raise ScenarioError(
            f"Scenario {scenario.scenario_id} targets {detection_id} but has no expectation for it."
        )
    run_id = new_run_id(scenario.scenario_id)
    stamp = now or datetime.now(UTC)

    # Refuse unsafe KQL before anything is ingested: once as authored, then as rewritten.
    required = frozenset(detection["required_tables"])
    assert_query_safe(detection["query"], required)
    kql = catalog.rewrite_query(detection["query"], run_id)
    assert_query_safe(kql, frozenset(catalog.get(t).name for t in required))

    events = generate_events(scenario, run_id, stamp, catalog, max_events)
    assert_synthetic(events)
    expected_counts = {table: len(records) for table, records in events.items()}

    def failed(message: str, root_cause: str) -> list[ScenarioResult]:
        return [
            ScenarioResult(
                scenario_id=scenario.scenario_id,
                kind=scenario.kind,
                expectation=e.expect,
                outcome="error",
                classification="ERROR",
                observed_results=0,
                run_id=run_id,
                root_cause=root_cause,
                notes=message,
            )
            for e in expectations
        ]

    try:
        backend.ingest(events)
        landed = wait_for_ingestion(
            backend,
            expected_counts,
            run_id,
            scenario.timeout_seconds,
            scenario.poll_interval_seconds,
            sleep=sleep,
        )
        if not landed:
            return failed(
                f"Events did not become queryable within {scenario.timeout_seconds}s.",
                "ingestion_latency",
            )
        rows = backend.query(kql, timespan)
        assert_row_cap(rows)
    except (IngestionError, QueryError) as exc:
        log.error("Scenario %s errored: %s", scenario.scenario_id, exc)
        return failed(str(exc), "unclassified")

    results: list[ScenarioResult] = []
    for expectation in expectations:
        outcome, classification, root_cause, notes = evaluate(expectation, rows)
        results.append(
            ScenarioResult(
                scenario_id=scenario.scenario_id,
                kind=scenario.kind,
                expectation=expectation.expect,
                outcome=outcome,
                classification=classification,
                observed_results=len(rows),
                run_id=run_id,
                root_cause=root_cause,
                notes=notes,
            )
        )
    return results


def decide_verdict(results: list[ScenarioResult], assurance: str) -> tuple[str, str]:
    """Combine scenario results into a verdict.

    Rules, in order: any failed expectation -> fail; any errored scenario ->
    inconclusive (an infrastructure problem is not evidence about the detection);
    evidence below the assurance floor -> inconclusive; otherwise pass.

    Returns:
        (verdict, one-line reason).
    """
    if not results:
        return "inconclusive", "No scenarios target this detection."
    failures = [r for r in results if r.outcome == "fail"]
    if failures:
        return "fail", f"{len(failures)} expectation(s) failed."
    errors = [r for r in results if r.outcome == "error"]
    if errors:
        return "inconclusive", f"{len(errors)} scenario(s) errored before producing evidence."

    positives = sum(1 for r in results if r.expectation == "fire")
    negatives = sum(1 for r in results if r.expectation == "no_fire")
    golden = sum(1 for r in results if r.kind == "golden")
    need_pos, need_neg, need_gold = ASSURANCE_FLOOR[assurance]
    if positives < need_pos or negatives < need_neg or golden < need_gold:
        return "inconclusive", (
            f"Below {assurance} assurance floor: have {positives} positive, {negatives} "
            f"negative, {golden} golden; need {need_pos}/{need_neg}/{need_gold}."
        )
    return "pass", "All expectations met and assurance floor satisfied."
