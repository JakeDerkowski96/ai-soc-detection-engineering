"""Build the GitHub Pages site: static assets plus data computed from the repository.

Purpose:
    Everything the dashboard shows is derived from files in this repo (detections,
    scenarios, queue items, validation reports, KB note status) plus the Jira
    snapshot, so the site can never drift from the source of truth.

Required permissions: read the repository; write the output directory.

Usage:
    python scripts/build_site_data.py                       # -> build/site
    python scripts/build_site_data.py --out build/site --data-dir build/data
    python -m http.server --directory build/site 8000      # preview locally

Prerequisites: PyYAML (installed with the sentinel_lab package).

Notes:
    - Tuning data comes from ``<data-dir>/tuning-queue.json`` (written by sync_jira.py).
      If absent, ``site/data/sample/tuning-queue.sample.json`` is used and the
      dashboard labels it as sample data.
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from sentinel_lab.logging_setup import configure_logging

log = logging.getLogger("build_site_data")


def read_yaml(path: Path) -> dict[str, Any]:
    """Read a YAML mapping, failing with the file path on malformed input."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise SystemExit(f"Cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SystemExit(f"{path} is not a YAML mapping")
    return data


def note_status(path: Path) -> str:
    """Return the ``status`` property from a note's frontmatter, or ``unspecified``."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return "unspecified"
    try:
        _, front, _ = text.split("---", 2)
        meta = yaml.safe_load(front) or {}
    except (ValueError, yaml.YAMLError):
        return "unspecified"
    return str(meta.get("status", "unspecified"))


def collect_detections(root: Path) -> list[dict[str, Any]]:
    """Summarise every detection file."""
    out = []
    for path in sorted((root / "detections").rglob("*.yaml")):
        d = read_yaml(path)
        out.append(
            {
                "id": d.get("id"),
                "name": d.get("name"),
                "status": d.get("status"),
                "severity": d.get("severity"),
                "tier": (d.get("tenancy") or {}).get("tier"),
                "techniques": d.get("techniques", []),
                "version": d.get("version"),
            }
        )
    return out


def collect_hunting(root: Path) -> list[dict[str, Any]]:
    """Load the new-detection queue (hunting payloads) in full."""
    items = [read_yaml(p) for p in sorted((root / "queues" / "new-detections").glob("*.yaml"))]
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(items, key=lambda i: (order.get(str(i.get("priority")), 3), str(i.get("id"))))


def collect_reports(root: Path) -> list[dict[str, Any]]:
    """Load validation reports (newest first)."""
    reports = []
    for path in (root / "lab" / "reports" / "validation").rglob("*.json"):
        r = json.loads(path.read_text(encoding="utf-8"))
        reports.append(
            {
                "report_id": r["report_id"],
                "detection_id": r["detection_id"],
                "detection_version": r["detection_version"],
                "verdict": r["verdict"],
                "assurance": r["assurance"],
                "generated_at": r["generated_at"],
                "summary": r["summary"],
                "coverage": r["coverage"],
                "failures": [
                    s["scenario_id"] for s in r["scenario_results"] if s["outcome"] != "pass"
                ],
            }
        )
    return sorted(reports, key=lambda r: r["generated_at"], reverse=True)


def count_files(directory: Path, patterns: Sequence[str]) -> int:
    """Count files matching any pattern under a directory."""
    return sum(1 for pattern in patterns for _ in directory.rglob(pattern))


def build_metrics(
    root: Path,
    detections: list[dict[str, Any]],
    hunting: list[dict[str, Any]],
    reports: list[dict[str, Any]],
    tuning: dict[str, Any],
) -> dict[str, Any]:
    """Compute the headline numbers shown on the overview tab."""
    scenarios = root / "lab" / "scenarios"
    kb = Counter(note_status(p) for p in (root / "docs").rglob("*.md"))
    latest: dict[str, dict[str, Any]] = {}
    for report in reports:  # newest first, so the first seen per detection is the latest
        latest.setdefault(report["detection_id"], report)
    items = tuning.get("items", [])
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "detections": {
            "total": len(detections),
            "by_status": dict(Counter(d["status"] for d in detections)),
            "by_tier": dict(Counter(d["tier"] for d in detections)),
        },
        "scenarios": {
            "golden": count_files(scenarios / "golden", ["*.yaml", "*.yml"]),
            "generated": count_files(scenarios / "generated", ["*.yaml", "*.yml"]),
        },
        "validation": {
            "reports": len(reports),
            "latest_by_detection": dict(Counter(r["verdict"] for r in latest.values())),
        },
        "new_detection_queue": {
            "total": len(hunting),
            "by_status": dict(Counter(h.get("status") for h in hunting)),
            "by_priority": dict(Counter(h.get("priority") for h in hunting)),
        },
        "tuning_queue": {
            "total": len(items),
            "open": sum(1 for i in items if i.get("status_category") != "done"),
            "source": tuning.get("source", "none"),
        },
        "knowledge_base": {"notes": sum(kb.values()), "by_status": dict(kb)},
        "schemas": count_files(root / "schemas", ["*.json"]),
    }


def load_tuning(root: Path, data_dir: Path) -> dict[str, Any]:
    """Load the Jira snapshot, falling back to the labelled sample."""
    live = data_dir / "tuning-queue.json"
    sample = root / "site" / "data" / "sample" / "tuning-queue.sample.json"
    path = live if live.exists() else sample
    log.info("Tuning queue source: %s", path)
    return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def write_json(path: Path, data: Any) -> None:
    """Write pretty JSON, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str) + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Build the Pages dashboard")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("build/site"))
    parser.add_argument("--data-dir", type=Path, default=Path("build/data"))
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args(argv)
    configure_logging(args.verbose)

    root, out = args.root, args.out
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copy2(root / "site" / "index.html", out / "index.html")
    shutil.copytree(root / "site" / "assets", out / "assets")
    (out / ".nojekyll").write_text("", encoding="utf-8")

    detections = collect_detections(root)
    hunting = collect_hunting(root)
    reports = collect_reports(root)
    tuning = load_tuning(root, args.data_dir)
    progress = json.loads(
        (root / "site" / "data" / "build-progress.json").read_text(encoding="utf-8")
    )

    data = out / "data"
    write_json(data / "build-progress.json", progress)
    write_json(data / "metrics.json", build_metrics(root, detections, hunting, reports, tuning))
    write_json(data / "new-detections.json", {"items": hunting})
    write_json(data / "tuning-queue.json", tuning)
    write_json(data / "validation-runs.json", {"reports": reports, "detections": detections})
    log.info("Site written to %s", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
