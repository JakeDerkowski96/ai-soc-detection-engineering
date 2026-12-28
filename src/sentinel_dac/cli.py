"""Command-line interface for detections as code.

Required permissions: none for ``check``. See azure.py for the other commands.

Usage examples:
    sentinel-dac check
    sentinel-dac inventory --targets targets.local.yml --out inventory.local.json
    sentinel-dac plan --inventory inventory.local.json --out plan.local.json
    sentinel-dac deploy --targets targets.local.yml --plan plan.local.json --dry-run
    sentinel-dac drift --inventory inventory.local.json
    sentinel-dac drift --inventory inventory.local.json --absorb contoso --dry-run

Exit codes: 0 ok, 1 error, 2 something needs a human (blocked, stale, unavailable,
or drift found).

This module only parses arguments and wires components.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from sentinel_dac.azure import AzureClient
from sentinel_dac.deploy import apply_plan
from sentinel_dac.drift import absorb, find_drift
from sentinel_dac.inventory import collect
from sentinel_dac.kql import check_rule
from sentinel_dac.planner import (
    ATTENTION,
    Decision,
    build_plan,
    plan_to_json,
    render_plan,
    unknown_aliases,
)
from sentinel_lab.config import load_paths
from sentinel_lab.exceptions import ConfigError, LabError
from sentinel_lab.logging_setup import configure_logging
from sentinel_lab.report import append_step_summary
from sentinel_lab.rules import Rule, load_rules
from sentinel_lab.schema import load_document, validate_file

log = logging.getLogger("sentinel_dac.cli")

EXIT_OK, EXIT_ERROR, EXIT_ATTENTION = 0, 1, 2


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--verbose", "-v", action="store_true", help="DEBUG-level diagnostics")
    common.add_argument("--detections", type=Path, default=Path("detections"))
    parser = argparse.ArgumentParser(prog="sentinel-dac", description="Detections as code")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("check", parents=[common], help="Validate rules offline")
    p = sub.add_parser("inventory", parents=[common], help="Snapshot target workspaces")
    p.add_argument("--targets", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("plan", parents=[common], help="Match rules to workspaces")
    p.add_argument("--inventory", type=Path, required=True)
    p.add_argument("--out", type=Path, help="Write the plan as JSON")
    p = sub.add_parser("deploy", parents=[common], help="Apply a plan")
    p.add_argument("--targets", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--dry-run", action="store_true", help="Show what would change; write nothing")
    p = sub.add_parser("drift", parents=[common], help="Find portal edits")
    p.add_argument("--inventory", type=Path, required=True)
    p.add_argument("--absorb", metavar="ALIAS", help="Write that workspace's edits into the repo")
    p.add_argument("--dry-run", action="store_true", help="With --absorb, write nothing")
    return parser


def _load(args: argparse.Namespace) -> list[Rule]:
    rules = load_rules(args.detections, load_paths().schemas_dir)
    problems = [f"{r.id}: {p}" for r in rules for p in check_rule(r)]
    for problem in problems:
        log.error("%s", problem)
    if problems:
        raise LabError(f"{len(problems)} content problem(s) found.")
    if not rules:
        raise LabError(f"No rules found under {args.detections}.")
    return rules


def _targets(path: Path) -> list[dict[str, Any]]:
    doc = validate_file(path, "targets", load_paths().schemas_dir)
    targets: list[dict[str, Any]] = doc["workspaces"]
    aliases = [t["alias"] for t in targets]
    if len(aliases) != len(set(aliases)):
        raise ConfigError("Workspace aliases in the targets file must be unique.")
    return targets


def cmd_check(args: argparse.Namespace) -> int:
    print(f"checked {len(_load(args))} rule(s): ok")
    return EXIT_OK


def cmd_inventory(args: argparse.Namespace) -> int:
    snapshot = collect(AzureClient(), _targets(args.targets), _load(args))
    args.out.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    failed = [w["alias"] for w in snapshot["workspaces"] if w.get("error")]
    print(f"inventoried {len(snapshot['workspaces'])} workspace(s), {len(failed)} unreadable")
    return EXIT_ATTENTION if failed else EXIT_OK


def cmd_plan(args: argparse.Namespace) -> int:
    rules, inventory = _load(args), load_document(args.inventory)
    typos = unknown_aliases(rules, inventory)
    if typos:
        raise ConfigError("; ".join(typos))
    plan = build_plan(rules, inventory)
    markdown = render_plan(plan)
    print(markdown)
    append_step_summary(markdown)
    if args.out:
        args.out.write_text(plan_to_json(plan), encoding="utf-8")
    return EXIT_ATTENTION if any(d.action in ATTENTION for d in plan) else EXIT_OK


def cmd_deploy(args: argparse.Namespace) -> int:
    plan = [Decision(**d) for d in load_document(args.plan)]
    client = None if args.dry_run else AzureClient()
    done, failed = apply_plan(
        client, plan, _load(args), _targets(args.targets), dry_run=args.dry_run
    )
    verb = "would deploy" if args.dry_run else "deployed"
    summary = f"{verb} {done}, failed {failed}"
    print(summary)
    append_step_summary(f"## Deployment\n\n{summary}\n")
    return EXIT_ERROR if failed else EXIT_OK


def cmd_drift(args: argparse.Namespace) -> int:
    rules, inventory = _load(args), load_document(args.inventory)
    drifts = find_drift(rules, inventory)
    unreadable = [w["alias"] for w in inventory["workspaces"] if w.get("error")]
    lines = ["## Drift", "", "| Rule | Workspace | Field |", "|---|---|---|"]
    lines += [f"| {d.rule_id} | {d.workspace} | {d.field} |" for d in drifts]
    lines.append(f"\n{len(drifts)} difference(s); unreadable: {', '.join(unreadable) or 'none'}")
    markdown = "\n".join(lines) + "\n"
    print(markdown)
    append_step_summary(markdown)
    if args.absorb:
        mine = [d for d in drifts if d.workspace == args.absorb]
        for rule in rules:
            changes = [d for d in mine if d.rule_id == rule.id]
            if not changes:
                continue
            if args.dry_run:
                print(f"[dry-run] would absorb {rule.id}: {', '.join(d.field for d in changes)}")
            else:
                absorb(rule, changes)
    return EXIT_ATTENTION if drifts or unreadable else EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point; maps exceptions to exit codes."""
    args = build_parser().parse_args(argv)
    configure_logging(args.verbose)
    handlers = {
        "check": cmd_check,
        "inventory": cmd_inventory,
        "plan": cmd_plan,
        "deploy": cmd_deploy,
        "drift": cmd_drift,
    }
    try:
        return handlers[args.command](args)
    except (LabError, OSError, KeyError, TypeError) as exc:
        log.error("%s: %s", type(exc).__name__, exc)
        return EXIT_ERROR
