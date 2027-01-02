# Advisory code review: issue 1293

No correctness bug found that needs a human or another build round. There are two minor (P3) notes, neither blocking.

## Findings

- `template/src/pdca_harness/flow.py:5523` (P3, wording): in a flow run, a T4 row refused for a runner configuration error is still followed by "publish texts not ready (draft/T4 failed); … fix and run `pdca publish`". `_t4_passes` returns `None` for this case (`template/src/pdca_harness/publish.py:1579`) and `_through_t4` drops the "fix them" line, but `draft_texts` collapses it to `False` (`template/src/pdca_harness/publish.py:169`), so the flow cannot tell the two apart. The correct configuration-error line is printed earlier in the same run, so the cause is not lost. The new T4 cells stop at `publish._through_t4` (`template/tests/test_gates_relative_runner.py:464`) and do not see the flow's line.
- `template/src/pdca_harness/gates.py:41` (P3, documentation): the module docstring lists the additive row keys (`log`, `duration_secs`, `log_error`, `no_command`), but not the new `runner_error`. That key is set at `template/src/pdca_harness/gates.py:1830`, persisted in `check-gates.json` and `host-ci.json`, and read by `runner_misconfigured` (`template/src/pdca_harness/gates.py:1737`).

## What was checked

- **Runner resolution** (`template/src/pdca_harness/gates.py:1677`): called directly with about 20 runner strings, including quoted and escaped first words, leading whitespace, tabs, trailing backslash, empty quotes, NUL, `.`/`..`, a directory, `~`/`$VAR`, and shell operators attached to the first word. None raised, and only the first word was rewritten. An operator attached to it (`./x.sh>log`) is a configuration error, which matches the brief's fail-closed rule.
- **Callers**: `_run_one` and `_t4_passes` are the only callers of `_delegated_cmd`, and both use the new three-value return.
- **Run versus recorded command**: the row's `oracle` is the configured text and the gate log gets the resolved command. No code in `src/` was found executing `oracle`.
- **Wave stop and carry**: only failing gating rows are considered, so a mixed failure keeps the failure wording and an advisory error stops nothing.
- **Tests**: `tests.test_gates_relative_runner` was re-run here on the patched target: 35 tests, OK. The frozen C4 log shows it red without the fix. The full suite was not re-run; its result is taken from the T3 row in `check-gates.json`.
- **Reuse and efficiency**: no existing helper is duplicated, and the added work is one path check per delegated row.

<!-- pdca:leaf-complete -->
