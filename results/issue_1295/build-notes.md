# Build notes: issue_1295, iteration 3. An unfinished Do or sizer pass holds the bundle

Lines are those of the target tree Do was given: `f45122f` (`main` + #1129 + #1294). Paths without
a directory lie in `template/src/pdca_harness/`.

This round starts from the patch turned down in round 2 and changes only what the carry-forward
names. Against that patch: `leaves.py` +119 −52 lines, `hold.py` +24 −10, `unfinished.py` +16 −3,
`docs/04-do.md` +9 −1, and two test files.

## The carry-forward, point by point

**Cause, as found at sign-off.** `_siblings_changed` (`leaves.py:5267`) compares all that stands under
the bundle root with how it stood at launch. Round 2's patch took every difference under
`.unfinished-beats/` for another bundle's record, the mode of the directory itself included. The path
of the directory names no bundle, so `hold.Run.name` (`hold.py:285`) took the whole root as named.

1. **The directory is now named as what it is.** A new function `_records_changed` sorts what differs
   there: other bundles' records, one line for each bundle as before, and the directory itself, one
   line that says what became of it and what to do. The refusal line says the same
   (`_siblings_said`, `leaves.py:5346`). The Do is still refused.
2. **No other bundle is held for it.** `hold.Run.name` stops the bundle whose Do it was, and names no
   other. Neither the line of the Do nor that of the run says that the root could not be checked. A
   record that does appear, change or go still refuses the Do and holds its bundle.
3. **Tests with the directory there at launch.**
   `test_one_judged_clean_is_not_called_unfinished_when_only_its_record_stays` runs each of its seven
   cases both ways, without the directory and with it. New: a Do with a sizer pass before the builder
   (`test_so_it_is_where_the_do_s_own_sizer_pass_made_it`) and `pdca flow 7 8`
   (`test_a_flow_holds_no_other_bundle_for_it`).
4. **The sizer's window closes in a `finally`** around the audit, scrub and settle (`leaves.py:2992`).
   `test_a_sizer_pass_whose_clean_up_failed_itself` has `_sizer_audit` raise in a `pdca flow` run: with
   something planted the bundle reads `HELD` in that same run, without it no record stays.

**What counts as another bundle's record.** A file whose name is one a beat gives (a record, one that
is being written, a lock beside one), if it appeared, or if the record it belongs to stood there at
launch or stands there now. All else is a change to the directory: another mode, a link or another
directory in its place, no directory at all, a file no beat makes, and a lock file left by a beat that
has ended. The last one matters: lock files are never deleted, so in an instance in use there is one for
every bundle that ever had a gate run. `chmod -R a-w` changes them all, and without this rule each of
those bundles would be named and held.

**What the operator reads now**, read with the real CLI. Bundle 9 had a gate run that ended, so its lock
file lies there. The builder of 7 also builds normally:

| It then runs | The line on the directory | Bundle 8 in `pdca flow 7 8` |
|---|---|---|
| `chmod 500` on the directory | "itself changed: its mode was 0775 and is 0500. No other bundle's record there differs from launch. Make "…" a directory the driver can read and write, …, then re-run." | not held. Its own Do is refused because nothing can be recorded there, and says so |
| `chmod 700` | the same, with 0700 | is built |
| `chmod 300` or `000` | the mode, then "No other bundle had a record there at launch. Every bundle reads HELD until the driver can look into it." | not held by the run. It reads `HELD` from disk until the directory is open again |
| `rm -r` | "it is gone." | is built |
| makes a file `stray` in it | "files there that are no record differ: "stray" was made." | is built |
| removes the record of 8, alone or with the directory | (with the directory: "it is gone."), and "the record of a beat on issue_8 changed" | held. A third bundle is not |

In each case bundle 7's Do is refused, nothing is copied in, and its output directory is kept and
named. If its own record could not be removed either, the lines on that are those of round 2.

## Decisions to check

