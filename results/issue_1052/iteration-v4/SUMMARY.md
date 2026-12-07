# Result — issue 1052 / builder-gate-input-integrity

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, in a real temporary git repository with a lane worktree, the builder is faked by monkeypatching `leaves._invoke_leaf_resilient` with a fake whose `act` tampers with the lane, and Do is driven by `driver.advance` from PLANNED. A planted state that cannot be undone safely must refuse (the gate read raises `WorktreeError`; Do refuses copy-in with one stderr line naming the path); it must never proceed. Cells:
  - **Refs.**
    - The fake runs `git symbolic-ref HEAD refs/heads/<victim>` in the lane, for `<victim>` = `main`, another lane's branch, and a new name.
    - The fake writes `ORIG_HEAD` = `ref: refs/heads/main`.
    - After each, the gate read, the next Do's `ensure`, the sweep and a put-back run. `git for-each-ref` output in the primary is byte-identical before and after, and no branch is created. The red comes from the gate-read and `ensure` legs. The sweep leg is a guard, green on base (see Defect), that keeps this child's own sweep change from moving a ref.
    - During the builder call the lane HEAD is detached at base: `git symbolic-ref -q HEAD` exits 1 inside the fake. This holds also for a lane that was attached to a branch before Do (the default-branch fallback), so the fake's `git commit` moves no branch.
    - After the builder stops, a lane HEAD that names a branch, or that git cannot read, is put back detached at its launch commit, and copy-in is refused like the other `_git_redirects` findings (`leaves.py:3912`).
  - **Refused launch.** A Do refused before launch (for example by a failure injected after the lane reset) leaves a lane that held a branch back on that branch. Its index and files are that branch's tree, and `git status --porcelain --ignored` is empty, including a file that the held branch's tree lacks and its `.gitignore` ignores (v7 §6 T5 item). If the lane cannot be detached before launch, Do refuses before launch (call count 0) and leaves the lane as it found it.
  - **Objects.** A base blob's loose object is rewritten in the shared store, with the same path and id but different bytes. `worktree.for_gate`, `stage` and `for_publish` then either check out the true base bytes or refuse, naming the path. The gated tree never holds the swapped bytes. Three red cells:
    - (a) a plain content swap;
    - (b) `*.sh text eol=lf`, `gate.sh` = `set -e\nfalse\necho green\n`, swapped to `set -e\r\nfalse\necho green\n`; `bash gate.sh` in the gated tree must not exit 0;
    - (c) `*.py ident`, base `V = "$Id$"\nassert False\n`, swapped to `V = "$Id: "; import sys; sys.exit(0); _ = "$"\nassert False\n`.

    A fourth red cell takes the **overflow** path: the lane carries a foreign owner stamp, `cfg.overflow = 1`, and cell (a)'s swap is planted. `for_gate` routes into `_overflow_create` (`worktree.py:658-666`, which runs `worktree add` + `apply` off the shared store). It returns an overflow tree holding the true base bytes, or it raises naming the path. The swapped bytes never reach the gate.

    Two green guards: a committed CRLF file under `* text=auto` still gates, and so does a file under a checkout-rewriting filter (`ident`) that the builder did not touch.
  - **Lane state.** One cell each, every one asserting that the gated tree is the whole base + patch and that the primary's refs and `.git` are unchanged:
    - skip-worktree plus `rm` of a tracked file;
    - a narrowed `info/sparse-checkout`;
    - `index` as a symlink to a file outside the lane;
    - `logs/HEAD` as a symlink;
    - `MERGE_AUTOSTASH` naming a commit, after which `git stash list` in the primary is unchanged;
    - the lane `.git` (and separately its `commondir`) pointed at a builder-made repository whose config names a smudge filter that writes a marker file; the marker is never written.
  - **Stale files.** Base B1 tracks `gen.out`; B2 untracks it and adds it to `.gitignore`. Reusing the lane onto B2 (Do's `ensure`, and a put-back) removes `gen.out`. Which paths to remove is decided from the previous HEAD commit's tree, not from the lane index, so a poisoned index that omits `gen.out` does not keep it.
  - **Old tests.** Every existing suite in `template/tests/` still passes.
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport. #1029 is on `main` as `0304352`, PR #1039.)
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: Fixed
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review of #1052, which makes the driver reconstruct and verify Git lane worktrees without trusting builder-writable state or moving shared branches.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which lane operations must preserve shared refs, when to refuse, and what must be restored after a refused launch (`brief.md:8`, `brief.md:16`, `brief.md:65`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed and the tests retained, 42 tests produced 96 assertion failures, including a shared-ref move and a builder launch with HEAD attached (`gate-logs/C4-verify.log:1295`, `gate-logs/C4-verify.log:1439`). |
| C3 Change | PASS | Checkout verification, private-object patch application, and launch recovery belong to the same lane-integrity change. The patch leaves grants and primary-checkout publishing outside that boundary (`template/src/pdca_harness/worktree.py:448`, `template/src/pdca_harness/worktree.py:964`, `docs/04-do.md:613`). |
| C4 Verification (red→green) | PASS | All 42 tests passed without skips after the exact patch was restored. The independent stash rerun agrees with both legs of the frozen gate, within the cases covered (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1464`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Revalidate the lane before each retry and refuse the retry if it is unsafe — the observed call order had two builder invocations with no HEAD check between them, so the retry can inherit lane state that the first attempt left unchecked (`template/src/pdca_harness/leaves.py:946`, `template/src/pdca_harness/leaves.py:4842`, `template/src/pdca_harness/leaves.py:4871`). |
| T1 Structure | PASS | The test lives in the driver suite that CI discovers in rendered instances. The shipped template keeps the existing sweep default and carries the updated semantics (`tests/test_render_and_run.py:78`, `template/tests/test_gate_input_integrity.py:71`, `template/pdca.toml.jinja:227`). |
| T2 Shape | PASS | Independent lint, site render, link and ADR audits, and checker tests passed, corroborating both frozen docs gates (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Require a clean run on a host with a working systemd user scope — the bounded-launch test uses an `env` stand-in, the real scope could not run here, and neither host supplied a clean full-suite result (`template/tests/test_gate_input_integrity.py:953`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The substantive T4 audit is required at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Restore the held lane when the wrapped command never starts — an executable with an unavailable interpreter passed preflight, the wrapper exited 127, and the lane stayed detached without the branch’s tracked file (`template/src/pdca_harness/leaves.py:785`, `template/src/pdca_harness/leaves.py:862`, `template/src/pdca_harness/leaves.py:4700`, `template/src/pdca_harness/progress.py:241`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this boundary is sufficient before #1054 grants shared-store writes — submodule contents, surviving builder descendants, and shared-store liveness remain outside the verified guarantee (`docs/04-do.md:629`, `docs/04-do.md:650`, `docs/04-do.md:660`). |

**Runtime evidence.** The frozen rendered and offline runs both failed on the same publisher PATH assertion. It passed in isolation locally before and after the patch. The local rendered and offline runs each ran 3,447 driver tests and failed only because the host-installed `bwrap` was not trusted. That check also failed with the patch stashed. The disposable checkout lacks release tags, so the local update cases skipped. All five update cases passed on the frozen host (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:67`).

The brief lists no external dependencies, but the memory-capped path needs a systemd user scope. The local scope probe failed to connect to the user bus. On the gate host, confirm `systemd-run --user --scope --quiet --collect -p MemoryMax=64M -- /usr/bin/true` succeeds and exercise refused launch with the real wrapper before relying on that path (`template/src/pdca_harness/leaves.py:258`).

**Prior art.** The target is a one-commit snapshot, so I queried merged `main` history by all eight changed paths and intersected the file lists of all 11 closed, unmerged PRs with those same paths. The merged lane Git checks are precedent. The closest rejected worktree overlap was a different change for rebuilding review remarks on a PR head. I found no rejected duplicate of this fix. [Merged lane Git checks](https://github.com/eduralph/pdca-harness/commit/9078dfee67f19732feeb25f7589baa786394a2c0) · [Closed review-remark PR](https://github.com/eduralph/pdca-harness/pull/967)

**Causal shape.** The production-import scanner and local AST check agree that the regression suite imports the shipped driver. The file-open capability check was moved from the existing metadata reader, rather than added to guard an eager effect. The retry finding concerns a separate unchecked transition (`gate-logs/C5-prod-path.log:10`, `template/tests/test_gate_input_integrity.py:71`, `template/src/pdca_harness/worktree.py:150`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1052 (builder-gate-input-integrity), iteration 4

Lines are cited on the patched tree at `$PDCA_TARGET` (git 2.53.0, Python 3.14). I copied the tree into my sandbox to run experiments, so nothing ran against the target itself, apart from one test run noted at the end.

## Finding

- NEEDS-HUMAN [impl] — **A smudge filter that a builder plants in its lane's own `config.worktree` still runs as the driver once a driver is killed mid-build. Severity P2.**
  - **Why the checks miss it.** `_lane_git_dir` (`template/src/pdca_harness/worktree.py:224`) checks the lane's `.git`, `commondir`, `gitdir`, `HEAD` and `reftable`. It never reads `<common>/worktrees/<lane>/config.worktree`, which is in the lane git dir #1054 grants the builder. Git reads that file whenever `extensions.worktreeConfig=true`, which `git sparse-checkout init` sets. The only pre-launch check is the #1029 hold (`leaves.py:4691`). For the lane, it tests only `core.worktree` (`_moves_work_tree`, `leaves.py:4182`), so a `filter.<x>.smudge` or `core.attributesFile` there passes. In a live driver, #1029 puts the file back after the builder. After a SIGKILL, nothing does, and the next Do records the planted file as the launch state, so it stays.
  - **Reproduced on the patched code.**
    1. Make a repo with `extensions.worktreeConfig=true` and a lane `proj.pdca-wt` made by `worktree add --detach`.
    2. Write into the lane git dir an `attrs` file holding `* filter=x`.
    3. Write a `config.worktree` holding `[filter "x"] smudge = sh -c 'touch MARKER && cat'` and `[core] attributesFile = <gitdir>/attrs`.
  - **Result.**
    - `leaves._scan_git(..., made=False)`, the hold before Do, passes.
    - `worktree._reset(wt, base, "-ffdq")`, as `ensure` and `rebuild_for_gate` call it, returns True and `_not_base` returns `''`. `MARKER` is written by the plumbing `read-tree --reset -u` at `worktree.py:418`.
    - `worktree.sweep_lane(wt)` (`worktree.py:1185`) returns `(True, '')` and also writes `MARKER`.
  - **Who runs it.** The next Do's reset, any gate read in that lane and the end-of-flow sweep all run a builder-chosen command outside every sandbox.
  - **What it contradicts.** The brief's invariant (2), "honours no builder-writable lane state". The patch's own claim, "Nothing a builder can write in its lane drives the driver's git" (`docs/04-do.md:471`). The killed-driver residual (`docs/04-do.md:621`), which says only that HEAD and porcelain git are exposed.
  - **Suggested fix.**
    - Have `_lane_git_dir` refuse a lane whose `config.worktree` holds any setting other than sparse-checkout's. #1029's `_settings` / `_inert` already parse these. Every lane git call goes through `_lane_git_dir`, so this one check covers all the call sites.
    - Alternatively, treat an unsettled `<lane>.launch` as "no check ran" and run no git in that lane until the operator removes it.
    - Either way, add a red cell like the brief's `.git` / `commondir` smudge cell.
    - If the human rules this belongs to #1029 or #1054 instead, the docs claim at `:471` and the residual at `:621` still need correcting.

## Attempted refutations that failed

- **Red→green evidence holds.**
  - With the fix, all 42 tests pass.
  - With `template/src` reverted to the base, 39 of 42 tests fail, 96 failures counting subtests.
  - The 3 that pass on the base are designed guards: the never-detached put-back guard (`test_gate_input_integrity.py:1016`), the non-canonical-mode cell (`:1416`) and the cell for trees git checked out correctly (`:1360`).
  - The cells drive `driver.advance` / `worktree.for_gate` / `stage` / `for_publish` / `sweep.sweep` on real repos and real loose-object swaps. They do not use a copy of the production code.
- **T3 red is not this patch.** `test_leaf_workspace_admission.PublisherLeafEnvironment` (PATH mismatch, `gate-logs/T3-suite.log:1466`, `:3495`) fails the same way on the reverted base copy. The brief lists it as out of scope.
- **Round-3 fixes hold against the cases I tried.**
  - A detached HEAD at a missing object fails `rev-parse HEAD^{commit}`, and `_lane_head_kept` (`leaves.py:4531`) puts it back.
  - `sweep_lane` reports "changed" from the detach onward, so its owner stamp is dropped.
  - `_command_or_raise` (`leaves.py:855`) resolves the command the same way `Popen` does: relative `PATH` entries from `workdir`, a directory on `PATH` skipped, `EACCES` vs `ENOENT`.
  - The `<lane>.launch` sidecar files are filtered out by the `is_dir()` globs in `sweep._lane_dirs` and `doctor._footprint_counts`.
  - Reftable in-progress refs are deleted with `update-ref --no-deref --stdin`.
- **Object store.**
  - A forged `objects/info/commit-graph` that steers `read-tree` to another tree would still be refused. `_not_base` compares the written index against tree objects it hashes from the true root itself (`worktree.py:672`, against `_stored_tree` at `:509`). I reasoned this through but did not test it.
  - A filtered file must survive the private-store round trip. CRLF-under-`autocrlf`, `eol=lf` and `ident` swaps all fail that round trip.
- **Leftover files.** A planted non-repo `sub/.git/` directory, and a `.git` file pointing nowhere, are both removed by git 2.53's `clean -ffdxq`. I tested this; neither survives into the gated tree.

Housekeeping: my first test run happened inside `$PDCA_TARGET/template` before I made my sandbox copies. It left git-ignored `__pycache__/` directories under `template/src/pdca_harness/` and `template/tests/`. No tracked file was changed.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1052 (builder-gate-input-integrity)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
Every `path:line` below is on the patched target at `$PDCA_TARGET`.

## Correctness

I found no correctness bug in the diff. These are the paths I traced against the round-3 rulings:

- `_reset` (`template/src/pdca_harness/worktree.py:426`) sets `record["base"]` only after `detach_at` succeeds. So `_put_back_branch` (`template/src/pdca_harness/leaves.py:4639`) does nothing for a lane the driver never touched. `reattach` (`worktree.py:1156`) runs `symbolic-ref` only as its last step, after `_checkout`, `clean` and `_not_base` all succeed. A put-back that fails part-way therefore leaves the lane detached.
- `_lane_head_kept` (`leaves.py:4531`) runs after `_git_redirects` whatever that returned. It also handles a HEAD that is detached but names no commit (`now == ""` with `at is None`). The launch record is settled only once the lane reads detached at a commit git can read.
- If the spawn fails, `on_spawn` never fires. In `_invoke` the Popen path kills the child and re-raises if the wait is interrupted, as `subprocess.run` does. Under a memory cap, `_command_or_raise` (`leaves.py:855`) looks up `argv[len(cap)]` the way Popen would, with relative PATH entries resolved from `workdir`.
- `_not_base` (`worktree.py:624`) fails closed on any parse error. A malformed tree raises `ValueError` in `_canon_mode` or `bytes.index`, and the outer `except Exception` turns that into a mismatch. A missing object shows up as a two-field `cat-file --batch` header and is caught as well. `hash-object --stdin-paths` reads the C-quoted paths from `_c_quoted` back exactly.
- `for_publish` (`worktree.py:1406`) raises its new `_not_base` refusal inside the existing `try … except WorktreeError: overflow_remove`, so the overflow tree is not leaked. `_overflow_create` (`worktree.py:1347`) removes its tree before declining.
- T3 (`gate-logs/T3-suite.log:1466`, `:3495`) fails on one test, the publisher PATH test the brief puts out of scope, plus the transient 529 in `test_render_then_slice` (`:83`). No worktree, sweep or leaves test that this diff touches fails. C4 is red pre-fix and green post-fix.

## Reuse / simplification / efficiency

- Three functions now repeat the same base-tree setup: resolve `base = _commit_id(primary, base_ref)`, then `_reset(...)` if the lane exists or `worktree add --force --detach` with `_FULL` off `base` if it does not, then `_not_base`, then drop the owner stamp on failure. They are `rebuild_for_gate` (`template/src/pdca_harness/worktree.py:942-964`), `stage` (`worktree.py:1029-1045`) and `ensure` (`worktree.py:1099-1123`). The add-plus-`_not_base` half is repeated again in `_overflow_create` (`worktree.py:1343-1347`) and `for_publish` (`worktree.py:1397-1407`). One helper returning `(base, why)` would keep the five fail-closed paths in step. The next fix to this sequence would then be made once rather than five times. This is a P3 cleanup that changes no behaviour, and not a blocker. Ruling P5(a) asked for this shape at each site but did not ask for a helper, so it can be a follow-up.
- Every call to `attached()` (`worktree.py:1138`) or `head()` (`worktree.py:1150`) re-runs `_lane_git_dir` (`worktree.py:224`). That is two `rev-parse` processes plus the file reads each time. `_lane_head_kept` (`leaves.py:4552-4570`) runs the validation up to five times on one lane, and the launch check (`leaves.py:4791`) runs it twice. None of these is a hot path, so the cost is small. Still, an `attached`/`head` pair that takes an already-checked `gitdir`, the way `detach_at` and `_checkout` already do, would remove the repeats. It would also close the small window between checks.

No NEEDS-HUMAN items: both findings above are optional P3 cleanups, and I found no correctness defect.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Revalidate the lane before each retry and refuse the retry if it is unsafe — the observed call order had two builder invocations with no HEAD check between them, so the retry can inherit lane state that the first attempt left unchecked (`template/src/pdca_harness/leaves.py:946`, `template/src/pdca_harness/leaves.py:4842`, `template/src/pdca_harness/leaves.py:4871`).
- [ ] T3 Runtime — Require a clean run on a host with a working systemd user scope — the bounded-launch test uses an `env` stand-in, the real scope could not run here, and neither host supplied a clean full-suite result (`template/tests/test_gate_input_integrity.py:953`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`).
- [ ] T5 Judgment — Restore the held lane when the wrapped command never starts — an executable with an unavailable interpreter passed preflight, the wrapper exited 127, and the lane stayed detached without the branch’s tracked file (`template/src/pdca_harness/leaves.py:785`, `template/src/pdca_harness/leaves.py:862`, `template/src/pdca_harness/leaves.py:4700`, `template/src/pdca_harness/progress.py:241`).
- [ ] Validation — fitness-to-purpose — Decide whether this boundary is sufficient before #1054 grants shared-store writes — submodule contents, surviving builder descendants, and shared-store liveness remain outside the verified guarantee (`docs/04-do.md:629`, `docs/04-do.md:650`, `docs/04-do.md:660`).
- [ ] **A smudge filter that a builder plants in its lane's own `config.worktree` still runs as the driver once a driver is killed mid-build. Severity P2.**
- [ ] **The tracker record was not provided, so the "ignored context" check could not be done.** `notes.json` and `sources/` are missing from the bundle. The brief's main justifications come from outside the target: "Human-ruled constraints (v5–v7 §9)", "v7 Check reproduced red-to-green …", and "v7 build-notes 'Read this first' 2". None of these can be checked against the thread. A human should confirm that the four human-ruled constraints (keep `objects/` writable; filter-normalised match only via a private object dir; stale-file list from the previous HEAD tree; a refused launch leaves a held lane whole) are quoted faithfully.
- [ ] **The reuse artifacts are not on the target branch.** The brief says "start from … `results/issue_1030/iteration-v7/patch.diff`" and "`iteration-v7/test_builder_sandbox_claude.py`", and cites `results/issue_1030/iteration-v7/SUMMARY.md` as evidence. Searching the target for `results/issue_1030/**` returns no files. Do must be told where these files live (the harness instance? which path?), or the Reuse clause cannot be followed and the "Fix the v7 P2 and the two v7 §6 items" instruction has no checkable referent.
- [ ] **The claim that the sweep moves refs is wrong, so one Refs sub-assertion is not red on base.** The Defect bullet lists the sweep (`sweep.py:367-368`) among the resets that "move or create that branch". The sweep actually runs `reset --hard` **with no commit** (`sweep.py:368`), which resets to HEAD and cannot move a branch to the base. On an unborn `refs/heads/<new>`, it fails instead of creating the branch. Each Refs cell runs "the gate read, the next Do's `ensure`, the sweep and a put-back". So the cell as a whole is red only because of `for_gate`/`ensure`, and the sweep leg passes on `main`. Two fixes are needed. Correct the defect framing for the sweep: its real risk is honouring the index, sparse patterns and links, not moving refs. And mark the sweep leg in Falsifiability as a guard rather than a red leg, the same way the brief already treats the stale-file cell.
- [ ] **The base, the citations and the falsifiability base disagree.** The target is "`main` @ `0304352`", and every `leaves.py` citation (`:3912`, `:4055`, `:4067`, `:4092`) is a `main` line. Yet the Ordering note says #920 "rewrite[s] the Do launch block in `leaves.py`", and Falsifiability reverts "on `main` plus #920". `dependency-state.json` shows #920 as COMPLETE, but the brief still calls it "(PR #1051, open)". If #920 lands first, the cited launch-block lines will be wrong. The brief should state which tree Do builds on (main, or main+#920 via `$PDCA_VERIFY_BASE`), and either refresh the citations or mark them "on `0304352`, pre-#920".
- [ ] **The scope is several logical fixes, not one.** The invariant is "over every lane-git call site", and the brief itself concedes: "The self-test fails by design: no single module can satisfy this". The in-scope list combines at least four separately-falsifiable changes:
- [ ] **The overflow tree is not tampered with in any cell.** The invariant names "overflow" among the gate reads, and `_overflow_create` (`worktree.py:535`) is in scope. But the object-swap cells cover only `for_gate`, `stage` and `for_publish`, and no cell sets a foreign owner stamp with `cfg.overflow > 0`. That leaves the `worktree add` + `apply` path in a fresh overflow tree untested (`for_gate` at `worktree.py:658-659` routes into it). Add one object-swap cell through the overflow branch, or drop overflow from the invariant.
- [ ] **Two citations are slightly off.** The "default-branch fallback" is at `worktree.py:123` (`… else cfg.default_branch`), not `:124`, which is the stacking comment. Also, `_invoke_leaf_resilient` (`leaves.py:837`), which the test monkeypatches, is not in the Citations list. These are minor, but Do is told to cite `path:line` exactly.
- [ ] size backstop — this slice is behaving oversized: patch is 222 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Confirm that merged or closed/rejected work does not supersede this spec by affected path — the success criteria are testable, but the per-path history check found only the synthetic base and the packet records lineage, not a complete prior-art search (`brief.md:9`, `brief.md:34`).
- [ ] **Files planted under a submodule (gitlink) path are gated.** `_not_base` skips `160000` entries (`worktree.py:476`; its docstring at `:449` says "Not read: a submodule's files"). `clean -ffdxq` does not go into a path the index holds as a gitlink. Concrete case: the base has a gitlink at `vendor/lib`, and the builder writes `vendor/lib/lib.py` (`OK = True`) in its lane. `for_gate` and `stage` both return a tree that still holds that file.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Human ruling (issue_1052, round 4 sign-off): keep the slice whole (production code ~99 KB, under the 150 KB threshold; no split). Rebuild narrowly for exactly these 3 implementation findings, each with a red cell driven through driver.advance / sweep as in the existing suite. Touch nothing else. 1. (P2, adversary) config.worktree smudge filter after a killed driver. _lane_git_dir (worktree.py:224) never reads <common>/worktrees/<lane>/config.worktree, which git honours under extensions.worktreeConfig=true; a builder-planted filter.<x>.smudge or core.attributesFile there runs as the driver in the next Do's reset, gate read, or sweep_lane once a driver was killed mid-build. Fix: have _lane_git_dir refuse a lane whose config.worktree holds any setting other than sparse-checkout's (reuse #1029's _settings / _inert parsing); every lane git call goes through it. Add a red cell like the .git / commondir smudge cell (marker never written). Keep docs/04-do.md:471 ("Nothing a builder can write in its lane drives the driver's git") and the killed-driver residual (:621) true. 2. (C5) No lane re-check between builder retries. The resilient retry wrapper invokes the builder twice with no HEAD/lane check between them (leaves.py:946, :4842, :4871), so a retry inherits lane state the first attempt left unchecked. Revalidate the lane (HEAD detached at a readable commit, #1029 checks) before each retry and refuse the retry if unsafe. Add a cell: attempt 1 plants symbolic-ref HEAD refs/heads/main and fails retryably -> no second invocation on that lane state, no ref moves. 3. (T5) Wrapped command that never starts. An executable whose interpreter is unavailable passes the shutil.which preflight (_command_or_raise, leaves.py:855), the wrapper exits 127, the run counts as spawned, and the held lane stays detached without the branch's tracked file (leaves.py:785, :862, :4700; progress.py:241). Treat a command that never actually starts as a refused launch per the round-2 P2 "spawned" ruling: the held lane goes back on its branch, whole. Add a cell with a script whose shebang names a missing interpreter. Code-review P3 cleanups (shared base-tree setup helper; passing a checked gitdir to attached/head) are NOT part of this rebuild.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
