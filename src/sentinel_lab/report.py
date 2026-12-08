"""Validation report construction, rendering, and persistence.

Required permissions: write access to the report directory (and to the file named
by $GITHUB_STEP_SUMMARY when running in GitHub Actions).
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sentinel_lab.runner import ScenarioResult, decide_verdict
from sentinel_lab.scenario import Scenario
from sentinel_lab.schema import validate_document


def build_report(
    detection: dict[str, Any],
    results: list[ScenarioResult],
    scenarios: list[Scenario],
    *,
    assurance: str,
    git_ref: str,
    request_id: str | None = None,
    generated_by: str = "sentinel-lab",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Assemble a validation report document.

    Args:
        detection: Parsed detection file.
        results: Scenario results from the runner.
        scenarios: Scenarios that were executed (for coverage statistics).
        assurance: ``standard`` or ``elevated``.
        git_ref: Commit SHA (or ``unknown``) the detection was validated at.
        request_id: Validation request being answered, if any.
        generated_by: ``sentinel-lab`` for mechanical output; ``dv-agent`` once annotated.
        now: Timestamp override for tests.

    Returns:
        A report dict ready to validate against validation-report.schema.json.
    """
    stamp = (now or datetime.now(UTC)).astimezone(UTC)
    verdict, reason = decide_verdict(results, assurance)
    techniques = sorted({t for s in scenarios for t in s.techniques})
    report: dict[str, Any] = {
        "report_id": f"VR-{detection['id']}-{stamp:%Y%m%dT%H%M%SZ}",
        "detection_id": detection["id"],
        "detection_version": detection["version"],
        "git_ref": git_ref,
        "generated_at": stamp.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "generated_by": generated_by,
        "verdict": verdict,
        "assurance": assurance,
        "summary": reason,
        "scenario_results": [asdict(r) for r in results],
        "coverage": {
            "techniques_tested": techniques,
            "positive_cases": sum(1 for r in results if r.expectation == "fire"),
            "negative_cases": sum(1 for r in results if r.expectation == "no_fire"),
            "golden_cases": sum(1 for r in results if r.kind == "golden"),
            "generated_cases": sum(1 for r in results if r.kind == "generated"),
        },
    }
    if request_id:
        report["request_id"] = request_id
    return report


def render_markdown(report: dict[str, Any]) -> str:
    """Render a report as markdown (for the Actions run summary and PR comments)."""
    icon = {"pass": "PASS", "fail": "FAIL", "inconclusive": "INCONCLUSIVE"}[report["verdict"]]  # nosec B105 - verdict labels, not credentials
    lines = [
        f"## Validation {icon}: {report['detection_id']} v{report['detection_version']}",
        "",
        f"{report['summary']}",
        "",
        f"Assurance: `{report['assurance']}` | Report: `{report['report_id']}` "
        f"| Ref: `{report['git_ref']}`",
        "",
        "| Scenario | Kind | Expect | Outcome | Class | Results | Root cause |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in report["scenario_results"]:
        lines.append(
            f"| {r['scenario_id']} | {r['kind']} | {r['expectation']} | {r['outcome']} | "
            f"{r['classification']} | {r['observed_results']} | {r['root_cause']} |"
        )
    notes = [r for r in report["scenario_results"] if r.get("notes")]
    if notes:
        lines += ["", "### Notes"]
        lines += [f"- **{r['scenario_id']}**: {r['notes']}" for r in notes]
    return "\n".join(lines) + "\n"


def write_report(report: dict[str, Any], report_dir: Path, schemas_dir: Path) -> Path:
    """Validate and persist a report as JSON under ``<report_dir>/<detection_id>/``.

    Returns:
        Path of the written file.

    Raises:
        SchemaValidationError: If the report violates the schema (a bug in the
            lab, surfaced before an invalid artifact is committed).
    """
    validate_document(report, "validation-report", schemas_dir)
    target_dir = report_dir / str(report["detection_id"])
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{report['report_id']}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return path


def append_step_summary(markdown: str) -> bool:
    """Append markdown to the GitHub Actions run summary when running in Actions.

    Returns:
        True if a summary file was written.
    """
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if not target:
        return False
    with open(target, "a", encoding="utf-8") as handle:
        handle.write(markdown + "\n")
    return True