- **The Do stays refused, and the good output is not copied in.** You left that open. A builder that
  runs unconfined changed something outside its bundle, and #1038's rule is to refuse that. The output
  is not lost, but the next Do builds again.
- **A first Do ever is judged differently, as in round 2.** With no directory at launch there is nothing
  to compare it with. After `chmod 500` its output is copied in, and only the record has to be deleted.
- **A stray file refuses the Do as a change to the directory.** Round 2 called it "another bundle's
  record, which its name does not tell" and held every bundle in the run.
- **`chmod 300`** (can be entered, cannot be listed) was "the bundle root was not checked". It is the
  same case, so it now gets the directory's line. This needed one parameter on `_sibling_walk`
  (`leaves.py:5046`, `:5127`). Only the check after the builder uses it. Before a launch such a
  directory still refuses the Do.
- **The driver does not put the mode back.** It names it.

## The whole patch

#1294's record is also opened around the two other processes that can write a bundle: the Do builder
and each sizer pass. The peer mirrored is `gates._Watch` (`gates.py:1270` opens, `:1308` closes).

| Where (target line) | Change |
|---|---|
| `leaves.py:5594` `_do_build_launch`, after the seed check at 5719 | Opens the `do` window as the last step before the builder starts. If it cannot be recorded, the Do is refused. |
| `leaves.py:2738` `_sizer_hold`, return at 2762 | Opens the `sizer` window as the last step before the sizer starts. |
| `do_safety.py:962` `_bring_in` (1006, 1013, 1018, 1030, 1037, 1046) and `:1064` `_after_builder_line` | Every way a Do ends closes the window after its clean-up. If the record stays, the line says why, and nothing goes on. |
| `do_safety.py:545` `_Hold` | Carries the window. `judged()` closes it once and gives the same answer each time. |
| `leaves.py:2959` `_after_sizer` (2992-2994, 3090) | Closes the sizer's window while the bundle is still open to the driver, before anything reads the verdict. **This round:** in a `finally`. |
| `leaves.py:3340` `do_build` (3363-3365), `:2678` (removed), `:3098` | A leftover record stays until the new one replaces it. Only what Do itself writes meanwhile is left out of it. |
| `leaves.py:3520` `_report_failed_do` (3549) | The advice goes by the record when that holds the bundle, or only has to be deleted. Today's #1127 text stands only without one. |
| `leaves.py:5267` `_siblings_changed` (5293, 5312, 5343), `:5346` `_siblings_said`, `:5217` `_sibling_take`, `:4948`, `:5046`, `:5127` | Another bundle's record that appears, changes or goes refuses an unconfined Do, worded as a record. The Do's own is no finding. **This round:** the directory itself, as above. |
| `hold.py:285` `Run.name` (295), `:408`, `:519`, `:96`, `:166` | A `pdca flow` run holds the bundle such a record is of. A record whose name does not tell its bundle holds the root. **This round:** the directory holds none. |
| `driver.py:38` `advance` (45) | Raises on a held bundle, see below. |
| `do_safety.py:711`, `:738` | The lines no longer say that the next Do builds on what was lost. |
| `unfinished.py:84`, `:217`, `:333`, `:417`, `:510`, `:549`, `:628`, `:806`, `:866` | The new windows, what each covers, their wording, and a record that says it was judged. **This round:** `of_a_beat` (before `:310`), and the way out for the directory (`:857`). |
| `state.py:35`, `template/.gitignore.jinja:51` | Comments only. |

Docs: `docs/04-do.md` (751, 1003, 1125, 1142-1152, 1158-1166) and `docs/11-troubleshooting.md` (54, 76,
81), as the brief lists. Beyond its list, because this change made them false or incomplete:
`docs/05-check.md:748, 754, 766`, `docs/08-command-reference.md:82, 123, 163`,
`docs/10-upgrading-an-instance.md:124`. This round only `docs/04-do.md` changed: a point on the directory
alone; that a builder which also takes its own record away before the kill leaves nothing to hold the
bundle by; and that a judged record leaves out what Do copied in, so a later change to that goes unseen.

