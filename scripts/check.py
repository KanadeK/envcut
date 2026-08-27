"""Run the complete local and CI release gate."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[1]
UV_CACHE = ROOT / ".uv-cache"


def run(*command: str) -> None:
    print(f"+ {shlex.join(command)}", flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def uv(*arguments: str) -> None:
    run("uv", "--cache-dir", str(UV_CACHE), *arguments)


def verify_example_report(path: Path) -> None:
    report = cast(
        dict[str, object],
        json.loads(path.read_text(encoding="utf-8")),
    )
    if report.get("minimal_keys") != ["BAD_MODE", "REGION"]:
        raise RuntimeError("example did not reduce to BAD_MODE and REGION")
    if report.get("values_included") is not False:
        raise RuntimeError("example report did not preserve the value-free contract")


def main() -> int:
    uv("lock", "--check")
    uv("run", "ruff", "format", "--check", "src", "tests", "scripts", "examples")
    uv("run", "ruff", "check", "src", "tests", "scripts", "examples")
    uv("run", "mypy", "src", "tests", "scripts", "examples")

    with tempfile.TemporaryDirectory(
        prefix=".envcut-gate-",
        dir=ROOT,
    ) as raw_directory:
        temporary = Path(raw_directory)
        os.environ["COVERAGE_FILE"] = str(temporary / "coverage")
        uv(
            "run",
            "pytest",
            "-p",
            "no:cacheprovider",
            "--basetemp",
            str(temporary / "pytest"),
        )
        uv(
            "run",
            "pip-audit",
            "--cache-dir",
            str(temporary / "audit-cache"),
            "--local",
            "--skip-editable",
        )

        source_report = temporary / "source.report.json"
        run(
            sys.executable,
            "-m",
            "envcut",
            "minimize",
            "--env-file",
            str(ROOT / "examples" / "candidates.json"),
            "--expect-exit",
            "17",
            "--stderr-contains",
            "configuration collision",
            "--report",
            str(source_report),
            "--",
            sys.executable,
            str(ROOT / "examples" / "demo_target.py"),
        )
        verify_example_report(source_report)

        uv("build")
        wheel = ROOT / "dist" / "envcut-0.1.0-py3-none-any.whl"
        source = ROOT / "dist" / "envcut-0.1.0.tar.gz"
        if not wheel.is_file() or not source.is_file():
            raise RuntimeError("build did not create the v0.1.0 wheel and source archive")

        environment = temporary / "wheel-smoke"
        uv("venv", "--python", sys.executable, str(environment))
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        console = environment / ("Scripts/envcut.exe" if os.name == "nt" else "bin/envcut")
        uv(
            "pip",
            "install",
            "--python",
            str(python),
            "--no-deps",
            str(wheel),
        )
        run(str(console), "--version")

        installed_report = temporary / "installed.report.json"
        run(
            str(console),
            "minimize",
            "--env-file",
            str(ROOT / "examples" / "candidates.json"),
            "--expect-exit",
            "17",
            "--stderr-contains",
            "configuration collision",
            "--report",
            str(installed_report),
            "--",
            str(python),
            str(ROOT / "examples" / "demo_target.py"),
        )
        verify_example_report(installed_report)

    print("Envcut release gate: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
