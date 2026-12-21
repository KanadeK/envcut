# Envcut

[![CI](https://github.com/KanadeK/envcut/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/envcut/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/envcut)](https://github.com/KanadeK/envcut/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](https://www.python.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

**Find the environment variables that actually cause a command to fail.**

A CI job works locally. A compiler breaks only in one shell. An editor plugin
inherits hundreds of variables, but the failure needs only two. Envcut runs a
safe reproduction repeatedly and reduces an explicit candidate overlay to one
deterministic, 1-minimal cause.

```text
4 candidates → "BAD_MODE" + "REGION"
```

No runtime dependencies. No shell parsing. No candidate values or captured
command output in reports.

## Quick start

Clone the repository and install the locked development environment:

```text
uv sync --locked
```

Run the included four-variable reproduction:

```text
uv run envcut minimize --env-file examples/candidates.json --expect-exit 17 --stderr-contains "configuration collision" --report report.json -- uv run python examples/demo_target.py
```

Expected result:

```text
minimal cause: 2 of 4 candidates
  "BAD_MODE"
  "REGION"
```

Envcut removes every candidate key from a copy of its inherited environment,
adds only the subset under test, and runs the target directly. The example
really launches the target for each confirmed subset; it is not a simulated UI.

## Install the release

```text
python -m pip install https://github.com/KanadeK/envcut/releases/download/v0.1.0/envcut-0.1.0-py3-none-any.whl
envcut --version
```

## Candidate file

The input is a UTF-8 JSON object. Values must be strings:

```json
{
  "COMPILER_MODE": "strict",
  "FEATURE_SET": "preview",
  "REGION": "west"
}
```

Envcut intentionally does not scrape the whole inherited environment. Explicit
candidates keep the experiment understandable and avoid turning a diagnostic
report into a secret dump.

## Oracle

The complete predicate is a conjunction:

- exact `--expect-exit`;
- literal `--stdout-contains`, when provided;
- literal `--stderr-contains`, when provided.

Every new subset runs twice by default. If confirmations disagree, Envcut exits
with an error instead of presenting a flaky result. Use `--confirm-runs` to
raise the confirmation count and `--timeout` to bound each target run.

## Result guarantee

The returned set is 1-minimal: the oracle is true for the result, and removing
any one remaining key makes it false. That is a useful local explanation, but
it is not a promise of the globally smallest cardinality or every alternative
cause.

## Reports

`--report PATH` writes deterministic JSON containing names, status, oracle
configuration flags, and execution counts. It never contains:

- candidate values;
- the full target argument vector;
- captured stdout or stderr.

Variable names can still reveal context. Treat the report accordingly.

## Exit codes and repair path

| Code | Meaning | Next action |
| --- | --- | --- |
| `0` | A minimal cause was found, including an empty result | Inspect the named keys and report |
| `1` | The full candidate overlay did not reproduce the oracle | Verify the command, predicates, and missing candidates |
| `2` | Input, launch, timeout, instability, or report-write failure | Follow the exact error and the troubleshooting guide |

See [Troubleshooting](docs/troubleshooting.md) for concrete repair steps for
every failure class.

## Safety boundary

Envcut is not a sandbox. The target runs repeatedly with your identity,
permissions, working directory, and unrelated inherited environment. Choose a
command that is safe to replay; prefer a disposable fixture or dry-run mode.

## Why this project

Generic delta debuggers minimize files or arbitrary inputs. Environment tools
can show what changed. Envcut focuses on the missing operational seam: construct
candidate process environments, confirm an exit/output oracle, and return a
privacy-limited causative subset. The closest-project comparison and rejected
directions are recorded in [Novelty research](docs/research.md).

## Development and acceptance

```text
uv sync --locked
uv run python scripts/check.py
```

The release gate runs format/lint, strict types, branch coverage, dependency
audit, the real example, wheel/sdist builds, and a clean-wheel installed CLI
test. CI runs the same gate on Linux/Python 3.11 and Windows/Python 3.14.

See [Contributing](CONTRIBUTING.md), the [v0.1 specification](docs/spec.md), and
the [security policy](SECURITY.md).

## License

MITNC-1.0
