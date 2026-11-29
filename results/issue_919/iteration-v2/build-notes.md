# Build notes — issue 919, attempt 2 (do-exit-quarantines-planted-later-beat-evidence)

Target: `eduralph/pdca-harness @ main`, worktree base `a36826c` (the stack base the driver
gave this cycle). Line numbers are on the patched tree unless marked "base". The patch is
attempt 1's patch plus the changes below; attempt 1's notes are in `iteration-v1/build-notes.md`
and its decisions still hold unless this file says otherwise.

## What attempt 2 changes, finding by finding

| # | Carry-forward finding | Fix | Where | Test (red before this fix, green after) |
|---|---|---|---|---|
| 1 | Read-only bundle + chmod denied: reads COMPLETE, next run COMPLETE | A bundle directory that denies its owner write is itself a hold: `state.held` = `EVIDENCE_HOLD` **or** `state.denies_owner_write(d)`. It needs no write, so it holds when nothing can be written. The driver also restores the bundle's owner bits at every Do exit, so this hold means "could not restore", never "the builder chmod-ed it" | `state.py:277-299` (`denies_owner_write`), `:309-318` (`held`), cap unchanged at `:514`; restore at `provenance.py:280-281` | `test_a_read_only_bundle_whose_write_bit_cannot_be_restored_stays_held` (`tests/test_evidence_provenance.py:879`), `test_a_builder_that_only_makes_its_bundle_read_only_is_not_held` (`:904`), `BundleDirectoryHold` (`:943-1005`) |
| 2 | The hold line said "held" when nothing held the bundle | Every hold line now ends with `standing(d)`, read back from the disk after the driver has done what it could: the state it reads and what holds it (the same two signals as `state.held`, plus the PLANNED-plant rule), or "NOTHING on disk holds it: it reads X…" when nothing does. `refuse` and `_report_failed_do` use the same `refusal()` | `provenance.py:101-183` (`refuse`, `refusal`, `_refusal`, `_held`, `standing`), `:386`; `leaves.py:2468-2474` | `test_a_bundle_nothing_can_hold_is_reported_as_not_held` (`:914`); the read-only cell checks the line too |
| 3 | Bundle dir replaced by a link to a sibling: driver deleted the sibling's `patch.diff` | On the identity-changed branch `_hold` gets `before=None` and deletes nothing and chmods nothing behind the path; it only writes the marker where the path now points (the brief's rule) | `provenance.py:269-275`, `:360-370` | `test_a_bundle_replaced_by_a_link_to_a_sibling_deletes_nothing_there` (`:842`), with the sibling at 0o755 and 0o555 |
| 4 | Case-insensitive filesystems get round the sweep and the PLANNED refusal | `evidence_entry` compares casefolded names (`state.py:265-268`). `_planted` checks the matched entry, not the raw name, so `Rubric-Snapshot.md` stays the driver's (`provenance.py:321`). A planted quarantine dir is displaced whatever its case (`provenance.py:455-457`) | as listed | `test_the_owner_lookup_ignores_case` (`:248`), `test_a_case_variant_of_a_later_beat_name_is_set_aside` (`:465`), `test_a_later_beat_path_already_present_at_planned_refuses_do` (`:811`, `Check-Gates.json` subtest) |
| 5 | Replaced bundle dir: the hold never named the plants | The identity-changed branch lists the new directory, filters with `_planted`, and passes the names as `stuck`, so the one line and `EVIDENCE_HOLD` name them | `provenance.py:274`, `_later_beat_names` `:324-330` | `test_the_builder_replacing_its_bundle_directory_fails_closed` (`:821`) |

Docs follow the code: `docs/04-do.md` (held conditions, how to clear each, residuals),
ADR-0022 (two hold rows, rule 5 on the closing clause, residuals),
`docs/design/architecture/08-crosscutting-concepts.md` §8.1 (one sentence).
`driver.py:41-43` comment updated.

## Decisions the human should look at

