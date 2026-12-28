"""JSON-schema validation for every document type the repo exchanges.

Required permissions: none (reads local files).

The schemas in ``schemas/`` are the contract between the TD agent, the DV agent,
the lab runner, and the dashboard, so everything is validated here before use.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from sentinel_lab.exceptions import SchemaValidationError

KIND_TO_SCHEMA = {
    "detection": "detection.schema.json",
    "meta": "meta.schema.json",
    "targets": "targets.schema.json",
    "scenario": "scenario.schema.json",
    "validation-request": "validation-request.schema.json",
    "validation-report": "validation-report.schema.json",
    "hunting-payload": "hunting-payload.schema.json",
    "tuning-item": "tuning-item.schema.json",
}


def load_document(path: Path) -> Any:
    """Load a YAML or JSON file.

    Args:
        path: File to read; ``.json`` is parsed as JSON, anything else as YAML.

    Returns:
        The parsed document.

    Raises:
        SchemaValidationError: If the file cannot be read or parsed.
    """
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            return json.loads(text)
        return yaml.safe_load(text)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise SchemaValidationError(f"Cannot read {path}: {exc}") from exc


def validate_document(document: Any, kind: str, schemas_dir: Path) -> None:
    """Validate a parsed document against the schema for ``kind``.

    Args:
        document: Parsed YAML/JSON content.
        kind: One of ``KIND_TO_SCHEMA``.
        schemas_dir: Directory holding the schema files.

    Raises:
        SchemaValidationError: If ``kind`` is unknown or the document is invalid;
            the message lists every violation with its path.
    """
    if kind not in KIND_TO_SCHEMA:
        raise SchemaValidationError(
            f"Unknown document kind {kind!r}; expected one of {sorted(KIND_TO_SCHEMA)}"
        )
    schema_path = schemas_dir / KIND_TO_SCHEMA[kind]
    schema = load_document(schema_path)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(document), key=lambda e: list(e.absolute_path))
    if errors:
        lines = [
            f"  - {'/'.join(str(p) for p in err.absolute_path) or '<root>'}: {err.message}"
            for err in errors
        ]
        raise SchemaValidationError(f"Invalid {kind} document:\n" + "\n".join(lines))


def validate_file(path: Path, kind: str, schemas_dir: Path) -> Any:
    """Load and validate a file, returning the parsed document.

    Args:
        path: File to validate.
        kind: Document kind.
        schemas_dir: Directory holding the schema files.

    Returns:
        The parsed, valid document.

    Raises:
        SchemaValidationError: With the file path prepended for CI readability.
    """
    document = load_document(path)
    try:
        validate_document(document, kind, schemas_dir)
    except SchemaValidationError as exc:
        raise SchemaValidationError(f"{path}: {exc}") from exc
    return document
