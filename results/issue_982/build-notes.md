# Build notes: issue 982, iteration 2

Base: `02318bc` (`eduralph/pdca-harness` @ `main`). `path:line` below is the base, unless it
says "new". `src/` is `template/src/pdca_harness/`.

## What the change does

A Check reviewer or advisory the harness cannot confine is not spawned, unless
`[leaves.sandbox] posture_reason` accepts it. If it does, the bundle records the leaf before the
spawn, and §6 has an open row per such leaf, told from that record.

The refusal, the doctor wording and the row's place in §6 are attempt 1's. What changed is what
the sign-off sent back.

## The three findings

**1. C5: an intent to launch was told as a launch.** The record now has two steps
(`leaves._Unconfined`, new `src/leaves.py:6544`):

- Before the spawn the leaf's entry says `started: false`. If it cannot be written, there is no
  spawn.
- `_invoke`'s `on_spawn` (`src/leaves.py:933`), which Do's builder already uses to tell a launch
  that never happened (#1052), sets `started: true`.
- A command that could not be started has its entry taken back. A missing command, a missing `#!`
  interpreter, a file that is not executable, and an `env` line naming a missing command now
  give "leaf did not run" and no row.
- If the driver dies between the two steps, nobody knows. The row then says the leaf **may have**
  run unconfined. (The row's other half said "the code it re-ran" either way. It is now worded to
  hold for both.)

**2. T5: earlier records stopped a fresh Check before its leaves.** `_refuse_leftovers`
(`src/gates.py:974`) refused the gate run on them, so the bundle stayed BUILT. The gate run now
removes them on its way to the rows, and so does the N/A matrix of a close or halt
(`src/gates.py:244`, `:518`). `run_check_leaves` tries again on what stayed. Only the leaf whose
own record cannot be removed is refused, as the brief asks. Attempt 1 refused the whole round. Any
other leftover still refuses, and then nothing is removed. The cells drive `driver.run_issue` from
BUILT.

**3. Two advisories with one id gave one row.** The record is now a list. An entry is told apart by
family and, for two of the same family, by which one it is (`_nth_alike`). Such leaves never run at
once (`_check_width`, `src/leaves.py:7068`), so no write is lost, which was the brief's reason for
one file per leaf.

## Two things to look at first

**Three assertions in `test_leaf_memory_cap.py` changed, which the brief did not expect.** It says
to give that fixture a reason. I did, but three `[[leaves.advisory]]` cells (`:275`, `:287`,
`:293`) also pinned the whole argv under a memory bound. There the harness now starts an accepted
leaf through its own exec probe, as it starts Do's builder:
`systemd-run … -- python -I -c <probe> <fd> <the leaf's words>`. The leaf's own command line is
unchanged. `assertProbed` checks that what precedes it is exactly the harness's probe. Without a
bound, the default, the argv is today's to the byte. The reason: `systemd-run` starts whether the
leaf's command exists or not, so without the probe the harness cannot tell a leaf that failed from
one that never ran.

**The refusal quotes no word of the leaf's command.** Attempt 1 quoted the word that was no Claude
Code shape. For `env TOKEN=… my-review` that put the token in the bundle. A claude leaf's refusal
(#936) still quotes such a word; I left that alone.

## Changes, by base line

| Where | What |
|---|---|
| `src/leaf_confine.py:939`, `:1138`, `:1288-1318` | `_LeafUnaccepted`, raised where the leaf used to be spawned; `_posture_reason`, the one reading of the reason for doctor and spawn |
| `src/leaves.py:1424` | the harvest tells the record of the start and the end |
| `src/leaves.py:6515-6552` | `_Unconfined`, `_nth_alike`; `_confine_and_seed` hands the record to the spawn as its `preflight` |
| `src/leaves.py:7119`, `:7290` | a fresh round drops earlier records; the advisory site passes which of its id it is |
| `src/gates.py:244-247`, `:518`, `:974` | earlier records go before the rows, and no longer refuse the run |
| `src/state.py:158`, `:218`, `:257`, `:340` | the record's name, owner (Check), archiving and reader |
| `src/assemble.py:409`, `:497` | `unconfined_items`, added beside the vendor row as HUMAN, no verdict |
| `src/doctor.py:229`, `:270`, `:294`, `:363` | the posture row says Check will not run the leaf, and still offers the reason |
| `src/config.py:272`, `:736` | comment and stderr text only |
| `template/pdca.toml.jinja:849`, `:1025` | the gemini example and the `posture_reason` comment |
| docs 05, 08 (`:471`), 09 (`:188`), 10 (`:164`), 11 (`:388`), architecture 08, 09, 10 | as the brief lists |
| docs 00 (`:89`), 01 (`:248`), 04 (`:892`), 07 (`:715`) | not in the brief's list: one sentence each that the change made untrue or incomplete |

`driver.py` is untouched.

## Ruled out

For finding 1:

- **Drop the row when §6 says "leaf did not run".** About 3 lines in `assemble`. Wrong for a leaf
  killed part-way whose command is gone on the resume: criterion (c) wants both.
- **Write the record only once the leaf has started.** One step fewer, but an unwritable record
  could then refuse nothing, and (c) wants it before the spawn.
- **No probe under a memory bound.** One more condition where the harvest hands over `on_spawn`
  (`and not _memory_cap_prefix(leaf, cfg)`), and `test_leaf_memory_cap.py` keeps its assertions.
  But every capped leaf that fails or is killed would only read "may have run".
- **Look the command up instead of probing.** I estimate 11 to 16 lines (a parameter through
  `_invoke` and `_exec_watched`, and the look-up). It misses a missing `#!` interpreter and a
  wrapper that fails.

For finding 2:

- **Drop the records in `driver.py:122`, before `run_gates`.** 2 lines (`if` there is no
  `check-gates.json`: `drop_unconfined_records(d)`). `pdca gates` (`src/cli.py:1318`) does not go
  through there and would still refuse.
- **Let the gate run pass over them, and drop them only at the leaves.** 1 line in
  `_LEFTOVERS_KEPT`. After `pdca gates`, `pdca run` resumes and would keep them as its own.

For finding 3:

- **Refuse the second leaf.** About 4 lines. The refusal files a placeholder in the artifact both
  leaves share (`src/leaves.py:6845`), over the first one's findings, and it stops a configuration
  that runs today.
- **One file per spawned leaf.** The name would need the family and number. Ids are free text, so
  `lens-gemini` and a gemini `lens` would collide without an escaping scheme.

## Existing tests changed

- `test_driver_slice.py:2291`, `:2302`, `:2411`: a reason is set, what they pin is kept.
- `test_leaf_memory_cap.py`: a reason, and the three assertions above.
- `test_doctor.py`: none. Its three cells pass as they are.

## The three questions

- **(a) Genuine red?** Yes. With the production hunks reverted (`run-verify.sh`), 39 of the new
  file's 42 tests fail, on assertions, none on load. With them, all pass. The other three pin what
  must not change: confined leaves run with no row; a stub, a close and a halt give neither; a
  reason accepts no claude or codex leaf the harness refuses. I also broke the final code in 58
  ways, one at a time, and the new file fails for every one. In an earlier round three rules had no
  cell that binds them and got one each: a start an earlier driver saw, a leaf that exits 0 with no
  reported start, and the names `run_gates` hands to `unfinished.settle`.
- **(b) Production path?** Yes. `driver.run_issue` runs the real Check from BUILT, gates first.
  Outside `Started` only the vendor's CLI is faked, at `progress.run_with_heartbeat`. `Started`
  fakes nothing but the bound's wrapper, `env --` in place of `systemd-run … --`, and really spawns
  the leaves, headless and interactive.
- **(c) Fixture includes the fault?** Yes: commands that are really missing, a driver killed at the
  spawn and in mid-run, records left by an earlier Check, one that cannot be removed, one that
  cannot be written, two leaves with one id.

## What was run

All on the final patch, with the project's runners:

| Runner | Result |
|---|---|
| `run-verify.sh` (C4) | pass: red without the fix, green with it |
| `run-docs-check.sh` (T2) | clean |
| `run-prod-path.py` | the new test imports the production package |
| `run-suite.sh` (T3) | **not green in my sandbox**: root suite 62 tests, 1 failure; driver suite 4773 tests, 1 failure and 1 error |
| the commit hooks' rules (`gitleaks`, forbidden file names) over all 23 files | clean; the target configures no formatter |

The T3 failures come from the sandbox I run in, not from the change:

- `test_publisher_gh_finds_no_login_in_the_os_keyring_either` opens a unix socket, which is refused.
  It fails the same way on the unpatched base.
- `test_real_installed_copy_nests` sees another owner on the installed `bwrap` copy. It fails the
  same way on the unpatched base.
- `test_render_then_slice` runs the rendered project's whole suite: those two fail there, and
  `test_no_pdca_toml_is_clean_error_not_traceback`, as `/tmp` is not writable and that run has no
  `TMPDIR`. On one tree that test passes with `TMPDIR` set and fails without.

I ran T3 on a clean clone of the base with `patch.diff` applied, because in the worktree the render
tests stop at a file the sandbox puts there (`.mcp.json`, unreadable). **Check's own T3, outside the
sandbox, is the one that counts.**

## Known limits

- **An unconfined leaf can write to the bundle, its record included.** Check writes the leaf's
  entry again when the leaf is done. A process the leaf leaves behind, or a later unconfined leaf,
  can still change it. That is #1289, and docs 05 and architecture 08 say so.
- **"May have run" also covers a memory bound's wrapper that fails first**, although nothing ran
  then. The row errs towards saying it.
- **A record that cannot be removed, and a driver that then dies between gates and leaves.** The
  resume takes the record for its own, so §6 shows a row too many, never one too few.

## To note on #982 before publish

From the brief's `Supersedes`, as merging closes the issue:

1. No antigravity support: #1097 is the research on that CLI. Until then it is refused or accepted
   like any other family.
2. No family-level declaration: confinement is what the harness establishes. The table in docs 05
   states it per family.
3. Doctor's row changed after all, though the issue put it out of scope: #917 has landed, and its
   text would have been false.
4. "Taken at its word" is gone from `src/leaf_confine.py:913` and docs 05.

The four side findings on custom families are #1290.

## Housekeeping

- The worktree's ignored `.cache/` holds two clones of the base with the patch (`982-tree`,
  `982-mut`) and my logs and scripts (`982-*`). None is in the patch. C4 and T2 passed with them
  there, and the render tests commit only what git does not ignore. The end-of-flow sweep
  (`sweep_worktrees = "clean"`) clears them.
