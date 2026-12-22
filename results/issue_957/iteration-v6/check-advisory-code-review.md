# Advisory code review: issue 957 / guard-loads-pinned-bashwalker

Two lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every line cited is on the patched target at `$PDCA_TARGET`.

**Verdict: I found no correctness defect, and nothing needs a human to decide.** The one finding below is a small cleanup.

## Correctness checks (no findings)

- **Hook control flow** (`template/.claude/hooks/builder_guard.py:358-395`): every path ends in `_exit(0|2)`.
  - The `BaseException` handler at `:376-379` sends any failure to `_no_parser`. That returns 2 for a line that names `gh`, and 0 when no command has been read yet, which the brief allows.
  - `_exit` (`:382-390`) flushes the streams and then calls `os._exit`. This stops a failing flush at shutdown from turning the exit code into 120. It also means the parent never waits on the reader threads of a child that was killed after the timeout.
- **Re-run protocol** (`:291-325`):
  - The command goes to the child as ASCII JSON (`:305`, read back at `:338`), so the UTF-16 and Latin-1 decoding problem from iteration 5 cannot happen again.
  - The child's exit code counts as a verdict only when the child also prints the `_LOADED` line (`:320`).
  - A relative `PDCA_GUARD_PYTHON` is refused before any candidate starts (`:296-298`). A set value never falls back to `.venv` (`:299`).
  - The `.venv` search follows the brief's order and uses `os.path.exists`, so a dangling symlink is skipped (`:276-288`).
  - Only `communicate` has a time limit (`:312`); the parent's own import attempt does not, as the brief specifies.
- **JSON shape handling** (`:328-355`): a non-dict body, a non-dict `tool_input` or a non-string `command` gives `""`, so the hook exits 0 without starting a candidate. This is the criterion (6) carve-out.
- **Driver env** (`template/src/pdca_harness/leaves.py:829-853`):
  - The input env is never mutated, and `None` stays `None` on a probe miss, on an existing non-empty value, or when `drop` names the key.
  - The probe is `find_spec`, cached with `lru_cache` for hits and misses alike, and it never imports bashwalker.
  - `run_publish` now uses the same `_spawn_env` composition as `_invoke` (`:8006`). That keeps the publisher git pre-check's env equal to the spawn's env, so nothing drifts.
- **Tests can fail:**
  - The iteration-5 gaps are now covered: an exit-0 or exit-2 child that never printed the marker (`template/tests/test_guard_parser.py:456-477`), and a probe that misses or raises with `None` kept (`:730-737`).
  - The C4 log shows red without the fix and green with it.
  - In T3, the shared skip helper's reason ("needs bashwalker") appears 0 times. On the gate's `.venv`, every parser cell ran.

## Reuse / simplification

- `template/tests/test_guard_shim.py:23-29`, `template/tests/test_driver_slice.py:34-40`, `template/tests/test_leaf_workspace_admission.py:74-80` and `template/tests/test_builder_sandbox_claude.py:91-97` each repeat the same 6-line `spec_from_file_location` / `exec_module` block. Each one runs the whole of `test_guard_parser.py` again under a fresh module object.
  - Each copy therefore has its own `_PARSER_PROBLEM` cache (`template/tests/test_guard_parser.py:125-147`). A full discover pays for the isolated `-I` probe subprocess up to five times instead of once.
  - Possible fix: register the loaded module in `sys.modules["guard_parser_cells"]` and reuse it if it is already there, or move `require_bashwalker` into a small helper module next to the tests.
  - The cost is a few hundred ms and some duplicated lines. Behaviour is correct, so this is advisory only (P3).

<!-- pdca:leaf-complete -->