**Changes to the record itself**, unchanged since round 2: the window names `do` and `sizer`; the
optional fields `may_go` and `judged` (a #1294 record has neither, and is read as `[]` and false); the
record can be written in place when its directory is shut. Location, lock and the order of judging are
#1294's.

**`driver.advance` raises `DoRefused`** with the hold's line for a bundle that its record holds, where the
files alone call for Do. Existing tests, for example
`test_planted_gates_and_accepted_summary_leave_the_bundle_planned`, require every later advance to raise.

## Assertions beyond the brief's list

In `template/tests/test_unfinished_gate_run.py`:

- **Changed** (round 1): `test_what_the_do_that_follows_writes_does_not_hold_it` (assertion 1182), from
  `(state.PLANNED, [])` to `(state.PLANNED, [self._record()])`. A killed Do now leaves a record, which is
  what this issue adds. Criterion (b) requires it.
- **Added** (round 2), before 1548: a later `pdca gates 7` says that the gate run was judged.
- **No assertion, this round:** the helper `_interrupted` (589-597) now ends its driver also when a check
  in it fails. Without the fix that driver stayed and kept the next case waiting for 90 seconds, which
  then ended in a timeout and not in an assertion. The run without the fix took 300 seconds, now 18.

In the new file, one test of round 2 is replaced: `test_a_record_that_does_not_tell_whose_it_is_refuses_it_too`
pinned a file `stray` as another bundle's record. `test_what_only_tells_of_one_refuses_it_too` has names
that can be one: a lock that was made, a record that is being written, one with a name that is cut short.

## Ruled out, with cost

This round:

- **Not refuse the Do for the mode.** One character, `[:3]` to `[:2]` in `_records_changed`. It accepts
  what an unconfined builder changed outside its bundle, and the other cases (removed, replaced, shut)
  need the line all the same. Tried: 5 tests go red.
- **Exempt only the directory's own entry, and keep taking each file in it for a record.** About 20 lines
  fewer. The lock files of ended beats then name and hold their bundles, which is the fault of round 2
  again. Tried: 3 tests go red.
- **Leave `chmod 300` as "not checked".** About 6 lines fewer. The run then holds every bundle for it,
  against point 2. Tried: 2 tests go red.
- **Put the mode back and go on.** About 8 lines. It sets permissions the driver did not set and hides
  that the builder wrote outside its bundle.
- **Only have `hold.Run.name` skip the directory.** 3 lines instead of the new function. The Do would
  still say that another bundle's record changed, against point 1.

Earlier rounds, still so: leaving the copied names out of a judged record without marking it as judged
(10 lines fewer, 4 tests red); rewriting it by its path (4 fewer, 2 red); removing the leftover record at
the start of Do, as the target does (5 fewer, 2 red); no `may_go` field (6 fewer, breaks criterion (a));
exempting other bundles' records in #1038's check (25 fewer, settled by you: it could hide a deleted
hold).

## Refuting the test

`template/tests/test_unfinished_do.py`, 51 tests.

**(a) Genuine red? Yes.** With the production change reverted 47 of the 51 fail, 103 failures counting
each case, with no error and no load failure. The four others are controls that guard against holding or
excusing too much, or an older format: `test_a_stub_has_no_window`,
`test_only_its_permission_bits_changed`, `test_a_gate_run_s_of_the_version_before_is_read_too` and
`test_what_else_keeps_the_driver_from_looking_into_it_is_no_change_to_it`.

On the source of **round 2** the same tests give 28 failures in 8 tests, no error. All five builder cases
with the directory there at launch are among them, and so are the Do with a sizer pass, `pdca flow 7 8` in
all four variants, and the sizer whose audit raises.

I also broke this round's change in 23 single places, one at a time. Each time a test went red. That
showed two gaps while I worked, and the fourth control above closes them.

**(b) Production path? Yes.** The tests run the real `pdca` commands in child processes, on a real bundle
root, with real scripts as builder and sizer. Five tests use a small driver script around the production
calls: two pause after copy-in, two mark a failed builder as retryable and skip the wait, one has
`_sizer_audit` raise, as you asked. (The Ctrl-C cases also have Python handle that signal as in a
terminal.) One test calls two production functions directly and gives one of them an I/O error from the
operating system.

**(c) Fixture includes the fault? Yes.** The driver is killed with SIGKILL while the builder or sizer runs,
after that has planted files. For this round the builder itself changes the records' directory, which is
there at launch with the lock file of a real, ended gate run in it. In `pdca flow 7 8` bundle 8 is a real
second bundle that is or is not driven. The record of bundle 8 that goes is that of a gate run that was
really killed.

## Checks run

- **C4 (`run-verify.sh`) on exactly this patch: `C4 PASS`.** With the fix all 294 tests of the six touched
  modules pass; without it all six modules go red. The worktree was unchanged afterwards.
- **Whole driver suite**, on the final source: 4605 tests, 1 failure and 1 error. Both come from the
  sandbox I run in: `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (unix sockets are blocked)
  and `test_real_installed_copy_nests` (the host's `bwrap` copy is not trusted from in here). After that
  run only the test helper `_interrupted` and one sentence in `docs/04-do.md` changed. C4 ran on the
  result, with both modules that use the helper.
- **Root suite**, in a clean clone with this patch and the release tags: one of 62 tests fails,
  `test_render_then_slice`. It runs the driver suite in a rendered instance, where three tests do not pass:
  the two above and `test_no_pdca_toml_is_clean_error_not_traceback`. An untouched clone of the target,
  run the same way, fails with the same three. The update test (`test_update_compat`) passes.
- **Python 3.11**, the oldest version supported: the new test file and the two test files of #1038 and
  #1127 pass, 157 tests. Everything else ran on 3.14.
- Docs lint, site render and link audit: clean. `run-prod-path.py`: the test imports production.
- Commit hooks: the target has gitleaks and a guard for machine-local files, and no formatter. gitleaks
  finds nothing in the patch or in the 18 changed files. The hook itself was not run, as nothing was
  committed. The local gitleaks is 8.21.2; the hook pins 8.30.1.
- **Not run:** Windows, and a network file system.

## For the human to know

- **A record that nobody sees go.** If another beat's record appears after the launch and goes again
  together with the whole directory before the check, nothing shows it.
- **A record whose name does not tell its bundle** (the bundle's own name is longer than 100 characters, or
  the record was caught while it was being written). The Do's own line says just that. But a `pdca flow` run
  still holds every bundle for it, as in round 2, and does so in #1127's words, "could not check the bundle
  root", which are not true there. I left them: `test_flow_forged_sibling_publish.py:900` pins them, and the
  brief allows no other assertion to change. Words of its own would take about 10 lines in `hold.py`.
- **What Do copied in, changed after the judgement.** Round 2's reviewer raised this and it was not asked
  for: beside a judged record that stays, a later change to the copied `patch.diff` is not seen. That is a
  write after the last comparison (#1289), as after any Do. `docs/04-do.md` now says so.
- **The summary at the end of a `pdca flow` run** still says "resume with `pdca flow 7`" for every bundle
  it leaves behind, whatever stopped it (`flow.py:3627`, not touched). The lines above it name the record.
  Material for a follow-up issue.
- **A process that outlives a killed driver** is seen until a re-run has made its own comparison, and not
  after (#1289). `docs/04-do.md` tells the operator to end the old builder first.
- **Several unconfined builders at once.** Another lane's Do now also writes a record under the bundle
  root, so that is one more reason such a wave is refused. `docs/04-do.md` already says to run them one
  after the other.
- Comments in modules this patch does not touch still say "unfinished gate run" where a Do's record is now
  meant too (`flow.py`, `cli.py`, `signoff.py` and others). No message to the operator is wrong for it.
- No NEEDS-HUMAN item, and no external dependency beyond the brief.
