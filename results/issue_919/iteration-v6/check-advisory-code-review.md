# Advisory code review — issue 919 (builder confinement + copy-in + refusal)

Scope: correctness bugs the patch introduces, and reuse/simplification. All `path:line`
refs are on the patched target at `$PDCA_TARGET`. The core path (hold → staging → launch →
`_bring_in` → read-back → undo) holds up: the hold runs before any log is cleared or any
attempt is recorded, `_scrub_past_plan` renames before deleting (so a directory-shaped
`patch.diff` cannot stick), `patch.diff` is copied last and undone first, and copy-in
re-reads the bundle and rolls back. C4 is green with the fix and red without it
(`gate-logs/C4-verify.log`); the red-leg error in `test_guard_shim` is in the reverted leg,
as expected. Moving the grant logic into `_check_leaf_grants` (`template/src/pdca_harness/leaves.py:4030`)
so the Check-leaf seed and the builder seed share it is the right reuse.

Findings:

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:2953` (and the grant at the
  `_seed_builder_settings` call just below it): the persistent tool cache
  `<instance>.pdca-do/.cache` is ONE directory, granted writable to every sandboxed builder
  in every lane, at the same time, and kept across Dos. A builder in lane A can therefore
  write into the pre-commit environments (`PRE_COMMIT_HOME`) that lane B's builder runs as
  hooks. Inside B's sandbox that code can write B's worktree and B's output directory,
  so B's `patch.diff` can carry lane A's changes. That breaks one-bundle-one-diff across
  lanes even with the sandbox on. Carry-forward item 3 asked for a persistent cache, but did
  not say "shared across lanes". Decide whether this is an accepted residual (name it in
  docs 04) or whether the cache should be per lane (for example keyed on the lane, or
  read-only after first build).
- `template/src/pdca_harness/families.py:203-210`: the bare-string guard (`v = [v]`) covers
  only `sandbox_on_argv` / `sandbox_off_argv` / `sandbox_ok_argv`. The two other new tuple
  fields, `config_flags` and `temp_roots_off_argv`, are not in `_SPELLING_LISTS`, so
  `[families.x] config_flags = "-c"` becomes `("-", "c")`. `_overrides_normalized`
  (`families.py:225`) then treats every short option as an override (`-s` → `- s=`), and a
  bare `temp_roots_off_argv` string is spliced into the builder argv one character at a time.
  The first case fails toward "unconfined", which is the safe side; the second breaks the
  launch. Small fix: add both names to `_SPELLING_LISTS` (or reject a string for any tuple
  field). Low severity, not routed.
- `template/src/pdca_harness/leaves.py:2432-2448`: when a Do is refused before launch and
  no `build.error.log` exists, the capture writes the refusal as the log. On the next refused
  run the log exists, so it is kept and stderr says it is "the record of the Do before this
  refused one". By then it is only the first refusal's text, not a builder's record, and
  the reason in it can be out of date if the held files changed. This is cosmetic, because
  the live stderr line is always current. Not routed.
- `template/src/pdca_harness/leaves.py:3233`: `_copy_in_left_unsafe` accepts UNPLANNED and
  RESOLVED as well as PLANNED when no `patch.diff` was copied. UNPLANNED means `brief.md`
  went missing during Do (only an unconfined builder could do that). It does not move the
  bundle past Check, so it is no security hole, but a stricter `{PLANNED}` would match the
  docstring ("no further than PLANNED") and would surface that tampering instead of
  accepting it quietly. Advisory only.

No other correctness bugs found. The tests drive production code through
`driver.advance` / `leaves.do_build` with only `_invoke_leaf_resilient` faked.
The real-sandbox cell (`RealClaudeSandbox`) requires each forbidden write to be both
attempted and refused, so it cannot pass by skipping a probe. It is still skipped on this
host, as the brief expects.

<!-- pdca:leaf-complete -->
