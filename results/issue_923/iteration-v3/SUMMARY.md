# Result — issue 923 / merge-mode-remark-round-reply-resolve-merge

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On `StackFoldGit` with `gh` stubbed (PR state, head, rollup, remark reads, the per-thread comment read, and the two GraphQL mutations recorded), builder/reviewer/sign-off leaves stubbed, publisher **not** in stub mode, `wave_mode = "merge"`, `merge_requires = "all"`, a batch with P and a sibling S in wave 0 and Q (`Depends on: P`) in wave 1, P blocked by T1 (`a.py:12`) and T2 (`b.py:3`), `remark_rounds = 1`, `remark-responses.json` marking T1 addressed and T2 not, the delta touching `a.py`, run as `flow.flow_ids([P, S, Q])` to the round's `accept`:
  (1) one reply for T1 whose body contains the full round sha, and one resolve for T1; none for T2; `remark-round.json` reads T1 `resolved:<sha>`, T2 `declined`;
  (2) `gh pr merge` is called once for P with `--match-head-commit` set to a head that contains the round commit; S merges, and Q builds in the same run;
  (3) after the run, `pdca status` shows P as COMPLETE, and `iteration-v1/` holds the first accepted `patch.diff` and SUMMARY.md (the archive #921's reopen made).
  Legs: (a) a failing resolve for T1 → no `gh pr merge` this run, non-zero exit, T1 reads `replied:<sha>`; the re-run `flow.flow_ids([P, S, Q])` reaches P through `_merge_prereqs`, posts no second reply, resolves T1 and merges; (b) the reply exists remotely but `remark-round.json` still says `pushed:<sha>` → no second reply is posted, and the record is fixed; (c) a paging error while checking for an existing reply → refusal, nothing posted; (d) the PR head does not contain the round commit → refusal before any mutation; (e) a thread held by a this-round §6 row and marked `addressed: true` → no reply, no resolve, `declined`; (f) after round 1 the stub still reports T2 open → no second round, and the stop line contains "remark rounds exhausted" naming the PR and T2; with `remark_rounds = 2` and a NEW thread T3 on the round commit, a second round opens for T3 only (this child's `merge_wave` re-run is the first place #921's "new thread id" rule can be reached, so it is tested here); (g) a non-collaborator thread is never replied to or resolved; (h) a reply answered with GraphQL `errors` and exit 0 → no resolve, non-zero exit, T1 stays `pushed:<sha>`; (i) T1 already resolved on the host → no call, `resolved-elsewhere`; (j) the PR CLOSED → refusal, nothing posted; MERGED → nothing posted, the wave goes on; (k) the record write failing after the reply → stop, and the re-run posts no second reply; (l) `test_merge.py`, `test_merge_review_remarks.py`, the flow and publish suites, and #921's and #922's tests stay green.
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

Review of #923, which automates replies and resolution for addressed review threads after sign-off and resumes the merge wave.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The success case and recovery rules are falsifiable, and the maintainer's carry-forward settles the pushed-map schema and the authority granted by round sign-off. `template/src/pdca_harness/publish.py:719` |
| C2 Reproduction (red pre-fix) | PASS | With the implementation stashed and the new test retained, the criterion ran and observed zero replies where T1 required one. `template/tests/test_merge_remark_round_resolve.py:440` |
| C3 Change | PASS | The changes to round records, merge and resume paths, tests, and operator docs support the approved slice, including the carry-forward corrections. `template/src/pdca_harness/flow.py:3477` |
| C4 Verification (red→green) | PASS | The independent run changed from 32 assertion failures to all 100 focused tests passing after patch restoration. `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1119` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require the actual merged head to contain the accepted round commit under both merge policies. The default-policy probe ended the round and built Q even though that commit was missing from main. `template/src/pdca_harness/merge.py:1176` |
| T1 Structure | PASS | In-wave and prerequisite merges share the same reply step, so a resumed prerequisite can recover its posted reply before entering the regular merge gates. `template/src/pdca_harness/flow.py:1903`, `template/src/pdca_harness/merge.py:1372` |
| T2 Shape | PASS | Docs lint, render, and link checks passed independently, and the unpublished-at-capacity notice agrees with the focused retry test. `docs/07-crosscutting.md:1262`, `template/tests/test_merge_remark_round_publish.py:746`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The local driver suite passed (3,101 tests, two skips) and the local root suite passed (47 tests, one release-history skip). The frozen root suite covers that release update in 52 passing tests. `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:3154` |
| T4 Contribution | N/A | Contribution text is drafted after Check by design, and the gate audits the actual artifacts at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve pending wave members on a same-batch retry. After a transient resolve failure, the probe merged P, left S open, built Q, and returned 0. `template/src/pdca_harness/flow.py:1662`, `template/src/pdca_harness/merge.py:176` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the reply plan and audit trail are sufficient for the approved same-run automation under the intended host permissions and merge policy. The acceptance run exercised a stubbed host. `template/tests/test_merge_remark_round_resolve.py:165`, `docs/07-crosscutting.md:1259` |

### Reproduced implementation findings

- **C5 — Verify the head GitHub actually merged.** At the final merge call under `merge_requires = "all"`, I rewrote P to the pre-round head, landed that head in the fixture's real Git origin, and returned the successful already-merged response that GitHub CLI allows. The run reported exit 0, wrote `ended: merged`, and built Q. Git ancestry confirmed the round commit was absent from main. The existing stub enforces the head pin on its only successful path, so it misses the already-merged outcome. `template/src/pdca_harness/merge.py:1543`, `template/src/pdca_harness/merge.py:1581`, `template/tests/test_merge_remark_round_resolve.py:204`. [GitHub CLI v2.105.0, already-merged return](https://github.com/cli/cli/blob/v2.105.0/pkg/cmd/pr/merge/merge.go#L281-L295)
- **C5 — Keep the merge marker tied to the last patch the PR received.** With two consecutive `no-change` rounds, the second archive contains the first round's empty delta, while `publish.json` still marks the original, nonempty contribution. I let the queue land P and reran the same batch. P read MERGED, its round remained unended, and Q stayed PLANNED because the patch hashes disagreed. The existing retry test covers one no-change round. `template/src/pdca_harness/merged.py:310`, `template/src/pdca_harness/flow.py:1835`, `template/tests/test_merge_remark_round_resolve.py:964`.
- **T5 — Recover the remaining wave on retry.** I used the supplied failed-resolve leg and checked S as well as P and Q. The first run stopped before attempting S. The second merged P and returned 0 with Q COMPLETE while S had received no merge call. The test finishes by asserting P's merge and the batch result, so it misses S's still-open PR. `template/src/pdca_harness/flow.py:1662`, `template/tests/test_merge_remark_round_resolve.py:507`.
- **T5 — Handle a new eligible thread during prerequisite retry.** After a transient T1 resolve failure, I added T3 on P's round commit and retried twice with a second round available. Both retries stopped on T3 with the record still at round 1 and Q PLANNED. The prerequisite path reports the refusal and excludes P from the path that can open a round, although the docs describe opening a new round for an eligible bot thread with budget left. `template/src/pdca_harness/flow.py:1876`, `template/src/pdca_harness/flow.py:1903`, `docs/07-crosscutting.md:1247`.

### Evidence and sign-off

- The independent production-path scan found the new test importing the production modules, and the red assertion reached the normal flow entry point. The frozen scanner reports the same import. `template/tests/test_merge_remark_round_resolve.py:44`, `template/tests/test_merge_remark_round_resolve.py:384`, `gate-logs/C5-prod-path.log:10`.
- Prior art was checked by all nine affected paths against the folded base's GitHub history and the file lists of all 10 unmerged PRs among 342 closed PRs. The history contains the intended round-opening and publish prerequisites. Eight unmerged PRs share paths and concern distinct stack, merge, or gate work. The comparison to current main touched only the config template among these paths, in the doctor section. [Folded base versus current main](https://github.com/eduralph/pdca-harness/compare/3abc3af677f5b14a9a5eee8bb5579c57907bbde5...main)
- GitHub's published GraphQL schema agrees with the reply and resolve requests. To exercise the host behavior at sign-off, use an approved sandbox repository with required conversation resolution and a merge queue. Set `wave_mode = "merge"`, `merge_requires = "all"`, and `remark_rounds = 1`. Prepare P and S with Q depending on P, put two eligible bot threads on P, and run `pdca flow P S Q` with the sandbox IDs. Accept the plan addressing only T1. Check that T1 gains one full-SHA reply and is resolved, T2 stays open without an automated reply, and Q is held. Resolve T2 manually and rerun the batch. Confirm Q stays held while P is queued. Once P merges, rerun if needed and verify the ended record and Q's base. [GitHub GraphQL pull request reference](https://docs.github.com/en/graphql/reference/pulls)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #923 (merge-mode remark round: reply, resolve, merge)

Two lenses: correctness bugs the patch adds, and reuse / simpler code / efficiency. I read the
reply step (`merge._round_replies` and its helpers), the post-merge check (`_merged_round`,
`_end_round`), the `_merge_one` hooks, the `flow.py` changes (`merge_rounds`, `_picked_up`,
`_merge_prereqs`, `flow_ids`), and the `merged.py` / `remark_round.py` changes. The reply step
matches the brief's binding design: refusals before any call, record before the next call,
`gh` non-zero OR GraphQL `errors` counts as failed, paged de-duplication under
`_review_threads`' rule, and the round-commit check on every head read. I found no blocking
bug. Findings:

- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:3573-3588` with `flow.py:1639-1683`:
  the before-wave-0 pick-up (`_picked_up`) is not limited to remark rounds. With
  `[driver].remark_rounds = 0` (the default), a finished id whose last wave merge stopped on
  review remarks (`merge-remarks.json` present, PR marked and OPEN) is now merged again before
  wave 0 on every re-run of the same ids. While that merge keeps failing, **no wave of the
  re-run is built**, including waves that do not depend on it. Before this patch, such a
  re-run went on and held only that bundle's dependents. `docs/07-crosscutting.md:1133-1137`
  documents the new behavior ("with or without remark rounds"). Sign-off item 2 asked for the
  sibling pick-up in the remark-round setting. The brief lists only the remark-round flow as
  in scope, so a human should confirm that rounds-off runs are meant to change too. If not,
  gate the non-round branch of `_picked_up` (`flow.py:1667-1670`, the
  `stopped_on_remarks` case) on `cfg.remark_rounds > 0`.

- `template/src/pdca_harness/merge.py:958`: the de-duplication treats any comment on the
  thread that contains the full round sha as our reply. A review bot that re-reviews the
  round commit and quotes its full sha in a reply on the same thread would count as our
  reply. The thread would then be resolved with no answer posted. This is the rule the brief
  states ("a comment whose body contains the full round sha"), so it is not a defect against
  the spec. Matching the exact suffix we post, `(addressed in <sha>)`, would close the gap at
  no cost. Advisory only.

- `template/src/pdca_harness/merge.py:871`: `_errors` returns the text `"None"` when the first
  GraphQL error is an object with no `message` (`str(None)`), so the `or "?"` fallback never
  applies. Only the stop message is affected, not control flow. A small cleanup:
  `first.get("message") or first`.

- Reuse: the new `_ask` (`merge.py:843-862`) is a general `gh api graphql --hostname` helper.
  `_review_threads` (`merge.py:642-649`) and `change_requests` (`merge.py:720-722`) still build
  the same command inline. That code was there before this patch, so this is not a finding
  against the patch; a later cleanup could move both onto `_ask`.

- Efficiency, minor: one merge of a round bundle reads the PR state up to three times before
  any mutation: `_picked_up` / `_merge_prereqs.takes()` (`flow.py:1680`, `flow.py:1841`),
  `merged.is_merged` (`merge.py:1341`), and `_round_replies` (`merge.py:1065`). Each read is
  a cheap `gh pr view`, and the last one has to be fresh because it guards the mutations, so
  I recommend no change.

Tests: the 22 new tests in `template/tests/test_merge_remark_round_resolve.py` cover legs
(a) through (k), plus the sign-off items: a queued merge (`test_q`, :901), the no-change
marker hash (`test_r`, :964), and the deferred sibling (`test_f2` / `test_f3`, :637 / :657).
They drive `flow.flow_ids` and `merge.merge_wave` through the production package. In the C4
log they fail before the fix and pass after it. I found no test that passes without
exercising the fix.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Require the actual merged head to contain the accepted round commit under both merge policies. The default-policy probe ended the round and built Q even though that commit was missing from main. `template/src/pdca_harness/merge.py:1176`
- [ ] T5 Judgment — Preserve pending wave members on a same-batch retry. After a transient resolve failure, the probe merged P, left S open, built Q, and returned 0. `template/src/pdca_harness/flow.py:1662`, `template/src/pdca_harness/merge.py:176`
- [ ] Validation — fitness-to-purpose — Confirm the reply plan and audit trail are sufficient for the approved same-run automation under the intended host permissions and merge policy. The acceptance run exercised a stubbed host. `template/tests/test_merge_remark_round_resolve.py:165`, `docs/07-crosscutting.md:1259`
- [ ] `template/src/pdca_harness/flow.py:3573-3588` with `flow.py:1639-1683`: the before-wave-0 pick-up (`_picked_up`) is not limited to remark rounds. With `[driver].remark_rounds = 0` (the default), a finished id whose last wave merge stopped on review remarks (`merge-remarks.json` present, PR marked and OPEN) is now merged again before wave 0 on every re-run of the same ids. While that merge keeps failing, **no wave of the re-run is built**, including waves that do not depend on it. Before this patch, such a re-run went on and held only that bundle's dependents. `docs/07-crosscutting.md:1133-1137` documents the new behavior ("with or without remark rounds"). Sign-off item 2 asked for the sibling pick-up in the remark-round setting. The brief lists only the remark-round flow as in scope, so a human should confirm that rounds-off runs are meant to change too. If not, gate the non-round branch of `_picked_up` (`flow.py:1667-1670`, the `stopped_on_remarks` case) on `cfg.remark_rounds > 0`.
- [ ] **No single default rule for unlisted states.** The brief gives refusals for specific cases only: the head check ("refuse otherwise, with nothing posted"), the paging error ("refuse rather than post") and the failing resolve (leg a). It never says what happens in any other state. Two questions need one answer: (1) is a refusal here `_refuse`, which undoes the ready-mark (`merge.py:525-534`), or a plain STOP, and (2) what is the exit code and stop line? A single sentence such as "any read or mutation outcome not listed: no further mutation for that PR, record what is known, non-zero, STOP via `_next` (`merge.py:518`)" would cover the gaps below. Without it, Do has to invent a policy for each one.
- [ ] **Criterion (2), "pinned to the round commit", is false in a reachable cell.** `_merge_one` updates a PR that is behind its base (`gh pr update-branch`, `merge.py:917-933`) and pins the merge to the updated head (`merge.py:987`). The criterion's own fixture says "a sibling in the wave merges". If that sibling sorts before P (`merge_wave` iterates in order, `merge.py:171`), P falls behind and the pinned head is a merge commit on top of the round sha, not the round sha. Also, under `merge_requires = "required"` there is no `--match-head-commit` pin at all (`merge.py:896` gates the whole block that adds it). The brief needs to say which head is meant, whether "contains" is enough, and what happens when `merge_requires = "required"`.
- [ ] **Mutation outcomes beyond "resolve fails" are unsaid.** There are three gaps. (1) The *reply* call fails, or fails ambiguously, e.g. `gh` exits non-zero after the host accepted it, or GraphQL returns `errors` with exit 0. The brief does not give the record state or the exit code. The paged de-duplication covers the re-run, but this run's behaviour is not stated. (2) The mutation succeeds but writing `remark-round.json` fails (OSError). The brief requires "write each step … before the next call", but there is no instruction for a write that fails. `_remarks_block` already treats this case separately (`merge.py:685-696`). (3) Partial progress across threads, e.g. T1 is done and the reply to a third addressed thread fails. Do the remaining threads continue or stop?
- [ ] **Thread state on the host at reply time is unsaid.** The thread may already be resolved by a human, deleted, or now `isOutdated`. The record may also hold a different sha from an earlier round: in round 2, T1 reads `resolved:<sha1>` while the new round sha is `sha2`. And a thread recorded `declined` in round 1 might be marked `addressed` in round 2. `_review_threads` returns only unresolved threads (`merge.py:614`), so an addressed thread that was resolved by hand never appears in the read. Should that count as a reply that is not needed, as an error, or should the reply still be posted?
- [ ] **What blocks the re-run merge, apart from a new thread, is unsaid.** The brief covers only "a new thread posted on the round commit". These blockers can remain after the reply/resolve step: (1) a `CHANGES_REQUESTED` review, which resolving threads does not clear (`_remarks_block` names it, `merge.py:677-705`); (2) the `declined` T2, or an untouched `ignored: non-collaborator` thread, still unresolved on a host that requires conversation resolution, *with budget left*. Leg (f) gives the stop line only for "remark rounds exhausted", and leg (g) says nothing about the merge outcome. Does each of these open a round, stop with a named line, or loop? "They never re-trigger a round" says what does not happen, but not what does.
- [ ] **PR state and head read cells are unsaid.** (1) P is already merged when the step runs, e.g. a human merged it after the push. `is_merged` returns before any gate (`merge.py:814-815`). Are the addressed threads still replied to and resolved, or left alone? (2) The PR is CLOSED. (3) The head read for the "contains round commit" check fails, or `pr_url` has no host. `_review_threads` already treats a missing host as unknown (`merge.py:601-603`). Only "does not contain" is covered (leg d).
- [ ] **Run modes and merge paths are unsaid.** (1) Dry-run: `flow` passes `dry_run=True` whenever `cfg.publisher.mode == "stub"` (`flow.py:3471`). The brief does not say whether mutations are printed or skipped there. The criterion's "leaves stubbed" should also state that the publisher is *not* in stub mode, or `merge_wave` never calls `gh pr merge`. (2) The pre-wave merge of a marked prerequisite calls `_merge_one` directly (`flow.py:1779-1780`), so a run that resumes after an interrupted round may reach P only on that path. The brief wires the step only into the post-push `merge_wave` re-run. (3) Two PRs in one wave both had rounds, and the first one's resolve fails. `merge_wave` stops at the first non-zero (`merge.py:174-175`), so the second PR is never replied to. Is that intended?
- [ ] **The flow citation points at code that is not on main yet.** The brief cites "replacing #922's stop line … in `flow.py` (`:3471-3477`)". On main, those lines are the existing `merge_wave` call and its `break` (`flow.py:3472-3477`). No #922 stop line exists, and `round_commits` / `remark-round.json` do not appear anywhere in the target. 922 is `PLANNED` (dependency-state.json). Every cell above that depends on how 922 records `pushed:<sha>` therefore rests on a record shape that cannot be read yet. I am flagging this only because it decides which re-run states are real.
- [ ] **The tracker thread could not be checked: no `notes.json` and no `sources/` in the bundle.** The cwd holds only `brief.md` and `dependency-state.json`. The "Design (binding, from #840)" block, and the claim that #922's round "stops with 'reply to / resolve the addressed threads, then re-run'", cannot be checked against any comment. Before sign-off, a human should confirm that the binding design really is #840's latest word and that no later comment changes it.
- [ ] **The prerequisite is not on main, so the base is wrong today and the Reproduction is false.** `dependency-state.json` gives `"922": {"exists": true, "state": "PLANNED"}`. The brief's Reproduction says "With #922 on main, a published round stops …". On the target, a search for `round_commits|remark-round|remark_rounds|remark rounds exhausted|reply to / resolve` in the whole tree finds nothing. So the RED step (Falsifiability: "after the round's publish, no … mutation is recorded") cannot even be set up on `main`. Nothing on main publishes a round. The bundle has to stack on 922's branch, or be held until 922 merges; `Repo + branch target: … @ main` alone strands it.
- [ ] **#921 is used directly but not declared.** The design and criterion consume #921's artifacts: the "addressed" rule, `remark-responses.json`, the "held by a this-round §6 row" rule, and the `ignored: non-collaborator` marking. None of these exist on main: there are no matches for `remark-responses|non-collaborator` under `template/`. Only `Depends on: 922` is declared. If 922 does not itself declare 921 and land it first, legs (e) and (g) have nothing to read. Declare 921 explicitly, or state that it comes in through 922.
- [ ] **The cited "#922 stop line" is not #922's.** The scope says it replaces "#922's stop line with the `merge_wave` re-run in `flow.py` (`:3471-3477`)". On main, `template/src/pdca_harness/flow.py:3471-3477` is the existing generic merge-mode branch:
- [ ] **Leg (f) tests #922's behaviour, which is out of scope.** "With `remark_rounds = 2` and a NEW thread T3 on the round commit, a second round opens for T3 only". Opening a round and the "remark rounds exhausted" budget stop are round-opening and budget logic. The brief puts that outside scope ("Out of scope: … the push (#922)"). Either the budget and stop-line wording are #922's, and this leg only re-asserts them (they are already covered by "#922's tests stay green" in leg (h)), or this bundle is quietly adding or changing them. Pick one. As written, a failure in leg (f) cannot be assigned to either bundle.
- [ ] **Criterion (3) is unexplained and probably cannot be checked as written.** "`pdca status` lists P with its state as any bundle; the archive is `iteration-v1/`." Nothing in the design says why an `iteration-v1/` archive would appear. On main, `iteration-vN/` is created by iterate-to-Plan/Do archiving (`state.py:325`, `test_split.py:1785`), not by a merge or a remark round. "with its state as any bundle" names no expected state value. A reviewer cannot falsify this. Name the expected `pdca status` state for P (e.g. `MERGED`/`COMPLETE`) and the step that creates `iteration-v1/` and what it should contain, or drop the clause.
- [ ] **The reply text is undefined.** "use the exact reply text shown in SUMMARY.md". Which SUMMARY.md (the bundle's? #840's?), and which section? Criterion (1) only checks that the reply is "naming the round sha". The de-duplication rule in the design ("a reply naming the sha") and leg (b) both depend on matching that text. Without a fixed template, the de-dup match is not specified. Give the literal format, or the matching rule (e.g. "body contains the full 40-char sha").
- [ ] **The de-dup read cannot reuse the existing thread reader, and the brief does not say so.** `merge._THREADS_QUERY` (`merge.py:542-555`) asks only `comments(first: 1)`. `_review_threads` (`merge.py:582`) drops resolved threads and pages threads, not comments. The design's "page the thread's whole comment connection" therefore needs a new per-thread, comment-paged GraphQL query that handles the cursor and failures. That is real added surface. The brief's citations list `_remarks_block` (`:639`) but not `_review_threads` / `_THREADS_QUERY`, the peer that the cursor-loop and "None means unknown" pattern should copy (`merge.py:597-636`). Add that citation, so Do copies the existing never-endless paging rule (`cursor in followed → None`) instead of inventing one.
- [ ] **Scope check, otherwise sound.** The `merge.py` peer citations resolve on main:
- [ ] size backstop — this slice is behaving oversized: patch is 160 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Human sign-off: re-plan the resume design. Not for size: production code is ~92 KB of the 160 KB patch (under the 150 KB code-logic threshold), so keep it one slice unless the re-plan itself needs a split. Why: three of this round's four findings, and most of rounds 1-2's, come from one design gap. A merge-mode re-run keeps no record of what an earlier run left unfinished, so it rebuilds that from indirect clues (marker present, merge-remarks.json present, patch-hash guess, "is someone's prerequisite"). Each round added a rule for one case and the next review found the gap beside it. Another iterate-do on this brief would repeat that. The brief must now specify, as binding design: 1. Unfinished-wave record (fixes T5, flow.py:1639 `_picked_up`, merge.py:176). Before a non-final wave's merge starts, write which members still need merging, and read it back on re-run. A sibling the earlier run never reached (no marker, no remarks file, nothing depends on it) must be merged on the re-run, not skipped as finished while Q builds and the run exits 0. Replace `_picked_up`'s guesswork with this record. The gap was already in #839's resume model; say how this bundle closes it, or name the follow-up that does. 2. Record what the PR holds, at push time (fixes the two-no-change-rounds hold, merged.py:295 `round_patch_hash`). Write the hash of the patch the PR actually holds when anything is pushed (and carry it over unchanged on a no-change round), instead of guessing it from the last archive. After two no-change rounds the guess hashes round 1's empty patch and Q is held forever. 3. One merge path that can open a round (fixes the new-thread-on-retry gap, flow.py:1752 `_merge_prereqs` vs flow.py:3477 `merge_rounds`). The before-wave-0 prerequisite merge and the wave merge must share round-opening, not duplicate it. 4. Also fix, as an implementation bug (C5, merge.py:1176 `_merged_round`): after any merge that reports success, check that the merged head contains the round commit under every `merge_requires` value, not only "required". `gh pr merge` returns 0 on its already-merged path without applying `--match-head-commit`. Still open for the planner to settle with the human: should the re-run pick-up also apply with `remark_rounds = 0` (today a PR stuck on review comments re-merges before wave 0 and blocks every wave, docs/07-crosscutting.md:1133-1137), or only when rounds are on? Carry forward the settled points from iteration 2: comments stay `open` after a failed reply (round-level `pushed` map, no per-comment `pushed:<sha>`); the round's sign-off on the reply plan authorizes reply, resolve and merge in the same run, with no pause before the merge.
- By / date: Eduard Ralph / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 17 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
