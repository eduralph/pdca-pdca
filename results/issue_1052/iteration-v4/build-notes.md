# Build notes — #1052 builder-gate-input-integrity (iteration 4)

**Base built on:** the lane worktree `$PDCA_WORKTREE` (`pdca-harness.pdca-wt-l0`) at
`23aab39`, which is `main` @ `0304352` plus #920's accepted `patch.diff`. `$PDCA_VERIFY_BASE`
was unset. Every `path:line` below is in the patched file (`23aab39` + this `patch.diff`)
unless marked `base:` (`23aab39`) or `v3:` (`23aab39` + iteration 3's `patch.diff`, the code
the round-3 ruling cites).

`patch.diff` is against `23aab39`. It applies cleanly to a fresh `git archive 23aab39`
export (applied outside any repository), and the 8 files it gives are byte-identical to the
worktree's. The test is in the bundle at the path the brief names,
`template/tests/test_gate_input_integrity.py`, identical to the patch's copy.

## Read this first — what iteration 4 does about the carry-forward

Iteration 3's design is kept whole: the plumbing resets on checked state, the hashing, the
launch check, the put-back. Each of the 5 bugs in the round-3 ruling is fixed where it
happens, and each has a red cell driven through `driver.advance` or `sweep.sweep`. Every
new cell fails on base, and every one but the 2 guards fails on v3. A mutation that takes
each fix out again turns its cell red (table under "Mutation checks").

Two things need the human's eye. Both are argued below:

- **Bug 4's cell does not follow the ruling's sequence literally.** That sequence cannot pass
  under the mechanism the same ruling prescribes. The cell builds the state the sequence
  stands for, a driver killed while its builder ran, for real (SIGKILL).
- **One fix beyond the five:** a lane whose git dir's `reftable` is a link. Found while I
  corrected the reftable docs the ruling names. A builder can use it to have the driver
  detach the **main checkout's** `HEAD`. It is pre-existing (on base the next `reset --hard`
  moves `main` itself), but v3's put-back runs the first git write after the builder stops.
  The fix is 3 lines, plus 1 cell. Veto it and the rest stands alone.

### Bug 1 — a detached HEAD at an id naming no readable commit was accepted

- **Fix.** `_lane_head_kept` (`leaves.py:4531-4590`) keeps a lane's `HEAD` only when it is
  detached **and** names a commit git can read (`:4556`).
  - `attached == ""` is `symbolic-ref -q HEAD` exiting 1 (`worktree.py:1138-1147`).
  - `head` is `rev-parse --verify --quiet HEAD^{commit}` (`_commit_id`, `worktree.py:138-142`).
  - In v3 (`v3:leaves.py:4521`) the test was `now == ""` alone.
- Anything else is put back detached at the launch commit (`worktree.detach_at`, i.e.
  `update-ref --no-deref HEAD <launched>`).
  - The put-back counts only once it reads back as `attached == "" and head == launched`
    (`:4570`).
  - Copy-in is then refused, naming the lane's `HEAD` (the `named` list returned at
    `:4590`).
  - The stderr line says "names no commit git can read (its object is missing, or it is no
    commit)" (`:4581-4582`).
- The pre-launch read was already `worktree.head(wt) if worktree.attached(wt) == "" else
  None` (`leaves.py:4791`), so a lane whose `HEAD` names no commit already refused before
  launch. This bug was only on the way out.
- **Cell:** `NoRefMovesThroughTheLane.test_a_head_naming_no_commit_is_put_back_and_copy_in_is_refused`
  (test `:367`). Three builder acts:
  - the ruling's case: a commit of its own whose loose object it then unlinks;
  - a well-formed id of no object;
  - a blob's id.
  - Each run, one builder ran; the Do raised `DoRefused` and stayed PLANNED; exactly one
    `Do refused:` line names `<lane git dir>/HEAD`; "no commit git can read" is on stderr;
    the lane is detached at the base; and every ref is unchanged.
- **Red:** on v3 and on base, all 3 subtests fail with `copy-in went ahead: None`.

### Bug 2 — a sweep interrupted after the index was removed said "left as is"

