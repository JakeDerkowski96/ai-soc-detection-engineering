"""Synthetic event generation.

Required permissions: none (pure computation).

Generation is deterministic for a given (scenario, seed, run_id, now) so a failed
validation can be reproduced exactly. Every event is stamped with Lab* markers so
it can be isolated from other runs, filtered out of analyst views, and purged.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from typing import Any

from sentinel_lab.exceptions import ScenarioError
from sentinel_lab.scenario import Scenario, Step
from sentinel_lab.tables import TableCatalog

RESERVED_FIELDS = frozenset({"TimeGenerated", "LabRunId", "LabScenarioId", "LabStepId", "LabRole"})


def _render(value: Any, index: int, run_id: str) -> Any:
    """Resolve one field value: cycle lists, substitute {i} and {run_id} in strings."""
    if isinstance(value, list):
        if not value:
            raise ScenarioError("A list-valued field must not be empty")
        value = value[index % len(value)]
    if isinstance(value, str):
        return value.replace("{i}", str(index)).replace("{run_id}", run_id)
    return value


def _timestamp(now: datetime, step: Step, index: int, rng: random.Random) -> datetime:
    """Compute an event's time; jitter is non-negative so step ordering is stable."""
    jitter = rng.randint(0, step.jitter_seconds) if step.jitter_seconds else 0
    offset = step.start_offset_seconds + index * step.interval_seconds + jitter
    stamp = now + timedelta(seconds=offset)
    if stamp > now:
        # Future-dated events fall outside any realistic query window and would
        # make a pass/fail result depend on when the run happens to execute.
        raise ScenarioError(
            f"Step {step.id!r} event {index} lands {stamp - now} in the future; "
            "reduce interval_seconds/count or start earlier."
        )
    return stamp


def generate_events(
    scenario: Scenario,
    run_id: str,
    now: datetime,
    catalog: TableCatalog,
    max_events: int,
) -> dict[str, list[dict[str, Any]]]:
    """Expand a scenario into events grouped by sandbox table.

    Args:
        scenario: Validated scenario.
        run_id: Unique ID for this execution; stamped on every event.
        now: Reference time (timezone-aware); offsets are relative to it.
        catalog: Sandbox table catalog.
        max_events: Hard cap on total events, a guard against runaway ingestion cost.

    Returns:
        Mapping of sandbox table name -> list of event dicts.

    Raises:
        ScenarioError: Unknown table or column, reserved field set by the author,
            future-dated event, or event cap exceeded.
    """
    if now.tzinfo is None:
        raise ScenarioError("`now` must be timezone-aware")
    total = sum(step.count for step in scenario.steps)
    if total > max_events:
        raise ScenarioError(
            f"Scenario {scenario.scenario_id} would emit {total} events, "
            f"over the LAB_MAX_EVENTS cap of {max_events}."
        )

    events: dict[str, list[dict[str, Any]]] = {}
    for step in scenario.steps:
        table = catalog.get(step.table)
        reserved = RESERVED_FIELDS & step.fields.keys()
        if reserved:
            raise ScenarioError(
                f"Step {step.id!r} sets reserved fields {sorted(reserved)}; "
                "the generator owns these."
            )
        unknown = step.fields.keys() - table.columns
        if unknown:
            raise ScenarioError(
                f"Step {step.id!r} uses columns not in {table.name}: {sorted(unknown)}"
            )

        rng = random.Random(f"{scenario.scenario_id}:{step.id}:{scenario.seed}")  # noqa: S311  # nosec B311 - deterministic synthetic data, not security-sensitive
        bucket = events.setdefault(table.name, [])
        for i in range(step.count):
            stamp = _timestamp(now, step, i, rng).astimezone(UTC)
            record: dict[str, Any] = {
                name: _render(value, i, run_id) for name, value in step.fields.items()
            }
            record["TimeGenerated"] = stamp.isoformat(timespec="milliseconds").replace(
                "+00:00", "Z"
            )
            record["LabRunId"] = run_id
            record["LabScenarioId"] = scenario.scenario_id
            record["LabStepId"] = step.id
            record["LabRole"] = step.role
            bucket.append(record)
    return events
