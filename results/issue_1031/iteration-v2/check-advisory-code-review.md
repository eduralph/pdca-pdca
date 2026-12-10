# Advisory code review — #1031 codex builder argv confinement

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All line numbers are on the patched target at `$PDCA_TARGET`.

## Summary

No blocking correctness bug was found in the new screen. Each fix requested in the round-1 carry-forward is in the patch:

- `sandbox_mode` and the two temp-root keys are now compared exactly as codex reads them (`codex_config_as_read`). The `casefold()` reading only makes the result stricter.
- The missing cell, `-c SANDBOX_MODE=workspace-write` alone, is in the tests and expects one unconfined line.
- `_BUILDER_STREAM` now feeds both the screen and the `_invoke_leaf_resilient(... stream_json=...)` call (`template/src/pdca_harness/leaves.py:6243`).
- The screen and the spawn build the argv in one place, `_spawn_argv` (`leaves.py:202ff`). `CodexSpawnedArgv` checks the screen against what is really spawned, including interactive builders.

What I checked and found sound:

- **TMPDIR lifecycle.** Before the builder is spawned, a raise in the pre-launch `try` drops the whole output directory, `<out>/tmp` included (`leaves.py:6187-6189`). After the builder stops, the TMPDIR removal sits in the `finally:` before `_after_builder` (`leaves.py:6254-6256`). So it runs on the success path, the `err is not None` path, the raise path and the `_RetryHalt` path.
- **Refactors keep behaviour.** `_git_denies` → `_git_writes` and `_role_injection` → `_role_argv` keep their behaviour. The seed separator moved into `_spawn_argv` but stays in the same place relative to the memory-cap prefix and `_exec_watched`.

Gate context: the T3 failures do not come from this diff. One is `test_render_then_slice`, which hit a live `overloaded_error 529` (`gate-logs/T3-suite.log:83-99`). The other is the claude publisher `PATH` mismatch (`gate-logs/T3-suite.log:2106`, `:5913`). The carry-forward already records that one as host-dependent, and it touches no codex code.

## Findings

- NEEDS-HUMAN [human] — **The patch gives the codex builder a new write grant on the shared object store, including `objects/info/alternates`.** `template/src/pdca_harness/leaves.py:5815` grants `_git_writes(links)`, which for a lane is `<common>/objects` (`_GIT_SHARED = ("objects",)`, `leaves.py:4871`). Before this patch a codex builder had only the bundle and its output directory. The object store is shared by the primary checkout and every lane, and it holds `objects/info/alternates`, which git reads for all of them. Nothing in `leaves.py` or `worktree.py` checks `alternates` once the builder stops (I grepped both: no match). The #1029 checks cover "where a repository is" and HEAD, not the object store. The brief asks for "the tree's git dirs", and claude (#1054) already gets the same grant, so this is a scope decision, not a code bug. Someone should confirm that a confined codex builder is meant to be able to plant `alternates` or forge objects that every lane and the driver's own git will read. If not, file a follow-up for both families.
- **The `[families.codex] temp_roots_off_argv` check runs lazily, not when the config loads.** `template/src/pdca_harness/families.py:184-189` raises inside `resolve`. That runs on every `cfg.profile(...)` call (`config.py:539`): `doctor.py:349`, the planner grants (`leaves.py:1767`), and Do's `_do_build_launch` (`leaves.py:6085`, after `worktree.ensure` has already made the lane). So a bad override shows up as a `ValueError` traceback wherever a codex profile is first resolved, which could be mid-run or inside `pdca doctor`. Elsewhere in the config, a ValueError raised at load stops the run before any work (`config.py:773-779`). This fails closed and the brief puts the check in `resolve`, so I am not flagging it for a human. A follow-up could move it to config load (P3).
- NEEDS-HUMAN [impl] — **Two comments still describe the old #230 grant for codex.** The `_builder_launch` docstring ends "any other family: in the tree it edits (#136, #1029), as before." (`template/src/pdca_harness/leaves.py:5730`). It has no bullet for the new `_codex_launch` branch: no bundle grant, temp roots off, a `TMPDIR`, and an argv screen. The `_do_build_launch` comment says "every other family with a grounding flag is granted it beside the bundle" (`leaves.py:6092-6093`), which is now false for codex. Both sit next to code this diff changed. The fix is a comment-only edit, for example "codex: in the tree it edits, granted its output dir and git writes, never the bundle (#1031, `_codex_launch`)".
- **A retry can start with a missing `TMPDIR`.** `<out>/tmp` is made once, at launch (`template/src/pdca_harness/leaves.py:5819`, `tmp.mkdir()`). The output directory is shared by retries. If a dead attempt deletes or replaces `<out>/tmp`, the retry still gets `TMPDIR` pointing at it, and its `mkstemp`-style tools fail. That failure looks like a builder failure rather than the driver's own setup. A fix would be to re-create the directory (`mkdir(exist_ok=True)`, not following a link) in `prompt_for` for `attempt > 1`. This is P3, an edge case: nothing becomes unconfined and the `finally:` still cleans up.
- **Small simplification: `_role_argv` repeats a guard.** `_role_injection` already returns early on `not leaf.agent or cfg is None` before it calls `_role_argv` (`template/src/pdca_harness/leaves.py:140-143`), and `_role_argv` checks both again (`leaves.py:177-182`). This is harmless, and the second check is needed when `_spawn_argv` calls `_role_argv` directly. No change is needed; noted only so a later reader doesn't take it for a behaviour difference.

There is no reuse problem beyond these. The parser is new because the only existing peer, `_unconfinable_argv`, handles claude only. The path checks in `_codex_unconfined` reuse `_inside`, `_output_base` and `_git_writes` rather than writing their own.

<!-- pdca:leaf-complete -->
