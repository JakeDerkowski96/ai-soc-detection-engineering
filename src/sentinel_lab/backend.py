"""Workspace backends: where events go in and queries come out.

Required permissions (AzureBackend):

| Role                         | Scope                       | Reason                         |
|------------------------------|-----------------------------|--------------------------------|
| Monitoring Metrics Publisher | Lab data collection rule    | Logs Ingestion API upload      |
| Log Analytics Reader         | Lab Log Analytics workspace | Query ingested events/results  |

Prerequisites: ``az login`` locally, or the azure/login OIDC step in GitHub Actions.
The runner depends on the ``Backend`` protocol, not on Azure, so it is unit-tested
with an in-memory fake and never needs a live workspace in CI unit tests.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, MutableMapping
from datetime import timedelta
from typing import Any, Protocol, cast

from sentinel_lab.config import LabConfig
from sentinel_lab.exceptions import IngestionError, QueryError
from sentinel_lab.safety import assert_sandbox_target

log = logging.getLogger(__name__)


class Backend(Protocol):
    """Minimal surface the runner needs from a workspace."""

    def ingest(self, records_by_table: Mapping[str, list[dict[str, Any]]]) -> None:
        """Upload events, grouped by sandbox table."""

    def count_rows(self, table: str, run_id: str) -> int:
        """Return how many rows of ``table`` carry ``run_id`` (i.e. are queryable)."""

    def query(self, kql: str, timespan: timedelta) -> list[dict[str, Any]]:
        """Run KQL and return rows as dicts."""


class AzureBackend:
    """Log Analytics backend using the Logs Ingestion and Logs Query SDKs."""

    def __init__(self, config: LabConfig, credential: Any | None = None) -> None:
        """Create clients, after the safety check.

        Args:
            config: Connection settings.
            credential: Optional azure-identity credential; defaults to
                DefaultAzureCredential (az login locally, OIDC in Actions).

        Raises:
            SafetyError: If the workspace is not on the sandbox allowlist.
        """
        # The safety check comes first so a bad target fails before any network call.
        assert_sandbox_target(config.workspace_id, config.sandbox_workspace_ids)

        # Imported lazily so the package imports (and unit tests run) without the
        # Azure SDKs installed.
        from azure.identity import DefaultAzureCredential
        from azure.monitor.ingestion import LogsIngestionClient
        from azure.monitor.query import LogsQueryClient

        self._config = config
        cred = credential or DefaultAzureCredential()
        self._ingest_client = LogsIngestionClient(endpoint=config.dce_endpoint, credential=cred)
        self._query_client = LogsQueryClient(cred)

    def ingest(self, records_by_table: Mapping[str, list[dict[str, Any]]]) -> None:
        """Upload events through the DCR, one stream per sandbox table.

        Raises:
            IngestionError: If the service rejects an upload.
        """
        from azure.core.exceptions import AzureError

        for table, records in records_by_table.items():
            stream = f"Custom-{table}"
            log.info("Uploading %d events to %s", len(records), stream)
            try:
                self._ingest_client.upload(
                    rule_id=self._config.dcr_immutable_id,
                    stream_name=stream,
                    logs=cast("list[MutableMapping[str, Any]]", records),
                )
            except AzureError as exc:
                raise IngestionError(f"Upload to {stream} failed: {exc}") from exc

    def query(self, kql: str, timespan: timedelta) -> list[dict[str, Any]]:
        """Run KQL; partial results are treated as failure.

        Raises:
            QueryError: On service errors or partial results (a partial result
                could hide the very rows that prove a detection works).
        """
        from azure.core.exceptions import AzureError
        from azure.monitor.query import LogsQueryStatus

        try:
            result = self._query_client.query_workspace(
                self._config.workspace_id, kql, timespan=timespan
            )
        except AzureError as exc:
            raise QueryError(f"Workspace query failed: {exc}") from exc
        if result.status != LogsQueryStatus.SUCCESS:
            raise QueryError(f"Query returned a non-success status: {result.status}")
        if not result.tables:
            return []
        table = result.tables[0]
        columns = [str(c) for c in table.columns]
        return [dict(zip(columns, row, strict=False)) for row in table.rows]

    def count_rows(self, table: str, run_id: str) -> int:
        """Count queryable rows for a run; zero while ingestion is still landing."""
        rows = self.query(f'{table} | where LabRunId == "{run_id}" | count', timedelta(hours=24))
        return int(rows[0]["Count"]) if rows else 0