1. **Finding 1: I took a third route, not either of the two the reviewer offered.** The
   deferred finding (deferred-findings.json item 0, third entry) frames it as "accept the
   residual and fix the brief, or allow a hold kept outside the bundle". The fix here does
   neither: the bundle directory's own metadata is the hold. Owner write or search bit off,
   a BSD/macOS immutable or append-only flag (`st_flags`), or, for a directory the driver's
   user owns on a writable mount, `os.access` refusing the write (a macOS ACL deny entry, a
   root-set Linux immutable flag). State stays inside the bundle (ADR-0003's spirit), no new
   name, and nothing has to be written.
   - What it costs: a bundle that a human deliberately makes read-only reads at most BUILT
     and is refused until made writable again. Nothing in the harness chmods bundles
     (grepped `template/src`), and a read-only bundle could not advance anyway (Check
     writes into it), so this changes only how such a bundle is reported.
   - What is still open (in docs 04 and ADR-0022): a bundle on a read-only mount or owned by
     another user. I left those out of the hold on purpose so bundles on read-only media and
     other users' bundles still read as their files say; a same-user builder cannot set
     either up without extra privileges. There the line says "NOTHING on disk holds it".
     Also: a human who restores the write permission before moving the plants out releases
     the hold with the plants in place. The refusal line says to move them out first.
   - This narrows the residual the deferred C3 item objects to, but does not remove it. The
     human still decides whether the remaining residual is acceptable.
2. **The marker still goes through a replaced link (brief: "write the hold marker where the
   bundle path now points").** If the builder swaps its bundle dir for a link to a sibling
   bundle, `EVIDENCE_HOLD` lands in the sibling, which is then held too. That is
   fail-closed (otherwise `issue_X` would read the sibling's COMPLETE state), but it is a
   cross-bundle side effect. Named in docs 04. No record is written on this branch.
3. **Casefolding also applies on Linux.** A case variant (`Summary.md`) is quarantined, and
   one present at PLANNED refuses Do, even though Linux would never read it as `SUMMARY.md`.
   Harmless for real bundles; it keeps one rule for both filesystems.
4. **Added beyond the five findings, for the same class of bug on macOS:** the restore
   clears a user immutable/append flag (`provenance.py:491-506`), and the access check
   above covers ACL deny entries. Without them a same-user builder on macOS could reproduce
   finding 1 for real (chflags uchg / `chmod +a … deny`), not just in a simulation.
5. **Unchanged, deferred to you (not build work):** the rewrite-in-window gap for
   `rubric-snapshot.md` / `loop-telemetry.json` (deferred item 0, fourth entry) is not
   named in docs 04 yet; that is your scope call (residual here, or #920).

## Ruled out in attempt 2

- **Writing `EVIDENCE_HOLD` before the builder starts** (removed on a clean exit). A builder
  that can delete files deletes it before locking the bundle, so it does not close finding
  1. It would also hold every bundle whose driver gets SIGTERM/SIGHUP during Do (default
  handlers skip `finally`), which changes recovery from ordinary interruptions.
- **A hold kept outside the bundle (a sidecar under `results/`).** The brief fixes the
  names at the bundle top level and puts cross-run state outside the bundle out of scope.
  It also still needs a write, so the same "chmod denied" simulation on `results/` beats it.
- **Plain `os.access` as the hold, without the owner / read-only-mount scoping.** It would
  hold every bundle on read-only media and every bundle owned by another user. As root it
  ignores mode bits, so the read-only cell would not be deterministic on a root runner.
- **Writing the quarantine record on the replaced-directory branch.** Behind a link it would
  land in the sibling and put the sibling's own files in its §6. The line and the marker
  text name the plants instead.

## Refuting my own test

- **(a) Genuine red? Yes.** Ran the project's C4 gate (`engine/scripts/run-verify.sh` with
  `PDCA_BUNDLE` / `PDCA_WORKTREE`) on the final patch: green leg `Ran 44 tests … OK`; red
  leg `Ran 44 tests … FAILED (failures=37)`, no `_FailedTest`; `PDCA-EVIDENCE: C4 PASS`.
  `git diff | cmp - patch.diff` afterwards: identical. The 10 cells that pass on the
  reverted tree are the brief's "no change" cases: clean build, caches/helpers, nested
  `.json/.yaml/.md` test files, close path, declared dependency, driver-at-Do ×2,
  `is_resolved`, interrupted Check, lists unchanged. Each attempt-2 fix was also undone on
  its own, in memory, with every other fix in place; each one turned at least one cell red
  (no file edits): no read-only hold → read-only cell + `BundleDirectoryHold`; unlink on a
  replaced dir → both replacement cells; chmod behind a replaced link → the 0o555 sibling
  subtest; case-sensitive lookup → the three case cells; replaced dir naming nothing → the
  replacement cell; a line that always says "held" → the not-held and read-only cells; the
  in-window check by name → the case-variant cell; no flag clearing → the chflags cell; no
  access check → the ACL cell; no Do-exit restore → the read-only-only cell.
- **(b) Production path? Yes.** Every flow cell calls the real `driver.advance` /
  `driver.run_issue`; Check is the real `gates.run_gates` + `assemble.assemble_summary`, and
  §9 is read with the real `signoff.outcome_token`. Only the builder is replaced (plus three
  real command-builder cells through `leaves.do_build`). The `BundleDirectoryHold` cells
  call the production `state.denies_owner_write` / `provenance.quarantine`; for the macOS
  flag and ACL cases they feed a BSD-shaped `os.stat` result or a refusing `os.access`,
  because Linux has neither. That is an input fake, not a stand-in for the code under test.
- **(c) Fixture includes the fault? Yes.** The read-only cell really sets the bundle to
  0o555 after planting an all-pass `check-gates.json` and an accepted `SUMMARY.md`, then
  denies rename/unlink/mkdir/chmod/chflags and every write-mode `os.open`, so the driver can
  write nothing. Deterministic as root too, because the hold reads the mode bits, which
  change under root, and the denials do the enforcing. The sibling cell renames the real
  bundle away and puts a real symlink to a real sibling bundle (with its own `patch.diff`,
  gates, accepted SUMMARY and close marker) in its place.

## Gates and checks I ran

- C4: as above, PASS. C5 (`run-prod-path.py`): "1 added driver-suite test(s) import the
  production package". T3 (`engine/scripts/run-suite.sh`): root suite `Ran 52 … OK`,
  driver suite `Ran 2999 … OK (skipped=2)` (both skips pre-existing).
  `test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py` pass unmodified.
- T2 (`engine/scripts/run-docs-check.sh`): lint clean, render + link audit clean. The
  target's `.github/docs-check/adr_index.py` (15 ADRs, 0 problems) and `docs_links.py`
  (0 broken). Both read `git ls-files`, so I ran `git add -N` on the three new files in the
  worktree (index entry only, nothing staged).
- Commit-readiness: the target has no formatter or pre-commit config (no
  `.pre-commit-config.yaml`, no ruff/black/flake8 settings, none installed). Checked by
  hand: no added Python line over 100 columns, no unused import (an `ast` pass over every
  changed module), compiles with `-W error`. Lines over 100 columns are Markdown table rows
  only, as in the existing docs.
- Also re-ran the reviewer's exact probe (real `chmod 555`, only `os.chmod` patched, uid
  1000): after Do `BUILT`, held; next `run_issue` returns `BUILT` and held, no `gate-logs/`.

## Not checked here: macOS

The case-insensitive filesystem, `chflags uchg` and ACL paths are covered only by the Linux
cells above (case variants are quarantined on any filesystem; flags and ACLs through faked
`os.stat` / `os.access`). To check on a Mac, in an offline instance with stub leaves:
1. Make a builder (or a stub `do_build`) that writes `patch.diff`, `Check-Gates.json` (all
   pass) and `Summary.md` (accepted §9), then run `pdca run <id>`: expect both moved to
   `evidence-quarantine/`, state BUILT.
2. Same plants, then `chflags uchg` on the bundle dir: expect the quarantine to work (the
   flag is cleared) and state BUILT.
3. Same plants, then `chmod +a "everyone deny add_file,delete_child" <bundle>`: expect the
   hold line to say "denies its owner write", state BUILT, and `pdca run` to refuse again.
   Clear with `chmod -N <bundle>` after moving the plants out.

## Housekeeping

- My mistake: one full-suite run wrote its log to `/tmp/claude-919-suite.log`, outside the
  roots the harness gave me. It is only test output; it is left for the harness to reclaim.
