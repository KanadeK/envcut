# Envcut v0.1 Specification

Status: accepted for implementation.

## Problem

A command fails only when some combination of environment variables is present. Large CI, editor, SDK, and shell environments make manual deletion slow and error-prone. Envcut repeatedly runs a safe, replayable target command and returns a 1-minimal subset of an explicit candidate overlay that still satisfies a failure oracle.

## Scope

Envcut v0.1:

- reads candidate variables from a UTF-8 JSON object whose keys and values are strings;
- starts every target from the current process environment with all candidate keys removed;
- overlays only the subset under test;
- launches a direct argument vector with no shell;
- evaluates an exact expected exit code and optional literal stdout/stderr predicates;
- confirms every newly observed subset more than once and aborts on disagreement;
- writes a deterministic, value-free JSON report when requested.

Envcut v0.1 does not discover variables, parse shell strings, sandbox commands, modify the parent environment, send network requests, minimize files or arguments, or infer a flaky result.

## Command

```text
envcut minimize --env-file candidates.json --expect-exit 17 \
  [--stdout-contains TEXT] [--stderr-contains TEXT] \
  [--timeout SECONDS] [--confirm-runs COUNT] [--report report.json] \
  -- COMMAND [ARG ...]
```

Defaults:

- `--timeout 30`
- `--confirm-runs 2`

The `--` separator is required so target arguments cannot be mistaken for Envcut options.

## Oracle

A run is interesting when all configured predicates are true:

1. the process exit code equals `--expect-exit`;
2. stdout contains `--stdout-contains`, when supplied;
3. stderr contains `--stderr-contains`, when supplied.

Every distinct subset is executed `confirm-runs` times on first observation. Mixed results for the same subset are instability, not a false oracle. Envcut aborts rather than manufacturing a conclusion.

## Reduction contract

Input order is canonicalized by variable name. The reducer uses deterministic delta debugging and caches confirmed subset results.

A successful result is 1-minimal:

- the returned subset satisfies the oracle; and
- removing any single returned key makes the oracle false.

The empty set is a valid result when the base environment alone reproduces the oracle. If the complete candidate set does not reproduce it, minimization does not start.

## Process environment

For each run:

1. copy Envcut's inherited environment;
2. remove every candidate key;
3. add the current candidate subset and its supplied values;
4. execute the target directly with `shell=False`.

This isolates candidate membership while keeping unrelated ambient state stable. Envcut cannot guarantee repeatability when the target depends on time, files, services, network state, or other changing inputs.

## Boundary validation

The candidate file must be a JSON object with unique string keys and string values. Names must be non-empty and cannot contain `=` or NUL; values cannot contain NUL. Duplicate JSON keys are rejected.

`--timeout` must be positive. `--confirm-runs` must be at least 2. A command and expected exit code are required.

## Exit codes

- `0`: minimization succeeded, including an empty minimal subset;
- `1`: the complete candidate set did not satisfy the oracle;
- `2`: invalid input, unstable target, timeout, launch failure, or report-write failure.

Target exit codes are evidence for the oracle and are never forwarded as Envcut's own exit code.

## Output and privacy

Human output and JSON reports may include variable names, predicate configuration, counts, and status. They must not include:

- candidate values;
- the full target argument vector;
- captured stdout or stderr.

The command summary contains only the executable basename and argument count. Variable names can still reveal context; users should choose report destinations accordingly.

Report schema `envcut.report.v1`:

```json
{
  "schema": "envcut.report.v1",
  "status": "minimal",
  "oracle": {
    "expect_exit": 17,
    "stdout_contains_configured": false,
    "stderr_contains_configured": true
  },
  "command": {
    "executable": "python",
    "argument_count": 3
  },
  "candidate_count": 4,
  "minimal_keys": ["BAD_MODE", "REGION"],
  "removed_keys": ["NOISE_A", "NOISE_B"],
  "runs": {
    "target_executions": 14,
    "unique_subsets": 7,
    "cache_hits": 2,
    "confirm_runs": 2
  },
  "values_included": false
}
```

When the complete candidate set does not reproduce the oracle, `status` is
`not-reproduced` and both `minimal_keys` and `removed_keys` are `null`.
`argument_count` excludes the executable itself.

## Threat model

Envcut is not a sandbox. The target runs repeatedly with the caller's identity, permissions, working directory, and unrelated inherited environment. Users must choose a command that is safe to replay and should prefer a disposable fixture or dry-run mode.

The primary confidentiality risk is accidental disclosure of secrets in candidate values or captured streams. Envcut keeps both in memory only for process execution and does not echo or persist them. A target command can still disclose its own data independently.

## Success criteria

The release is acceptable only when:

- unit tests prove 1-minimality, empty-result behavior, non-reproduction, caching, and determinism;
- integration tests prove environment construction, oracle conjunction, timeout, launch failure, and instability handling;
- CLI tests prove input validation, privacy, report schema, and all three exit-code classes;
- a documented example reduces at least four candidates to a two-variable cause;
- Linux and Windows CI pass;
- the wheel installs in a clean environment and the installed CLI completes the example;
- the public GitHub tag, Release, and wheel/sdist assets are verified.
