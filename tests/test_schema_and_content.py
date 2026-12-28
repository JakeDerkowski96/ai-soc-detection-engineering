"""Every committed document must satisfy its schema; schemas must reject bad input."""

from __future__ import annotations

from pathlib import Path

import pytest

from sentinel_lab.exceptions import SchemaValidationError
from sentinel_lab.schema import validate_document, validate_file

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("kind", "pattern"),
    [
        ("detection", "detections/*/*/rule.yml"),
        ("meta", "detections/*/*/meta.yml"),
        ("scenario", "lab/scenarios/golden/*.yaml"),
        ("hunting-payload", "queues/new-detections/*.yaml"),
    ],
)
def test_committed_content_is_schema_valid(kind: str, pattern: str, schemas_dir: Path) -> None:
    files = sorted(ROOT.glob(pattern))
    assert files, f"no files matched {pattern}"
    for file in files:
        validate_file(file, kind, schemas_dir)


def test_detection_requires_techniques(schemas_dir: Path, detection: dict) -> None:
    derived = {"query", "required_tables", "techniques"}
    broken = {k: v for k, v in detection.items() if k not in derived}
    with pytest.raises(SchemaValidationError, match="techniques"):
        validate_document(broken, "detection", schemas_dir)


def test_validation_request_has_no_place_for_test_data(schemas_dir: Path) -> None:
    request = {
        "request_id": "VREQ-DET-0001-01",
        "detection_id": "DET-0001",
        "detection_version": "0.1.0",
        "git_ref": "abcdef1",
        "submitted_by": "td-agent",
        "intent": "Detect spray followed by success.",
        "expected_behaviors": ["fires on spray then success"],
        "required_tables": ["SigninLogs"],
        "assurance": "standard",
        "test_data": [{"x": 1}],
    }
    with pytest.raises(SchemaValidationError, match="test_data"):
        validate_document(request, "validation-request", schemas_dir)


def test_unknown_kind_is_rejected(schemas_dir: Path) -> None:
    with pytest.raises(SchemaValidationError, match="Unknown document kind"):
        validate_document({}, "nope", schemas_dir)
