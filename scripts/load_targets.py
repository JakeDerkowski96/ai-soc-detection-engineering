"""Write the SENTINEL_TARGETS secret to a runner temp file and mask its identifiers.

Required permissions: none (environment and runner temp directory only).

Usage (in a workflow step, with SENTINEL_TARGETS in env):
    python scripts/load_targets.py

Sets the step output ``configured``. Identifiers are masked because run logs of a
public repository are public and Azure errors quote resource ids.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import yaml

MASKED = ("subscription_id", "resource_group", "workspace_name", "workspace_id")


def main() -> int:
    """Entry point; returns a process exit code."""
    raw = os.environ.get("SENTINEL_TARGETS", "").strip()
    # An untouched placeholder counts as not configured, so scheduled runs stay green.
    if "REPLACE_ME" in raw:
        raw = ""
    configured = "true" if raw else "false"
    if raw:
        try:
            targets = yaml.safe_load(raw)["workspaces"]
            for target in targets:
                for key in MASKED:
                    print(f"::add-mask::{target[key]}")
        except (yaml.YAMLError, KeyError, TypeError) as exc:
            # The exception text could quote the secret, so only its type is shown.
            print(f"::error::SENTINEL_TARGETS is malformed ({type(exc).__name__})")
            return 1
        (Path(os.environ["RUNNER_TEMP"]) / "targets.yml").write_text(raw, encoding="utf-8")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as handle:
        handle.write(f"configured={configured}\n")
    if not raw:
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as handle:
            handle.write("## Not configured\n\nSENTINEL_TARGETS is unset or a placeholder.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
