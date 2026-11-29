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

Review of #923, which lets a merge-mode run reply to and resolve addressed review threads, prove the PR merged into its target base, and continue the wave.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when thread actions are authorized and what merge proof releases the dependent. The affected-path prior-art check confirms the two prerequisite PRs and the existing merge-refusal behavior. `brief.md:159`, `brief.md:212`, `brief.md:296`. |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed, the end-to-end test reached round publish and failed because the host stub received zero replies. `template/tests/test_merge_remark_round_resolve.py:651`, `review-tmp/red.log:2188`. |
| C3 Change | PASS | The patch covers the approved reply, merge proof, and same-run continuation. The pre-wave walk still starts from prerequisites, preserving #879’s ownership of picking up previously unattempted siblings. `template/src/pdca_harness/flow.py:2032`, `template/src/pdca_harness/flow.py:3835`. |
| C4 Verification (red→green) | PASS | The same 139 tests ran with the fix stashed and restored. The first run had 94 assertion failures and the restored run passed all 139. `review-tmp/red.log:3468`, `review-tmp/green.log:2041`, `gate-logs/C4-verify.log:5545`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the dependent held when saved completion disagrees with its target base — with the host and a complete `ended` entry reporting `release`, and `publish.json` still recording `main`, a retry built Q from `main` and exited 0. `template/src/pdca_harness/remark_round.py:182`, `template/src/pdca_harness/merged.py:118`, `review-tmp/round-proof.log:23`. |
| T1 Structure | PASS | The pre-wave and wave-boundary entry points share the round lifecycle, with explicit outcomes for a reply refusal and an unproven merge. The production portion is 146,969 diff bytes, within the standing 150 KB limit. `template/src/pdca_harness/flow.py:1864`, `template/src/pdca_harness/flow.py:2067`, `brief.md:409`. |
| T2 Shape | PASS | Local Markdown lint, 70-page render and link audit, and the workflow’s relative-link and ADR scanners passed. Both frozen docs logs agree. `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | Local render coverage passed. The sole local driver failure passed on retry with the fixture’s Git identity. The frozen run confirms update compatibility and the complete driver suite. `review-tmp/root-copier.log:57`, `review-tmp/driver-retry.log:1`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:4099`. |
| T4 Contribution | N/A | The Check gate deferred because the contribution drafts are created later. The substantive audit runs again at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Exercise the queued no-change retry using the publisher’s own hash — all 139 focused tests still passed when five no-change hash writes were suppressed. Without a hand-seeded hash, Q stayed held after the queued PR landed. `template/tests/test_merge_remark_round_resolve.py:1321`, `template/src/pdca_harness/publish.py:737`, `review-tmp/no-change-hash.log:2041`, `review-tmp/no-change-retry.log:36`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this workflow is ready for the intended host and credentials — the offline fixture exercised queueing, restart, and eventual release, while a live merge queue, a pending review, and GitHub App authentication remain rollout checks. `template/tests/test_merge_remark_round_resolve.py:1199`, `brief.md:17`, `brief.md:416`. |

## Evidence notes

