# Security policy

## Supported version

Security fixes are applied to the latest `0.1.x` release.

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting for this repository. Do
not put secrets, candidate files, command output, or exploit details in a
public issue.

## Execution boundary

Envcut is not a sandbox. It repeatedly runs the supplied command with the
caller's identity, permissions, working directory, and unrelated inherited
environment. Only use commands that are safe to replay.

Envcut deliberately excludes candidate values, full command arguments, stdout,
and stderr from its own reports. Variable names may still reveal context, and
the target process can independently write files, access the network, or print
data.
