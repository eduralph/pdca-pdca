# Result — issue 806 / merge-mode-own-repo-only

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `merge._merge_one` (`template/src/pdca_harness/merge.py:762`) readies and merges whatever PR the bundle's `publish.json` names without ever checking that the PR's head lives in the base repository. After `_target_base` (`merge.py:849`) it goes straight to `gh pr ready` (`merge.py:874-875`), the rollup and `gh pr merge`. A PR whose head is on a fork of the base repo is a contribution to someone else's project; its ready-mark and merge belong to the human's sign-off (STOP discipline, docs 03/07). An instance with `contribution_model = fork` that turns on `wave_mode = "merge"` would ready and merge into the upstream it contributes to. Docs already say merge mode is "own-repo only" (`docs/09-configuration-reference.md:54`, `docs/07-crosscutting.md:964`), but nothing enforces it. Reproduces on `release/0.59` too (`_merge_one` at `merge.py:365`, `gh pr ready` at `:396-397` on `origin/release/0.59`). A downstream instance (gramps-pdca) carries a local patch for this.
- Success criterion: Before any write to the PR — before `_target_base` (`merge.py:849`), which itself runs `gh pr edit --base` when the PR's base differs (`merge.py:745-748`), and so before the ready-mark — `_merge_one` asks the host whether the PR is cross-repository (one `gh pr view <url> --json isCrossRepository`, in its own helper) and proceeds only when the answer is the JSON boolean `false`. On the offline `test_merge.py` fixture (every `gh`/`git` call a `subprocess.run` stub): (a) a PR reported `true` is refused BEFORE `gh pr edit`, `gh pr ready` and `gh pr merge` — none of the three in the recorded commands, also when the PR's base differs from the target (no retarget of a fork PR), the PR left as found (no `--undo` either), `_merge_one` returns 1, and a stderr line names the bundle, the PR, and that merge mode readies and merges only PRs whose head is in the base repository, with the STOP / "<dependent> is held" ending the other pre-ready refusals use (`_next`, `merge.py:518`, as `_target_base`'s refusal at `:849-857`); (b) a probe that fails — non-zero exit, empty or malformed JSON, the key absent, or a value that is not a boolean (the string `"false"` included) — is refused the same way, the line quoting the probe's error (fail closed); (c) an own-repo PR (`false`) proceeds exactly as today — the only change to any existing merge-mode test's recorded `gh` call log is ONE added `["gh", "pr", "view", <url>, "--json", "isCrossRepository"]` per `_merge_one` attempt, placed before that attempt's first `headRefOid,baseRefName` read (the three pinned call logs, `test_merge.py:388-391`, `:551-554`, `:1015-1023`, are edited to insert exactly that call and nothing else), and every other assertion of every merge-mode test stays as it is once its `gh pr view` stub answers the probe; (d) the `merge_eligible` marker written at `merge.py:825-829` stays where it is, before the probe: a refused fork PR keeps (or gets) the marker, which grants nothing by itself (its docstring, `:816-824`) — a later run re-probes and refuses again; this is pinned by a test, not left to Do.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: One own-repo check per `_merge_one` attempt, in its own helper (the issue asks for one; `_own_repo(pr_url) -> (ok, why)` or similar), placed after the `expected_checks_error` refusal (`merge.py:836-843`) and BEFORE `_target_base` (`:849`) — so a fork PR is never retargeted, readied or merged, and there is nothing to undo on refusal — applied wherever `_merge_one` runs (the wave boundary and the #839 pre-wave walk, with the `held` wording). Extend the test stubs so an own-repo PR answers `false`. Add one sentence to the merge-mode docs (`docs/07-crosscutting.md:964-967`) saying the driver checks this before every ready-mark and refuses a fork PR, and one upgrade note (`docs/10-upgrading-an-instance.md`): an operator who merged fork PRs into an upstream they hold merge rights on is now refused in merge mode and merges those by hand. / out of scope: stack mode; `publish.py`'s own fork handling and `base_remote` logic; reading `contribution_model` from config instead of the host (the host's answer is the fact; config can be wrong); `gh pr view` reads elsewhere (`_pr_head`, `merged.py`); withholding or removing the `merge_eligible` marker on a refusal (criterion (d): it stays, as for every other refusal); the backport to `release/0.59` (a follow-up publish).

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
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review issue #806: confine unattended merge mode to PRs whose head is in the base repository, refusing forks and unreadable host answers before any PR write.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The admission rule is falsifiable: only JSON boolean false permits progress; refusal ordering, retry markers, and unchanged own-repo behavior are explicit (`brief.md:10`; `template/tests/test_merge.py:824`). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only production reproduces forbidden ready/merge and fork retarget calls through assertion failures, rather than import errors (`review-red.log:72`; `review-red.log:94`; `review-red.log:467`). |
| C3 Change | PASS | The footprint remains within the specified merge admission policy, fixture maintenance, and upgrade communication; the marker and earlier refusals retain their ordering (`template/src/pdca_harness/merge.py:858`; `template/src/pdca_harness/merge.py:870`; `template/src/pdca_harness/merge.py:882`). |
| C4 Verification (red→green) | PASS | Independent pre-fix run: 69 tests, 21 assertion failures; after restoring production, all 266 merge tests pass, corroborating the frozen red→green evidence (`review-red.log:465`; `review-merge-suite.log:9`; `gate-logs/C4-verify.log:780`). |
| C5 Causal adequacy | PASS | Tests expose the missing admission boundary directly, including fork retarget, malformed answers, and repeated marked attempts; this policy check does not mask an eager capability side effect (`template/tests/test_merge.py:789`; `template/tests/test_merge.py:824`; `template/tests/test_merge.py:848`). |
| T1 Structure | PASS | Repository identity has one host-read helper and one shared admission site, so wave merges and resumed prerequisites receive the same protection (`template/src/pdca_harness/merge.py:355`; `template/src/pdca_harness/merge.py:882`; `template/tests/test_merge_resume_stranded_prereq.py:1099`). |
| T2 Shape | PASS | Independently rerun docs lint, 70-page render/link audit, six checker tests, relative-link and ADR checks, and diff whitespace checks all pass; frozen docs gates agree (`review-docs.log:2`; `review-docs-checkers.log:9`; `gate-logs/T2-docs.log:16`; `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | All 266 merge and 418 flow tests pass independently; production helper calls through real gh 2.103.3 classify a real fork and own-repo PR correctly, discharging the previously unexercised read dependency (`review-merge-suite.log:9`; `review-flow-suite.log:472`; `review-host.log:1`). |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the substantive contribution audit is mandatory at publish, as the deferred row records (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm dropping fork-PR merge compatibility and that no reviewed prior art supersedes this policy — operators with upstream merge rights must now merge manually or select stack mode (`docs/10-upgrading-an-instance.md:98`; `template/tests/test_merge.py:1296`; `brief.md:20`; `review-prior-art-detail.log:39`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm head/base repository identity is the intended unattended-merge safety boundary and that refusing fork prerequisites is acceptable for deployed workflows — dependents remain held until the prerequisite is resolved (`docs/07-crosscutting.md:964`; `template/tests/test_merge_resume_stranded_prereq.py:1099`). |

Source citations beginning with `template/` or `docs/` resolve under `$PDCA_TARGET` (`target/`). I inspected the patched source there; no stale-target caveat was needed. The production stash was restored successfully (`review-restore.log:1`); the supplied patch remains unchanged.

Independent evidence:

- Red: `git -C target stash push -m reviewer-production-red -- template/src/pdca_harness/merge.py`, then unittest discovery for `test_merge.py` with `PYTHONPATH=target/template/src`. The tests remain applied. The refusal test records ready/merge calls; the alternate-base refusal records `gh pr edit --base main`. `git -C target stash pop` restores production before the green runs. All test temporary directories were confined to `review-tmp/`.
- Green: unittest discovery for `test_merge*.py` and `test_flow*.py` against restored production passes 266 and 418 tests respectively. The unchanged exact-call assertions gain the admission read, and the marker retry test exercises two refusals without PR writes (`template/tests/test_merge.py:839`; `template/tests/test_merge.py:848`).
- Real dependency: I invoked the production `_own_repo` helper without mocking subprocess. PR #857 returned `(False, fork refusal)` and #888 returned `(True, "")`, through authenticated host queries (`review-host.log:2`). The repeatable read commands are in `template/tests/test_merge.py:746`. No live PR writes were exercised; their ordering is tested offline against production. This resolves the specific read-dependency gap carried forward in `brief.md:54`.
- Frozen gate adjudication: the instance-scoped wrappers are not available in this target. I read their supplied logs. C4 records passing patched tests and assertion failures with production reverted. C5's scanner only reports “no new test file,” so it alone establishes no production-path coverage; the independent tests and source inspection provide that evidence (`gate-logs/C5-prod-path.log:10`). T2 and host-CI parity record successful lint/render audits. T3 records 52 root tests passing and 2,958 driver tests passing with two skips (`gate-logs/T3-suite.log:83`; `gate-logs/T3-suite.log:2061`); those full-suite counts are frozen evidence, not independent reruns. T4 is deferred to publish, not a missing-evidence finding.
- Prior art: queried host merged history by every one of the nine affected paths (`review-prior-art-detail.log:1`). Enumerated all 336 closed PRs, including ten unmerged; eight unmerged PRs touch affected paths (#679, #649, #648, #639, #637, #600, #599, #598). Retrieved each relevant unmerged diff; none contains `isCrossRepository` or `_own_repo`. The earlier merge changes concern prerequisites, retargeting, remarks, and remotes. Semantic supersession remains a human judgment alongside the explicit compatibility decision. The target contains only the generic `template/docs/INTEGRATION.md.jinja`, whose human-only enumeration remains TODO; no concrete project-specific §4 list was supplied.

No implementation defect was found. The two NEEDS-HUMAN rows are advisory sign-off decisions.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 806

No correctness bugs found, and no NEEDS-HUMAN items. The notes below are small and none needs to block sign-off.

## What I checked

- **The check runs in the right place.** `_own_repo` runs after the `expected_checks_error` refusal and before `_target_base` (`template/src/pdca_harness/merge.py:882`). Both production paths go through `_merge_one` (`merge.py:180`, `flow.py:1779`), and the only forward `gh pr ready` and `gh pr merge` calls are inside it (`merge.py:842`, `merge.py:928`).
- **It fails closed.** Only `cross is False` returns `True` (`merge.py:368`). A non-zero exit that still prints `false` is refused, and so are `0`, `null` and `"false"`.
- **No test passes by accident.** Stubs that don't answer the new read would refuse the PR, which could make an older "is refused" test pass for the wrong reason. To rule that out, I ran 640 tests from the merge test files, the related flow files and the other files that mention merge mode, logging every `_own_repo` result. All passed. Of 392 reads, 373 returned own-repo, and the 19 refusals all came from tests written for #806.
- **The rest of the suite.** The frozen T3 gate log reports the root and driver suites OK. The C4 log shows the new tests fail on assertions, not import errors, when the fix is reverted.

Limit: the tests stub every `gh` call. I did not call the real host, so I could not confirm the `HOST_*` strings are real captures (`template/tests/test_merge.py:35`, `template/tests/test_merge.py:748`), or that PRs #857 and #888 are the fork and own-repo cases the comment says.

## Notes

- `template/tests/test_merge_retarget.py:250`, `template/tests/test_merge_retarget.py:309`, `template/tests/test_merge.py:213`, `template/tests/test_merge_onto_branch.py:162`: criterion (c) says only three pinned call logs change and every other assertion stays. These tests also changed, and one was renamed (`test_batch_produced_target_is_refused_before_any_gh_write`, `template/tests/test_merge_retarget.py:236`). Each edit only allows for the one added read, and the assertions are as strict as before, so the brief undercounted and no fix is needed. The sign-off reader should know the literal wording of (c) was not met.
- `template/src/pdca_harness/merge.py:885-890`: the comment says a fork contributor may hold no merge rights, so a stopped run also offers `wave_mode = "stack"`. A held dependent in the pre-wave walk is told only "merge the PR by hand", which that same contributor cannot do. This matches the brief's wording and a test pins it (`template/tests/test_merge_resume_stranded_prereq.py`, `test_a_fork_pr_is_refused_before_the_ready_mark_and_holds_the_dependent`), so it is a wording gap, not a bug.
- `docs/10-upgrading-an-instance.md:98`: the upgrade note follows the paragraph on release tags inside "The procedure", and it is the only release-specific note in the file. It is easy to miss there. A reader upgrading is told to read the release notes (`docs/10-upgrading-an-instance.md:71`), so the same sentence belongs in the release notes too.
- `template/src/pdca_harness/merge.py:849-850`: the marker comment lists where a PR can be stopped ("the settings, its base, the ready-mark, the rollup or the merge") and does not include the new own-repo refusal. Adding it is a one-word fix.
- `template/src/pdca_harness/merge.py:363-366`: this parse repeats `_pr_head` (`merge.py:343-346`). A shared `gh pr view --json` helper would remove the copy, but the brief asks to mirror `_pr_head` and leaves that function out of scope. Leave it for a later cleanup.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm dropping fork-PR merge compatibility and that no reviewed prior art supersedes this policy — operators with upstream merge rights must now merge manually or select stack mode (`docs/10-upgrading-an-instance.md:98`; `template/tests/test_merge.py:1296`; `brief.md:20`; `review-prior-art-detail.log:39`).
- [x] Validation — fitness-to-purpose — Confirm head/base repository identity is the intended unattended-merge safety boundary and that refusing fork prerequisites is acceptable for deployed workflows — dependents remain held until the prerequisite is resolved (`docs/07-crosscutting.md:964`; `template/tests/test_merge_resume_stranded_prereq.py:1099`).
- [x] **"The PR left as found" is false for a mistargeted fork PR, because the brief's placement lets the driver edit it first.** Scope puts the check "after `_target_base`", and Cases line 29 repeats "`_target_base` refusal → still first". But `_target_base` is not a pure read. When the PR's base differs from the target, it runs `gh pr edit <url> --base <target>` (`merge.py:745-748`). So a cross-repo PR on another base is retargeted on the upstream, and only then refused. That write on someone else's project contradicts criterion (a) ("the PR left as found") and the Invariant's premise that such a PR belongs to the human. No listed case or test covers it: the Test file's four tests never combine `true` with a differing base. The issue only requires the probe "before the ready-mark", so nothing forces this order. Revise by probing before `_target_base` and dropping "still first", or by stating that a retarget of a fork PR is accepted. Either way, add a case asserting whether `gh pr edit` appears in the recorded calls.
- [x] **Criterion (c) cannot be met as written: some existing tests pin the exact `gh` call log, so stub answers alone will not keep them green.** The brief says "every existing merge-mode test stays green once its `gh pr view` stub answers the probe". These tests will fail on the extra `gh pr view` however the stub answers:
- [x] **An existing test requires a successful merge from a fork checkout, and the brief would keep it green with a stub that contradicts its scenario.** `test_fork_checkout_reads_the_base_and_the_head_from_their_remotes` (`test_merge.py:1131-1142`) sets `base_remote="upstream"`, puts the PR branch on `origin` ("lives on origin, where publish pushed it"), and asserts `rc == 0` with a merge. That is the scenario this issue says must be refused. Under the brief's "teach each stub `false`", it passes only by having a fork PR report that it is not cross-repository. The brief never mentions this test, and "own-repo merges as today" doesn't cover it. It also shows that an operator with merge rights on upstream and a head on a fork works today and would start being refused, a behaviour change the brief does not acknowledge. The docs do support the refusal (`docs/07-crosscutting.md:964`). The human should decide three things: whether this topology is deliberately dropped, whether the test is renamed or rewritten as a same-repo two-remote case or as a refusal, and whether the change needs an upgrade note. Also check the `new-pr` cases in `test_merge_third_remote.py`, whose fixture uses `base_remote="upstream"` (`:103`) and drives `_merge_one` (per its docstring, `:24-25`).
- [x] **The issue's explicit design instruction is dropped without saying so.** The thread says: "Put the probe in its own helper. The existing merge tests fake `gh pr view` for the head/base reads (#531) and would otherwise all need new stub answers." The brief never mentions a helper and instead plans to edit stubs across at least ten test files, named in Difficulty. The issue's reasoning also looks wrong for these fixtures: `_up_to_date` (`test_merge.py:84-86`) and `_Host` (`:810-813`) ignore `--json` and return a fixed object, so a helper's real `gh pr view` would still see no key and refuse. A helper only avoids the stub edits if tests patch it, and that would weaken the fail-closed path they exercise. The brief's approach may therefore be the right one, but it should record the departure and why, so that the maintainer and reviewers don't count the wide test diff as scope creep. It should also say whether a helper is expected, since Citations only says to mirror `_pr_head`'s parse.
- [x] **A refused fork PR still gets the merge licence written to its record, and the brief is silent on it.** `_merge_one` writes `merge_eligible: true` and the patch hash at `merge.py:825-829`, before the brief's probe location. The docs define that mark as "a later merge-mode run may ready and merge that PR unattended once its gates pass" (`docs/07-crosscutting.md:972-973`), and `flow.py:1722` selects on it. So a PR that is permanently ineligible is recorded as eligible, and each later pre-wave walk will retry and refuse it. The probe still blocks the merge, so this is not a bypass. It does leave the local record contradicting the invariant, though, and a test asserting "left as found" could reasonably go either way. The brief should state the decision: keep the marker (consistent with the comment at `merge.py:816-818`, and a failed probe may be transient) or withhold it on a definite `true`. It should then pin that decision in Cases.
- [x] T5 Judgment — Confirm dropping fork-PR merge support and confirm the affected-path merged/closed/rejected prior-art search — this intentionally removes a previously passing topology, while the local single-commit snapshot has no remote and cannot corroborate the brief's history claims (`template/tests/test_merge.py:1236`, `docs/10-upgrading-an-instance.md:98`; `brief.md:43`, `review-context.log:1`).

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
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up: the "<dependent> is held" refusal line should also name `wave_mode = "stack"` as a way out, as the STOP line does (`merge.py:885-890`).
- Follow-up: repeat the #806 upgrade note (merge mode refuses fork PRs) in the release notes, not only `docs/10-upgrading-an-instance.md:98`.
- Follow-up: add the own-repo refusal to the marker comment's list of stop points (`merge.py:849-850`).
- Follow-up: backport #806 to `release/0.59` as a separate publish (brief's ordering note).
