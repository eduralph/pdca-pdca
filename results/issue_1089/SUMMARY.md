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

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-c', 'model_reasoning_effort=high', '-c', 'sandbox_workspace_write.network_access=true', '--json']' returned non-zero exit status 1.).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — adversary

# Adversarial review — issue 1089 / lane-git-restore-through-aliased-ancestor

Lens: try to refute the red→green proof and the fix. Every `path:line` below is on the
patched target at `$PDCA_TARGET`. Probes ran under this leaf's scratch dir, against the
patched tree and against a `git archive HEAD` copy of the base (`7bd3061`).

## Finding

- NEEDS-HUMAN [human] — **A person's or a second `pdca` process's ordinary git activity now gets a whole Do refused that main accepted (P2/P3: it fails closed, but the build is thrown away).** The record keeps each `worktrees/` entry's inode (`template/src/pdca_harness/leaves.py:4620-4627`). After the build, `_moved` treats any recorded step with a new inode as moved (`leaves.py:4667-4669`). `_git_redirects` then names `worktrees/` itself, or any other worktree's git dir, as moved before it reads either (`leaves.py:4863-4867`). But git reuses a git-dir name once it is free, and the harness re-adds fixed names itself:
  - every plan-advisory leaf adds and removes `<mkdtemp>/target`, so its git dir is always `worktrees/target` (`leaves.py:9194`, `:9235`);
  - drift adds `<tmp>/wt` (`template/src/pdca_harness/drift.py:34`).

  Within one driver, Plan stays serial (`template/pdca.toml.jinja:30-32`), so this needs either a second `pdca` process against the same target (a plan review of another bundle, or `drift`, while a flow builds) or a person's own `git worktree remove` + `add` that reuses a name. Both are exactly the "another lane's or a person's git meanwhile" that the unchanged contract promises is "neither undone nor refused" (`docs/04-do.md:437-439`, `leaves.py:4750-4752`).

  **Concrete failing case** (probed in the `_Case` fixture):
  1. After `_new_lane_then_bundle()`, run `git worktree add --detach <tmp>/a/target origin/main` before the Do.
  2. The builder's act runs `git worktree remove --force <tmp>/a/target`, then `git worktree add --detach <tmp>/b/target origin/main`. That is two `_pinned_plan_target` lifetimes in a row.
  3. Patched: `DoRefused` naming `<common>/worktrees/target`. Base `7bd3061`: **BUILT**.

  A second variant: set `cfg.worktree = False` with a single other worktree `<tmp>/a/wt`. The act removes it (git deletes the emptied `worktrees/`) and adds `<tmp>/b/wt`. Patched: refused naming `<common>/worktrees`. Base: BUILT.

  Nothing is written or aliased in either case. Both are real directories that git made inside the recorded common dir. The new paragraph (`docs/04-do.md:483-485`) excuses only a git dir that was *removed*, not one removed and re-added, and the control cell `test_another_worktree_removed_meanwhile_is_left_to_git` tests removal only.

  This needs a human because it is a scope conflict, not a slip. Round 2 asked that a recorded git dir replaced by identical bytes on a new inode be refused, and in content that case cannot be told apart from git's own remove-then-add. Someone has to choose one of two rules:
  - keep "differs from launch" for other worktrees' git dirs and `worktrees/`, and reword the concurrency contract in both places; or
  - apply the identity test only where the driver writes or runs git (the common dir, the lane, the lane's git dir and their ancestors). For other entries, keep the existing content and back-link judgement plus the final-component link check.

## Refutation attempts that did not land

- **Red→green evidence holds.** I re-ran `tests.test_builder_sandbox` on the patched tree: 73/73 OK. The C4 red leg (`gate-logs/C4-verify.log`) has 16 failures among the 17 new cells. The 17th, `test_another_worktree_removed_meanwhile_is_left_to_git`, is a control that is meant to pass on red. The red failures are real assertion failures, not load errors. For example, `(a)`/`(g)` fail with "the stand-in's .git is no directory any more" and `(e)` with "None != b'/elsewhere/.git\n'". The `PUT_BACK` regex (`template/tests/test_builder_sandbox.py:71-72`) is live: it matched the base's `"<lane>/.git" … could NOT be put back` line, so `(c)` is not vacuous.
- **The cells run production code.** They drive `driver.advance` with only `leaves._invoke_leaf_resilient`, or for (g) and the exit-0 cell only `leaves._invoke`, faked. The git spy wraps `worktree._git_out` (`template/src/pdca_harness/worktree.py:119`), which every lane git (`_git`, `_commit_id`) goes through, so "no git ran in the lane" means something. The C5 row's "pass" proves nothing ("patch adds no new test file — nothing to assert"); this is my own check in its place.
- **Writes into lane git-dir children through a link.** I tried `logs/` swapped for a link to the instance's `.git/logs`. `_clear_head_log` already removes the link rather than following it (`worktree.py:310-331`, pre-existing #1052). `update-ref --no-deref HEAD` writes only `HEAD`, `HEAD.lock` and `logs/HEAD` in the lane git dir, whose chain is checked (`leaves.py:6256-6265`). I found no write into common-dir children such as `refs/` or `objects/`.
- **The launch sidecar.** `_settle_launch` removes `<lane>.launch` beside the lane (`worktree.py:814-818`). Its parent is a recorded step of `wt`, and all of `_lane_head_kept` is skipped while any step has moved (`leaves.py:6256-6265`).
- **`_GitLinks` consumers.** No test or source unpacks it by position any more (`leaves.py:4788`, `:5326`, `:5350`). `_git_hold_before_do` passes `made=False`, so `dirs` stays `None` and the hold is unchanged. The new `common=` keyword on `attached`/`head`/`detach_at`/`_lane_git_paths` defaults to the old behaviour. The one test mock (`tests/test_driver_slice.py:303`) uses `return_value`, so it accepts the new keyword.
- **The error path.** `_dir_id` returns `None` on any exception (`leaves.py:4185-4199`). A recorded `None` or a current `None` both count as moved (`leaves.py:4667`). An `lstat` error therefore refuses, and never falls through to a put-back, as the brief requires.
- **A builder process still running after the check.** The check and the put-back act on paths (`fix`: `through(f.parent)` then `_put_back`), so a descendant still alive afterwards could swap a directory between them. That breaks the brief's premise that the builder has stopped, and such a process can already damage the instance directly. It isn't a refutation of this diff.
- **T3 red is not from this patch.** `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`, `['PATH'] != []`) fails identically here on the patched tree and on the base. `test_render_and_run` only wraps that same driver-suite failure. The 3795-test driver run (`gate-logs/T3-suite.log`) shows no other failure, which covers the five neighbouring modules (d) names.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1089 (lane-git-restore-through-aliased-ancestor)

