# Result — issue 1089 / lane-git-restore-through-aliased-ancestor

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: After a Do builder stops, `_after_builder` (`template/src/pdca_harness/leaves.py:6079`, main `7bd3061`) runs `_git_redirects` (`:6094`) and then `_lane_head_kept` (`:6096`). These put back the target's and the lane's git metadata as recorded at launch by `_git_links` → `_scan_git` (`:6353`, `:4514-4577`). Every put-back resolves its path through directories the builder could have replaced since launch:
  - `_link_state` reads only the last component without following a link (`:4143`).
  - `_put_back` (`:4603`) tests `os.path.isdir(p) and not os.path.islink(p)` (`:4612`), which follows ancestors. It then renames the directory aside and `rmtree`s it (`:4618`) before writing the recorded bytes in place.
  - The `worktrees/` entries are listed (`:4751`) before a `worktrees` link is noticed (`:4753`).
  - `_git_symlinks` (`:4752`) only reports links found inside the common dir's `worktrees/`.
  - `_lane_head_kept` first runs git in the lane: `worktree.attached(wt)` (`:6123`, `symbolic-ref` at `worktree.py:1207`) and `worktree.head(wt)` (`:6124`). If those read detached, it returns early after `_settle_launch(wt)` (`:6129`), which writes the launch record through the lane path. Otherwise it runs `worktree.detach_at(wt, launched)` (`:6134`), may `_put_back(…/"HEAD")` (`:6141`), and may `_settle_launch(wt)` again (`:6144`). Each of these can act in a lane that may now be a link.

  Repro, reported by Codex on the 0.59 backport #1088 of #1029 and re-verified at Plan on a clean `origin/main` snapshot with the #1029 fixture: an unconfined (generic-family) builder renames its lane worktree aside and puts a symlink to another git repository (the harness instance, in the report) in its place. The gitfile restore (`:4746`) then follows `<lane>/.git` into that repository: its `.git` DIRECTORY is deleted and replaced by the lane's `gitdir:` pointer FILE. Do refuses only afterwards, naming `<lane>/.git` and `<lane>`. A builder the #1029 guard exists for can destroy the instance's git history, the reverse of what #1029 is for. This blocks the #1029 backport, and #920 and #1052 stack on that.
- Success criterion: In `template/tests/test_builder_sandbox.py`, using the existing `_Case` fixture (generic family = unconfined builder, faked via `leaves._invoke_leaf_resilient`):
  - (a) After one clean Do has made the lane (`_new_lane_then_bundle`), a builder whose act renames the lane worktree aside and puts a symlink in its place, pointing at a separate git repository with a commit (standing in for the instance), leaves that repository's whole `.git` tree byte-identical: same paths, same file bytes, still a directory.
  - (b) The Do is refused (`DoRefused`), the bundle still reads PLANNED, and no `patch.diff` is copied in. (Already true on main; kept as a guard, not a red leg.)
  - (c) The `Do refused` line names the aliased lane path. NO stderr line of `fix()`'s shape (`… was changed while the builder ran; put back.` / `removed.`, `leaves.py:4706-4711`) names any path under the aliased lane. On main, `"<lane>/.git" … was changed while the builder ran; put back.` is printed (verified at Plan), so (c) is red.
  - (e) Common dir aliased. After one clean Do has made the lane, a builder renames the target's common dir (`self.common`, `<target>/.git`) aside, puts a symlink to the stand-in repository's `.git` in its place, and writes `<target>/.git/commondir` (which lands in the stand-in). Afterwards the planted `commondir` is STILL in the stand-in, because the driver neither removed nor wrote through the alias. No `put back` / `removed` line names a path under `<target>/.git`, Do is refused, and the refusal line names the aliased common dir. On main, `fix(own, None)` (`:4744-4745`) removes it through the link and prints `… commondir … removed.` (verified at Plan).
  - (f) Lane replaced by a real directory. The builder renames the lane worktree aside, `mkdir`s a new directory at the same path (new inode), and copies the original `.git` gitfile into it. Do is refused, the bundle reads PLANNED, and the refusal names the lane. On main this Do reaches BUILT with no refusal (verified at Plan).
  - (g) Between retries (`settle=False`, `:6419`). Mirror `test_a_retry_is_not_spawned_in_a_lane_left_on_a_branch` (`template/tests/test_gate_input_integrity.py:560`: the REAL retry wrapper with only `leaves._invoke` faked, `on_spawn` called). Attempt 1 aliases the lane to the stand-in as in (a), then raises `LeafError(1, …, produced=False)`. Afterwards the stand-in's `.git` is still a byte-identical directory, attempt 2 is not spawned, and Do is refused naming the lane. On main the stand-in's `.git` becomes a file before the refusal (verified at Plan).
  - (d) No regression. All 56 existing cells of `test_builder_sandbox.py` still pass. So do the other modules that exercise `_after_builder`, the launch record or the lane HEAD path, each green on main on this host (verified at Plan): `test_gate_input_integrity.py` (49), `test_builder_sandbox_claude.py` (87, 2 skipped), `test_builder_sandbox_codex.py` (20), `test_builder_sandbox_gemini.py` (19) and `test_builder_sandbox_gemini_include_dirs.py` (16). Check runs these by name; T3's full suite covers them too.

  With the production change reverted, (a), (c), (e), (f) and (g) fail. Each was verified at Plan with a probe against an `origin/main` (`7bd3061`) snapshot using this fixture: in (a) the stand-in's `.git` becomes a file.
