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

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-c', 'model_reasoning_effort=high', '-c', 'sandbox_workspace_write.network_access=true', '--json']' returned non-zero exit status 1.).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — adversary

# Adversarial review: #1052 builder-gate-input-integrity (iteration 2)

**Evidence.** I re-ran the green leg on the patched target: `template/tests/test_gate_input_integrity.py`, 25 tests OK on git 2.53. For the red leg I used the frozen `gate-logs/C4-verify.log`. With the production change reverted it shows 65 subtest failures. All are AssertionErrors on the named legs, none is an ImportError. The cells drive production code, not a copy:
- `driver.advance`, with only `_invoke_leaf_resilient` faked;
- the real `worktree.for_gate`, `stage` and `for_publish`;
- the real `sweep.sweep`.

T3 has one red, the out-of-scope publisher PATH test (`gate-logs/T3-suite.log:1466`, `:3495`). The failure at `:83` (`test_render_then_slice`) wraps that same test. I could not fault the red→green proof.

The findings below are inputs the fix does not cover. Each one was reproduced by a scratch probe against the patched tree.

- NEEDS-HUMAN [impl] — **(P2) A planted branch `HEAD` survives when #1029's check also finds something, and a later put-back re-attaches it.**
  - **Where:** `template/src/pdca_harness/leaves.py:4502` runs `_lane_head_kept` only when `_git_redirects` found nothing.
  - **Case:** the builder appends one byte to the lane's `.git` (#1029 puts it back) and runs `git symbolic-ref HEAD refs/heads/main`.
  - **What happens:**
    - After the Do, copy-in is refused, which is correct. But the lane's HEAD is still `refs/heads/main`.
    - It is still there after `sweep.sweep(mode="clean")`: `sweep_lane` checks HEAD out without detaching it (`template/src/pdca_harness/worktree.py:1010`).
    - The next Do reads `held = "refs/heads/main"` (`leaves.py:4599`).
    - When that Do fails before spawn (`_new_output_dir` → `OSError`), `_put_back_branch` → `reattach` (`leaves.py:4556`) puts the lane back on `main`. The driver re-attaches the builder's planted branch.
  - **Impact:** no ref moved in the probe, so invariant (1) holds. But the brief's cell is missed: "After the builder stops, a lane HEAD that names a branch … is put back detached". So is the docs 04 claim "however it ended". Any porcelain git the operator runs in that lane moves `main`.
  - **Unwarranted claim:** the `_lane_head_kept` docstring says "every reset the driver runs in a lane detaches it first". That leaves out the sweep and the put-back.
  - **Fix:** `attached()` already checks `_lane_git_dir` before running any git, so the HEAD check can also run after #1029 has put everything back. Alternatively, have `sweep_lane` detach.

- NEEDS-HUMAN [impl] — **(P2: rare, but a permanent wedge) A legitimate base whose tree has a non-canonical file mode is refused as tampered.**
  - **Where:** `worktree.py:543` compares the commit's tree id with one rebuilt from the index (`_tree_id`, `worktree.py:412`).
  - **Cause:** git normalises modes in the index (`100664` becomes `100644`). `_tree_id` also writes `40000` where an old tree object may store a zero-padded `040000`. Subtrees unchanged since old history keep those bytes, so the tip of such a repo never matches.
  - **Probe:** a base tree holding `100664 old.txt` (made with `hash-object --literally`, then pushed). `ensure` returns None with: "the files checked out are not the tree of …: an object they were read from holds what its id does not say".
  - **Impact:** the message tells the operator to run `git fsck`. That exits 0 and names nothing, because `badFilemode` is info-level. Every Do and gate read on that repo is wedged, and the message blames a builder.
  - **Fix:** verify the tree objects as stored, hashing each `cat-file tree` body against its id from the root down. Then compare the index entries with the parsed entries, modes canonicalised. Add a green guard cell like the `text=auto` and `ident` guards.

- NEEDS-HUMAN [human] — **(P2, pre-existing, but now over-claimed) Builder files inside a submodule directory reach the gate.**
  - **Where:** `_not_base` skips gitlinks (`worktree.py:520`, `:546`). `git clean -ffdxq` does not descend into a tracked gitlink path.
  - **Probe:** the base holds a gitlink `sub` that was never initialised. The builder writes `sub/conftest.py` and `sub/.hidden-gate-override`. `for_gate` and `stage` both return the lane with those files in it, next to the applied patch.
  - **Over-claim:** this behaviour predates the patch. But two statements now claim more than is true, and the brief's invariant (3) covers this case:
    - `docs/04-do.md:504`: "The tree is proven to be the base… every tree the driver hands over is hashed";
    - the `rebuild_for_gate` docstring: "A green then attests exactly base + patch.diff".
  - **Decision for a human:** refuse a non-empty gitlink directory, empty it on the gate read, or check an initialised submodule against its recorded commit. A builder may run `submodule update --init` for a real reason. At minimum, add the case to docs 04's "What it still does not cover".

