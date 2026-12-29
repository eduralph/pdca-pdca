# Build notes: issue_1295, unfinished Do or sizer holds the bundle

Lines are those of the target tree Do was given: `f45122f` (`main` + #1129 + #1294). Paths without
a directory lie in `template/src/pdca_harness/`.

## What the change does

#1294's record is now also opened around the two other processes that can write a bundle: the Do
builder and each sizer pass. The peer mirrored is `gates._Watch` (`gates.py:1270` opens,
`gates.py:1308` closes).

| Where (target line) | Change |
|---|---|
| `leaves.py:5594` `_do_build_launch`, after the seed check at 5719 | Opens the `do` window as the last step before the builder starts. `Unrecorded` refuses the Do. |
| `leaves.py:2738` `_sizer_hold`, return at 2762 | Opens the `sizer` window as the last step before the sizer starts. |
| `do_safety.py:962` `_bring_in` (1006, 1013, 1018, 1030, 1038, 1046) and `:1064` `_after_builder_line` | Every way a Do ends closes the window after its clean-up. If the record stays, the line says why, and nothing goes on. |
| `do_safety.py:545` `_Hold` | Carries the window. `judged()` closes it once and gives the same answer each time. |
| `leaves.py:2959` `_after_sizer` (3000, 3090) | Closes the sizer's window while the bundle is still open to the driver, before anything reads the verdict. |
| `leaves.py:3340` `do_build` (3363-3365), `:2678` (removed), `:3098` | A leftover record is no longer removed on the way to a builder. It stays until the new one replaces it, and only what Do itself writes meanwhile is left out of it. |
| `leaves.py:3520` `_report_failed_do` (3549) | The advice goes by the record when one holds the bundle. Today's #1127 text stands only without one. |
| `leaves.py:5267` `_siblings_changed`, `:5346` `_siblings_said`, `:5217` `_sibling_take` | Another bundle's record that appears, changes or goes refuses an unconfined Do, worded as a record. The Do's own record is no finding. |
| `hold.py:285` `Run.name`, `:408`, `:519` | A `pdca flow` run holds the bundle such a record is of, and says it was the record that changed. A record whose name does not tell its bundle holds the root. |
| `driver.py:38` `advance` (45) | See "An extra refusal" below. |
| `do_safety.py:711` `_put_back_said` (726), `:738` `_planted_line` (747-788) | The lines no longer say that the next Do builds on what was lost. |
| `unfinished.py:84`, `:217` `_compare`, `:333` `_load`, `:417` `_against`, `:519` `Window`, `:628` `open_window`, `:866` `_line` | The two new windows, what each covers, and their wording. |
| `state.py:35`, `template/.gitignore.jinja:51` | Comments only. |

Docs: `docs/04-do.md` (751, 1003, 1125, 1142-1152, 1158-1166), and `docs/11-troubleshooting.md`
(54, 76, 81), whose `HELD` entry spoke only of gate rows. Beyond the brief's list, because this
change made them false or incomplete: `docs/05-check.md:747, 755, 766` ("Not covered yet" named
#1295), `docs/08-command-reference.md:82, 123, 163`, `docs/10-upgrading-an-instance.md:124`.
ADR-0026 and the architecture pages are untouched, as the brief says.

## Changes to the record itself (out of scope unless a leg needs them)

- **New window names `do` and `sizer`** (`unfinished.py:341` accepted only the gate run's). Without
  them such a record cannot be judged by what that window's own comparison covers.
- **New optional field `may_go`.** Needed for the Case "Do's own files gone, or a leftover snapshot
  gone, is not a difference". A #1294 record has none and is read as `[]`; the version stays 1.
  An older driver that meets a `do` or `sizer` record cannot read it, so it holds the bundle.
- **`close(left_out=…)`.** What the driver itself copied in is no change. A record that stays leaves
  it out too, which is the Case "do not name the files Do itself copied in".
- Location, lock, settling and judging order are as #1294 shipped them.

## An extra refusal: `driver.advance`

For a bundle its record holds, where the files alone call for Do, `advance` now raises
`DoRefused` with the hold's line (3 lines at `driver.py:45`). Existing tests, for example
`test_planted_gates_and_accepted_summary_leave_the_bundle_planned`, require every later advance to
raise. Without this it would return silently on `HELD`, and assertions outside the brief's list
would have had to change.

## An assertion changed beyond the brief's list

`template/tests/test_unfinished_gate_run.py`,
`test_what_the_do_that_follows_writes_does_not_hold_it` (docstring 1167, assertion 1182):
`(state.PLANNED, [])` became `(state.PLANNED, [self._record()])`. The test kills a sizer and a
builder. Its docstring said "it has no record of its own yet", which is what this issue adds.
Required by criterion (b): the bundle still reads `PLANNED`, and the next run still builds it.

Everything else follows the brief's list. In `test_evidence_provenance.py` the two notes beside
the assertions of the unwritable-bundle test were reworded, and `test_do_input_hold.py` has two
new helpers (`_refused_held`, `_assert_held_line`).

## Ruled out, with cost

- **Remove the leftover record at the start of Do**, as the target does (`leaves.py:3365`,
  `before_write(d)`). It saves the `_BEFORE_LAUNCH` constant and its argument, 5 lines. But what a
  dead run's builder plants while the new Do waits for a lane or builds its tree is then believed,
  against a Case. Tried as a mutation: 2 tests go red.
- **No `may_go` field, and Do's own paths simply not recorded.** Saves about 6 lines (a parameter, a
  key, 2 in `_load`, 2 in `_compare`). But a planted `patch.diff`, or a changed test file, is
  exactly one of Do's own paths, so criterion (a) would fail.
- **Exempt other bundles' records in #1038's check.** About 25 lines fewer in `_siblings_changed`.
  The human settled this one: it could hide a deleted hold.
- **Pass the hold into `_copy_in`.** One parameter instead of the exception `_NotCopied` (4 lines, and
  6 at the caller). It breaks `test_do_safety_boundary.py:193`, which pins the call
  `(d, staging, owned, [])` and is not on the brief's list.
- **A separate "does it still match" look before copy-in.** I had it, about 12 lines plus one more
  digest pass over every audited entry. Dropped, as `judged(copied)` after the read-back tells the
  same.

Reused from #1287's second attempt: the edits to the four existing test files, and the builder and
sizer test ideas. Its `unfinished.py` was not taken over; #1294's is the base.

## Refuting the test

`template/tests/test_unfinished_do.py`, 37 tests.

**(a) Genuine red? Yes.** The project's `run-verify.sh` on this patch, production hunks reverted:
the new module ran 37 tests with 59 failures, no error and no load failure. The first ones read
`'COMPLETE' != 'HELD'` and `'BUILT' != 'HELD'`. With the fix: 37 OK. Result: `C4 PASS`.

Two of the 37 stay green without the fix, as they guard against holding too much:
`test_a_stub_has_no_window` and `test_only_its_permission_bits_changed`. So I also broke the fix in
ten single places, and the matching tests went red each time: permission bits counted, `may_go`
ignored, own record a finding, other records exempt, window not closed after a failure, copied
files not left out, sizer window not opened, leftover removed early, Do's writes not left out, stub
opens a window. (A first try at the permission-bits one stayed green because that edit had no
effect on a single file; the second did.)

**(b) Production path? Yes.** The tests run the real `pdca` commands in child processes against a
real bundle root, with real scripts as builder and sizer. Each state is asked in a new process.
Nothing of the record, the window or the comparison is mocked. The fixture is imported from
`test_unfinished_gate_run.py`. Two tests use a small driver script of their own
(`COPIES_IN_AND_WAITS`, `RETRIES_AT_ONCE`) around the production calls: one adds a pause after
copy-in, the other marks a failed builder as retryable and skips the wait, because a plain command
builder's failure is never retried.

**(c) Fixture includes the fault? Yes.** The driver is killed with SIGKILL while the builder or sizer
runs, after that has planted `patch.diff`, `check-gates.json` and an accepted `SUMMARY.md`. The
one that outlives its driver is kept waiting until after the read. The files that cannot be taken
out are really in a directory without write permission, and the large entry is really over the cap.

## Checks run

- Seven affected test modules on the final source: 331 tests OK.
- Whole driver suite: 4591 tests, 1 failure and 1 error. Both also fail on an unmodified export of the
  target in this sandbox: `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (unix sockets
  are blocked here) and `test_real_installed_copy_nests` (the host's `bwrap` copy is not trusted
  from in here). Some line wrapping and message text was edited while that run was going; the
  affected modules were re-run afterwards.
- Root suite (57 tests). In the worktree 3 error, because they copy the whole tree and the sandbox puts
  unreadable placeholder files in it (`.mcp.json`). On a clean export of the target plus this patch
  they do not, and one fails: `test_render_then_slice`, which runs the whole driver suite in a
  rendered instance. Of those 4591 tests 3 do not pass: the two above, and
  `test_no_pdca_toml_is_clean_error_not_traceback` (without `TMPDIR` and with `/tmp` not writable,
  its "outside" directory lands inside the instance). All 3 fail the same way in a render of the
  unmodified target.
- **Not verified here:** `test_update_compat` did not run. It errors on those placeholders in the
  worktree, and the clean export has no version tags, so it is skipped there. T3 at Check runs it.
- After the C4 and suite runs only `docs/05-check.md` and the comment in `template/.gitignore.jinja` were
  edited. The docs check and `test_the_render_ignores_the_records_and_none_is_inside_a_bundle`
  were re-run after that.
- Docs lint, site render and link audit: clean. `run-prod-path.py`: imports production.
- Commit hooks: the target has gitleaks and a machine-local-file guard, and no formatter. gitleaks on
  the patch: no leaks. The hook itself was not run, as nothing was committed. The local gitleaks is
  8.21.2; the hook pins 8.30.1.

## For the human to know

- **A process that outlives a killed driver.** It is seen until a re-run's own comparison is made, and
  not after (#1289, out of scope). There is one narrow gap within this: a clean sizer pass replaces
  the leftover record and then removes its own, so what an old builder writes between that and the
  new builder's window is not seen. The Cases ask for exactly this ("a sizer window that closed
  clean leaves no record"). `docs/04-do.md` tells the operator to end the old builder first.
- **Several unconfined builders at once.** Another lane's Do now also writes a record under the
  bundle root, so it is one more reason such a wave is refused. `docs/04-do.md` already says to run
  unconfined builders serially.
- **A brief edited after a killed Do** holds the bundle, as the brief wants. The line says that the
  change can be the operator's own, and that deleting the record accepts it.
- Comments in modules this patch does not touch still say "unfinished gate run" where a Do's record
  is now meant too (`flow.py`, `cli.py`, `signoff.py` and others). Left alone to keep the diff to one
  fix; no message to the operator is wrong because of it.
- No NEEDS-HUMAN item, and no external dependency beyond the brief.
