"""Command-line interface."""

import argparse
import json
import math
import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from json import JSONDecodeError
from pathlib import Path
from typing import cast

from envcut import __version__
from envcut.core import minimize
from envcut.runner import ConfirmedProcessOracle, OracleConfig, RunStats, TargetError


class CliError(ValueError):
    """A safe user-facing command error."""


class DuplicateCandidateError(ValueError):
    """A JSON object repeated a candidate key."""


@dataclass(frozen=True, slots=True)
class MinimizeOptions:
    env_file: Path
    expect_exit: int
    stdout_contains: str | None
    stderr_contains: str | None
    timeout: float
    confirm_runs: int
    report: Path | None


def _object_without_duplicates(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateCandidateError(f"duplicate candidate key {key!r}")
        result[key] = value
    return result


def _load_candidates(path: Path) -> dict[str, str]:
    try:
        document = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise CliError(f"could not read UTF-8 candidate file {path}") from error

    try:
        parsed = cast(
            object,
            json.loads(document, object_pairs_hook=_object_without_duplicates),
        )
    except DuplicateCandidateError as error:
        raise CliError(str(error)) from error
    except JSONDecodeError as error:
        raise CliError(f"invalid JSON at line {error.lineno}, column {error.colno}") from error

    if not isinstance(parsed, dict):
        raise CliError("candidate file must contain a JSON object")

    candidates: dict[str, str] = {}
    for raw_name, raw_value in cast(dict[object, object], parsed).items():
        if not isinstance(raw_name, str):
            raise CliError("every candidate name must be a string")
        if not isinstance(raw_value, str):
            raise CliError(f"candidate {raw_name!r} must have a string value")
        if not raw_name:
            raise CliError("candidate names cannot be empty")
        if "=" in raw_name or "\0" in raw_name:
            raise CliError(f"candidate name {raw_name!r} cannot contain '=' or NUL")
        if "\0" in raw_value:
            raise CliError(f"candidate {raw_name!r} value cannot contain NUL")
        candidates[raw_name] = raw_value

    if os.name == "nt":
        normalized: dict[str, str] = {}
        for name in candidates:
            uppercase_name = name.upper()
            if uppercase_name in normalized:
                raise CliError(
                    f"candidate keys {normalized[uppercase_name]!r} and {name!r} "
                    "refer to the same Windows environment variable"
                )
            normalized[uppercase_name] = name

    return candidates


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envcut",
        description="Find the environment variables that actually cause a command to fail.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    minimize_parser = subparsers.add_parser(
        "minimize",
        help="reduce a candidate environment overlay",
    )
    minimize_parser.add_argument("--env-file", required=True, type=Path)
    minimize_parser.add_argument("--expect-exit", required=True, type=int)
    minimize_parser.add_argument("--stdout-contains")
    minimize_parser.add_argument("--stderr-contains")
    minimize_parser.add_argument("--timeout", default=30.0, type=float)
    minimize_parser.add_argument("--confirm-runs", default=2, type=int)
    minimize_parser.add_argument("--report", type=Path)
    return parser


def _parse_arguments(
    raw_arguments: Sequence[str],
) -> tuple[MinimizeOptions, tuple[str, ...]]:
    parser = _parser()
    if "--" not in raw_arguments:
        if any(argument in {"-h", "--help", "--version"} for argument in raw_arguments):
            parser.parse_args(raw_arguments)
        raise CliError("-- separator is required before the target command")

    separator = raw_arguments.index("--")
    namespace = parser.parse_args(raw_arguments[:separator])
    command = tuple(raw_arguments[separator + 1 :])
    if not command or not command[0]:
        raise CliError("a target command is required after --")
    if any("\0" in argument for argument in command):
        raise CliError("target command arguments cannot contain NUL")

    options = MinimizeOptions(
        env_file=cast(Path, namespace.env_file),
        expect_exit=cast(int, namespace.expect_exit),
        stdout_contains=cast(str | None, namespace.stdout_contains),
        stderr_contains=cast(str | None, namespace.stderr_contains),
        timeout=cast(float, namespace.timeout),
        confirm_runs=cast(int, namespace.confirm_runs),
        report=cast(Path | None, namespace.report),
    )
    if not math.isfinite(options.timeout):
        raise CliError("--timeout must be finite")
    if options.timeout <= 0:
        raise CliError("--timeout must be positive")
    if options.confirm_runs < 2:
        raise CliError("--confirm-runs must be at least 2")
    return options, command


def _make_report(
    *,
    options: MinimizeOptions,
    command: tuple[str, ...],
    candidates: dict[str, str],
    minimal: tuple[str, ...] | None,
    stats: RunStats,
) -> dict[str, object]:
    if minimal is None:
        status = "not-reproduced"
        minimal_keys: list[str] | None = None
        removed_keys: list[str] | None = None
    else:
        status = "minimal"
        minimal_keys = list(minimal)
        removed_keys = sorted(set(candidates) - set(minimal))

    return {
        "candidate_count": len(candidates),
        "command": {
            "argument_count": len(command) - 1,
            "executable": os.path.basename(command[0]),
        },
        "minimal_keys": minimal_keys,
        "oracle": {
            "expect_exit": options.expect_exit,
            "stderr_contains_configured": options.stderr_contains is not None,
            "stdout_contains_configured": options.stdout_contains is not None,
        },
        "removed_keys": removed_keys,
        "runs": {
            "cache_hits": stats.cache_hits,
            "confirm_runs": options.confirm_runs,
            "target_executions": stats.target_executions,
            "unique_subsets": stats.unique_subsets,
        },
        "schema": "envcut.report.v1",
        "status": status,
        "values_included": False,
    }


def _write_report(path: Path, report: dict[str, object]) -> None:
    try:
        path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except OSError as error:
        raise CliError(f"could not write report {path}") from error


def _print_minimal(
    minimal: tuple[str, ...],
    candidate_count: int,
    stats: RunStats,
) -> None:
    print(f"minimal cause: {len(minimal)} of {candidate_count} candidates")
    if minimal:
        for name in minimal:
            print(f"  {json.dumps(name, ensure_ascii=False)}")
    else:
        print("  (the base environment satisfies the oracle)")
    print(
        "target executions: "
        f"{stats.target_executions} "
        f"({stats.unique_subsets} unique subsets, {stats.cache_hits} cache hits)"
    )


def main(argv: Sequence[str] | None = None) -> int:
    raw_arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        options, command = _parse_arguments(raw_arguments)
        candidates = _load_candidates(options.env_file)
        oracle = ConfirmedProcessOracle(
            candidates=candidates,
            command=command,
            config=OracleConfig(
                expect_exit=options.expect_exit,
                stdout_contains=options.stdout_contains,
                stderr_contains=options.stderr_contains,
                timeout=options.timeout,
            ),
            confirm_runs=options.confirm_runs,
        )
        minimal = minimize(list(candidates), oracle)
        report = _make_report(
            options=options,
            command=command,
            candidates=candidates,
            minimal=minimal,
            stats=oracle.stats,
        )
        if options.report is not None:
            _write_report(options.report, report)
    except SystemExit as error:
        return cast(int, error.code)
    except (CliError, TargetError) as error:
        print(f"envcut: error: {error}", file=sys.stderr)
        return 2

    if minimal is None:
        print("full candidate set did not satisfy the oracle")
        return 1
    _print_minimal(minimal, len(candidates), oracle.stats)
    return 0
