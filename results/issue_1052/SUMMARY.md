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

Review of #1052, which makes the driver reconstruct and verify Git lane inputs before trusting them and restores a held branch when Do never launches its builder.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable failures for moved refs, unverified checkout bytes and refused launches, with positive controls for legitimate filtered files and held branches (`brief.md:8`, `brief.md:16`, `brief.md:24`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and tests retained, real-Git cells reproduced ref movement and incorrect checkout bytes by assertion (`template/tests/test_gate_input_integrity.py:597`, `template/tests/test_gate_input_integrity.py:1342`, `gate-logs/C4-verify.log:2268`). |
| C3 Change | PASS | The change stays on deterministic lane preparation, launch bookkeeping and the pre-archive lane check. It changes neither builder grants nor STOP authority (`template/src/pdca_harness/worktree.py:470`, `template/src/pdca_harness/leaves.py:5011`, `template/src/pdca_harness/leaves.py:5371`). |
| C4 Verification (red→green) | PASS | The two named suites went from 121 assertion failures plus one separate mock error to no failures after stash pop (167 tests reported, 14 local scope skips). The frozen green leg reports both suites OK without skips (`gate-logs/C4-verify.log:121`, `gate-logs/C4-verify.log:126`, `gate-logs/C4-verify.log:2269`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Apply the agreed `config.worktree` refusal consistently. Both fresh overflow and pre-push reads returned patched trees carrying a copied non-sparse setting, although the reusable lane refuses it and the docs put both reads under that policy (`template/src/pdca_harness/worktree.py:224`, `template/src/pdca_harness/worktree.py:1413`, `template/src/pdca_harness/worktree.py:1473`, `docs/04-do.md:502`). |
| T1 Structure | PASS | Sweep holds the lane lock before mutation, and the gate keeps it through reconstruction and command execution when supplied a hold stack. A failed put-back cannot attach a branch before checkout and verification finish (`template/src/pdca_harness/sweep.py:362`, `template/src/pdca_harness/worktree.py:1244`, `template/src/pdca_harness/worktree.py:1549`). |
| T2 Shape | PASS | Independent docs lint, the 72-page render and link audit, both base-source doc checkers and their six tests passed. The shipped sweep comment was updated in the template (`gate-logs/host-ci-docs.log:15`, `template/pdca.toml.jinja:227`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean host-parity rerun before relying on broad runtime coverage. Both frozen jobs hit the out-of-scope publisher PATH mismatch. Both local reruns hit an installed-bwrap trust check that also fails before the patch (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The Check gate found the PR draft absent by design. The required substantive audit of both contribution artifacts runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Restore the held branch when a valid GNU `env` option form names a missing interpreter. With `-S --` or `--split-string=`, actual Do left HEAD detached, and interactive Do returned normally even though the interpreter never started (`template/src/pdca_harness/leaves.py:988`, `template/src/pdca_harness/leaves.py:1001`, `template/tests/test_gate_input_integrity.py:1096`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the lane guarantees, after the two implementation gaps are addressed, are sufficient for the next confinement slice. Confirm prior art by affected path before sign-off, since the disposable checkout cannot establish whether merged or rejected work already covers these paths (`brief.md:108`, `docs/04-do.md:649`). |

Evidence and limits

- **C5.** I drove the real overflow gate read and pre-push materializer with an ordinary `user.name` copied from the primary checkout. Both returned patched content and both retained the copied setting. The existing copied-setting test exercises the reusable gate and `try`, but not overflow or pre-push (`template/tests/test_gate_input_integrity.py:2016`). The production import evidence was independently confirmed at `template/tests/test_gate_input_integrity.py:82` and by executing the real driver and worktree calls (`gate-logs/C5-prod-path.log:10`).
- **T5.** In the held-lane fixture, the direct script invocation exited 127 with `env` naming the absent interpreter for each form. Through `driver.advance`, plain `-S` raised `FileNotFoundError` and restored the branch. Both uncovered forms instead left the lane detached, with `LeafError` headless and a normal return interactive. This is a missed case in the selected preflight approach, not a proposal to infer launch status from exit 127.
- **Tooling.** The one unrelated red-leg error was the reviewer-target test mocking a symbol absent from the base (`template/tests/test_driver_slice.py:303`, `gate-logs/C4-verify.log:253`). The sandbox has no usable `systemd-run --user --scope` bus, so the local focused run exercised the unwrapped and portable-wrapper cells and skipped the real scope subtests. The frozen focused run reports no scope skips. Copier ran locally through its installed Python, but the synthetic checkout has no release tags. The frozen run shows update-compat cases running (`template/tests/test_gate_input_integrity.py:1075`, `template/tests/test_update_compat.py:247`, `gate-logs/T3-suite.log:71`). The publisher PATH test passed in isolation locally with and without the patch.
- **Prior art.** I ran `git log --all -- <path>` separately for all nine affected paths. The eight existing files showed only the single synthetic base commit, and the new test had no history. The brief records the prior #1030 and #1052 decisions, but the supplied target has no remote or tracker history to verify a merged and closed/rejected search for those paths (`brief.md:36`, `brief.md:162`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1052, round 6 (the three round-5 rulings)

I tried to refute the evidence, the three round-5 fixes and the gate verdict. One refutation holds, a P3 gap against ruling 1's wording. The other attacks failed, and each is listed below with what was tried.

## Refutation

- NEEDS-HUMAN [impl] — **Ruling 1 is done for interactive Do only. A headless "normal return" with no builder started still leaves a held lane detached.** The ruling says: "when the builder never started, a normal return is a refused launch too … report it as a failed launch, not exit 0."
  - **What the patch does.** The interactive branch raises when the probe never ran (`template/src/pdca_harness/leaves.py:819-831`). The headless branch drops `started()`'s `False` and fails only on a non-zero wrapper exit (`leaves.py:853-870`). The `_exec_watched` docstring says as much: it relies on `systemd-run` exiting 1 (`leaves.py:901-904`).
  - **Concrete case, reproduced on `$PDCA_TARGET`.** I copied `test_a_wrapper_that_exits_before_the_probe_puts_it_back` (`template/tests/test_gate_input_integrity.py:1168`) and changed the wrapper to `["sh","-c","exit 0","wrapper"]`, headless.
    - `driver.advance` returns with no exception.
    - Do prints "the builder exited 0 but left no patch.diff" (`leaves.py:3714`).
    - `_lane_head()` is `(1, '')`, so the lane is still detached. `_on_its_branch` fails, and the marker shows the builder never ran.
    - The interactive subcase of the same script passes (`LeafError(0)`, lane back on `lane-own`).
  - **Docs over-claim.** `docs/07-crosscutting.md:694-695` says "so does a wrapper that exits before it runs the probe, interactive or not". `docs/04-do.md:369-372` says "A wrapper that fails before it runs the probe fails the Do with its own exit". Both hold only for a non-zero exit.
  - **Severity P3.** The one wrapper that `_memory_cap_prefix` builds (`leaves.py:322-350`) is `systemd-run --user --scope`, which exits 1 whenever it runs nothing. So this cannot happen with the shipped config.
  - **Fix.** Record the probe's `False` in the headless branch and raise `LeafError` whatever `rc` is, as at `:825-831`. Or, in `_do_build_launch`, treat `err is None and not run.get("spawned")` as a failed launch. Add the exit-0 subcases (headless and interactive) to the cell at `:1168`. Or narrow the two doc sentences to a non-zero exit and settle the rest with a follow-up issue (rubric: a P3 gets a follow-up issue).

## Attempts that did not refute

- **Evidence.**
  - I re-ran `tests.test_gate_input_integrity` on `$PDCA_TARGET` (git 2.53, Python 3.14, a working `systemd-run --user --scope`): 49 tests OK, no subtest skipped.
  - In `gate-logs/C4-verify.log` the red leg fails all three round-5 cells: `…env_interpreter_is_not_there…` 24 subtests, `…wrapper_that_exits_before_the_probe…` 2, `…config_worktree_git_copied…` 1. The green guard `…env_interpreter_is_there_starts` is not red.
  - Caveat: C4's red leg reverts to base, not to the round-4 code, so it does not by itself show these cells separate round 5 from round 4. Reading each assertion against the round-4 behaviour each ruling describes, they would:
    - round 4 raised `LeafError(127)` where the cell asserts `FileNotFoundError` naming the interpreter (`test_gate_input_integrity.py:1133-1134`);
    - round 4 returned normally where the cell asserts `LeafError` rc 42 (`:1191-1192`);
    - round 4 accepted the copied `user.name` where the cell asserts a refusal naming the lane's `config.worktree` (`:2007-2009`).
  - I could not run the round-4 code here.
- **Ruling 2, the `#!/usr/bin/env` check** (`leaves.py:950-1011`, called at `:788-797`). Each of these is judged right, or not judged as the docs list (`docs/04-do.md:669-677`):
  - a CR at the end of the line;
  - a tab between `env` and `X`;
  - `-S`, `-Snode`, and `NAME=` before `X`;
  - a NUL in the line;
  - an `X` that is a directory or a broken link (env fails there too);
  - relative or empty `PATH` entries (joined to `workdir`, as `Popen`'s child resolves them after `chdir`);
  - a FIFO at the script path (`O_NONBLOCK`, not `S_ISREG`, so not judged).

  A nested trampoline also starts and counts as spawned: `#!/usr/bin/env X`, where `X` is itself a script whose `#!` interpreter is missing. That falls under "Any other trampoline starts" (`docs/04-do.md:671`), so it is no new hole.
- **Ruling 3** (`template/src/pdca_harness/worktree.py:224-238`, `_settings` at `leaves.py:4224`). Every one of these is refused or makes git itself fail, so nothing leaks through:
  - a BOM;
  - a header and a key on one line;
  - `[core "x"]` and `[core.sparsecheckout]`;
  - `[include] path`;
  - a lone `\r` or `\v`;
  - a symlinked `config.worktree`.

  git 2.53 ignores a builder-written `<lane gitdir>/info/attributes` and reads only the common one (checked in scratch), so that is no new lane-state input. The flip of the copied `user.name` cell matches the ruling. Nothing is exempted for keys copied from the primary.
- **Verdict / T3.**
  - The T3 red is `PublisherLeafEnvironment` PATH (`gate-logs/T3-suite.log:1466`, `:3495`). `test_render_then_slice` (`:83-87`) is red for the same test inside the rendered run.
  - It reproduces with the base `leaves.py`, `progress.py`, `sweep.py` and `worktree.py` swapped in (scratch copy), so it predates this patch and is the out-of-scope red the brief names.
  - The `test_driver_slice.py` red-leg error (`C4-verify.log:240`) only mocks a new symbol; it makes no falsifiability claim.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1052 (round 6)

Scope: the three round-5 rebuild items: the interactive wrapper that exits before the probe, the `#!/usr/bin/env` resolution, and the `config.worktree` refusal with no exception for copied settings. I read them against `$PDCA_TARGET`, and checked how each one interacts with the earlier rounds' launch and put-back code. Per the rubric, earlier P3 items, DCO and metadata are not raised again.

## Findings

- NEEDS-HUMAN [impl] — **A headless Do whose memory wrapper exits 0 without running the probe is still taken for a launch that went normally** (`template/src/pdca_harness/leaves.py:853-859`, `:4845-4854`; `template/src/pdca_harness/progress.py:250-261`). Round-5 item 1 says: "when the builder never started, a normal return is a refused launch too". The fix is applied only in the interactive branch (`leaves.py:819`, `:825-831`, which raises `LeafError` when `started()` returns False).
  - In the headless branch, `started()` is passed to `run_with_heartbeat` as `on_spawn`, and its `False` return is dropped. So the "never started" case is caught only because the wrapper exits non-zero (`:859`). The `_exec_watched` docstring (`:902-903`) relies on the same assumption: `systemd-run` exits 1.
  - A wrapper that exits 0 before the probe would make `_invoke` return normally with `run["spawned"]` unset. `_do_build_command`'s put-back runs only under `except BaseException` (`:4847-4853`), so the held lane stays detached and Do goes on as if the builder had run.
  - The in-tree wrapper (`systemd-run`) does exit non-zero in that case, so this is P3 in practice. But the ruling is stated generally, and the new cell (`template/tests/test_gate_input_integrity.py:1168-1194`, `exit 42`) cannot show the gap.
  - Simplest fix: handle it in one place for both branches. Either raise the same `LeafError` in `_invoke` when the watched `started` returned False, whatever `rc` is, or have `_do_build_command` treat a normal return with `not run.get("spawned")` as a refused launch. Add an `sh -c 'exit 0'` wrapper subcase to the cell.

- (P3, no action required) **`_env_shebang_missing` matches the kernel's shebang behaviour and fails safe** (`template/src/pdca_harness/leaves.py:950-1011`):
  - It finds the command the way `Popen` would: from `os.get_exec_path(run_env)`, with relative entries taken from `workdir`.
  - On Linux it takes everything after `env` as one word unless that word starts with `-S`, and it returns None, so the launch goes ahead as before, for anything it cannot be sure of (`-i`/`-u`/`-C`/`-P`, `PATH=`, quoting, a file that is not a regular file, a line cut off at 256 bytes).
  - It never raises, because every path is under `except (OSError, ValueError)`.
  - The Linux-only subcases (`sh -e`, `sh\r`) in `test_gate_input_integrity.py:1112-1113` pin this down. No defect found.

- (no action) **`_lane_settings_ok` now enforces the round-4 ruling as written** (`template/src/pdca_harness/worktree.py:224-238`). It reuses `leaves._settings` / `_small_file`, so no reader is duplicated. `_added_refused` (`worktree.py:241-260`) gives the copied-from-main case its own refusal text, which names the file. The `git_copy` / `_inert` copied-settings leg that is still in `leaves.py:4247-4258` belongs to #1029's after-builder check (`:4577`), not to this lane check, so it is not dead code left behind by the patch.

- (no action, gate adjudication) **Both T3 reds come from the publisher PATH test the brief puts out of scope**:
  - `gate-logs/T3-suite.log:1466` and `:3495` are `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, failing on `['PATH']`.
  - The root suite's `test_render_then_slice` (`:83`) fails on the rendered instance's suite. The excerpt there shows the same run (3454 tests, 1 failure at `:1487-1489`).
  - No new test in `test_gate_input_integrity.py` appears among the failures.

Otherwise both lenses are clean for this round's changes. No new duplicated logic, no resource leaks (`_exec_watched` closes both pipe ends in `finally`, and `run_with_heartbeat` kills and waits for the child when `on_spawn` raises), and no hot-path cost beyond one read of up to 256 bytes per Do launch.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Apply the agreed `config.worktree` refusal consistently. Both fresh overflow and pre-push reads returned patched trees carrying a copied non-sparse setting, although the reusable lane refuses it and the docs put both reads under that policy (`template/src/pdca_harness/worktree.py:224`, `template/src/pdca_harness/worktree.py:1413`, `template/src/pdca_harness/worktree.py:1473`, `docs/04-do.md:502`).
- [x] T3 Runtime — Decide whether to require a clean host-parity rerun before relying on broad runtime coverage. Both frozen jobs hit the out-of-scope publisher PATH mismatch. Both local reruns hit an installed-bwrap trust check that also fails before the patch (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] T5 Judgment — Restore the held branch when a valid GNU `env` option form names a missing interpreter. With `-S --` or `--split-string=`, actual Do left HEAD detached, and interactive Do returned normally even though the interpreter never started (`template/src/pdca_harness/leaves.py:988`, `template/src/pdca_harness/leaves.py:1001`, `template/tests/test_gate_input_integrity.py:1096`).
- [x] Validation — fitness-to-purpose — Decide whether the lane guarantees, after the two implementation gaps are addressed, are sufficient for the next confinement slice. Confirm prior art by affected path before sign-off, since the disposable checkout cannot establish whether merged or rejected work already covers these paths (`brief.md:108`, `docs/04-do.md:649`).
- [x] **Ruling 1 is done for interactive Do only. A headless "normal return" with no builder started still leaves a held lane detached.** The ruling says: "when the builder never started, a normal return is a refused launch too … report it as a failed launch, not exit 0."
- [x] **A headless Do whose memory wrapper exits 0 without running the probe is still taken for a launch that went normally** (`template/src/pdca_harness/leaves.py:853-859`, `:4845-4854`; `template/src/pdca_harness/progress.py:250-261`). Round-5 item 1 says: "when the builder never started, a normal return is a refused launch too". The fix is applied only in the interactive branch (`leaves.py:819`, `:825-831`, which raises `LeafError` when `started()` returns False).
- [x] **The tracker record was not provided, so the "ignored context" check could not be done.** `notes.json` and `sources/` are missing from the bundle. The brief's main justifications come from outside the target: "Human-ruled constraints (v5–v7 §9)", "v7 Check reproduced red-to-green …", and "v7 build-notes 'Read this first' 2". None of these can be checked against the thread. A human should confirm that the four human-ruled constraints (keep `objects/` writable; filter-normalised match only via a private object dir; stale-file list from the previous HEAD tree; a refused launch leaves a held lane whole) are quoted faithfully.
- [x] **The reuse artifacts are not on the target branch.** The brief says "start from … `results/issue_1030/iteration-v7/patch.diff`" and "`iteration-v7/test_builder_sandbox_claude.py`", and cites `results/issue_1030/iteration-v7/SUMMARY.md` as evidence. Searching the target for `results/issue_1030/**` returns no files. Do must be told where these files live (the harness instance? which path?), or the Reuse clause cannot be followed and the "Fix the v7 P2 and the two v7 §6 items" instruction has no checkable referent.
- [x] **The claim that the sweep moves refs is wrong, so one Refs sub-assertion is not red on base.** The Defect bullet lists the sweep (`sweep.py:367-368`) among the resets that "move or create that branch". The sweep actually runs `reset --hard` **with no commit** (`sweep.py:368`), which resets to HEAD and cannot move a branch to the base. On an unborn `refs/heads/<new>`, it fails instead of creating the branch. Each Refs cell runs "the gate read, the next Do's `ensure`, the sweep and a put-back". So the cell as a whole is red only because of `for_gate`/`ensure`, and the sweep leg passes on `main`. Two fixes are needed. Correct the defect framing for the sweep: its real risk is honouring the index, sparse patterns and links, not moving refs. And mark the sweep leg in Falsifiability as a guard rather than a red leg, the same way the brief already treats the stale-file cell.
- [x] **The base, the citations and the falsifiability base disagree.** The target is "`main` @ `0304352`", and every `leaves.py` citation (`:3912`, `:4055`, `:4067`, `:4092`) is a `main` line. Yet the Ordering note says #920 "rewrite[s] the Do launch block in `leaves.py`", and Falsifiability reverts "on `main` plus #920". `dependency-state.json` shows #920 as COMPLETE, but the brief still calls it "(PR #1051, open)". If #920 lands first, the cited launch-block lines will be wrong. The brief should state which tree Do builds on (main, or main+#920 via `$PDCA_VERIFY_BASE`), and either refresh the citations or mark them "on `0304352`, pre-#920".
- [x] **The scope is several logical fixes, not one.** The invariant is "over every lane-git call site", and the brief itself concedes: "The self-test fails by design: no single module can satisfy this". The in-scope list combines at least four separately-falsifiable changes:
- [x] **The overflow tree is not tampered with in any cell.** The invariant names "overflow" among the gate reads, and `_overflow_create` (`worktree.py:535`) is in scope. But the object-swap cells cover only `for_gate`, `stage` and `for_publish`, and no cell sets a foreign owner stamp with `cfg.overflow > 0`. That leaves the `worktree add` + `apply` path in a fresh overflow tree untested (`for_gate` at `worktree.py:658-659` routes into it). Add one object-swap cell through the overflow branch, or drop overflow from the invariant.
- [x] **Two citations are slightly off.** The "default-branch fallback" is at `worktree.py:123` (`… else cfg.default_branch`), not `:124`, which is the stacking comment. Also, `_invoke_leaf_resilient` (`leaves.py:837`), which the test monkeypatches, is not in the Citations list. These are minor, but Do is told to cite `path:line` exactly.
- [x] size backstop — this slice is behaving oversized: patch is 271 KB (threshold 125 KB); 5 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (issue_1052 r6 C5): apply the `config.worktree` refusal to the fresh overflow (`_overflow_create`) and pre-push (`for_publish`) trees too, or narrow `docs/04-do.md:502` to the reusable lane.
- Follow-up (issue_1052 r6 T5): `_env_shebang_missing` misses the GNU `env -S --` and `--split-string=` forms; a missing interpreter there leaves a held lane detached.
- Follow-up (issue_1052 r6 adversary/code-review, P3): headless Do whose wrapper exits 0 before the probe returns normally and leaves the held lane detached; raise as the interactive branch does, and add the exit-0 subcases to the cell at `test_gate_input_integrity.py:1168`.
- Follow-up (issue_1052 r6 docs): `docs/07-crosscutting.md:694-695` and `docs/04-do.md:369-372` over-claim "a wrapper that exits before the probe" coverage (true only for a non-zero exit); narrow or fix with the item above.
