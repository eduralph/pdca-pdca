# Advisory code review: issue 1293

No correctness bug found that needs a rebuild or a human decision, so there are no NEEDS-HUMAN items. Three optional nits follow.

## Findings (optional)

- `template/src/pdca_harness/gates.py:1733`: the hint "`~` and variables are not expanded" appears only when the first word starts with `~` or contains `$`. The docs also rule out wildcards (`docs/05-check.md:149`), and the upgrade note lists them as a form that used to work. I resolved `/opt/*/x.sh`: the row says only `is not found: /opt/*/x.sh`, with no hint about expansion. A backtick in the word gets no hint either. Testing for `*`, `?`, `[` and a backtick as well would cover both. The outcome is already right: the row fails and nothing runs.
- `template/src/pdca_harness/publish.py:1545`: `_t4_passes` now returns `True`, `False` or `None`, and both refusals are falsy. Only `_through_t4` (`publish.py:1621`) tells them apart. This is correct today, but a later caller that writes `is False` would miss the configuration error. Printing the "fix them and retry" line where the gate fails would keep a plain bool.
- `template/src/pdca_harness/flow.py:5523`: the reworded "publish texts not ready" line is not tested for the case it was reworded for. `T4AtPublish` in `template/tests/test_gates_relative_runner.py` calls `publish._through_t4` directly, so no test drives a T4 configuration error through the flow.

## What was checked

- **Callers:** `_run_one` and `_t4_passes` are the only production callers of `_delegated_cmd`. Both pass `cfg.root` and unpack the new three-part result.
- **First-word parsing:** I ran `_delegated_cmd` on 20 runner spellings, among them redirects, quotes, assignments, shell built-ins, globs, a trailing carriage return and unbalanced quotes. None raised. Each one refused gave an error and an empty command.
- **Earlier rounds:** the trailing `/` and `/.` paths, the operator directly after an absolute path, the `$0` spelling, the separate parent directories in the fixture and the `.` built-in note are each addressed in code, tests or docs.
- **Flow and carry:** the configuration wording needs every failing gating row to be a runner error. A real failure beside it keeps the old wording, and an `unverifiable` row is still named.
- **Tests:** I ran `tests.test_gates_relative_runner` and `tests.test_t4_publish_gate` on the patched tree: 50 tests, all passing. I did not re-run the full suite; its gate row reads `pass`.

<!-- pdca:leaf-complete -->
