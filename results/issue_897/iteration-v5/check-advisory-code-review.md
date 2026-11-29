# Advisory code review — issue_897 (publisher spawn holds no host credential)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Grounded on the
patched target at `$PDCA_TARGET`. Advisory only.

**Correctness: no bugs found.** What I checked and found sound:

- `_invoke`'s new `drop_env` (`template/src/pdca_harness/leaves.py:657`) reaches both spawn
  paths, interactive (`:671`) and streamed (`:696`). Other leaves pass neither `env` nor
  `drop_env`, so they still get `None` and inherit the environment unchanged.
- `commit_base_ref` (`template/src/pdca_harness/publish.py:752`) gives the same result as the
  code it replaces at `publish.py:262` in all three cases: the wave tip outside merge mode,
  `origin/<wave_base or Stacks-on branch>`, and `<base_remote>/<base>`. `base` and
  `_resolve_target(d)[1]` are the same value. `_publish_stacked` gets `<remote>/<branch>` from
  the same brief field it was handed.
- `_publisher_copy`'s cleanup handles every way out. A normal return sets `built` first. An
  `Exception` returns None and then the `finally` removes the directory. A `KeyboardInterrupt`
  hits the `finally` and keeps going up. `run_publish`'s own `finally` removes `copy.parent`,
  the directory holding both the clone and the marker file.
- `git apply --index` followed by `reset -q --intent-to-add` leaves new and renamed paths as
  intent-to-add (git's mark for "track this path but don't stage its content yet"), so they
  show in `git diff`. Deleted paths show as deletions. Nothing is committed.
- `sweep` importing `leaves` creates no new import cycle: `integrate` already imports
  `publish`, which imports `leaves`.
- Tests: the C4 green leg ran all 54 tests in the module with no skips (`gate-logs/C4-verify.log`),
  so the real-CLI login cells ran. The push-by-local-path cell from round 1 is there
  (`template/tests/test_leaf_workspace_admission.py:1121`).

**Reuse / simplification (minor, none blocking):**

- `template/src/pdca_harness/publish.py:261` — `cut_from_tip = wave_stacked and bool(wave_tip)`
  repeats the condition `commit_base_ref` uses at `publish.py:768`. Today the two agree.
  But `:341` and `:361` assume that "`cut_from_tip` is true" means "`checkout_base` is the
  tip". If someone later edits only one of the two conditions, the host-CI pin and
  `_line_tip_refusal` would check a commit the branch was not cut from. The brief asked for
  the base to be decided in one place. A simple fix is `cut_from_tip = bool(wave_tip) and
  checkout_base == wave_tip`, or have the helper return the flag too.
- `template/src/pdca_harness/sweep.py:41` imports all of `leaves` just for two string
  constants (`PUBLISH_COPY_INFIX` and `PUBLISH_COPY_MARKER`, `leaves.py:4667`). It is harmless
  because `leaves` is already loaded through `integrate`. The overflow suffix that `sweep`
  also relies on lives in `worktree.py`, and these two would fit there as well.
- `template/src/pdca_harness/families.py:215` — the Gemini keep rule
  (`GOOGLE_ if GOOGLE_GENAI_USE_VERTEXAI=true`) needs an exact, case-sensitive match. If
  Gemini CLI also accepts `True` or `TRUE`, a Vertex user who wrote it that way would lose
  `GOOGLE_*` and Gemini would fail to log in. That failure is loud, and it fails closed (the
  credential is dropped, not kept), so it is safe. I did not check how Gemini CLI compares
  the value.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->
