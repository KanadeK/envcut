import json
import sys
from pathlib import Path

import pytest

from envcut import __version__
from envcut.cli import main


def write_candidates(tmp_path: Path, candidates: object) -> Path:
    path = tmp_path / "candidates.json"
    path.write_text(json.dumps(candidates), encoding="utf-8")
    return path


def test_minimize_writes_value_free_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    secret_value = "DO-NOT-LEAK-CANDIDATE-VALUE"
    env_file = write_candidates(
        tmp_path,
        {
            "NOISE_B": secret_value,
            "REGION": "west",
            "NOISE_A": "unused",
            "BAD_MODE": "strict",
        },
    )
    report_path = tmp_path / "report.json"
    fixture = Path(__file__).parent / "fixtures" / "pair_target.py"

    exit_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "17",
            "--stderr-contains",
            "pair-failure",
            "--report",
            str(report_path),
            "--",
            sys.executable,
            str(fixture),
        ]
    )

    captured = capsys.readouterr()
    report_text = report_path.read_text(encoding="utf-8")
    report = json.loads(report_text)
    assert exit_code == 0
    assert captured.err == ""
    assert '"BAD_MODE"' in captured.out
    assert '"REGION"' in captured.out
    assert secret_value not in captured.out
    assert secret_value not in report_text
    assert str(fixture) not in report_text
    assert report["schema"] == "envcut.report.v1"
    assert report["status"] == "minimal"
    assert report["minimal_keys"] == ["BAD_MODE", "REGION"]
    assert report["removed_keys"] == ["NOISE_A", "NOISE_B"]
    assert report["values_included"] is False
    assert report["command"]["argument_count"] == 1
    assert report["runs"]["confirm_runs"] == 2


def test_not_reproduced_returns_one_and_reports_status(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    env_file = write_candidates(tmp_path, {"NOISE": "unused"})
    report_path = tmp_path / "report.json"

    exit_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "17",
            "--report",
            str(report_path),
            "--",
            sys.executable,
            "-c",
            "raise SystemExit(0)",
        ]
    )

    captured = capsys.readouterr()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert exit_code == 1
    assert "did not satisfy the oracle" in captured.out
    assert report["status"] == "not-reproduced"
    assert report["minimal_keys"] is None
    assert report["removed_keys"] is None


def test_rejects_duplicate_json_keys_without_running_target(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    env_file = tmp_path / "duplicates.json"
    env_file.write_text('{"A":"first","A":"second"}', encoding="utf-8")

    exit_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "17",
            "--",
            "command-that-must-not-run",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "duplicate candidate key" in captured.err
    assert "first" not in captured.err
    assert "second" not in captured.err


@pytest.mark.parametrize(
    ("candidates", "message"),
    [
        (["not", "an", "object"], "JSON object"),
        ({"KEY": 3}, "string value"),
        ({"BAD=KEY": "value"}, "cannot contain"),
        ({"KEY": "bad\u0000value"}, "cannot contain"),
    ],
)
def test_rejects_invalid_candidate_boundaries(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    candidates: object,
    message: str,
) -> None:
    env_file = write_candidates(tmp_path, candidates)

    exit_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "0",
            "--",
            "command-that-must-not-run",
        ]
    )

    assert exit_code == 2
    assert message in capsys.readouterr().err


@pytest.mark.parametrize(
    ("option", "value", "message"),
    [
        ("--timeout", "0", "positive"),
        ("--timeout", "nan", "finite"),
        ("--confirm-runs", "1", "at least 2"),
    ],
)
def test_rejects_invalid_run_controls(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    option: str,
    value: str,
    message: str,
) -> None:
    env_file = write_candidates(tmp_path, {})

    exit_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "0",
            option,
            value,
            "--",
            "command-that-must-not-run",
        ]
    )

    assert exit_code == 2
    assert message in capsys.readouterr().err


def test_requires_command_separator(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    env_file = write_candidates(tmp_path, {})

    exit_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "0",
            "command-that-must-not-run",
        ]
    )

    assert exit_code == 2
    assert "-- separator is required" in capsys.readouterr().err


def test_timeout_and_launch_errors_return_two_without_argument_leaks(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    env_file = write_candidates(tmp_path, {})
    timeout_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "0",
            "--timeout",
            "0.01",
            "--",
            sys.executable,
            "-c",
            "import time; time.sleep(1)",
        ]
    )
    timeout_output = capsys.readouterr()
    secret_argument = "DO-NOT-PRINT-ARGUMENT"
    launch_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "0",
            "--",
            "envcut-command-that-does-not-exist",
            secret_argument,
        ]
    )
    launch_output = capsys.readouterr()

    assert timeout_code == 2
    assert "exceeded" in timeout_output.err
    assert launch_code == 2
    assert secret_argument not in launch_output.err


def test_report_write_failure_returns_two(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    env_file = write_candidates(tmp_path, {})

    exit_code = main(
        [
            "minimize",
            "--env-file",
            str(env_file),
            "--expect-exit",
            "17",
            "--report",
            str(tmp_path),
            "--",
            sys.executable,
            "-c",
            "raise SystemExit(17)",
        ]
    )

    assert exit_code == 2
    assert "could not write report" in capsys.readouterr().err


def test_version_does_not_require_a_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == __version__
