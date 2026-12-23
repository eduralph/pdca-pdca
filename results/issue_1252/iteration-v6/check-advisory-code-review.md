# Advisory review — code-review — NOT COMPLETED

<!-- pdca:leaf-status startup-empty -->

Failure class: **startup infra — the leaf never ran.** Its configured command could not be launched at all (the binary is absent, or not executable), or the harness did not launch it: the harness could not write the sandbox policy the leaf must run under, or the leaf's command is not one the harness can confine (the error log names which). Either way nothing reviewed the diff — this is NOT an empty verdict. A plain re-run will fail the same way: fix the leaf's `argv` / PATH, or what the error log names, first (`pdca doctor` checks each command leaf's CLI), then re-run. See `check-advisory-code-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'code-review' did not produce findings (the harness could not write the sandbox policy the leaf must run under to /tmp/pdca-advisory-szb2tfe_/.claude/settings.json (OSError: [Errno 28] No space left on device: '/tmp/pdca-advisory-szb2tfe_/.claude'); so the harness did NOT spawn the leaf: it would have re-run the bundle's code outside the sandbox policy that keeps your credentials from it); re-run it or adjudicate by hand.
