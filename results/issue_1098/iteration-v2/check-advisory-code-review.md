# Advisory code review — issue #1098 (gemini builder: argv + launch env)

Two lenses: correctness bugs the patch introduces, and reuse/simplification. Every line cited below is in the patched target tree at `$PDCA_TARGET`.

**Verdict: no correctness defect found.** Nothing here needs a human decision, so there are no NEEDS-HUMAN items. What remains are two P3 cleanups and one note on the gate evidence.

## Checked and clean

- **The screen reads the argv that is spawned.** `_gemini_launch` (`template/src/pdca_harness/leaves.py:5908`) builds its argv with `_spawn_argv` and hands the same `profile` back through `_Launch`. `_invoke` composes its argv from that same profile, so the screen and the spawn cannot diverge. The memory-cap wrapper is added after composition (`leaves.py:825-826`), so it never moves `argv[0]` away from `gemini`.
- **The env overlay is not shared.** `_gemini_sandbox_env` (`leaves.py:5933`) changes `env` in place. That dict is created per Do (`leaves.py:6207-6214`), passed to `_builder_launch` (`:6259`) and then only to the spawn (`:6366-6367`), so nothing else sees the change. `drop_env` is wired through (`:6367`).
- **No key falls through between drop and overlay.** `_leaf_env` drops keys first and then lays `env` over the result (`leaves.py:633-640`). So `SANDBOX=""` and the enabling `GEMINI_SANDBOX` always end up present, and a `.env` cannot fill them. This holds even on native `nt`: there a lower-case name in `drop` does not filter the upper-case inherited key, but the overlay replaces that key anyway.
- **Unparsed spellings fail closed.** I probed `families.gemini_argv_unconfined` (`template/src/pdca_harness/families.py:471`) with extra spellings beyond the test tables: `--sandbox=False`, `--no-sandbox=false`, `-p --`, `gemini.exe -s` and `--prompt models`. Each one yields a reason, so the line prints. None of the probes read as confined when it should not have.
- **No reason is lost.** The new gemini dispatch skips the generic `unconfined` value computed before it (`leaves.py:5793-5794`). That value was always `""` for gemini, because gemini is in `_SANDBOX_FAMILIES`.
- **The test can fail.** It asserts on the effective env (`_leaf_env` of the recorded overlay and drop), not on the overlay. C4 shows it red without the fix and green with it (`gate-logs/C4-verify.log`).

## Findings (advisory, P3)

- `template/src/pdca_harness/leaves.py:5959`: the Windows-like-host test (`os.name == "nt" or PATHEXT`) is written out again here. `_publisher_gits` already has the same test inline at `leaves.py:10061-10062`. A shared `_windows_like(env)` helper would keep the two sites from drifting, for example if one of them later adds `_CMD_PATHEXT`. This is a reuse nit, not a bug, and could be a follow-up issue.
- `template/src/pdca_harness/families.py:518-520`: `_gemini_name(w)` is computed twice for each long word that is not in `_GEMINI_SET` or `_GEMINI_TAKES`. Binding it once (`name = _gemini_name(w)`) would be simpler. This is cosmetic; argvs are short, so speed does not matter.

## Gate evidence note (not a finding against this diff)

- T3 fails in both suites on one test, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`. It is a `PATH` mismatch for the claude publisher (`gate-logs/T3-suite.log:2106`, `:5914`).
  - The root suite's `test_render_then_slice` failure is the same test failing inside the rendered instance (`gate-logs/T3-suite.log:83`, `:2106`).
  - The diff does not touch the publisher or `PATH` code, and no gemini test fails.
  - The iteration-1 carry-forward recorded this failure as also occurring on the base. Nothing in this diff causes it.
<!-- pdca:leaf-complete -->
