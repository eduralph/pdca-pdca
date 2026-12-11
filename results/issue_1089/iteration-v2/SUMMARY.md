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

Issue #1089 prevents post-builder Git repair from acting through replaced lane or Git metadata directories, including between retries.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable fail-closed boundary and distinguishes a replacement from a symlink already present at launch (`brief.md:17`, `brief.md:28`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the new tests retained, 11 assertions failed. The stand-in's `.git` ceased to be a directory in both the final-attempt and retry cases (`template/tests/test_builder_sandbox.py:1033`, `gate-logs/C4-verify.log:88`, `gate-logs/C4-verify.log:113`). |
| C3 Change | PASS | The patch stays within launch-time Git bookkeeping and post-builder repair, without taking on bundle restoration or pre-builder branch repair (`brief.md:35`, `template/src/pdca_harness/leaves.py:6482`, `template/src/pdca_harness/leaves.py:6604`). |
| C4 Verification (red→green) | PASS | The same 67-test module went from 11 assertion failures to all 67 passing after stash pop, matching the frozen C4 result (`template/tests/test_builder_sandbox.py:1037`, `gate-logs/C4-verify.log:255`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Enforce the fail-closed rule for recorded `worktrees/` and sibling Git directories before inspecting them. In two independent checks, identical bytes on new inodes still produced `BUILT` and copied in `patch.diff` (`brief.md:35`, `template/src/pdca_harness/leaves.py:4849`, `template/src/pdca_harness/leaves.py:4862`). |
| T1 Structure | PASS | Retry and final checks use the same deterministic audit, with no change to gate control or PR transition authority (`template/src/pdca_harness/leaves.py:6548`, `template/src/pdca_harness/leaves.py:6604`). |
| T2 Shape | PASS | The changed guide renders with no broken internal links. Local lint, render, relative-link, and ADR checks pass, consistent with the two frozen docs runs (`docs/04-do.md:470`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm broad-suite coverage on a representative host. The frozen runs failed the publisher `PATH` assertion, which passed locally on base and patch. Local full runs instead hit the installed `bwrap` trust failure, also present on base (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art by all affected paths before treating this as independent work. The brief records searches for `leaves.py` and `test_builder_sandbox.py` but not `worktree.py` or `docs/04-do.md`, and the disposable snapshot has one commit and no remote (`brief.md:58`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the fail-closed boundary gives operators the right trade-off between protecting repository state and interrupting Do when legitimate concurrent Git activity replaces metadata (`brief.md:48`, `docs/04-do.md:481`). |

The two C5 checks reused the existing temporary Git fixture without changing any Git metadata bytes. Replacing either a previously recorded sibling Git directory or its `worktrees/` parent changed the inode, but the audit still read beneath the replacement and accepted copy-in. The shipped sibling cases change `commondir` after replacement, which forces the repair path and misses the identity-only case (`template/tests/test_builder_sandbox.py:1149`, `review-identity.log:6`, `review-identity.log:7`). A separate injected lane identity-read error did refuse and ran no Git in the lane (`review-identity.log:8`). The frozen production-path scan had no new file to inspect. The re-run exercised the real driver and retry wrapper from the existing test module (`gate-logs/C5-prod-path.log:10`, `template/tests/test_builder_sandbox.py:229`, `template/tests/test_builder_sandbox.py:1133`).

The six named regression modules plus the publisher check ran 259 cases with 16 host or opt-in skips and no failures. The full offline and rendered suites each ran 3,789 cases with only the `bwrap` failure described above. The local update-compat group could not run because the snapshot has no release tags, while the frozen root run shows it passing (`tests/test_update_compat.py:244`, `gate-logs/T3-suite.log:68`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1089 / lane-git-restore-through-aliased-ancestor

Verdict: **could not refute.** I ran the red→green proof again, attacked the fix with 12 probe cells on the patched tree, and checked the claims the review leans on. No input I found writes, removes or runs git through an aliased directory. No NEEDS-HUMAN findings. The P3 items below are worth a follow-up issue; none needs another rebuild.

## The evidence

- **Red→green is real, not a load failure.** `gate-logs/C4-verify.log` shows all 11 new cells failing on real assertions when the production hunks are reverted. For example, in (a) the stand-in's `.git` is no longer a directory (`template/tests/test_builder_sandbox.py:1033`), and in (f) `None is not an instance of DoRefused`. With the fix: 67/67. I ran it again on `$PDCA_TARGET`: 67/67 OK. The five neighbouring modules from (d) pass 191 tests with 2 skipped, which matches the brief's 49+87+20+19+16.
- **The cells run the production path, not a copy.** (a)–(f) and the worktrees/git-dir cells go through `driver.advance` → `_do_build_launch` → `_after_builder` (`template/src/pdca_harness/leaves.py:6604`). (g) uses the real retry wrapper with only `leaves._invoke` faked (`leaves.py:6548`). The git spy wraps `worktree._git_out`, which every lane git call goes through, including `detach_at`'s `_git`. Note that C5's "pass" proves nothing: `gate-logs/C5-prod-path.log` says "patch adds no new test file — nothing to assert". The review should not cite C5 as evidence; the production-path claim rests on reading the cells.
- **T3's red is not this patch.** The only offline failure is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`gate-logs/T3-suite.log:2106`, `:5913`). The same test fails the same way (`['PATH'] != []`) on a clean `git archive HEAD` copy of the base on this host. `test_render_then_slice` fails only because the rendered suite contains that same test.

## Attempts on the fix (each run as a probe cell; the stand-in's `.git` stayed byte-identical in every one)

- **The lane's git dir swapped for a link to the stand-in's `.git`.** The link is removed, not followed (`leaves.py:4856-4858`). `_lane_head_kept` stops at `_moved(links.lane)` (`leaves.py:6238-6248`) and no git runs. Refused, naming the lane's git dir.
- **`worktrees/` swapped for a link into the stand-in**, which holds a same-named lane copy with HEAD attached. `fix(wts, None)` unlinks the link (`leaves.py:4852-4853`), and `through(lane.parent)` names `worktrees/`. Refused, and no git runs.
- **The lane's `logs/` linked to the stand-in's `logs/`, with HEAD attached to `main`.** #1052's `_clear_head_log` (`worktree.py:310-331`) takes the link out before `update-ref`, and HEAD is put back. Stand-in untouched.
- **The target checkout (an ancestor of the common dir) swapped for a link to the stand-in repo, with `commondir` planted through it.** `through(common)` stops at the first moved step (`leaves.py:4838`, `_moved` at `:4665-4669`). The planted file stays in the stand-in. Refused, naming the checkout. This is the brief's unasserted "target / ancestor" variant of (e).
- **The lane's `.git` swapped for a link to the stand-in's `.git` directory.** `_put_back` replaces the link itself (`leaves.py:4682-4692`). Stand-in untouched.
- **No-lane Do: no `worktrees/` at launch, then the builder plants `worktrees` as a link into the stand-in.** The unrecorded step must be a real directory (`leaves.py:4668`). The link is unlinked, not followed.
- **Lane aliased on the final attempt, with a real spawn (`on_spawn` called), and again with a retry.** Refused both times, the launch record stays, and the next Do is held before launch by `_git_hold_before_do` with the stand-in still intact.
- **No false positives.** A clean second Do reaches BUILT. A builder that runs `git worktree add` then `git worktree prune` for a scratch tree in the lane still reaches BUILT. Concurrent changes to another lane's entry only change the wording of a refusal that would happen anyway, because `through(p)` is consulted only inside `fix` / `leave` (`leaves.py:4795`, `:4804`).
- **The unasserted "chain cannot be read" case, reviewed as code.** `_dir_id` returns None on any exception (`leaves.py:4198-4199`). `_moved` counts as moved a step recorded as None, a step whose id changed, and an unrecorded step that reads None or is not a directory (`leaves.py:4667-4669`). With no record (`dirs is None`) it returns the path itself (`:4663-4664`). So this case fails closed and never falls through to a put-back.
- **Out of reach or within the spec, so not raised.** A daemon that outlives the builder and swaps a directory between `_moved` and the write breaks the brief's "once the builder has stopped" premise, and such a builder could destroy the instance directly anyway. An inode reused after `rm -rf lane && mkdir lane` matches the brief's own "same `lstat` identity" definition and writes only into the builder's own directory (tmpfs here: 0 of 200 reused).

## Claims the review may have accepted without checking

- **P3: the "nothing was read" wording is false.** It appears in the message at `template/src/pdca_harness/leaves.py:4011-4013` and in the docs at `docs/04-do.md:470`. Concrete case: a no-lane Do where `worktrees/` is swapped for a real copy (the cell `test_a_worktrees_dir_swapped_with_no_lane_is_not_written_through`). After the swap, `_worktree_entries` / `_git_symlinks` (`leaves.py:4849-4850`) and `_link_state` / `settings_kept` (`:4862`, `:4875`) read `other-lane/commondir`, `gitdir` and `config.worktree` through the moved directory. A spy on `leaves._link_state` recorded 5 such reads. Only then does `fix` → `through` name `worktrees/` with "nothing was read … through it". The reads are harmless: capped, `O_NOFOLLOW|O_NONBLOCK`, and nothing is written. The docstring at `:4766-4771` limits the rule for `worktrees/` entries to writes, but the printed message and the docs' first sentence do not. Fix the wording or open a follow-up issue; it is not a safety defect.
- **P3: one docs claim is not pinned by any cell.** The docstring says the launch record "stays" when a moved directory stops `_lane_head_kept` (`leaves.py:6235-6236`, `docs/04-do.md:478-479`). `_Fake` never calls `on_spawn` (`template/tests/test_builder_sandbox.py:159-169`), so cells (a), (e) and (f) end in the "no builder started" clean-up at `leaves.py:6402-6407`. That clean-up settles the record, which production never does once a builder has spawned. Cell (g) uses the real wrapper but does not assert the record. My real-spawn probe shows the claim holds today. Leave it as a follow-up if wanted; it is not in the success criterion.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1089 (lane-git-restore-through-aliased-ancestor)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every
citation is on the patched tree at `$PDCA_TARGET`. I ran `tests.test_builder_sandbox` and
`tests.test_gate_input_integrity` there, with TMPDIR set to my sandbox: 116 tests, all OK.

**Verdict:** I found no correctness defect in the patch. Every write and every git call after
the builder stops now goes through `_moved` first. That covers `fix`/`leave` through
`through()`, the common dir gate, the gitfile, the lane git dir and `_lane_head_kept`.
A `_dir_id` read that fails returns `None`, and `_moved` treats that as moved, so the error
path refuses and never falls through to a put-back. That meets the brief's unasserted
`lstat`-error case. `_GitLinks.dirs` is added last with a default. The positional unpack at
the old `:4697` is replaced by attribute access. `_git_hold_before_do` (`made=False`) records
nothing, so the hold and `_git_denies`/`_git_writes` are unchanged.

## Findings

- `template/src/pdca_harness/leaves.py:4862` (with `docs/04-do.md:470`,
  `leaves.py:4766` and the `_GIT_MOVED` text at `leaves.py:4011`): the docs, the docstring
  and the operator message all say "nothing was **read** … through it". The `worktrees/`
  entry loop still reads `commondir`/`gitdir`/`config.worktree` (`_link_state`,
  `settings_kept`) in an entry or a `worktrees/` that has been replaced. The `through()`
  check only runs later, inside `fix`/`leave`. The brief's invariant covers only writes,
  renames, deletes and git calls, and nothing is written, so this is not a safety bug. It is
  a P3 wording mismatch: either reword to "put back, removed or run through", or call
  `through(p)` at the top of each entry iteration. The second option is also a small
  simplification, because the per-file `through(f.parent)` calls for that entry would then be
  redundant.
- `template/src/pdca_harness/leaves.py:6237-6241`: `_lane_head_kept` repeats the
  "first moved step, de-duplicated into `moved`" logic of `through()` in `_git_redirects`
  (`leaves.py:4785-4792`). A small module-level helper, for example
  `_moved_all(links, paths) -> list[Path]`, could serve both. This is a reuse nit (P3),
  not a defect.
- `template/src/pdca_harness/leaves.py:4654` (`_moved`): every `fix`/`leave` call re-`lstat`s
  the whole chain from `/` down to the file's directory. This runs once per Do or retry, on
  a handful of files, so the cost is negligible. Caching per directory within one
  `_git_redirects` call is optional, and I'm noting it only for completeness (P3, no action
  needed).
- Gate evidence: T3's only failure is
  `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`, `gate-logs/T3-suite.log:2106`, `:5913`). It shows up again nested inside
  `test_render_then_slice` (`:83`). That test touches none of the patched code, and the
  iteration-1 carry-forward says it fails the same way on base. It is host environment, not
  a regression from this diff. C4 is red without the fix and green with it
  (`gate-logs/C4-verify.log`).

No NEEDS-HUMAN items: all of the above are advisory P3 notes on a diff that is otherwise
clean on both lenses.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Enforce the fail-closed rule for recorded `worktrees/` and sibling Git directories before inspecting them. In two independent checks, identical bytes on new inodes still produced `BUILT` and copied in `patch.diff` (`brief.md:35`, `template/src/pdca_harness/leaves.py:4849`, `template/src/pdca_harness/leaves.py:4862`).
- [ ] T3 Runtime — Confirm broad-suite coverage on a representative host. The frozen runs failed the publisher `PATH` assertion, which passed locally on base and patch. Local full runs instead hit the installed `bwrap` trust failure, also present on base (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Confirm merged and closed/rejected prior art by all affected paths before treating this as independent work. The brief records searches for `leaves.py` and `test_builder_sandbox.py` but not `worktree.py` or `docs/04-do.md`, and the disposable snapshot has one commit and no remote (`brief.md:58`).
- [ ] Validation — fitness-to-purpose — Decide whether the fail-closed boundary gives operators the right trade-off between protecting repository state and interrupting Do when legitimate concurrent Git activity replaces metadata (`brief.md:48`, `docs/04-do.md:481`).
- [ ] **The success criterion does not falsify the wrong fix the brief itself warns about.** The Invariant's self-test says: "guarding only the `gitfile` line (`:4746`) leaves the common dir's own files when the common dir or an ancestor is aliased (`fix(own, None)` at `:4744-4745` deletes through it), and leaves `detach_at` / the `HEAD` put-back in a linked lane". Yet criteria (a)–(d) contain one red cell, and it aliases only the lane worktree. A patch that guards only `:4746` passes all four. Planner action: add at least one red cell that aliases the common dir (or the target checkout dir) and plants `common/commondir`, so `fix(own, None)` at `:4744-4745` would delete through it. Otherwise, narrow the Invariant and Scope claims to what is tested. As written, Check cannot verify the claim "every put-back and git call".
- [ ] **(b) and (c) are already green on `main`, so (c) as written adds nothing.** The brief's own Defect says "Do refuses only afterwards, naming `<lane>/.git` and `<lane>`". That means `DoRefused`, PLANNED, no `patch.diff`, and "the refusal line names the aliased path" all hold today. The brief also admits that only (a) goes red. Sharpen (c) into something the fix changes. For example: stderr has no "was changed while the builder ran; put back/removed" line (`fix()`'s text, `leaves.py:4710-4711`) for any path under the lane. Or: the line naming `<lane>` is printed before or instead of any put-back line.
- [ ] **The Cases list several behaviour changes that have no cell, so they are unreviewable scope.** None of these maps to a criterion:
- [ ] **Two Cases contradict each other on a renamed-away lane.** One says "Lane worktree dir renamed away, nothing in its place → today's behaviour stands: the put-back fails and is named". The fail-closed rule says "The chain cannot be read (lstat error) → refused, nothing written", and an `lstat` of a missing lane is exactly that error. Today's path tries `_put_back(<lane>/.git)`, `open(tmp,"xb")` fails, and the line reads "could NOT be put back; move it out by hand" (`:4709`). The new rule would refuse with a different line. Say which one wins, so that Do and the reviewer don't each pick one.
- [ ] **The brief's list of git calls in `_lane_head_kept` is incomplete.** The Defect names only `detach_at` (`:6134`) and the `HEAD` put-back (`:6141`). But `worktree.attached(wt)` and `worktree.head(wt)` (`:6123-6124`) run git in the lane first: `symbolic-ref` at `worktree.py:1207`, and `_commit_id`. In the repro, by then the restored gitfile inside the stand-in leads back to the real lane git dir (`attached` → `_lane_git_dir`). If the stand-in reads as detached, the early return at `:6127-6129` also calls `_settle_launch(wt)`, which writes the launch record through the lane path. The Invariant ("every … git call") covers these, but Do works from the Defect's list. Add `:6123-6124` and `_settle_launch` (`:6129`, `:6143-6144`) to that list.
- [ ] **Extending the launch record has consumers the brief doesn't name.**
- [ ] **Check whether the absolute "no symlink" wording is safe.** The Invariant reads: "If any directory on the path is now a symlink … the path is aliased", and Cases read "every directory the same device+inode and no symlink". That is safe only if every recorded path is fully resolved at launch. The target is resolved (`publish._checkout_path`, `publish.py:766-767`), and the lane is derived from it. The fixture also resolves `self.tmp` (`test_builder_sandbox.py:148-150`), so a symlinked ancestor at launch (macOS `/var`, or a symlinked `$HOME/src`) is never exercised. State the rule as "differs from launch", not "is a symlink", or confirm that every recorded path is a realpath. Otherwise the fix can fail closed on every Do for such hosts, and no cell would catch it.
- [ ] T5 Judgment — Confirm merged and closed/rejected prior art by changed path before settling whether this duplicates attempted work. Plan reports both searches for the source and test, but not the changed doc, and the disposable target has only a synthetic base with no prior-art corpus (`brief.md:58`, `docs/05-check.md:1058`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Enforce the fail-closed rule for recorded `worktrees/` and sibling Git directories before inspecting them. In two independent checks, identical bytes on new inodes still produced `BUILT` and copied in `patch.diff` (`brief.md:35`, `template/src/pdca_harness/leaves.py:4849`, `template/src/pdca_harness/leaves.py:4862`).; T3 Runtime — Confirm broad-suite coverage on a representative host. The frozen runs failed the publisher `PATH` assertion, which passed locally on base and patch. Local full runs instead hit the installed `bwrap` trust failure, also present on base (`gate-logs/T3-suite.log:2106`, `gate-logs/T3-suite.log:5913`, `template/tests/test_leaf_sandbox_install.py:1299`).. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
