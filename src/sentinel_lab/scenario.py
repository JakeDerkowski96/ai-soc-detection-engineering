"""Scenario loading.

Required permissions: none (reads local files).

A scenario is synthetic activity (steps) plus the outcomes a detection must produce
against it (expectations). Authorship rules (golden = human, generated = DV agent,
never the TD agent) are enforced by path ownership and docs/agents/interaction-protocol.md;
this module only guarantees the file is structurally valid.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel_lab.schema import validate_file

DEFAULT_TIMEOUT_SECONDS = 600
DEFAULT_POLL_SECONDS = 30


@dataclass(frozen=True)
class Step:
    """One batch of synthetic events for a single table."""

    id: str
    role: str
    table: str
    count: int
    fields: dict[str, Any]
    start_offset_seconds: int = -1800
    interval_seconds: int = 0
    jitter_seconds: int = 0


@dataclass(frozen=True)
class Expectation:
    """The outcome one detection must produce against this scenario."""

    detection_id: str
    expect: str
    min_results: int = 1
    max_results: int = 0
    expected_values: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Scenario:
    """A validated scenario."""

    scenario_id: str
    title: str
    kind: str
    authored_by: str
    target_detections: list[str]
    steps: list[Step]
    expectations: list[Expectation]
    techniques: list[str] = field(default_factory=list)
    seed: int = 0
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
    poll_interval_seconds: int = DEFAULT_POLL_SECONDS

    def expectations_for(self, detection_id: str) -> list[Expectation]:
        """Return the expectations that apply to one detection."""
        return [e for e in self.expectations if e.detection_id == detection_id]


def load_scenario(path: Path, schemas_dir: Path) -> Scenario:
    """Load and validate a scenario file.

    Args:
        path: Scenario YAML/JSON file.
        schemas_dir: Directory holding the JSON schemas.

    Returns:
        The parsed Scenario.

    Raises:
        SchemaValidationError: If the file does not match scenario.schema.json.
    """
    doc = validate_file(path, "scenario", schemas_dir)
    wait = doc.get("ingestion_wait", {})
    return Scenario(
        scenario_id=doc["scenario_id"],
        title=doc["title"],
        kind=doc["kind"],
        authored_by=doc["authored_by"],
        target_detections=list(doc["target_detections"]),
        techniques=list(doc.get("techniques", [])),
        seed=int(doc.get("seed", 0)),
        timeout_seconds=int(wait.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS)),
        poll_interval_seconds=int(wait.get("poll_interval_seconds", DEFAULT_POLL_SECONDS)),
        steps=[
            Step(
                id=s["id"],
                role=s["role"],
                table=s["table"],
                count=int(s["count"]),
                fields=dict(s["fields"]),
                start_offset_seconds=int(s.get("start_offset_seconds", -1800)),
                interval_seconds=int(s.get("interval_seconds", 0)),
                jitter_seconds=int(s.get("jitter_seconds", 0)),
            )
            for s in doc["steps"]
        ],
        expectations=[
            Expectation(
                detection_id=e["detection_id"],
                expect=e["expect"],
                min_results=int(e.get("min_results", 1)),
                max_results=int(e.get("max_results", 0)),
                expected_values=dict(e.get("expected_values", {})),
            )
            for e in doc["expectations"]
        ],
    )


def discover_scenarios(
    directories: list[Path], detection_id: str, schemas_dir: Path
) -> list[Scenario]:
    """Find every scenario under the given directories that targets a detection.

    Args:
        directories: Directories searched recursively for ``*.yaml``/``*.yml``/``*.json``.
        detection_id: Detection to match against ``target_detections``.
        schemas_dir: Directory holding the JSON schemas.

    Returns:
        Matching scenarios sorted by scenario_id. A malformed scenario file raises
        rather than being skipped, because silently dropping a test would let a
        detection pass with less coverage than its owner believes.
    """
    found: list[Scenario] = []
    for directory in directories:
        for pattern in ("*.yaml", "*.yml", "*.json"):
            for path in sorted(directory.rglob(pattern)):
                scenario = load_scenario(path, schemas_dir)
                if detection_id in scenario.target_detections:
                    found.append(scenario)
    return sorted(found, key=lambda s: s.scenario_id)
