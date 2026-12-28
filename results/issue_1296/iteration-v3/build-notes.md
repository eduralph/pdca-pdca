# Build notes: #1296, the window of a sign-off session (third attempt)

Base: worktree HEAD `66e3b23` (`main` with #1129, #1294 and #1295 folded in). "Base" line numbers
are of that commit, all others are with the patch. Paths without a directory are in
`template/src/pdca_harness/`; `T:` is `template/tests/test_unfinished_signoff.py`.

## For the human first

1. **One existing assertion changed, against leg (g). It needs your waiver.**
   `template/tests/test_unfinished_gate_run.py:1217-1220` wanted *no* record after a SIGKILL
   during a sign-off session. This slice exists to leave one there. The assertion now wants that
   record to be of the `sign-off` window; the state it wants is as before. No other existing
   assertion changed.
2. **The brief contradicts itself on one kind of `UNRESTORED`, and you have to choose.** If the
   session hid an open §6 row and the run could neither open it again nor move `SUMMARY.md` aside,
   §9 still reads as before. Then (d) wants `HELD` later on. "What is compared" (§9 and nothing
   else) and (i) want the opposite.
   - *As built:* not held, as before the patch, so the next `pdca flow` can apply the session's
     `accept`. The run exits 1, and its line says that no later command stops, and what to do
     first (`unfinished.py:745`). ADR-0025 and `docs/05-check.md` say so too. `T:564` pins it.
   - *To hold it instead:* write that record again with a mark that no text matches, with words of
     its own. About 12 lines in `unfinished.py`, for the 13 of `_holds_nothing` that would go; one
     test turned round; two sentences in the docs. Estimated, not written.
3. **An open session is no hold, as (f) says.** So while one runs, an accept that it wrote reads
   `COMPLETE` in another shell, until the run puts §9 back. That is as before the patch; I checked
   both. The deferred list asks whether you want that (C5, live status reads).
4. **The red T3 row of iteration 2 is very probably a race in git, not this patch.** See "T3".
   I suggest an issue for it. A red of that one kind says nothing about this change.
5. **Three docs pages outside the brief's list are now incomplete. I left them.**
   - `docs/08-command-reference.md:123`: name "a sign-off session" beside builder, sizer, gate rows.
   - `docs/10-upgrading-an-instance.md:126`: add "So can one whose driver was killed while a
     sign-off session was open, if §9 of its `SUMMARY.md` changed (issue #1296)."
   - `docs/11-troubleshooting.md:55`: add "`a sign-off session was open on it` means that §9
     changed; a ticked box does not count there."
6. **To file, not fixed here** (both are on the base too):
   - `pdca flow 7 9`, with 9 a link to 7 and a `signoff-decision` already there, applies it under
     7 and then opens a session for 9 (the loop before the session, `flow.py:4561`; base `:4466`).
   - A leftover record that cannot be removed is settled for each name on its own (#1294). A
     re-run that names both, with the file still there, can stop at one name and go on under the
     other. A bundle and its link in different chunks (more than 5 bundles) get two sessions.

## Iteration 2's findings

| Finding | Change | Test |
|---|---|---|
| P2: a decision applied under one name while the other name's record stays | One window and one answer for each bundle directory, whatever names the batch has it by (`flow.py:163`, `:178`, `:215`, `:225`; `unfinished.py:828`) | `T:936`: link before and after the bundle, record of 7, of the link, of both. On iteration 2's code it fails with "it was applied" |
| The same with a shared record (unverified edge) | The same change. `beside=` and the fallback in `close` are gone | `T:903`, `:921`, `:982`, `:992`, `:1001`, `:1013` |
| T3 red | None, see "T3" | – |
| Two wrong statements in the docs | `docs/05-check.md:766-772`, `:1819-1824`; ADR-0025 `:42-45`, `:77-78` | – |
| "Put §9 back" offered where it cannot work | Left out where §9 was not read before the session (`unfinished.py:1117`) | `T:379` |
| Half of "What is compared" untested | – | `T:396`: ten texts, each judged by the record and by `put_back_signoff` |
| Idle passes, then the wrong reason | The wave neither waits for such a bundle nor names it with the budget (`flow.py:4465`, `:4545`, `:4597`, `:4606`) | `T:661` with 1 and 3 passes, and every test of a stuck record |

While checking the last one I found more of the same kind:

- **The settled round still took such a bundle up in a later pass** and printed a remedy that could
  not work. It is skipped now (`flow.py:4509`; base `:4414`).
- **With the idle passes gone, no test bound the guards on build and auto-iterate** (`flow.py:4486`,
  `:4497`). `T:853` binds all three.
- Four assertions were too weak to notice a broken part (`T:379`, `:452`, `:680`, `:1013`). They are
  tighter now. `T:755`, a leftover record that cannot be replaced, is new.

## What the change does

- **The record goes on disk before the session** (`_open_signoff`, `flow.py:178`; called at `:969`
  and `:4573`; base `:879-883`, `:4478-4480`). A bundle that cannot be recorded gets a line and is
  not offered. An interrupt between two records undoes them (`flow.py:207`, `unfinished.py:805`).
- **What is compared** is a digest over what `put_back_signoff` goes by (`signoff.py:543`,
  `unfinished.py:287`, `:295`, `:320`).
- **Unreadable is not absent**: only `FileNotFoundError` means that there is no §9
  (`unfinished.py:304`). This is the second of the two places the brief names.
- **The window closes before any decision is applied** (`_end_signoff`, `flow.py:225`; base `:172`).
  If the record then stays, either it could not be removed (`UNSETTLED`, `:260`), or it shows a
  difference that the put-back missed (`UNRESTORED`).
- **`UNRESTORED` keeps the record** (`flow.py:248`), and the `Repair …` line gets its path and the
  ways out (`flow.py:330`, `unfinished.py:889`, `:1173`). The run's own hold line no longer says
  "nothing on disk records the hold" where one does (`hold.py:438`, `:516`, `:673`).
- **A failed §6 step is named as that**, not as a §9 that was not put back (`flow.py:295`).
- `cli.py:775` is a comment.

## `unfinished.py` outside the sign-off parts

The brief allows this only where a leg needs it:

- `open_window(…, also=…)` (`:828`), `_Record.names` (`:645`), `_whom` (`:713`): a bundle and a link
  to it in one batch (h). A gate run and a Do pass one name, so their lines read as before.
- `_undo` is now `undo` (`:805`; base `:731`): the batch interrupt (h) undoes from `flow`.
- `edit_line` (`:1029`) skips a session's record, as a tick does not touch §9.
- `Unrecorded` says "Delete that file by hand if it still cannot be replaced" where a leftover that
  holds nothing is in the way (`:860`). A gate run and a Do get that sentence too.
- `_at_once` (`:281`) is the opener that `_live` had inline.

## T3

The failing test (`test_m1_a_beat_queued_behind_a_on_its_slot_never_starts`) runs two lanes. Its log
starts with `worktree: could not create … -l0`, from `worktree.py:1198-1202`. That is a failed
`git worktree add`. The driver drops git's own message (`worktree.py:104`), so I ran the same two
git commands without our code: fetch, then `worktree add`, two lanes at once in a fresh clone (git
2.53.0).

| Rounds | `git worktree add` | failures |
|---|---|---|
| 80,000 | as the driver does it | 42 |
| 40,000 | with a lock around it | 0 |

Every failure reads `fatal: failed to read .git/worktrees/<the other lane>/commondir: Success`: one
`add` reads the directory that the other is still writing. The driver locks each lane, not the
repository. The log cannot prove that this was the cause that day, but it is the same command at the
same moment. An issue could ask for a lock around the `add`, and for git's message in the log. The
script is `work/stress/worktree_race.py` in my output directory.

## Tried or ruled out

- **Keeping one window for each name and matching the answers afterwards**: about 10 lines in
  `_put_back_all`, beside the 5 for `beside=`. It treats the symptom: the first window has removed
  the shared record by then, and its line is printed. One window for all names removes the cause.
- **Removing the records of a window all or none**: about 6 lines in `Window._drop`. It gains
  nothing. The record of 7 would come back, and the next command by the name 7 removes it before
  its first write, as it does with any that holds nothing.
- **Letting the name 7 find the record of a link to it**: each state read would have to resolve
  every entry of the bundle root, and it changes the judging, which is out of scope.
- **Treating a link that the session turned as a bundle of its own afterwards**: the run could then
  go on with 7 though the session had it by that link. Now both stop, and the line names the link.
- **Reassembling beside a record that cannot be removed**: the next `signoff.record` would differ
  from it, so the bundle would end up `HELD` for the driver's own outcome.
- **A digest of all of `SUMMARY.md`**: about 30 lines less, but each tick would hold the bundle,
  against (c).

## Refute your own test

- **(a) Genuine red? Yes.** `run-verify.sh` (C4) passes. With the production change reverted, 38 of
  the 41 new tests fail, those of (a), (b) and (d) all among them, 18 times with
  `'COMPLETE' != 'HELD'`. One result is an error, not a failed assertion: without the change
  `pdca status` hangs on a FIFO. The three that stay green guard what must not change: two for
  (e), one for a record that already holds. I also broke 38 single parts of the fix, one at a
  time. Each turned a test red: 36 in the new file, and two in the existing suites of #1294 and
  #710. The third guard goes red only when the judging itself is broken; I checked that too.
- **(b) Production path? Yes.** Every leg runs the real CLI (or `flow.flow`, for the single route)
  in its own process, and asks in a new one. Some wrap one function to place a fault, a write or a
  print at a point, and one stands in for the read of §9 before the session. None replaces the
  record, the comparison or the hold.
- **(c) Fixture includes the fault? Yes.** The session is a `sh` process that really writes the
  accept. The driver is really SIGKILLed while it is open, and in `AForgedAccept` it still runs
  while the bundle is asked about. For the P2 finding the bundle root has a real link. "Cannot be
  removed" is a real `chmod` for both records together; for one alone the refusal is simulated in
  `os.unlink`, as an immutable file takes root to set up.

(b), (d) and some of (h) need a non-root user and are skipped as root. The gates have one.

## Checks

- `run-verify.sh`: **C4 PASS** on the final patch. Green 117 + 41 tests; red 2 failures in
  `test_unfinished_gate_run` (the changed assertion) and 78 failures and 1 error in the new file.
- The new file and `test_signoff_session_outcome` also pass on Python 3.11, 3.12 and 3.13. The
  target's CI runs 3.12, and the gates here 3.14.
- `run-docs-check.sh`, `run-host-ci.sh`, `run-prod-path.py`: clean. `gitleaks` finds nothing, in
  the patch or in any changed file. The repo configures no formatter.
- `run-suite.sh`: **not green here, for reasons of the build sandbox alone.** I ran it twice, with
  the same result, on a clone of the base with the patch applied. (In the worktree the sandbox has
  unreadable placeholder files that the template tests trip over.) What did not pass:

  | Test | Rendered suite | Driver suite | Why |
  |---|---|---|---|
  | `test_publisher_gh_finds_no_login_in_the_os_keyring_either` | error | error | the sandbox allows no Unix sockets |
  | `test_real_installed_copy_nests` | fails | fails | the installed `bwrap` copy is not trusted inside the sandbox |
  | `test_no_pdca_toml_is_clean_error_not_traceback` | fails | passes | the template test starts that suite without `TMPDIR`, and `/tmp` is read-only here, so temporary files land in the rendered project; the untouched base fails the same way |

  `test_render_then_slice` fails with them, as it is what runs the rendered suite. The two-lane test
  of iteration 2's red T3 passed all four times. Check's own T3 has to show the three above.
- The suite, the other Python versions and the 38 broken parts ran before my last edit, which
  changed only the docstring of `Window.close` (`unfinished.py:684`). C4 and the rest ran after it.
- No external dependency came up that the brief does not name.

My working files are in `work/` of my output directory; nothing needs them. Five edit scripts of an
earlier session of mine are in `/tmp/claude-1000` (`edit_unfinished.py`, `edit_flow.py`,
`edit_flow2.py`, `edit3.py`, `show_summary.py`), outside my two roots. They can be deleted.
