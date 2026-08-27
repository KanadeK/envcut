# ADR 0001: Explicit overlays and value-free reports

Status: accepted

## Context

An automatic scan of the caller's full environment would be convenient, but it would also mix unrelated machine state into the experiment and create a strong risk of printing or persisting secrets. Shell command strings would add platform-specific quoting and injection hazards.

## Decision

Envcut accepts only an explicit JSON object of candidate names and values. It removes those names from a copy of the inherited environment, overlays the subset under test, and launches a direct argument vector without a shell.

Reports contain candidate names and aggregate outcomes, but never candidate values, full argv, stdout, or stderr.

## Consequences

- Experiments are intentional and portable across supported operating systems.
- Users must prepare the candidate list themselves.
- Unrelated inherited variables remain outside the reduction boundary.
- Reports are safer to share, although variable names can still reveal context.
- Shell pipelines require an explicit wrapper script chosen and reviewed by the user.

