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

Review #1029’s builder working-directory rules, fail-closed lane metadata audit, and suppression of hooks and fsmonitor in driver Git calls.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which checkouts may be edited, when Do must refuse, which metadata it must audit, and which driver Git calls this child covers (`brief.md:6`, `brief.md:39`). |
| C2 Reproduction (red pre-fix) | PASS | Five launch and diagnostic tests on the stashed base produced eight assertion failures. The frozen red leg also records the refusal and Git cases failing their behavior assertions (`template/tests/test_builder_sandbox.py:230`, `gate-logs/C4-verify.log:409`, `gate-logs/C4-verify.log:688`). |
| C3 Change | NEEDS-HUMAN | Decide whether to retain the documented custom-family `cwd_discovery=true` behavior in Do. It permits a non-Claude builder to run at the instance root without a worktree, contrary to the brief’s stated boundary (`template/pdca.toml.jinja:719`, `template/src/pdca_harness/leaves.py:3864`, `brief.md:5`). |
| C4 Verification (red→green) | PASS | The rerun launch and diagnostic fixtures passed after restoration. The frozen gate also ran all 34 sandbox tests green and recorded 39 red-leg assertion failures, including the Git-specific cases (`gate-logs/C4-verify.log:65`, `gate-logs/C4-verify.log:409`, `gate-logs/C4-verify.log:688`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the pre-Do hold validate every existing worktree’s backlink under the lane lock. A readable but incorrect backlink outside the active lane passes the hold, and a hold made before waiting on the lock can go stale before Git runs (`template/src/pdca_harness/leaves.py:3532`, `template/src/pdca_harness/leaves.py:3591`, `template/src/pdca_harness/leaves.py:2541`, `template/src/pdca_harness/leaves.py:2565`). |
| T1 Structure | PASS | Do admission and copy-in remain deterministic driver decisions, using the existing ownership and copy-in path (`template/src/pdca_harness/leaves.py:2530`, `template/src/pdca_harness/leaves.py:3970`, `AGENTS.md:63`). |
| T2 Shape | PASS | Docs lint, the 72-page render and internal-link audit, the tracked relative-link check, and the ADR index check passed locally (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Resolve the host’s Claude interactive publisher `PATH` mismatch before relying on the full-suite result. It was the sole underlying frozen failure and the same test passed locally on both trees (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`). |
| T4 Contribution | N/A | The gate ran before the contribution artifacts were drafted. The required substantive audit runs at publish (`check-gates.json:96`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Complete the prior-art search for the affected paths before sign-off. The path-scoped Git query returned only the synthetic base and the supplied evidence includes no closed or rejected work for those paths (`template/docs/INTEGRATION.md.jinja:83`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that this main-only first child is safe to ship with the documented raw-Git and builder-confinement residuals pending the follow-ups (`brief.md:31`, `docs/04-do.md:382`, `docs/04-do.md:493`). |

The pre-Do check also needs to enforce no-follow reads when `O_NOFOLLOW` is unavailable. The new capability probe silently drops the flag on those hosts. Can the metadata read enforce no-follow directly on supported hosts and fail closed otherwise? The audit depends on that guarantee when opening metadata (`template/src/pdca_harness/leaves.py:3360`).

The local runtime checks covered the seven updated companion test modules, evidence provenance, Do confinement, the focused builder fixtures, and the publisher test identified by the frozen T3 log. I used the frozen log for the Git-specific reproduction cases and for the complete T3 run. A separate local check with Git 2.53.0 and Git LFS 3.7.1 produced identical smudged contents in both worktrees. Stock Git made the lockable file read-only, while the driver helper left it writable (`docs/04-do.md:370`, `template/src/pdca_harness/worktree.py:84`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1029 (builder-sandbox base: no root, git audit)

I tried to refute the red→green proof, the edited-tree rule, the pre-Do hold, the post-build audit and the `worktree._git` hardening. The C4 proof holds up. The patch has four weak points, and I reproduced three of them with the production functions on git 2.53.

- NEEDS-HUMAN [impl] — **A planted fsmonitor or hook still runs as the driver in the lane, at the end-of-flow sweep.** The brief's attack is a builder that plants `.husky/fsmonitor` or `.husky/_/post-index-change` in the lane, with the target set to `core.fsmonitor=.husky/fsmonitor` and `core.hooksPath=.husky/_`. The patch closes it only for `worktree._git`, as the next `worktree.ensure` uses it. The default sweep (`sweep_worktrees = "clean"`, `template/src/pdca_harness/config.py:418`) still runs `git clean -ffdxq` and `git reset --hard` in the lane through sweep's own unhardened `_git` (`template/src/pdca_harness/sweep.py:48`, `:364-365`).
  - Reproduced on git 2.53: a plain `git -C <lane> clean -ffdxq` ran the planted `.husky/fsmonitor` twice before removing it, and `reset -q --hard` ran `post-index-change`. With `worktree._NO_HOOKS` (`worktree.py:84`) the marker stayed empty.
  - The residual list in `docs/04-do.md:387-390` names publish, `leaves.py` and `integrate.py`, but not `sweep.py`. The brief's out-of-scope list misses it too, so the reviewer had nothing to check it against.
  - Fix: `sweep.py:42` already imports `worktree`, so route the lane clean/reset (and `:235`/`:375` `prune`) through `worktree._git`. At a minimum, add `sweep.py` to the docs residual list.
- NEEDS-HUMAN [impl] — **The post-build audit undoes a legitimate `git worktree move` or `repair`, and the default sweep then orphans that worktree.** The audit treats any change to a recorded entry's `gitdir` as tampering and writes the old bytes back (`template/src/pdca_harness/leaves.py:3787-3789`). It does this for every entry under `<common>/worktrees/`, including worktrees that belong to a human or another run, without holding their lock. That is the rubric's "never sweep a worktree another run or a human still owns".
  - Reproduced with `leaves._git_links` → `git worktree move human-a human-b` → `leaves._git_redirects`. The audit rewrote `gitdir` back to `.../human-a/.git` and refused copy-in. The next `git worktree prune`, which the default sweep runs at `sweep.py:375`, then removed the entry ("gitdir file points to non-existent location"). `git -C human-b status` exits 128, so the human's worktree no longer works with git.
  - Fix: accept a changed recorded `gitdir` that `_leads_back` (as new entries already are, `leaves.py:3792-3793`), or only report it. `gitdir` is what `prune` reads, not where git looks for the repository. The lane's own `.git` is checked separately.
- NEEDS-HUMAN [impl] — **The pre-Do hold refuses a worktree that `git worktree add` is still creating, though the launch check accepts the same state.** `_bad_entries` (`leaves.py:3543`, used by the hold) flags a missing `commondir`. `_git_links` (`:3660`) accepts the same state on purpose, as "another lane's `git worktree add` under way". The hold runs before the lane lock (`leaves.py:2541` vs `:2565`), at the same time as other lanes' `worktree.ensure` and gate `worktree add`/`remove` (`leaves.py:6462-6513`).
  - Reproduced: I built the entry state `git worktree add` leaves for a moment (`locked`="initializing", `gitdir` written, no `commondir` yet). `_git_links` accepted it. `_git_hold_before_do` raised `DoRefused`, and its message tells the operator to `git worktree remove --force` a healthy lane that is still being created.
  - The post-build `fix(f, _COMMONDIR)` (`:3784`) has the same race. It writes into another lane's entry while that entry is being created or removed, and refuses copy-in when nothing is wrong.
  - The window is narrow, so this is P3. Fix: skip entries whose `locked` reads `initializing`, or treat a missing `commondir` the same way at hold and at launch.
- NEEDS-HUMAN [human] — **The brief's goal that "`worktree._git` cannot be turned into a code path the driver executes" holds for hooks and fsmonitor only, not for commands set in config.**
  - `_NO_HOOKS` (`worktree.py:84`) neutralises hooks and fsmonitor. It does not stop commands set in config: `filter.<drv>.smudge`/`process` on `reset --hard`, and `core.sshCommand` / `remote.<r>.uploadpack` on `fetch`, all set in the common dir's config.
  - The `config.worktree` allowlist also accepts any bytes equal to `<common>/config.worktree` (`leaves.py:3767-3770`), and nothing audits that file. So anyone who can write the common dir can write any per-worktree setting in the lane, not just sparse checkout's.
  - The docs mention this residual only as "the common dir's own `config` is not checked here" (`docs/04-do.md:384-386`). That bullet is about refs and objects reaching the primary, and does not say the driver's own git will run those commands.
  - This is the same reach as the documented common-dir residual, so I am not calling it a regression. A human should decide whether to reword the goal or state the residual as code the driver runs.
- **The C4 evidence stands.** The red leg (`gate-logs/C4-verify.log:157-690`) fails 39 new cells and subtests on assertions, not ImportErrors. The new test file passes on the patched tree when I re-run it (34 OK). It drives the production path through `driver.advance`, faking only `leaves._invoke_leaf_resilient` (`template/tests/test_builder_sandbox.py:174`). The hook cells use real git and include a control showing the fixture's plant runs without the fix (`:613-615`, `:631-633`). The six cells that also pass without the fix are no-regression cells that should pass both ways, not tautologies.
- **The non-gating T3 red is not caused by this patch.** `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`, `PATH` differs) fails the same way on a `git archive` of the pre-fix base. The root suite's `test_render_then_slice` runs the same rendered suite and hits the same failure (`gate-logs/T3-suite.log:1466`).
- **What I tried that held:**
  - a lane `.git` replaced by a directory: refused at hold, put back after the build;
  - the lane dir swapped for a symlink to the primary checkout or the instance: refused, because `.git` reads `"?"`; the swap to another lane is caught by the `gitdir` walk while that lane's entry still exists;
  - a FIFO or a sparse 64 GiB `gitdir`: the reads are capped and `O_NONBLOCK`;
  - whether an empty `core.fsmonitor=` turns fsmonitor off on git 2.53: it does;
  - escalation through a refused isolation-failure attempt: none, because `attempt_no` counts archives.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1029 (builder-sandbox-base-no-root-and-git-audit)

Lenses: correctness bugs the patch introduces, and reuse/simplification. Every line cited is in the patched tree at `$PDCA_TARGET`. This review is advisory and does not gate.

## Findings

- NEEDS-HUMAN [impl] — **The pre-Do hold and the launch record disagree on a missing `commondir`, and the post-build audit refuses copy-in when another lane is part-way through `git worktree add`.**
  - `_bad_entries` (`template/src/pdca_harness/leaves.py:3543`) flags a `worktrees/*` entry whose `commondir` is absent (`None != _COMMONDIR`). `_git_links` (`leaves.py:3660`) deliberately accepts `None` as "another lane's `git worktree add` under way".
  - So when lane B's `ensure` or a pinned/overflow `worktree add` is part-way through writing its entry, lane A's hold (`leaves.py:2541`, which runs before the lane lock at `:2565`) refuses Do with a "not git's" line.
  - After the build, the same window makes `_git_redirects` write `../..` into the other lane's entry and add it to `changed` (`leaves.py:3784`). This lane's copy-in is then refused, although the builder did nothing.
  - A recorded `gitdir` that another lane's `git worktree remove` is deleting has the same problem: `leaves.py:3787-3789` writes it back into an entry git is part-way through removing.
  - The refusals fail closed and do not open a hole, but they are false refusals under concurrent lanes.
  - Fix: share one entry check between `_bad_entries` and `_git_links` and give `_bad_entries` the same `None` tolerance. That also removes the duplicated commondir/gitdir checks. Consider not counting a missing file in an entry that existed at launch as builder-caused.
- NEEDS-HUMAN [impl] — **An isolation-failure refusal still records an attempt.** `_do_build_command` calls `_record_loop_attempt` (`leaves.py:3844`) and `worktree.ensure` before `_builder_edit_root` refuses (`leaves.py:3856`).
  - A Do refused for an isolation failure therefore appends to `loop-telemetry.json` and inflates `iterations_to_pass`, though no builder ran.
  - This differs from the stated contract at `leaves.py:2534-2535` ("a refused Do … counts no attempt"). The no-worktree refusal tests check that contract (`template/tests/test_builder_sandbox.py:274-277`), but the isolation-failure cell (`test_builder_sandbox.py:321-330`) does not.
  - Moving `_record_loop_attempt` below `_builder_edit_root` closes it, and costs nothing for the launched path. This is the same "partial state on failure" class the rubric names. The #235 `WorktreeError` path has the same order already, so that part is pre-existing.
- NEEDS-HUMAN [human] — **The documented residual "the common dir's own `config` is not checked" (`docs/04-do.md:384-386`) leaves `worktree._git` able to run a builder's command.**
  - The audit treats `<common>/` as reachable by the builder. With that same reach, a builder can set `core.sshCommand` (used by `fetch` at `worktree.py`'s `ensure`) or a `filter.<x>.smudge` driver plus `info/attributes` (run by `reset --hard`) in `<common>/config`.
  - The driver's next `_git` call would run it, and `_NO_HOOKS` (`template/src/pdca_harness/worktree.py:84`) does not cover it.
  - That partly contradicts the brief's goal that "`worktree._git` cannot be turned into a code path the driver executes". The success criterion, however, only asks for hooks and fsmonitor.
  - The decision for a human: is the residual accepted for this child with a follow-up issue reference (per the rubric's out-of-scope rule), or do the brief's goal and docs need narrowing to say so explicitly?
- NEEDS-HUMAN [impl] — **T3 (non-gating) is red.** One driver-suite failure shows up twice: in the root suite's rendered run and in the template run (`gate-logs/T3-suite.log:1466`, `:3495`). It is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive), with a `PATH` value mismatch.
  - The diff touches neither publish nor that test, and `_NO_HOOKS` changes argv, not env. So the failure looks pre-existing or environmental.
  - Confirm that by running the suite on base `38a145c`, and record the result before sign-off, so the red is not waved through as unrelated.
- **Minor simplification (P3, no tag needed):** with no worktree, `_in_place_target` runs twice per Do, from `_target_checkout` (`leaves.py:2540`) and again from `_builder_edit_root`. The second run re-checks under the lane lock, which is defensible. The fallback `_target_checkout` call inside `_do_build_command` is reachable only when no caller passes `target`, and a one-line comment there would make that clear.

## No issues found

- The `_NO_HOOKS` change: `core.fsmonitor=` being empty, and `/dev/null` as `hooksPath`.
- `_link_state`: it does not follow links (`O_NOFOLLOW`) and its reads are capped.
- `_put_back`: it swaps the file in with an atomic rename.
- The `finally` placement of `_after_builder`: one unconfined line per Do, and it also runs when the builder raises.
- The `refuse_with` ordering in `_bring_in`: what the builder planted is taken out before the refusal.
- The test-fixture migrations in the seven touched suites.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether to retain the documented custom-family `cwd_discovery=true` behavior in Do. It permits a non-Claude builder to run at the instance root without a worktree, contrary to the brief’s stated boundary (`template/pdca.toml.jinja:719`, `template/src/pdca_harness/leaves.py:3864`, `brief.md:5`).
- [ ] C5 Causal adequacy — Make the pre-Do hold validate every existing worktree’s backlink under the lane lock. A readable but incorrect backlink outside the active lane passes the hold, and a hold made before waiting on the lock can go stale before Git runs (`template/src/pdca_harness/leaves.py:3532`, `template/src/pdca_harness/leaves.py:3591`, `template/src/pdca_harness/leaves.py:2541`, `template/src/pdca_harness/leaves.py:2565`).
- [ ] T3 Runtime — Resolve the host’s Claude interactive publisher `PATH` mismatch before relying on the full-suite result. It was the sole underlying frozen failure and the same test passed locally on both trees (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`).
- [ ] T5 Judgment — Complete the prior-art search for the affected paths before sign-off. The path-scoped Git query returned only the synthetic base and the supplied evidence includes no closed or rejected work for those paths (`template/docs/INTEGRATION.md.jinja:83`).
- [ ] Validation — fitness-to-purpose — Confirm that this main-only first child is safe to ship with the documented raw-Git and builder-confinement residuals pending the follow-ups (`brief.md:31`, `docs/04-do.md:382`, `docs/04-do.md:493`).
- [ ] **A planted fsmonitor or hook still runs as the driver in the lane, at the end-of-flow sweep.** The brief's attack is a builder that plants `.husky/fsmonitor` or `.husky/_/post-index-change` in the lane, with the target set to `core.fsmonitor=.husky/fsmonitor` and `core.hooksPath=.husky/_`. The patch closes it only for `worktree._git`, as the next `worktree.ensure` uses it. The default sweep (`sweep_worktrees = "clean"`, `template/src/pdca_harness/config.py:418`) still runs `git clean -ffdxq` and `git reset --hard` in the lane through sweep's own unhardened `_git` (`template/src/pdca_harness/sweep.py:48`, `:364-365`).
- [ ] **The post-build audit undoes a legitimate `git worktree move` or `repair`, and the default sweep then orphans that worktree.** The audit treats any change to a recorded entry's `gitdir` as tampering and writes the old bytes back (`template/src/pdca_harness/leaves.py:3787-3789`). It does this for every entry under `<common>/worktrees/`, including worktrees that belong to a human or another run, without holding their lock. That is the rubric's "never sweep a worktree another run or a human still owns".
- [ ] **The pre-Do hold refuses a worktree that `git worktree add` is still creating, though the launch check accepts the same state.** `_bad_entries` (`leaves.py:3543`, used by the hold) flags a missing `commondir`. `_git_links` (`:3660`) accepts the same state on purpose, as "another lane's `git worktree add` under way". The hold runs before the lane lock (`leaves.py:2541` vs `:2565`), at the same time as other lanes' `worktree.ensure` and gate `worktree add`/`remove` (`leaves.py:6462-6513`).
- [ ] **The brief's goal that "`worktree._git` cannot be turned into a code path the driver executes" holds for hooks and fsmonitor only, not for commands set in config.**
- [ ] **The pre-Do hold and the launch record disagree on a missing `commondir`, and the post-build audit refuses copy-in when another lane is part-way through `git worktree add`.**
- [ ] **An isolation-failure refusal still records an attempt.** `_do_build_command` calls `_record_loop_attempt` (`leaves.py:3844`) and `worktree.ensure` before `_builder_edit_root` refuses (`leaves.py:3856`).
- [ ] **The documented residual "the common dir's own `config` is not checked" (`docs/04-do.md:384-386`) leaves `worktree._git` able to run a builder's command.**
- [ ] **T3 (non-gating) is red.** One driver-suite failure shows up twice: in the root suite's rendered run and in the template run (`gate-logs/T3-suite.log:1466`, `:3495`). It is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive), with a `PATH` value mismatch.
- [ ] **"No worktree" covers two different cases, and the brief's accept rule turns one of them into a never-mutate violation.** `worktree.ensure` returns None in two kinds of case:
- [ ] **"Unresolved target → refuse" is undefined against the code's own notion of "resolved".** `publish._checkout_path` (`publish.py:642-650`) always returns a path, defaulting to the sibling `<root>/../<name>`. `worktree._target` returns None for a *non-git* directory (`worktree.py:91`), which the docs call a supported fallback ("a target that isn't a worktree-capable git checkout falls back to editing in place", `docs/04-do.md:300-301`). The brief does not say whether a non-git target outside `cfg.root` is "resolved/accepted" or "unresolved/refused". It also does not say whether a bundle whose brief has no `Repo + branch target` (no `repo_spec`, `:88-89`) now hard-fails Do. That would regress every target-less instance. Pin both cases in the criterion with one cell each, and update the `docs/04-do.md:300-301` sentence, which the docs bullet does not list.
- [ ] **The hooks/fsmonitor goal claims more than the fix covers.** The goal says a lane's metadata cannot become "a code path the driver executes". The fix and its cell only cover `worktree._git` during the next `worktree.ensure`. Other driver git calls run against the same checkouts through raw `subprocess`, not `worktree._git`, and would still run a planted `core.fsmonitor` / hook:
- [ ] **Hidden second change: the hooks/fsmonitor fix also changes the shared `worktree._git` for its non-lane callers.** `worktree._git` is also used for the primary checkout's `fetch` / `worktree add` (`worktree.py:364-366,386`) and for the pinned/overflow worktrees in `leaves.py:5791-5842`. Neutralising hooks and fsmonitor for all of them is a behaviour change for operators whose primary repo relies on hooks such as `post-checkout` LFS (`git lfs install` sets hooks that `worktree add` triggers). The "Old tests" bullet does not cover this. Add a cell or a stated decision that primary-checkout hooks being skipped is intended (e.g. LFS smudge still works via filters, not hooks).
- [ ] **The Reuse source cannot be found from where Do runs.** The Reuse bullet points Do at `results/issue_977/iteration-v5/patch.diff`. No `results/issue_977/` exists in the target checkout (a Glob for `results/*977*` and `results/issue_977/**` finds nothing). If that file lives only in the harness instance, it sits outside the edited tree that this very change confines the builder to. The brief should give an absolute instance path, or quote the needed symbols. Otherwise the builder must re-derive them, or reach outside its sandbox to read them.
- [ ] **The success criterion needs too many cells to pass one review.** The brief claims "one logical fix" but covers six things:
- [ ] **No thread record to check the brief against.** `notes.json` and `sources/` are absent from this bundle, and there is no `dependency-state.json`. So the "human ruling: REFUSE" for monorepo, the "v5 probe" evidence, and the claim that #976/#950 are on `main` only (which drives "no `release/0.59` backport") cannot be checked here. A human should confirm the monorepo ruling and the no-backport call at sign-off.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the pre-Do hold validate every existing worktree’s backlink under the lane lock. A readable but incorrect backlink outside the active lane passes the hold, and a hold made before waiting on the lock can go stale before Git runs (`template/src/pdca_harness/leaves.py:3532`, `template/src/pdca_harness/leaves.py:3591`, `template/src/pdca_harness/leaves.py:2541`, `template/src/pdca_harness/leaves.py:2565`).; T3 Runtime — Resolve the host’s Claude interactive publisher `PATH` mismatch before relying on the full-suite result. It was the sole underlying frozen failure and the same test passed locally on both trees (`template/tests/test_leaf_workspace_admission.py:1462`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`).; **A planted fsmonitor or hook still runs as the driver in the lane, at the end-of-flow sweep.** The brief's attack is a builder that plants `.husky/fsmonitor` or `.husky/_/post-index-change` in the lane, with the target set to `core.fsmonitor=.husky/fsmonitor` and `core.hooksPath=.husky/_`. The patch closes it only for `worktree._git`, as the next `worktree.ensure` uses it. The default sweep (`sweep_worktrees = "clean"`, `template/src/pdca_harness/config.py:418`) still runs `git clean -ffdxq` and `git reset --hard` in the lane through sweep's own unhardened `_git` (`template/src/pdca_harness/sweep.py:48`, `:364-365`).; **The post-build audit undoes a legitimate `git worktree move` or `repair`, and the default sweep then orphans that worktree.** The audit treats any change to a recorded entry's `gitdir` as tampering and writes the old bytes back (`template/src/pdca_harness/leaves.py:3787-3789`). It does this for every entry under `<common>/worktrees/`, including worktrees that belong to a human or another run, without holding their lock. That is the rubric's "never sweep a worktree another run or a human still owns".; **The pre-Do hold refuses a worktree that `git worktree add` is still creating, though the launch check accepts the same state.** `_bad_entries` (`leaves.py:3543`, used by the hold) flags a missing `commondir`. `_git_links` (`:3660`) accepts the same state on purpose, as "another lane's `git worktree add` under way". The hold runs before the lane lock (`leaves.py:2541` vs `:2565`), at the same time as other lanes' `worktree.ensure` and gate `worktree add`/`remove` (`leaves.py:6462-6513`).; **The pre-Do hold and the launch record disagree on a missing `commondir`, and the post-build audit refuses copy-in when another lane is part-way through `git worktree add`.**; **An isolation-failure refusal still records an attempt.** `_do_build_command` calls `_record_loop_attempt` (`leaves.py:3844`) and `worktree.ensure` before `_builder_edit_root` refuses (`leaves.py:3856`).; **T3 (non-gating) is red.** One driver-suite failure shows up twice: in the root suite's rendered run and in the template run (`gate-logs/T3-suite.log:1466`, `:3495`). It is `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive), with a `PATH` value mismatch.. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