- **Choice: the ruling's second option.** The sweep reports the lane as changed and clears
  the owner stamp, as `rebuild_for_gate` and `stage` already do when they fail. I did not
  take "fail before any mutation":
  - `sweep_lane` can fail after the index is out in two places: `read-tree` (an
    `index.lock`, a missing object, a full disk, a permission) and `clean` (a file it cannot
    remove).
  - Only the lock can be looked for in advance. A 2-line `index.lock` probe would still
    print "left as is" over a lane with no index for every other cause.
  - Reporting is the one fix that is true whatever the cause.
- **Fix.** `sweep_lane` (`worktree.py:1185-1223`) returns `(changed, why)`.
  - Once `HEAD` is detached, a `_checkout` or `clean` failure returns `True` with "checking
    its HEAD (…) out again, or the clean after, failed part-way, so it is left changed but
    not clean …" (`:1213-1220`).
  - In `sweep.py`, "(left as is)" is appended only when `not changed` (`:388-391`), and the
    owner stamp is unlinked whenever `changed` (`:392-399`).
  - On base the message was `clean/reset failed (left as is)` (`base:sweep.py:369-370`); on
    v3 it was `… (left as is)` (`v3:sweep.py:383`).
- **Cell:** `ASweepThatFailsPartWaySaysSo.test_it_says_so_and_drops_the_owner_stamp` (test
  `:1212`).
  - Do reaches BUILT, so the owner stamp names the bundle. An `index.lock` goes into the
    lane's git dir, then the sweep runs.
  - A line names the lane; no line says "left as is"; `owner_of` is None.
  - With the lock gone, the next gate read gives a tree holding the patch.
- **Red:** on v3, `['sweep: checkout.pdca-wt: checking its HE…is)'] != []`. On base,
  `['sweep: checkout.pdca-wt: clean/reset failed (left as is)'] != []`.

### Bug 3 — a memory cap hid a builder command that cannot start

- **Fix.** In `_invoke` (`leaves.py:785-789`), with `on_spawn` given and a cap prefix in
  force, `_command_or_raise(argv[len(cap)], workdir, run_env)` runs before either spawn
  (interactive or headless).
  - `argv[len(cap)]` is the leaf's own `argv[0]`: the ruling's `shutil.which(leaf.argv[0],
    path=<run_env PATH>)`.
  - `_command_or_raise` (`:855-869`) looks the command up as `subprocess.Popen` does.
  - A name with a directory in it is resolved from `workdir`.
  - Any other name is looked up on `run_env`'s `PATH`, each entry joined onto `workdir`
    (`:864`). `_posixsubprocess` resolves a relative or empty `PATH` entry after it has
    `chdir`ed to `cwd`, so this mirrors it.
  - The lookup raises `FileNotFoundError` (ENOENT), or `PermissionError` (EACCES) for a
    command that is there but cannot be executed.
  - Probed: a relative `PATH` entry (`bin`), an empty entry, a `./bin/x` name, a missing name
    (ENOENT) and a mode-644 file (EACCES) each give what `Popen` would.
- **Why it runs only when `on_spawn` is given.** Only Do's builder passes `on_spawn`
  (`leaves.py:4869`). It is what turns "the wrapper started" into "the builder started".
  - Ungated, `tests/test_leaf_memory_cap.py` goes from 22/22 OK to **12 errors**. Its cells
    capture the argv of fake CLIs that are never installed (`fake-vendor-cli`,
    `variant-cli`, `escalated-cli`), and 4 advisory cells then fail with `KeyError: 'argv'`.
  - Ungated, every other leaf under a cap would also change its failure from
    `LeafError(1, …)` to `FileNotFoundError`, which the ruling does not ask for.
  - Gated, `test_leaf_memory_cap` stays 22/22 OK. With no cap configured nothing is looked
    up, so the spawn is byte-identical to before.
- **Cell:** `ARefusedLaunchLeavesAHeldLaneWhole.test_a_builder_command_that_cannot_start_under_a_memory_cap_puts_it_back`
  (test `:953`), headless and interactive.
  - `_memory_cap_prefix` is patched to `["env", "--"]`, as the ruling says. `env` starts on
    any host and exits 127 for a missing command, as `systemd-run` exits 1.
  - The builder is `<tmp>/no-such-builder`, run through the real retry wrapper and
    `_invoke`.
  - `_invoke` is called once and the Do raises `FileNotFoundError`. The lane is back on
    `lane-own`, whole: `HEAD`, index = branch tree, `status --porcelain --ignored` empty, the
    base-only file gone, the branch unmoved.
