"""Confirmed process oracle for environment subsets."""

import os
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from os import PathLike


class TargetError(RuntimeError):
    """Base class for target execution failures."""


class TargetLaunchError(TargetError):
    """The target process could not be started."""


class TargetTimeoutError(TargetError):
    """The target process exceeded its configured timeout."""


class UnstableTargetError(TargetError):
    """Repeated runs of the same subset disagreed."""


@dataclass(frozen=True, slots=True)
class OracleConfig:
    expect_exit: int
    stdout_contains: str | None = None
    stderr_contains: str | None = None
    timeout: float = 30.0


@dataclass(frozen=True, slots=True)
class RunStats:
    target_executions: int
    unique_subsets: int
    cache_hits: int


class ConfirmedProcessOracle:
    """Run and cache a target command for confirmed candidate subsets."""

    def __init__(
        self,
        *,
        candidates: Mapping[str, str],
        command: Sequence[str],
        config: OracleConfig,
        confirm_runs: int,
        base_environment: Mapping[str, str] | None = None,
        cwd: str | PathLike[str] | None = None,
    ) -> None:
        self._candidates = dict(candidates)
        self._command = tuple(command)
        self._config = config
        self._confirm_runs = confirm_runs
        self._base_environment = dict(os.environ if base_environment is None else base_environment)
        self._cwd = cwd
        self._cache: dict[tuple[str, ...], bool] = {}
        self._target_executions = 0
        self._cache_hits = 0

    @property
    def stats(self) -> RunStats:
        return RunStats(
            target_executions=self._target_executions,
            unique_subsets=len(self._cache),
            cache_hits=self._cache_hits,
        )

    def _environment_for(self, selected: tuple[str, ...]) -> dict[str, str]:
        if os.name == "nt":
            candidate_names = {name.upper() for name in self._candidates}
            environment = {
                name: value
                for name, value in self._base_environment.items()
                if name.upper() not in candidate_names
            }
        else:
            environment = {
                name: value
                for name, value in self._base_environment.items()
                if name not in self._candidates
            }
        environment.update((name, self._candidates[name]) for name in selected)
        return environment

    def _run_once(self, environment: Mapping[str, str]) -> bool:
        self._target_executions += 1
        try:
            completed = subprocess.run(
                self._command,
                capture_output=True,
                check=False,
                cwd=self._cwd,
                env=environment,
                shell=False,
                timeout=self._config.timeout,
            )
        except subprocess.TimeoutExpired as error:
            raise TargetTimeoutError(f"target exceeded {self._config.timeout:g} seconds") from error
        except OSError as error:
            executable = os.path.basename(self._command[0])
            raise TargetLaunchError(f"could not start target executable {executable!r}") from error

        return (
            completed.returncode == self._config.expect_exit
            and (
                self._config.stdout_contains is None
                or self._config.stdout_contains.encode("utf-8") in completed.stdout
            )
            and (
                self._config.stderr_contains is None
                or self._config.stderr_contains.encode("utf-8") in completed.stderr
            )
        )

    def __call__(self, selected: Sequence[str]) -> bool:
        subset = tuple(sorted(selected))
        if subset in self._cache:
            self._cache_hits += 1
            return self._cache[subset]

        environment = self._environment_for(subset)
        results = tuple(self._run_once(environment) for _ in range(self._confirm_runs))
        if len(set(results)) != 1:
            raise UnstableTargetError(
                "target produced inconsistent oracle results for the same candidate subset"
            )

        result = results[0]
        self._cache[subset] = result
        return result
