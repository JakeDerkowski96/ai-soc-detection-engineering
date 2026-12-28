"""Command-line interface for the detection validation lab.

Required permissions: see backend.py. ``validate`` and ``generate`` need none.

Usage examples:
    sentinel-lab validate --kind detection detections/
    sentinel-lab generate lab/scenarios/golden/password-spray-positive.yaml --out /tmp/events.jsonl
    sentinel-lab inject lab/scenarios/golden/password-spray-positive.yaml --dry-run
    sentinel-lab validate-detection --detection detections/scheduled/DET-0001-* \
        --scenarios-dir lab/scenarios/golden --report-dir lab/reports/validation

Exit codes: 0 ok/pass, 1 error, 2 verdict fail, 3 verdict inconclusive, 4 safety refusal.

This module only parses arguments and wires components; logic lives in the package.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sentinel_lab.backend import AzureBackend
from sentinel_lab.config import Paths, load_config, load_paths
from sentinel_lab.exceptions import LabError, SafetyError
from sentinel_lab.generator import generate_events
from sentinel_lab.logging_setup import configure_logging
from sentinel_lab.report import append_step_summary, build_report, render_markdown, write_report
from sentinel_lab.rules import load_rule, load_rules
from sentinel_lab.runner import new_run_id, run_scenario
from sentinel_lab.scenario import discover_scenarios, load_scenario
from sentinel_lab.schema import KIND_TO_SCHEMA, validate_file
from sentinel_lab.tables import TableCatalog

log = logging.getLogger("sentinel_lab.cli")

EXIT_OK, EXIT_ERROR, EXIT_FAIL, EXIT_INCONCLUSIVE, EXIT_SAFETY = 0, 1, 2, 3, 4
DOC_SUFFIXES = {".yaml", ".yml", ".json"}


def _common() -> argparse.ArgumentParser:
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument("--verbose", "-v", action="store_true", help="DEBUG-level diagnostics")
    parent.add_argument("--schemas-dir", type=Path, help="Override schemas directory")
    parent.add_argument("--tables-dir", type=Path, help="Override sandbox table catalog directory")
    return parent


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    common = _common()
    parser = argparse.ArgumentParser(
        prog="sentinel-lab", description=__doc__.split("\n")[0] if __doc__ else ""
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", parents=[common], help="Schema-validate files or directories")
    p.add_argument("--kind", required=True, choices=sorted(KIND_TO_SCHEMA))
    p.add_argument("paths", nargs="+", type=Path)

    p = sub.add_parser("generate", parents=[common], help="Generate events offline (no network)")
    p.add_argument("scenario", type=Path)
    p.add_argument("--out", type=Path, help="Write events as JSON Lines")
    p.add_argument("--run-id")

    p = sub.add_parser("inject", parents=[common], help="Ingest a scenario's events only")
    p.add_argument("scenario", type=Path)
    p.add_argument(
        "--dry-run", action="store_true", help="Show what would be uploaded; upload nothing"
    )

    p = sub.add_parser(
        "validate-detection", parents=[common], help="Run all scenarios for a detection"
    )
    p.add_argument("--detection", type=Path, required=True)
    p.add_argument("--scenarios-dir", type=Path, nargs="+", required=True)
    p.add_argument("--report-dir", type=Path, default=Path("lab/reports/validation"))
    p.add_argument("--assurance", choices=["standard", "elevated"])
    p.add_argument("--git-ref", default=os.environ.get("GITHUB_SHA", "unknown"))
    p.add_argument("--request-id")
    p.add_argument("--query-timespan-hours", type=int, default=24)
    p.add_argument(
        "--dry-run", action="store_true", help="Plan only: no ingestion, no queries, no report"
    )
    return parser


def _paths(args: argparse.Namespace) -> Paths:
    base = load_paths()
    return Paths(
        tables_dir=args.tables_dir or base.tables_dir,
        schemas_dir=args.schemas_dir or base.schemas_dir,
    )


def _expand(paths: Sequence[Path]) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(p for p in path.rglob("*") if p.suffix in DOC_SUFFIXES)
        elif path.exists():
            files.append(path)
        else:
            raise LabError(f"Path does not exist: {path}")
    return files


def cmd_validate(args: argparse.Namespace) -> int:
    """Validate documents; report every invalid file before failing."""
    paths = _paths(args)
    if args.kind == "detection":
        # A detection is a folder (rule.yml, query.kql, meta.yml), not one file.
        count = sum(len(load_rules(path, paths.schemas_dir)) for path in args.paths)
        if not count:
            raise LabError("No detection folders found to validate.")
        print(f"validated {count} detection(s): all ok")
        return EXIT_OK
    files = _expand(args.paths)
    if not files:
        raise LabError("No YAML/JSON files found to validate.")
    bad = 0
    for file in files:
        try:
            validate_file(file, args.kind, paths.schemas_dir)
            log.info("ok   %s", file)
        except LabError as exc:
            bad += 1
            log.error("FAIL %s", exc)
    print(f"validated {len(files)} file(s): {len(files) - bad} ok, {bad} invalid")
    return EXIT_ERROR if bad else EXIT_OK


def cmd_generate(args: argparse.Namespace) -> int:
    """Generate events offline and optionally write them as JSON Lines."""
    paths = _paths(args)
    catalog = TableCatalog.load(paths.tables_dir)
    scenario = load_scenario(args.scenario, paths.schemas_dir)
    run_id = args.run_id or new_run_id(scenario.scenario_id)
    max_events = load_config_max_events()
    events = generate_events(scenario, run_id, datetime.now(UTC), catalog, max_events)
    for table, records in events.items():
        print(f"{table}: {len(records)} event(s)")
    if args.out:
        with args.out.open("w", encoding="utf-8") as handle:
            for table, records in events.items():
                for record in records:
                    handle.write(json.dumps({"_table": table, **record}) + "\n")
        log.info("wrote %s", args.out)
    return EXIT_OK


def load_config_max_events() -> int:
    """Event cap for offline commands (no connection settings needed)."""
    raw = os.environ.get("LAB_MAX_EVENTS", "20000")
    try:
        return int(raw)
    except ValueError as exc:
        raise LabError(f"LAB_MAX_EVENTS must be an integer, got {raw!r}") from exc


def cmd_inject(args: argparse.Namespace) -> int:
    """Ingest one scenario's events without running any detection."""
    paths = _paths(args)
    catalog = TableCatalog.load(paths.tables_dir)
    scenario = load_scenario(args.scenario, paths.schemas_dir)
    run_id = new_run_id(scenario.scenario_id)
    max_events = load_config_max_events() if args.dry_run else load_config().max_events
    events = generate_events(scenario, run_id, datetime.now(UTC), catalog, max_events)
    if args.dry_run:
        for table, records in events.items():
            print(f"[dry-run] would upload {len(records)} event(s) to {table} (run {run_id})")
        return EXIT_OK
    backend = AzureBackend(load_config())
    backend.ingest(events)
    print(f"uploaded run {run_id}")
    return EXIT_OK


