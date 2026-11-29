# Result — issue 853 / publisher-leaf-holds-no-host-credential

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: decomposed instead of built as one cycle: the slice was judged to be more
  than one shippable outcome. The seams are set out in `split-proposal.md`; the
  original defect and scope are in `iteration-v2/brief.md`.
- Success criterion: the slice is decomposed, not built here — the child bundles
  issue_897, issue_898 each carry their own brief, and together they cover
  the goal of `iteration-v2/brief.md`. No patch lands in this bundle; each child is verified
  by its own cycle.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: decomposition only: no patch, test or gate run belongs to this bundle. / out
  of scope: building any part of the original slice here — the child bundles
  carry that work.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: split
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.
- [x] T5 Judgment — Confirm retaining both independently shippable legs in one bundle — the brief reserves the split decision for the human, and a passing suite cannot settle that scope choice (brief.md:17).
- [x] `template/src/pdca_harness/leaves.py:2535` and `guard.py:40`: the `git` shim is inherited by everything a non-Claude builder runs, including the target's test suite, and it can't tell a fixture from a real remote. With the shim first on `PATH`, `tests.test_publish_slice` goes from OK to `FAILED (errors=2)`: `test_publish_succeeds_with_dirty_target_tree` (`:252`) and `test_republish_force_updates_existing_pr_branch` (`:293`). Both set up with a `push -u origin main` to a local bare repository. The failing call is `git … push -q -u origin main`, which exits 2 from the guard. So a Codex builder on this repo, or on any target with such fixtures, sees failures that the T3 gate won't reproduce, because gates run without the shim. Each `git` call also starts Python: 10 calls took 0.20s against 0.007s. The brief puts the shim on the builder but doesn't address this. Decide whether the shim should apply to the builder's child processes, or allow pushes to local-path remotes.
- [x] `docs/03-plan.md:513` and the brief's must-allow list: the plainest way to push to a base still passes. `git push` and `git checkout main && git push origin HEAD` both exit 0, and so does `git config remote.origin.push HEAD:main && git push origin`. The builder keeps its credentials, so for any builder these can really land work on `main`. The docs' "in any refspec spelling" is accurate but reads wider than it is. The brief requires `git push origin HEAD` to pass, so this needs a scope decision, for example having the shim check the current branch.
- [x] `template/.claude/hooks/builder_guard.py:62`: the patch blocks `gh workflow enable|disable` but not `gh workflow run release.yml`. These also exit 0: `gh run rerun 5`, `gh pr update-branch 5`, `gh label delete x`, `gh extension install o/r`, `gh auth git-credential get`, `git push origin v1.0` and `git push origin --tags`. A tag push or a workflow run can start a release. Decide where the fail-closed rule's "change the repository's governance" stops.
- [x] template/src/pdca_harness/leaves.py:4633: `~/.netrc` is still a default credential, which the leg 1 scrub and `docs/03-plan.md` ("gets nothing that could make a publish real") don't account for. With the scrub's git settings and `HOME` holding a `.netrc`, `git ls-remote http://127.0.0.1:…` sent `Authorization: Basic` for the `.netrc` login to a local server. So `git push https://github.com/o/r HEAD:fix/x` would authenticate with no re-pointing at all, on any operator who keeps a GitHub entry there. The brief's stated residual covers only deliberate re-pointing. The brief keeps the real `HOME`, and I don't know of a git setting that turns this lookup off. So the likely choices are to name it under Threat grade or add it to the sandbox follow-up. I ran this over plain HTTP against the local server, not against GitHub.
- [x] template/.claude/hooks/builder_guard.py:67: several spellings pass that the brief's fail-closed rule ("can land work on a base or change the repository's governance") may cover, and the brief doesn't list them. Decide which belong in this patch and which in a follow-up:
- [x] docs/03-plan.md:513: the docs say "`git push` to `main` … in any refspec spelling", but a push to a base with no base name in the command passes. `git push` and the brief's must-allow `git push origin HEAD` both land on `main` if the leaf has `main` checked out, and a static check can't see that. The brief asks for this behaviour. The docs should say so, or a human should decide the shim needs to check the current branch.
- [x] **Leg 1 removes pointers to the credential, not the credential, so the criterion can pass while the invariant stays false.** The brief's invariant is "no leaf that runs after accept holds a credential", and its Scope excludes "sandboxing the publisher with bubblewrap (... the credential removal is the boundary here)". But the leaf keeps its Bash tool (`template/.claude/agents/publisher.md.jinja:9`) and the operator's `HOME`, and the brief removes no files. The injected session this brief is about can undo every scrub by re-setting the variable:
- [x] **The copy recipe assumes a base the publisher's source tree doesn't have.** The brief says "base + `patch.diff` ... built the way `_reviewer_repo` builds", using `git archive HEAD` of the target. `_reviewer_repo` relies on its source being the lane worktree: "`HEAD` of the source IS the pre-fix tree" (`leaves.py:2834-2836`, source from `_reviewer_target`). The publisher's grant comes from `_bundle_targets` → `_primary_checkout`, whose docstring says it deliberately does not use that resolver and returns "the checkout the human has open" (`leaves.py:1243-1248`). Its HEAD can be any branch or commit. The actual base is computed in `publish.py:261-265` (`wave_tip`, `origin/<stack_branch>` or `<base_remote>/<base>`). Two results follow:
- [x] **The copy drops the history that the publisher's prompt needs, and the source warns about this.** `_reviewer_repo`'s docstring says "read-only grounding on the real checkout serves citations better (full history)" (`leaves.py:2843-2844`). The copy is one synthetic commit (`:2883`). `_publish_prompt` still requires "reference any other commit by its FULL hash" (`leaves.py:4665`), and the template asks for path:lines "on the target branch" (`:4669-4670`). With the patch applied uncommitted, the copy's line numbers are also post-patch. `git log` and `git blame` in the copy can't produce those hashes, so the leaf will either invent one or omit it. T4 will not necessarily catch either. The brief's Supersedes entry only re-points "the checkout" at the copy. It should either carry history into the copy (a local clone with its remote removed, plus its config cleaned, would be a different recipe from the one cited) or change the prompt's requirement and say so.
- [x] **The removal half of the criterion is vacuous at the recommended test seam.** The Test file field puts Leg 1 in `LeafWorkspaceAdmission`, "which records every `_invoke`". That fake records only `kw.get("env")` (`test_leaf_workspace_admission.py:89-91`), which is the overlay passed in, not the merged environment. `os.environ` is merged inside the replaced `_invoke` (`leaves.py:644`). So "carries no `GH_TOKEN`" and "`GH_TOKEN` exported → absent" pass today and will pass with a broken drop. The Falsifiability field only claims red on `GH_CONFIG_DIR`, the scrubbed git keys and the admitted path, which confirms the gap. The Difficulty field also says `_invoke` must be able to DROP keys, so the drop list will arrive as a new kwarg the fake ignores, or else tests would have to assert on it, against "never on a new symbol". The criterion's "or a command-mode publisher" option should become mandatory for the removal assertions: a real spawn with `GH_TOKEN` set in the parent and a script dumping its actual environment.
- [x] **`$PDCA_TARGET` is named in the criterion, but nothing in Scope sets it for the publisher.** The criterion's probe is `git -C "$PDCA_TARGET" remote`, and it says "the checkout it is grounded on (`$PDCA_TARGET`, the `--add-dir` grant, ...)". Today `run_publish` passes only the shim env and `henv` (`leaves.py:4607-4612`); `PDCA_TARGET` is set only on reviewer and advisory paths (`:3326`, `:3734`, `:4171`). Scope doesn't list adding it. With no `PDCA_TARGET` in the overlay, the operator's inherited value (if any) survives `{**os.environ, **env}`, and that value could be the real checkout. A family with no grounding flag gets no `--add-dir` at all (`_grant_argv`, `leaves.py:1311-1312`), and the Cases don't cover `generic`. The brief should state that `PDCA_TARGET` is set to the copy and is removed when no copy exists.
- [x] **The Leg 2 must-block list misses the spelling the harness itself tells the leaf to use and auto-approves.** `_publish_prompt` instructs `git -C <checkout>` (`leaves.py:4659`) and settings auto-allow `Bash(git -C:*)` (`template/.claude/settings.json:33`). Rules in the existing `BLOCKED` style are anchored `^`, and `_strip_wrappers` removes only named wrappers (`builder_guard.py:27-33, 55-62`). So `git -C /repo push origin HEAD:main` would pass a rule written the way `Citations expected` directs. Other spellings that aren't listed and that a literal implementation could miss:
- [x] **"(and so the claude hook and the `gh` shim)" is false for every `git push` rule.** The shim wraps only `gh` and calls the guard with `"gh $*"` (`guard.py:35`). A non-claude builder or publisher running `git push origin HEAD:main` never reaches `builder_guard.py`. The Cases and Test file propose "one through the shim", which would naturally be a `gh` command, so this gap stays invisible. This matters most for the non-claude builder, which keeps its credentials (Scope: "the builder leaf ... only leg 2's rules apply"). So on that leaf the `git push origin HEAD:main` bypass the issue names stays open after this fix, while the issue's Done-when asks for blocks "for every remaining leaf that can reach `gh`". The brief should either add a `git` shim to Scope or state this limit in the criterion and record a follow-up.
- [x] **The `#494` admission contract is being reversed but is missing from Supersedes.** `test_leaf_workspace_admission.py:26-27` states the rule as "(i) each of the six admits the primary checkout", and the comment at `leaves.py:4613-4615` justifies granting the real tree. The brief re-points one test but lists neither the module docstring's contract nor that comment. The fixture also won't support the re-point as described: `_checkout` is a bare `git init` with no commits (`:100-104`), so `git archive HEAD` fails, and `_bundle` writes no `patch.diff` (`:127-134`). The six-spawn test (`:178-190`) will therefore take the no-copy path unless the fixture gains a commit and a patch. Do should be told this is expected work, because it enlarges a patch the sizer already calls oversized.
- [x] **The empty-patch Case tests a path that may not be reachable, and it leaves the decision open.** The Case says "Do decides which and says so". `draft_texts` returns before drafting on an empty patch (`publish.py:99-101`) and `publish` returns at `:175-179`, before `_ensure_texts`. Only a direct `leaves.run_publish` call reaches this path. So it isn't a real production branch, and the criterion shouldn't leave an unfalsifiable either/or for Check. Pick "no copy, no grant", or drop the Case.
- [x] **The two-legs scope is defensible but rests on a claim the human should weigh.** Both legs do trace to the issue's Done-when, so neither is smuggled in. However, the Ordering note justifies keeping them whole with "leg 2 is a rule list of ~30 lines". The must-block list above needs argument-aware parsing of `git push` refspecs and `gh api` flags, plus the wrapper and assignment cases, which is not a 30-line list. Leg 2 also changes behaviour for every builder session, and the scope of that is described only as "unchanged otherwise". The sizer's `oversized` verdict plus the faults above favour `pdca-pdca split 853` by leg. The splits would be independently valuable, and Leg 2 is the only part that doesn't depend on the unresolved boundary question in the first finding.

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
- By / date: Eduard Ralph / 2026-11-02

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