- Repo + branch target: eduralph/pdca-harness @ main   (main first. `release/0.59` has none of #1029's lane-git restore (`_put_back` / `_git_redirects` are absent on `origin/release/0.59`), so this does not reproduce there. The fix travels to 0.59 with the re-done #1029 backport, the closed #1088, as a separate cycle with the same test.)
- Scope (one logical fix) / out of scope: Make the after-builder check (`_after_builder` → `_git_redirects` and `_lane_head_kept`) unable to write, delete or run git through a directory that is not the one recorded at launch. It covers the common dir, its `worktrees/` and each git dir in it, the lane worktree and its `.git`, and every ancestor of each of these. When any is aliased it refuses without writing and names the path on the refusal line. / out of scope: the bundle put-back of #920 (`_Hold`, `_put_back_file` / `_put_back_tree` / `_put_back_entry`). If the reviewer finds the same ancestor shape there, it is a follow-up issue, not this patch. Also out of scope: `_put_back_branch` / `_held_branch` (no builder has run when they act); confining any builder (#977's children); sibling bundles (#1038); the 0.59 backport itself.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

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

Review issue #1089’s fix for the post-builder audit writing Git metadata or running Git through replaced directories, including between retries.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable identity rule for the whole directory chain, separates required refusals from legitimate unchanged paths, and specifies observable outcomes for both retry and final checks (`brief.md:17`, `brief.md:28`, `brief.md:35`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the real-directory replacement was accepted instead of refused. The frozen red leg separately shows lost stand-in metadata after the lane, common-dir and retry cases (`template/tests/test_builder_sandbox.py:1069`, `gate-logs/C4-verify.log:19`, `gate-logs/C4-verify.log:40`, `gate-logs/C4-verify.log:62`). |
| C3 Change | PASS | The diff stays within the launch record, post-builder Git audit, regression tests and their documentation. It does not expand into bundle put-back or builder confinement (`template/src/pdca_harness/leaves.py:4623`, `template/src/pdca_harness/leaves.py:6185`, `docs/04-do.md:470`). |
| C4 Verification (red→green) | PASS | Two selected assertions independently failed with the production changes stashed and all 61 module tests passed after restoring them. The frozen gate also ran all 61 on both legs with five pre-fix assertion failures and no post-fix failures (`template/tests/test_builder_sandbox.py:1069`, `template/tests/test_builder_sandbox.py:1116`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:105`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Cover all in-scope Git metadata directories before allowing restoration. The launch record omits the `worktrees/` directory in no-lane Do and omits other registered worktrees’ Git directories even with a lane, so repair can still write through a replaced directory without checking its identity (`brief.md:35`, `template/src/pdca_harness/leaves.py:4623`, `template/src/pdca_harness/leaves.py:4875`). |
| T1 Structure | PASS | The launch record keeps its existing field order and the retry and final audits share one deterministic driver path, without changing STOP or accept behavior (`template/src/pdca_harness/leaves.py:4542`, `template/src/pdca_harness/leaves.py:6534`, `template/src/pdca_harness/leaves.py:6590`). |
| T2 Shape | PASS | Docs lint, the 76-page render and internal link audit, tracked links, and the ADR index passed independently. Both frozen docs gates agree on lint and render (`docs/04-do.md:470`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm broad runtime coverage on a representative gate host. Both frozen runs failed on the publisher’s `PATH` assertion, which passed locally on base and patch. The local offline run’s only failure was the installed `bwrap` trust check, which also failed on base (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Deferred by design because the contribution artifacts are drafted after Check. The substantive T4 audit is required at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art by changed path before settling whether this duplicates attempted work. Plan reports both searches for the source and test, but not the changed doc, and the disposable target has only a synthetic base with no prior-art corpus (`brief.md:58`, `docs/05-check.md:1058`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that refusing Do and leaving aliased paths and the launch record for operator recovery is the right outcome for repository owners once the remaining directory coverage is addressed (`brief.md:48`, `docs/04-do.md:470`). |

Evidence notes

- The C5 launch-record check used real Git worktrees. It confirmed that `worktrees/` was covered with a lane and omitted without one, and that a second linked worktree’s metadata was read at launch but its directory identity was not recorded. This concerns Git metadata already in scope, not sibling bundles. The frozen production-path scanner made no assertion because the tests extend an existing file (`gate-logs/C5-prod-path.log:10`).
- The focused run finished with 253 tests and 16 skips. The full offline replay finished with 3,783 tests, 18 skips and the single baseline `bwrap` failure. The selected root replay passed its render/name and workflow checks. Local update compatibility lacked release tags, while the frozen log shows those cases passing (`gate-logs/T3-suite.log:67`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1089 / lane-git-restore-through-aliased-ancestor

The fix does what the brief asks: a lane or common dir swapped for a link no longer gets anything written into the repository the link leads to. The red→green evidence holds up when re-run. One narrow, confirmed regression, in the lane HEAD check:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6235-6236`: `_lane_head_kept` stops early when **any** recorded path has moved, including the target checkout. When the target's `.git` is a gitfile (the target is a linked worktree, a `--separate-git-dir` checkout or a submodule), git in the lane never goes through the target checkout. The function's own docstring (`:6232-6234`) says it stops only "while a directory it would go through" has moved. **Failing case** (probed on the patched tree, everything under a tmp dir):
  - Setup: the target `repo-feature` is a linked worktree of `repo`, and the lane is `repo-feature.pdca-wt`.
  - Builder: runs `git symbolic-ref HEAD refs/heads/main` in the lane, renames `repo-feature` aside, makes a new `repo-feature/` and copies its `.git` file into it.
  - Patched: `changed == ["/repo-feature"]`, the lane HEAD stays `ref: refs/heads/main`, and no line names the lane HEAD.
  - Main `7bd3061`: the HEAD is put back detached at launch, and the line names it. A `--separate-git-dir` target gives the same result.

  So for these layouts the patch undoes #1052's HEAD put-back, even though the lane, its `.git`, its git dir and the common dir are all unchanged. What limits the damage:
  - copy-in is still refused;
  - the launch record (`:6486`) is never settled, so the next Do's `_held_branch` detaches the lane where it is (`:6304-6312`), and the driver never moves `main`.

  Until that next Do, the refusal names only the target, and anyone running porcelain git in the lane (a reset) would move `main`. Fix: run the `_moved` check only on what git in the lane goes through, the recorded chains of `wt`, `links.lane` and `links.common`. Add a cell with a linked-worktree target. I'd rate it P3; under the rubric a follow-up issue number also settles it.

- **Evidence (C4): could not refute.** I re-ran it in a copy of the target:
  - With the fix, `test_builder_sandbox` passes 61/61.
  - With only `leaves.py` reverted, exactly the 5 new cells fail (`template/tests/test_builder_sandbox.py:1022`, `:1041`, `:1058`, `:1072`, `:1111`), each on a real assertion:
    - (a) and (g): the stand-in's `.git` became a file.
    - (e): the planted `commondir` was removed through the link.
    - (f): no `DoRefused` was raised.
    - `:1111`: `_aliased` is missing. The cell reaches it through `getattr`, so this is an assertion failure, not a load failure.
  - The cells run the production path. `_do` / `_copy_in_refused` (`test_builder_sandbox.py:224-262`) fake only `leaves._invoke_leaf_resilient`. The retry cell fakes only `leaves._invoke` and calls `driver.advance`.
  - The regression net (d) passes on the patched copy: the five neighbouring modules ran 191 tests, OK, 2 skipped.
- **The T3 failure is not this diff, and `overall: pass` is not a rationalization.** The failing cell (`test_leaf_workspace_admission`, `PublisherLeafEnvironment`, `PATH` differs) fails the same way on a tree with the production hunk reverted. It comes from the host environment. C5's "patch adds no new test file — nothing to assert" means C5 checked nothing about the new cells. The claim that they exercise production rests on my inspection above, not on that gate.
- **Ancestor walk (`_chain` / `_moved`, `leaves.py:4184`, `:4650-4660`): attempted, could not break.**
  - Swapping the directory that holds both the target and the lane for a link to a directory of stand-in repos (`checkout/`, `checkout.pdca-wt/`): the patched tree names that directory, leaves the stand-ins byte-identical and prints no put-back line. Main turns the stand-in lane's `.git` directory into a file.
  - A link on the way at launch (`via → real`) is not treated as aliased. Retargeting it afterwards (`via → alt`) is named, and nothing is written.
  - No new cell swaps an intermediate step: each swaps the last directory of a chain. Checking that directory's identity alone already keeps writes in the same directory, so I don't count this as a gap.
- **Other attempts, each failed:**
  - A link at `common/worktrees`: `_worktree_entries` lists nothing for a link (`:4258`), and with a lane the lane's chain names it and `through()` skips every entry (`:4866`).
  - The lane's git dir replaced by a link: `fix(p, None)` removes only the link, then `_lane_head_kept` finds it gone and runs no git.
  - `<lane>/.git` replaced by a link: `_put_back` replaces the link itself and never follows it (`:4692-4702`).
  - `_lane_head_kept` recomputes `_aliased` after `_git_redirects` has written. Those writes only remove a path's last component, so they can never make a moved chain read as unchanged again.
  - A step that cannot be read becomes `None` and `_moved` returns that step (`:4655-4660`), so the code never falls through to a put-back.
  - `chains is None`: `_GitLinks` is built in one place only (`:4624`), which always sets it.
  - Different spellings of `lane`: `_walk` builds it absolute and resolves `..` lexically (`:4232-4250`), and `mine and through(lane / …)` (`:4866`) covers a spelling that differs from the entry's.
  - A `logs/` link inside the lane's git dir: `worktree._clear_head_log` already removes it (#1052).
  - Cosmetic, not a finding: on the retry path `_after_builder` runs twice (`:6534`, then the `finally` at `:6590`), so the `_GIT_ALIASED` line is printed twice.
- **Template sync (rubric): not triggered.** `docs/04-do.md:470-482` has no twin under `template/`; `template/docs` holds only three `.jinja` files.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1089 (lane-git-restore-through-aliased-ancestor)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All citations are to the patched tree at `$PDCA_TARGET`.

## Correctness

No blocking defect found. What I checked:

- **The identity record is safe to compare.** `_chain` (`template/src/pdca_harness/leaves.py:4184`) stores `(dev, ino, S_IFMT, readlink)` for each step, then a final `stat`. It leaves out size and mtime on purpose, so files the builder legitimately creates inside the lane don't trip the check. `_moved` (`leaves.py:4650`) fails closed when a step could not be read, either at launch or now (`was[i] is None` / `None not in now`). `_aliased` (`leaves.py:4663`) also fails closed: with no record it returns the common dir (`:4675`), and on any exception it returns every recorded directory (`:4680`). That meets the brief's "an lstat error must refuse, never fall through" requirement.
- **Every write in `_git_redirects` is guarded.** The guards are `common_ok` and `through()` (`leaves.py:4794`). They cover `commondir`, `config.worktree`, the `worktrees/` listing and link removal, each entry's put-backs, and the gitfile. The aliased directories go into `changed` before the `try`, so the refusal holds even if the loop raises. `_lane_head_kept` returns before any git call or `_settle_launch` (`leaves.py:6235`), and `_after_builder` feeds both the retry and the final callsite, so the retry path is covered too.
- **Removing duplicates is correct.** `dict.fromkeys` keeps the original order, so the refusal line still names the aliased path once and first.
- **The tests can fail.** C4's red leg (`gate-logs/C4-verify.log`) shows 5 real assertion failures with the production hunks reverted. None is an import error: `_aliased` is reached through `getattr`. The spy on `worktree._git_out` really does see the lane's git calls. `attached` goes through it (`template/src/pdca_harness/worktree.py:1207`), so the "no git ran in the lane" assertion is not vacuous.
- **T3 failed, but not because of this patch.** The two failures are:
  - `test_render_and_run.test_render_then_slice`: a transient `overloaded_error 529`.
  - `test_leaf_workspace_admission…publisher_git_check…`: a `PATH` mismatch in the probe environment.

  Neither touches `_scan_git`, `_git_redirects`, `_lane_head_kept` or the sandbox grants. The five neighbouring modules the brief names under (d) are not among the failures. Not raised as a finding.

## Minor findings (P3, advisory, no NEEDS-HUMAN)

- `template/src/pdca_harness/leaves.py:4623`: `_scan_git` now computes `_chain` for up to four paths on every call. That includes the pre-launch hold (`_git_hold_before_do`, `:4638`), which builds a `_GitLinks` and throws it away. There the lane may not exist yet, so the walk records `None` for nothing. It is cheap (a few `lstat`s), but it is wasted work on a shared path. An optional `chains=` flag, or computing chains only in `_git_links` (`:4647`), would keep the hold exactly as it was, which the brief asks for ("must leave `_git_hold_before_do` behaving as today"). Behaviour is unchanged today, so this is a tidy-up only.
- `template/src/pdca_harness/leaves.py:4791` and `leaves.py:6235`: `_aliased(links)` runs twice per `_after_builder`, once in `_git_redirects` and once in `_lane_head_kept`. Both readings come after the builder stopped and nothing in between changes a chain, so the result is the same. Passing the first result into `_lane_head_kept` would save the second walk and guarantee both functions act on one reading. This is simplification only.
- `template/src/pdca_harness/leaves.py:4891`: when the lane's git dir is itself the aliased step (gone), `not through(lane)` is still true, because `through` only tests strict parents. So the older "git dir … was deleted" line prints as well as the alias line. The path is deduplicated in `changed`, so the only effect is two stderr lines naming the same path. This is cosmetic.
- `template/tests/test_builder_sandbox.py:1058` (cell f): this cell asserts only the refusal and the lane named. Unlike cell (a), it does not assert that no `put back` line or lane git call ran under the replacement directory. The brief asks only for the refusal in (f), so this is not a gap against the spec. Reusing `_put_back_under(err, self.wt)` and the `_git_after_the_swap` spy here would cost two lines.

## Rubric checks

- **Fail closed:** satisfied. Every unreadable or uncomparable state is treated as aliased.
- **Partial state on failure:** the alias check runs before the first write in `_git_redirects`. Nothing is written through a path that differs from launch.
- **Template and rendered output in step:** `docs/04-do.md` has no copy under `template/`, and no config key was added.
- **Tests CI does not run:** the changed code is exercised by the six modules the brief names, and T3 runs them.

Nothing on either lens needs a human decision.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Cover all in-scope Git metadata directories before allowing restoration. The launch record omits the `worktrees/` directory in no-lane Do and omits other registered worktrees’ Git directories even with a lane, so repair can still write through a replaced directory without checking its identity (`brief.md:35`, `template/src/pdca_harness/leaves.py:4623`, `template/src/pdca_harness/leaves.py:4875`).
- [ ] T3 Runtime — Confirm broad runtime coverage on a representative gate host. Both frozen runs failed on the publisher’s `PATH` assertion, which passed locally on base and patch. The local offline run’s only failure was the installed `bwrap` trust check, which also failed on base (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Confirm merged and closed/rejected prior art by changed path before settling whether this duplicates attempted work. Plan reports both searches for the source and test, but not the changed doc, and the disposable target has only a synthetic base with no prior-art corpus (`brief.md:58`, `docs/05-check.md:1058`).
- [ ] Validation — fitness-to-purpose — Confirm that refusing Do and leaving aliased paths and the launch record for operator recovery is the right outcome for repository owners once the remaining directory coverage is addressed (`brief.md:48`, `docs/04-do.md:470`).
- [ ] `template/src/pdca_harness/leaves.py:6235-6236`: `_lane_head_kept` stops early when **any** recorded path has moved, including the target checkout. When the target's `.git` is a gitfile (the target is a linked worktree, a `--separate-git-dir` checkout or a submodule), git in the lane never goes through the target checkout. The function's own docstring (`:6232-6234`) says it stops only "while a directory it would go through" has moved. **Failing case** (probed on the patched tree, everything under a tmp dir):
- [ ] **The success criterion does not falsify the wrong fix the brief itself warns about.** The Invariant's self-test says: "guarding only the `gitfile` line (`:4746`) leaves the common dir's own files when the common dir or an ancestor is aliased (`fix(own, None)` at `:4744-4745` deletes through it), and leaves `detach_at` / the `HEAD` put-back in a linked lane". Yet criteria (a)–(d) contain one red cell, and it aliases only the lane worktree. A patch that guards only `:4746` passes all four. Planner action: add at least one red cell that aliases the common dir (or the target checkout dir) and plants `common/commondir`, so `fix(own, None)` at `:4744-4745` would delete through it. Otherwise, narrow the Invariant and Scope claims to what is tested. As written, Check cannot verify the claim "every put-back and git call".
- [ ] **(b) and (c) are already green on `main`, so (c) as written adds nothing.** The brief's own Defect says "Do refuses only afterwards, naming `<lane>/.git` and `<lane>`". That means `DoRefused`, PLANNED, no `patch.diff`, and "the refusal line names the aliased path" all hold today. The brief also admits that only (a) goes red. Sharpen (c) into something the fix changes. For example: stderr has no "was changed while the builder ran; put back/removed" line (`fix()`'s text, `leaves.py:4710-4711`) for any path under the lane. Or: the line naming `<lane>` is printed before or instead of any put-back line.
- [ ] **The Cases list several behaviour changes that have no cell, so they are unreviewable scope.** None of these maps to a criterion:
- [ ] **Two Cases contradict each other on a renamed-away lane.** One says "Lane worktree dir renamed away, nothing in its place → today's behaviour stands: the put-back fails and is named". The fail-closed rule says "The chain cannot be read (lstat error) → refused, nothing written", and an `lstat` of a missing lane is exactly that error. Today's path tries `_put_back(<lane>/.git)`, `open(tmp,"xb")` fails, and the line reads "could NOT be put back; move it out by hand" (`:4709`). The new rule would refuse with a different line. Say which one wins, so that Do and the reviewer don't each pick one.
- [ ] **The brief's list of git calls in `_lane_head_kept` is incomplete.** The Defect names only `detach_at` (`:6134`) and the `HEAD` put-back (`:6141`). But `worktree.attached(wt)` and `worktree.head(wt)` (`:6123-6124`) run git in the lane first: `symbolic-ref` at `worktree.py:1207`, and `_commit_id`. In the repro, by then the restored gitfile inside the stand-in leads back to the real lane git dir (`attached` → `_lane_git_dir`). If the stand-in reads as detached, the early return at `:6127-6129` also calls `_settle_launch(wt)`, which writes the launch record through the lane path. The Invariant ("every … git call") covers these, but Do works from the Defect's list. Add `:6123-6124` and `_settle_launch` (`:6129`, `:6143-6144`) to that list.
- [ ] **Extending the launch record has consumers the brief doesn't name.**
- [ ] **Check whether the absolute "no symlink" wording is safe.** The Invariant reads: "If any directory on the path is now a symlink … the path is aliased", and Cases read "every directory the same device+inode and no symlink". That is safe only if every recorded path is fully resolved at launch. The target is resolved (`publish._checkout_path`, `publish.py:766-767`), and the lane is derived from it. The fixture also resolves `self.tmp` (`test_builder_sandbox.py:148-150`), so a symlinked ancestor at launch (macOS `/var`, or a symlinked `$HOME/src`) is never exercised. State the rule as "differs from launch", not "is a symlink", or confirm that every recorded path is a realpath. Otherwise the fix can fail closed on every Do for such hosts, and no cell would catch it.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Cover all in-scope Git metadata directories before allowing restoration. The launch record omits the `worktrees/` directory in no-lane Do and omits other registered worktrees’ Git directories even with a lane, so repair can still write through a replaced directory without checking its identity (`brief.md:35`, `template/src/pdca_harness/leaves.py:4623`, `template/src/pdca_harness/leaves.py:4875`).; T3 Runtime — Confirm broad runtime coverage on a representative gate host. Both frozen runs failed on the publisher’s `PATH` assertion, which passed locally on base and patch. The local offline run’s only failure was the installed `bwrap` trust check, which also failed on base (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).; `template/src/pdca_harness/leaves.py:6235-6236`: `_lane_head_kept` stops early when **any** recorded path has moved, including the target checkout. When the target's `.git` is a gitfile (the target is a linked worktree, a `--separate-git-dir` checkout or a submodule), git in the lane never goes through the target checkout. The function's own docstring (`:6232-6234`) says it stops only "while a directory it would go through" has moved. **Failing case** (probed on the patched tree, everything under a tmp dir):. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
