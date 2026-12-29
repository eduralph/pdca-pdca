# Build notes: issue_1295, iteration 2. An unfinished Do or sizer pass holds the bundle

Lines are those of the target tree Do was given: `f45122f` (`main` + #1129 + #1294). Paths without
a directory lie in `template/src/pdca_harness/`.

This round starts from the rejected patch and fixes what the carry-forward names. The rest of that
patch stays as it was. Compared with it, the source differs in three files: `unfinished.py` +89 −37
lines, `leaves.py` +27 −11, `do_safety.py` +4 −3.

## The carry-forward: what was wrong, and what changed

**Cause.** If a record could not be removed, `Window._drop` (`unfinished.py:549`) left it on disk as it
was when the builder started. It did not say that the driver had judged the Do, and it did not leave
out what Do had copied in. So a later process took it for the record of a killed Do. The `next:` line
of the same Do (`leaves.py:3520`) did not know about it either.

**Fix.**

1. Such a record is now rewritten where it lies. It then says that it was judged, and leaves out what
   Do copied in. Usually the directory is what is not writable, so the file cannot be replaced. The
   driver therefore writes through a handle it has kept open since it wrote the record
   (`unfinished.py:510`, `:580`, `:619`, and the new `_put`).
2. Later commands read that and word their lines by it (`unfinished.py:333`, `:417`, `:806`, `:866`,
   `:880`).
3. The `next:` line asks this Do's own window. If only the record is in the way, the line begins with
   it (`leaves.py:3411`, `:3549`, `:5719`).

**What the operator reads now**, checked with the real CLI. The later commands ran while the directory
was still shut:

| How the Do ended | `next:` line of that Do | A later `run`, `gates` or `flow` |
|---|---|---|
| Builds normally | "first delete "…" by hand", then: the bundle reads `BUILT`, and a re-run runs Check on its patch.diff | "a Do that was judged, with nothing found wrong, left the record "…" … Delete that file by hand, then re-run." |
| Builder fails (`exit 3`) | "first delete …", then: a re-run starts Do again | the same |
| No patch staged | "first delete …", then: a re-run builds again | the same |
| Interrupted (Ctrl-C) | none is printed; the clean-up line names the record | the same |
| Sizer pass | none is printed; the refusal line names the record | "a sizer pass that was judged, …" |

No line says that the driver died, calls the Do unfinished, or names `patch.diff` or
`build-notes.md`. `pdca status` reads the bundle as its files say. Once the file is deleted, the next
run goes on. It also goes on if only the directory is made writable again, because that run then
removes the record itself.

**Also fixed, because these lines belong to the same Case:**

- Three refusals told the operator to re-run before they named the record (`do_safety.py:784`,
  `:1037`, `leaves.py:3090`). The record now comes first.
- A bundle that is a link to another one has two records. If both stayed, the line named only the
  first, so an operator who followed it was stopped again. Both are named now.
- A record that has to stay, because something does differ, also named Do's own files when the
  directory was shut (`unfinished.py:562`). It is now rewritten in the same way.
- If something in the bundle changes after the judgement, the bundle is held, as before. The line now
  says that the driver had found nothing wrong, and names only what changed since.

## The tests of this round

`test_one_judged_clean_is_not_called_unfinished_when_only_its_record_stays` now has seven cases:
builds (twice), no patch, fails, interrupted, sizer (twice). The builder or sizer runs `chmod 500` on
the directory, or `chmod -R a-w` on everything in it. Each case checks all that this Do printed, the
`next:` line included. Then it runs `status`, `run`, `gates` and `flow` in new processes while the
directory is still shut. Then it deletes the file, or only opens the directory again, and checks that
the next run goes on.

Eight tests are new: what changes after the judgement; a record that stays for a reason; what each
refusal says about a re-run; two records of a linked bundle; a directory that cannot be read; something
else at the record's path; a judged record beside that of a killed run; a #1294 record without the new
fields.

## The whole patch

#1294's record is now also opened around the two other processes that can write a bundle: the Do
builder and each sizer pass. The peer mirrored is `gates._Watch` (`gates.py:1270` opens,
`gates.py:1308` closes).

| Where (target line) | Change |
|---|---|
| `leaves.py:5594` `_do_build_launch`, after the seed check at 5719 | Opens the `do` window as the last step before the builder starts. If it cannot be recorded, the Do is refused. |
| `leaves.py:2738` `_sizer_hold`, return at 2762 | Opens the `sizer` window as the last step before the sizer starts. |
| `do_safety.py:962` `_bring_in` (1006, 1013, 1018, 1030, 1037, 1046) and `:1064` `_after_builder_line` | Every way a Do ends closes the window after its clean-up. If the record stays, the line says why, and nothing goes on. |
| `do_safety.py:545` `_Hold` | Carries the window. `judged()` closes it once and gives the same answer each time. |
| `leaves.py:2959` `_after_sizer` (3000, 3090) | Closes the sizer's window while the bundle is still open to the driver, before anything reads the verdict. |
| `leaves.py:3340` `do_build` (3363-3365), `:2678` (removed), `:3098` | A leftover record is no longer removed on the way to a builder. It stays until the new one replaces it. Only what Do itself writes meanwhile is left out of it. |
| `leaves.py:3520` `_report_failed_do` (3549) | The advice goes by the record: when it holds the bundle, or (this round) when it only has to be deleted. Today's #1127 text stands only without one. |
| `leaves.py:5267` `_siblings_changed`, `:5346` `_siblings_said`, `:5217` `_sibling_take` | Another bundle's record that appears, changes or goes refuses an unconfined Do, worded as a record. The Do's own record is no finding. |
| `hold.py:285` `Run.name`, `:408`, `:519` | A `pdca flow` run holds the bundle such a record is of, and says that it was the record that changed. A record whose name does not tell its bundle holds the root. |
| `driver.py:38` `advance` (45) | See "An extra refusal" below. |
| `do_safety.py:711` `_put_back_said` (726), `:738` `_planted_line` (747-788) | The lines no longer say that the next Do builds on what was lost. |
| `unfinished.py:84`, `:217`, `:333`, `:417`, `:519`, `:628`, `:866` | The new windows, what each covers, and their wording. |
| `state.py:35`, `template/.gitignore.jinja:51` | Comments only. |

Docs: `docs/04-do.md` (751, 1003, 1125, 1142-1152, 1158-1166) and `docs/11-troubleshooting.md` (54, 76,
81), as the brief lists. Beyond its list, because this change made them false or incomplete:
`docs/05-check.md:747, 754, 766`, `docs/08-command-reference.md:82, 123, 163`,
`docs/10-upgrading-an-instance.md:124`. This round changed the text on a record that cannot be removed
in 04, 05 and 11. ADR-0026 and the architecture pages are untouched, as the brief says.

## Changes to the record itself (out of scope unless a leg needs them)

- **New this round: the optional field `judged`.** The Case has to hold in later processes too, and they
  know only what is on disk. A record without the field reads as not judged. The version stays 1.
- **New this round: the record's file stays open while its window is open, and can be written in
  place.** Replacing it in one step is still tried first. Writing in place is used only when that
  fails. If the driver is killed in the middle of that, the record cannot be read, and that holds the
  bundle. Windows lets nobody remove an open file, so there it is opened only at that moment.
- **Window names `do` and `sizer`** (`unfinished.py:341` accepted only the gate run's). Without them a
  record cannot be judged by what that window's own comparison covers.
- **Optional field `may_go`**, for the Case "Do's own files gone, or a leftover snapshot gone, is not a
  difference". A #1294 record has none and is read as `[]`.
- **`close(left_out=…)`.** What the driver itself copied in is no change.
- Location, lock, settling and the order of judging are as #1294 shipped them. An older driver that
  meets a `do` or `sizer` record cannot read it, so it holds the bundle.

## An extra refusal: `driver.advance` (as in the previous round)

For a bundle its record holds, where the files alone call for Do, `advance` raises `DoRefused` with the
hold's line (3 lines at `driver.py:45`). Existing tests, for example
`test_planted_gates_and_accepted_summary_leave_the_bundle_planned`, require every later advance to
raise. Without this it would return silently on `HELD`, and assertions outside the brief's list would
have had to change.

## Assertions beyond the brief's list

Both are in `template/tests/test_unfinished_gate_run.py`:

- **Changed** (previous round): `test_what_the_do_that_follows_writes_does_not_hold_it` (docstring 1167,
  assertion 1182), from `(state.PLANNED, [])` to `(state.PLANNED, [self._record()])`. The test kills a
  sizer and a builder. Its docstring said "it has no record of its own yet", which is what this issue
  adds. Criterion (b) requires it: the bundle still reads `PLANNED`, and the next run still builds it.
- **Added** (this round), before line 1548: in
  `test_a_run_judged_clean_is_not_called_unfinished_when_only_its_record_stays`, a later `pdca gates 7`
  says that the gate run was judged. Nothing that was asserted there changed. The Case is "Judged clean
  but the record cannot be removed", and gate runs share that code.

## Ruled out, with cost

This round:

- **Only leave the copied names out, without the mark `judged`.** 20 lines of `unfinished.py` go and 10
  come instead. Later commands then still call the Do unfinished, and after an edit of the operator's
  own they say that the driver died. Tried: 4 tests go red.
- **Rewrite the record by its path, without the open handle.** 4 lines fewer. It fails if the builder ran
  `chmod -R a-w` or `chmod 000` on the records, and it could write into another file that stands at
  that path by then. Tried: 2 tests go red.
- **Take the copied files out again instead.** About 6 lines in `_bring_in`. It throws away an output
  that was accepted, so the next run pays for a whole build again. The lines for the other two outcomes
  would still have to be fixed.
- **Make the directory writable and remove the record after all.** About 8 lines in `_drop`. The Case asks
  to tell the operator to delete the file. This would also change permissions the driver did not set,
  and it does not help on a read-only mount.
- **Have later commands ignore a judged record.** About 2 lines in `settle_all`. The next Do or gate run
  then cannot write its own record in that directory. Its line says to make the directory writable and
  does not name the file to delete. And `pdca signoff`, which has no record of its own, would write to
  the bundle beside the old one, which then holds it.
- **Have the `next:` line ask the disk instead of the window.** About 5 lines fewer. If the directory
  cannot be read (`chmod 000`), the disk only says that it cannot be told. Tried: 2 tests go red.

Previous round, still so:

- **Remove the leftover record at the start of Do**, as the target does (`leaves.py:3365`). 5 lines fewer.
  What a dead run's builder plants while the new Do waits for a lane or builds its tree is then
  believed, against a Case. Tried: 2 tests go red.
- **No `may_go` field, and Do's own paths simply not recorded.** About 6 lines fewer. But a planted
  `patch.diff` is one of Do's own paths, so criterion (a) would fail.
- **Exempt other bundles' records in #1038's check.** About 25 lines fewer. The human settled this one: it
  could hide a deleted hold.
- **Pass the hold into `_copy_in`.** One parameter instead of the exception `_NotCopied` (10 lines). It
  breaks `test_do_safety_boundary.py:193`, which pins that call and is not on the brief's list.

## Refuting the test

`template/tests/test_unfinished_do.py`, 45 tests.

**(a) Genuine red? Yes.** The project's C4 script reverts the production change and runs the tests again:
of the 45 tests 42 then fail, with 72 failures counting each case, no error and no load failure. The
first ones read `'COMPLETE' != 'HELD'` and `'BUILT' != 'HELD'`. Three tests stay green without the fix,
because they guard against holding too much, or an older format: `test_a_stub_has_no_window`,
`test_only_its_permission_bits_changed` and `test_a_gate_run_s_of_the_version_before_is_read_too`.

I also ran the same 45 tests on the **rejected attempt's** source: 16 failures, no error. All seven cases
of the extended test fail there, and seven of the eight new tests. The eighth is the one about the
older format.

And I broke this round's change in 20 single places, one at a time: each time a test went red. The test
for the older format goes red if either new field loses its default.

**(b) Production path? Yes.** The tests run the real `pdca` commands in child processes, on a real bundle
root, with real scripts as builder and sizer. Each question is asked in a new process. Nothing of the
record, the window or the comparison is mocked. Three tests use a small driver script around the
production calls: in two it adds a pause after copy-in, in one it marks a failed builder as retryable
and skips the wait.

**(c) Fixture includes the fault? Yes.** The driver is killed with SIGKILL while the builder or sizer
runs, after that has planted `patch.diff`, `check-gates.json` and an accepted `SUMMARY.md`. For this
round the builder or sizer itself takes the write permission away from the records' directory, as the
reviewers did, and it stays that way while the later commands run.

## Checks run

- **C4 (`run-verify.sh`) on this patch: `C4 PASS`.** With the fix all 288 tests of the six touched modules
  pass; without it all six modules go red. The worktree was unchanged afterwards.
- **Whole driver suite**, on the final source: 4599 tests, 1 failure and 1 error. Both also fail on an
  unmodified export of the target in this sandbox:
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (unix sockets are blocked here) and
  `test_real_installed_copy_nests` (the host's `bwrap` copy is not trusted from in here). After that run
  only two test files changed: one more case and one unused import less in the new file, and one line
  moved in `test_unfinished_gate_run.py`. C4 ran on the result.
- **Root suite**, on a clean export with this patch: one of its tests fails, `test_render_then_slice`. It
  runs the whole driver suite in a rendered instance, where three tests do not pass: the two above, and
  `test_no_pdca_toml_is_clean_error_not_traceback`. The unmodified target fails there with the same
  three.
- **Update test (`test_update_compat`)**, in a clone with the release tags: OK, from v0.60.0 to this patch.
  The previous round could not run it.
- **Python 3.11**, the oldest version supported: the new test file passes, 45 tests. Everything else ran
  on 3.14.
- Docs lint, site render and link audit: clean. `run-prod-path.py`: the test imports production.
- Commit hooks: the target has gitleaks and a guard for machine-local files, and no formatter. gitleaks
  finds nothing in the 18 changed files. The hook itself was not run, as nothing was committed. The
  local gitleaks is 8.21.2; the hook pins 8.30.1.
- **Not run:** Windows, where the record is opened by its path. A gate run or Do on a network file system.

## For the human to know

- **A record that nobody can read any more** (the builder ran `chmod 000` on the directory, or put
  something else at the record's path). A later command then cannot know that it was judged. It says that
  this cannot be told and names the record or its directory, but none of Do's files. This Do's own line
  warns of that.
- **The summary at the end of a `pdca flow` run** still says "resume with `pdca flow 7`" for every bundle
  it leaves behind, whatever stopped it (`flow.py:3627`). The lines above it name the record. I left that
  general line alone.
- **A process that outlives a killed driver.** Not asked for in this round. It is seen until a re-run has
  made its own comparison, and not after (#1289). A clean sizer pass replaces the leftover record and
  then removes its own, so what an old builder writes between that and the new builder's window is not
  seen. The Cases ask for exactly this. `docs/04-do.md` tells the operator to end the old builder first.
- **The adversary's minor notes on the previous round.** The outdated comment (`leaves.py:5681`) is
  corrected. Two of the three exits that no test covered now have one (a copy-in that is undone, one
  that is refused). Still without one: that the sizer pass leaves the old record in place until its own
  is written (`only=` at `leaves.py:2668`). The wording nit in `hold.Run` is as it was.
- **Several unconfined builders at once.** Another lane's Do now also writes a record under the bundle
  root, so that is one more reason such a wave is refused. `docs/04-do.md` already says to run
  unconfined builders one after the other.
- **A brief edited after a killed Do** holds the bundle, as the brief wants. The line says that the change
  can be the operator's own, and that deleting the record accepts it.
- Comments in modules this patch does not touch still say "unfinished gate run" where a Do's record is
  now meant too (`flow.py`, `cli.py`, `signoff.py` and others). No message to the operator is wrong
  because of it.
- No NEEDS-HUMAN item, and no external dependency beyond the brief.