def cmd_validate_detection(args: argparse.Namespace) -> int:
    """Run every scenario targeting a detection and write a validation report."""
    paths = _paths(args)
    catalog = TableCatalog.load(paths.tables_dir)
    detection = load_rule(args.detection, paths.schemas_dir).as_detection()
    scenarios = discover_scenarios(args.scenarios_dir, detection["id"], paths.schemas_dir)
    log.info("%s: %d scenario(s) found", detection["id"], len(scenarios))
    assurance = args.assurance or detection.get("validation", {}).get("assurance", "standard")
    timespan = timedelta(hours=args.query_timespan_hours)

    if args.dry_run:
        max_events = load_config_max_events()
        for scenario in scenarios:
            run_id = new_run_id(scenario.scenario_id)
            events = generate_events(scenario, run_id, datetime.now(UTC), catalog, max_events)
            counts = {t: len(r) for t, r in events.items()}
            print(f"[dry-run] {scenario.scenario_id} ({scenario.kind}): would ingest {counts}")
            print(f"[dry-run]   query -> {catalog.rewrite_query(detection['query'], run_id)!r}")
        print(f"[dry-run] {len(scenarios)} scenario(s) planned; nothing was ingested or queried.")
        return EXIT_OK

    config = load_config()
    backend = AzureBackend(config)
    results = []
    for scenario in scenarios:
        log.info("running %s", scenario.scenario_id)
        results += run_scenario(
            detection, scenario, backend, catalog, max_events=config.max_events, timespan=timespan
        )

    report = build_report(
        detection,
        results,
        scenarios,
        assurance=assurance,
        git_ref=args.git_ref,
        request_id=args.request_id,
    )
    path = write_report(report, args.report_dir, paths.schemas_dir)
    markdown = render_markdown(report)
    print(markdown)
    append_step_summary(markdown)
    log.info("report written to %s", path)
    return {"pass": EXIT_OK, "fail": EXIT_FAIL, "inconclusive": EXIT_INCONCLUSIVE}[
        report["verdict"]
    ]


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point; maps exceptions to exit codes."""
    args = build_parser().parse_args(argv)
    configure_logging(args.verbose)
    handlers = {
        "validate": cmd_validate,
        "generate": cmd_generate,
        "inject": cmd_inject,
        "validate-detection": cmd_validate_detection,
    }
    try:
        return handlers[args.command](args)
    except SafetyError as exc:
        log.error("SAFETY REFUSAL: %s", exc)
        return EXIT_SAFETY
    except LabError as exc:
        log.error("%s", exc)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
