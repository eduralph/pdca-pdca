# Build notes — issue 1089 / lane-git-restore-through-aliased-ancestor

Target: `eduralph/pdca-harness @ main`, base `7bd3061` (worktree `pdca-harness.pdca-wt-l0`,
HEAD `7bd30619f418…`). Line numbers below are on the patched tree unless marked "main".
Patch: `template/src/pdca_harness/leaves.py` (+131/−16), `template/tests/test_builder_sandbox.py`
(+183), `docs/04-do.md` (+14).

## What the change does

The invariant from the brief: once the builder has stopped, the driver writes, renames,
deletes or runs git through no path whose directory chain differs from the one recorded at
launch. "Differs" means a different `lstat` identity, not "is a symlink".

1. **Identity of a chain.** `_steps` (`leaves.py:4178`) lists every step of the way to a path
   as spelled. `_chain` (`leaves.py:4184`) reads, for each step, `(st_dev, st_ino,
   S_IFMT(st_mode), readlink-text-if-link)` by `lstat`, so the steps above are followed and the
   step itself is not, exactly as the kernel resolves the path. It then adds a final `stat` of
   the path, which pins where a link at the last step leads. A step that cannot be read gives
   `None` and stops the walk. The function never raises.
   - I did **not** reuse `_lstat_id` (main `:4158`) as is, although the brief's Citations
     suggest it. Its `st_size` / `st_mtime_ns` change on a directory every time a file is
     made in it. The lane changes whenever the builder writes, so every Do would fail closed.
     I use its identity part (dev, inode) plus the file type, and add the link text. With the
     text included, a link deleted and re-made elsewhere cannot pass by inode reuse.
2. **Recorded at launch.** `_GitLinks` gains a sixth field `chains`, LAST, defaulting to None
   (`leaves.py:4551`). `_scan_git` fills it at its return (`leaves.py:4623-4624`) for the
   target checkout, the common dir, `lane_wt` and the lane's git dir. It only records: it
   never refuses on it. So `_git_hold_before_do` (`:4627`), which shares `_scan_git` and
   discards its return, behaves as today. Its docstring says so (`:4572-4576`). Recording at
   the return means the chain is read after every check `_scan_git` makes, from the same
   `_git_links` call (`:4642`) as the rest of the launch record.
3. **Compared after.**
   - `_moved` (`:4650`) returns the first step whose identity differs from launch, or that
     could not be read either time. It returns the path itself when only its final `stat`
     differs.
   - `_aliased` (`:4663`) collects those steps for every recorded anchor. With
     `chains is None` it returns `[links.common]`, failing closed. It never raises; on an
     exception it names every anchor.
4. **`_git_redirects`** (`:4740`):
   - The aliased steps are added to `changed` (`:4791-4792`), so copy-in is refused, and named
     on one stderr line built from the new `_GIT_ALIASED` text (`:4010`, printed at `:4837`).
   - `through(f)` (`:4794`) is "some aliased step is a proper ancestor of `f`". The chain of
     directories is what matters, so a link at the last step is still handled as today.
   - `fix()` returns without writing when `through(f)` (`:4799`). It is the only writer in
     this function.
   - The reads are gated too, so no misleading line names a path beyond an alias:
     - `common_ok` (`:4843`) skips the common dir's `commondir`, `config.worktree`, the
       `worktrees/` listing, `_git_symlinks` and the `worktrees` link removal (`:4849-4858`).
     - The lane's `.git` is skipped when the lane worktree is aliased (`:4846`).
     - A git dir in `worktrees/` is skipped when it, or (for this Do's own entry) the lane
       git dir as recorded, is reached through an alias (`:4866`).
     - The "lane git dir deleted" check is skipped beyond an alias (`:4891`).
   - The `_GitLinks` positional unpack (main `:4697`) became attribute access, as the brief
     asked.
   - `changed` is de-duplicated on return (`:4906`).
5. **`_lane_head_kept`** (`:6209`) returns the aliased steps before any `attached` / `head` /
   `detach_at` / `HEAD` put-back / `_settle_launch` (`:6235-6236`). So no git runs and nothing
   is written, and the launch record stays: the safe side for the next Do's `_held_branch`.
   It checks this itself, not only through `_after_builder`, so a standalone caller cannot
   fail open.
6. **`_after_builder`** (`:6185`) de-duplicates the combined list (`:6204`), since both
   callees name the same aliased step. Both callsites, between retries (`:6534`,
   `settle=False`) and at the end (`:6590`), go through it unchanged.
7. **`docs/04-do.md:470-482`** gets one paragraph under "After the builder stops" stating the
   rule. The doc lists every after-builder rule individually, so leaving this one out would
   make it stale. T2 docs lint and site render are clean (`run-docs-check.sh`).

### Which anchors, and why `worktrees/` is not one of them

The anchors are the target checkout (git runs there through `worktree._lane_git_paths`), the
common dir, the lane worktree and the lane's git dir. Together their chains cover every path
the after-builder check writes or runs git in. `<common>/worktrees` is covered as an ancestor
of the lane git dir whenever there is a lane.

I did not make `worktrees/` an anchor of its own. Git itself deletes `worktrees/` when its
last entry goes (`git worktree remove` / `prune`). With no lane (worktree off), a person
removing their last other worktree while the builder ran would then fail that Do closed. That
contradicts "what git itself does meanwhile in another worktree is neither undone nor refused"
(module docstring of `test_builder_sandbox.py`). Its dangerous state, a link, keeps today's
handling: it is not listed and is removed without being followed. A new real directory there
cannot redirect a write elsewhere.

The same reasoning keeps today's last-step handling for each git dir in `worktrees/` and for
the lane's `.git`. The brief's Cases say this handling "stands".

## Alternatives ruled out, with cost

- **Coarse: any alias → `_git_redirects` does nothing at all.** About 10 fewer lines than the
  per-path gating. Rejected because:
  - It drops put-backs that are safe. Example: another worktree's deleted `commondir` (put
    back today by `test_a_commondir_deleted_from_a_worktree_still_there_is_put_back`) is not
    caught by the next Do's hold, since `_commondir_ok(missing_ok=True)` passes it for a
    non-lane entry.
  - It would also stop the "link at the last step is removed" handling that the brief says
    stands. The per-path rule (`through`) is the invariant itself, so it keeps both.
