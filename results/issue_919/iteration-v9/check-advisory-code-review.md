# Advisory code review — issue 919, round 9

Scope: the round-8 carry-forward fixes (git links made during the build, relocated bundle
root, copy-in rollback order, rubric snapshot, live-cell steps, Bash probe) and the code
around them. Every gate in `check-gates.json` passed or was deferred (T4, at publish). The
suite ran 3030 tests OK with 3 skipped (`gate-logs/T3-suite.log`). The round-8 fixes do what
the carry-forward asked; the findings below are smaller holes and nits.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:162-164`: codex's
  `sandbox_off_argv` lists `--sandbox danger-full-access`, `--sandbox=danger-full-access` and
  `-s danger-full-access`, but not the other short-option forms codex's argument parser
  (clap) also accepts: `-s=danger-full-access` and `-sdanger-full-access`. Checked on the
  patched tree: `own_sandbox_on(codex, ["codex","exec","--full-auto","-s=danger-full-access"])`
  and the same with `-sdanger-full-access` both return `True`, while the spaced form returns
  `False`. So a builder argv in one of those two forms is treated as confined, and the
  "ran unconfined" line (`leaves.py:3814-3819`) is not printed, even though codex runs with
  no sandbox. `argv_dirs` already handles `-Cv` / `-C=v` for the widen flags; `-s` / `--sandbox`
  values need the same treatment (normalise them the way `_overrides_normalized`,
  `families.py:235`, does for `-c`), plus a case in `ConfinementIsReadFromTheArgv`. The
  argv comes from the operator, not the builder, so the risk is a wrong report, not a
  bypass by the builder. Gemini's `-s=false` has the same gap (`families.py:183`).

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3751-3752` with `:3795`: when a
  retry's `prompt_for` finds the rubric snapshot changed, it prints the
  "`rubric-snapshot.md` … was changed while the builder ran" sentence on its own stderr line.
  `rubric_moved` keeps that sentence, so it is printed again inside the final `Do refused`
  line. A retried Do whose first attempt touched the snapshot therefore gives two lines
  naming it. `test_a_changed_snapshot_is_put_back_and_nothing_is_copied_in`
  (`tests/test_evidence_provenance.py:1355`) asserts exactly one line, but only on the
  single-attempt path. Either don't print in `prompt_for`, or don't repeat sentences
  already printed, and add a retry case.

- `template/src/pdca_harness/leaves.py:3727`: `keep_rubric` does nothing at all when the
  snapshot was not a regular file when the builder started (`rubric_was == "?"`). The snapshot
  is reused if it already exists (`rubric.py:188-190`, which follows links). So a symlinked or
  unreadable snapshot left by an earlier run (for example the `kill -9` residual in
  docs 04) silently turns the round-8 rubric check off for every later Do. Fail closed
  instead: refuse, or replace it with a fresh snapshot, when the snapshot is not a regular
  file at launch. Low priority, since it needs an earlier unclean death.

- `template/src/pdca_harness/leaves.py:3481-3483`: `os.replace(dest, backup)` runs before
  `undo.append((name, dest, backup))`. A `KeyboardInterrupt` between the two leaves the
  original file under its `.pdca-copy-in-…` backup name with `dest` missing, and the
  `except BaseException` undo at `:3486-3493` doesn't know to put it back. Appending the undo
  entry first (`_undo_copy_in` already handles a backup that is absent) closes the window.
  The window is tiny; noted because this function's whole point is to roll back cleanly
  on an interrupt.

## Reuse / simplification

- `template/src/pdca_harness/leaves.py:2861-2873`: `_make_git_deny_targets` creates empty
  `hooks/`, `modules/`, `config.worktree` (and, with no worktree, `worktrees/`) in the
  primary checkout's `.git` before every sandboxed launch, and nothing removes them. They are
  harmless to git as far as I can see: empty, and `config.worktree` is read only once
  `extensions.worktreeConfig` is on. But they are lasting changes to a checkout the operator
  owns, and docs 04 doesn't mention them. One sentence in the docs 04 git-metadata paragraph
  would cover it. No code change needed.

No duplicated logic found that an existing helper already covers. The new `_put_back`
(`leaves.py:2912`) is shared by the git-link and rubric fixes rather than written twice,
and `_spellings` / `_inside` are reused throughout.

<!-- pdca:leaf-complete -->
