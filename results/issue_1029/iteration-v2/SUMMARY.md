# Result — issue 1029 / builder-sandbox-base-no-root-and-git-audit

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, with a faked builder (`leaves._invoke_leaf_resilient` monkeypatched to record `workdir`, `extra_argv`, `env`) and `driver.advance` from PLANNED:
  - **No worktree, by design** (`worktree.ensure` → None because `cfg.worktree` is off, or because `worktree._target` is None for a non-git target, `worktree.py:356-360`).
    - **Accepted edited tree.** The target checkout path (`publish._checkout_path`, `publish.py:642-650`) is accepted when it is an existing directory outside both `cfg.root` and the bundle, and does not CONTAIN the instance. This holds whether or not it is a git checkout, which preserves the non-git in-place fallback of `docs/04-do.md:300-301`. For a non-claude family it is the `workdir`, granted via the family's grounding flag. One cell for a git target with `cfg.worktree = false`, one for a non-git target directory.
    - **Refused.** Do raises before launch in each of these cases: a target under `cfg.root`; a target path that does not exist; a brief with no `Repo + branch target` (no `repo_spec`, `worktree.py:88-89`); a target that contains the instance (monorepo layout; human ruling: REFUSE). The fake's call count is 0, the bundle stays PLANNED, and the refusal line names the fix (add/fix `Repo + branch target`, clone the target, or move the instance out of it). One cell each. A target-less bundle that used to edit in place at `cfg.root` now refuses. That is intended, and docs 04 says so.
    - In this child, claude keeps its current cwd (`cfg.root`) when the target is accepted. Child-2 moves it.
  - **No worktree, by failure — fail closed.** With `cfg.worktree = true` and a worktree-capable git target (`worktree._target` not None), `worktree.ensure` returns None only when isolation failed: reset/clean failure (`worktree.py:379-382`), `worktree add` failure (`:386-389`), or an exception (`:394-397`). Do then raises before launch for every family. It never edits the primary checkout (#235, `worktree.py:351-354`). Cell: a `.git` target with `ensure` monkeypatched to return None → call count 0, bundle stays PLANNED, and the line names the worktree failure.
  - **Monorepo with a lane.** When the instance lies inside the lane's primary checkout, Do refuses before launch for every family (the v5 probe: `update-ref` on the primary rewrote the instance's `pdca.toml` via publish's `_stash_worktree`).
  - **Pre-Do hold.** Before `worktree.ensure` and before any lane git runs, Do refuses (call count 0) on any of these:
    - a `<common>/commondir`;
    - an existing `worktrees/*` entry whose `commondir` / `gitdir` is wrong, unreadable, or over the read cap;
    - a symlink in a redirect path;
    - a `worktrees/` directory that cannot be listed (fail closed: an injected listing error must NOT read as empty).
  - **Post-build audit.** After the builder stops and before copy-in, Do checks every `worktrees/*` entry's `commondir` / `gitdir` / `config.worktree`, without following links and with capped reads.
    - A new entry is accepted only with the exact bytes `git worktree add` writes (`../..\n`).
    - A wrong, symlinked or oversized redirect refuses copy-in. The symlink refusal names the link's path (JSON-quoted) and `re-create that worktree from its real path`.
    - A `config.worktree` recorded as unreadable or oversized (`"?"`) at launch must still read `"?"` afterwards; it is not skipped.
    - An existing entry whose `config.worktree` goes None → `b""` is accepted.
    - Another lane's legitimate change to its own existing entry (sparse-checkout `config.worktree`) is neither rolled back nor a refusal.
    - A `worktrees/` that cannot be listed after launch refuses copy-in.
  - **`<wt>/.git` restore.** It is recorded before launch and restored, or copy-in is refused, after the build, for every family. A faked builder that rewrites it is caught.
  - **Hooks / fsmonitor (`worktree._git` only).** The target's config sets `core.hooksPath=.husky/_` and `core.fsmonitor=.husky/fsmonitor`. A faked builder plants marker-writing `post-index-change`, `post-checkout`, `reference-transaction` and `fsmonitor` scripts in the lane. The next Do's `worktree.ensure` leaves no marker, because every `worktree._git` call runs with hooks and fsmonitor neutralised.
    - **This is intended for every `worktree._git` caller, the primary checkout included** (`fetch` / `worktree add` at `worktree.py:364-366,386`, and the pinned/overflow worktrees in `leaves.py:5791-5842`). The lane shares the primary's common dir and config, so a primary-only exemption would reopen the channel. Cell: a marker-writing `post-checkout` in the primary's `.git/hooks/` does not run on a fresh `worktree add`.
    - Git LFS content still arrives, because its smudge runs through `filter.lfs.*`, which is not a hook. Only LFS's `post-checkout` lockable-file read-only bit is lost in a driver-made worktree. docs 04 states this.
  - **Unconfined line.** A `generic`-family builder (no sandbox mechanism) prints exactly one stderr line per Do that contains the substring `ran unconfined` and names its family. Child-2/3/4 reuse this line and match on that substring and the family name only.
  - **Old tests.** #976's `test_evidence_provenance.py` and the existing `test_do_confine.py` cells still pass.
- Repo + branch target: eduralph/pdca-harness @ main (main only). Correction at plan review: #976 *was* backported to `release/0.59` (PR #1015, `a381630`), but #950 (PR #1022) is on `main` only, and child-2 (#1030) needs it. Backporting just this base child would ship a split in half, so the whole split stays main-only. A `release/0.59` backport of all four children, if wanted, is a separate decision for the human to confirm at sign-off.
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

Review of #1029, which keeps command builders out of unsafe fallback directories, checks linked-worktree metadata, and disables Git hooks and fsmonitor for driver-managed worktrees and sweeps.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes an intentional in-place build from a failed lane and defines the launch, bundle-state, and metadata outcomes for both (`brief.md:7`, `brief.md:11`, `brief.md:18`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, 12 selected tests produced 18 assertion failures across subtests, including builders launching where Do should have refused (`template/tests/test_builder_sandbox.py:197`, `template/tests/test_builder_sandbox.py:359`). |
| C3 Change | PASS | The changes address Do admission, metadata auditing, and driver Git. Sweep coverage resolves the brief’s carry-forward finding while the documented raw Git callers stay in the follow-up scope (`brief.md:85`, `template/src/pdca_harness/sweep.py:48`, `docs/04-do.md:423`). |
| C4 Verification (red→green) | PASS | All 12 independently rerun tests passed after stash pop. The frozen gate also ran all 46 new tests on both trees, recording 49 pre-fix assertion failures, including subtests and a clean patched run (`gate-logs/C4-verify.log:65`, `gate-logs/C4-verify.log:825`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix and test the refusal of a normal concurrent `git worktree add` with inherited worktree config, and make link classification work on supported Windows hosts. The former rejects valid build output and the latter can prevent the link check from finishing (`template/src/pdca_harness/leaves.py:3870`, `template/src/pdca_harness/leaves.py:3413`). |
| T1 Structure | PASS | Admission, the locked recheck, and the post-build copy-in decision are enforced by the command driver, so a builder result cannot override them (`template/src/pdca_harness/leaves.py:2566`, `template/src/pdca_harness/leaves.py:3951`, `template/src/pdca_harness/leaves.py:4081`). |
| T2 Shape | PASS | Local lint, the 72-page site render and link audit, and the patch whitespace check passed. The frozen host CI parity result agrees (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm the full-suite result on the gate host. Both frozen runs failed on the same Claude interactive publisher `PATH` mismatch, and that test passed locally on both trees. The local 140-test patched run passed (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution gate deferred its substantive audit to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art for the changed paths against upstream merged history and closed or rejected work. The path-scoped Git query returned only the synthetic base commit, and the supplied evidence contains no closed-work search (`brief.md:31`, `brief.md:82`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to ship this slice on `main` with Claude’s current working directory and the documented race on shared Git metadata still present, and confirm whether a coordinated release backport is needed (`docs/04-do.md:312`, `docs/04-do.md:409`, `brief.md:31`). |

- A real Git 2.53.0 worktree add succeeded during a faked Do after setting `extensions.worktreeConfig=true` and setting `core.bare=false`, `core.worktree` to the checkout path, and `user.name` in the primary worktree config. Git omitted `core.worktree` from the new config and retained `user.name`. The audit classified the result as an unexpected setting, refused copy-in, and left the bundle PLANNED. Extend the existing concurrent-add test to cover Git’s adjusted inherited config (`template/src/pdca_harness/leaves.py:3896`, `template/tests/test_builder_sandbox.py:532`).
- Removing the POSIX-only `geteuid` API from the link classifier’s environment produced `AttributeError`. Windows is supported, and the symlink scanner catches that exception and returns a partial scan. The result is grounded in the code and a local simulation of the missing API. Native Windows coverage remains unrun (`template/src/pdca_harness/leaves.py:3413`, `template/src/pdca_harness/leaves.py:3485`, `template/src/pdca_harness/worktree.py:39`).
- The local AST check confirmed the added test imports `pdca_harness` and calls `driver.advance`, consistent with the production-path gate. The metadata and hook cases beyond the local red→green selection were assessed from the frozen gate. A local Git LFS 3.7.1 check using a real LFS object confirmed that both a normal worktree and the Do lane received the payload. Only the normal Git worktree made the lockable file read-only, matching the documented behavior (`template/tests/test_builder_sandbox.py:183`, `gate-logs/C5-prod-path.log:10`, `gate-logs/C4-verify.log:457`, `docs/04-do.md:396`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1029 (builder sandbox base: no root, git audit)

I re-ran everything here (git 2.53.0, Python 3.14). `tests.test_builder_sandbox` is green on the patched target (46 tests). I wrote extra attack cells in my sandbox that reuse the patch's own `_Case` fixture and drive `driver.advance`. Four of them land; three are small.

## Refutations that land

- NEEDS-HUMAN [impl] — **A two-file write gets past the post-build `config.worktree` audit, and the gate read then deletes files in any directory the builder names.** `template/src/pdca_harness/leaves.py:3868` reads the primary's `<common>/config.worktree` *after* the builder stopped. `inert()` at `:3870-3872` then accepts any entry whose `config.worktree` equals it (`kept` at `:3901`). The builder controls both files.
  - Concrete case (verified): the target has `extensions.worktreeConfig=true`, as sparse-checkout users do; the patch's own control cell at `template/tests/test_builder_sandbox.py:638` sets it. A faked builder writes `[core]\n\tworktree = <victim>` into both `<common>/config.worktree` and `<common>/worktrees/<lane>/config.worktree`.
  - Result: no refusal, and the bundle reaches **BUILT**. Check's `worktree.rebuild_for_gate` then runs `reset --hard` and `clean -ffdxq` (`template/src/pdca_harness/worktree.py:281`) in the victim directory. In my run the victim's `precious.txt` was deleted and the base's `f` was checked out there. The victim could be the instance root or `$HOME`.
  - The pre-Do hold never reads `config.worktree` (`_read_entries`, `leaves.py:3604-3607`), so the next Do's `ensure` (`worktree.py:401`) runs on the victim too.
  - The cell at `test_builder_sandbox.py:617-635` only tests a write to one file, so it could not catch this.
  - Fix: record `<common>/config.worktree` in `_git_links`, compare against that launch value, and treat a change to the primary's own file as a change.
- NEEDS-HUMAN [human] — **The documented residual is more destructive than the docs say.** `docs/04-do.md:418-422` presents the unchecked common `config` as a channel for running *commands* (`filter.*`, `core.sshCommand`).
  - I verified with git 2.53 that `extensions.worktreeConfig=true` plus `core.worktree=<dir>` in `<common>/config` alone redirects the lane's work tree (`git -C <lane> rev-parse --show-toplevel` prints `<dir>`). With `worktreeConfig` off it does not, but the builder can turn it on in that same file.
  - So with no hook and no command, the driver's own `worktree._git` `reset --hard` / `clean -ffdxq` wipes untracked and ignored files wherever the builder points. That contradicts the brief's goal that "a lane's git metadata cannot be turned into a redirect" for anything that only reads shared config.
  - A cheap close: have `worktree._git` pass `--work-tree <repo>` for lane calls, which overrides `core.worktree`.
  - Either way the docs should name it. Whether to close it in this child or in the follow-up is a scope call.
- NEEDS-HUMAN [impl] — **The pre-Do hold refuses a `commondir` that names the same repository, and the remedy it prints does not fix it.**
  - `leaves.py:3604` flags any `commondir` that is not byte-for-byte `../..\n`. In my test, a `commondir` holding the absolute path of the same common dir works in git (`git status` rc 0) but refuses every Do on the target. As far as I know, libgit2-based tools write it this way; I could not check that offline.
  - The fix the refusal names, `git worktree repair` (`:3626`), leaves the file unchanged (verified: repair rc 0, same bytes).
  - Fix: also accept a `commondir` that `_walk`s to the same directory as `common` with no links on the way (`_same`).
- NEEDS-HUMAN [impl] — **The pre-lock hold refuses a lane state that the lock holder is about to complete (P3).** `do_build` runs `_git_hold_before_do` at `leaves.py:2542`, before `lane_lock` at `:2566`, and it checks the lane's own entry (`:3660-3661`, flagged at `:3604`).
  - Verified case: while another holder has the lane locked mid-`git worktree add` (the lane entry has no `commondir` yet), Do refuses at once instead of waiting.
  - Control (verified): with only the pre-lock call skipped, the same Do waits, the in-lock hold passes, and the bundle reaches BUILT.
  - So the pre-lock call adds only false refusals for lane-specific states. Fix: drop its lane checks, or rely on the in-lock hold for them.
- NEEDS-HUMAN [impl] — **Deleting the lane's whole git dir does not refuse copy-in (P3).** `_git_redirects` only looks at entries that are still in the listing (`leaves.py:3874-3880`). If the builder runs `rm -rf <common>/worktrees/<lane>`, the Do reaches BUILT (verified), and afterwards git reports "not a git repository" in the lane.
  - `docs/04-do.md:369` says the lane's own `commondir` and `gitdir` "must read as recorded".
  - The damage stays fail-closed: the gate read and the next hold both refuse.
  - Fix: count a recorded `lane` that has vanished as changed.
- NEEDS-HUMAN [impl] — **The docs overstate what this child closes (nit).** `docs/04-do.md:530` says "with no worktree no builder edits the instance root any more". In this child a claude builder still runs with cwd `cfg.root` (`:539`, and the brief's "Claude still runs at `cfg.root`"). Reword it to "no codex, gemini or generic builder".

## Attacks that failed

- **The red→green evidence holds.** `gate-logs/C4-verify.log` shows every brief cell red on the reverted tree, each on an assertion rather than an import error (49 failures). The controls are green both ways.
  - The new file reaches the production path through `driver.advance`, with only `_invoke_leaf_resilient` faked, so it is not a copy.
  - `test_builder_retry` fails with a TypeError in the red leg. That comes from the rebased old test calling the new `_build_prompt(edit_root=)` keyword, not from a new cell.
  - `test_do_confine` and `test_evidence_provenance` pass on the patched tree.
- **T3 red is not caused by this patch.** `PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails the same way on the pre-fix `HEAD`, exported with `git archive`. Its PATH mismatch matches this host's duplicate `PATH` entries, so I don't count it as a refutation.
- **Layouts that could have caused false refusals work.**
  - With `worktree.useRelativePaths=true` (relative `.git` and `gitdir`), two Dos in a row reach BUILT.
  - With the target as a linked worktree of a bare repo (`proj/.bare` + `proj/main`), two Dos reach BUILT.
- **Swapping the lane directory for a symlink is caught.** The post-build walk of the lane entry's `gitdir` (`_git_symlinks` → `_walk`) finds the link and refuses copy-in. The next hold refuses too.
- **The `-c core.fsmonitor=` override works as intended.** Git reads an empty value as boolean false, so fsmonitor is disabled, not run as a command named `false`. The test also shows the hooks red without the patch.
- **No `worktree._git` caller needs a hook.** `integrate.py` and `drift.py` have their own unhardened `_git` helpers, but they are out of scope, and `drift`'s worktree is a temp tree, not the lane.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1029 (builder-sandbox-base-no-root-and-git-audit)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and does not gate. All line numbers refer to the patched tree at `$PDCA_TARGET`.

Last round's implementation findings appear to be addressed in this patch:
- The git hold now runs again under the lane lock (`template/src/pdca_harness/leaves.py:3951`).
- The sweep's `_git` now goes through the hardened `worktree._git` (`template/src/pdca_harness/sweep.py:48-54`).
- A `gitdir` changed by `git worktree move` or `repair` is kept (`_gitdir_change`).
- A missing `commondir` is accepted outside the Do's own lane, both in the hold and at launch (`_read_entries`, `leaves.py:3594`).
- An isolation-failure refusal no longer records an attempt (`leaves.py:4026`).

## Findings

- NEEDS-HUMAN [impl] — **The post-build audit does not notice when the builder deletes this Do's own lane git dir.**
  - `_git_redirects` only visits entries that still exist under `<common>/worktrees/` (`template/src/pdca_harness/leaves.py:3874`). The lane `.git` check (`:3862-3863`) compares only the gitfile's bytes, and those do not change.
  - So an unconfined builder that runs `rm -rf <common>/worktrees/<lane>` gets `changed == []`, and copy-in goes ahead.
  - The next Do's hold then refuses on the lane `.git` as astray (`_lane_git`, `leaves.py:3574`). That fails closed, but one Do late. It also breaks the audit's own rule that a builder-caused change to git metadata refuses copy-in.
  - Fix: after the loop, if `links.lane` was recorded and `os.path.lexists(lane)` is now false, add it to `changed`.
  - Add a test cell beside `test_a_recorded_gitdir_sent_nowhere_or_deleted_is_put_back` (`template/tests/test_builder_sandbox.py:697`), which deletes only the `gitdir` file, not the whole entry.
- **Attempt-counting change goes further than the brief asks** (advisory, not NEEDS-HUMAN).
  - `_record_loop_attempt` moved from the top of `_do_build_command` to after `_git_links` and `_build_prompt` (`template/src/pdca_harness/leaves.py:4026`). The brief asked for that so an isolation-failure refusal counts no attempt.
  - As a side effect, a `WorktreeError` from `worktree.ensure` (#235, `template/src/pdca_harness/worktree.py:389-394`) and any `_build_prompt` or rubric failure now also leave no `loop-telemetry.json` entry.
  - This is probably the intended "refused before launch counts none" rule. Mention it in the PR body so nobody reading `loop-telemetry.json` across versions is surprised.
- **Pre-lock refusals leave the previous attempt's `build.error.log` in place** (advisory).
  - `_target_checkout` and the first `_git_hold_before_do` run before `error_log.unlink` and outside the try block that captures errors (`template/src/pdca_harness/leaves.py:2541-2542` vs `:2548`, `:2565`).
  - So a refusal at that point leaves the prior attempt's `build.error.log` in the bundle. An unexpected non-`DoRefused` exception from those calls (for example, from `worktree._target` → `publish._stack_base_branch`, which does not catch it) gets no bundle-local record.
  - The comment says the first part is deliberate, matching #976's `_hold_before_do`. This note just flags that an unexpected exception now escapes on this path too.
- **Simplification: two near-identical blocks** (reuse).
  - `_git_hold_before_do` (`template/src/pdca_harness/leaves.py:3630`) and `_git_links` (`:3687`) repeat the same sequence: `_static_common`, then `_git_symlinks`, then `_lane_git`, then the common `commondir` check, then `_read_entries`, then the link and found refusals.
  - They differ only in the `when` suffix, and in whether the lane comes from `_wt_dir` or from the `wt` that `ensure` returned.
  - One shared helper returning `(common, links, found, entries, ids, lane)` would remove about 40 duplicated lines. It would also remove the risk that the hold and the launch record drift apart again, which was last round's "disagree on a missing `commondir`" finding.
  - Efficiency is fine: the metadata walk runs three times before launch and once after, over a handful of tiny files with capped reads.
- NEEDS-HUMAN [human] — **T3 (non-gating) is still red, apparently for the same host-side reason as last round.**
  - The only driver-suite failure is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive), with a `PATH` value mismatch (`template/tests/test_leaf_workspace_admission.py:1462`; `gate-logs/T3-suite.log:1466`, `:3495`). This diff does not touch that test or the publisher's environment code.
  - The root suite's `test_render_and_run.test_render_then_slice` failure (`gate-logs/T3-suite.log:83`) is the rendered-tree run of the same suite, which returns rc 1. The frozen stderr shown there is cut off, so I could not confirm from the log alone that this is its only cause.
  - Last round's carry-forward asked for this host mismatch to be resolved before relying on the full-suite result. It has not been. The human decides whether that blocks sign-off.

Nothing else found on either lens:
- No new partial-state-on-failure path: every refusal comes before the output directory exists, or is handled in the existing `except BaseException` that calls `_drop_output_dir`.
- The lock order is correct.
- `_put_back` replaces a file in one atomic rename.
- The cap in `_link_state` and its no-follow handling are sound.
- The test fixtures use real `git init`/`commit`/`worktree add`.
- C4 is red before the fix and green after it.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Fix and test the refusal of a normal concurrent `git worktree add` with inherited worktree config, and make link classification work on supported Windows hosts. The former rejects valid build output and the latter can prevent the link check from finishing (`template/src/pdca_harness/leaves.py:3870`, `template/src/pdca_harness/leaves.py:3413`).
- [ ] T3 Runtime — Confirm the full-suite result on the gate host. Both frozen runs failed on the same Claude interactive publisher `PATH` mismatch, and that test passed locally on both trees. The local 140-test patched run passed (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`).
- [ ] T5 Judgment — Confirm prior art for the changed paths against upstream merged history and closed or rejected work. The path-scoped Git query returned only the synthetic base commit, and the supplied evidence contains no closed-work search (`brief.md:31`, `brief.md:82`).
- [ ] Validation — fitness-to-purpose — Decide whether to ship this slice on `main` with Claude’s current working directory and the documented race on shared Git metadata still present, and confirm whether a coordinated release backport is needed (`docs/04-do.md:312`, `docs/04-do.md:409`, `brief.md:31`).
- [ ] **A two-file write gets past the post-build `config.worktree` audit, and the gate read then deletes files in any directory the builder names.** `template/src/pdca_harness/leaves.py:3868` reads the primary's `<common>/config.worktree` *after* the builder stopped. `inert()` at `:3870-3872` then accepts any entry whose `config.worktree` equals it (`kept` at `:3901`). The builder controls both files.
- [ ] **The documented residual is more destructive than the docs say.** `docs/04-do.md:418-422` presents the unchecked common `config` as a channel for running *commands* (`filter.*`, `core.sshCommand`).
- [ ] **The pre-Do hold refuses a `commondir` that names the same repository, and the remedy it prints does not fix it.**
- [ ] **The pre-lock hold refuses a lane state that the lock holder is about to complete (P3).** `do_build` runs `_git_hold_before_do` at `leaves.py:2542`, before `lane_lock` at `:2566`, and it checks the lane's own entry (`:3660-3661`, flagged at `:3604`).
- [ ] **Deleting the lane's whole git dir does not refuse copy-in (P3).** `_git_redirects` only looks at entries that are still in the listing (`leaves.py:3874-3880`). If the builder runs `rm -rf <common>/worktrees/<lane>`, the Do reaches BUILT (verified), and afterwards git reports "not a git repository" in the lane.
- [ ] **The docs overstate what this child closes (nit).** `docs/04-do.md:530` says "with no worktree no builder edits the instance root any more". In this child a claude builder still runs with cwd `cfg.root` (`:539`, and the brief's "Claude still runs at `cfg.root`"). Reword it to "no codex, gemini or generic builder".
- [ ] **The post-build audit does not notice when the builder deletes this Do's own lane git dir.**
- [ ] **T3 (non-gating) is still red, apparently for the same host-side reason as last round.**
- [ ] **"No worktree" covers two different cases, and the brief's accept rule turns one of them into a never-mutate violation.** `worktree.ensure` returns None in two kinds of case:
- [ ] **"Unresolved target → refuse" is undefined against the code's own notion of "resolved".** `publish._checkout_path` (`publish.py:642-650`) always returns a path, defaulting to the sibling `<root>/../<name>`. `worktree._target` returns None for a *non-git* directory (`worktree.py:91`), which the docs call a supported fallback ("a target that isn't a worktree-capable git checkout falls back to editing in place", `docs/04-do.md:300-301`). The brief does not say whether a non-git target outside `cfg.root` is "resolved/accepted" or "unresolved/refused". It also does not say whether a bundle whose brief has no `Repo + branch target` (no `repo_spec`, `:88-89`) now hard-fails Do. That would regress every target-less instance. Pin both cases in the criterion with one cell each, and update the `docs/04-do.md:300-301` sentence, which the docs bullet does not list.
- [ ] **The hooks/fsmonitor goal claims more than the fix covers.** The goal says a lane's metadata cannot become "a code path the driver executes". The fix and its cell only cover `worktree._git` during the next `worktree.ensure`. Other driver git calls run against the same checkouts through raw `subprocess`, not `worktree._git`, and would still run a planted `core.fsmonitor` / hook:
- [ ] **Hidden second change: the hooks/fsmonitor fix also changes the shared `worktree._git` for its non-lane callers.** `worktree._git` is also used for the primary checkout's `fetch` / `worktree add` (`worktree.py:364-366,386`) and for the pinned/overflow worktrees in `leaves.py:5791-5842`. Neutralising hooks and fsmonitor for all of them is a behaviour change for operators whose primary repo relies on hooks such as `post-checkout` LFS (`git lfs install` sets hooks that `worktree add` triggers). The "Old tests" bullet does not cover this. Add a cell or a stated decision that primary-checkout hooks being skipped is intended (e.g. LFS smudge still works via filters, not hooks).
- [ ] **The Reuse source cannot be found from where Do runs.** The Reuse bullet points Do at `results/issue_977/iteration-v5/patch.diff`. No `results/issue_977/` exists in the target checkout (a Glob for `results/*977*` and `results/issue_977/**` finds nothing). If that file lives only in the harness instance, it sits outside the edited tree that this very change confines the builder to. The brief should give an absolute instance path, or quote the needed symbols. Otherwise the builder must re-derive them, or reach outside its sandbox to read them.
- [ ] **The success criterion needs too many cells to pass one review.** The brief claims "one logical fix" but covers six things:
- [ ] **No thread record to check the brief against.** `notes.json` and `sources/` are absent from this bundle, and there is no `dependency-state.json`. So the "human ruling: REFUSE" for monorepo, the "v5 probe" evidence, and the claim that #976/#950 are on `main` only (which drives "no `release/0.59` backport") cannot be checked here. A human should confirm the monorepo ruling and the no-backport call at sign-off.
- [ ] size backstop — this slice is behaving oversized: patch is 131 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C3 Change — Decide whether to retain the documented custom-family `cwd_discovery=true` behavior in Do. It permits a non-Claude builder to run at the instance root without a worktree, contrary to the brief’s stated boundary (`template/pdca.toml.jinja:719`, `template/src/pdca_harness/leaves.py:3864`, `brief.md:5`).
- [ ] T5 Judgment — Complete the prior-art search for the affected paths before sign-off. The path-scoped Git query returned only the synthetic base and the supplied evidence includes no closed or rejected work for those paths (`template/docs/INTEGRATION.md.jinja:83`).
- [ ] **The brief's goal that "`worktree._git` cannot be turned into a code path the driver executes" holds for hooks and fsmonitor only, not for commands set in config.**
- [ ] **The documented residual "the common dir's own `config` is not checked" (`docs/04-do.md:384-386`) leaves `worktree._git` able to run a builder's command.**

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
- Iteration delta (if iterating): Human ruling: slice size is acceptable (production code ~65 KB of the 131 KB patch; the rest is tests and docs). Do NOT re-split. Rebuild this same slice and fix the implementation bugs found at Check: 1. Two-file config.worktree bypass (security, P1): a builder writing the same core.worktree into BOTH <common>/config.worktree and <common>/worktrees/<lane>/config.worktree passes the post-build audit; the bundle reaches BUILT and rebuild_for_gate's reset --hard / clean -ffdxq wipes the builder-chosen dir. Record <common>/config.worktree in _git_links at launch, compare against that launch value, and treat a change to the primary's own file as a change. Have the pre-Do hold check config.worktree too. Add a test cell for the two-file write. 2. Common-config core.worktree redirect: extensions.worktreeConfig=true + core.worktree=<dir> in <common>/config alone redirects the lane's work tree, so the driver's own reset/clean wipes <dir> with no hook involved. Close it in worktree._git for lane calls (e.g. pass --work-tree <repo>), and correct docs/04-do.md's residual wording, which currently describes it as a command-running channel only. 3. False refusal on a normal concurrent `git worktree add` with inherited worktree config (git drops core.worktree, keeps e.g. user.name): accept git's adjusted inherited config. Extend the existing concurrent-add test. 4. Pre-Do hold refuses a commondir that resolves to the same common dir (e.g. absolute path), and the printed remedy (`git worktree repair`) does not fix it: also accept a commondir that walks, link-free, to the same directory. 5. Pre-lock hold refuses lane states that the lock holder is about to finish: drop the lane-specific checks from the pre-lock call and rely on the in-lock hold. 6. Deleting the lane's whole git dir (<common>/worktrees/<lane>) does not refuse copy-in: count a recorded lane that has vanished as changed. Add a test cell. 7. Link classifier uses POSIX-only os.geteuid, which raises AttributeError on Windows, and the symlink scanner returns a partial scan: make it portable and fail closed. 8. Docs nit: docs/04-do.md:530 overstates the change; say "no codex, gemini or generic builder" runs at cfg.root (claude still does until child-2). T3 publisher PATH mismatch is a host problem that fails the same way pre-patch; it is not this slice's to fix.
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