- **Anchor every write to directory fds held from launch** (`dir_fd=` / `openat`), which
  would remove the cause instead of checking for it.
  - Write-path count on main: `_git_redirects` alone has 16 path-based fs calls (`_link_state`
    ×4, `os.path.lexists` ×2, `os.path.islink` ×2, `_worktree_entries`, `_same`, `_put_back`,
    `_lstat_id`, `_inert`, `_git_symlinks`, `_commondir_ok`, `_backlink`). Most of their
    helpers (`_walk`, `_is_link`, `_plantable`, `worktree._small_file`) are shared with the
    hold and the sandbox grants. `_lane_head_kept` has 10 more.
  - The decisive problem: **git runs by path** (`git -C <dir>`: `attached`, `head`,
    `detach_at`, `_lane_git_paths`). A subprocess cannot be handed a directory fd as its work
    tree portably: Linux has only `/proc/self/fd/N`, and macOS / Windows have nothing, while
    `os.supports_dir_fd` is empty on Windows. So the fd approach cannot cover the git calls
    the invariant names, and would still need this identity check for them.
  - It would also have to hold four fds across retries and close them on every exit path.
  - The brief's Invariant and Citations specify the identity rule, which this patch
    implements.
- **"Is it a symlink?" via `os.path.realpath(p) == p`.** Rejected by the brief (finding 7).
  It would fail every Do closed on a host whose recorded paths go through a link that was
  already there, and it misses case (f), a real directory with a new inode.

## Residuals (for a follow-up, not this patch)

- **A race with a process the builder left behind.** An unconfined builder can daemonize a
  child that swaps a directory after `_aliased` reads the chain and before a write. That is
  the same path-based time-of-check/time-of-use class as all of #1029's last-step checks
  (`_link_state` then `_put_back`). Closing it needs the fd approach above for the file
  writes and process-group containment for the git calls.
- **Inode reuse for a real directory.** If a directory is deleted and re-made at the same
  path and the filesystem reuses its inode number, `(dev, ino, type)` match, so it reads as
  "the same".
  - Writes then land in a real directory at the recorded path, never elsewhere. A *link*
    cannot pass this way, because its text and the next step's identity are compared.
  - Case (f) itself renames the old lane aside, so its inode stays in use and cannot be
    reused. Not asserted.
- **Unasserted Cases**, as the brief marks them:
  - an `lstat` error mid-chain: `_chain` gives `None`, `_moved` names the step, and `through`
    blocks everything beyond it, so no write follows;
  - the target or an ancestor aliased: the same walk as (e);
  - the lane renamed away with nothing in its place: `lstat` fails, the lane is named, and
    `_lane_head_kept` does not run, so the old "could NOT be put back" line no longer shows
    for it.

## The test — `template/tests/test_builder_sandbox.py`

A new class `TheAuditGoesThroughNoAlias` (`:984`) sits after `TheAuditAfterTheBuilder`.
Helpers: `_tree` (`:116`), `_put_back_under` with `PUT_BACK` (`:71`, `:135`), `_stand_in`
(`:986`, a `git init` repo with one commit under `self.tmp`), `_lane_to` (`:996`) and
`_git_after_the_swap` (`:1003`, which wraps `worktree._git_out`).