- NEEDS-HUMAN [human] — **(P3) "Spawned" is recorded when the prompt is asked, before the process exists.**
  - **Where:** `leaves.py:4728` sets `run["spawned"]` inside `prompt_for`. `_invoke` is only entered after `prompt(attempt)` has been evaluated (`leaves.py:901`).
  - **Probe:** a reused lane on `lane-own`, with `leaves._invoke` raising `FileNotFoundError("claude")` (CLI not installed, or a sandbox wrapper missing). No builder process ran. The Do ended in PLANNED without raising, and the lane was left detached at the base with the base's files, not back on `lane-own`.
  - **Conflict:**
    - `docs/04-do.md:349` declares this intended: "that includes a builder whose command could not be started".
    - The `_do_build_command` docstring says "every way this Do can stop before its builder is spawned".
    - The v5 §9 ruling says "a refused launch must not leave a reused lane changed from attached to detached".
    - This is the rubric's "partial state on failure" class.
  - **Decision for a human:** does a launch whose process never started count as spawned? If not, set the mark only after `Popen` succeeds, for example through an `on_spawn` hook passed into `_invoke`.

- NEEDS-HUMAN [human] — **(P3) A FIFO in the shared object store hangs every driver git.**
  - **Inconsistency:** the patch guards against FIFOs at the lane's `HEAD`, `.git`, `commondir`, `gitdir` and `logs/HEAD` (`worktree.py:150`, `:210`), because "git waits for ever on a FIFO there". Yet builders keep write access to `objects/` (remedy (b)).
  - **Probe:** after `mkfifo .git/objects/info/alternates`, `git rev-parse HEAD^{commit}` blocks until it is killed.
  - **Impact:** that call is the first git of every gate read (`worktree.py:768`). It runs under the lane lock, and `_git_out` (`worktree.py:132`) has no timeout. The operator's own git blocks too.
  - **Routing:** this is liveness, not integrity, and it reaches the primary checkout, not only lanes. Send it to #1054, which grants `objects/`, or list it in docs 04's "What it still does not cover".

**Refutation attempts that did not land:**
- **Filter round-trip:** a CRLF swap under `eol=lf`, an `ident` injection, and a swapped `.gitattributes` that has to survive its own round trip. All are refused.
- **Lying commit-graph:** a commit-graph that gives the base a different tree is caught by the commit-body hash plus `_tree_id`.
- **Index-less reset:** `read-tree --reset -u` with no index, over a file replaced by a directory and the reverse, overwrites as `reset --hard` did. Nothing wedges.
- **Binary hunk:** with an empty object directory, git applies the hunk's own data and checks it against its id.
- **Other per-worktree files:** `config.worktree` is handled by #1029, and git hash-checks a split index's `sharedindex.*` itself.
- **Sweep locking:** the sweep holds the lane lock (`_lane_busy_guard`).
- **T3:** the only red is the out-of-scope publisher PATH test.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1052 (builder-gate-input-integrity)

Scope: correctness bugs this diff introduces, plus reuse, simplification and efficiency. I checked every line cited here against the patched target at `$PDCA_TARGET`. I ran scratch checks on git 2.53 to confirm two points: `read-tree --reset -u` with no index overwrites dirty files, and `hash-object --stdin-paths` reads back the C-quoted paths that `_c_quoted` writes. The T3 red is only the out-of-scope publisher PATH test (`gate-logs/T3-suite.log:1466`, `:3495`), which the brief excludes, so I don't raise it.

## Findings

- NEEDS-HUMAN [impl] — **A failed put-back leaves the held branch's HEAD with no index (partial state on failure).** In `reattach`, `template/src/pdca_harness/worktree.py:989-990` runs `symbolic-ref HEAD <held>` first. Only after that does `_checkout` (`:993`) remove the lane index (`:361-362`) and run `read-tree`. If `read-tree`, `_remove_gone`, `clean` or `_not_base` then fails, the lane is left attached to the human's branch with the index deleted, or with a tree that has not been verified. In that state `git status` shows every file as a staged deletion, and an ordinary `git commit` there would record an empty tree on the held branch. The stderr line at `template/src/pdca_harness/leaves.py:4561-4566` only says "HEAD, index or files may still be the base's". Simpler order: run `_checkout(wt, tip, had)`, `clean` and `_not_base` while HEAD is still detached, and run `symbolic-ref` only as the last step once all of them succeed. A failure then leaves the lane detached, as `ensure` left it, and nothing half-attached. Gaps: the refused-launch cells (`template/tests/test_gate_input_integrity.py:510-590`) cover only the success path of `reattach`, and no cell makes the checkout inside `reattach` fail.

