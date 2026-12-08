"""CLI behaviour that needs no Azure: validation, offline generation, dry runs, exit codes."""

from __future__ import annotations

from pathlib import Path

import pytest

from sentinel_lab.cli import EXIT_ERROR, EXIT_OK, main

ROOT = Path(__file__).resolve().parents[1]
SCN = ROOT / "lab" / "scenarios" / "golden"
DET = ROOT / "detections" / "global" / "DET-0001-password-spray-success.yaml"
ARGS = ["--schemas-dir", str(ROOT / "schemas"), "--tables-dir", str(ROOT / "lab" / "tables")]


def test_validate_ok() -> None:
    assert main(["validate", "--kind", "scenario", str(SCN), *ARGS]) == EXIT_OK


def test_validate_reports_invalid_file(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("scenario_id: nope\n", encoding="utf-8")
    assert main(["validate", "--kind", "scenario", str(bad), *ARGS]) == EXIT_ERROR


def test_generate_writes_jsonl(tmp_path: Path) -> None:
    out = tmp_path / "events.jsonl"
    code = main(["generate", str(SCN / "password-spray-positive.yaml"), "--out", str(out), *ARGS])
    assert code == EXIT_OK
    assert len(out.read_text(encoding="utf-8").splitlines()) == 21


def test_validate_detection_dry_run_touches_nothing(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    code = main(
        [
            "validate-detection",
            "--detection",
            str(DET),
            "--scenarios-dir",
            str(SCN),
            "--report-dir",
            str(tmp_path),
            "--dry-run",
            *ARGS,
        ]
    )
    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "2 scenario(s) planned" in out
    assert list(tmp_path.iterdir()) == []


def test_inject_dry_run_needs_no_credentials(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["inject", str(SCN / "password-spray-positive.yaml"), "--dry-run", *ARGS])
    assert code == EXIT_OK
    assert "would upload 21 event(s)" in capsys.readouterr().out


def test_live_run_without_config_fails_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "LAB_SANDBOX_WORKSPACE_IDS",
        "LAB_WORKSPACE_ID",
        "LAB_DCE_ENDPOINT",
        "LAB_DCR_IMMUTABLE_ID",
    ):
        monkeypatch.delenv(name, raising=False)
    code = main(["validate-detection", "--detection", str(DET), "--scenarios-dir", str(SCN), *ARGS])
    assert code == EXIT_ERROR
