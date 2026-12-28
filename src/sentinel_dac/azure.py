"""Minimal Azure access for Sentinel rules and workspace inventory.

Required permissions (assign on the resource group of each target workspace):
    * Microsoft Sentinel Reader      - inventory, plan, drift
    * Microsoft Sentinel Contributor - deploy
Authentication is DefaultAzureCredential (OIDC in CI, ``az login`` locally).
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from sentinel_lab.exceptions import IngestionError, QueryError

log = logging.getLogger(__name__)

ARM = "https://management.azure.com"
LOGS = "https://api.loganalytics.azure.com"
RULES_API = "2025-09-01"
# NRT rules and subTechniques are only in preview versions of the rules API.
RULES_PREVIEW_API = "2025-07-01-preview"
TABLES_API = "2025-02-01"
SEARCHES_API = "2020-08-01"
TIMEOUT_SECONDS = 60


class AzureClient:
    """Thin authenticated JSON client. Every non-2xx response raises."""

    def __init__(self, token_for: Callable[[str], str] | None = None) -> None:
        if token_for is None:
            from azure.identity import DefaultAzureCredential

            credential = DefaultAzureCredential()

            def token_for(scope: str) -> str:
                return credential.get_token(scope).token

        self._token_for = token_for

    def request(self, method: str, url: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send one request.

        Raises:
            QueryError: On a failed read.
            IngestionError: On a failed write.
        """
        base = LOGS if url.startswith(LOGS) else ARM
        if not url.startswith(f"{base}/"):
            # Never send a token anywhere else (for example a tampered nextLink).
            raise QueryError(f"Refusing to call a non-Azure URL: {url}")
        request = urllib.request.Request(  # noqa: S310 - https Azure hosts only, checked above
            url,
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Authorization": f"Bearer {self._token_for(f'{base}/.default')}",
                "Content-Type": "application/json",
            },
        )
        error = IngestionError if method == "PUT" else QueryError
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310  # nosec B310
                return json.loads(response.read() or b"{}")  # type: ignore[no-any-return]
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            raise error(f"{method} failed with HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise error(f"{method} failed: {exc}") from exc

    def list_all(self, url: str) -> list[dict[str, Any]]:
        """GET every page of an ARM collection."""
        items: list[dict[str, Any]] = []
        next_url: str | None = url
        while next_url:
            page = self.request("GET", next_url)
            items += page.get("value", [])
            next_url = page.get("nextLink")
        return items

    def query(self, workspace_id: str, kql: str) -> list[dict[str, Any]]:
        """Run KQL and return rows as dictionaries."""
        result = self.request("POST", f"{LOGS}/v1/workspaces/{workspace_id}/query", {"query": kql})
        if "error" in result:
            raise QueryError(f"Query returned a partial result: {result['error']}")
        table = result["tables"][0]
        names = [c["name"] for c in table["columns"]]
        return [dict(zip(names, row, strict=True)) for row in table["rows"]]


def workspace_url(target: dict[str, Any]) -> str:
    """ARM URL of a target workspace."""
    return (
        f"{ARM}/subscriptions/{target['subscription_id']}"
        f"/resourceGroups/{target['resource_group']}"
        f"/providers/Microsoft.OperationalInsights/workspaces/{target['workspace_name']}"
    )


def sentinel_url(target: dict[str, Any], resource: str, api_version: str) -> str:
    """ARM URL of a Microsoft.SecurityInsights resource in a target workspace."""
    return (
        f"{workspace_url(target)}/providers/Microsoft.SecurityInsights/{resource}"
        f"?api-version={api_version}"
    )
