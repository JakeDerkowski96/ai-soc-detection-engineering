"""Dashboard scripts: Jira sanitization/redaction and site data build."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import sync_jira
from build_site_data import main as build_main
from sentinel_lab.exceptions import LabError
from sentinel_lab.schema import validate_document

ROOT = Path(__file__).resolve().parents[1]

ISSUE = {
    "key": "TUNE-7",
    "fields": {
        "summary": "DET-0001 noisy for shared NAT tenants",
        "status": {"name": "In Progress", "statusCategory": {"key": "indeterminate"}},
        "priority": {"name": "High"},
        "labels": ["tenant-acme", "tenant-globex", "false-positive"],
        "assignee": {"displayName": "Pat Analyst"},
        "created": "2026-12-01T09:00:00.000+0000",
        "updated": "2026-12-05T09:00:00.000+0000",
        "description": "SECRET INTERNAL DETAIL that must never be copied",
    },
}


def test_sanitize_redacts_tenants_and_drops_unlisted_fields() -> None:
    item = sync_jira.sanitize(ISSUE, "https://example.invalid", redact=True, salt="s")
    validate_document(item, "tuning-item", ROOT / "schemas")
    assert item["detection_id"] == "DET-0001"
    assert item["status_category"] == "in_progress"
    assert all(
        t.startswith("tenant-") and t not in {"tenant-acme", "tenant-globex"}
        for t in item["tenants"]
    )
    assert "acme" not in json.dumps(item) and "SECRET" not in json.dumps(item)
    assert item["labels"] == ["false-positive"]


def test_alias_is_stable_and_salt_dependent() -> None:
    assert sync_jira.alias_for("acme", "s") == sync_jira.alias_for("acme", "s")
    assert sync_jira.alias_for("acme", "s") != sync_jira.alias_for("acme", "other")


def test_without_redaction_names_pass_through() -> None:
    item = sync_jira.sanitize(ISSUE, "https://example.invalid", redact=False, salt="")
    assert item["tenants"] == ["acme", "globex"]


def test_non_https_jira_url_is_rejected() -> None:
    with pytest.raises(LabError, match="https"):
        sync_jira.fetch_issues("http://jira.invalid", "e", "t", "project = X")


def test_sync_skips_cleanly_when_unconfigured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JIRA_JQL", raising=False)
    assert sync_jira.main([]) == 0


def test_sync_fails_loudly_on_partial_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JIRA_JQL", "project = X")
    for name in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    assert sync_jira.main([]) == 1


def test_site_build_produces_all_data_files(tmp_path: Path) -> None:
    out = tmp_path / "site"
    assert (
        build_main(["--root", str(ROOT), "--out", str(out), "--data-dir", str(tmp_path / "none")])
        == 0
    )
    for name in ("metrics", "build-progress", "new-detections", "tuning-queue", "validation-runs"):
        assert (out / "data" / f"{name}.json").exists()
    metrics = json.loads((out / "data" / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["detections"]["total"] >= 1
    assert metrics["scenarios"]["golden"] >= 2
    assert metrics["tuning_queue"]["source"] == "sample"
    assert (out / "index.html").exists() and (out / "assets" / "js" / "app.js").exists()
