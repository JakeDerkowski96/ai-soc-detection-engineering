"""Safety refusals and configuration failures must be loud and specific."""

from __future__ import annotations

import pytest

from sentinel_lab.config import load_config
from sentinel_lab.exceptions import ConfigError, SafetyError
from sentinel_lab.safety import assert_sandbox_target, assert_synthetic

ALLOW = frozenset({"11111111-1111-1111-1111-111111111111"})


def test_allowlisted_workspace_passes() -> None:
    assert_sandbox_target("11111111-1111-1111-1111-111111111111", ALLOW)


def test_non_allowlisted_workspace_is_refused() -> None:
    with pytest.raises(SafetyError):
        assert_sandbox_target("22222222-2222-2222-2222-222222222222", ALLOW)


def test_empty_allowlist_refuses_everything() -> None:
    with pytest.raises(SafetyError):
        assert_sandbox_target("11111111-1111-1111-1111-111111111111", frozenset())


def test_allowlist_match_is_case_insensitive() -> None:
    assert_sandbox_target("11111111-1111-1111-1111-111111111111".upper(), ALLOW)


def test_records_without_markers_are_refused() -> None:
    with pytest.raises(SafetyError):
        assert_synthetic({"T_CL": [{"TimeGenerated": "x"}]})


def test_config_names_every_missing_variable() -> None:
    with pytest.raises(ConfigError) as err:
        load_config({})
    for name in (
        "LAB_SANDBOX_WORKSPACE_IDS",
        "LAB_WORKSPACE_ID",
        "LAB_DCE_ENDPOINT",
        "LAB_DCR_IMMUTABLE_ID",
    ):
        assert name in str(err.value)


def test_config_rejects_bad_max_events() -> None:
    env = {
        "LAB_SANDBOX_WORKSPACE_IDS": "a",
        "LAB_WORKSPACE_ID": "a",
        "LAB_DCE_ENDPOINT": "https://dce.invalid",
        "LAB_DCR_IMMUTABLE_ID": "dcr-x",
        "LAB_MAX_EVENTS": "many",
    }
    with pytest.raises(ConfigError):
        load_config(env)