- NEEDS-HUMAN [human] — **A true base can be refused under `ident`, with a misleading fix.** Suppose a blob was committed with an already-expanded `$Id: … $`, for example before `*.py ident` was added. A correct checkout of it hashes to its id neither raw nor through the filters. I reproduced this on git 2.53: blob `53ee7a1…`, no-filters `808b9ed…`, filtered `05d9bfc…`. So `_not_base` (`worktree.py:543-563`, via `_not_as_checked_out` `:491-492`) reports a mismatch, and `ensure`, the gate read, `stage`, `for_publish` and the sweep all refuse that base for good. Failing closed is the safe direction, and the brief's green guard only covers a `$Id$` blob, so this is a fitness call. However, the message tells the operator the object store holds other content and to run `git fsck` (`:561-563`, `:782-785`, `:941-942`), and fsck will find nothing. The human should decide whether this repository shape is supported. If it is not, the refusal should name the real cause: a file a filter rewrote, which cannot be checked without the store.

- **Fresh lane: the whole tree is checked out twice (efficiency, P3).** When there is no lane yet, `rebuild_for_gate` (`worktree.py:752-769`) and `stage` (`:839-854`) run `worktree add` and then `_reset` on top of it. The tree is checked out, removed and rewritten again, and `_head_paths`/`ls-tree` run as well. `ensure` (`:921-938`) already skips the reset for a lane it has just added and goes straight to `_not_base`. Using the same `if exists: _reset / else: add` shape in all three would halve the cost of a cold gate read. There is also a minor inconsistency: those two `add` calls use `base_ref`, while `ensure` uses the resolved `base` id.

- **`_small_file` duplicates leaves' no-follow, non-blocking reader (reuse, P3).** `worktree.py:150-174` re-implements `leaves._link_state` (`template/src/pdca_harness/leaves.py:3807-3842`), and its docstring says so ("`leaves._link_state`'s rule"). `leaves` imports `worktree`, so the shared helper would have to live in `worktree.py`, with `leaves` calling it. Otherwise the two copies of a security-relevant check can drift apart.

- **Misleading put-back message when the lane was never touched (P3).** If `ensure` returns `None` before touching the lane, `_put_back_branch` (`leaves.py:4553-4555`) still calls `reattach`. One way this happens is that `_lane_git_dir` fails, so `_reset` returns `False` before it detaches anything. `reattach` then returns `False`, and the line at `:4560-4566` claims the lane "could not be put back on it whole: its HEAD, index or files may still be the base's", although nothing was reset. Checking `worktree.attached(lane_wt) == held` before calling `reattach`, whatever `reset` is, would avoid the false alarm and one extra `_lane_git_dir` round-trip.

## Checked and clean