- The disposable target matched the folded base identified in the brief. I stashed only the five production modules so all three changed test files stayed in place, then restored the stash and confirmed the supplied diff was applied. The production-path scanner found the new test imports `pdca_harness`, and the assertion red confirms it exercises the production flow. I found no added capability probe in that flow. `gate-logs/C5-prod-path.log:10`, `review-tmp/red.log:2190`.
- The prior-art check matched all eleven affected paths against GitHub’s merged, closed, and open PR file lists. There were 159 merged and eight closed-unmerged PRs touching at least one path. The related merged predecessor is #849, while #967 and #975 supply the folded prerequisites. The closed-unmerged overlaps concerned branch updates, stack handling, or gate behavior. `brief.md:296`.
- The local root suite ran 47 tests with Copier and skipped the release update suite because the disposable checkout has no release tags. The frozen run shows all five update-compatibility tests passed. My Git identity override caused the only local driver failure. The DCO assertion passed with the override removed, and the frozen driver run passed with two skips. `review-tmp/root-copier.log:57`, `review-tmp/driver-suite.log:4013`, `review-tmp/driver-retry.log:1`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:4099`.

## Live rollout check

1. In a disposable repository with a merge queue, set `wave_mode = "merge"`, `remark_rounds = 1` and `merge_wait_secs = 0` in `[driver]`. Use a prerequisite bundle P with a listed bot’s blocking review and a dependent bundle Q. Run `pdca flow <P-id> <Q-id>` and accept the round with one addressed thread.
2. While the PR is queued, run `gh pr view <P-PR-URL> --json state,isDraft,headRefOid,baseRefName` and `pdca flow <Q-id>`. Check that the PR stays ready, the reply appears once, `merge_requested` persists, and Q stays held with no second merge request. After the host reports MERGED into the intended base, rerun `pdca flow <Q-id>` and check that it records `ended` and starts Q.
3. Repeat on fresh sandbox PRs with a pending review under the posting account and with the intended GitHub App installation token. With the App token, check `gh api graphql -f 'query=query { viewer { login __typename } }'` under the same credentials the driver will use. Check whether the pending-review reply is visible, attributable to the posting identity, and still appears exactly once after a retry.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 923, iteration 9

**Verdict: I could not refute the fix.** The red→green proof holds, and the iteration-8 fixes are real and covered by tests. I found one gap in the scope the human set for iteration-8 item 2, one small crash on unlikely input, and one item for the live-trial checklist.

## What I tried and could not break

- **The red→green proof.** `gate-logs/C4-verify.log`: green is 61/61 OK. With the production change reverted, all 61 tests in `test_merge_remark_round_resolve.py` fail (I compared the test list against the FAIL names in the red leg: every one appears). No test passes for free. I re-ran the file on a scratch copy of `$PDCA_TARGET`: 61 tests, OK.
- **Planted bugs (mutation tests).** I disabled one guard at a time in a scratch copy. All 12 turned at least one test red:
  - thread-to-PR binding `merge.py:1055`;
  - `ended` date check `remark_round.py:201-215`;
  - exact suffix `merge.py:1064` (`endswith` changed to `in`);
  - `merge_requested` kept beside `ended` `merge.py:1606`;
  - thread-id sort `remark_round.py:256`;
  - end read-back check `merge.py:1600`;
  - the pin under `"required"` `merge.py:2036`;
  - the `pr_url` agreement check `merge.py:1122`;
  - the base equals target check `merge.py:1577`;
  - the account-kind match `merge.py:1065-1066`;
  - the per-round hash `merged.py:318`;
  - head must be a sha `merge.py:1091`.
- **Production path.** The stub answers the per-thread read with the PR that really owns the thread (`test_merge_remark_round_resolve.py:387-389`), so leg (u) for a thread on another PR runs the real `_thread_state`, not a copy of it. The pre-wave step does not run under the stub publisher (`flow.py:3611`), so a dry run cannot reach the live reply step that way. Only `flow.py` calls `merge_wave` / `_merge_one`, so return codes 2 and 3 are not misread anywhere else.

## Findings

- NEEDS-HUMAN [human] — `remark_round.py:182-189` (`end_entry`), `merged.py:121-139` (`merged_into`): the fix for iteration-8 item 2 checks only the **shape** of the `ended` entry. A whole hand-written entry that lies about the base still releases Q. No reader compares the entry's `base` with the bundle's target (`publish._resolve_target`) or with the host's `baseRefName`: `merged_into` reads only `state` = MERGED and the publish record's base.
  - Concrete case (run on a scratch copy): the test's own entry at `test_merge_remark_round_resolve.py:1418-1419`, `{"round": 1, "head": <merged head>, "base": "main", "date": TODAY}`, with no field removed, written after P merged into `release`. Then `flow_ids([Q])` returns rc 0 with Q built and `holds == {}`. That is the iteration-8 outcome (Q built from `main` while P's round merged into `release`), with only the missing date added.
  - The sign-off scoped the fix to "not complete and readable", and the merge step itself never writes a wrong base, so only a hand edit gets here. Whether readers should also check `end["base"]` against the target is a scope call. That check is cheap, and the brief's invariant says the run "never infers … from its own record alone".
- NEEDS-HUMAN [impl] — `merge.py:1342` with `:1370-1371`: the binding check tests `where.get("on")` for truth, not for presence. If the host returns `pullRequest.url` as `""`, `_thread_state` returns `{"on": ""}` (`:1052-1056`, `""` is a `str` and differs from `pr_url`). The check at `:1342` passes, and the loop then raises `KeyError: 'resolved'` at `:1371`.
  - I confirmed this by wrapping `merge._ask` to blank that field. `_merge_wave(P)` raised `KeyError 'resolved'`.
  - At a wave boundary `merge_wave` is not run through `_isolate`, so this is a traceback, not a fail-closed stop with a line. If an earlier addressed thread sorts first, it has already been replied to and resolved before the crash.
  - The input is unlikely. The fix is one line: `if "on" in where:`.
- NEEDS-HUMAN [human] — `merge.py:872` (`_THREAD_COMMENTS_QUERY` reads `body author { __typename login }` only): add this to the decision-8 live-trial checklist, next to the existing "reply while the `gh` account has a pending review" item. If `addPullRequestReviewThreadReply` lands in the viewer's pending review, the de-dup read, which runs as the viewer, would also count that unpublished reply as ours. A re-run would then never post it publicly, and the thread would be resolved and P merged. Reading the comment's `state` and counting only a SUBMITTED reply would close this, if the trial shows pending replies happen. This can't be checked offline, so I'm not counting it as a refutation.
- Note (no action needed): `merge.py:1041-1043` checks "gone" before the binding check at `:1055`. A record thread id that is on another PR and that the host answers NOT_FOUND for is recorded `resolved-elsewhere` once P's own thread list does not list it. Nothing is posted, so the iteration-8 rule (host proof before any mutation) holds. It only matters for a hand-corrupted record.

## Where the reviewer might have rationalized

- `check-gates.json` C4 "red without the fix, green with it": confirmed (61/61 red), not overstated.
- C5 "added test exercises production": confirmed. The stub models the host, and every guard I disabled was caught.
- I have no reviewer verdict text to check beyond the gate rows. The one claim I would push back on is any reading of iteration-8 item 2 as "an `ended` entry can no longer release Q wrongly". It can, if the entry is well-formed (first finding above).
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 923 (iteration 9)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
I read the patched tree at `$PDCA_TARGET` (`merge.py`, `remark_round.py`, `merged.py`,
`publish.py`, `flow.py`) and the resolve test file, and checked the gate logs (T3: 3140 tests OK;
C4 red-then-green).

## Correctness

I found no correctness bug that needs a human or another Do pass. What I checked:

- Iteration-8 item 1 (a thread on another PR) is closed. `_thread_state` reads
  `pullRequest { url }` on every page and returns `{"on": url}` before it looks at any comment
  (`template/src/pdca_harness/merge.py:1048-1056`). `_round_replies` stops on that before any
  mutation, and also before any `declined` write (`merge.py:1342-1347`). The regression test is
  at `template/tests/test_merge_remark_round_resolve.py:2060`.
- Iteration-8 item 2 (an incomplete `ended` entry) is closed. `_round_entry` now needs a round
  number, a commit sha and a real `YYYY-MM-DD` date (`template/src/pdca_harness/remark_round.py`,
  `_round_entry`), and `_round_end` checks its own entry with `end_entry` before it writes it
  (`merge.py:1599-1604`). The wrong-base test covers five broken shapes as subtests
  (`test_merge_remark_round_resolve.py:1402-1429`).
- Write order in `_round_replies` is right. Every host read and every person / other-PR check
  runs for all acting threads before the first write or mutation (`merge.py:1329-1358`), and
  each status is written before the next call (`merge.py:1360-1427`).
- In `_round_end`, a failed `ended` write rolls back only the in-memory key. The
  `merge_requested` entry popped just before it is still on disk, so a re-run only waits
  (`merge.py:1605-1610`). That is safe.
- The pin under `merge_requires = "required"` (`merge.py:2035`) can only be a sha. `_holds`
  returned "" for that head, so it had passed the `_SHA.fullmatch` check (`merge.py:1091`).
- I wondered whether a round bundle added to `held_round` before wave 0
  (`flow.py:3635`) could skip `published.add` at `flow.py:3773` and be published a second time
  in a wave. It can't: `takes()` only picks COMPLETE bundles, and COMPLETE bundles are never in
  the drive set (`_finished_named`, `flow.py:1439-1449`). So nothing is wrong there.

## Low-severity notes (no action needed)

- `template/src/pdca_harness/merge.py:1055`: the PR check compares URLs as exact strings. If the
  repo is renamed or moved after publish, the host returns the new canonical URL, so every
  addressed thread stops as "on another PR". The stop line then points at the record's
  `threads`, not at the rename. This fails closed (nothing posted), so it is safe, but the
  advice could mislead. You could add "or the repo was renamed" to the line.
- `template/src/pdca_harness/flow.py:1827-1834` (`_reply_stopped`, called at `flow.py:1879`):
  in a dry run (`dry=True`), the line says the merge "was stopped by the reply step … (see the
  `merge:` line above)". The line above is actually `merge --dry-run — …: would refuse`. This is
  wording only.

## Reuse / simplification (optional, carried from iterations 6-8, still not done)

- `template/src/pdca_harness/merge.py:1636-1659` vs `merge.py:1257-1313`: `_round_plan`
  repeats `_round_replies`' preflight step by step: `_round_commit`, host parse,
  `MERGE_REQUESTED`, `reply_threads`. The two use the same helpers, so they agree today, but
  the order of the checks is written twice. One shared preflight helper would stop the dry run
  from drifting from the live run. The sign-off already marked this optional.
- `template/src/pdca_harness/merge.py:1292-1294`: the queued path builds its own "done" set of
  statuses. That repeats `_judge`'s `"done"` rule (`merge.py:1186-1188`). Reading the leftover
  threads off `_judge`'s plan would keep one definition. The same goes for the
  `mine` / `finished` strings, which are rebuilt at `merge.py:1169-1170` and `merge.py:1326-1327`.
- The `urlsplit(pr_url).hostname` + `ValueError` parse now appears three times
  (`merge.py:678`, `merge.py:1263-1266`, `merge.py:1639-1642`). A small `_host(pr_url)` helper
  would cover all three.
- `template/src/pdca_harness/merge.py:663-665`: the reflow of the `_review_threads` docstring
  left a broken line ("with the end cursor of" / "the page before it"). Cosmetic.

No NEEDS-HUMAN items. Both lenses are clean apart from the optional notes above.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Keep the dependent held when saved completion disagrees with its target base — with the host and a complete `ended` entry reporting `release`, and `publish.json` still recording `main`, a retry built Q from `main` and exited 0. `template/src/pdca_harness/remark_round.py:182`, `template/src/pdca_harness/merged.py:118`, `review-tmp/round-proof.log:23`.
- [ ] T5 Judgment — Exercise the queued no-change retry using the publisher’s own hash — all 139 focused tests still passed when five no-change hash writes were suppressed. Without a hand-seeded hash, Q stayed held after the queued PR landed. `template/tests/test_merge_remark_round_resolve.py:1321`, `template/src/pdca_harness/publish.py:737`, `review-tmp/no-change-hash.log:2041`, `review-tmp/no-change-retry.log:36`.
- [ ] Validation — fitness-to-purpose — Decide whether this workflow is ready for the intended host and credentials — the offline fixture exercised queueing, restart, and eventual release, while a live merge queue, a pending review, and GitHub App authentication remain rollout checks. `template/tests/test_merge_remark_round_resolve.py:1199`, `brief.md:17`, `brief.md:416`.
- [ ] `remark_round.py:182-189` (`end_entry`), `merged.py:121-139` (`merged_into`): the fix for iteration-8 item 2 checks only the **shape** of the `ended` entry. A whole hand-written entry that lies about the base still releases Q. No reader compares the entry's `base` with the bundle's target (`publish._resolve_target`) or with the host's `baseRefName`: `merged_into` reads only `state` = MERGED and the publish record's base.
- [ ] `merge.py:1342` with `:1370-1371`: the binding check tests `where.get("on")` for truth, not for presence. If the host returns `pullRequest.url` as `""`, `_thread_state` returns `{"on": ""}` (`:1052-1056`, `""` is a `str` and differs from `pr_url`). The check at `:1342` passes, and the loop then raises `KeyError: 'resolved'` at `:1371`.
- [ ] `merge.py:872` (`_THREAD_COMMENTS_QUERY` reads `body author { __typename login }` only): add this to the decision-8 live-trial checklist, next to the existing "reply while the `gh` account has a pending review" item. If `addPullRequestReviewThreadReply` lands in the viewer's pending review, the de-dup read, which runs as the viewer, would also count that unpublished reply as ours. A re-run would then never post it publicly, and the thread would be resolved and P merged. Reading the comment's `state` and counting only a SUBMITTED reply would close this, if the trial shows pending replies happen. This can't be checked offline, so I'm not counting it as a refutation.
- [ ] **A round driven but not accepted, inside F's loop: unsaid, and the code's own default is "success", not the brief's fail-closed rule.** F says the shared function "drives the round (`_drive_wave`); publishes it; merges again (A–D)". The Cases' "Round publish" row only covers a round that reached COMPLETE: "not done → refused as today; commit sha → A–D; no-change → …". The brief does not say what happens when the round's `_drive_wave` leaves P DISCONTINUED, waiting on sign-off, or short of its pass cap (pre-wave pool or `budget - spent` used up). The code treats these states differently: `remark_round.line` has a DISCONTINUED branch ("the PR is still open and is the human's to close", `remark_round.py:219-221`) and an "is {st}" branch (`:222-223`). `merge._merge_one` returns **0** for any non-COMPLETE bundle *before* the live-round check (`merge.py:869-870`), and `merge_wave` reads 0 as merged (`merge.py:177-183`). Today the flow never calls the merge again after a round (`flow.py:3601`, `:3616-3620`). F does call it again, so "merges again" on a round left DISCONTINUED reads as a merge. F then "goes on with the members the stop left unattempted", and the wave boundary does not print `STOPPING`. The brief should name the cell: a round not COMPLETE after its drive → no merge call, hold, a line from `remark_round.line`, non-zero, at both the wave boundary and the pre-wave step.
- [ ] **The run's `"round"` hold and the exit code when a round ends in this run.** Criterion (2) needs the run to exit 0. D's reader list covers the wave loop's round hold at `flow.py:3517` ("an ended round is added to `published` with no hold"). It does not cover the other two places that set the hold: the wave merge branch adds P to `held_round` *before* driving the round (`flow.py:3595`), and the end of the run turns every name in `held_round` into a `"round"` hold for the caller's exit code (`flow.py:3713`). The brief does not say which outcomes leave a bundle in `held_round` and which take it out. The outcomes are: ended in this run; queued (`merge_requested`); MERGED without proof; reply step refused; round not accepted. Without that, either criterion (2) fails, or Do decides for itself which round outcomes count as holds.
- [ ] **A live, not-ended round bundle that the pre-wave walk does not take: the hold line is unsaid, and after this change it would mislead.** Under A and E, `takes` (`flow.py:1765-1776`) takes a round bundle only when it is COMPLETE and marked per E, its PR is on record for the dependent's repo, `_own_target(p) == target`, and the PR reads OPEN (or MERGED with the round not ended). Every other state is left out, and the brief does not say what the dependent's hold line is for any of them:
- [ ] **`merge_requested`: a failed write, an unreadable entry, and a present entry whose threads are not all done.** D (Queued) says "Before returning, write a `merge_requested` entry". The brief does not say what happens when that write fails. D (Re-run while still queued) applies only when the entry is present, the PR reads OPEN and every addressed thread is `resolved:<sha>` or `resolved-elsewhere`. Every other combination goes down the normal path. That path ends in `_undo_ready` on a non-green rollup (`merge.py:1080`) or on a failed merge (`merge.py:1122`), and D itself says that pulls a queued PR out of the queue. The unsaid cells are:
- [ ] **B's "MERGED → … goes on to D" does not say which `_merge_one` steps are skipped.** A orders the reply step before the expected-checks refusal (`merge.py:951`), the target-base read (`:963`) and the ready-mark (`:988`). D says it starts "After every `gh pr merge` that exits 0". B's MERGED cell, and A's "takes a round bundle … whose PR reads MERGED, so that D can run for it", make no merge call. So the brief does not say whether `expected_checks_error`, `_target_base` and `gh pr ready` still run on a MERGED PR before D. Nor does it say what an `expected_checks_error` does to an otherwise-provable MERGED round (refuse, which leaves the round live, or prove and end it). One sentence would settle it: MERGED at B → D's read and proof only, with no later `_merge_one` step.
- [ ] **The main criterion relies on a host behaviour the brief never states, and leg (f) seems to contradict it.** A round opens only after `gh pr merge` fails and the host reports `BLOCKED` with unresolved threads. `_remarks_block` (`merge.py:765-784`) returns "" for anything else, and `flow.py:3569-3587` calls `open_round` only on that stop. So in the Batch, P's first merge was blocked by unresolved T1 + T2. The brief then has T2 recorded `declined` and never resolved: "Threads whose verdict is `held` or `declined` get neither call" (C). Yet criterion (2) expects the second `gh pr merge` for P to succeed with T2 still unresolved on the host. Leg (f), "after round 1 the stub still reports T2 open → no second round … 'remark rounds exhausted'", is the same host state, but there the merge is blocked. F's last bullet says the same: "only `declined` threads still open … the run stops as #838 leaves it". The only difference between (2) and (f) is what the stub returns from the merge. Consider a host whose blocking rule is conversation resolution, which is what the round's own trigger implies. There, any declined thread makes (f) the real outcome, and on such a host criterion (2) would never happen. `open_round` returns `_exhausted` at `used >= cap` (`remark_round.py:539-541`) before it ever checks for new threads. Decision 8 makes this offline fixture *the* success criterion, so the brief should say which host condition the stub models when it lets P merge with T2 open (and why the first merge was blocked but the second is not). Otherwise it should accept that P is blocked again while T2 is unresolved, and change (2) or the declined-thread design to match.
- [ ] **"`gh pr merge` is called once for P" is false for the run the criterion describes.** Criterion (2) says "`gh pr merge` is called once for P, with `--match-head-commit` set to a head that contains the round commit". The Batch runs `flow.flow_ids([P, S, Q])` from the start, and "P is blocked by bot threads T1 and T2". The only way that block arises in the run is a first `gh pr merge` that fails (`merge.py:1103-1115`) before the round opens (`flow.py:3569-3579`). So the stub will record at least two `gh pr merge` calls for P. As written the assertion is either red after the fix or quietly rewritten by Do. Scope it to "once after the round's publish", or seed P as already blocked (a `merge-remarks.json` from an earlier run) so the run has only one merge.
- [ ] **D's "each reader of `live()` on `3abc3af`" list leaves out two readers.** Grep shows `remark_round.live(` also at `gates.py:389` (the C4 worktree-mismatch row) and `gates.py:583` (PDCA_BASE set to the round's PR head plus `head_check`). Neither appears under "Treat an ended round as over" or "Keep today's live-round behaviour". The catch-all only covers "any reader added later", and these are not later. Keeping live behaviour there is probably right, because `patch.diff` is still only the delta. But the brief claims the list is complete, and Do will be judged against it. Name both readers in the "keep" list, so a reviewer does not flag them as unclassified, and so Do does not route them through `ended()`.
- [ ] size backstop — this slice is behaving oversized: patch is 284 KB (threshold 125 KB); 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human sign-off (issue_923, attempt 9): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~147 KB (146,969 bytes) of the 290 KB patch, so keep the fixes tight. The design held; the findings are one fail-open bug and two local gaps, not brief gaps. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work. Fix in production code: 1. Check the `ended` entry's base, not just its shape (reviewer C5 + adversary, remark_round.py:182-189 `end_entry`, merged.py:118-139 `merged_into`). A complete, well-formed `ended` entry whose `base` is not the dependent's target base (e.g. the entry and the host say `release`, publish.json says `main`) still released Q: the retry built Q from `main` and exited 0. Every reader that treats the round as ended must compare `end["base"]` with the bundle's target base (`publish._resolve_target`) and the base the dependent counts into; on a mismatch, treat the round as not ended: Q held, non-zero, a line naming both bases. Add the case to the wrong-base test (test_merge_remark_round_resolve.py:1402-1429). 2. Empty thread PR URL crashes the reply step (adversary, merge.py:1342 with :1370-1371). The binding check tests `where.get("on")` for truth, so `{"on": ""}` passes and the loop raises `KeyError: 'resolved'`. Test for presence (`if "on" in where:`) so it fails closed with the other-PR line, before any mutation. Add a test where the host returns `pullRequest.url` as "". Add a test for a check no test pins today: 3. Queued no-change retry with the publisher's own hash (reviewer T5, test_merge_remark_round_resolve.py:1321, publish.py:737). All tests stayed green with the five no-change hash writes suppressed; without the hand-seeded hash, Q stayed held after the queued PR landed. Drive leg (n) / the queued no-change retry from the hash the publisher writes, not one the test seeds, so suppressing those writes turns it red. Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8). Its checklist: a merge queue, a reply while the `gh` account has a pending review (and whether the de-dup read counts an unsubmitted pending reply as ours; if so, count only SUBMITTED comments), and a run with a GitHub App installation token (`viewer { login __typename }`). Optional cleanups (code review, not required): one shared preflight for `_round_replies` / `_round_plan`; a `_host(pr_url)` helper; reuse `_judge`'s "done" rule on the queued path; "or the repo was renamed" in the other-PR line; dry-run wording in `_reply_stopped`.
- By / date: Eduard Ralph / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
