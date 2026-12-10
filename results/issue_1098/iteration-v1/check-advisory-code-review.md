# Advisory code review: issue #1098 (gemini builder argv and launch env)

Lens: correctness bugs the patch introduces, plus reuse and simplification. Line numbers are from the patched target at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:466` / `:486-492`: `gemini_argv_unconfined` reads every word of the spawned argv as a gemini-cli option, starting at `argv[0]`. It does not find where gemini-cli's own arguments begin. A launcher or wrapper in `[leaves.builder] argv` with a short `-s` of its own therefore reads as "sandbox on". Two examples:
  - `["timeout", "-s", "KILL", "3600", "gemini"]` (`-s` is timeout's signal flag);
  - `["sudo", "-s", ..., "gemini"]`.

  In both, gemini-cli gets no `-s`, but there is no `ran unconfined` line, and `_gemini_sandbox_env` (`leaves.py:5928`) forces `SANDBOX=""` / `GEMINI_SANDBOX=true` on a process that never sees `-s`. Because `GEMINI_SANDBOX=true` overrides argv (`sandboxConfig.ts:51-57`), gemini may then sandbox after all. The problem is that confinement is decided by a word the driver did not attribute to gemini. The brief requires the opposite ("any argv spelling Do cannot classify prints the line"). The peer reader `codex_options` (`families.py:238-262`) at least knows its CLI's valued options. Possible fix: start reading after the first word whose basename is `gemini` (or that names `@google/gemini-cli`), and treat an argv with no such word as unread (print the line). Add a test cell such as `["timeout", "-s", "KILL", "60", "gemini"]` that expects the line.
- `template/src/pdca_harness/leaves.py:5977-5979`: this applies only on a case-insensitive host (`PATHEXT`), with two case variants of `GEMINI_SANDBOX` inherited, one enabling (e.g. `GEMINI_SANDBOX=docker`) and one disabling (`gemini_sandbox=false`). Then the `all(...)` test fails, and `only("GEMINI_SANDBOX", "true")` replaces the operator's `docker` with `true`, so the backend choice is lost. The sandbox stays on, so the result is still fail-closed. This is a P3 edge case, not a blocker. If addressed, keep the first enabling value instead of writing `true`.
- T3 (`gate-logs/T3-suite.log`, non-gating) failed twice, and neither failure traces to this diff:
  - `test_render_then_slice` failed on a leaf `overloaded_error 529` (transient infra, log lines 83-97).
  - `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`, family `claude`, interactive) failed on a `PATH` mismatch. The diff touches neither the publisher path (`_publisher_gits`, `leaves.py:10042`) nor `_with_sandbox_bin`. It only adds `drop_env` to the Do builder call (`leaves.py:6368`), which is reached only for gemini.

  Re-run T3 before sign-off to confirm the failures are host or transient. No finding is filed against the patch.

## Clean on

- `drop_env` reaches `_invoke` through `_invoke_leaf_resilient(**kw)` on every retry. `_Launch.drop_env` defaults to `()`, so the claude, codex and generic launches are unchanged.
- `SANDBOX` is held present and empty, not dropped. The `.env` presence rule therefore cannot fill it, and the test checks that through `_leaf_env`, not on the overlay.
- The argv off path leaves `env` untouched (`leaves.py:5926-5927`), so an explicit `--no-sandbox` stands.
- Reuse is reasonable. `_gemini_launch` uses the shared `_spawn_argv` composition, as codex does. The test's own `gemini_enabling` copy of the value set is deliberate, because the brief requires that the test import only `main` symbols.

<!-- pdca:leaf-complete -->
