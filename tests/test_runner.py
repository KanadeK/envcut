import os
import sys
from pathlib import Path

import pytest

from envcut.runner import (
    ConfirmedProcessOracle,
    OracleConfig,
    TargetLaunchError,
    TargetTimeoutError,
    UnstableTargetError,
)


def test_builds_subset_environment_and_caches_confirmation() -> None:
    base_environment = dict(os.environ)
    base_environment.update({"CAUSE": "inherited", "KEEP": "yes", "NOISE": "inherited"})
    source = (
        "import os;"
        "ok = os.environ.get('CAUSE') == 'on' "
        "and os.environ.get('KEEP') == 'yes' "
        "and 'NOISE' not in os.environ;"
        "raise SystemExit(17 if ok else 3)"
    )
    oracle = ConfirmedProcessOracle(
        candidates={"CAUSE": "on", "NOISE": "unused"},
        command=[sys.executable, "-c", source],
        config=OracleConfig(expect_exit=17),
        confirm_runs=2,
        base_environment=base_environment,
    )

    assert oracle(("CAUSE",))
    assert oracle(("CAUSE",))
    assert oracle.stats.target_executions == 2
    assert oracle.stats.unique_subsets == 1
    assert oracle.stats.cache_hits == 1


def test_combines_exit_stdout_and_stderr_predicates() -> None:
    source = (
        "import sys;sys.stdout.write('ready');sys.stderr.write('diagnostic');raise SystemExit(9)"
    )
    matching = ConfirmedProcessOracle(
        candidates={},
        command=[sys.executable, "-c", source],
        config=OracleConfig(
            expect_exit=9,
            stdout_contains="ready",
            stderr_contains="diagnostic",
        ),
        confirm_runs=2,
    )
    non_matching = ConfirmedProcessOracle(
        candidates={},
        command=[sys.executable, "-c", source],
        config=OracleConfig(expect_exit=9, stderr_contains="missing"),
        confirm_runs=2,
    )

    assert matching(())
    assert not non_matching(())


def test_timeout_aborts_the_experiment() -> None:
    oracle = ConfirmedProcessOracle(
        candidates={},
        command=[sys.executable, "-c", "import time; time.sleep(1)"],
        config=OracleConfig(expect_exit=0, timeout=0.01),
        confirm_runs=2,
    )

    with pytest.raises(TargetTimeoutError, match="exceeded"):
        oracle(())


def test_launch_failure_aborts_without_echoing_arguments() -> None:
    secret_argument = "do-not-print-this"
    oracle = ConfirmedProcessOracle(
        candidates={},
        command=["envcut-command-that-does-not-exist", secret_argument],
        config=OracleConfig(expect_exit=0),
        confirm_runs=2,
    )

    with pytest.raises(TargetLaunchError) as caught:
        oracle(())

    assert "envcut-command-that-does-not-exist" in str(caught.value)
    assert secret_argument not in str(caught.value)


def test_mixed_confirmation_results_are_unstable(tmp_path: Path) -> None:
    fixture = Path(__file__).parent / "fixtures" / "flaky_target.py"
    oracle = ConfirmedProcessOracle(
        candidates={},
        command=[sys.executable, str(fixture), str(tmp_path / "state")],
        config=OracleConfig(expect_exit=17),
        confirm_runs=2,
    )

    with pytest.raises(UnstableTargetError, match="inconsistent"):
        oracle(())
