# Result — issue 923 / merge-mode-remark-round-reply-resolve-merge

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: After #922, a published remark round stops with "replying to and resolving its threads and merging are not available yet — do them at the PR" (`remark_round.py:213-214`, `ENDS` `:111-113`). A human then answers each review thread, merges the PR, and ends the round by deleting `remark-round.json`. Goal: for the threads #921's rule marked *addressed*, post one reply naming the round commit and resolve the thread. Record the rest as `declined`. Merge P, end the round only once the host proves the merge, and let the wave go on in the same run. Afterwards the bundle alone answers "what changed on this PR after Check, and why".
- Success criterion: 
  - **Fixture.** `StackFoldGit` (`template/tests/test_integrate_stack_bases.py:126`) with `gh` stubbed.
    - Settings: leaves stubbed except the publisher (not in stub mode), `wave_mode = "merge"`, `merge_requires = "all"`, `review_bots` listing the stub bot, `remark_rounds = 1`.
    - The stub records PR state, head and base; the rollup; threads; the per-thread comment reads; both GraphQL mutations; and `gh pr merge`. It can queue a merge, take the already-merged path, or report a merge into another base. It answers `viewer { login __typename }` with the account our replies are posted as.
    - **The stub's merge rule** (what the host blocks on; see F, "Declined threads and the host's merge rule"), one setting per test:
      - `"bot-review"` (the criterion and every leg that does not say otherwise): `gh pr merge` fails with BLOCKED while the stub bot's CHANGES_REQUESTED review stands on P (reported in `latestReviews` and in `merge.change_requests`' `latestOpinionatedReviews`, `merge.py:703`). The bot's review stands on P's pre-round head and is lifted once P's head holds the round commit (the bot re-reviewed it). Unresolved threads alone do not block. A leg that adds a new bot thread (f's T3, o, p's S) has the bot request changes again on that head.
      - `"conversations"` (leg f, first part): `gh pr merge` fails with BLOCKED while any of P's threads reads unresolved.
    - The fixture's remote (`origin.git`) carries `refs/pull/<n>/head` for P's PR, pushed from the `human` clone.
    - The test records P's `pr_url` as `https://example.test/pull/<n>`, not the fixture helper's `/pr/<iid>` form (`test_integrate_stack_bases.py:175`), so D can read `<n>`.
  - **Batch.** P and S in wave 0, Q (`Depends on: P`) in wave 1. P is blocked by bot threads T1 (`a.py:12`) and T2 (`b.py:3`). `remark-responses.json` marks T1 addressed and T2 not, and the round's delta touches `a.py`.
  - **Run** `flow.flow_ids([P, S, Q])` through the round's accept. Then:
    - (1) One reply for T1 whose body ends with ` (addressed in <full round sha>)`, and one resolve for T1; none for T2. `remark-round.json` reads T1 `resolved:<sha>`, T2 `declined`, and has an `ended` entry naming the target base.
    - (2) `gh pr merge` is called exactly twice for P: first on the pre-round head, which the stub refuses BLOCKED and which opens the round; then once after the round's publish, with `--match-head-commit` set to a head that contains the round commit, which merges with T2 still unresolved (the `"bot-review"` rule). S merges, Q builds, all in the same run, which exits 0.
    - (3) After the run, `pdca status` shows P as COMPLETE, and `iteration-v1/` holds the first accepted `patch.diff` and SUMMARY.md (the archive #921's reopen made).
  - **Legs:**
    - (a) A failing resolve for T1 → no `gh pr merge` for P after the round's publish (only the first, blocked one), non-zero exit, T1 reads `replied:<sha>`. Re-running `flow.flow_ids([P, S, Q])` (Q reaches P through the pre-wave step) posts no second reply, resolves T1, merges P, builds Q, and exits 0. The leg asserts nothing about S on the re-run: an unattempted sibling's merge is #879.
    - (b) Our reply is on the host but T1's record still says `open` → no second reply, and the record is fixed. The record says `replied:<sha>` but the host shows no such comment → the reply is posted once more. The record says `replied:<sha>`, and the host shows our reply and the thread resolved → no call, `resolved:<sha>`.
    - (c) A paging error while checking for an existing reply → refusal, nothing posted.
    - (d) The PR head does not contain the round commit → refusal before any mutation.
    - (e) A thread held by a this-round §6 row and marked `addressed: true` → no reply, no resolve, `declined`.
    - (f) Under the `"conversations"` rule, after round 1 the stub still reports T2 open and refuses the second merge BLOCKED → no second round, and the stop line contains "remark rounds exhausted", naming the PR and T2. With `remark_rounds = 2` and a NEW bot thread T3 on the round commit, a second round opens for T3 only, in the same run.
    - (g) A person's comment inside T1 → no call on T1, P not merged, and a stop line naming the PR, T1 and the login.
    - (h) A reply answered with GraphQL `errors` and exit 0 → no resolve, non-zero exit, T1 stays `open`.
    - (i) T1 already resolved on the host, with no reply of ours → no call, `resolved-elsewhere`.
    - (j) The PR CLOSED → refusal, nothing posted. The PR MERGED into the target base with the round commit → nothing posted, the round ends, the wave goes on.
    - (k) The record write fails after the reply → stop, and the re-run posts no second reply.
    - (l) **Queued merge:** `gh pr merge` exits 0 and the PR stays OPEN past `merge_wait_secs` → no `ended`, a `merge_requested` entry, Q not built, P stays ready, non-zero exit.
      - A re-run while still queued → no second `gh pr merge`, no `gh pr ready --undo`, P stays ready, non-zero.
      - After the stub lands it, the next re-run ends the round (the pre-wave step takes P at MERGED, A) and builds Q.
    - (m) **Already-merged path:** `gh pr merge` exits 0 while the host reports P MERGED at a head without the round commit, under `merge_requires = "all"` and again under `"required"` → no `ended`, Q not built, non-zero, and a line names both shas.
    - (n) **Two no-change rounds:** with `remark_rounds = 2`, round 1 and round 2 are both accepted with an empty delta, then the merge queues and lands → the re-run takes P (marked per E), ends the round and builds Q. No code path reads an `iteration-v*/patch.diff`.
    - (o) **Retry with a new thread, pre-wave allowance:** after leg (a)'s failed resolve, the stub adds bot thread T3 on the round commit, with `remark_rounds = 2` and `max_passes = 1`.
      - The re-run's pre-wave merge opens round 2 for T3 (not a refusal), drives it, and merges P after it.
      - Q (the re-run's only wave) is still driven, since the pre-wave round did not spend the waves' pool.
    - (p) **Sibling with its own remarks, same run:** S is also blocked by a bot thread, with `remark_rounds = 1` and enough budget → after P merges, S opens its own round in the same run, and both merge before Q builds.
    - (q) **Merged into another base:** after `gh pr merge` exits 0, the host reports P MERGED into a branch other than its target, at a head that contains the round commit → no `ended`, Q not built, non-zero, and a line names both bases.
    - (r) **Late MERGED read:** `merge_wait_secs` is used up by the rollup wait, and the host reports MERGED only on the second read after the merge call → the round ends with no `merge_requested` entry, and Q builds.
    - (s) A dry run (stub publisher) prints the reply/resolve plan and sends no mutation and no `gh` call. A dry run of a bundle with no round prints exactly today's plan.
    - (u) **Records disagree:** `pushed[<round>]` names the round commit, but `publish.json`'s `round_commits` is empty or ends in an older sha → refusal, nothing posted, and a line naming both.
    - (v) **Suffix by someone else:** a comment ending in ` (addressed in <sha>)` by a `User` who is not the viewer → treated as a person's comment, as in leg (g). The same with the comment's author a *listed review bot* that is not the viewer → also a person's comment: the PR is held, and no mutation is sent.
    - (w) **Merged head off every branch:** P merged by squash and its head branch deleted, with `refs/pull/<n>/head` on the fixture remote → the round ends. The same with that ref absent → no `ended`, non-zero, and a line naming the missing object.
    - (x) **After the end:** for P with an `ended` round, `publish.publish` pushes nothing and returns 0, `pdca revert` is refused, and `pdca cleanup`'s row is "no action".
    - (y) **Round not accepted:** P's round is DISCONTINUED at its sign-off → no `gh pr merge` for P after the round (only the first, blocked one), a line with `remark_round.line(P)`'s discontinued text, `wave 0 did not merge; STOPPING`, Q not built, non-zero. Separately, with P's round seeded as published (`pushed_entry` done, `round_commits` agreeing) and not ended, and its PR CLOSED: a run of `flow.flow_ids([Q])` does not take P before wave 0, and Q's hold line is `_merge_way_out`'s closed-PR line, not the round's line.
    - (aa) **`merge_requested` cells:** the queued run's `merge_requested` write fails → non-zero, no `ended`, and a line naming the file and the manual step. A re-run with an entry that cannot be read → no second `gh pr merge`, no `gh pr ready --undo`, non-zero. A re-run with an entry and the PR CLOSED → refusal, nothing posted, the entry kept.
    - (ab) **MERGED at B with a malformed `expected_checks`:** P's PR already reads MERGED into the target base with the round commit, and `expected_checks_error` is set → no `gh pr ready`, no `gh pr edit`, no `gh pr merge`, the round ends.
    - (z) **Viewer forms:** the viewer reported as `Bot` `svc[bot]` and our reply's author as `Bot` `svc` → it is ours (no second reply after leg (a)'s failure). The viewer's login also listed in `review_bots` → our reply is still found, and no second reply is posted.
    - (t) `test_merge.py`, `test_merge_review_remarks.py`, `test_merge_resume_stranded_prereq.py`, `test_merge_remark_round_open.py`, `test_merge_remark_round_publish.py`, and the flow and publish suites stay green.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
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
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #923 completes merge-mode remark rounds by answering addressed review threads, proving the PR landed on the bundle’s target, and then releasing dependent work.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the authorized thread actions, the merge proof required to release dependents, and the boundary with the sibling retry work in #879. The main acceptance case makes the same-run outcome observable (`template/tests/test_merge_remark_round_resolve.py:684`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and its tests retained, the main batch reached the post-publish stop and failed on the missing reply to T1 (`template/tests/test_merge_remark_round_resolve.py:694`, `review-red.log`). |
| C3 Change | NEEDS-HUMAN | Confirm merged-history coverage of the affected-path prior-art search before sign-off. The brief records the five production paths, the closed-unmerged results and the human’s overlap clearance. The disposable checkout has one synthetic base commit and no remote, so it cannot corroborate merged history. |
| C4 Verification (red→green) | PASS | Independently ran all three remark-round suites with the same tests on both legs. The pre-fix run failed on behavior assertions and all 144 tests passed after the patch was restored (`template/tests/test_merge_remark_round_resolve.py:694`, `review-red.log`, `review-green.log`, `gate-logs/C4-verify.log`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require proof of the PR’s target repository before releasing dependents. The two-repository probe recorded `ended` and built Q with exit 0 after the PR merged into `org/foreign @ main`, while `org/repo @ main` lacked the round commit (`template/src/pdca_harness/merge.py:1583`, `template/src/pdca_harness/merged.py:144`, `review-repo-proof.log`). |
| T1 Structure | PASS | The pre-wave retry and wave-boundary run share the same round driver, so both use the same reply and merge-proof path while retaining separate pass allowances (`template/src/pdca_harness/flow.py:1841`). |
| T2 Shape | PASS | Docs lint, site render and link audit, all six docs-check tests, the relative-link and ADR index checks, and the Git whitespace check passed locally (`docs/07-crosscutting.md:1212`, `gate-logs/T2-docs.log`, `gate-logs/host-ci-docs.log`). |
| T3 Runtime | PASS | The local driver suite passed with 3,145 tests and two skips. The root suite passed 47 tests with the prior-release class skipped because the checkout has no release tags. The frozen gate ran and passed those five update cases as part of its 52 root tests (`tests/test_update_compat.py:245`, `gate-logs/T3-suite.log`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The deferred contribution gate runs the substantive audit at publish (`gate-logs/T4-contribution.log`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Add a deduplication regression with the existing reply on page two. The 66-case suite stayed green with valid next-page cursors suppressed and encountered zero such cursors. An independent two-page probe followed the cursor, resolved T1 and posted zero replies (`template/tests/test_merge_remark_round_resolve.py:390`, `template/src/pdca_harness/merge.py:1074`, `review-pagination-suite.log`, `review-pagination.log`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the offline workflow for this slice and assess real-host readiness at rollout. The independent runs exercised the prescribed Git fixture with stubbed `gh`. A real merge queue, a pending review and GitHub App authentication remain unexercised under the brief’s rollout decision (`template/tests/test_merge_remark_round_resolve.py:1232`, `docs/07-crosscutting.md:1291`). |

The supplied target’s synthetic base names the brief’s stacked base `3abc3af`. The restored tree passed a reverse-apply check against `patch.diff`. All eight changed Python files compiled, and an AST scan confirmed that the added suite imports the production package (`template/tests/test_merge_remark_round_resolve.py:65`, `gate-logs/C5-prod-path.log`).

### Rollout trial

1. In a disposable repository with a GitHub merge queue, enable `[driver].wave_mode = "merge"` and `[driver].remark_rounds = 1`, enable worktrees, and configure a listed review bot. Prepare a prerequisite with an addressed bot thread and a dependent on the same target. Run `pdca flow <prerequisite-id> <dependent-id> --no-act` and accept the round’s reply plan.
2. Hold the PR in the queue through the driver’s wait. Verify that it stays ready with `merge_requested` recorded and that the dependent waits. Rerun while queued and check for zero reposts and zero new merge requests. After the host lands it, rerun and check for `ended` and the dependent building from the landed work.
3. Repeat with a pending review under the posting credential. Check whether the reply is visibly submitted and whether a rerun treats a pending-only reply as complete. Repeat with a GitHub App installation token and confirm the viewer read identifies the posting account and deduplication still works.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 923, iteration 11

**Result:** I tried to refute this round's two production fixes and the three new guard tests, and could not. When I undo each one by itself in a scratch copy of `$PDCA_TARGET`, its own test goes red, for the right reason. One leftover case of the same kind as iterations 8–10 is listed below for the human, plus a note on the size limit.

The tools were there (Python 3.14.4, git 2.53.0), so every result below comes from a real run. None of it is a guess.

## The evidence

- The C4 red leg is real: all 66 test methods in `template/tests/test_merge_remark_round_resolve.py` fail before the fix (`gate-logs/C4-verify.log`). But that red comes from reverting the whole feature (the "not available yet" stop line), so by itself it says nothing about this round's fixes. I filled that gap with the targeted mutations below. The tests drive `flow.flow_ids` / `merge._merge_one` from the production package, not a copy (C5 holds).

## Refutation attempts (none succeeded)

- `template/src/pdca_harness/remark_round.py:202-206` (`end_of` now ties an `ended` entry to the PR both records name). I changed it to accept any pair of PRs. `test_u_records_that_name_two_prs_post_nothing_and_merge_nothing` (test file `:2016-2041`) then fails at `:2031`, with Q built. So the test pins the fix through the real flow.
- `template/src/pdca_harness/merge.py:1295` (`str()` around the status on the queued path). With `str()` removed, `test_l_re_runs_wait_for_a_queued_merge_and_end_the_round_once_it_lands` fails with `TypeError: cannot use 'list' as a set element`. So it is pinned. I also checked every other reader of a thread's status for the same crash. `_judge` (`merge.py:1172-1192`) uses `==` and tuple membership, `exhausted` (`remark_round.py:484-485`) wraps the status in `str()`, and `declined_open` (`remark_round.py:515-516`) checks `isinstance` first. None of them crashes on a list or dict status.
- `template/src/pdca_harness/merged.py:320-321`: when I read an unreadable `patch.diff` as an empty file, both subtests of `test_e_a_patch_diff_that_cannot_be_read_is_no_empty_no_change_delta` fail.
- `template/src/pdca_harness/merged.py:129`: when I drop `not in_round`, `test_q_an_ended_no_change_round_counts_only_in_its_own_repo` fails.
- `template/src/pdca_harness/merge.py:1267-1268`: when I drop the no-host refusal, `test_b_a_pr_url_with_no_host_is_refused_with_nothing_posted` fails.
- I also tried three checks no carry-forward item named: the end write-back check (`merge.py:1601`), the date check (`remark_round.py:241-244`) and the empty-reply check (`merge.py:1175`). Breaking any one of them turns a test red.
- I looked for a normal path (no hand edit) where the new PR check in `end_of` would block a real end forever, and found none. publish, revert and cleanup all refuse a round bundle. The only `publish.json` writes in `_merge_one` (`merge.py:1835-1839`, `:1893-1895`) never touch `pr_url`.

## Findings

- NEEDS-HUMAN [human] — Readers trust the head named in a persisted `ended` entry (`template/src/pdca_harness/merged.py:121-150` and `:75-94`, through `remark_round.py:182-216`). **Concrete case, run in scratch:** P's round 1 is published with round commit C. I then add by hand a complete `ended` entry `{"round": 1, "head": <pinned_head>, "base": "main", "date": today}`. Both records name PR 50, and the host shows PR 50 MERGED into `main` at `pinned_head`, which does not hold C. `flow.flow_ids([Q])` builds Q and exits 0 with no holds. The result is the same if the entry names C but the host's merged head is `pinned_head`. No reader compares `end["head"]` with the host's `headRefOid`, or checks again that it holds the round commit. This needs a hand edit: D writes the head from the host only after the proof (`merge.py:1592-1608`), and a merged PR's head cannot move. Iterations 8, 9 and 10 fixed the same kind of case (an incomplete entry, the wrong base, two PRs), each one a hand-built `ended` entry a reader trusted. So this is the one field left. The human should rule either way. One option: rule that a whole `ended` entry on the right base and the right PR is trusted for its head, which ends this series of findings. The other: have `merged_into` / `is_merged` compare `end["head"]` with the host's `headRefOid` (`merged.merged_head`, `merged.py:171`). This is a scope decision, and the size limit below may decide it.
- NEEDS-HUMAN [human] — Size: by my count, the production hunks of `patch.diff` (`template/src/`, diff bytes including context lines) come to 149,555 bytes. That is up from 148,945 at iteration 10, against the 150 KB stop rule. My counting method may differ from yours. If it matches, any further production fix (including the one above) crosses the limit, so the next step is a sign-off decision, not another iterate-do.

## The reviewer's claims

- `check-gates.json` C4 "red without the fix, green with it" is true. On its own it is weak evidence for this round's changes, because the red leg reverts the whole feature. The targeted mutations above back it up. C5 "1 added driver-suite test(s) import the production package" is true. T3 ran 3145 tests, OK (2 skipped).
- I found no claim the evidence does not support.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 923 (remark round: reply, resolve, merge)

Scope: `patch.diff` against the patched target at `$PDCA_TARGET`. Gates: C4 red→green, T3 suite OK (3145 tests), host CI docs pass. I found no correctness bug that needs a fix before accept. I traced the reply step (`_round_replies`), the end-of-round proof (`_round_end`), the merge pin under both `merge_requires` values, the `_merge_rounds` loop, and the `ended`/`live` readers in `merged.py` and `flow.py`. They match the brief: refusals happen before any mutation, each record write comes before the next call, and an unreadable `remark-round.json` (`read()` → `{}`) still fails closed at `template/src/pdca_harness/merge.py:1770`. The points below are small.

- NEEDS-HUMAN [human] — `template/src/pdca_harness/merged.py:323`: `marked_for_merge` takes a round bundle only when `remark_round.round_patch(rr)` (the new `patch_sha256` entry) matches today's `patch.diff`. Only this patch's `_publish_round` writes that entry (`template/src/pdca_harness/publish.py`, the `hashes` lines). So a round published by the #922 code before this lands has no hash. The pre-wave merge never takes it, and its hold line tells the human to set the sha256 by hand. #922 (PR #975) is not on main yet, so there are probably no such records in use. Still, someone should decide whether to accept the by-hand step or add a one-time backfill (for example: when `pushed[n]` is set and `patch.diff` is unchanged, record its hash).
- `template/src/pdca_harness/merge.py:987`: `_still_listed` re-reads the PR's whole thread list (every page) for each thread whose node read says NOT_FOUND. With several gone threads in one round, that is one full list read per thread. Reading the list once per `_round_replies` call and reusing it would be enough. This is an efficiency cleanup only; it doesn't change behavior.
- `template/src/pdca_harness/merge.py:1264` and `:1641`: `_round_replies` and `_round_plan` each repeat the same `urlsplit(pr_url).hostname` try/except, and `_review_threads` has a third copy (`:678`). The `replied:<sha>` / `resolved:<sha>` strings are also built twice, in `_judge` (`:1169`) and `_round_replies` (`:1327`). A small shared helper would remove the copies. Cosmetic.
- `template/src/pdca_harness/flow.py:1880`: the `else todo[0]` fallback in `p = stopped[0] if stopped else todo[0]` never runs. `merge.merge_wave` always appends the failing bundle to `stopped` before it returns non-zero (`merge.py:214-218`). It does no harm, but if it ever did run, it would blame the wrong bundle. Dropping it or asserting would make that clear.
- `template/src/pdca_harness/merge.py:1617` (`_round_plan`): a dry run of a bundle whose merge was already requested returns `"wait"`, and `_merge_one` then returns 0. A dry wave run therefore goes on as if that bundle merged. This matches the brief (a dry run sends nothing and only prints the plan), so I'm noting it, not calling it a defect.

No other findings on either lens: correctness, or reuse and simplification.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Confirm merged-history coverage of the affected-path prior-art search before sign-off. The brief records the five production paths, the closed-unmerged results and the human’s overlap clearance. The disposable checkout has one synthetic base commit and no remote, so it cannot corroborate merged history.
- [x] C5 Causal adequacy — Require proof of the PR’s target repository before releasing dependents. The two-repository probe recorded `ended` and built Q with exit 0 after the PR merged into `org/foreign @ main`, while `org/repo @ main` lacked the round commit (`template/src/pdca_harness/merge.py:1583`, `template/src/pdca_harness/merged.py:144`, `review-repo-proof.log`).
- [x] T5 Judgment — Add a deduplication regression with the existing reply on page two. The 66-case suite stayed green with valid next-page cursors suppressed and encountered zero such cursors. An independent two-page probe followed the cursor, resolved T1 and posted zero replies (`template/tests/test_merge_remark_round_resolve.py:390`, `template/src/pdca_harness/merge.py:1074`, `review-pagination-suite.log`, `review-pagination.log`).
- [x] Validation — fitness-to-purpose — Accept the offline workflow for this slice and assess real-host readiness at rollout. The independent runs exercised the prescribed Git fixture with stubbed `gh`. A real merge queue, a pending review and GitHub App authentication remain unexercised under the brief’s rollout decision (`template/tests/test_merge_remark_round_resolve.py:1232`, `docs/07-crosscutting.md:1291`).
- [x] Readers trust the head named in a persisted `ended` entry (`template/src/pdca_harness/merged.py:121-150` and `:75-94`, through `remark_round.py:182-216`). **Concrete case, run in scratch:** P's round 1 is published with round commit C. I then add by hand a complete `ended` entry `{"round": 1, "head": <pinned_head>, "base": "main", "date": today}`. Both records name PR 50, and the host shows PR 50 MERGED into `main` at `pinned_head`, which does not hold C. `flow.flow_ids([Q])` builds Q and exits 0 with no holds. The result is the same if the entry names C but the host's merged head is `pinned_head`. No reader compares `end["head"]` with the host's `headRefOid`, or checks again that it holds the round commit. This needs a hand edit: D writes the head from the host only after the proof (`merge.py:1592-1608`), and a merged PR's head cannot move. Iterations 8, 9 and 10 fixed the same kind of case (an incomplete entry, the wrong base, two PRs), each one a hand-built `ended` entry a reader trusted. So this is the one field left. The human should rule either way. One option: rule that a whole `ended` entry on the right base and the right PR is trusted for its head, which ends this series of findings. The other: have `merged_into` / `is_merged` compare `end["head"]` with the host's `headRefOid` (`merged.merged_head`, `merged.py:171`). This is a scope decision, and the size limit below may decide it.
- [x] Size: by my count, the production hunks of `patch.diff` (`template/src/`, diff bytes including context lines) come to 149,555 bytes. That is up from 148,945 at iteration 10, against the 150 KB stop rule. My counting method may differ from yours. If it matches, any further production fix (including the one above) crosses the limit, so the next step is a sign-off decision, not another iterate-do.
- [x] `template/src/pdca_harness/merged.py:323`: `marked_for_merge` takes a round bundle only when `remark_round.round_patch(rr)` (the new `patch_sha256` entry) matches today's `patch.diff`. Only this patch's `_publish_round` writes that entry (`template/src/pdca_harness/publish.py`, the `hashes` lines). So a round published by the #922 code before this lands has no hash. The pre-wave merge never takes it, and its hold line tells the human to set the sha256 by hand. #922 (PR #975) is not on main yet, so there are probably no such records in use. Still, someone should decide whether to accept the by-hand step or add a one-time backfill (for example: when `pushed[n]` is set and `patch.diff` is unchanged, record its hash).
- [x] **A round driven but not accepted, inside F's loop: unsaid, and the code's own default is "success", not the brief's fail-closed rule.** F says the shared function "drives the round (`_drive_wave`); publishes it; merges again (A–D)". The Cases' "Round publish" row only covers a round that reached COMPLETE: "not done → refused as today; commit sha → A–D; no-change → …". The brief does not say what happens when the round's `_drive_wave` leaves P DISCONTINUED, waiting on sign-off, or short of its pass cap (pre-wave pool or `budget - spent` used up). The code treats these states differently: `remark_round.line` has a DISCONTINUED branch ("the PR is still open and is the human's to close", `remark_round.py:219-221`) and an "is {st}" branch (`:222-223`). `merge._merge_one` returns **0** for any non-COMPLETE bundle *before* the live-round check (`merge.py:869-870`), and `merge_wave` reads 0 as merged (`merge.py:177-183`). Today the flow never calls the merge again after a round (`flow.py:3601`, `:3616-3620`). F does call it again, so "merges again" on a round left DISCONTINUED reads as a merge. F then "goes on with the members the stop left unattempted", and the wave boundary does not print `STOPPING`. The brief should name the cell: a round not COMPLETE after its drive → no merge call, hold, a line from `remark_round.line`, non-zero, at both the wave boundary and the pre-wave step.
- [x] **The run's `"round"` hold and the exit code when a round ends in this run.** Criterion (2) needs the run to exit 0. D's reader list covers the wave loop's round hold at `flow.py:3517` ("an ended round is added to `published` with no hold"). It does not cover the other two places that set the hold: the wave merge branch adds P to `held_round` *before* driving the round (`flow.py:3595`), and the end of the run turns every name in `held_round` into a `"round"` hold for the caller's exit code (`flow.py:3713`). The brief does not say which outcomes leave a bundle in `held_round` and which take it out. The outcomes are: ended in this run; queued (`merge_requested`); MERGED without proof; reply step refused; round not accepted. Without that, either criterion (2) fails, or Do decides for itself which round outcomes count as holds.
- [x] **A live, not-ended round bundle that the pre-wave walk does not take: the hold line is unsaid, and after this change it would mislead.** Under A and E, `takes` (`flow.py:1765-1776`) takes a round bundle only when it is COMPLETE and marked per E, its PR is on record for the dependent's repo, `_own_target(p) == target`, and the PR reads OPEN (or MERGED with the round not ended). Every other state is left out, and the brief does not say what the dependent's hold line is for any of them:
- [x] **`merge_requested`: a failed write, an unreadable entry, and a present entry whose threads are not all done.** D (Queued) says "Before returning, write a `merge_requested` entry". The brief does not say what happens when that write fails. D (Re-run while still queued) applies only when the entry is present, the PR reads OPEN and every addressed thread is `resolved:<sha>` or `resolved-elsewhere`. Every other combination goes down the normal path. That path ends in `_undo_ready` on a non-green rollup (`merge.py:1080`) or on a failed merge (`merge.py:1122`), and D itself says that pulls a queued PR out of the queue. The unsaid cells are:
- [x] **B's "MERGED → … goes on to D" does not say which `_merge_one` steps are skipped.** A orders the reply step before the expected-checks refusal (`merge.py:951`), the target-base read (`:963`) and the ready-mark (`:988`). D says it starts "After every `gh pr merge` that exits 0". B's MERGED cell, and A's "takes a round bundle … whose PR reads MERGED, so that D can run for it", make no merge call. So the brief does not say whether `expected_checks_error`, `_target_base` and `gh pr ready` still run on a MERGED PR before D. Nor does it say what an `expected_checks_error` does to an otherwise-provable MERGED round (refuse, which leaves the round live, or prove and end it). One sentence would settle it: MERGED at B → D's read and proof only, with no later `_merge_one` step.
- [x] **The main criterion relies on a host behaviour the brief never states, and leg (f) seems to contradict it.** A round opens only after `gh pr merge` fails and the host reports `BLOCKED` with unresolved threads. `_remarks_block` (`merge.py:765-784`) returns "" for anything else, and `flow.py:3569-3587` calls `open_round` only on that stop. So in the Batch, P's first merge was blocked by unresolved T1 + T2. The brief then has T2 recorded `declined` and never resolved: "Threads whose verdict is `held` or `declined` get neither call" (C). Yet criterion (2) expects the second `gh pr merge` for P to succeed with T2 still unresolved on the host. Leg (f), "after round 1 the stub still reports T2 open → no second round … 'remark rounds exhausted'", is the same host state, but there the merge is blocked. F's last bullet says the same: "only `declined` threads still open … the run stops as #838 leaves it". The only difference between (2) and (f) is what the stub returns from the merge. Consider a host whose blocking rule is conversation resolution, which is what the round's own trigger implies. There, any declined thread makes (f) the real outcome, and on such a host criterion (2) would never happen. `open_round` returns `_exhausted` at `used >= cap` (`remark_round.py:539-541`) before it ever checks for new threads. Decision 8 makes this offline fixture *the* success criterion, so the brief should say which host condition the stub models when it lets P merge with T2 open (and why the first merge was blocked but the second is not). Otherwise it should accept that P is blocked again while T2 is unresolved, and change (2) or the declined-thread design to match.
- [x] **"`gh pr merge` is called once for P" is false for the run the criterion describes.** Criterion (2) says "`gh pr merge` is called once for P, with `--match-head-commit` set to a head that contains the round commit". The Batch runs `flow.flow_ids([P, S, Q])` from the start, and "P is blocked by bot threads T1 and T2". The only way that block arises in the run is a first `gh pr merge` that fails (`merge.py:1103-1115`) before the round opens (`flow.py:3569-3579`). So the stub will record at least two `gh pr merge` calls for P. As written the assertion is either red after the fix or quietly rewritten by Do. Scope it to "once after the round's publish", or seed P as already blocked (a `merge-remarks.json` from an earlier run) so the run has only one merge.
- [x] **D's "each reader of `live()` on `3abc3af`" list leaves out two readers.** Grep shows `remark_round.live(` also at `gates.py:389` (the C4 worktree-mismatch row) and `gates.py:583` (PDCA_BASE set to the round's PR head plus `head_check`). Neither appears under "Treat an ended round as over" or "Keep today's live-round behaviour". The catch-all only covers "any reader added later", and these are not later. Keeping live behaviour there is probably right, because `patch.diff` is still only the delta. But the brief claims the list is complete, and Do will be judged against it. Name both readers in the "keep" list, so a reviewer does not flag them as unclassified, and so Do does not route them through `ended()`.
- [x] size backstop — this slice is behaving oversized: patch is 301 KB (threshold 125 KB); 6 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- By / date: Eduard Ralph / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
