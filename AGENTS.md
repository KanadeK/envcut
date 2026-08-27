# Envcut Project Rules

## Product boundary

- Envcut is an offline Python CLI that minimizes an explicit JSON object of candidate environment variables against a repeatable command oracle.
- Version 0.1 accepts direct argv only. Never add shell parsing, inherited-environment discovery, network calls, or secret-value reporting without a new decision record.
- A successful result must be 1-minimal: removing any one remaining candidate makes the oracle false.

## Safety and privacy

- Run target commands with the caller's permissions and say so plainly in user-facing documentation.
- Validate only boundary data: CLI arguments, JSON input, process launch, timeout, and report writes.
- Fail fast on invalid input, launch errors, timeouts, or inconsistent confirmation runs.
- Never print or persist candidate values, full command arguments, stdout, or stderr. Reports may contain variable names and aggregate run results.

## Development

- Python 3.11+; no runtime dependencies.
- Add a failing test before behavior changes, then make the smallest implementation that passes.
- Keep the reducer pure. Process execution belongs in the runner and CLI translation belongs in the CLI.
- Do not add speculative compatibility layers, abstractions, or fallback behavior.

## Verification

- Run `python scripts/check.py` before every release.
- The gate must cover formatting/lint, types, tests with branch coverage, package build, audit, examples, and a clean-wheel smoke test.
- Stage exact paths. Do not use `git add .` or `git add -A`.
