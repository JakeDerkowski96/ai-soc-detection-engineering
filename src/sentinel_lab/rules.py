"""Load detection rule folders.

Required permissions: none (reads local files).

A rule is a folder ``detections/<type>/DET-NNNN-<slug>/`` holding:

* ``rule.yml``  - what the rule is (severity, schedule, entities, parameters);
* ``query.kql`` - the KQL, kept separate so it can be linted and diffed as KQL;
* ``meta.yml``  - what a workspace needs before the rule may be deployed there.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sentinel_lab.exceptions import SchemaValidationError
from sentinel_lab.schema import validate_file

RULE_FILE, QUERY_FILE, META_FILE = "rule.yml", "query.kql", "meta.yml"
RULE_TYPES = ("scheduled", "nrt", "hunting", "defender")


@dataclass(frozen=True)
class Rule:
    """One validated rule folder."""

    path: Path
    spec: dict[str, Any]
    meta: dict[str, Any]
    query: str

    @property
    def id(self) -> str:
        return str(self.spec["id"])

    @property
    def type(self) -> str:
        return str(self.spec["type"])

    def as_detection(self) -> dict[str, Any]:
        """Return the flat form the lab runner and report builder consume."""
        tables = [t["name"] for t in self.meta["requires"]["tables"]]
        return {**self.spec, "query": self.query, "required_tables": tables}


def load_rule(folder: Path, schemas_dir: Path) -> Rule:
    """Load and validate one rule folder.

    Args:
        folder: The rule folder.
        schemas_dir: Directory holding the JSON schemas.

    Returns:
        The parsed Rule.

    Raises:
        SchemaValidationError: If a file is missing or invalid, or the folder name
            or parent folder disagrees with the rule's id or type.
    """
    missing = [n for n in (RULE_FILE, QUERY_FILE, META_FILE) if not (folder / n).is_file()]
    if missing:
        raise SchemaValidationError(f"{folder}: missing {', '.join(missing)}")
    spec = validate_file(folder / RULE_FILE, "detection", schemas_dir)
    meta = validate_file(folder / META_FILE, "meta", schemas_dir)
    query = (folder / QUERY_FILE).read_text(encoding="utf-8")
    if not query.strip():
        raise SchemaValidationError(f"{folder / QUERY_FILE}: query is empty")
    if not folder.resolve().name.startswith(f"{spec['id']}-"):
        raise SchemaValidationError(f"{folder}: folder name must start with '{spec['id']}-'")
    if folder.resolve().parent.name != spec["type"]:
        raise SchemaValidationError(f"{folder}: must sit in the '{spec['type']}' folder")
    return Rule(path=folder, spec=spec, meta=meta, query=query)


def rule_folders(root: Path) -> list[Path]:
    """Return every folder under ``root`` that contains any rule file."""
    found = {p.parent for name in (RULE_FILE, META_FILE, QUERY_FILE) for p in root.rglob(name)}
    return sorted(found)


def load_rules(root: Path, schemas_dir: Path) -> list[Rule]:
    """Load every rule under ``root``, refusing duplicate ids.

    Args:
        root: Usually ``detections/``.
        schemas_dir: Directory holding the JSON schemas.

    Returns:
        Rules ordered by id.

    Raises:
        SchemaValidationError: For any invalid rule or a reused id.
    """
    rules: dict[str, Rule] = {}
    for folder in rule_folders(root):
        rule = load_rule(folder, schemas_dir)
        if rule.id in rules:
            raise SchemaValidationError(f"{folder}: id {rule.id} already used")
        rules[rule.id] = rule
    return [rules[key] for key in sorted(rules)]