- **Red:** on v3 and on base, the headless leg gives `LeafError(127, ['env', '--',
  '…/no-such-builder'])`. The interactive leg gives `None`: an interactive non-zero exit is
  not fatal, so the Do went on.

### Bug 4 — a killed driver's planted branch was put back by the next refused launch

**Mechanism, as the ruling prescribes it:**

- **Launch record.** `worktree.record_launch` (`worktree.py:768-788`) writes
  `<lane>.launch` (`_launch_file`, `:761-765`), beside the owner stamp and the lane lock,
  outside the lane and its git dir.
  - It holds `"<launch commit> <bundle>\n"`.
  - The text goes to a fresh `O_EXCL` temp file, is `fsync`ed, and is `os.replace`d over the
    sidecar, never written through a link.
- **Written before the spawn.** `_do_build_launch` writes it at `leaves.py:4809-4825`.
  - This is after the last pre-launch refusal (`_refuse_unreadable`, `:4808`) and before the
    attempt is counted (`_record_loop_attempt`, `:4828`) and before the spawn.
  - A write that fails refuses the Do before launch (`:4818-4824`); the docs list that
    refusal (`docs/04-do.md:339-340`).
- **Settled only after the check.** `_lane_head_kept` settles the record only when the lane
  reads detached at a readable commit:
  - found that way (`:4556-4558`), or
  - put back that way and verified (`:4570-4572`).
  - A `HEAD` that could not be put back leaves the record.
- **Other settles.** A Do whose builder process never started settles its own record on the
  way out (`_do_build_command`, `:4702-4706`). `sweep._remove_tree` settles the record of a
  lane it removes, but only once the lane path is really gone (`sweep.py:243-249`).
  - Its fallback is `rmtree(ignore_errors=True)`, which can leave part of a lane, `.git`
    included. A record settled then would let the next Do take a planted branch for a held
    one.
  - **Cell:** `ALaunchRecordGoesOnlyWithItsLane.test_a_lane_left_keeps_it_and_a_lane_gone_takes_it`
    (test `:1241`). With `worktree remove` failing and `rmtree` a no-op, `sweep --remove`
    leaves the lane and the record. A real `sweep --remove` takes both.
  - Red on v3 and base: the record functions do not exist. Mutant 7 (settle always): red.
- **An unsettled record yields no held branch.** `_held_branch` (`leaves.py:4600-4636`) runs
  before `ensure` (`:4697`).
  - With a record (`worktree.launch_unsettled`, `worktree.py:791-800`; anything at that path
    counts, an unreadable one as `("", "")`) and the lane on a branch, it detaches the lane
    where it is (`detach_at(lane_wt, at or commit)`, `:4625`). No ref moves.
  - It prints one line naming the lane, the branch and the bundle whose launch was never
    seen ending, and returns None, so there is no put-back.