- Ref safety: `detach_at` (`update-ref --no-deref`) and `_checkout` (`read-tree --reset -u --no-sparse-checkout` from no index) write no ref. The `_LANE_STATE` list now covers the rebase, sequencer and bisect state from the v1 finding. The binary-hunk store read is closed by `_apply`, which uses an empty private object dir (`worktree.py:390-399`).
- `_tree_id`'s sort order (a directory compared as `name/`), the 120000 symlink check, the skip-worktree refusal and the `except Exception → mismatch` arm all fail closed.
- `_remove_gone` skips `..`, `.git` and paths behind a symlinked parent, and handles a file that became a directory or the reverse.
- The `held`/`spawned`/`lane`/`base` bookkeeping in `_do_build_command` (`leaves.py:4596-4606`) puts the lane back only before the first spawn, as the brief requires.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [ ] **(P2) A planted branch `HEAD` survives when #1029's check also finds something, and a later put-back re-attaches it.**
- [ ] **(P2: rare, but a permanent wedge) A legitimate base whose tree has a non-canonical file mode is refused as tampered.**
- [ ] **(P2, pre-existing, but now over-claimed) Builder files inside a submodule directory reach the gate.**
- [ ] **(P3) "Spawned" is recorded when the prompt is asked, before the process exists.**
- [ ] **(P3) A FIFO in the shared object store hangs every driver git.**
- [ ] **A failed put-back leaves the held branch's HEAD with no index (partial state on failure).** In `reattach`, `template/src/pdca_harness/worktree.py:989-990` runs `symbolic-ref HEAD <held>` first. Only after that does `_checkout` (`:993`) remove the lane index (`:361-362`) and run `read-tree`. If `read-tree`, `_remove_gone`, `clean` or `_not_base` then fails, the lane is left attached to the human's branch with the index deleted, or with a tree that has not been verified. In that state `git status` shows every file as a staged deletion, and an ordinary `git commit` there would record an empty tree on the held branch. The stderr line at `template/src/pdca_harness/leaves.py:4561-4566` only says "HEAD, index or files may still be the base's". Simpler order: run `_checkout(wt, tip, had)`, `clean` and `_not_base` while HEAD is still detached, and run `symbolic-ref` only as the last step once all of them succeed. A failure then leaves the lane detached, as `ensure` left it, and nothing half-attached. Gaps: the refused-launch cells (`template/tests/test_gate_input_integrity.py:510-590`) cover only the success path of `reattach`, and no cell makes the checkout inside `reattach` fail.
- [ ] **A true base can be refused under `ident`, with a misleading fix.** Suppose a blob was committed with an already-expanded `$Id: … $`, for example before `*.py ident` was added. A correct checkout of it hashes to its id neither raw nor through the filters. I reproduced this on git 2.53: blob `53ee7a1…`, no-filters `808b9ed…`, filtered `05d9bfc…`. So `_not_base` (`worktree.py:543-563`, via `_not_as_checked_out` `:491-492`) reports a mismatch, and `ensure`, the gate read, `stage`, `for_publish` and the sweep all refuse that base for good. Failing closed is the safe direction, and the brief's green guard only covers a `$Id$` blob, so this is a fitness call. However, the message tells the operator the object store holds other content and to run `git fsck` (`:561-563`, `:782-785`, `:941-942`), and fsck will find nothing. The human should decide whether this repository shape is supported. If it is not, the refusal should name the real cause: a file a filter rewrote, which cannot be checked without the store.
- [ ] **The tracker record was not provided, so the "ignored context" check could not be done.** `notes.json` and `sources/` are missing from the bundle. The brief's main justifications come from outside the target: "Human-ruled constraints (v5–v7 §9)", "v7 Check reproduced red-to-green …", and "v7 build-notes 'Read this first' 2". None of these can be checked against the thread. A human should confirm that the four human-ruled constraints (keep `objects/` writable; filter-normalised match only via a private object dir; stale-file list from the previous HEAD tree; a refused launch leaves a held lane whole) are quoted faithfully.
- [ ] **The reuse artifacts are not on the target branch.** The brief says "start from … `results/issue_1030/iteration-v7/patch.diff`" and "`iteration-v7/test_builder_sandbox_claude.py`", and cites `results/issue_1030/iteration-v7/SUMMARY.md` as evidence. Searching the target for `results/issue_1030/**` returns no files. Do must be told where these files live (the harness instance? which path?), or the Reuse clause cannot be followed and the "Fix the v7 P2 and the two v7 §6 items" instruction has no checkable referent.
- [ ] **The claim that the sweep moves refs is wrong, so one Refs sub-assertion is not red on base.** The Defect bullet lists the sweep (`sweep.py:367-368`) among the resets that "move or create that branch". The sweep actually runs `reset --hard` **with no commit** (`sweep.py:368`), which resets to HEAD and cannot move a branch to the base. On an unborn `refs/heads/<new>`, it fails instead of creating the branch. Each Refs cell runs "the gate read, the next Do's `ensure`, the sweep and a put-back". So the cell as a whole is red only because of `for_gate`/`ensure`, and the sweep leg passes on `main`. Two fixes are needed. Correct the defect framing for the sweep: its real risk is honouring the index, sparse patterns and links, not moving refs. And mark the sweep leg in Falsifiability as a guard rather than a red leg, the same way the brief already treats the stale-file cell.
- [ ] **The base, the citations and the falsifiability base disagree.** The target is "`main` @ `0304352`", and every `leaves.py` citation (`:3912`, `:4055`, `:4067`, `:4092`) is a `main` line. Yet the Ordering note says #920 "rewrite[s] the Do launch block in `leaves.py`", and Falsifiability reverts "on `main` plus #920". `dependency-state.json` shows #920 as COMPLETE, but the brief still calls it "(PR #1051, open)". If #920 lands first, the cited launch-block lines will be wrong. The brief should state which tree Do builds on (main, or main+#920 via `$PDCA_VERIFY_BASE`), and either refresh the citations or mark them "on `0304352`, pre-#920".
- [ ] **The scope is several logical fixes, not one.** The invariant is "over every lane-git call site", and the brief itself concedes: "The self-test fails by design: no single module can satisfy this". The in-scope list combines at least four separately-falsifiable changes:
- [ ] **The overflow tree is not tampered with in any cell.** The invariant names "overflow" among the gate reads, and `_overflow_create` (`worktree.py:535`) is in scope. But the object-swap cells cover only `for_gate`, `stage` and `for_publish`, and no cell sets a foreign owner stamp with `cfg.overflow > 0`. That leaves the `worktree add` + `apply` path in a fresh overflow tree untested (`for_gate` at `worktree.py:658-659` routes into it). Add one object-swap cell through the overflow branch, or drop overflow from the invariant.
- [ ] **Two citations are slightly off.** The "default-branch fallback" is at `worktree.py:123` (`… else cfg.default_branch`), not `:124`, which is the stacking comment. Also, `_invoke_leaf_resilient` (`leaves.py:837`), which the test monkeypatches, is not in the Citations list. These are minor, but Do is told to cite `path:line` exactly.
- [ ] size backstop — this slice is behaving oversized: patch is 142 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): Human ruling (issue_1052, round 2 sign-off): keep the slice whole. The size backstop (142 KB > 125 KB) is overridden by the 2026-12-06 no-further-split ruling. Rebuild to fix these implementation bugs: 1. (P2) A planted branch HEAD survives when #1029's _git_redirects also finds something (leaves.py:4502 runs _lane_head_kept only when _git_redirects found nothing). Run the HEAD check after #1029 puts things back as well, and have sweep_lane (worktree.py:1010) detach, so no later sweep or put-back re-attaches the builder's planted branch. Add a cell: one byte appended to the lane .git plus symbolic-ref HEAD refs/heads/main -> lane detached after Do, after the sweep, and after a failed next launch. 2. (P2) A legitimate base whose tree has a non-canonical mode (100664, or a zero-padded 040000 subtree) is refused as tampered (worktree.py:543 vs _tree_id :412). Verify the stored tree objects by hashing each cat-file tree body against its id from the root down, then compare index entries with the parsed entries using canonical modes. Add a green guard cell. 3. A failed put-back leaves the held branch attached with no index (reattach, worktree.py:989-993). Reorder: _checkout, clean and _not_base while still detached, and symbolic-ref only as the last step. Add a cell that makes the checkout inside reattach fail and asserts the lane is left detached, not half-attached. 4. Do not call reattach when the lane was never touched (leaves.py:4553-4566). Check attached(lane_wt) == held first, so the "could not be put back" line is not a false alarm. Human policy rulings on the [human] findings: P1 Submodule/gitlink: files a builder writes inside a gitlink directory are NOT handled in this slice. Docs only: correct the over-claims ("The tree is proven to be the base… every tree the driver hands over is hashed" at docs/04-do.md:504, and "A green then attests exactly base + patch.diff" in the rebuild_for_gate docstring) and list the gitlink case in docs 04 "What it still does not cover". P2 "Spawned": a builder counts as spawned only once its process has actually started. Set run["spawned"] after Popen succeeds (e.g. an on_spawn hook passed into _invoke), not in prompt_for (leaves.py:4728). A command that cannot be started (FileNotFoundError) is a refused launch: the held lane goes back on its branch, whole. Correct docs/04-do.md:349 to match. Add a cell: reused lane on a branch, _invoke raises FileNotFoundError -> lane back on its branch with that branch's tree. P3 FIFO in the shared object store: out of scope for this slice. List it in docs 04 "What it still does not cover" as a liveness residual belonging to #1054 (which grants objects/). No code change here. P4 Pre-expanded $Id under ident: unsupported repository shape. Keep failing closed, but the refusal must name the real cause (a file a checkout filter rewrites, whose bytes cannot be verified without the store) and must not tell the operator to run git fsck (worktree.py:561-563, :782-785, :941-942). Use the same accurate wording for the non-canonical-mode case if any residual refusal remains. P5 Fold all three code-review cleanups into this rebuild: (a) on a fresh lane, rebuild_for_gate (worktree.py:752-769) and stage (:839-854) use ensure's "if exists: _reset / else: add" shape instead of add followed by _reset, and add from the resolved base id, not base_ref; (b) remove the duplicated no-follow/non-blocking reader: one shared helper in worktree.py (_small_file) that leaves._link_state calls; (c) the misleading put-back message fix (bug 4 above).
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
