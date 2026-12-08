"""Configuration loading from environment variables.

Required permissions: none (reads the process environment only).

Nothing here is a credential. Workspace IDs, DCE endpoints and DCR IDs are
environment fingerprints, so they come from the environment and never from the
repository. Authentication itself is handled by DefaultAzureCredential.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from sentinel_lab.exceptions import ConfigError

DEFAULT_MAX_EVENTS = 20_000


@dataclass(frozen=True)
class LabConfig:
    """Connection settings for the sandbox workspace."""

    sandbox_workspace_ids: frozenset[str]
    workspace_id: str
    dce_endpoint: str
    dcr_immutable_id: str
    max_events: int = DEFAULT_MAX_EVENTS


@dataclass(frozen=True)
class Paths:
    """Repository paths, overridable for tests and unusual layouts."""

    tables_dir: Path
    schemas_dir: Path


def load_paths(env: Mapping[str, str] | None = None) -> Paths:
    """Resolve table-catalog and schema directories.

    Args:
        env: Environment mapping; defaults to ``os.environ``.

    Returns:
        Paths with ``LAB_TABLES_DIR`` / ``LAB_SCHEMAS_DIR`` applied over defaults.
    """
    env = os.environ if env is None else env
    return Paths(
        tables_dir=Path(env.get("LAB_TABLES_DIR", "lab/tables")),
        schemas_dir=Path(env.get("LAB_SCHEMAS_DIR", "schemas")),
    )


def load_config(env: Mapping[str, str] | None = None) -> LabConfig:
    """Load connection settings, failing with every missing variable named.

    Args:
        env: Environment mapping; defaults to ``os.environ``.

    Returns:
        A populated LabConfig.

    Raises:
        ConfigError: If a required variable is missing or LAB_MAX_EVENTS is invalid.
    """
    env = os.environ if env is None else env
    required = [
        "LAB_SANDBOX_WORKSPACE_IDS",
        "LAB_WORKSPACE_ID",
        "LAB_DCE_ENDPOINT",
        "LAB_DCR_IMMUTABLE_ID",
    ]
    missing = [name for name in required if not env.get(name, "").strip()]
    if missing:
        raise ConfigError(
            "Missing required environment variables: " + ", ".join(missing) + ". See .env.example."
        )

    raw_max = env.get("LAB_MAX_EVENTS", str(DEFAULT_MAX_EVENTS))
    try:
        max_events = int(raw_max)
    except ValueError as exc:
        raise ConfigError(f"LAB_MAX_EVENTS must be an integer, got {raw_max!r}") from exc
    if max_events < 1:
        raise ConfigError("LAB_MAX_EVENTS must be >= 1")

    allowlist = frozenset(
        part.strip().lower() for part in env["LAB_SANDBOX_WORKSPACE_IDS"].split(",") if part.strip()
    )
    return LabConfig(
        sandbox_workspace_ids=allowlist,
        workspace_id=env["LAB_WORKSPACE_ID"].strip().lower(),
        dce_endpoint=env["LAB_DCE_ENDPOINT"].strip(),
        dcr_immutable_id=env["LAB_DCR_IMMUTABLE_ID"].strip(),
        max_events=max_events,
    )