- **Why a sidecar of its own rather than inside `.owner`** (the ruling's "e.g."):
  - `owner_of` (`worktree.py:750-758`) returns the whole stripped file as the bundle name,
    and readers compare it to `d.name` (`rubric.py:133`, `worktree.py:1474`).
  - `.owner` is also unlinked on 10 paths that have nothing to do with a launch (e.g.
    `worktree.py:944, :965, :1126`, `sweep.py:242, :399`). A record must survive until the
    check.
  - Putting the record in it would change what every `owner_of` reader gets, and lose the
    record on those paths. A separate sidecar changes no reader: 4 functions, 47 lines,
    `worktree.py:761-807`.

**The cell, and why it deviates from the ruling's sketch.** The ruling's sketch is:
"Do #1 reaches BUILT, plant symbolic-ref HEAD refs/heads/main, Do #2 refused pre-launch ->
lane detached, stderr names it".

- Under "clear it only after `_lane_head_kept` has run", Do #1 reaching BUILT **is** its
  check running, so the record is cleared.
- A branch planted after that cannot be told apart from one a person attached (`git
  checkout lane-own`). For that case the round-2 ruling asks for the put-back.
- So the literal sequence goes green only with one of these:
  - **(i) never put back after a lane's first Do.** That drops the round-2 P2 put-back for
    every reused lane, and turns my guard cell (below) red.
  - **(ii) "B-lite": never put back on a branch another worktree has checked out.** That
    contradicts the round-2 ruling's motivating case: a lane an older driver made off the
    default branch with `worktree add --force`, which holds `main`.
- I took neither. The cell builds the state the sketch stands for, for real:
  `NoRefMovesThroughTheLane.test_a_branch_planted_while_a_killed_driver_ran_is_never_put_back`
  (test `:446`).
  - Do #1 reaches BUILT.
  - Do #2 runs in a forked child (`driver.advance`). Its builder runs `symbolic-ref HEAD
    refs/heads/main`, then the child is **SIGKILLed** while the builder runs. The parent
    asserts `WTERMSIG == SIGKILL` and that the lane is on `main`.
  - Do #3 is refused pre-launch (`_new_output_dir` raises). Asserted: no builder ran, the lane
    is detached, a stderr line names the lane and `refs/heads/main`, and every ref is
    unchanged.
  - Do #4: the lane is put on `main` again and the record is still unsettled. Its reset
    cannot detach (`_head_paths` patched to None), so `ensure` makes no worktree and the Do
    is refused. The lane is still detached, by `_held_branch` alone, and named; refs are
    unchanged.
- **Guard:** `ARefusedLaunchLeavesAHeldLaneWhole.test_a_branch_attached_after_a_finished_do_is_put_back`
  (test `:974`). Do #1 reaches BUILT, `git checkout lane-own` runs in the lane, and Do #2 is
  refused pre-launch. The lane is back on `lane-own`, whole. Green on v3; red on base, which
  has no put-back.
- **Red (kill cell):** on v3 and on base, `(0, 'refs/heads/main') != (1, '')`: the refused
  Do put the lane back on `main`.

### Bug 5 — under reftable, planted in-progress refs survived

- **Fix.** `_LANE_REFS` (`worktree.py:318-327`) lists the names of `_LANE_STATE` that git
  keeps as refs: `ORIG_HEAD`, `MERGE_AUTOSTASH`, `AUTO_MERGE`, `CHERRY_PICK_HEAD`,
  `REVERT_HEAD`, `REBASE_HEAD`, `BISECT_HEAD`, `BISECT_EXPECTED_REV`, `NOTES_MERGE_PARTIAL`,
  `NOTES_MERGE_REF`.
  - `_checkout` (`:397-423`) removes the files first, as before. Then it runs **one**
    `update-ref --no-deref --stdin` transaction of `delete <name>` lines, which must succeed
    (`:415-417`).
  - A failure makes `_checkout` return False, and the reset, sweep or put-back reports it.
  - `--no-deref` applies to every line, so each line is the ruling's `update-ref --no-deref
    -d <name>`. One process instead of 10, on every reset, gate read, `pdca try`, sweep and
    put-back.
- **Probe evidence** (git 2.53, `__pycache__/scratch4/probe1.sh`, `probe3.sh`, `probe4.sh`):
  - **Both stores:** symbolic `ORIG_HEAD`, `MERGE_AUTOSTASH`, `CHERRY_PICK_HEAD`,
    `REBASE_HEAD` and `BISECT_HEAD` pointing at a victim branch are each deleted by
    `update-ref --no-deref -d` with rc=0. The victim branch is unchanged, and a later `git
    reset --hard` there moves no ref. `AUTO_MERGE`, `REVERT_HEAD`, `NOTES_MERGE_*` and
    `BISECT_EXPECTED_REV` were not planted and also delete with rc=0, so deleting an absent
    name succeeds.
  - **`FETCH_HEAD` and `MERGE_HEAD`:** `error: refusing to update pseudoref`, rc=1. They are
    files in either store, so they stay off `_LANE_REFS`, and `_take_out` removes them.
  - **Files store, garbage `CHERRY_PICK_HEAD` file:** the whole batch fails (`fatal: cannot
    lock ref 'CHERRY_PICK_HEAD': … reference broken`, rc=128), and so does a single `-d`
    (rc=1). So the transaction runs **after** `_take_out`: in the files store nothing is
    left to be broken.
  - **Reftable, without the fix:** an `ORIG_HEAD` symref to `main` in the lane, then `git
    reset -q --hard` there, **moved `main`**.
- **Cell:** `NoPlantedInProgressRefSurvivesAReftable.test_every_lane_git_takes_them_out`
  (test `:682`, `git clone --ref-format=reftable`; skipped where git cannot make a reftable).
  - Planted with git itself: `symbolic-ref` of `ORIG_HEAD`, `CHERRY_PICK_HEAD`,
    `REBASE_HEAD` and `BISECT_HEAD` to `main`, and `update-ref MERGE_AUTOSTASH <stash
    create>`.
  - Legs: the gate read, the next Do's `ensure`, `pdca try`, the end-of-flow sweep and a
    put-back.
  - After each leg none is left, and a person's `git reset --hard` there moves no ref and
    stores no stash entry.
  - The files-store twin `NoPlantedInProgressRefSurvives` (test `:618`) is a guard: green on
    v3, red on base.
- **Red:** on v3, every reftable leg gives `['ORIG_HEAD', 'CHERRY_PICK_HEAD', 'REBASE_…ASH']
  != []`. On base, both stores are red.
- **Docs corrected, as ruled:**
  - The "No lane state is read" bullet (v3's `docs/04-do.md:497-505`, including `:501-503`)
    now says the ref names are deleted as refs, and that in a reftable this is the only way
    they go (`docs/04-do.md:529-547`).
  - v3's `:579-583` claimed "no reset clears" a reftable `ORIG_HEAD`. It is replaced with
    what really remains: `HEAD`'s log and per-worktree refs stay, as they do with the files
    store (`docs/04-do.md:636-638`).

### Beyond the five — a lane whose `reftable` is a link (flag for the human)

- **Probe** (`__pycache__/scratch4/probe5.sh`, git 2.53, a reftable repository). The lane's
  `worktrees/<lane>/reftable` is replaced by a symlink to the main checkout's
  `.git/reftable`.
  - `git -C <lane> symbolic-ref HEAD` then reads `refs/heads/main`: the **main checkout's**
    `HEAD`.
  - `git -C <lane> update-ref --no-deref HEAD <commit>`, exactly the driver's `detach_at`,
    **detached the main checkout's `HEAD`** at that commit; the branch itself did not move.
  - In v3 that `update-ref` is `_lane_head_kept`'s put-back, run as soon as the builder stops.
  - On base, the next `reset --hard` in the lane moves `main` itself.
- **Fix.** `_lane_git_dir` (`worktree.py:224-256`) returns None when the git dir holds a
  `reftable` that is not a real directory (`:246-248`). So no driver git runs in that lane:
  - Do refuses before launch, the gate read raises `WorktreeError`, and the sweep leaves it
    as is and names it.
  - `_held_branch` and the put-back find nothing to act on.
  - The `HEAD` check once the builder stops cannot put it back. It refuses copy-in naming
    `HEAD` and the link (`leaves.py:4573-4583`) and says to remove the lane.
- **Why the directory alone.** `probe6.sh`: in a **real** lane `reftable/` holding symlinks
  to the main checkout's `tables.list` and tables, the same `update-ref`, the delete
  transaction and a compaction leave the main checkout's `reftable/` **unchanged**.
  - Git writes new tables in that directory and replaces `tables.list` by rename, so those
    links are replaced, not written through.
  - Hard links follow from the same rename and unlink design. I did not probe them.
- **Cell:** `ALinkedReftableGetsNoGit.test_no_lane_git_writes_through_it` (test `:695`).
  - Do #1 reaches BUILT. Do #2's builder swaps the link in.
  - Asserted after Do #2: the main checkout is still on `main` (`symbolic-ref`), every ref is
    unchanged, and every file of its `.git` but `objects/`, `worktrees/` and `FETCH_HEAD`
    is byte-identical. The Do raised `DoRefused`, with one `Do refused:` line naming the
    link.
  - Then each later lane git runs with the link still there (the gate read, the next Do's
    `ensure`, `pdca try`, the sweep, a put-back), each judged on its own, with the same three
    assertions.
- **Red:** on v3, `(1, '') != (0, 'refs/heads/main')`: the main checkout's `HEAD` was
  detached through the lane. On base, `copy-in went ahead`. With only the 3-line check taken
  out, the result is the same as v3.
- **Docs:** `docs/04-do.md:488-503` ("No other repository") and `docs/07-crosscutting.md`
  (the sweep paragraph).

## Mutation checks

Script: `__pycache__/scratch4/mutate.py`. Each mutant copies the worktree's `template/src`,
takes one fix out with an exact string edit (asserted to match once), and runs the named
cells with `PYTHONPATH` set to the copy. Every one gave the expected result:

| Mutant | What is taken out | Cell | Result |
|---|---|---|---|
| 1 | `and at is not None` in `_lane_head_kept` | head naming no commit | RED, 3/3 subtests |
| 2 | part-way sweep returns `changed=False` | sweep part-way | RED, "(left as is)" |
| 3 | `_command_or_raise` call in `_invoke` | memory-cap missing command | RED, both legs |
| 4a | `launch_unsettled` read in `_held_branch` (`launch = None`) | killed driver | RED |
| 4b | `record_launch` call | killed driver | RED |
| 4c | record settled in `started()` (on spawn, before the check) | killed driver | RED |
| 4d | `_settle_launch` a no-op (never settled) | guard: attached after a finished Do | RED |
| 4e | an unspawned Do's own record not settled | failure-after-reset [wrapper fails before spawn] | RED |
| 4f | no detach in `_held_branch` | killed driver (Do #4 leg) | RED |
| 5a | the ref-delete transaction | reftable cell / files twin | RED / green (guard) |
| 5b | transaction without `--no-deref` | reftable cell | RED |
| 6 | the 3-line `reftable` check | linked reftable | RED, main `HEAD` detached |
| 7 | `_remove_tree` settles whether or not the lane is gone | record goes only with its lane | RED |

## Refuting my own test — answers

- **(a) Genuine red?** Yes.
  - **C4** (`engine/scripts/run-verify.sh`, the instance's runner, `PDCA_BUNDLE` and
    `PDCA_WORKTREE` set): green leg, 42 tests OK. Red leg (production hunks reverted, `git
    apply -R --exclude=tests/* --exclude=template/tests/*`): `FAILED (failures=96)`, then
    `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Afterwards the worktree
    is byte-identical to base + `patch.diff` again.
  - **Per cell**, the new cells against the v3 and base packages (`PYTHONPATH`): every new
    cell fails on both, except the 2 guards, which pass on v3 and fail on base, as
    designed.
  - **Per fix**, see the mutation table.
- **(b) Production path?** Yes. Every cell drives `driver.advance` from PLANNED, or calls
  `sweep.sweep`, `worktree.for_gate` / `ensure` / `stage` / `reattach` themselves.
  - Only the builder process is faked: `_invoke_leaf_resilient` is patched, or only
    `_invoke`, wrapped, so the real retry wrapper and the real spawn run.
  - The memory-cap cell runs the real `_invoke` with the real `subprocess` spawn under
    `env --`.
  - The kill cell's Do #2 is the real driver in a forked process, really SIGKILLed.
  - The reftable cells run real git on real reftable repositories.
  - No production function is re-implemented in the test.
- **(c) Fixture includes the fault?** Yes.
  - A commit object really unlinked from `objects/`.
  - A real `index.lock` in the lane's git dir.
  - A real wrapper process that starts and exits non-zero for a builder path that does not
    exist.
  - A driver really killed with SIGKILL mid-builder, with the planted `HEAD` asserted present
    before the next Do.
  - Refs really planted with git in a real `--ref-format=reftable` repository.
  - A real symlink from the lane's `reftable` to the main checkout's.
  - Nothing is curated out. The cells skip only where the host cannot make the fault at all:
    no `os.fork`, or a git with no reftable.

## Gates I ran (the project's own runners, from the instance root, with `timeout`)

- **C4** `run-verify.sh`: **PASS** (green 42 OK; red 96 failures), on the final
  `patch.diff`.
- **T2** `run-docs-check.sh`: **PASS**. `lint_docs: OK`; `render_site: wrote 72 page(s)`,
  `link audit OK`.
- **T3** `run-suite.sh`: `rc 1`, from one pre-existing cell and nothing else (final
  `patch.diff`).
  - Driver suite: `Ran 3447 tests … FAILED (failures=1, skipped=2)`. 42 of them are this
    file's; an earlier discovery count found 0 that failed to load.
  - Root suite: `Ran 52 tests … FAILED (failures=1)`. That failure is
    `test_render_then_slice`, whose rendered slice fails on the same one cell (log line
    1457).
  - That one failure, `test_leaf_workspace_admission.PublisherLeafEnvironment
    .test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude',
    interactive=True)`, `['PATH'] != []`, is **pre-existing**: it fails the same way with
    the base package (`PYTHONPATH=base src`). The patch does not touch that test file or
    the publisher.
- **Commit-ready:** the target's pre-commit is the machine-local-file guard plus gitleaks,
  with no formatter.
  - `gitleaks stdin` on `patch.diff` and on the test file: `no leaks found`.
  - No machine-local file is in the patch.
  - Every touched `.py` parses, and no added line is over 100 columns.
- **CI note (pre-existing):** the target's GitHub CI runs `tests.test_render_and_run`,
  `test_update_compat` and `test_workflows`. `template/tests/*` (this file, like
  `test_builder_sandbox.py`) runs in this instance's T3, not in GitHub CI.

## Costs

- **Production size:** `patch.diff`'s `template/src` hunks are 101.2 KB (v3: 85.6 KB),
  under the 150 KB backstop the ruling cites; the whole patch is 227.0 KB. v3 → v4 is
  `leaves.py` +131/−24, `worktree.py` +88/−16 and `sweep.py` +18/−8 lines.
- **Runtime:**
  - 1 more git process per lane checkout (the transaction).
  - 1 small file write plus `fsync` and rename per builder launch, and 1 unlink once it is
    checked.
  - 1 `lstat` per `_lane_git_dir`.
  - With a cap and Do's builder, 1 `PATH` walk before the spawn.
- **Behaviour:**
  - A builder that fails to start under a cap is now `FileNotFoundError` /
    `PermissionError` (as unbounded), not `LeafError(1)`. That holds only for Do's builder.
  - A record left by a killed driver keeps withholding the put-back until a later Do's check
    (below).

## What it still does not cover (in `docs/04-do.md:621-638`)

- **Killed driver.** The lane stays as the builder left it until the next Do. Porcelain git
  someone runs there meanwhile acts on it.
- **A record outlives a hand fix.** It also withholds the put-back from a later
  refused-before-launch Do when a person has put the lane on its branch by hand. That Do
  leaves the lane detached and says so. Remove `<lane>.launch` once the lane is checked.
- **The record lies outside the lane.** It sits beside the owner stamp, in the directory
  holding the lane. That directory is none of the write roots the driver grants a builder
  (the edit root, the output directory, the bundle). I did not verify, family by family,
  that each sandbox keeps a builder out of it.
  - An unconfined builder (`generic`, which prints `ran unconfined`) can delete the record,
    as it can anything else there. If its driver is then killed, the next refused Do puts
    the lane back on whatever branch the builder left it on.
  - Not in the docs: the unconfined line already says only the checks after the builder
    stopped stood between it and the instance.
- **A process the builder leaves running.** Headless leaves have their process group swept on
  exit (`docs/07-crosscutting.md`, "Processes are swept"). But a process that left the group,
  or any process an interactive builder leaves, can attach the lane after the check. The
  record is settled by then, so a later refused Do puts the lane back on that branch.
  Closing that means stopping every process the builder leaves; out of scope.
- **Smudge filter that reads history.** The round-3 ruling gave no ruling on the adversary's
  finding, so it is not part of this rebuild.

## Process notes

- **Filesystem.** Everything was written in the worktree or the bundle. Scratch (probes, the
  v3/base package copies, mutants, gate logs) is under the worktree's git-ignored
  `__pycache__/scratch4/`, left for the harness to reclaim.
- **No cleanup commands.** None were run. One probe (`probe2.sh`, the missing-commit case)
  deletes a loose object **inside its own scratch repository** to make the fault, as the
  test cell does with `Path.unlink`.
- **Git.** No stash, commit, push or PR.
