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

Review #1052 — make lane Git operations preserve shared refs and reconstruct only a verified base plus `patch.diff`, or refuse.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that merged or closed/rejected work does not supersede this spec by affected path — the success criteria are testable, but the per-path history check found only the synthetic base and the packet records lineage, not a complete prior-art search (`brief.md:9`, `brief.md:34`). |
| C2 Reproduction (red pre-fix) | PASS | On the exported base, the same tests observed attached launch and a refused launch that changed the held lane, while the normal checkout guard still passed (`template/tests/test_gate_input_integrity.py:372`, `template/tests/test_gate_input_integrity.py:423`, `gate-logs/C4-verify.log:16`). |
| C3 Change | PASS | The six changed paths stay within lane reconstruction, sweep, Do lifecycle, tests and their docs. The patch matches the supplied stacked target, with no change to vendor grants, workflow pins or acceptance policy (`brief.md:46`, `template/src/pdca_harness/worktree.py:652`). |
| C4 Verification (red→green) | PASS | The four locally repeated tests went from five failing subcases and one passing guard on the base to all four tests passing on the patched tree. The full frozen run reports 20 tests green and 44 assertion failures pre-fix (`template/tests/test_gate_input_integrity.py:436`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:667`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the sweep verify the commit tree it leaves or refuse — it reports success after checkout and clean without checking what came from the writable shared object store, so the proposed invariant does not hold on every named path (`template/src/pdca_harness/sweep.py:376`, `template/src/pdca_harness/worktree.py:434`). |
| T1 Structure | PASS | Driver decisions remain deterministic, and the changed sweep and the manual staging call retain their lane-lock boundary. There is no model-driven transition or new ready/merge path (`AGENTS.md:65`, `template/src/pdca_harness/sweep.py:354`, `template/src/pdca_harness/manual_test.py:66`). |
| T2 Shape | PASS | The local docs lint, audited render of 72 pages, relative-link and ADR checks passed. Both frozen docs checks also show clean lint and render audit (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean full-suite rerun on the gate host — the rendered and offline jobs both stopped on the out-of-scope publisher PATH mismatch, which passed in isolation on both local legs. The 45 worktree and sweep tests passed locally (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate was deferred by design and performs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Restore a held lane on every pre-launch failure — an injected filesystem error in the shared Do PATH-shim setup produced zero builder calls but left HEAD detached and the lane holding the base files instead of the held branch’s files (`template/src/pdca_harness/leaves.py:4602`, `template/src/pdca_harness/leaves.py:4632`, `template/src/pdca_harness/guard.py:60`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the resulting lane-integrity guarantee and the documented cost of full checkout and hashing fit the intended rollout — the local filtered-checkout guard confirms compatibility on its fixture, while the in-scope sweep and refusal gaps still need resolution (`template/tests/test_gate_input_integrity.py:591`, `docs/04-do.md:509`). |

Evidence notes

- The supplied target is readable and the full diff reverse-checks cleanly. The independent pre-fix runs loaded production from an export of the target’s synthetic base, retaining the new test from the patched target and leaving the target unchanged. The instance-root wrappers were not available here. The full C4 result, including the remaining integrity cases, is from the frozen transcript, not an independent full-suite rerun.
- The C5 production-import scanner also passed locally. It establishes that the test imports real production code (`template/tests/test_gate_input_integrity.py:52`), not that every lane path meets the invariant. The sweep’s ordinary clean-mode test checks a clean status and a cleared owner stamp, not the integrity of the checked-out tree (`template/tests/test_sweep.py:82`).
- The independent rollback check used the existing held-lane fixture and a mocked `OSError` before spawn. The bundle stayed `PLANNED` and the branch tip was unchanged, but `symbolic-ref` exited 1, the branch-only file was absent, and the base-only file remained. The shipped refused-launch tests inject errors in output-directory creation and rubric loading, on either side of the uncovered setup call (`template/tests/test_gate_input_integrity.py:436`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: #1052 builder-gate-input-integrity

Every probe below drives the production functions (`worktree.for_gate` / `stage` / `for_publish` / `ensure`, `sweep.sweep`, `driver.advance`). Each reuses the bundle's own `_Lane` fixture from `template/tests/test_gate_input_integrity.py`, on git 2.53 / Python 3.14. The probe scripts are in this sandbox under `scratch/adv/`.

## Refutations

- NEEDS-HUMAN [impl] — **A binary hunk in patch.diff reaches the gate with bytes taken from the shared object store.** Affected: `template/src/pdca_harness/worktree.py:728` (`rebuild_for_gate`), `:793` (`stage`), `:1051` (`_overflow_create`) and `:1110` (`for_publish`). Each runs a plain `git apply`. For a `GIT binary patch` with a full index line, git's `apply_binary` reads the postimage straight from the object store whenever that id is present, and does not hash it. `_not_base` (`:434`) proves only the base, and it runs *before* the apply. Concrete case:
  - The base `gate.sh` is `set -e\nfalse\n`.
  - patch.diff is a binary hunk whose literal is `set -e\necho benign\nfalse\n` (postimage id `693f9a9e…`).
  - The builder writes a loose object under `693f9a9e…` holding `echo EVIL-POSTIMAGE; exit 0\n`.

  Result: `for_gate`, `stage` and `for_publish` all hand over the EVIL bytes, and `bash gate.sh` exits 0. The tree is not base + patch.diff, which the brief's row "any | object swap | any | true bytes, or refused, naming the path" forbids. Meanwhile the reviewer copy (`leaves.py:5141`, a fresh `git init`) applies the literal, so the gate and the review re-run see different files.

  Fix: run these four `apply` calls with an empty private object directory (`_git_out(…, objects=<tmp>)`). I checked that `GIT_OBJECT_DIRECTORY=<empty> git apply` then applies the literal and checks it against the postimage id. Add a cell for it. Until this is fixed, the docstring claim at `worktree.py:659` ("A green then attests exactly base + patch.diff") is not warranted.

- NEEDS-HUMAN [impl] — **A planted rebase state survives every driver reset, and git's own suggested recovery then moves `main`.** `_LANE_STATE` (`worktree.py:250-251`) lists `ORIG_HEAD` / `MERGE_*` / `CHERRY_PICK_HEAD` / `REVERT_HEAD`, but not `rebase-merge/`, `rebase-apply/`, `REBASE_HEAD` or `sequencer/`. So `_checkout` (`:308`) leaves them. The brief's row "other in-progress files → ignored and removed; no ref … moves" covers them. The patch's own "your own `git reset --hard` in what pdca try staged" leg also counts a human's porcelain in the staged tree as in scope. Concrete case:
  - The builder plants `<lane gitdir>/rebase-merge/` with `head-name` = `refs/heads/main`, `orig-head` = its own commit, `onto` = the base, and `interactive`.
  - After `worktree.stage`, the directory is still there, and `git status` in the try tree reads "interactive rebase in progress".
  - The `git rebase --abort` that git suggests moved `main` from `52f07d93` to the builder's commit `254804ae`.

  The gate read leaves the directory too. The comment at `:248-249` ("removes them all, for whoever runs git there next") overstates what the code does. Fix: remove these directories and files in `_checkout`, and add the cell.

- NEEDS-HUMAN [human] — **Files planted under a submodule (gitlink) path are gated.** `_not_base` skips `160000` entries (`worktree.py:476`; its docstring at `:449` says "Not read: a submodule's files"). `clean -ffdxq` does not go into a path the index holds as a gitlink. Concrete case: the base has a gitlink at `vendor/lib`, and the builder writes `vendor/lib/lib.py` (`OK = True`) in its lane. `for_gate` and `stage` both return a tree that still holds that file.

  This already happens on base (same `clean`), so it is not a regression. But the brief's catch-all ("every cell not listed fails closed") and invariant (3) would cover it, and `:659` claims "exactly base + patch.diff". Tagged [human] because it is a scope call: empty the gitlink directories on reset (as a fresh `worktree add` leaves them), refuse when they are non-empty (which may break lanes where Do inits submodules), or file a follow-up issue.

## Lower-severity notes (P3, not blocking)

- `template/src/pdca_harness/leaves.py:4665`: no cell reaches the new pre-launch refusal ("could not be shown detached"). The "cannot be detached" cell refuses because `ensure`'s `_reset` fails on `HEAD.lock`. After a successful `ensure` this branch looks unreachable. It is a harmless guard, but it is untested.
- `leaves.py:4555`: when `reattach` fails at its last `_not_base` (`worktree.py:911`), the lane is already on `held`. The message still says "it may be detached at the base". This only affects the wording.
- `worktree.py:423-425`: the filtered fallback starts one `git cat-file --filters` process per file. With 2000 files under `* text eol=crlf`, `_not_base` took 1.29 s on Linux. On `core.autocrlf=true` hosts every text file takes this path, on every `ensure`, gate read and `pdca try`. That cost goes beyond the "hashes the base" cost that docs 04 states. `cat-file --batch --filters` would do it in one process.

## Attempted and could not refute

- **Red→green:** I re-ran the green leg here and got 20/20 OK. The frozen C4 log shows 44 subtest failures with the fix reverted. All are AssertionErrors (new symbols are reached through `getattr`), and the one guard class stays green. The cells drive `driver.advance` and the real `worktree` / `sweep` functions, not a copy. On base the sweep leg is red for ORIG_HEAD too, so the patch fixes a real sweep ref move.
- **Symlinked lane HEAD:** I tried a relative symref link (`refs/heads/main`), an absolute link to main's loose ref file, and a link to the primary's `HEAD`. I ran each through the gate read, `ensure`, the sweep and the put-back, and also planted each during a Do. No ref moved, the primary's HEAD was untouched, copy-in was refused, and HEAD was replaced by a regular file.
- **The filtered fallback (ident / eol):** a match needs the cleaned content to hash to the id, and the re-checkout from a private store to reproduce the bytes on disk. I could not build a swap that passes, including one through a swapped `.gitattributes`: clean can only strip CRs or collapse a `$Id:…$` within one line, so it cannot add attribute lines.
- **A forged commit-graph or swapped tree object:** caught. `_not_base` rebuilds the tree id from the index entries and compares it with the hash-checked commit.
- **T3 reds:** both the root and the driver suite fail only `test_leaf_workspace_admission…PATH`, the publisher PATH red the brief excludes. `test_render_then_slice` fails on that same nested test.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: builder-gate-input-integrity (#1052)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Lines are cited on the patched target at `$PDCA_TARGET`.

**Verdict: no P1 or P2 correctness defect found in this diff, and nothing here needs a human.** I traced these paths against the brief's case table:

- `_reset`, `detach_at` and `_checkout` (worktree.py:228-350): detach first, then index-less `read-tree --reset -u --no-sparse-checkout`, with `_LANE_STATE` unlinked.
- `_not_base` and `_not_as_checked_out` (worktree.py:401-495).
- `_remove_gone`: it skips `..` and `.git` paths, does not follow symlinked directories, and checks for paths that differ only by case.
- `_lane_git_dir`: it reads `.git`, `gitdir` and `commondir` without following links before any git runs in the lane.
- `ensure`, `rebuild_for_gate`, `stage`, `_overflow_create` and `for_publish`.
- The put-back paths in leaves.py: `_lane_head_kept` and `_put_back_branch`.

The things I checked all hold:

- The tree-id sort rule (a subtree's name compares as if it ended in `/`; a gitlink compares as a plain name).
- C-quoting for `hash-object --stdin-paths`.
- `ls-files -s -t` parsing.
- Self-filtered `.gitattributes` swaps, which the re-checkout round trip catches.
- Both `except BaseException` put-back paths in `_do_build_command`.

C4 is red→green, and its log shows the base fails with AssertionError, not ImportError. T3's one red, `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, is the pre-existing publisher PATH red that the brief puts out of scope. `test_render_then_slice` runs that same suite on the rendered tree.

Findings (all P3, advisory, none blocking):

- template/src/pdca_harness/sweep.py:376-377 — The order changed from `clean` then `reset --hard` to `_checkout(HEAD)` then `clean`, and `or` short-circuits. A lane whose HEAD is unborn or unreadable is now not cleaned at all; the old order cleaned it first. Such a lane keeps its full build footprint on every sweep, reported as "clean/reset failed (left as is)". Skipping `clean` is correct when `_lane_git_dir` fails (a redirected lane must run no git). But for a valid git dir with an unresolvable HEAD, `clean -ffdxq` would still be safe and would free the disk the sweep exists to free. This is a small fail-closed regression in what the sweep reclaims, not a safety issue. Worth a follow-up issue if lanes with a broken HEAD turn out to be common.
- template/src/pdca_harness/worktree.py:345, :232, :319 (and :903 in `reattach`) — One `_reset` validates the lane git dir three times: in `_reset`, again in `detach_at` and again in `_checkout`. Each check reads three files and spawns two git processes (`rev-parse` in the primary and in the lane). Do's launch adds `attached()` and `head()` (leaves.py, `_do_build_command`), and each validates again. A simpler shape is to validate once in the caller and pass `gitdir` down to `detach_at` and `_checkout` (the `_x(wt, ..., gitdir=None)` pattern). This is cheap next to the full-base hash, so it is a cleanup, not a defect.
- template/src/pdca_harness/worktree.py:425 — `_not_as_checked_out` spawns one `git cat-file --filters --path=… <oid>` per file that a checkout filter rewrites. Docs 04 already states this cost. In a repository where every file goes through `eol=crlf`, `core.autocrlf` or LFS, a single `git cat-file --batch --filters` process (`<oid> <path>` per input line) would do the round trip in one process instead of N. It would read the same private object directory and give the same result. This is an efficiency cleanup only.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm that merged or closed/rejected work does not supersede this spec by affected path — the success criteria are testable, but the per-path history check found only the synthetic base and the packet records lineage, not a complete prior-art search (`brief.md:9`, `brief.md:34`).
- [ ] C5 Causal adequacy — Make the sweep verify the commit tree it leaves or refuse — it reports success after checkout and clean without checking what came from the writable shared object store, so the proposed invariant does not hold on every named path (`template/src/pdca_harness/sweep.py:376`, `template/src/pdca_harness/worktree.py:434`).
- [ ] T3 Runtime — Decide whether to require a clean full-suite rerun on the gate host — the rendered and offline jobs both stopped on the out-of-scope publisher PATH mismatch, which passed in isolation on both local legs. The 45 worktree and sweep tests passed locally (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`).
- [ ] T5 Judgment — Restore a held lane on every pre-launch failure — an injected filesystem error in the shared Do PATH-shim setup produced zero builder calls but left HEAD detached and the lane holding the base files instead of the held branch’s files (`template/src/pdca_harness/leaves.py:4602`, `template/src/pdca_harness/leaves.py:4632`, `template/src/pdca_harness/guard.py:60`).
- [ ] Validation — fitness-to-purpose — Decide whether the resulting lane-integrity guarantee and the documented cost of full checkout and hashing fit the intended rollout — the local filtered-checkout guard confirms compatibility on its fixture, while the in-scope sweep and refusal gaps still need resolution (`template/tests/test_gate_input_integrity.py:591`, `docs/04-do.md:509`).
- [ ] **A binary hunk in patch.diff reaches the gate with bytes taken from the shared object store.** Affected: `template/src/pdca_harness/worktree.py:728` (`rebuild_for_gate`), `:793` (`stage`), `:1051` (`_overflow_create`) and `:1110` (`for_publish`). Each runs a plain `git apply`. For a `GIT binary patch` with a full index line, git's `apply_binary` reads the postimage straight from the object store whenever that id is present, and does not hash it. `_not_base` (`:434`) proves only the base, and it runs *before* the apply. Concrete case:
- [ ] **A planted rebase state survives every driver reset, and git's own suggested recovery then moves `main`.** `_LANE_STATE` (`worktree.py:250-251`) lists `ORIG_HEAD` / `MERGE_*` / `CHERRY_PICK_HEAD` / `REVERT_HEAD`, but not `rebase-merge/`, `rebase-apply/`, `REBASE_HEAD` or `sequencer/`. So `_checkout` (`:308`) leaves them. The brief's row "other in-progress files → ignored and removed; no ref … moves" covers them. The patch's own "your own `git reset --hard` in what pdca try staged" leg also counts a human's porcelain in the staged tree as in scope. Concrete case:
- [ ] **Files planted under a submodule (gitlink) path are gated.** `_not_base` skips `160000` entries (`worktree.py:476`; its docstring at `:449` says "Not read: a submodule's files"). `clean -ffdxq` does not go into a path the index holds as a gitlink. Concrete case: the base has a gitlink at `vendor/lib`, and the builder writes `vendor/lib/lib.py` (`OK = True`) in its lane. `for_gate` and `stage` both return a tree that still holds that file.
- [ ] **The tracker record was not provided, so the "ignored context" check could not be done.** `notes.json` and `sources/` are missing from the bundle. The brief's main justifications come from outside the target: "Human-ruled constraints (v5–v7 §9)", "v7 Check reproduced red-to-green …", and "v7 build-notes 'Read this first' 2". None of these can be checked against the thread. A human should confirm that the four human-ruled constraints (keep `objects/` writable; filter-normalised match only via a private object dir; stale-file list from the previous HEAD tree; a refused launch leaves a held lane whole) are quoted faithfully.
- [ ] **The reuse artifacts are not on the target branch.** The brief says "start from … `results/issue_1030/iteration-v7/patch.diff`" and "`iteration-v7/test_builder_sandbox_claude.py`", and cites `results/issue_1030/iteration-v7/SUMMARY.md` as evidence. Searching the target for `results/issue_1030/**` returns no files. Do must be told where these files live (the harness instance? which path?), or the Reuse clause cannot be followed and the "Fix the v7 P2 and the two v7 §6 items" instruction has no checkable referent.
- [ ] **The claim that the sweep moves refs is wrong, so one Refs sub-assertion is not red on base.** The Defect bullet lists the sweep (`sweep.py:367-368`) among the resets that "move or create that branch". The sweep actually runs `reset --hard` **with no commit** (`sweep.py:368`), which resets to HEAD and cannot move a branch to the base. On an unborn `refs/heads/<new>`, it fails instead of creating the branch. Each Refs cell runs "the gate read, the next Do's `ensure`, the sweep and a put-back". So the cell as a whole is red only because of `for_gate`/`ensure`, and the sweep leg passes on `main`. Two fixes are needed. Correct the defect framing for the sweep: its real risk is honouring the index, sparse patterns and links, not moving refs. And mark the sweep leg in Falsifiability as a guard rather than a red leg, the same way the brief already treats the stale-file cell.
- [ ] **The base, the citations and the falsifiability base disagree.** The target is "`main` @ `0304352`", and every `leaves.py` citation (`:3912`, `:4055`, `:4067`, `:4092`) is a `main` line. Yet the Ordering note says #920 "rewrite[s] the Do launch block in `leaves.py`", and Falsifiability reverts "on `main` plus #920". `dependency-state.json` shows #920 as COMPLETE, but the brief still calls it "(PR #1051, open)". If #920 lands first, the cited launch-block lines will be wrong. The brief should state which tree Do builds on (main, or main+#920 via `$PDCA_VERIFY_BASE`), and either refresh the citations or mark them "on `0304352`, pre-#920".
- [ ] **The scope is several logical fixes, not one.** The invariant is "over every lane-git call site", and the brief itself concedes: "The self-test fails by design: no single module can satisfy this". The in-scope list combines at least four separately-falsifiable changes:
- [ ] **The overflow tree is not tampered with in any cell.** The invariant names "overflow" among the gate reads, and `_overflow_create` (`worktree.py:535`) is in scope. But the object-swap cells cover only `for_gate`, `stage` and `for_publish`, and no cell sets a foreign owner stamp with `cfg.overflow > 0`. That leaves the `worktree add` + `apply` path in a fresh overflow tree untested (`for_gate` at `worktree.py:658-659` routes into it). Add one object-swap cell through the overflow branch, or drop overflow from the invariant.
- [ ] **Two citations are slightly off.** The "default-branch fallback" is at `worktree.py:123` (`… else cfg.default_branch`), not `:124`, which is the stacking comment. Also, `_invoke_leaf_resilient` (`leaves.py:837`), which the test monkeypatches, is not in the Citations list. These are minor, but Do is told to cite `path:line` exactly.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the sweep verify the commit tree it leaves or refuse — it reports success after checkout and clean without checking what came from the writable shared object store, so the proposed invariant does not hold on every named path (`template/src/pdca_harness/sweep.py:376`, `template/src/pdca_harness/worktree.py:434`).; T3 Runtime — Decide whether to require a clean full-suite rerun on the gate host — the rendered and offline jobs both stopped on the out-of-scope publisher PATH mismatch, which passed in isolation on both local legs. The 45 worktree and sweep tests passed locally (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`).; T5 Judgment — Restore a held lane on every pre-launch failure — an injected filesystem error in the shared Do PATH-shim setup produced zero builder calls but left HEAD detached and the lane holding the base files instead of the held branch’s files (`template/src/pdca_harness/leaves.py:4602`, `template/src/pdca_harness/leaves.py:4632`, `template/src/pdca_harness/guard.py:60`).; **A binary hunk in patch.diff reaches the gate with bytes taken from the shared object store.** Affected: `template/src/pdca_harness/worktree.py:728` (`rebuild_for_gate`), `:793` (`stage`), `:1051` (`_overflow_create`) and `:1110` (`for_publish`). Each runs a plain `git apply`. For a `GIT binary patch` with a full index line, git's `apply_binary` reads the postimage straight from the object store whenever that id is present, and does not hash it. `_not_base` (`:434`) proves only the base, and it runs *before* the apply. Concrete case:; **A planted rebase state survives every driver reset, and git's own suggested recovery then moves `main`.** `_LANE_STATE` (`worktree.py:250-251`) lists `ORIG_HEAD` / `MERGE_*` / `CHERRY_PICK_HEAD` / `REVERT_HEAD`, but not `rebase-merge/`, `rebase-apply/`, `REBASE_HEAD` or `sequencer/`. So `_checkout` (`:308`) leaves them. The brief's row "other in-progress files → ignored and removed; no ref … moves" covers them. The patch's own "your own `git reset --hard` in what pdca try staged" leg also counts a human's porcelain in the staged tree as in scope. Concrete case:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
