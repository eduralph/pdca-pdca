# Adversarial review — issue_782, round 6 (ignored-file cleanup in the same-wave check)

The main fix holds up: I could not show that the round-5 self-poisoning comes back on any
realistic input. I found two problems the builder can fix: one input that breaks the new
cleanup, and one cleanup path no test covers.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:1013` (with `:1001-1002`, `:986`):
  `_remove_added` puts every path the patch adds on one `git clean` command line. That includes
  the new tracked files the would-be commit already holds, not just the ignored leftovers. A
  patch that adds enough files goes over the kernel's argument-size limit (ARG_MAX, 2 MiB here).
  **Concrete failing case, reproduced through the production function:** a `patch.diff` that adds
  45,000 files at paths like `vendor/pkg_0000/module_000000_component.py`. Then
  `integrate._would_be(repo, bundle, "master")` raises `OSError [Errno 7] Argument list too long:
  'git'`. At 20,000 such paths it still works; at about 40,000 it breaks (fewer if the paths are
  longer). The round-5 code built that commit fine, so this is a regression from this round.
  `flow.py:310` catches the error, so the run does not crash. But every accept that has this
  bundle as candidate or sibling is refused "could not complete", and a tick only retries the
  same failure. One large vendoring bundle would block every wave-mate on its target with no way
  through except iterate. This is unlikely in practice, but the fix is cheap. After the commit,
  pass only the paths that are still untracked (most new files are now in the commit), for
  example by intersecting `added` with `git ls-files -z --others --ignored --exclude-standard`.
  Or split the argument list into batches. Add a unit-level test that builds a would-be commit
  from a patch whose added paths total more than ARG_MAX.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:983-985`: no test covers the
  error-path cleanup the round-5 sign-off asked for ("and on the error path"). **Mutation:** I
  replaced `_put_back_after(exc, lambda: _remove_added(wt, d, added))` with `pass`, and all 36
  legs of `test_flow_same_wave_accept_trial` still pass. **Case it guards:** sibling 10's patch adds
  an ignored `ten.log`, then its `git add --all` or `git commit` fails once (as e6 injects, test
  `:1092`). Without that line, `ten.log` stays in the worktree. When the human ticks the row after
  the fault clears, the retry fails again at the real apply ("already exists in working
  directory"), so the tick never clears it. The code is right today, but nothing pins it. Cheap
  fix: in `_tree_fault_while_10_is_built` (test `:1040-1082`), give 10 a `.gitignore` of `*.log`
  and an added `ten.log` for the `"commit"` variant. That leg's existing "once cleared … 11 is
  published" assertions then go red if the error-path cleanup is removed.

## Checks on the red→green evidence (no action needed)

- C4's red leg (`gate-logs/C4-verify.log:919`) reverts the whole feature to `main`, so on its own
  it does not show that this round's new leg is specific to this round's fix. I checked it by
  mutating a copy of the patched source and running the real test file:
  - No cleanup at all (`_remove_added` made a no-op): leg `test_an_ignored_file_a_siblings_patch_adds_is_removed_after_each_build`
    (test `:1169`) fails (`'AWAITING_SIGNOFF' != 'COMPLETE'`).
  - A blanket `git clean -ffdx` instead of the listed paths: the same leg fails on the
    `build-cache.log` assertion (test `:1222`).
  - Dropping the "already on disk" filter (`integrate.py:1002`): leg
    `test_an_ignored_leftover_where_a_siblings_patch_adds_a_file_keeps_it_a_partner` (test `:1097`)
    fails. So the check does not delete a leftover it did not write.

  The new leg runs the production `flow.flow_ids` → `_drive_wave` → `integrate.same_wave_clash`
  path on real git, not a copy.

## Attacks that did not land (tried, could not refute)

- **Renames and copies in `_paths_added`** (`integrate.py:997-1002`): `git apply --numstat -z`
  prints only the new name (git 2.53, checked on a patch with `old.txt => renamed.log`). The
  parse returns `renamed.log`, so a rename into an ignored path is cleaned.
- **Files inside ignored directories** (`logs/`, `build/` patterns) and a `*.log` file at the top
  level: `git --literal-pathspecs clean -ffdx -- <file>` removes each one and leaves other
  ignored files alone. A path that is not on disk returns 0, so a failed atomic apply does not
  turn into an `IntegrationTreeError`.
- **A patch that adds `.gitignore` itself, plus a file the new rule ignores**: `_paths_added` reads
  both before the apply. The committed `.gitignore` is tracked, so `clean` leaves it, and the
  ignored file is removed.
- **A leftover the check did not write**: it is filtered out before the apply
  (`integrate.py:1002`), the real apply then fails, and the leftover is kept. That is fail-closed,
  as ruled, and stderr names the file through `_git_stderr` (`integrate.py:969-972`). The row key
  stays free of the cause (test `:1153`).
- **The `publish.py` refactor** (`publish.py:251`, `:765-775`): `_checkout_base`'s
  `wave_mode != "merge" and wave_base and wave_tip` is the same condition as the old
  `wave_stacked and bool(wave_tip)`. Publish's behaviour does not change.
- **Small leftover (not flagged):** cleaning `build/gen.c` leaves an empty ignored `build/`
  directory, so "leaves nothing behind" (`integrate.py:827-828`) slightly overstates it. An empty
  directory does not block a later apply into it, so I am not filing this.

<!-- pdca:leaf-complete -->