Lens: correctness bugs the patch introduces, and reuse/simplification/efficiency. Grounded on the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [human] — False refusal when `worktrees/` is deleted and recreated by other lanes' git during a no-lane Do. `_scan_git` records `<common>/worktrees` by inode whenever it exists at launch (`template/src/pdca_harness/leaves.py:4620-4627`). `_moved` treats any recorded step with a different `(dev, ino, type)` as moved (`leaves.py:4667`), and `_git_redirects` runs that check on `worktrees/` before listing it (`leaves.py:4863-4864`). With `cfg.worktree` off, the only entries may be other runs' host-CI overflow trees. `git worktree remove` deletes an emptied `worktrees/`, and the patch's own control cell asserts this (`template/tests/test_builder_sandbox.py:881`). So if `overflow_remove` (`worktree.py:1338-1345`) empties it and a concurrent gate's `git worktree add` (`worktree.py:1473`) recreates it while the builder runs, the new inode is named and copy-in is refused. The same applies when another worktree's git dir is removed and re-added under the same name. #1029's contract says another lane's git "is neither undone nor refused" (`leaves.py:4751-4752`). The patch keeps that for remove alone (`leaves.py:4859-4862`), not for remove-then-add. This is fail-closed (a refusal, not a write through an alias), and the iteration-2 finding asked for exactly this strictness on same-bytes replacements. So the trade-off between strict identity and tolerating concurrent lanes is a design call. Either accept it and document it in `docs/04-do.md`, or loosen it for non-own entries.
- Note (no action): identity is `(st_dev, st_ino, type)` (`leaves.py:4185-4199`). If a builder deletes the lane outright and `mkdir`s a new one, the filesystem can reuse the inode number and the swap goes unseen. The put-back then lands in the builder's own new directory, not in another repository, so the #1089 harm (writing into the instance's `.git`) does not follow. The brief chose this identity test, so this is recorded as a limit, not a defect.
- Note (no action): `through()` walks the whole ancestor chain (`/` downward) with `lstat`/`stat` on every `fix`/`leave` and every `worktrees/` entry (`leaves.py:4798-4802`, `4866-4867`). That costs O(entries × depth) syscalls once per builder stop. This is negligible and not a hot path, so caching is not worth adding.

