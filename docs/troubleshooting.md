# Troubleshooting

Envcut exits with `0` after a successful reduction, `1` when the complete
candidate set does not reproduce the oracle, and `2` when the experiment
cannot produce a trustworthy result.

## The complete set does not reproduce the oracle

Envcut did run the command, but the expected exit/output combination was false.

1. Run the same safe target once with all candidate variables set.
2. Check `--expect-exit` and the literal stdout/stderr needles.
3. Add any missing candidate variables to the JSON object.
4. Remove changing inputs such as network responses, clocks, and shared files.
5. Re-run Envcut after the full overlay reproduces reliably.

Do not change the oracle merely to force exit code `0`; it must describe the
failure you are actually investigating.

## The target is unstable

Two confirmations of the same subset disagreed. Envcut stops because a reduced
set would be misleading.

1. Run the target repeatedly outside Envcut.
2. Replace external services with fixtures and isolate mutable files.
3. Seed randomness and disable parallel work when the target supports it.
4. Confirm the command is safe to replay before trying again.

`--confirm-runs` can increase confidence after the target is stable. It does
not repair flakiness.

## The target timed out

Use a smaller safe reproduction when possible. Otherwise raise `--timeout`
to a value that covers a normal run. Every unique subset runs at least twice,
so a slow target multiplies total reduction time.

## The target cannot be started

Envcut does not invoke a shell. Put the executable and each argument after the
required `--` separator:

```text
envcut minimize ... -- python path/to/reproduction.py
```

Use an executable available on `PATH` or its absolute path. For pipelines,
redirection, or shell built-ins, create a reviewed wrapper script and pass that
script directly.

## The candidate file is rejected

The file must be UTF-8 JSON with one top-level object. Every value must be a
string, keys must be unique, and names cannot be empty or contain `=` or NUL.
Values cannot contain NUL.

Valid:

```json
{
  "FEATURE_MODE": "strict",
  "REGION": "west"
}
```

## The report cannot be written

The parent directory must already exist and be writable. Envcut does not create
directories because a typo should fail fast instead of silently writing
somewhere unexpected.

## The result is smaller but not the smallest possible

Envcut guarantees one deterministic 1-minimal result: no single remaining key
can be removed while preserving the oracle. It does not promise the globally
smallest cardinality or enumerate every alternative cause.
