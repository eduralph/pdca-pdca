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

Review #1052, which makes the PDCA driver verify builder-writable lane state before Git operations and restore a held lane when its builder never starts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected file path against merged history and closed or rejected work — the brief makes the behavior falsifiable, but the path search returned only the synthetic base commit, with no remote or frozen prior-art record (`brief.md:65`, `brief.md:151`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, six launch subcases failed against the pre-fix tree. The frozen red leg separately shows a killed driver's lane settings being honored and an unsafe retry changing a shared ref (`template/tests/test_gate_input_integrity.py:1060`, `gate-logs/C4-verify.log:1115`, `gate-logs/C4-verify.log:1496`). |
| C3 Change | PASS | The changes address one lane-integrity contract across reset, gate reconstruction, sweep and Do. They add no permission grant or publish/accept transition (`template/src/pdca_harness/worktree.py:454`, `template/src/pdca_harness/worktree.py:993`, `template/src/pdca_harness/sweep.py:362`, `template/src/pdca_harness/leaves.py:4893`). |
| C4 Verification (red→green) | PASS | After restoring the patch, the corresponding six local launch subcases passed. The local user scope bus was unavailable, but the frozen gate exercised real `systemd-run` on red and ran all 46 regression tests without skips on green. This verifies the asserted cases, not the additional wrapper failure in T5 (`template/tests/test_gate_input_integrity.py:1072`, `gate-logs/C4-verify.log:126`, `gate-logs/C4-verify.log:526`, `gate-logs/C4-verify.log:1840`). |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether to retain the exception for non-sparse settings copied from the primary checkout — the local `user.name` guard passed through Do, gate and sweep, so the patch does not implement the round-4 sparse-only wording. Matching setting text is weaker than establishing the same effective config in the lane (`brief.md:154`, `template/src/pdca_harness/worktree.py:237`, `template/tests/test_gate_input_integrity.py:1883`). |
| T1 Structure | PASS | Lane reconstruction and sweep use deterministic plumbing under the existing lane lock, and the sweep invalidates ownership if a partial checkout changed the tree (`template/src/pdca_harness/leaves.py:2658`, `template/src/pdca_harness/worktree.py:425`, `template/src/pdca_harness/sweep.py:362`, `template/src/pdca_harness/sweep.py:388`). |
| T2 Shape | PASS | Both frozen docs checks were green. Local reruns also passed lint, the 72-page render and link audit, six checker tests, the relative-link scan and the ADR index scan (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean full-suite rerun on the gate host — the rendered and offline jobs both failed only on the interactive Claude publisher's PATH comparison, which passed in isolation locally before and after the patch. The frozen evidence does not establish a patch regression or a green suite (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`). |
| T4 Contribution | N/A | The check ran before the contribution artifacts were drafted by design. The substantive audit reruns at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Restore the held lane when the interactive memory wrapper exits before running the probe. With a launcher exiting 42, headless Do raised and restored the branch, but interactive Do reported exit 0 and left the lane detached. The actual `systemd-run` bus failure showed the same split when selected as the wrapper (`template/src/pdca_harness/leaves.py:803`, `template/src/pdca_harness/leaves.py:901`, `template/src/pdca_harness/leaves.py:4747`, `docs/04-do.md:368`, `review-tmp/wrapper-preexec.log:2`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this lane-only guarantee is sufficient for the planned write grant — the documented gaps still include shared-object liveness, submodule contents and operator Git outside the driver (`docs/04-do.md:631`, `docs/04-do.md:675`, `docs/04-do.md:685`). |

The disposable checkout matched the patch and was restored after the red run. The new regression file imports production modules directly, corroborating the frozen production-path scan (`template/tests/test_gate_input_integrity.py:79`, `gate-logs/C5-prod-path.log:10`). The auxiliary driver-slice red includes a missing-mock-target error, so it was not counted as behavioral evidence (`gate-logs/C4-verify.log:240`). For the lane-integrity security cases and full-suite results, this review used the frozen logs rather than independently recreating those cases.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1052 (round 5: rebuild for the three round-4 findings)

Scope: the three round-4 findings the human ruled on (config.worktree after a killed driver, a lane check between builder retries, a wrapped command that never starts). I read the target at `$PDCA_TARGET` with the patch applied. I re-ran the evidence in this sandbox; my own commands were run with `TMPDIR` and copies kept inside this cwd.

## Refutations that landed

- NEEDS-HUMAN [human] — **A builder script whose `#!/usr/bin/env <interpreter>` names an interpreter that is not installed still counts as spawned, so the held lane is left detached instead of being put back on its branch.** The round-4 ruling was about "an executable whose interpreter is unavailable". The fix (`_EXEC_PROBE` / `_exec_watched`, `template/src/pdca_harness/leaves.py:859`, `:871`, `:895`) only sees the *first* exec. For a script starting `#!/usr/bin/env X`, the kernel runs `/usr/bin/env` and that exec succeeds. The probe's fd closes, `started()` calls `on_spawn`, and `run["spawned"]` is set (`leaves.py:4913-4917`). `env` then exits 127 without starting X. So `_do_build_command` skips `_put_back_branch` (`leaves.py:4750-4755`). The unwrapped spawn behaves the same way: `Popen` succeeds. npm-installed CLI launchers typically start with `#!/usr/bin/env node`, so this is the common real-world way an interpreter goes missing.
  - **The cell only uses a direct-path shebang.** `template/tests/test_gate_input_integrity.py:1070` writes `#!{tmp}/no-such-interpreter`, so its green does not cover the `env` form.
  - **Reproduction.** I ran a scratch copy of that cell with only the shebang changed to `#!/usr/bin/env no-such-interp-zzz`, against the production code. All 6 subtests failed (unwrapped, `env --` and real `systemd-run`, each headless and interactive). The first failure is `LeafError(127, …)`, or `None` for interactive, where `FileNotFoundError` was expected. With that assertion skipped, `_on_its_branch` fails with `(1, '') != (0, 'refs/heads/lane-own')`, so the lane is left detached. Calling `_exec_watched` directly gives `on_spawn called 1x, rc=127` both unwrapped and under `env --`.
  - **Severity.** No ref moves and the gated tree is not affected. The cost is the v5 ruling "a refused launch must not leave a reused lane changed from attached to detached", for the most common way a builder's interpreter goes missing. Other trampolines are the same class: a `#!/bin/sh` wrapper that runs `exec node …`, or a `bwrap … claude` argv whose inner command is missing.
  - **Why `[human]`.** Exec-probing cannot tell this case apart from a builder that ran and exited 127. Closing it needs a policy call:
    - (a) accept it as a residual: list it in docs 04 "What it still does not cover", and narrow the "a script whose `#!` interpreter is not there" wording at `docs/04-do.md:346`, `:366` and `docs/07-crosscutting.md:693` to say the *direct* `#!` interpreter; or
    - (b) resolve an `env` shebang's command on the run's `PATH` before the spawn (a narrow heuristic); or
    - (c) treat exit 127 before any stream output as "never started" (a broader heuristic).

  If (a) is chosen, the docs edit is builder work. Under the rubric's severity rule this reads as P3, so a follow-up issue number would settle it.

## Refutation attempts that did not land

- **Evidence (C4).** `gate-logs/C4-verify.log` shows all three round-4 cells red on the reverted base, each for the right reason:
  - the config.worktree cell: "the next Do ran the lane's filter";
  - the retry cell: `refs/heads/main` moved, "a branch moved through the lane";
  - the wrapped interpreter subtests: `LeafError(127|1, …)`, not `FileNotFoundError`.

  On base, the unwrapped subtests are red only because the round-2 put-back is missing, not because of this round's fix. I re-ran `test_gate_input_integrity` and `test_driver_slice` on the patched tree here: `Ran 164 tests … OK`. The original interpreter cell also passes here, including its real `systemd-run` legs. Each cell drives `driver.advance` / `sweep` / `for_gate` through the production modules; only `_invoke` (the spawn) or the builder is faked.
- **config.worktree check (`worktree.py:224`, `:275`).** I tried to make git see a filter where `leaves._settings` sees only sparse keys or `()`:
  - a key on the header's own line (`[filter "x"] smudge=…`);
  - a backslash continuation, including `\` before CRLF;
  - a bare CR, VT or FF, or a BOM at the start of a line;
  - a legacy dotted `[filter.x]` header;
  - `include.path` / `includeIf`;
  - a header left with no keys under it.

  Each either fails closed (`_config_lines` returns None, so `_inert` is False) or is kept as a setting, which refuses the lane. On git 2.53 I checked that a lane git dir's own `info/attributes` is not honoured (`info/` is shared), so it is not a second per-lane config channel. Every lane-git entry point I traced goes through `_lane_git_dir`: `attached`, `head`, `detach_at`, `_reset`, `reattach`, `sweep_lane` and `_reviewer_target` (`leaves.py:5275`, the `git archive` leg). `_git_hold_before_do` runs no git in the lane. A process the builder leaves running is a documented residual (`docs/04-do.md` "A process the builder leaves running"), so a race against an orphaned builder after a killed driver is not new.
- **Retry check (`leaves.py:4901`).** It runs before `hold.before_retry` and before attempt N is spawned. A HEAD put back with `settle=False` is settled by the final `_after_builder` in the `finally`. `_RetryHalt` refuses copy-in even though the second `_git_redirects` then finds nothing. With `spawned` ≥ 1, an attempt 2 that cannot start correctly gets no put-back. I found no ordering hole.
- **Probe mechanics.**
  - `-I` keeps a builder-planted `os.py` or `PYTHONPATH` in the lane cwd from loading into the probe.
  - The write end is non-inheritable before `execvp`, so the builder's children do not hold it open and EOF arrives on exec.
  - `_memory_cap_prefix` can only produce `systemd-run --user --scope`, which execs in place, so no forking wrapper can hold the pipe open and deadlock `started()`.
  - ENOEXEC and EACCES map to `OSError` / `PermissionError` the same way as an unwrapped `Popen`.
  - On a raise, `progress.run_with_heartbeat` kills and waits for the child.
- **The T3 red is not this patch's.** `test_leaf_workspace_admission.PublisherLeafEnvironment…(family='claude', interactive=True)` fails with `['PATH'] != []` on the patched tree. It fails identically on a copy with the patch's `template/src` reverse-applied. It is the out-of-scope publisher PATH red the brief names.

Verdict: no gate-integrity or ref-safety refutation of this round's three fixes. One fitness gap remains in fix 3 (the `env` shebang above), for the human to rule on.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1052 (round 5: the round-4 ruling's three fixes)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
Scope: the three implementation findings in the round-4 sign-off ruling (brief "Iteration 4 —
carry-forward"), which says to touch nothing else. Every `path:line` below is on the patched
target at `$PDCA_TARGET`.

## Findings

No correctness defect and no reuse or simplification change that is worth a round. Each ruled
fix is correct as built, and each has a cell that can fail.

- **Fix 1 (`config.worktree` smudge filter after a killed driver): correct.**
  `_lane_settings_ok` (`template/src/pdca_harness/worktree.py:224-244`) runs inside
  `_lane_git_dir` (`worktree.py:275`) before the first lane git (`:277`). It does not write
  its own parser. It reuses #1029's `leaves._settings` and `leaves._inert`
  (`template/src/pdca_harness/leaves.py:4126`, `:4149`) and the shared `_small_file` reader
  (`worktree.py:150`), as the ruling asks.
  - An unreadable, linked or oversized file reads as `"?"`. Then `_settings` is None and
    `_inert` is False, so the lane fails closed.
  - The comparison copy is taken from the primary's `--absolute-git-dir`, not from the
    `common` that `_lane_git_paths` already resolved. That is right: for a primary that is
    itself a linked worktree the two differ, so the extra `rev-parse` is not redundant.
  - Cells: `template/tests/test_gate_input_integrity.py:1782` (red) and `:1883` (the
    green guard for a copied file).
- **Fix 2 (lane re-check between retries): correct.** `prompt_for`
  (`leaves.py:4893-4906`) runs `_after_builder(..., settle=False)` before attempt N > 1.
  - The wrapper calls it after the backoff sleep and right before `_invoke`
    (`leaves.py:990`, after `:1029`), so there is no window between the check and the spawn.
  - `_RetryHalt` gets past the wrapper's `except Exception`. The `finally` at `:4937` then
    settles the launch record, because the HEAD was put back detached at `launched`.
  - The second `_git_redirects` pass in that `finally` is repeated work but harmless: the
    first pass already put things back, so it finds nothing new and prints no duplicate line.
  - Cell: `test_gate_input_integrity.py:542`. It drives the real retry wrapper, faking only
    `_invoke`, with a no-plant guard that must reach BUILT.
- **Fix 3 (wrapped command that never starts): correct.** `_exec_watched`
  (`leaves.py:870-913`) with `_EXEC_PROBE` (`:859-867`) replaces round 3's
  `shutil.which` preflight (`_command_or_raise` is gone).
  - Only the write end of the pipe is passed (`pass_fds`). The read end is not inheritable
    under PEP 446.
  - The probe clears close-on-exec before `execvp`, so EOF comes on a successful exec. A
    wrapper that dies before the probe runs yields no `+`, and the code reads that correctly
    as "never started".
  - `started()` blocks until exec, which is safe because the only wrapper is
    `systemd-run --user --scope` (`leaves.py:262`), which execs in place.
  - `run_with_heartbeat` kills and reaps the child and closes its pipes before re-raising
    (`template/src/pdca_harness/progress.py:250-261`).
  - Cell: `test_gate_input_integrity.py:1060`. It covers unwrapped, `env --` and real
    `systemd-run`, for both headless and interactive.
- **Out of scope here:** the P3 cleanups the ruling declined (a shared base-tree setup
  helper; passing a checked gitdir to `attached` / `head`, which would also save the repeated
  `_lane_git_dir` → `_lane_settings_ok` probing) are not raised again, per the rubric's
  Severity rule.
- **T3 red is not this diff's:** both suites fail on the same single test,
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`gate-logs/T3-suite.log:1466`, `:3495`). The root suite's `test_render_then_slice`
  failure (`:83`) is the rendered copy of that suite failing on the same test. The brief
  lists this as T3's pre-existing publisher PATH red, out of scope. The C4 gate passes, red
  before the fix and green after (`gate-logs/C4-verify.log`, last line).

The diff is clean on both lenses for this round's scope.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm prior art by affected file path against merged history and closed or rejected work — the brief makes the behavior falsifiable, but the path search returned only the synthetic base commit, with no remote or frozen prior-art record (`brief.md:65`, `brief.md:151`).
- [ ] C5 Causal adequacy — Decide whether to retain the exception for non-sparse settings copied from the primary checkout — the local `user.name` guard passed through Do, gate and sweep, so the patch does not implement the round-4 sparse-only wording. Matching setting text is weaker than establishing the same effective config in the lane (`brief.md:154`, `template/src/pdca_harness/worktree.py:237`, `template/tests/test_gate_input_integrity.py:1883`).
- [x] T3 Runtime — Decide whether to require a clean full-suite rerun on the gate host — the rendered and offline jobs both failed only on the interactive Claude publisher's PATH comparison, which passed in isolation locally before and after the patch. The frozen evidence does not establish a patch regression or a green suite (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`).
- [ ] T5 Judgment — Restore the held lane when the interactive memory wrapper exits before running the probe. With a launcher exiting 42, headless Do raised and restored the branch, but interactive Do reported exit 0 and left the lane detached. The actual `systemd-run` bus failure showed the same split when selected as the wrapper (`template/src/pdca_harness/leaves.py:803`, `template/src/pdca_harness/leaves.py:901`, `template/src/pdca_harness/leaves.py:4747`, `docs/04-do.md:368`, `review-tmp/wrapper-preexec.log:2`).
- [x] Validation — fitness-to-purpose — Decide whether this lane-only guarantee is sufficient for the planned write grant — the documented gaps still include shared-object liveness, submodule contents and operator Git outside the driver (`docs/04-do.md:631`, `docs/04-do.md:675`, `docs/04-do.md:685`).
- [ ] **A builder script whose `#!/usr/bin/env <interpreter>` names an interpreter that is not installed still counts as spawned, so the held lane is left detached instead of being put back on its branch.** The round-4 ruling was about "an executable whose interpreter is unavailable". The fix (`_EXEC_PROBE` / `_exec_watched`, `template/src/pdca_harness/leaves.py:859`, `:871`, `:895`) only sees the *first* exec. For a script starting `#!/usr/bin/env X`, the kernel runs `/usr/bin/env` and that exec succeeds. The probe's fd closes, `started()` calls `on_spawn`, and `run["spawned"]` is set (`leaves.py:4913-4917`). `env` then exits 127 without starting X. So `_do_build_command` skips `_put_back_branch` (`leaves.py:4750-4755`). The unwrapped spawn behaves the same way: `Popen` succeeds. npm-installed CLI launchers typically start with `#!/usr/bin/env node`, so this is the common real-world way an interpreter goes missing.
- [x] **The tracker record was not provided, so the "ignored context" check could not be done.** `notes.json` and `sources/` are missing from the bundle. The brief's main justifications come from outside the target: "Human-ruled constraints (v5–v7 §9)", "v7 Check reproduced red-to-green …", and "v7 build-notes 'Read this first' 2". None of these can be checked against the thread. A human should confirm that the four human-ruled constraints (keep `objects/` writable; filter-normalised match only via a private object dir; stale-file list from the previous HEAD tree; a refused launch leaves a held lane whole) are quoted faithfully.
- [x] **The reuse artifacts are not on the target branch.** The brief says "start from … `results/issue_1030/iteration-v7/patch.diff`" and "`iteration-v7/test_builder_sandbox_claude.py`", and cites `results/issue_1030/iteration-v7/SUMMARY.md` as evidence. Searching the target for `results/issue_1030/**` returns no files. Do must be told where these files live (the harness instance? which path?), or the Reuse clause cannot be followed and the "Fix the v7 P2 and the two v7 §6 items" instruction has no checkable referent.
- [x] **The claim that the sweep moves refs is wrong, so one Refs sub-assertion is not red on base.** The Defect bullet lists the sweep (`sweep.py:367-368`) among the resets that "move or create that branch". The sweep actually runs `reset --hard` **with no commit** (`sweep.py:368`), which resets to HEAD and cannot move a branch to the base. On an unborn `refs/heads/<new>`, it fails instead of creating the branch. Each Refs cell runs "the gate read, the next Do's `ensure`, the sweep and a put-back". So the cell as a whole is red only because of `for_gate`/`ensure`, and the sweep leg passes on `main`. Two fixes are needed. Correct the defect framing for the sweep: its real risk is honouring the index, sparse patterns and links, not moving refs. And mark the sweep leg in Falsifiability as a guard rather than a red leg, the same way the brief already treats the stale-file cell.
- [x] **The base, the citations and the falsifiability base disagree.** The target is "`main` @ `0304352`", and every `leaves.py` citation (`:3912`, `:4055`, `:4067`, `:4092`) is a `main` line. Yet the Ordering note says #920 "rewrite[s] the Do launch block in `leaves.py`", and Falsifiability reverts "on `main` plus #920". `dependency-state.json` shows #920 as COMPLETE, but the brief still calls it "(PR #1051, open)". If #920 lands first, the cited launch-block lines will be wrong. The brief should state which tree Do builds on (main, or main+#920 via `$PDCA_VERIFY_BASE`), and either refresh the citations or mark them "on `0304352`, pre-#920".
- [x] **The scope is several logical fixes, not one.** The invariant is "over every lane-git call site", and the brief itself concedes: "The self-test fails by design: no single module can satisfy this". The in-scope list combines at least four separately-falsifiable changes:
- [x] **The overflow tree is not tampered with in any cell.** The invariant names "overflow" among the gate reads, and `_overflow_create` (`worktree.py:535`) is in scope. But the object-swap cells cover only `for_gate`, `stage` and `for_publish`, and no cell sets a foreign owner stamp with `cfg.overflow > 0`. That leaves the `worktree add` + `apply` path in a fresh overflow tree untested (`for_gate` at `worktree.py:658-659` routes into it). Add one object-swap cell through the overflow branch, or drop overflow from the invariant.
- [x] **Two citations are slightly off.** The "default-branch fallback" is at `worktree.py:123` (`… else cfg.default_branch`), not `:124`, which is the stacking comment. Also, `_invoke_leaf_resilient` (`leaves.py:837`), which the test monkeypatches, is not in the Citations list. These are minor, but Do is told to cite `path:line` exactly.
- [x] size backstop — this slice is behaving oversized: patch is 250 KB (threshold 125 KB); 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm that merged or closed/rejected work does not supersede this spec by affected path — the success criteria are testable, but the per-path history check found only the synthetic base and the packet records lineage, not a complete prior-art search (`brief.md:9`, `brief.md:34`).
- [x] **Files planted under a submodule (gitlink) path are gated.** `_not_base` skips `160000` entries (`worktree.py:476`; its docstring at `:449` says "Not read: a submodule's files"). `clean -ffdxq` does not go into a path the index holds as a gitlink. Concrete case: the base has a gitlink at `vendor/lib`, and the builder writes `vendor/lib/lib.py` (`OK = True`) in its lane. `for_gate` and `stage` both return a tree that still holds that file.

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
- Iteration delta (if iterating): Human ruling (issue_1052, round 5 sign-off): keep the slice whole (production code ~108 KB, under the 150 KB threshold; no split). The round-4 fixes stand. Rebuild narrowly for exactly these 3 findings, each with a red cell driven through driver.advance / sweep as in the existing suite. Touch nothing else. 1. (T5, bug) Interactive Do leaves a held lane detached when the memory wrapper fails before the exec probe runs. _do_build_command puts the lane back only on an exception (`if not run.get("spawned")` inside `except BaseException`). A headless Do raises on the wrapper's exit, so the lane is put back. An interactive Do treats the exit as non-fatal and returns normally, so with spawned == 0 the lane stays detached and Do reports exit 0. Fix: when the builder never started, a normal return is a refused launch too. Put the held lane back on its branch, whole, and report it as a failed launch, not exit 0. Add an interactive cell: the wrapper exits (e.g. 42) before the probe -> lane back on its branch with that branch's tree. 2. (adversary, ruled option b) `#!/usr/bin/env <interp>` with the interpreter missing counts as spawned, because the probe only sees the first exec (`env`). Before the spawn, when the leaf command is a script whose shebang is `#!/usr/bin/env [flags] X`, resolve X on the run's PATH. If it is not found, raise FileNotFoundError, so it is a refused launch per the round-2 P2 ruling (held lane back on its branch, whole). Do NOT treat exit 127 as "never started" (option c rejected). Add a cell copying the existing missing-interpreter cell with `#!/usr/bin/env no-such-interp`, for unwrapped, `env --` and systemd-run, headless and interactive. In docs/04-do.md (:346, :366) and docs/07-crosscutting.md (:693), narrow the wording to the direct `#!` interpreter plus an `env` shebang. List the trampolines that remain (a `#!/bin/sh` wrapper that runs `exec node …`, a bwrap argv whose inner command is missing) in docs 04 "What it still does not cover". 3. (C5, enforce the round-4 ruling as written) _lane_settings_ok (worktree.py:224-244) must refuse a lane whose config.worktree holds any setting other than sparse-checkout's. Remove the exception for settings copied from the primary checkout (the `leaves._inert(now, None, (copied,))` leg and its primary `rev-parse`). A user with per-worktree settings gets a refusal naming the file, which is accepted. Flip the green guard at test_gate_input_integrity.py:1883 (copied `user.name`) to a cell that expects a refusal naming config.worktree, and say so in docs 04 where the config.worktree check is described.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
