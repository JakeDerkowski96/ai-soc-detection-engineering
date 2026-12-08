"""Fetch Jira tuning work items and write a sanitized snapshot for the Pages dashboard.

Purpose:
    The dashboard's tuning queue is a read-only view of Jira. This script copies an
    allowlist of fields (never descriptions, comments or attachments) and, by
    default, replaces tenant names with stable aliases before anything is published.

Required permissions:
    | Role / scope                               | Reason                              |
    |--------------------------------------------|-------------------------------------|
    | Jira "Browse projects" on the tuning project | Read issues via the search API    |
    Use a dedicated read-only API token; it is supplied through the environment.

Usage:
    export JIRA_BASE_URL=... JIRA_EMAIL=... JIRA_API_TOKEN=... JIRA_JQL=...
    python scripts/sync_jira.py --out build/data/tuning-queue.json
    python scripts/sync_jira.py --dry-run --verbose

Prerequisites:
    Standard library plus the sentinel_lab package (for schema validation).

Notes:
    - Targets the Jira Cloud ``/rest/api/3/search/jql`` endpoint (token-paginated).
      Verify against your Jira version if the endpoint changes.
    - Conventions: a ``DET-0000`` ID in the summary or labels links an item to a
      detection; labels named ``tenant-<name>`` identify affected tenants.
    - Without ``JIRA_JQL`` the script exits 0 and writes nothing, so the Pages build
      falls back to the clearly-labelled sample data.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import logging
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sentinel_lab.exceptions import LabError
from sentinel_lab.logging_setup import configure_logging
from sentinel_lab.schema import validate_document

log = logging.getLogger("sync_jira")

FIELDS = "summary,status,priority,labels,assignee,created,updated"
DETECTION_RE = re.compile(r"\bDET-\d{4}\b")
TENANT_PREFIX = "tenant-"
CATEGORY_MAP = {"new": "todo", "indeterminate": "in_progress", "done": "done"}
PAGE_SIZE = 100
MAX_PAGES = 20  # hard stop: 2,000 items is far beyond a sane tuning queue


def _auth_header(email: str, token: str) -> str:
    return "Basic " + base64.b64encode(f"{email}:{token}".encode()).decode()


def fetch_issues(base_url: str, email: str, token: str, jql: str) -> list[dict[str, Any]]:
    """Fetch every issue matching the JQL, following token pagination.

    Raises:
        LabError: On HTTP errors (without echoing credentials) or a non-HTTPS URL.
    """
    if not base_url.startswith("https://"):
        raise LabError("JIRA_BASE_URL must be an https:// URL")
    issues: list[dict[str, Any]] = []
    page_token: str | None = None
    for _ in range(MAX_PAGES):
        params = {"jql": jql, "fields": FIELDS, "maxResults": str(PAGE_SIZE)}
        if page_token:
            params["nextPageToken"] = page_token
        url = f"{base_url.rstrip('/')}/rest/api/3/search/jql?{urllib.parse.urlencode(params)}"
        request = urllib.request.Request(  # noqa: S310 - https enforced above
            url,
            headers={"Authorization": _auth_header(email, token), "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310  # nosec B310
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise LabError(f"Jira returned HTTP {exc.code} for the tuning query") from exc
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise LabError(f"Could not query Jira: {exc}") from exc
        issues += payload.get("issues", [])
        page_token = payload.get("nextPageToken")
        if payload.get("isLast", True) or not page_token:
            return issues
    raise LabError(f"Jira result exceeded {MAX_PAGES * PAGE_SIZE} items; narrow JIRA_JQL")


def alias_for(tenant: str, salt: str) -> str:
    """Return a stable, non-reversible-by-eye alias for a tenant name."""
    digest = hashlib.sha256(f"{salt}:{tenant}".encode()).hexdigest()[:4]
    return f"tenant-{digest}"


def sanitize(issue: dict[str, Any], base_url: str, redact: bool, salt: str) -> dict[str, Any]:
    """Reduce a Jira issue to the allowlisted, schema-valid dashboard item."""
    fields = issue.get("fields", {})
    labels = list(fields.get("labels") or [])
    summary = str(fields.get("summary") or "")
    tenants = [label[len(TENANT_PREFIX) :] for label in labels if label.startswith(TENANT_PREFIX)]
    other_labels = [label for label in labels if not label.startswith(TENANT_PREFIX)]
    if redact:
        tenants = [alias_for(t, salt) for t in tenants]
    match = DETECTION_RE.search(summary) or next(
        (m for label in labels if (m := DETECTION_RE.search(label))), None
    )
    status = fields.get("status") or {}
    category = (status.get("statusCategory") or {}).get("key", "new")
    assignee = fields.get("assignee") or {}
    return {
        "key": issue["key"],
        "summary": summary,
        "status": str(status.get("name") or "Unknown"),
        "status_category": CATEGORY_MAP.get(category, "todo"),
        "priority": str((fields.get("priority") or {}).get("name") or "Medium"),
        "detection_id": match.group(0) if match else None,
        "tenants": sorted(set(tenants)),
        "assignee": assignee.get("displayName"),
        "labels": other_labels,
        "created": str(fields.get("created") or ""),
        "updated": str(fields.get("updated") or ""),
        "url": f"{base_url.rstrip('/')}/browse/{issue['key']}",
    }


def build_snapshot(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Wrap items in the envelope the dashboard reads."""
    return {
        "source": "jira",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "items": items,
    }


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Sync Jira tuning items for the dashboard")
    parser.add_argument("--out", type=Path, default=Path("build/data/tuning-queue.json"))
    parser.add_argument("--schemas-dir", type=Path, default=Path("schemas"))
    parser.add_argument("--dry-run", action="store_true", help="Query and report; write nothing")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args(argv)
    configure_logging(args.verbose)

    jql = os.environ.get("JIRA_JQL", "").strip()
    if not jql:
        log.info("JIRA_JQL not set; skipping Jira sync (dashboard will use sample data).")
        return 0
    missing = [
        n for n in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN") if not os.environ.get(n)
    ]
    if missing:
        log.error("JIRA_JQL is set but these are missing: %s", ", ".join(missing))
        return 1

    base_url = os.environ["JIRA_BASE_URL"]
    redact = os.environ.get("JIRA_REDACT_TENANTS", "true").lower() != "false"
    salt = os.environ.get("JIRA_ALIAS_SALT", "")
    try:
        raw = fetch_issues(base_url, os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"], jql)
        items = [sanitize(i, base_url, redact, salt) for i in raw]
        for item in items:
            validate_document(item, "tuning-item", args.schemas_dir)
    except LabError as exc:
        log.error("%s", exc)
        return 1

    log.info("Fetched %d item(s); tenant redaction %s", len(items), "on" if redact else "OFF")
    if args.dry_run:
        print(f"[dry-run] would write {len(items)} item(s) to {args.out}")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(build_snapshot(items), indent=2) + "\n", encoding="utf-8")
    log.info("Wrote %s", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