## Checked and clean

- Fail-closed paths: an `lstat`/`stat` error gives `_dir_id` → `None`, which `_moved` always counts as moved (`leaves.py:4198-4199`, `4667-4668`). It never falls through to a put-back, which matches the brief's unasserted "chain cannot be read" case.
- `_lane_head_kept` checks the lane worktree, its git dir and the common dir before any `attached`/`head`/`detach_at`/`HEAD` write or `_settle_launch` (`leaves.py:6255-6265`). The sidecar `_settle_launch` writes sits in `wt.parent` (`worktree.py:814-818`), which is on the checked chain. Passing `common=` into `_lane_git_paths` (`worktree.py:207-208`) stops git from running in the target checkout. The `None` default keeps the other callers (`worktree.py:490`, `1244`, `1276`; `leaves.py:6331-6343`, `6488`) behaving as before.
- `_GitLinks.dirs` was added last with a default (`leaves.py:4545`). The only positional unpack was switched to attribute access (`leaves.py:4788`). `_git_hold_before_do` (`made=False`) records nothing and refuses on nothing new, and `_git_denies`/`_git_writes` read only `common`/`lane` (`leaves.py:5326`, `5350`).
- Both callsites, retry (`leaves.py:6565`) and final (`leaves.py:6621`), reach the check through `_after_builder`. The new `dict.fromkeys` dedup changes only how often each path is named, not whether Do is refused.
- Tests: the new cells use the real `_Case` fixture and real git repos with commits. The git spy wraps `worktree._git_out`, which every driver git goes through (`worktree.py:104-119`). The cells import no symbol the patch adds. `gate-logs/C4-verify.log` shows 16 of 73 red without the fix and all green with it. A doc-only change to `docs/04-do.md` needs no template counterpart, since it is not rendered.
- Gates: the T3 failure is unrelated to this diff. One part is the publisher `PATH` assertion in `test_leaf_workspace_admission` (`gate-logs/T3-suite.log:2107`, `5914`), already known from earlier rounds. The other is a transient `overloaded_error 529` in `test_render_then_slice` (`gate-logs/T3-suite.log:83-95`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [x] **A person's or a second `pdca` process's ordinary git activity now gets a whole Do refused that main accepted (P2/P3: it fails closed, but the build is thrown away).** The record keeps each `worktrees/` entry's inode (`template/src/pdca_harness/leaves.py:4620-4627`). After the build, `_moved` treats any recorded step with a new inode as moved (`leaves.py:4667-4669`). `_git_redirects` then names `worktrees/` itself, or any other worktree's git dir, as moved before it reads either (`leaves.py:4863-4867`). But git reuses a git-dir name once it is free, and the harness re-adds fixed names itself:
- [x] False refusal when `worktrees/` is deleted and recreated by other lanes' git during a no-lane Do. `_scan_git` records `<common>/worktrees` by inode whenever it exists at launch (`template/src/pdca_harness/leaves.py:4620-4627`). `_moved` treats any recorded step with a different `(dev, ino, type)` as moved (`leaves.py:4667`), and `_git_redirects` runs that check on `worktrees/` before listing it (`leaves.py:4863-4864`). With `cfg.worktree` off, the only entries may be other runs' host-CI overflow trees. `git worktree remove` deletes an emptied `worktrees/`, and the patch's own control cell asserts this (`template/tests/test_builder_sandbox.py:881`). So if `overflow_remove` (`worktree.py:1338-1345`) empties it and a concurrent gate's `git worktree add` (`worktree.py:1473`) recreates it while the builder runs, the new inode is named and copy-in is refused. The same applies when another worktree's git dir is removed and re-added under the same name. #1029's contract says another lane's git "is neither undone nor refused" (`leaves.py:4751-4752`). The patch keeps that for remove alone (`leaves.py:4859-4862`), not for remove-then-add. This is fail-closed (a refusal, not a write through an alias), and the iteration-2 finding asked for exactly this strictness on same-bytes replacements. So the trade-off between strict identity and tolerating concurrent lanes is a design call. Either accept it and document it in `docs/04-do.md`, or loosen it for non-own entries.
- [x] **The success criterion does not falsify the wrong fix the brief itself warns about.** The Invariant's self-test says: "guarding only the `gitfile` line (`:4746`) leaves the common dir's own files when the common dir or an ancestor is aliased (`fix(own, None)` at `:4744-4745` deletes through it), and leaves `detach_at` / the `HEAD` put-back in a linked lane". Yet criteria (a)–(d) contain one red cell, and it aliases only the lane worktree. A patch that guards only `:4746` passes all four. Planner action: add at least one red cell that aliases the common dir (or the target checkout dir) and plants `common/commondir`, so `fix(own, None)` at `:4744-4745` would delete through it. Otherwise, narrow the Invariant and Scope claims to what is tested. As written, Check cannot verify the claim "every put-back and git call".
- [x] **(b) and (c) are already green on `main`, so (c) as written adds nothing.** The brief's own Defect says "Do refuses only afterwards, naming `<lane>/.git` and `<lane>`". That means `DoRefused`, PLANNED, no `patch.diff`, and "the refusal line names the aliased path" all hold today. The brief also admits that only (a) goes red. Sharpen (c) into something the fix changes. For example: stderr has no "was changed while the builder ran; put back/removed" line (`fix()`'s text, `leaves.py:4710-4711`) for any path under the lane. Or: the line naming `<lane>` is printed before or instead of any put-back line.
- [x] **The Cases list several behaviour changes that have no cell, so they are unreviewable scope.** None of these maps to a criterion:
- [x] **Two Cases contradict each other on a renamed-away lane.** One says "Lane worktree dir renamed away, nothing in its place → today's behaviour stands: the put-back fails and is named". The fail-closed rule says "The chain cannot be read (lstat error) → refused, nothing written", and an `lstat` of a missing lane is exactly that error. Today's path tries `_put_back(<lane>/.git)`, `open(tmp,"xb")` fails, and the line reads "could NOT be put back; move it out by hand" (`:4709`). The new rule would refuse with a different line. Say which one wins, so that Do and the reviewer don't each pick one.
- [x] **The brief's list of git calls in `_lane_head_kept` is incomplete.** The Defect names only `detach_at` (`:6134`) and the `HEAD` put-back (`:6141`). But `worktree.attached(wt)` and `worktree.head(wt)` (`:6123-6124`) run git in the lane first: `symbolic-ref` at `worktree.py:1207`, and `_commit_id`. In the repro, by then the restored gitfile inside the stand-in leads back to the real lane git dir (`attached` → `_lane_git_dir`). If the stand-in reads as detached, the early return at `:6127-6129` also calls `_settle_launch(wt)`, which writes the launch record through the lane path. The Invariant ("every … git call") covers these, but Do works from the Defect's list. Add `:6123-6124` and `_settle_launch` (`:6129`, `:6143-6144`) to that list.
- [x] **Extending the launch record has consumers the brief doesn't name.**
- [x] **Check whether the absolute "no symlink" wording is safe.** The Invariant reads: "If any directory on the path is now a symlink … the path is aliased", and Cases read "every directory the same device+inode and no symlink". That is safe only if every recorded path is fully resolved at launch. The target is resolved (`publish._checkout_path`, `publish.py:766-767`), and the lane is derived from it. The fixture also resolves `self.tmp` (`test_builder_sandbox.py:148-150`), so a symlinked ancestor at launch (macOS `/var`, or a symlinked `$HOME/src`) is never exercised. State the rule as "differs from launch", not "is a symlink", or confirm that every recorded path is a realpath. Otherwise the fix can fail closed on every Do for such hosts, and no cell would catch it.
- [x] T5 Judgment — Confirm merged and closed/rejected prior art by changed path before settling whether this duplicates attempted work. Plan reports both searches for the source and test, but not the changed doc, and the disposable target has only a synthetic base with no prior-art corpus (`brief.md:58`, `docs/05-check.md:1058`).
- [x] T5 Judgment — Confirm merged and closed/rejected prior art by all affected paths before treating this as independent work. The brief records searches for `leaves.py` and `test_builder_sandbox.py` but not `worktree.py` or `docs/04-do.md`, and the disposable snapshot has one commit and no remote (`brief.md:58`).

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
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#1089 sign-off): strict identity check on other worktrees' git dirs / `worktrees/` refuses Do on concurrent remove-then-add (second pdca, drift, a person); reconcile with #1029's "neither undone nor refused" contract — reword it, or loosen to paths the driver writes/runs git through.
