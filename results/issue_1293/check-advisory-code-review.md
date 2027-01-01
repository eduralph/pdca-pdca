# Advisory code review: issue 1293

No correctness bug found, and nothing for a human to adjudicate. One optional nit:

- Nit, no action required: `docs/10-upgrading-an-instance.md:191` (cause: `template/src/pdca_harness/gates.py:1726`). The note on paths the shell has to expand names variables and wildcards, but not command substitution. The old check let `/opt/$(uname -m)/x.sh` through to the shell; it is now refused, which fits the brief's fail-closed rule. Its error gives the looked-up path as `/opt/$`, because the word ends at `(`. The full runner is in the same message, so the cause can still be found.

## What was checked

- **First-word parsing** (`template/src/pdca_harness/gates.py:1685`, `:1699`): I ran random runner texts mixing quotes, escapes, line continuations, operators, comments and assignments. For the 1973 that resolved to a script, `/bin/sh` gave the same stdout for the original text (run from the instance root) and the rewritten command. This did not cover the refused texts.
- **Callers** (`gates.py:1847`, `publish.py:1573`): both use the new three-value return. The new `None` from `_t4_passes` is handled by its only caller, `_through_t4` (`publish.py:1621`).
- **Configuration-error wording** (`flow.py:2703`, `flow.py:3456`, `publish.py:1732`): by reading, it applies only when every failing gating row (at publish, every `host_ci` row that did not pass) is a runner error. A real failure beside it keeps the failure wording.
- **Tests** (`template/tests/test_gates_relative_runner.py`): all 40 pass here. The `host_ci` cases at Check and publish now need the patch marker (`:513`, `:522`), which closes the round 3 finding. I did not re-run the full suites; `gate-logs/T3-suite.log` records them as OK.
- **Reuse and efficiency**: one resolution rule serves every gate path. `shlex` does not end words where the shell does, so the small parser is justified. No needless work in a hot path.

<!-- pdca:leaf-complete -->
