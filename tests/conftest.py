"""Shared fixtures: repo paths and an in-memory Backend fake."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from sentinel_lab.scenario import Scenario, load_scenario
from sentinel_lab.schema import load_document
from sentinel_lab.tables import TableCatalog

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def schemas_dir() -> Path:
    return ROOT / "schemas"


@pytest.fixture(scope="session")
def catalog() -> TableCatalog:
    return TableCatalog.load(ROOT / "lab" / "tables")


@pytest.fixture(scope="session")
def detection() -> dict[str, Any]:
    doc = load_document(ROOT / "detections" / "global" / "DET-0001-password-spray-success.yaml")
    assert isinstance(doc, dict)
    return doc


@pytest.fixture(scope="session")
def positive(schemas_dir: Path) -> Scenario:
    return load_scenario(
        ROOT / "lab" / "scenarios" / "golden" / "password-spray-positive.yaml", schemas_dir
    )


@pytest.fixture(scope="session")
def negative(schemas_dir: Path) -> Scenario:
    return load_scenario(
        ROOT / "lab" / "scenarios" / "golden" / "password-spray-below-threshold.yaml", schemas_dir
    )


class FakeBackend:
    """In-memory Backend. `rows` is what every query returns."""

    def __init__(self, rows: list[dict[str, Any]] | None = None, land: bool = True) -> None:
        self.rows = rows or []
        self.land = land
        self.ingested: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.queries: list[str] = []

    def ingest(self, records_by_table: Mapping[str, list[dict[str, Any]]]) -> None:
        for table, records in records_by_table.items():
            self.ingested[table].extend(records)

    def count_rows(self, table: str, run_id: str) -> int:
        if not self.land:
            return 0
        return sum(1 for r in self.ingested[table] if r["LabRunId"] == run_id)

    def query(self, kql: str, timespan: timedelta) -> list[dict[str, Any]]:
        self.queries.append(kql)
        return self.rows
