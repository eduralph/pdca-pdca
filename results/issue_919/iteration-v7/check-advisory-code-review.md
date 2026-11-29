# Advisory code review — issue 919 (correctness + reuse/simplification)

Scope: the production hunks in `leaves.py`, `state.py`, `driver.py`, `families.py`,
`config.py`, `doctor.py`, plus the new `tests/test_evidence_provenance.py`. Line numbers are
on the patched tree at `$PDCA_TARGET`. Gates: C4 PASS (red pre-fix, green post-fix), T3
suite OK; the real-sandbox cell (`RealClaudeSandbox`) was skipped on this host, as the brief
expects.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3338-3363`: in `_bring_in`, the
  "builder wrote patch.diff / close marker into the bundle and staged no patch.diff" refusal
  runs AFTER `_copy_in` has already renamed `build-notes.md` and any brief-named test file
  into the bundle, and AFTER the backups of the files it replaced were deleted
  (`leaves.py:3353-3356`). So this refused Do leaves its copied-in files behind. A
  `build-notes.md` from an earlier failed Do is replaced with no way back, even though the
  line says the bundle "stays PLANNED". The bundle does stay PLANNED, so this is not a
  state bypass. But it breaks the brief's fail-closed rule ("copies nothing ... and
  raises", Cases). The fix is simple: the condition depends only on `scrubbed` and whether
  `staging / "patch.diff"` exists, so check it before `_copy_in` (or undo with
  `_undo_copy_in` before raising). A test that asserts the bundle listing is unchanged after
  this refusal would cover it.

- `template/src/pdca_harness/driver.py:483`: `names += state.later_beat_evidence(d)` adds
  names that `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` already listed (e.g. `SUMMARY.md`,
  `check-gates.json`). This is harmless, because the move loop skips a name once it is gone
  (`driver.py:498`). Wrapping `names` in `dict.fromkeys` would make the intent clear. This
  is a cleanup only, not a bug.

- `template/src/pdca_harness/leaves.py:2615` and `:2629`: `_hold_line` and `_after_exit_line`
  build the same "the bundle holds files only Check or sign-off may write: …" fragment
  separately. A shared helper would keep the two one-line messages from drifting apart.
  This is a cosmetic cleanup.

## Checked and found sound

- The refactor of `_seed_sandbox_settings` into `_check_leaf_grants` keeps the old
  fail-closed write path unchanged (`leaves.py:4104-4130`), and the helper returns only at
  its end (`:4230`).
- The `do_build` capture (`leaves.py:2432-2449`): an early `DoRefused` keeps the previous
  Do's logs, and every other failure before the clear removes stale logs first.
  `_record_loop_attempt` now runs only after every refusal that can happen before launch
  (`:3441-3443`).
- `_copy_in` / `_undo_copy_in` / `_new_copy`: temp file plus rename, `O_NOFOLLOW` on both
  ends, mode set to `0o666`/`0o777` minus the umask, `patch.diff` copied last and undone
  first. `_dest_refusal` checks every existing component for a symlink and checks the
  resolved first component's owner.
- `families.own_sandbox_on` / `argv_widening` lean toward "not confined" whenever they are
  unsure (an unlisted `-c …sandbox…` override, a relative `--add-dir` read against every
  base, both spellings of each path).
- `doctor._sandbox_expected` role prefixes (`variant:`, `escalation:`) match the keys
  `_command_leaves` builds (`doctor.py:270-271`).
- Driver writes during Do: `stack-base*` is written by the wave driver before Do
  (`flow.py:1104`, `:1249`), so it is in the `before` listing and is not scrubbed as
  planted. `rubric-snapshot.md`, `loop-telemetry.json` and the build logs are excluded
  through `_DRIVER_DO_WRITES`.

<!-- pdca:leaf-complete -->
