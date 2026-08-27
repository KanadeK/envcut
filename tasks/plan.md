# Implementation plan

## Phase 1 — contract and repository

- Record the product boundary, threat model, interface, and success criteria.
- Initialize a standalone Git repository on `main`.
- Commit the accepted specification before implementation.

## Phase 2 — test-driven core

- Write reducer tests for determinism, 1-minimality, empty results, caching, and non-reproduction.
- Implement the pure deterministic reducer.
- Write runner tests for environment construction, conjunctive predicates, timeout, launch failure, and instability.
- Implement process execution and confirmed caching.

## Phase 3 — product surface

- Write CLI tests for validation, privacy, reports, and exit codes.
- Implement the `envcut minimize` command.
- Add a real four-to-two candidate example and failure-path examples.
- Write README, troubleshooting, security, and contribution guidance.

## Phase 4 — release engineering

- Add lint, type, coverage, audit, build, example, and clean-install gates.
- Add Linux and Windows CI plus tag-driven package build.
- Review the diff for correctness, security, scope, and documentation.
- Build wheel and sdist locally and verify an installed CLI.

## Phase 5 — public release

- Create the public GitHub repository only after the local gate passes.
- Push `main`, observe remote CI, create annotated `v0.1.0`, and publish a GitHub Release with wheel and sdist.
- Verify the remote default branch, CI, tag, release assets, contributors, and a fresh install from the downloaded wheel.
- Send the verified release URL and commands to the repository owner by Gmail.

