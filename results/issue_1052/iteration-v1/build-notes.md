# Build notes — #1052 builder-gate-input-integrity

**Base built on:** the lane worktree `$PDCA_WORKTREE` at `23aab39`, which is `main` @ `0304352`
plus #920's accepted `patch.diff`. `$PDCA_VERIFY_BASE` was unset. Every `path:line` below is
on that base (`base:`) or in the patched file (`new:`). Base line numbers in `worktree.py` and
`sweep.py` match the brief's (#920 does not touch them). The `leaves.py` lines are shifted by
#920, so each one is located by its symbol name, as the brief asks.

## What the change does, site by site

### `template/src/pdca_harness/worktree.py`

- **`_git` → `_git_out`** (base `:90`; new `:102`, `:117`). `_git` keeps its contract (the
  exit code) and goes through `_git_out`, which also returns stdout bytes, takes stdin, and,
  with `objects=`, sets `GIT_OBJECT_DIRECTORY` to a private directory with
  `GIT_ALTERNATE_OBJECT_DIRECTORIES` removed. Every lane git still carries `_NO_HOOKS` and
  `--work-tree` (#1029).
- **`_commit_id`** (new `:132`). The base is resolved once, in the **primary**, to a full
  40/64-hex id. The reset, the check and the detach then all use one commit, never a ref
  name that could be re-read through lane state.
- **`_small_file` / `_lane_git_dir`** (new `:144`, `:163`). These implement "the driver runs
  no git in a redirected lane". The lane's `.git`, then its git dir's `commondir` and
  `gitdir`, are read **in Python** (`O_NOFOLLOW`, regular file only, ≤ 4 KiB). They must
  lead `<primary>.pdca-wt[-lN]` → `<common>/worktrees/<x>` → `<common>` and back to
  `<lane>/.git`, where `<common>` comes from the *primary*'s `rev-parse --git-common-dir`.
  Only then is git asked in the lane, and it must find the same git dir and common dir.
  v7's `_lane_git_dir` asked git first, so one git did run in a redirected lane. This
  reads first (≈ 40 lines more).
- **`_clear_head_log` / `detach_at`** (new `:206`, `:228`, reused from v7).
  `update-ref --no-deref HEAD <base>` writes HEAD itself, whatever it names. A link or FIFO
  at `logs` / `logs/HEAD` is unlinked first, so git appends through no link.
- **`_FULL`** (new `:242`). `-c core.sparseCheckout=false` on every driver `worktree add`.
- **`_LANE_STATE`** (new `:251`). `ORIG_HEAD`, `MERGE_AUTOSTASH`, `AUTO_MERGE`, `MERGE_*`,
  `CHERRY_PICK_HEAD`, `REVERT_HEAD`, `SQUASH_MSG`, all removed by every checkout.
- **`_tree_paths` / `_head_paths` / `_remove_gone`** (new `:255`, `:262`, `:272`). This is
  the v7 §6 stale-file fix: the human ruled "list the previous HEAD's tree via ls-tree, not
  the untrusted index".
  - `_head_paths` runs `ls-tree -r -z --full-tree --name-only` on the commit HEAD names
    *before* the reset moves HEAD.
  - `_remove_gone` unlinks each path of `had − now`, ignored or not, with these guards:
    - no component may be `..`, `.`, empty or `.git` (any case);
    - every directory on the way must `lstat` as a real directory, so nothing is removed
      through a link;
    - a directory at the leaf is left alone;
    - a path whose case-folded name is in `now` and that is the *same file* (`samestat`) is
      kept. This covers a case-only rename on a case-insensitive file system, where
      unlinking the old name would delete the file just checked out.
- **`_checkout`** (new `:308`). This replaces `reset --hard`, in order:
  1. `_lane_git_dir`;
  2. resolve `rev` to a commit *before* touching anything, so a `rev` that names no commit
     changes nothing (the sweep's `HEAD` under an unborn/garbled HEAD);
  3. unlink `index` and `_LANE_STATE`;
  4. `read-tree --reset -u --no-sparse-checkout <oid>`;
  5. `_remove_gone`.
- **`_reset`** (new `:337`). `_lane_git_dir`, then `had = _head_paths`, then `detach_at`,
  then `_checkout(base, had)`, then `clean <flags>`.
- **Base proof: `_hashes` / `_not_as_checked_out` / `_not_base`** (new `:389`, `:401`,
  `:434`).
  - The commit is hashed against its id.
  - The tree id is rebuilt from `ls-files --stage -t`.
  - Every file is hashed with `hash-object --no-filters --stdin-paths` (one subprocess for
    the whole tree).
  - Symlinks are hashed by target.
  - A skip-worktree entry or an unmerged entry is a mismatch.
  - **The v7 P2 fix is `_not_as_checked_out`.** A file whose raw bytes do not hash to its
    id is accepted only when both of these hold:
    1. `hash-object -w --stdin-paths` into a **private** `TemporaryDirectory` object dir
       (no alternates, never the shared store) gives the id;
    2. `cat-file --filters --path=<p> <id>`, reading that private dir alone, reproduces
       the on-disk bytes exactly.

    v7 accepted step 1 alone, which is how the CRLF `gate.sh` under `eol=lf` and the
    `ident` payload got through.
  - The refusal names the path: `'<path>' as checked out is not what its id in <base12>
    checks out as …`.
- **`rebuild_for_gate`** (base `:245`; new `:637`).
  - The docstring "Supersedes" item: the reset alone is not the base, so the tree is
    proven (new `:652-660`).
  - Creation uses `_FULL --detach` (new `:684`).
  - The base is read once with `_commit_id`, then `_reset(wt, base, "-ffdxq")` (new
    `:695-703`), replacing base `:290`.
  - Then `_not_base`. A mismatch raises `WorktreeError` naming the path, with `git fsck`
    advice (new `:704-712`).
- **`stage`** (base `:323`; new `:741`). The same reset and proof (new `:770`, `:780-790`),
  replacing base `:360`. It stays best-effort: a `worktree:` line naming the path, and
  `None`.
- **`ensure`** (base `:375`; new `:802`).
  - The base is read once (new `:837`).
  - Reuse uses `_reset(wt, base, "-ffdq")` (new `:846`), replacing base `:410`.
  - Creation uses `_FULL worktree add --force --detach <sha>` (new `:856`), replacing base
    `:417`. That closes the default-branch fallback (base `:123`), under which `worktree
    add … main` attached the lane to `main`.
  - Then `_not_base`. A mismatch prints a `worktree:` line naming the path and returns
    `None`, which Do refuses as an isolation failure (new `:861-867`).
- **`attached` / `head` / `reattach`** (new `:878`, `:890`, `:896`). `reattach` is the
  put-back:
  1. `had = _head_paths` (the base tree it was reset to);
  2. `symbolic-ref HEAD <held>`;
  3. `_checkout(tip, had)`;
  4. `clean -ffdq`;
  5. `_not_base(tip)`.

  So a file the base holds and the held branch lacks and ignores is removed (v7 §6 T5).
  This follows the v6 ruling: "after reattach … files and index match the held branch".
  It uses plumbing instead of the literal `git reset --hard`, because a porcelain reset
  reads `ORIG_HEAD` (and on 2.53 a commit-less `reset --hard` writes `ORIG_HEAD` *through*
  a symbolic `ORIG_HEAD`, moving `main`, verified at the ORIG_HEAD cell's put-back leg).
- **`_overflow_create`** (base `:535`; new `:1019`). `_commit_id`, then `_FULL --detach`
  add of the sha, then `_not_base`. A mismatch prints a decline naming the path and removes
  the tree; `for_gate` then falls through to the in-lane read, which raises (new
  `:1031-1038`).
- **`for_publish`** (base `:566`; new `:1060`). `_FULL` add, then `_not_base`, which raises
  naming the path (new `:1085-1097`).
- **`for_gate`** (base `:619`; new `:1121`) is unchanged; it reaches the above.

### `template/src/pdca_harness/sweep.py`

- The lane clean (base `:367-368`, `clean -ffdxq` then `reset --hard`) becomes
  `worktree._checkout(lane_wt, "HEAD")` then `clean -ffdxq` (new `:374-375`). The
  docstrings and comments are updated (new `:19-20`, `:52`, `:335`, `:368-373`). The sweep
  now reads no index, sparse patterns or `ORIG_HEAD`, and runs no git in a redirected lane.

### `template/src/pdca_harness/leaves.py` (`_do_build_command` base `:4500`, new `:4560`)

- **`held`** (new `:4584-4585`). The branch a reused lane holds is read *before* `ensure`.
- **The `try … except BaseException: _put_back_branch(…); raise`** around `ensure`,
  `profile`, `_builder_edit_root` and `_new_output_dir` (new `:4586-4604`, around base
  `:4525-4536`). The pre-launch `except` (new `:4694`) also calls `_put_back_branch`. Any
  refused or failed launch therefore puts a reused lane back on its branch, whole.
- **Launch check** (new `:4662-4670`). `launched = head(wt)` only if `attached(wt) == ""`.
  Otherwise Do raises `_refuse(...)` before launch (call count 0).
- **`_after_builder`** (base `:4488`; new `:4488`) takes `lane=(wt, launched)` and, when
  `_git_redirects` (base/new `:4345`) found nothing, calls **`_lane_head_kept`** (new
  `:4505`).
  - A HEAD that names a branch, or that git cannot read, is put back with `detach_at(wt,
    launched)`. Failing that, the raw `_put_back(<lane gitdir>/HEAD, launched)` is used.
  - One `leaves:` line explains what was found. The path is returned, so copy-in is
    refused through the same `refuse_with` path as `_git_redirects` findings (new `:4777`
    `why` text), giving one `Do refused:` line naming the lane's `HEAD`.
- **`_put_back_branch`** (new `:4541`). `attached == held` or `reattach`. Otherwise it
  prints one guidance line. It never raises.

### Docs

- `docs/04-do.md` §Isolated in a worktree:
  - The isolation-failure bullet now covers "not the base's tree".
  - A new refused-before-launch bullet covers "a lane not detached at the base", plus the
    put-back paragraph.
  - The #1029 hooks paragraph drops the `reset --hard` wording.
  - A new paragraph, "Nothing a builder can write in its lane drives the driver's git
    (#1052)", has five rules, **what it costs** (both v7 costs, plus "Do's ensure now
    hashes the base") and **what it still does not cover**.
  - The "What this does not cover" smudge line is reworded ("when a lane's reset checks
    files out").
- `docs/04-do.md` line references (new):
  - the isolation-failure bullet: `:331-335`;
  - the "not detached" bullet: `:336-338`;
  - the put-back paragraph: `:340-346`;
  - the hooks paragraph: `:432-447`;
  - the new paragraph: `:448`;
  - "What it costs": `:509`;
  - "What it still does not cover": `:522`;
  - the smudge line: `:557`.
- `docs/07-crosscutting.md`: the lanes paragraph (new `:608-611`) gains the lane-trust
  sentence. The `sweep_worktrees = "clean"` description (new `:1266-1276`) now says the
  sweep checks out `HEAD` by plumbing, moves no ref, reads no lane state, and leaves a
  redirected or HEAD-less lane as it is.

## What I tried and ruled out (with costs)

- **Batch `cat-file --batch --filters`** for the re-checkout, instead of one `cat-file
  --filters` per file. Ruled out on **correctness**, not cost: on git 2.53 the batch header
  reports the *unfiltered* size while the body is the filtered content, so the stream cannot
  be split reliably. The price is **one extra `git` process per file whose raw bytes do not
  hash to its id**. In a usual repository that is zero to a handful (`ident` files, an LFS
  pointer). In a repository whose every text file is rewritten at checkout (`* text
  eol=crlf` on Linux) it is one per text file per tree read. Measured here
  (`_not_as_checked_out` on 100 files of this repository, private-dir `hash-object -w` plus
  100 `cat-file --filters`): 0.085 s, ≈ 0.9 ms per file, so ≈ 1 s per 1 000 such files.
- **Keeping `reset --hard`** after detaching HEAD and deleting the index. Ruled out: a
  porcelain reset still reads `info/sparse-checkout` and `ORIG_HEAD`. On 2.53 a commit-less
  `reset --hard` writes `ORIG_HEAD` through a symbolic `ORIG_HEAD` (the ORIG_HEAD cell's
  put-back leg is red on base for exactly this). The plumbing swap is a 1-line change per
  call site plus `_checkout` (~25 lines).
- **Deciding stale paths from the index (v7)** was ruled out by the human (v7 §9). Mutation
  check: making `_head_paths` read `ls-files -z` (the index) turns
  `test_dos_ensure_onto_b2_removes_it (poisoned_index=True)` and
  `test_a_put_back_onto_b2_removes_it` red. The cells bind the ruling.
- **v7's filtered match alone** (no re-checkout). Mutation check: replacing the re-checkout
  comparison in `_not_as_checked_out` with `continue` turns all 6 `eol=lf` / `ident` read
  cells red. The cells bind the P2 fix.
- **Making `objects/` read-only to the builder** was ruled out by the human (remedy (b)).
  The read proves its tree instead.
- **Deciding stale paths from `HEAD tree ∪ index`.** This would also remove a force-added,
  never-committed ignored file. Not done: reading a builder-written index (a FIFO at
  `index` blocks git) would need its own `lstat` guard (≈ 10 lines), and the ruling says
  tree, not index. The case is left as a documented residual (below). The gate read and
  `pdca try` clean `-x`, so such a file never reaches a gate.

## Costs (the brief asks they be stated in docs 04, and they are)

- **Every reset rewrites every file.** With no index, `read-tree --reset -u` writes each
  file anew and mtimes change, so make/cargo rebuild everything at the next Do. Measured
  on a scratch clone of this repository (486 files, 9.4 MB), with an unchanged lane and
  the best of 5 runs:
  - `reset --hard` + `clean -ffdq` takes 2.9 ms;
  - the new `_reset` takes 36 ms;
  - `README.md`'s mtime is kept by `reset --hard` and rewritten by `_reset`.

  The cost grows with the tree's bytes: every file is written once per reset.
- **Every tree read hashes the whole base**: the gate read, `pdca try`, overflow, host-CI
  and, new, **Do's `ensure`**. Measured on the same lane: `_not_base` takes 15 ms (one
  `cat-file`, one `ls-files`, one `hash-object --stdin-paths` over 486 files). It grows
  with the tree's bytes too, plus ≈ 0.9 ms per file a filter rewrites at checkout (above).

## Red → green evidence

Runner: `cd template && PYTHONPATH=src python3 -m unittest tests.test_gate_input_integrity`
(the project's runner as `run-verify.sh` invokes it), under `timeout`.

- **With the fix:** `Ran 20 tests … OK`.
- **Production reverted** (base `template/` exported with `git archive HEAD template`,
  with the new test copied in): `Ran 20 tests … FAILED (failures=44)`, **0 errors**. Every
  cell fails on an `AssertionError`, because new symbols are reached with `getattr` /
  `_new`. The red cells on base:
  - **Refs.**
    - Planted HEAD, × 3 victims (`main`, `pdca/lane-b`, a new name): the gate-read,
      next-Do `ensure` and put-back legs are red; the **sweep leg is green on base (the
      guard)**, as the brief predicts.
    - Planted `ORIG_HEAD`: every leg is red: gate read, ensure, put-back, the user's own
      `git reset --hard` in a `pdca try` tree, *and the sweep*. The sweep's commit-less
      `reset --hard` writes `ORIG_HEAD` through the planted symref and moves `main`, so the
      sweep has a ref exposure the brief's Defect did not record.
    - The HEAD-attached and HEAD-unreadable put-back cells are red.
    - Both detached-during-build cells (a reused held lane, and the default-branch
      fallback `org/repo`) are red.
  - **Refused launch:** both injected failures (output dir, rubric) are red, and so is the
    HEAD.lock detach-fails cell.
  - **Objects:** plain, `eol=lf` and `ident` are red × {gate read, `pdca try`, host-CI
    tree}, and the overflow cell is red.
  - **Lane state:** skip-worktree + rm, narrowed sparse, index link, `logs/HEAD` link and
    `MERGE_AUTOSTASH` are red. `.git` redirect is red × {gate read, `pdca try`, ensure};
    `commondir` redirect is red on the gate read.
  - **Stale:** ensure with a poisoned index is red, and so is the put-back onto B2.
- **Green on base:**
  - **The stale-file ensure cell with an unpoisoned index** is green on base, because
    `reset --hard` removed `gen.out` itself. As the brief says, it guards this change's
    own move away from `reset --hard`; its poisoned-index twin is red on base.
  - **The planted-HEAD sweep legs** are guards, green on base.
  - **`WhatGitCheckedOutRightStillGates`** (CRLF under `text=auto`, an untouched `ident`
    file) is a guard: green both ways, across every read.

## Refuting my own test

- **(a) Genuine red?** Yes. Reverting `template/src` (the exported base tree, new test
  copied in) gives 44 FAIL / 0 ERROR across 20 tests. With the fix, 20/20 OK. Two targeted
  mutations of the fix also go red: the v7-style filtered match gives 6 FAIL, and the
  index-based stale list gives 2 FAIL.
- **(b) Production path?** Yes. Do is driven by `driver.advance` from PLANNED with only
  `leaves._invoke_leaf_resilient` faked (`test_gate_input_integrity.py:168-180`). The gate
  read is the real `worktree.for_gate`; `pdca try` is `worktree.stage`; the host-CI tree is
  `worktree.for_publish`; the sweep is `sweep.sweep(mode="clean")`; the put-back is
  `worktree.reattach` and Do's own refused-launch path. No git call is mocked. The
  repositories are real (`git init --bare` origin, a clone, real lanes added by the driver).
- **(c) Fixture includes the fault?** Yes. Each fault is planted for real, in the real
  shared store or lane git dir, from inside the fake builder's `act` or right after the Do:
  - a loose object is rewritten with zlib under the base id (`_swap`, `:502`), and the
    true bytes come from `cat-file --filters` before the swap;
  - `symbolic-ref HEAD` is run in the lane;
  - `ORIG_HEAD` is written as `ref: refs/heads/main`;
  - `update-index --skip-worktree` plus `rm`;
  - `sparse-checkout set --no-cone`;
  - an `index` symlink to the primary's index, and a `logs/HEAD` symlink;
  - a `MERGE_AUTOSTASH` naming a stash-shaped commit;
  - a builder-made repository with a `filter.*.smudge` that writes a marker, with the
    lane's `.git` / `commondir` pointed at it;
  - a `HEAD.lock` to make the detach fail;
  - a real `OSError` from `_new_output_dir` / `rubric.for_builder`.

  The overflow cell carries a real foreign owner stamp with `cfg.overflow = 1`.

## Full suite

Both suites were run as `engine/scripts/run-suite.sh` runs them, with the instance's
`.venv` python.

- **Driver suite** (`(cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests)`): `Ran 3425 tests … FAILED (failures=1, skipped=2)`.
- **Root suite** (`python3 -m unittest discover -s tests` at the target root): `Ran 52
  tests … FAILED (failures=1)`. The one failure is `test_render_and_run.test_render_then_slice`,
  whose rendered project's own suite (`Ran 3425 tests`, the new test included) fails on
  the same single test as below and nothing else.

The new test also passes inside the copier-rendered project, which is how CI
(`render-check.yml`) runs `template/tests`.

The one driver-suite failure is
`test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets
(family='claude', interactive=True)`. It is **red on base too**: run against the exported
base tree it gives 62 tests, 1 failure, the same one. It is T3's pre-existing publisher
PATH red, out of scope per the brief.

Docs: `docs/publishing/tools/lint_docs.py` gives `OK`; `render_site.py --check` gives 72
pages and `link audit OK`.

Commit-readiness:
- The target's hooks are the machine-local-file guard and gitleaks
  (`.pre-commit-config.yaml`). There is no Python formatter or linter hook.
- `gitleaks stdin --redact --ignore-gitleaks-allow` over the diff plus the new test gives
  "no leaks found". The only identity in the test is `t@example.com`.
- No forbidden file is touched.
- `python3 -m py_compile` passes on all four Python files.

`patch.diff` is against `23aab39` (main + #920). That base matters: #920 also edits
`docs/04-do.md` and the Do launch block in `leaves.py`. A `git archive HEAD` export with
the patch applied in a standalone repo is byte-identical to the worktree for all 6 files.

## Residuals / out of scope (stated in docs 04 "What it still does not cover")

- Publish's `checkout -B` in the primary checkout, the publisher's copy and the operator's
  own git read the shared objects unchecked (out of scope: the driver's raw git outside
  lanes, #1029's residual).
- An `objects/` sub-directory replaced with a link: writes go through it (docs give
  `find .git/objects -type l`).
- Reftable repositories: `ORIG_HEAD` and `HEAD`'s log live in `reftable/`, which no reset
  clears.
- `info/sparse-checkout` is left in place (the driver never reads it; the operator's git
  in a `pdca try` tree would).
- **Behaviour change:** Do's `ensure` (`clean -ffdq`, no `-x`, as before) no longer removes
  an ignored file the builder force-added to the *index* but never committed. `reset
  --hard` removed it because it was in the index, and the index is now discarded unread.
  The gate read and `pdca try` (`-ffdxq`) still remove it, so it never gates.
- `_lane_head_kept` runs only when `_git_redirects` found nothing. With a redirect found,
  copy-in is refused anyway and the HEAD is not put back; every later driver reset detaches
  first, so no ref moves.
- Another lane's builder can still plant state between this lane's checks and its git, as
  #1029 already notes for the metadata.
- Submodule content (`160000`) is not hashed. Gitlink patches are already refused by #296.

No `NEEDS-HUMAN external dependency` — git 2.53 and Python 3 are all the test needs.
