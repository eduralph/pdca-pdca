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

Review #1052, which makes the driver refuse unchecked lane Git state and reconstruct verified base + patch.diff without moving shared refs.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which lane operations must preserve shared refs, what constitutes a trustworthy tree, and how to refuse it, with the agreed gitlink exception documented explicitly (`brief.md:7`, `brief.md:127`, `docs/04-do.md:595`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed and the added suite retained, real temporary Git repositories reproduced shared-ref moves and wrong checkout bytes as assertion failures (`template/tests/test_gate_input_integrity.py:398`, `template/tests/test_gate_input_integrity.py:819`). |
| C3 Change | PASS | The driver, sweep, spawn plumbing, tests, and shipped docs stay within the approved lane-integrity slice and do not change builder grants or STOP control flow (`template/src/pdca_harness/leaves.py:4607`, `template/src/pdca_harness/worktree.py:818`, `template/pdca.toml.jinja:227`). |
| C4 Verification (red→green) | PASS | An independent stash/pop run produced 76 assertion failures before the fix and passed all 33 tests after restoration, matching the frozen red and green legs (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1150`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix two failure paths before relying on lane-state isolation — Do copies in outputs with an unresolvable detached HEAD, and an interrupted sweep can leave no index while retaining ownership and reporting “left as is” (`template/src/pdca_harness/leaves.py:4521`, `template/src/pdca_harness/worktree.py:391`, `template/src/pdca_harness/sweep.py:380`). |
| T1 Structure | PASS | The regression suite is discoverable in the shipped driver suite, exercises the production entry point, and keeps checkout policy in the worktree module (`template/tests/test_gate_input_integrity.py:63`, `template/tests/test_gate_input_integrity.py:186`, `template/src/pdca_harness/worktree.py:818`). |
| T2 Shape | PASS | Independent docs lint, the 72-page render and internal-link audit, the checker tests, and the base link and ADR checkers all passed, corroborating both frozen docs rows (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to require a clean full-suite rerun on a release-history checkout — the frozen rendered and offline runs failed on the publisher PATH comparison, while both local runs failed only on a Bubblewrap trust check that also fails before the patch (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1295`). |
| T4 Contribution | N/A | The contribution artifacts were not drafted at Check by design, and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether merged or closed/rejected work already covers these changed paths — the path-scoped history check found only the synthetic base commit, and the bundle supplies no closed-PR file history (`docs/05-check.md:1057`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the resulting protection is sufficient before #1054 grants lane access, given the agreed gitlink and object-store liveness residuals and the full checkout and hashing cost (`docs/04-do.md:551`, `docs/04-do.md:595`, `docs/04-do.md:605`). |

Independent observations behind C5 and T3:

- A detached HEAD with a missing commit object is considered detached by the symbolic-ref probe even though the commit resolver returns no commit. Advancing Do reached BUILT and copied in `patch.diff` with no refusal, leaving HEAD unresolvable. The existing unreadable-HEAD test covers malformed text, not an unavailable commit. Require both a detached HEAD and a resolvable commit before accepting copy-in (`template/src/pdca_harness/worktree.py:1072`, `template/src/pdca_harness/leaves.py:4521`, `template/tests/test_gate_input_integrity.py:340`).
- With an existing Git index lock, sweep removed the lane index, retained its owner stamp, and reported “left as is.” Preserve the lane on refusal or accurately mark it as partially changed and invalidate ownership. The failure happens after the old index is removed, not before any mutation (`template/src/pdca_harness/worktree.py:391`, `template/src/pdca_harness/worktree.py:1136`, `template/src/pdca_harness/sweep.py:380`).
- The local offline and rendered driver suites each ran 3,438 tests and failed only on the installed Bubblewrap trust check. The failed publisher PATH test passed in isolation on both the base and patched target. The local disposable checkout has no prior release tag, so local update-compat skipped. The frozen host did run and pass the five update-compat cases (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:67`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: #1052 builder-gate-input-integrity (advisory)

**Verdict: partly refuted.** I could not break the core claim: every gated tree is base + `patch.diff` or the read refuses. Four concrete failing cases sit at the edges: the put-back after a refused launch, the refusal wording, and the reftable lane state. All line citations are against `$PDCA_TARGET` with the patch applied. Every probe ran in this sandbox (`scripts/`, `probe/`) on git 2.53.

**The evidence holds.** I re-ran the green leg here: `test_gate_input_integrity` ran 33 tests, OK. The red leg in `gate-logs/C4-verify.log` has 76 failures, all assertion failures; the test reaches new symbols through `getattr`, so none is an import error. Only the guards pass on red. The cells drive the real `driver.advance`, `worktree.for_gate`, `stage`, `for_publish` and `sweep.sweep`, so they test production, not a copy. Green guards keep a fix that always refuses from passing. (My first local run may have written ignored `__pycache__/` folders under `$PDCA_TARGET/template/`; `git status --ignored` lists them, but they may have been there before. Every later run had bytecode writing off.)

## Findings

- NEEDS-HUMAN [impl] — **A memory cap hides a builder command that cannot start, so the held lane is not put back.**
  - `leaves.py:799` and `progress.py:247` call `on_spawn` as soon as `Popen` starts `argv[0]`. With `[driver] leaf_memory_max` set, `_memory_cap_prefix` (`leaves.py:321`, argv at `:261`) makes `argv[0]` `systemd-run`.
  - Checked on this host: `systemd-run --user --scope --quiet --collect -- /nonexistent-builder-cmd` starts, prints "Failed to find executable …" and exits 1.
  - So a builder command that is not installed still counts as spawned (`leaves.py:4743`), and `_do_build_command` skips `_put_back_branch` (`:4609-4611`). A reused lane that held a branch is left detached at the base.
  - That contradicts `docs/04-do.md:343-344` ("a builder command that could not be started (not installed, not executable)") and the round-2 P2 ruling.
  - Fix: check the wrapped command (`shutil.which(leaf.argv[0], path=run_env PATH)`) before spawning and raise `FileNotFoundError`. Add a cell with the cap prefix patched to a wrapper, such as `["env", "--"]`. P3.

- NEEDS-HUMAN [impl] — **After a killed driver, the next refused launch puts the lane back on a branch the builder planted.**
  - `_lane_head_kept` runs only in the `finally` at `leaves.py:4763`. The harness installs no SIGTERM or SIGHUP handler, so a driver killed while the builder runs (terminal closed, `kill`, CI cancel) never runs it.
  - The next Do then reads the planted branch as the lane's held branch (`leaves.py:4604`), and a refusal before launch puts the lane back on it (`:4611`).
  - Reproduced through `driver.advance` with the test file's own `_Lane` harness:
    1. Do #1 reaches BUILT.
    2. `git symbolic-ref HEAD refs/heads/main` in the lane, which is what a killed driver leaves.
    3. Do #2 runs with `_new_output_dir` raising `OSError`.
    4. Result: 0 builder calls, lane HEAD `refs/heads/main`, and no stderr line names it.
  - `main` did not move. But the lane is now on the branch the main checkout has checked out, and a person's `git commit` there moves `main`. Round-2 ruling item 1 asked for exactly this to be ruled out: "no later sweep or put-back re-attaches the builder's planted branch".
  - Fix (persistence order): record the launch (lane and launch commit) before the spawn, for example in the `.owner` sidecar. Clear it only after `_lane_head_kept` has run. A lane with an unsettled launch record never yields a held branch: detach it and name it. P3.

- NEEDS-HUMAN [human] — **An untouched, correct base under a smudge filter that reads history is refused on every read, and the stated cause is wrong.**
  - `_not_as_checked_out` (`worktree.py:560`, `:584`, `:593`) re-runs the repository's filters with `GIT_OBJECT_DIRECTORY` set to the private store (`worktree.py:129`). The filter process inherits that setting.
  - Probe: `filter.kw.smudge` expands `$Rev$` from `git log -1 --format=%H`. This is the rcs-keywords or `git describe` version-stamp pattern. The base commits `$Rev$` in clean form, and the lane is made by `worktree add` and left untouched.
  - `_not_base` then returns: "'m.c' is a file a checkout filter rewrites … Either the store holds other content under its id, or the base commits it in a form the filter does not give back unchanged … commit it on the base as `git add --renormalize` writes it".
  - Neither cause holds, and renormalizing changes nothing. So `ensure` makes no worktree and every Do refuses, the gate read raises, and `pdca try` and the host-CI tree have nothing to run.
  - This needs a human call on whether such filters are supported. Letting the filter see the shared store is not a one-line fix: git looks in packs before loose objects, so a swapped blob in a builder-written pack would be found first.
  - Whatever the call, the refusal should name this third cause; the P4 ruling says "the refusal must name the real cause" (`worktree.py:458`, `docs/04-do.md:533-541`).
  - The "an LFS pointer" claim at `docs/04-do.md:522` has no test cell either, and git-lfs is not installed on this host, so I could not check it.

- NEEDS-HUMAN [impl] — **In a reftable repository every planted in-progress ref survives, and plumbing can remove them.**
  - `_checkout` removes the names in `_LANE_STATE` only as files (`worktree.py:303`, `:391`). Under `--ref-format=reftable` they are refs in the lane's `reftable/`.
  - Probe: plant `ORIG_HEAD`, `MERGE_AUTOSTASH`, `CHERRY_PICK_HEAD`, `REBASE_HEAD` and `BISECT_HEAD` as symbolic refs to `victim`. The production `_reset` returns True and `_not_base` returns `''`, yet all five still name `victim`.
  - A person's `git reset --hard` in the lane then moved `victim` (4c55f50d4c67 → 6216f6e4a2a4). With the files backend, the same probe shows `ORIG_HEAD` removed and `victim` unmoved.
  - `docs/04-do.md:579-583` names only `ORIG_HEAD` and HEAD's log as this residual. `:501-503` says nothing is left for porcelain recovery to act on, which is false here.
  - Fix: run `git update-ref --no-deref -d <name>` for each such ref. I checked it removes the symbolic ref and leaves `victim` alone, and it works on both backends. Add a reftable cell. P3; per the rubric a follow-up issue number may settle it. The driver's own git is not exposed: it uses plumbing and detaches first.

## Refutation attempts that failed

- **Object swaps.** A file passes only if its bytes hash to its id, or if its cleaned content hashes to its id and checking that out again from a private store gives back its bytes. A swapped `.gitattributes` is caught as itself. A poisoned commit-graph or replace ref makes the index differ from the hashed stored trees, so the read fails closed. A binary hunk applied with an empty store uses its own data and is checked against its id (`worktree.py:425`).
- **Links and locks in the lane git dir.** A hard link at `HEAD` or `index` is broken by git's lockfile rename or by the unlink, so nothing is written through it. A planted `index.lock` or `HEAD.lock` fails closed. A planted `config.worktree` is #1029's documented residual, and #1029 puts it back within Do.
- **Stale files.** A builder that leaves HEAD detached at a commit lacking `gen.out` keeps the file via `_head_paths` (`worktree.py:333`). That gives it nothing beyond writing an ignored file directly, which Do's `-ffdq` keeps by design (`docs/04-do.md:590-592`).
- **T3.** The only failure is the brief's out-of-scope publisher PATH red (`gate-logs/T3-suite.log:1466`). It is on the plain `subprocess.run` spawn path, which this diff leaves unchanged when no `on_spawn` is passed.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1052 (builder-gate-input-integrity)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
I read the applied tree at `$PDCA_TARGET`, `patch.diff`, `brief.md`, `check-gates.json` and
`gate-logs/`.

**Overall:** I found no P1 or P2 correctness bug in the diff. I checked the round-2 rulings
item by item:

- The HEAD check now runs after `_git_redirects` (`template/src/pdca_harness/leaves.py:4504`).
- `sweep_lane` detaches HEAD (`template/src/pdca_harness/worktree.py:1134`).
- The stored tree objects are hashed, and modes are compared in canonical form
  (`worktree.py:467-524`).
- `reattach` names the branch only as its last step (`worktree.py:1109-1110`).
- A lane the driver never detached gets no put-back: there is no `record["base"]`, so
  `_put_back_branch` returns early (`leaves.py:4559`).
- `spawned` is set from `on_spawn` once `Popen` succeeds.
- `_small_file` is shared with `leaves._link_state`.
- The fresh-lane `worktree add` starts from the resolved commit id.

T3's only red is the brief's out-of-scope publisher PATH test
(`gate-logs/T3-suite.log:1466`, `:3495`). The other root-suite red,
`test_render_then_slice`, is a live API `overloaded_error 529` (`gate-logs/T3-suite.log:83-95`)
and is not related to this diff. Nothing below needs a human.

- `template/src/pdca_harness/progress.py:246-247` and `template/src/pdca_harness/leaves.py:798-804`:
  `on_spawn()` is called after the child has started but outside any clean-up. If the
  callback ever raises, the `progress` path leaves the child running with no wait and no
  kill. In the seed path, `Popen.__exit__` then blocks until the builder exits on its own.
  The callback that ships today (`started`, which increments a dict counter) cannot raise,
  so nothing is broken now. This is a nit: wrap the call in `contextlib.suppress(Exception)`,
  matching the swallowed `telemetry` / `on_event` contract in the same docstring, or move it
  inside the existing `try` that kills the child.
- `template/src/pdca_harness/leaves.py:4535-4537`: `_lane_head_kept` reads `now is None` as
  "HEAD can no longer be read by git". `worktree.attached` (`worktree.py:1070`) also returns
  `None` when the lane's `.git` and git dir no longer lead to each other, for example when
  `_git_redirects` could not put `.git` back. In that case HEAD may be fine, the message
  blames the wrong file, and a second "could NOT be put back" line appears next to #1029's
  line for the same cause. Copy-in is still refused, so this is a message-accuracy nit only.
- `template/src/pdca_harness/sweep.py:380-389` together with `worktree.py:1136-1137`: if
  `sweep_lane` fails after `_checkout` has already removed the lane's `index` (the
  `read-tree` or `clean` fails), the lane is left detached with no index. Because `cleaned`
  is False, its owner stamp is kept. No gate trusts the stamp's content, since every gate
  read reconstructs the tree. The stamp now names a bundle whose tree is gone, though, and
  it still steers `for_gate` toward overflow (`worktree.py:1393-1394`). Clearing the stamp
  whenever the sweep has touched the lane at all would match `rebuild_for_gate` and `stage`,
  which unlink the stamp on every failure. Low severity.
- Simplification (reuse): the code that brings a lane to a base, then checks it and applies
  the patch, now appears in several near-copies:
  - Reset if the lane exists, otherwise fetch and add a detached lane at the base, in
    `rebuild_for_gate` (`worktree.py:866-891`), `stage` (`:956-972`) and `ensure`
    (`:1034-1050`).
  - The `*_FULL, "worktree", "add", "--force", "--detach"` call five times (`:886`, `:968`,
    `:1046`, `:1263`, `:1316`).
  - The `_not_base` → gitlink check → `_apply` sequence four times (`:892-921`, `:973-984`,
    `:1266-1284`, `:1326-1347`).

  One helper, say `_materialize(primary, wt, base, clean) -> why`, returning a reason or
  `""` so each caller keeps its own fail-closed, best-effort or decline policy, would put
  each trust step in one place. A later fix to one call site (for example the binary-hunk
  `_apply` change) then could not miss the others. This is optional and does not change
  behaviour; the P5(a) ruling asked only for the shared shape, which is now in place.
- Efficiency: no new finding. The two costs this adds are both documented in
  `docs/04-do.md:551-567`, as the brief requires: every reset rewrites every file, and every
  tree read hashes the whole tree and checks filtered files out again in a temporary
  directory. Repositories with many LFS or `eol`-converted files pay the second cost in
  full. It is bounded at two extra git runs per read.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Fix two failure paths before relying on lane-state isolation — Do copies in outputs with an unresolvable detached HEAD, and an interrupted sweep can leave no index while retaining ownership and reporting “left as is” (`template/src/pdca_harness/leaves.py:4521`, `template/src/pdca_harness/worktree.py:391`, `template/src/pdca_harness/sweep.py:380`).
- [ ] T3 Runtime — Decide whether to require a clean full-suite rerun on a release-history checkout — the frozen rendered and offline runs failed on the publisher PATH comparison, while both local runs failed only on a Bubblewrap trust check that also fails before the patch (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/tests/test_leaf_sandbox_install.py:1295`).
- [ ] T5 Judgment — Decide whether merged or closed/rejected work already covers these changed paths — the path-scoped history check found only the synthetic base commit, and the bundle supplies no closed-PR file history (`docs/05-check.md:1057`).
- [ ] Validation — fitness-to-purpose — Decide whether the resulting protection is sufficient before #1054 grants lane access, given the agreed gitlink and object-store liveness residuals and the full checkout and hashing cost (`docs/04-do.md:551`, `docs/04-do.md:595`, `docs/04-do.md:605`).
- [ ] **A memory cap hides a builder command that cannot start, so the held lane is not put back.**
- [ ] **After a killed driver, the next refused launch puts the lane back on a branch the builder planted.**
- [ ] **An untouched, correct base under a smudge filter that reads history is refused on every read, and the stated cause is wrong.**
- [ ] **In a reftable repository every planted in-progress ref survives, and plumbing can remove them.**
- [ ] **The tracker record was not provided, so the "ignored context" check could not be done.** `notes.json` and `sources/` are missing from the bundle. The brief's main justifications come from outside the target: "Human-ruled constraints (v5–v7 §9)", "v7 Check reproduced red-to-green …", and "v7 build-notes 'Read this first' 2". None of these can be checked against the thread. A human should confirm that the four human-ruled constraints (keep `objects/` writable; filter-normalised match only via a private object dir; stale-file list from the previous HEAD tree; a refused launch leaves a held lane whole) are quoted faithfully.
- [ ] **The reuse artifacts are not on the target branch.** The brief says "start from … `results/issue_1030/iteration-v7/patch.diff`" and "`iteration-v7/test_builder_sandbox_claude.py`", and cites `results/issue_1030/iteration-v7/SUMMARY.md` as evidence. Searching the target for `results/issue_1030/**` returns no files. Do must be told where these files live (the harness instance? which path?), or the Reuse clause cannot be followed and the "Fix the v7 P2 and the two v7 §6 items" instruction has no checkable referent.
- [ ] **The claim that the sweep moves refs is wrong, so one Refs sub-assertion is not red on base.** The Defect bullet lists the sweep (`sweep.py:367-368`) among the resets that "move or create that branch". The sweep actually runs `reset --hard` **with no commit** (`sweep.py:368`), which resets to HEAD and cannot move a branch to the base. On an unborn `refs/heads/<new>`, it fails instead of creating the branch. Each Refs cell runs "the gate read, the next Do's `ensure`, the sweep and a put-back". So the cell as a whole is red only because of `for_gate`/`ensure`, and the sweep leg passes on `main`. Two fixes are needed. Correct the defect framing for the sweep: its real risk is honouring the index, sparse patterns and links, not moving refs. And mark the sweep leg in Falsifiability as a guard rather than a red leg, the same way the brief already treats the stale-file cell.
- [ ] **The base, the citations and the falsifiability base disagree.** The target is "`main` @ `0304352`", and every `leaves.py` citation (`:3912`, `:4055`, `:4067`, `:4092`) is a `main` line. Yet the Ordering note says #920 "rewrite[s] the Do launch block in `leaves.py`", and Falsifiability reverts "on `main` plus #920". `dependency-state.json` shows #920 as COMPLETE, but the brief still calls it "(PR #1051, open)". If #920 lands first, the cited launch-block lines will be wrong. The brief should state which tree Do builds on (main, or main+#920 via `$PDCA_VERIFY_BASE`), and either refresh the citations or mark them "on `0304352`, pre-#920".
- [ ] **The scope is several logical fixes, not one.** The invariant is "over every lane-git call site", and the brief itself concedes: "The self-test fails by design: no single module can satisfy this". The in-scope list combines at least four separately-falsifiable changes:
- [ ] **The overflow tree is not tampered with in any cell.** The invariant names "overflow" among the gate reads, and `_overflow_create` (`worktree.py:535`) is in scope. But the object-swap cells cover only `for_gate`, `stage` and `for_publish`, and no cell sets a foreign owner stamp with `cfg.overflow > 0`. That leaves the `worktree add` + `apply` path in a fresh overflow tree untested (`for_gate` at `worktree.py:658-659` routes into it). Add one object-swap cell through the overflow branch, or drop overflow from the invariant.
- [ ] **Two citations are slightly off.** The "default-branch fallback" is at `worktree.py:123` (`… else cfg.default_branch`), not `:124`, which is the stacking comment. Also, `_invoke_leaf_resilient` (`leaves.py:837`), which the test monkeypatches, is not in the Citations list. These are minor, but Do is told to cite `path:line` exactly.
- [ ] size backstop — this slice is behaving oversized: patch is 181 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): Human ruling (issue_1052, round 3 sign-off): keep the slice whole. The size backstop does not apply: it counts production code only against 150 KB, and production code here is 86.7 KB (the 185 KB total is mostly the test file and docs). Rebuild to fix these 5 implementation bugs, each with a red cell driven through driver.advance / sweep as in the existing suite: 1. Unresolvable detached HEAD is accepted. A lane HEAD that is detached but names a commit object that is missing passes the symbolic-ref probe, and Do reaches BUILT and copies in patch.diff. Before copy-in, require both a detached HEAD and a commit that resolves; otherwise put the lane back detached at its launch commit and refuse copy-in, naming the path (worktree.py:1072 attached, leaves.py:4521 _lane_head_kept). Add a cell for a missing commit object (the existing unreadable-HEAD cell only covers malformed text). 2. An interrupted sweep leaves no index, keeps ownership, and says "left as is". When sweep_lane fails after _checkout has removed the index (the read-tree or clean fails, e.g. a pre-existing index.lock), the lane is left detached with no index, its owner stamp stays, and sweep reports "left as is" (worktree.py:391, :1136-1137; sweep.py:380-389). Either fail before any mutation, or report the lane as partly changed and clear the owner stamp, as rebuild_for_gate and stage already do on failure. Add an index.lock cell. 3. A memory cap hides a builder command that cannot start. With [driver] leaf_memory_max set, argv[0] is systemd-run, so Popen succeeds and on_spawn fires even when the builder command is not installed. The run counts as spawned and _put_back_branch is skipped (leaves.py:321/:261, :799, progress.py:247, leaves.py:4609-4611, :4743). Resolve the wrapped command (shutil.which(leaf.argv[0], path=run_env PATH)) before spawning and raise FileNotFoundError, so it is handled as a refused launch per the round-2 P2 ruling and docs/04-do.md:343-344. Add a cell with the cap prefix patched to a wrapper such as ["env", "--"]. 4. After a killed driver, the next refused launch re-attaches a branch the builder planted. _lane_head_kept runs only in the finally at leaves.py:4763, so a SIGTERM/SIGHUP mid-build skips it. The next Do reads the planted branch as the held branch (leaves.py:4604) and puts the lane back on it on a pre-launch refusal (:4611). Record the launch (lane + launch commit) before spawning, e.g. in the .owner sidecar, and clear it only after _lane_head_kept has run. A lane with an unsettled launch record never yields a held branch: detach it and name it. Add a cell: Do #1 reaches BUILT, plant symbolic-ref HEAD refs/heads/main, Do #2 refused pre-launch -> lane detached, stderr names it. 5. Under reftable, planted in-progress refs survive. _checkout removes the _LANE_STATE names only as files (worktree.py:303, :391). Under --ref-format=reftable, ORIG_HEAD / MERGE_AUTOSTASH / CHERRY_PICK_HEAD / REBASE_HEAD / BISECT_HEAD are refs in reftable/ and survive, so a later porcelain reset --hard moves the victim branch. Remove each with `git update-ref --no-deref -d <name>`; the adversary checked this works on both backends and leaves the target branch alone. Add a reftable cell, and correct docs/04-do.md:501-503 and :579-583. No ruling was given in round 3 on the smudge-filter-that-reads-history finding (adversary [human]); not part of this rebuild.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
