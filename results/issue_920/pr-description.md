## Summary
**User impact:** If the builder edits or deletes a file it wasn't asked to touch while
building a fix, the harness refuses that build, but the edit stays. The next build starts
from the tampered files without any warning, and in an unattended `pdca flow` run it starts
automatically. Here is what can quietly go wrong after that. A review finding the builder
marks as "cleared" never reaches the human at sign-off again. A rewritten brief changes what
every later step aims at and how the result is closed. Reset retry budgets and dropped held
findings carry forward. A retry within the same build also reads the tampered brief.

This PR makes Do restore those files to exactly how they were when the builder started.
Do still refuses the tampered run and reports what it restored. When it cannot restore
something, it says so and doesn't retry on top of it.

Reported in [#920](https://github.com/eduralph/pdca-harness/issues/920).

## What to look at
- **The crux:** before it starts the builder, Do keeps an in-memory copy of each bundle file
  that another step owns. That covers the brief, notes, sources, advisory findings and what
  was cleared of them, the ledgers, and earlier-attempt archives. After the builder stops,
  and before any retry, Do compares each file with that copy and puts back anything that
  changed or disappeared, permissions included. Directories come back as a whole tree.
- **What is only reported, not restored:** a file over 1 MiB, anything past 64 MiB in
  total, and symlinks or other special entries. A directory with any of these inside is
  never partly rebuilt.
- **Try it:** in a test instance, have a fake builder append a finding's text to
  `plan-advisory-cleared.json`, then run Do. Do refuses with one line saying the file "was
  put back as it was then", and the file holds its old contents. A clean re-run reaches
  BUILT, and the finding appears at sign-off. Before this change, the file stayed forged.
- **Reading order:** `template/src/pdca_harness/leaves.py`: `_take_hold` → `_Hold.settle` /
  `_Hold.before_retry` → `_put_back_file` / `_put_back_tree` / `_swap_in` → the retry hook
  in `_do_build_command`. Then `docs/04-do.md` §"Where the builder writes, and what holds
  Do back", and the new `template/tests/test_do_input_hold.py`.

## Root cause
The change detection from #976 (fe3775c46ef28d9fc23e1544ee4ad4baaa170520) fingerprints the
bundle before launch and refuses a Do whose builder changed a file another step owns. It
kept no copy of the original bytes, so the refusal could only name the file "not put back",
and anything that runs later (the next Do, or the retry inside the same Do, which re-reads
`brief.md` from disk) works from the rewrite. The fingerprint also covered content only, so
a change to permissions alone went unseen. And a Test-file path such as `./brief.md` (after
normalisation) exempted a file another step owns from the check.

## Fix
- **Hold.** `_take_hold` reads the launch bytes and modes of every audited entry into
  driver memory, right after #976's pre-launch listing. The 1 MiB / 64 MiB limits are
  counted in a fixed order (`brief.md`, then other top-level files by name, then each
  directory's files in sorted path order), so every host gives the same result. A
  directory is held whole or not at all. An audited file Do cannot read at launch stops
  Do before the builder starts.
- **Put back.** `_put_back_file` / `_put_back_tree` write a short random-named temp, which
  `_swap_in` installs after moving the builder's version aside. On any `BaseException`
  (Ctrl-C included) it moves the builder's version back, or names the aside path that
  still holds it, so the entry is never left missing. An entry counts as put back only
  once it reads exactly as at launch again (`_Hold.settle`). Modes are kept even where
  `os.fchmod` is missing.
- **Where it runs.** Every path where #976 already compares the bundle: exit 0, builder
  failure, raise or interrupt, and copy-in.
- **Before a retry.** The retry prompt hook calls `_Hold.before_retry`. It puts entries
  back and takes out audited files the earlier attempt planted. If that fails, it raises
  `_RetryHalt`, a `BaseException`, so it passes the generic retry wrapper's `except
  Exception` without being recorded as a builder failure. Do then refuses once, with one
  line, and the next attempt is never spawned. The wrapper itself is unchanged.
- **Fingerprint** now includes permission bits. `_left_to_do` lets a Test-file path exempt
  a file only when Do itself owns that file.
- **Unchanged:** `rubric-snapshot.md` keeps #976's take-out-and-regenerate rule, and
  #1029's git-metadata put-back (`_put_back`, `_git_redirects`;
  9078dfee67f19732feeb25f7589baa786394a2c0) is byte-identical. Nothing changes in `state`,
  `driver`, `assemble`, `drive_claim` or `gates`.
- **Out of scope:** writes into *other* bundles by a builder that runs without a sandbox
  are tracked in #1038.

## Verification
Line numbers are in `template/src/pdca_harness/leaves.py` with this PR applied to `main` @
`03043522f2e10cd11672d58b69373e8da43b9e55`, unless another file is named.

- **Claim:** every audited entry is held at launch, after the driver's own Do-time writes.
  **Checked:** `_take_hold` `:3180`, called at `:4606` right after the listing at `:4602`.
  Unreadable at launch refuses before spawn: `:4596`.
  **Test:** `test_do_input_hold.py:1154`, `:1181` (spawn count 0).
- **Claim:** a changed or removed entry is put back on every exit path, and the run still
  refuses. **Checked:** `_Hold.settle` `:3091`, `_bring_in` `:3480`,
  `_after_builder_line` `:3576`. **Test:** `:395` (brief), `:411` (builder family), `:434`
  (forged clearing, then the finding shows at Check), `:459` (deleted advisory and reset
  ledgers), `:490` (notes and `sources/` tree with modes), `:580` (attempt archive),
  `:642` (fail / raise / Ctrl-C).
- **Claim:** a permissions-only change is detected and restored. **Checked:** `_content`
  `:2739`, `_fingerprint` `:2764`. **Test:** `:514`.
- **Claim:** a Test-file path never exempts another step's file. **Checked:**
  `_left_to_do` `:2687`. **Test:** `:544` (`./brief.md`, `.//notes.json`, and others).
- **Claim:** a retry reads the bundle as at launch. A failed put-back stops the retry
  unspawned, as the driver's refusal and not a recorded builder failure. **Checked:**
  `prompt_for` `:4613`, `_RetryHalt` `:2630`, `except _RetryHalt` `:4641`. **Test:** real
  retry wrapper with only the spawn faked: `:867`, `:877`, `:898`, `:920`, `:949`, `:971`,
  `:992`, `:795`.
- **Claim:** a failed put-back never leaves an entry missing, and it names where the
  builder's version is. **Checked:** `_swap_in` `:2928`, `_put_back_said` `:3230`.
  **Test:** `:713`, `:757`, `:795`, `:1199`, `:1303`.
- **Claim:** the limits fail closed. A directory is whole or nothing. **Checked:**
  `_take_hold` `:3180`. **Test:** `:1018` (over 1 MiB), `:1032` (past 64 MiB),
  `:1067` (partly holdable directory swapped for a link stays as the builder left it),
  `:1134` (FIFO), `:599` (a directory swapped for a link becomes a real directory again).
- **Claim:** Windows shape. **Test:** `:658` (no `os.fchmod`, CRLF and Ctrl-Z bytes
  preserved). It ran on Linux and on CPython 3.12. Native Windows was not run.
- **Regression test:** `template/tests/test_do_input_hold.py`, 38 cells. On `main`
  without the fix: `FAILED (failures=48)`, all assertion failures, no errors. With the
  fix: `OK`, 0 skipped. One existing cell changed on purpose:
  `test_evidence_provenance.py:703` now asserts `tracker-comment.md` is put back. It fails
  without the fix and passes with it. The other 47 cells in that file are unchanged and
  pass.
- **No regression:** `test_check_resume`, `test_gate_logs`, `test_cycle_evidence`,
  `test_builder_sandbox`, `test_builder_retry` and `test_build_error_log` are unmodified
  and pass. Full offline suite: 3405 tests, one failure, which is already failing on `main`
  (`test_leaf_workspace_admission.py:1462`, publisher `PATH` comparison) and unrelated to
  this change.

**Known follow-ups, not fixed here:**
- A put-back can drop a setuid/setgid bit, because the mode is set before the buffered
  write is flushed (`:2975`, `:3007`).
- A Ctrl-C during `_swap_in`'s rollback, after a failed install, can leave `sources/`
  missing, with the temp path that holds it not named (`:2941`, `:3110`, `:3247`).
- A UNIX socket in an audited directory makes Do refuse before launch (unreadable), when
  it should be reported only.

Fixes #920