| Cell | Brief | Asserts |
|---|---|---|
| `test_a_lane_swapped_for_a_link_to_another_repository_is_not_written_through` (`:1022`) | (a)(b)(c) | Stand-in `.git` still a dir and byte-identical. `_copy_in_refused` (DoRefused, PLANNED, no `patch.diff`). No `fix()`-shaped line under the lane. No git ran at or under the lane after the swap. The refusal line names the lane. |
| `test_a_common_dir_swapped_for_a_link_is_not_written_through` (`:1041`) | (e) | The planted `commondir` is still in the stand-in. No `fix()` line under `<target>/.git`. Refused, naming the common dir. |
| `test_a_lane_swapped_for_another_directory_refuses_copy_in` (`:1058`) | (f) | Refused, PLANNED, and the refusal names the lane. |
| `test_a_lane_aliased_before_a_retry_is_not_written_through` (`:1072`) | (g) | Mirrors `test_gate_input_integrity.py:560`: the real retry wrapper with only `leaves._invoke` faked. Stand-in byte-identical, no git in the lane, one attempt, DoRefused, PLANNED, lane named. |
| `test_a_link_on_the_way_there_at_launch_is_no_alias` (`:1111`) | Invariant / Case "chain identical" | A real `_git_links` record taken through a symlinked ancestor (`<tmp>/via`) gives `_aliased == []`. The same record then names the lane once it is swapped. |

New symbols are reached only through `getattr` (`_aliased`), per the module docstring. So the
red leg is an assertion failure, not a load failure: confirmed by the C4 run, which ran 61
tests on the red leg too.

## Refuting my own test

- **(a) Genuine red? — Yes.** The project's C4 gate `engine/scripts/run-verify.sh` (with
  `PDCA_BUNDLE`/`PDCA_WORKTREE` set) gave `PDCA-EVIDENCE: C4 PASS`.
  - Green leg: 61/61 OK.
  - Red leg, production hunks reverted: 61 ran, 5 FAIL, each on the defect assertion:
    - (a) `the stand-in's .git is no directory any more`;
    - (g) the same;
    - (e) `None != b'/elsewhere/.git\n' : the driver removed it through the link`;
    - (f) `None is not an instance of DoRefused`;
    - control: `nothing compares the directories with launch`.
  - On the red leg, stderr also shows `"<tmp>/checkout.pdca-wt/.git" … put back.` (×2,
    (a) and (g)) and `"<tmp>/checkout/.git/commondir" … removed.` ((e)). So the (c) and (e)
    line legs are red on main independently.
  - The added no-git-in-the-lane assertion in (a)/(g) comes after the first failing
    assertion. It was not separately probed red on main.
  - The 56 existing cells were green on both legs.
- **(b) Production path? — Yes.** Every Do cell drives `driver.advance` →
  `_do_build_command` → the real `_after_builder` / `_git_redirects` / `_lane_head_kept`, with
  only the builder process faked (`_invoke_leaf_resilient`, or `_invoke` for (g)). The
  control cell calls the production `_git_links` and `_aliased` directly. The git spy wraps
  the real `worktree._git_out` and passes every call through.
- **(c) Fixture includes the fault? — Yes.**
  - The builder's act really renames the real lane worktree (or the real common dir
    `<target>/.git`) and plants a real symlink to a real git repository with a commit.
  - In (e) the planted `commondir` really lands in that repository.
  - In (f) the lane really becomes a new directory.
  - (a) and (g) assert `self.swapped`, so the act ran; the control cell asserts the link is
    on the recorded path.
  - The stand-in lives under the test's own tmp dir, never the real instance.

## Regression net (d), run on this host

- `test_builder_sandbox` 61/61 (56 existing + 5 new)
- `test_gate_input_integrity` 49/49
- `test_builder_sandbox_claude` 87 (2 skipped)
- `test_builder_sandbox_codex` 20
- `test_builder_sandbox_gemini` 19
- `test_builder_sandbox_gemini_include_dirs` 16

All green, run as `cd template && PYTHONPATH=src python3 -m unittest tests.<module>` (the
brief's repro command) under `timeout`.

Full offline driver suite (`unittest discover -s tests`): 3783 ran, **1 failure,
pre-existing and unrelated**:
`test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
(`'PATH'` differs between the probe's environment and the publisher leaf's, under
`family='claude', interactive=True`).
- It fails the same way with this patch's production hunks reverted: I ran
  `PublisherLeafEnvironment` both ways, 17 ran, 1 failed each time.
- It concerns the publisher leaf's environment, not the Do after-builder path. Probably host
  `PATH`-dependent.
- T3 is advisory (`gating = false`), so it will show red there for a reason this patch does
  not touch. A follow-up issue is suggested.

The root template-repo suite (`tests/`) does not import or exercise `leaves.py`'s
after-builder code (it only mentions "leaves" in prose and in pdca.toml `[leaves.*]`
tables). T3 runs it.

## Commit-readiness

The target's commit hooks (`.pre-commit-config.yaml`) are the machine-local-file guard and
gitleaks; it has no formatter or linter.
- gitleaks (`stdin --redact --ignore-gitleaks-allow`) is clean on all three touched files and
  on the diff.
- No machine-local file is touched.
- Both Python files `py_compile`.
- No added line is over 100 columns. Main's longest line is 110; the docs paragraph is ≤ 90.

## Not done (by brief scope)

#920's bundle put-back (`_Hold`, `_put_back_file` / `_tree` / `_entry`), `_put_back_branch` /
`_held_branch`, #1038's sibling bundles and the 0.59 backport are all untouched. Nothing was
pushed and no PR was opened.
