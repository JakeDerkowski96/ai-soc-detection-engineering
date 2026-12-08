"""Sandbox table catalog.

Required permissions: none (reads local JSON).

``lab/tables/*.json`` is the single source of truth for sandbox table shapes. The
Bicep templates deploy the same files, and the generator validates events against
them, so the infrastructure and the data can never drift apart.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from sentinel_lab.exceptions import ConfigError


@dataclass(frozen=True)
class SandboxTable:
    """One custom table standing in for a native Sentinel table."""

    logical_table: str
    name: str
    columns: frozenset[str]


class TableCatalog:
    """Maps logical (production) table names to sandbox custom tables."""

    def __init__(self, tables: list[SandboxTable]) -> None:
        self._by_logical = {t.logical_table: t for t in tables}

    @classmethod
    def load(cls, tables_dir: Path) -> TableCatalog:
        """Load every ``*.json`` table definition in a directory.

        Raises:
            ConfigError: If the directory has no definitions or one is malformed.
        """
        tables: list[SandboxTable] = []
        for path in sorted(tables_dir.glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                tables.append(
                    SandboxTable(
                        logical_table=raw["logical_table"],
                        name=raw["name"],
                        columns=frozenset(col["name"] for col in raw["columns"]),
                    )
                )
            except (OSError, ValueError, KeyError) as exc:
                raise ConfigError(f"Bad table definition {path}: {exc}") from exc
        if not tables:
            raise ConfigError(f"No table definitions found in {tables_dir}")
        return cls(tables)

    def get(self, logical_table: str) -> SandboxTable:
        """Return the sandbox table for a logical name.

        Raises:
            ConfigError: If the logical table has no sandbox equivalent yet.
        """
        try:
            return self._by_logical[logical_table]
        except KeyError as exc:
            known = ", ".join(sorted(self._by_logical))
            raise ConfigError(
                f"No sandbox table for {logical_table!r}. Known: {known}. "
                "Add lab/tables/<name>.json and redeploy infra/."
            ) from exc

    def rewrite_query(self, query: str, run_id: str) -> str:
        """Point a detection query at one run's sandbox data.

        Each reference to a logical table becomes a parenthesised, run-scoped
        subquery, e.g. ``SigninLogs`` -> ``(SigninLogs_CL | where LabRunId == "r1")``.
        That isolates results from earlier runs sharing the same workspace.

        Limitation: this is a word-boundary substitution. A table name appearing
        inside a string literal or as a column name would also be rewritten, so
        detections must not use table names as identifiers (see kql-standards).
        """
        if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
            raise ConfigError(f"Unsafe run_id for query rewriting: {run_id!r}")
        rewritten = query
        for logical, table in self._by_logical.items():
            pattern = re.compile(rf"(?<![\w.]){re.escape(logical)}(?!\w)")
            replacement = f'({table.name} | where LabRunId == "{run_id}")'
            rewritten = pattern.sub(replacement, rewritten)
        return rewritten
