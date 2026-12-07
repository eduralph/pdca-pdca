# Build notes — #1052 builder-gate-input-integrity (iteration 2)

**Base built on:** the lane worktree `$PDCA_WORKTREE` at `23aab39`, which is `main` @
`0304352` plus #920's accepted `patch.diff`. `$PDCA_VERIFY_BASE` was unset. Every `path:line`
below is either on that base (`base:`) or in the patched file (`new:`). In `worktree.py` and
`sweep.py` the base lines match the brief's, because #920 does not touch them. In `leaves.py`
#920 shifts the lines, so each is located by its symbol name.

`patch.diff` is against `23aab39`. It applies cleanly to a fresh `git archive 23aab39` export,
and the 7 files it gives are byte-identical to the worktree's.

## Read this first — what iteration 2 does about the carry-forward

Iteration 1's approach is kept where Check found no fault: plumbing resets, the base proof,
stale paths from the tree, and the launch check. Every carry-forward item is fixed at its
cause below, and each has a cell that a mutation reproducing the old code turns red (see
"Mutation checks").

1. **C5: the sweep now proves what it leaves, and names a mismatch.**
   `worktree.sweep_lane` (new `worktree.py:997`) checks the lane's `HEAD` out by plumbing
   and runs `clean -ffdxq`. It then runs `_not_base(wt, tip)` (new `:1015`), the same proof
   as the gate read. `sweep.py` (new `:377-386`, replacing base `:367-368`) appends
   `sweep: <lane>: cleaned, but it is not its HEAD's tree (<tip>): '<path>' as checked out
   is not …`, with the `git fsck` advice, and drops the owner stamp.
   - The cell is `test_the_sweep_names_a_swap_it_checked_out` (test `:687`). It is red on
     base, and red when `sweep_lane` skips the proof.
   - Why it names rather than "refuses": the sweep hands its tree to nothing. Every later
     reader (Do's `ensure`, the gate read, `pdca try`) proves the tree again and refuses
     there. Removing the lane would not mend the shared store, which is where the bad
     object lives.
2. **T5: a held lane is put back on every way Do can stop before the builder is spawned.**
   - Iteration 1 had two `try/except` put-backs: one around `ensure`…`_new_output_dir`, one
     around the pre-launch block. The setup between them was outside both: the `gh` PATH
     shim (`guard.shim_env`, base `leaves.py:4567`, new `:4660`), `env` and `extra`. So was
     a wrapper that fails before it asks for the prompt.
   - `_do_build_command` (base `:4500`, new `:4569`) is now split. It reads the held
     branch, then calls the new `_do_build_launch` (new `:4609`), which holds the old body
     unchanged from `ensure` on, under **one** `except BaseException`. That handler puts
     the lane back whenever `run["spawned"]` is unset (new `:4600-4606`).
   - `spawned` is set in `prompt_for`, the point where the wrapper is about to spawn an
     attempt (new `:4728`). This is the point #920 already uses for `spent`.
   - The put-back also gets the commit `ensure` reset the lane to. `ensure(record=run)`
     (new `worktree.py:875`, `:920`) stores it, and `reattach(was=…)` (new `:973`) adds that
     commit's tree to the paths to remove. Without it, a HEAD pointed elsewhere after the
     reset hid what the reset had checked out. The launch-check cell found this during the
     build.
   - Cells: `test_a_failure_after_the_lane_reset_puts_it_back_on_its_branch` (test `:510`)
     injects 5 failures: output dir, rubric, **PATH shim (codex family, T5's own case)**,
     `_take_hold`, and a wrapper that fails before spawning. Then
     `test_an_interrupt_before_the_builder_is_spawned_puts_it_back` (`:548`, a
     `KeyboardInterrupt`), and `test_a_lane_found_on_a_branch_at_launch_refuses_and_is_put_back`
     (`:558`). Each subtest starts from the lane whole on its branch (`_held_again`,
     `:502`), so every red is its own.
3. **The binary hunk.** `_apply` (new `worktree.py:390-399`) runs `git apply` with
   `GIT_OBJECT_DIRECTORY` set to an empty `TemporaryDirectory` of the driver's own, with
   `GIT_ALTERNATE_OBJECT_DIRECTORIES` dropped and `GIT_NO_LAZY_FETCH=1` (new `_git_out`,
   `:119-135`).
   - In git's `apply.c`, `apply_binary` takes the postimage from the store whenever
     `has_object(new id)` is true, and does not hash it. Otherwise it decodes the hunk's own
     data and **checks the result against the id**. With an empty store it always takes the
     second path. A text hunk reads no object, and the preimage is hashed from the work
     tree file.
   - Every reader that applies `patch.diff` uses `_apply`: `rebuild_for_gate` (new `:801`,
     base `:310`), `stage` (new `:866`, base `:366`), `_overflow_create` (new `:1158`, base
     `:557`) and `for_publish` (new `:1220`, base `:608`).
   - The cell is `test_every_read_applies_the_hunks_own_data` (`:741`). It covers the gate
     read, `pdca try`, the host-CI tree and an overflow tree. The patch is a real
     `git diff --binary --full-index`, and the swapped object sits under the postimage's
     own id.
4. **Rebase, bisect and sequencer state.** `_LANE_STATE` (new `worktree.py:273-279`) now also
   lists `rebase-merge/`, `rebase-apply/`, `REBASE_HEAD`, `sequencer/`, all of `BISECT_*`,
   `NOTES_MERGE_*` and `FETCH_HEAD`. `_take_out` (new `:282`) removes a directory whole and
   anything else as the entry itself, never following a link.
   - The cell is `test_no_planted_rebase_bisect_or_sequence_survives_a_lane_git` (`:402`).
     It plants a `rebase-merge/` whose `head-name` is `main` and whose `orig-head` is the
     base, plus `REBASE_HEAD`, `BISECT_START` naming `main`, and a `sequencer/`.
   - After each lane git (gate read, `ensure`, sweep, put-back) it checks that none of
     them is left. It then runs `git rebase --abort` and `git bisect reset` in the lane, as
     `git status` suggests, and asserts no ref moved and the lane's HEAD stayed put. On base
     `git rebase --abort` moves `main` to the base.
5. **T3 (the publisher PATH red).** Out of scope (brief). It is **red on base**: on a pure
   `git archive 23aab39 template` export, `tests.test_leaf_workspace_admission` gives
   `Ran 62 tests … FAILED (failures=1)`, the same subtest
   `test_publisher_git_check_asks_with_the_environment_the_leaf_gets (family='claude',
   interactive=True)`. The patched tree gives the identical result. Whether to require a
   clean full-suite rerun on the gate host is the human's call. Evidence for it is under
   "Full suite".

Hardening done on the way (no carry-forward item asked for it; each is cheap and stated in
docs 04):
- **Batched re-checkout.** v1 ran one `cat-file --filters` per filtered file (its own
  ruled-out note). `_not_as_checked_out` (new `:466-502`) now makes 3 git runs in all,
  however many files there are:
  1. `hash-object -w --stdin-paths` into a private object dir;
  2. `update-index -z --index-info` into a private index;
  3. `checkout-index --all --force --prefix=<private dir>/`.

  Then a byte compare.
- **Hard links in the head log.** `_clear_head_log` (new `:222`) also removes a hard-linked
  `logs/HEAD` (`st_nlink != 1`). Git appends through a hard link exactly as it does through
  a symlink. A cell subtest covers this (`:884`, `link='hard'`, red on base).
- **A FIFO in the lane's git dir.** `_lane_git_dir` (new `:177`) requires the lane's `HEAD`
  to be a regular file, and `_small_file` (new `:150`) opens with `O_NONBLOCK`. Every git
  opens `HEAD` first, and would wait for ever on a FIFO there.
- **`for_publish` resolves the commit itself.** It resolves `base_commit` to a full id
  before the proof (new `:1201`).

## What the change does, site by site

### `template/src/pdca_harness/worktree.py`

- **`_git` → `_git_out`** (base `:90`; new `:104`, `:119`). `_git` keeps its contract.
  `_git_out` returns stdout bytes and takes stdin. It can also be given a private object
  dir (`objects=`, alternates dropped, no lazy fetch) or a private index (`index=`). Every
  lane git still carries `_NO_HOOKS` and `--work-tree` (#1029).
- **`_commit_id`** (new `:138`). The base is resolved once, in the primary, to a full id.
- **`_small_file`, `_lane_git_dir`** (new `:150`, `:177`). These are the "no git in a
  redirected lane" rule.
  - The driver reads `.git`, `commondir` and `gitdir` itself: no link followed,
    `O_NONBLOCK`, a regular file only, at most 4 KiB.
  - They must lead `<primary>.pdca-wt[-lN]` → `<common>/worktrees/<x>` → back, and
    `HEAD` must be a regular file.
  - Only then is git asked, and it must agree.
- **`_clear_head_log`, `detach_at`** (new `:222`, `:246`). `update-ref --no-deref HEAD
  <base>`, after taking out a link, FIFO or hard link at `logs` or `logs/HEAD`.
- **`_FULL`** (new `:261`). This is `-c core.sparseCheckout=false`, given to every driver
  `worktree add` (new `:757`, `:843`, `:933`, `:1139`, `:1192`) and to the private
  `update-index` / `checkout-index`.
- **`_LANE_STATE`, `_take_out`** (new `:273`, `:282`). See item 4 above.
- **`_tree_paths`, `_head_paths`, `_remove_gone`** (new `:296`, `:303`, `:313`). The stale
  list comes from `ls-tree` of the previous HEAD commit, never from the index (v7 §9
  ruling). `_remove_gone` removes nothing through a link, under `..` or `.git`, nor a
  directory, nor the same file reached by a case-folded name.
- **`_checkout`** (new `:349`). It removes `index` and `_LANE_STATE`, runs
  `read-tree --reset -u --no-sparse-checkout <oid>`, then `_remove_gone`.
- **`_reset`** (new `:373`). In order: `_lane_git_dir`, `_head_paths`, `detach_at`,
  `_checkout`, `clean`.
- **`_apply`** (new `:390`). See item 3 above.
- **`_hashes`, `_same_bytes`, `_not_as_checked_out`, `_not_base`** (new `:439`, `:451`,
  `:466`, `:505`). The commit is hashed against its id. The tree id is rebuilt from
  `ls-files --stage -t`. Every file is hashed (`--no-filters`) and a symlink by its target.
  A skip-worktree or unmerged entry is a mismatch. A filtered file is accepted only if
  re-checkout from the private dir gives back its bytes (v7 §9 ruling).
- **`rebuild_for_gate`** (base `:245`; new `:708`). Its docstring is superseded, as the
  brief asks (new `:723-733`).
  - Creation is `_FULL --detach` (`:757`), and the reset is `_reset(wt, base, "-ffdxq")`
    (`:768-769`, replacing base `:290`).
  - Then `_not_base`, which raises naming the path (`:777-785`), then `_apply` (`:801`).
- **`stage`** (base `:323`; new `:814`). The same steps, best-effort (`:853-866`).
- **`ensure`** (base `:375`; new `:875`).
  - It takes `record=` and stores the base it resets to (`:919-920`).
  - Reuse is `_reset(wt, base, "-ffdq")` (`:923`, replacing base `:410`).
  - Creation is `_FULL --detach <sha>` (`:933`, replacing base `:417`), which closes the
    default-branch fallback (base `:123`).
  - Then `_not_base`, which prints a `worktree:` line naming the path and returns None
    (`:938-944`).
- **`attached`, `head`, `reattach`, `sweep_lane`** (new `:955`, `:967`, `:973`, `:997`).
  - `reattach(ref, was=)` builds the paths to remove from the tree HEAD names (and
    `was`'s tree), then runs `symbolic-ref`, `_checkout`, `clean -ffdq` and `_not_base`.
    This follows the v6 ruling ("files and index match the held branch") without a
    porcelain `reset --hard`, which would read `ORIG_HEAD`.
  - `sweep_lane` is item 1 above.
- **`_overflow_create`** (base `:535`; new `:1125`). `_FULL --detach` add, then `_not_base`
  (which declines naming the path), then `_apply`.
- **`for_publish`** (base `:566`; new `:1167`). `_FULL` add, then `_commit_id`, then
  `_not_base` (raises), then `_apply`.

### `template/src/pdca_harness/sweep.py`

- The lane clean (base `:367-368`: `clean -ffdxq`, then a commit-less `reset --hard`) is now
  `worktree.sweep_lane(lane_wt)` (new `:377`). It appends the `why` line, and unlinks the
  owner stamp only when it cleaned (new `:378-386`). The module docstring, `_git`'s
  docstring and the registration-guard comment are updated (new `:19-20`, `:52`, `:335`).
- The line `sweep: clean lane worktree … (build artifacts dropped, checkout kept)` is kept,
  because `test_builder_sandbox.py:991` asserts it.

### `template/src/pdca_harness/leaves.py`

- **`do_build`** (base `:2526`): the `run` comment names the new keys (new `:2562-2564`).
- **`_after_builder`** (base `:4488`; new `:4490`). It takes `lane=(wt, launched)` and, when
  `_git_redirects` (new `:4347`, the refusal shape) found nothing, calls
  **`_lane_head_kept`** (new `:4507`). That function puts a HEAD naming a branch, or one git
  cannot read, back detached at the launch commit. It returns the path, so copy-in is
  refused with one `Do refused:` line naming the lane's `HEAD`.
- **`_put_back_branch`** (new `:4543`). It reattaches the lane, or prints one line with the
  `worktree remove` / `worktree add --force` commands to do it by hand. It never raises.
- **`_do_build_command`, `_do_build_launch`** (base `:4500`; new `:4569`, `:4609`). See item
  2 above.
  - The launch check (new `:4680-4696`): the lane must be detached at launch, or Do refuses
    with call count 0.
  - `ensure(d, cfg, record=run)` (new `:4618`, base `:4525`).
  - `spawned` (new `:4728`, base `:4617`).
  - `_after_builder(…, (wt, launched))` (new `:4752`, base `:4640`).

### Docs and template

- **`docs/04-do.md`.**
  - The refused-before-launch list is in §The tree the builder edits:
    - the isolation-failure bullet (`:331-335`);
    - the "not detached at the base" bullet (`:336-338`);
    - the put-back paragraph, now covering every stop before spawn (`:340-351`).
  - §Isolated in a worktree:
    - the #1029 hooks paragraph is reworded for the plumbing reset;
    - the new paragraph "Nothing a builder can write in its lane drives the driver's git
      (#1052)" (`:453`) has six rules: no other repository (`:470`), no ref moves
      (`:480`), no lane state read (`:490`), stale files by the tree (`:499`), the tree
      proven (`:504`), and the patch reads no shared object (`:523`);
    - "What it costs" (`:532`) and "What it still does not cover" (`:548`);
    - the smudge line in "What this does not cover" (`:589`).
- **`docs/07-crosscutting.md`.** The lanes paragraph has the lane-trust sentence (`:608`).
  The `sweep_worktrees = "clean"` description (`:1266-1278`) says the sweep checks `HEAD`
  out by plumbing, removes rebase state, proves what it leaves and names a mismatch.
- **`template/pdca.toml.jinja:227-229`.** The `sweep_worktrees` comment said "`git clean
  -fdxq` + `reset --hard`". It now describes the new sweep, so the template matches docs
  07. No test pins that text (searched `tests/` and `template/tests/`).

## What I tried and ruled out (with costs)

- **`cat-file --batch --filters`** for the batched re-checkout. Ruled out on correctness:
  on git 2.53 its header gives the *unfiltered* size while the body is filtered, so the
  stream cannot be split.
  - Instead it is `hash-object -w` + `update-index --index-info` + `checkout-index
    --prefix`: 3 git runs in all.
  - The alternative v1 shipped, one `cat-file --filters` per file, measured 0.6 ms per
    file here. That is 6 s for 10 000 rewritten files, against **0.5 s** for the whole
    batched check (measured below). Per-file spawns cost tens of ms each on Windows, which
    is where `* text eol=crlf` rewrites every file.
- **Binary hunks.** Two alternatives were weighed against the chosen fix, which is 1 line
  in `_apply` (`objects=empty`) plus the `objects` keyword in `_git_out` (≈ 6 lines), and
  leaves git's own check against the id in force.
  - **Refuse every binary hunk.** No code to speak of, but every legitimate patch that
    adds an image or a fixture would fail closed. Ruled out as a functional regression.
  - **Hash each binary postimage after `git apply` against its `index` line.** That means
    parsing `patch.diff` headers for binary hunks, including renames, copies and mode
    lines: ≈ 25 lines of a second patch parser beside git's. It re-implements what git
    already checks when the object is absent. Ruled out.
- **Put-back placement.**
  - **Add a third `try/except` around the shim setup.** That is iteration 1's shape plus
    one handler. It still leaves every future step between the handlers uncovered, and a
    wrapper that fails before the prompt too. Ruled out: the carry-forward asks for *every*
    pre-launch failure.
  - **The chosen split.** One outer handler keyed on a single fact (`spawned`). The body
    moved into `_do_build_launch` with no line changed, and iteration 1's two inner
    put-back calls are removed. Net diff in `leaves.py`: +127/−13 against base.
- **Setting `spawned` at the actual `Popen`, not at the prompt.** That would put the lane
  back after a builder whose command could not start. It means a keyword through
  `_invoke_leaf_resilient` into `_invoke` (≈ 6 lines). It also means every test fake of
  `_invoke` reached from Do would have to accept the keyword: there are 34 references to
  patching `"_invoke"` under `template/tests/`. Not done.
  - The cost of not doing it: the lane stays detached at the base, the held branch is
    unmoved, and the next Do resets it anyway. Stated in docs 04 (`:340-351`).
- **An allow-list for the lane's git dir**, removing every entry not known to be needed,
  instead of the in-progress deny-list. About 10 lines. But it would delete per-worktree
  files git needs (`locked` protects a worktree from prune; `config.worktree` is #1029's;
  `refs/` holds per-worktree refs) and whatever a later git adds. Ruled out; the deny-list
  residual is stated in docs 04 (`:565-568`).
- **Kept from iteration 1** (its notes give the costs): plumbing instead of `reset --hard`
  after detaching. A porcelain reset reads `ORIG_HEAD` and the sparse patterns. On 2.53 a
  commit-less `reset --hard` writes *through* a symbolic `ORIG_HEAD`, and the ORIG_HEAD
  cell's sweep and put-back legs are red on base for exactly that. Also kept: stale paths
  from the tree, not the index (human ruling).

## Costs (stated in docs 04 `:532-547`)

- **Every reset rewrites every file**, so mtimes change and make/cargo rebuild everything
  at the next Do.
  - Iteration 1 measured a 486-file clone of this repository: 2.9 ms (`reset --hard` +
    `clean`) against 36 ms.
  - Here, a 10 000-small-file tree: `_reset` takes 0.13–0.15 s.
- **Every tree read hashes the whole tree.** The gate read, `pdca try`, an overflow tree,
  the host-CI tree, Do's `ensure`, a put-back and the sweep each pay it. Measured with
  `.pdca-scratch/cost.py` on git 2.53, Linux, 10 000 files of ~400 bytes in 50 directories:
  - `_not_base` takes **0.05 s** with no filter;
  - and **0.50 s** with `* text eol=crlf`, where every file is rewritten and goes through
    the batched re-checkout;
  - 2 000 files: 0.01 s and 0.10 s;
  - a re-checkout needs room for one temporary copy of the rewritten files.

## Red → green evidence (the project's C4 runner)

`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh`, run from the instance root.
It runs `(cd template && PYTHONPATH=src .venv/bin/python3 -m unittest
tests.test_gate_input_integrity)` and reverts the production hunks with `git apply -R
--exclude=tests/* --exclude=template/tests/*`.

- **Green leg:** `Ran 25 tests … OK`.
- **Red leg:** `Ran 25 tests … FAILED (failures=65)`, **0 errors**. No test failed to
  load: new symbols are reached through `getattr` / `_new`.
- The runner printed `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

Red on base, by cell (subtests):

- **Refs.**
  - Planted HEAD × 3 victims, for the gate read, next-Do `ensure` and put-back legs: 9.
  - The HEAD-attached put-back cell × 3: 3.
  - The HEAD-unreadable put-back cell: 1.
  - Planted `ORIG_HEAD`, every leg: 5. That includes **the sweep**, whose commit-less
    `reset --hard` writes through the symref and moves `main`. That is a ref exposure the
    brief's Defect did not record.
  - **Rebase/bisect/sequencer**, all 4 legs: 4.
  - Detached during the build, both a reused held lane and the default-branch fallback: 2.
- **Refused launch.** 5 injected failures, the interrupt, the launch-check refusal, and
  `HEAD.lock` (detach fails): 8.
- **Objects.**
  - plain / `eol=lf` / `ident` × gate read, `pdca try`, host-CI tree: 9;
  - the overflow swap: 1;
  - the sweep naming the swap: 1;
  - **the binary hunk** × 4 reads: 4.
- **Lane state.**
  - skip-worktree + `rm`, narrowed sparse, index link, `MERGE_AUTOSTASH`: 4.
  - `logs/HEAD` symlink and hard link × 4 resets: 8.
  - Redirect to a builder-made repository, `.git` × gate read, `pdca try`, `ensure`, and
    `commondir` × gate read: 4.
- **Stale files.** `ensure` with a poisoned index, and the put-back onto B2: 2.

Green on base (guards), as the brief expects:

- **The stale-file `ensure` cell with an unpoisoned index** is green on `main`, because
  `reset --hard` removed `gen.out` itself. It guards this change's own move away from
  `reset --hard`. Its poisoned-index twin and the put-back cell are red on base.
- **The planted-HEAD sweep legs** are guards, green on base: a commit-less reset moves no
  ref through HEAD.
- **`WhatGitCheckedOutRightStillGates`**: a CRLF file under `text=auto` and an untouched
  `ident` file, through every read. Green both ways.
- **The redirect cell's legs where base runs no git there**: `commondir` × `ensure` /
  `pdca try` / sweep / put-back, `.git` × sweep / put-back.

## Mutation checks — each carry-forward fix is bound by its own cell

`.pdca-scratch/mutate.sh` makes a fresh `git archive 23aab39 template` export, lays this
iteration's production files and test over it, applies one targeted change, and runs the
test module.

| Mutation | Result |
|---|---|
| `_apply` reads the shared store again | 4 FAIL: the binary hunk × 4 reads |
| Iteration 1's `_LANE_STATE` (no rebase/bisect/sequencer) | 4 FAIL: the rebase cell × 4 legs |
| `sweep_lane` skips `_not_base` | 1 FAIL: `test_the_sweep_names_a_swap_it_checked_out` |
| **Iteration 1's `leaves.py`** (its hunks applied to base `leaves.py`) | 3 FAIL: PATH shim, wrapper before spawn, launch-check put-back |
| `reattach` without `was` | 1 FAIL: the launch-check put-back |
| A filtered match taken unchecked (v7 P2) | 6 FAIL: `eol=lf` and `ident` × 3 reads |
| Stale paths from the index (not the tree) | 2 FAIL: poisoned `ensure`, put-back onto B2 |

With the fix every one of these is green.

## Refuting my own test

- **(a) Genuine red?** Yes.
  - The C4 runner reverts the production hunks in the worktree itself and gets 65 FAIL /
    0 ERROR. The full patch gives 25/25 OK.
  - All 7 mutations go red on exactly the cells that bind them.
  - Iteration 1's `leaves.py` goes red on T5's own case (the PATH shim, codex family).
- **(b) Production path?** Yes.
  - Do is driven by `driver.advance` from PLANNED, and only
    `leaves._invoke_leaf_resilient` is faked (test `:176-188`). The fake asks for attempt
    1's prompt, as the real wrapper does right before spawning (`:102-121`).
  - Every read is the real function: the gate read is `worktree.for_gate`, `pdca try` is
    `worktree.stage`, the host-CI tree is `worktree.for_publish`, the sweep is
    `sweep.sweep(mode="clean")`, and the put-back is Do's own path or `worktree.reattach`.
  - The failure injections replace one production step each with a raise: `_new_output_dir`,
    `rubric.for_builder`, `guard.shim_env`, `_take_hold`, `_git_links`, and the wrapper
    itself. `ensure` is wrapped (`wraps=`), never replaced.
  - No git call is mocked, and the repositories are real: a bare origin, a clone, and
    lanes the driver adds.
- **(c) Fixture includes the fault?** Yes. Each fault is planted for real, in the real
  shared store or lane git dir:
  - a zlib-rewritten loose object under a base id, or under the binary hunk's postimage
    id;
  - `symbolic-ref HEAD`;
  - `ORIG_HEAD` = `ref: refs/heads/main`;
  - a `rebase-merge/` that `git rebase --abort` acts on;
  - skip-worktree + `rm`, sparse patterns;
  - `index` and `logs/HEAD` links, symbolic and hard;
  - `MERGE_AUTOSTASH`;
  - a builder-made repository with a marker-writing smudge filter;
  - `HEAD.lock`;
  - a real `OSError` or `KeyboardInterrupt` at the injected step;
  - a real foreign owner stamp with `cfg.overflow = 1`.

  The refused-launch fixture has the lane on its own branch, whose tree lacks a base file
  that its `.gitignore` ignores (T5's item).

Not covered by a cell: a FIFO at the lane's `HEAD`. On base the git it blocks would hang
the red leg rather than fail it. It is checked by `.pdca-scratch/fifo_unborn.py`
instead:

- `_lane_git_dir` returns None, `attached` None, `_reset` False, and `sweep_lane` gives
  `(False, "… HEAD is no regular file, so no git was run there")`, in 2 ms.
- An unborn HEAD: `sweep_lane` gives `(False, "its HEAD names no commit git can read")`
  and the lane is left as it is. The next `_reset` makes it the base, detached, and creates
  no branch.

## Full suite (T3, `engine/scripts/run-suite.sh`)

Run from the instance root with `PDCA_WORKTREE` set, on the final patch. Both suites fail
on one test only, which is the same pre-existing one, red on base (item 5 above).

- **Driver suite** (`template/tests`): `Ran 3430 tests … FAILED (failures=1, skipped=2)`.
  The failure is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets
  (family='claude', interactive=True)`. The new module's 25 tests run and pass in it
  (3430 = iteration 1's 3425 + 5 new methods).
- **Root suite**: `Ran 52 tests … FAILED (failures=1)`. The failure is
  `test_render_and_run.test_render_then_slice`. Its rendered project's own suite gives
  `Ran 3430 tests … FAILED (failures=1, skipped=10)`, and the one failure is the same
  publisher subtest. All 5 `test_update_compat` tests pass, including
  `test_merge_leaves_no_conflict_markers`, which matters for the `pdca.toml.jinja` comment
  edit.
- **My first T3 run had an extra `ERROR: setUpClass (test_update_compat.UpdateCompat)`.
  That was my own scratch, not the patch.** The root tests copy the whole working tree,
  and `.pdca-scratch/` held scratch git repositories. Committed in the copy, they became
  gitlinks with no `.gitmodules`, and copier's `git submodule update` failed (`No url found
  for submodule path '.pdca-scratch/cost-…/src'`).
  - For the rerun above, the scratch dir was renamed to `__pycache__`, a name both copies
    skip, then renamed back. Nothing was deleted.
  - The gates never see it: the gate read reconstructs the lane with `clean -ffdxq`, which
    removes the untracked `.pdca-scratch/` (and with it the scripts named in these notes).

Docs (T2, `engine/scripts/run-docs-check.sh`): `lint_docs: OK`; `render_site: wrote 72
page(s)`, `link audit OK`.

Commit-readiness:
- The target's hooks are in `.pre-commit-config.yaml`: the machine-local-file guard and
  gitleaks, both on the diff and on the staged blobs. It has no formatter or linter.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` gives "no leaks found" on
  `patch.diff`, and on each of the 7 files whole.
- No machine-local file is touched.
- `py_compile` is clean on `leaves.py`, `sweep.py` and `worktree.py`, and the test runs.

## Residuals (stated in docs 04 "What it still does not cover", `:548-573`)

- Publish's `checkout -B` in the primary checkout, the publisher's copy and the operator's
  own git read the shared objects unchecked. This is the driver's git outside lanes, which
  is out of scope (#1029's residual).
- An `objects/` subdirectory replaced with a link: writes go through it (`find
  .git/objects -type l`).
- Reftable repositories: `ORIG_HEAD` and `HEAD`'s log live in `reftable/`, which no reset
  clears.
- `info/sparse-checkout` is left in place, unread by the driver.
- The in-progress deny-list is git 2.53's. A builder's per-worktree refs (`refs/bisect/`,
  `refs/worktree/`, `refs/rewritten/`) stay, but they move no branch.
- Do's `ensure` (`clean -ffdq`, as before) keeps an ignored file the builder force-added
  but never committed. The gate read and `pdca try` clean `-x`.
- The sweep leaves an unborn-HEAD lane as it is and names it.
- A builder whose command could not be started counts as spawned, so no put-back happens
  (above).
- `_lane_head_kept` runs only when `_git_redirects` found nothing. Otherwise copy-in is
  refused anyway, and every later driver reset detaches first.
- Another lane's builder can plant state between this lane's checks and its git, as #1029
  notes.
- Submodule content (`160000`) is not hashed. Gitlink patches are refused by #296.

The 9 items in `deferred-findings.json` were held for the human at handover. They are not
build work and are not addressed here.

No `NEEDS-HUMAN external dependency`: git 2.53 and Python 3 are all the test needs.
