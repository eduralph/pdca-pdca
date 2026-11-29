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

Review issue #923, which automates replies, thread resolution and verified merges for accepted remark rounds so dependent waves can continue.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The binding decisions define the sign-off boundary for host mutations, the evidence needed to release dependents, and the offline acceptance criterion. The latest carry-forward pins the round head under both merge modes. `brief.md:8`, `brief.md:169`, `brief.md:398` |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed and the current tests retained, the primary case reached publish and failed because it captured zero replies for T1. The frozen red leg reproduces the same assertion. `template/tests/test_merge_remark_round_resolve.py:660`, `gate-logs/C4-verify.log:4024` |
| C3 Change | PASS | The change stays within round completion and same-run wave continuation, with later pickup of unattempted siblings assigned to #879. The affected-path check found the expected prerequisite and ordering overlaps and no earlier implementation of thread replies or resolution. `brief.md:213`, `brief.md:296`, `brief.md:323` |
| C4 Verification (red→green) | PASS | The same 135 tests produced 89 assertion failures on the pre-fix tree and passed after restoration, including the case that proves the reply, the merge, and Q's continuation in one run. The frozen gate records the same transition. `template/tests/test_merge_remark_round_resolve.py:660`, `gate-logs/C4-verify.log:5243` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Prove that each addressed thread belongs to the authorized PR before mutating it — agreeing PR URLs still allowed P's round to reply to and resolve S's thread, then end P and release Q. `template/src/pdca_harness/merge.py:1035`, `template/src/pdca_harness/merge.py:1378` |
| T1 Structure | PASS | The wave boundary and pre-wave prerequisite walk use the same round driver, so they share the reply and merge-proof behavior while drawing from their respective pass allowances. `template/src/pdca_harness/flow.py:2067`, `template/src/pdca_harness/flow.py:3632`, `template/src/pdca_harness/flow.py:3837` |
| T2 Shape | PASS | Docs lint, the 70-page render and link audit, the six checker tests, and the base-version link and ADR scanners passed independently. Both frozen docs gates also show a clean render and audit. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | PASS | The independent driver suite ran 3,136 tests with two skips, and the local root run passed 47 tests with the update class skipped for absent release tags. The frozen root run passed all 52 and explicitly exercised release-update compatibility. `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:3952` |
| T4 Contribution | N/A | The contribution texts are drafted after Check. The gate deferred until publish, when it re-runs the substantive audit on those artifacts. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Require a complete, readable end entry before releasing dependents — inserting an `ended` entry without a date let Q build from `main` even though P's round merged into `release` and its commit was absent from `main`. `template/src/pdca_harness/remark_round.py:181`, `template/src/pdca_harness/merged.py:122` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the accepted reply plan and merge proof are fit for maintainer use — they authorize public replies and determine when downstream work can proceed. The offline fixture exercises both host merge policies, and a live queue trial is a rollout decision. `brief.md:17`, `brief.md:20`, `brief.md:163` |

### Evidence behind the implementation findings

- In the production-path fixture, I left both PR records pointing to P and changed only the addressed thread key in P's round from T1 to T4, a bot thread belonging to S. The retry posted and resolved T4, left T1 unresolved and S open, wrote P's end, built Q, and exited 0. Bind the thread to P using host evidence and cover this mismatch with a regression case. The production import and driver entry point are exercised in `template/tests/test_merge_remark_round_resolve.py:62` and `template/tests/test_merge_remark_round_resolve.py:497`. The frozen production-path scanner confirms the import in `gate-logs/C5-prod-path.log:10`.
- I ran the wrong-base case with a real local Git fixture. With no `ended` entry, retry held Q and exited 1. With only `round`, `head`, and `base` in `ended`, retry treated it as valid, built Q, and exited 0. Validate the persisted proof fields on read and extend the wrong-base test to cover an incomplete entry. `template/src/pdca_harness/merge.py:1595`, `template/tests/test_merge_remark_round_resolve.py:1386`

I checked GitHub's merged history on `main` for every changed path and matched changed paths on closed-unmerged PRs #637, #639, #648, and #649. I also confirmed the expected overlaps on open PRs #967, #975, #925, #938, and #910. The disposable checkout identified the folded base `3abc3af`, and the supplied patch passed its reverse-apply check after restoration.

### Rollout trial

In an authorized GitHub sandbox with a merge queue, use a real publisher and set `wave_mode = "merge"`, `remark_rounds = 1`, and `merge_wait_secs = 0`. List the sandbox review bot in `review_bots`. Prepare a prerequisite P with an addressed bot thread and a dependent Q. Run `pdca flow <P> <Q> --no-act` and accept P's round with its reply plan. Check the thread for one reply naming the round commit and a resolve. Use `gh pr view <PR> --json state,isDraft,headRefOid,baseRefName` and inspect `remark-round.json` to confirm that queueing keeps P ready and Q held. Re-run `pdca flow <Q> --no-act` while queued and again after the queue lands. Check for a single reply and merge request, then a dated `ended` entry for the target base and Q's continuation. Repeat the reply check on a fresh sandbox PR with an unsubmitted review by the authenticated `gh` account. `brief.md:17`, `brief.md:402`, `docs/07-crosscutting.md:1272`

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 923 (iteration 8)

I tried to break the fix and could not find an input that makes it merge, end a round or
post a reply wrongly. What I did find are four checks that no test pins. You could plant a
bug in any of them and all 57 new tests would still pass. One more item, for the live trial,
is something I could not check offline.

## Findings

- NEEDS-HUMAN [impl] — The exact-suffix rule for "our reply" has no test. In
  `template/src/pdca_harness/merge.py:1057` (`signed = body.endswith(suffix)`), I changed the
  check to `suffix in body`, so any mention of the suffix counts. The whole new file stayed
  green (57/57). Brief C asks for "that exact suffix, not any mention of the sha". The code
  gets this right, but nothing stops a later change from breaking it. Concrete case: the `gh`
  account is often the operator's own login. Say it writes in T1: "I checked
  `(addressed in <sha>)`, but line 14 is still wrong". Today that is correctly held as a
  person's comment. With the planted bug it would be taken as our reply: nothing posted, T1
  resolved, P merged over the human's open objection. Add a leg where the viewer's comment
  holds the suffix mid-body. It should assert no mutation, no merge and the person-hold line.

- NEEDS-HUMAN [impl] — Three smaller checks also survived a planted bug, each with 57/57
  green:
  (1) `merge.py:1176`: a `resolved:<other sha>` status treated as done. Brief C sends any
  unknown status to the default rule, and so does the code, but no test has this status.
  (2) `template/src/pdca_harness/remark_round.py:249`: the threads walked in reverse instead
  of thread-id order. Brief C requires that order, and it decides which thread a failed call
  leaves for the re-run.
  (3) `merge.py:1601`: always dropping `merge_requested` when the round ends. Brief D says
  that after a wait across runs the entry stays beside `ended`. The one test that checks this
  (`template/tests/test_merge_remark_round_resolve.py:1224`) only covers a PR that already
  reads MERGED when the re-run starts. That path never reaches line 1601. Nothing covers a
  re-run whose own wait sees the queue land.
  The cheapest of these to add is (3): a re-run with `merge_requested` set, the PR OPEN at
  first and MERGED after one `_sleep`. Assert both `ended` and `merge_requested`. These are
  small test gaps, not wrong behaviour.

- NEEDS-HUMAN [human] — For the decision-8 live trial (not checked here, so not a refutation):
  `merge.py:1000` asks GitHub for `viewer { login __typename }` before any reply. I think,
  but could not confirm offline, that GitHub refuses that query for a GitHub App
  installation token (such as Actions' `GITHUB_TOKEN`). If so, every published round would
  stop in the reply step with nothing posted, and its dependents would be held. The failure
  is safe (no wrong merge) but would make the feature unusable with that kind of token. Add
  one `gh auth` setup like that to the trial checklist, beside the pending-review case the
  iteration-7 sign-off already lists.

## What I tried and could not refute

- The red→green evidence holds up (`gate-logs/C4-verify.log`). With the production hunks
  reverted, all 57 tests in the new file fail. Each one fails on its own leg's assertions,
  not in the shared setup `_published()`
  (`template/tests/test_merge_remark_round_resolve.py:532-548`), which passes on the
  reverted code. 17 of the failures are at `_refused` (`:625`), 5 at `_ended` (`:639`), and
  the rest at the leg's own assertions. With the fix, I re-ran the file locally: 57 OK. The
  full suite (`gate-logs/T3-suite.log`) shows 3136 OK, with 2 skips.
- A first round opened before wave 0, which no leg covers (`template/src/pdca_harness/flow.py:1896-1916`,
  `_merge_rounds` before wave 0). Run 1 had `remark_rounds = 0`, so P was blocked and the run
  stopped. Run 2 set `remark_rounds = 1`. The step before wave 0 opened round 1, drove it,
  published it, replied on T1 and resolved it, and recorded T2 `declined`. It then merged P,
  wrote `ended`, built Q, and the run exited 0.
- The full success path under `merge_requires = "required"` (`merge.py:2024-2031`). The
  second `gh pr merge` was pinned to the round commit. The round ended, Q built, and the run
  exited 0.
- Planted bugs that the tests did catch: dropping the head check before the merge under
  `"all"` (`merge.py:2015`); dropping the last round commit when round 2 opens
  (`remark_round.py:749`); not adding round passes to the run's total
  (`flow.py:3838`); dropping the date check on a `merge_requested` entry
  (`remark_round.py:199`); and acting on a `replied:<other sha>` thread (`merge.py:1163`).
- The iteration-7 fixes, each checked against its code and test:
  - the two records must name the same PR (`merge.py:1110-1117`, tested at `:1873`);
  - a merged head that is not a commit sha never ends the round (`merge.py:1423-1424`,
    tested at `:1909`);
  - an incomplete `merge_requested` entry gets the "remove it if it is stale" hint
    (`remark_round.py:190-199`, tested at `:1699`);
  - the merge is pinned under `"required"` (`merge.py:2030`, tested at `:1833`, which
    asserts the pin);
  - a CLOSED PR after the merge request never ends the round (tested at `:1952` and
    `:1977`);
  - round passes count against the run's total (tested at `:2009`).
  Each one holds.
- Nothing in `check-gates.json` looks wrongly granted. The C5 gate's "imports the production
  package" is weak by itself. But the tests drive `flow.flow_ids` and `merge.merge_wave` on
  the real git fixture, so they do run the production code.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 923 (reply, resolve, merge for a remark round)

Lens: bugs the patch adds, plus reuse and simplification. Line numbers are on the patched
tree at `$PDCA_TARGET` (`template/src/pdca_harness/`).

**Result: no correctness bug found, and nothing needs a human.** The notes below are
optional cleanups. None of them blocks.

## What I checked and found sound

- An unreadable `remark-round.json` still fails closed in `_merge_one`. `remark_round.read`
  returns `{}` for a record that exists but can't be parsed, so `in_round` is True,
  `pushed_entry({})` is `(None, "")`, and the bundle is refused
  (`merge.py:1760-1766`). It is never treated as a close/no-fix (`merge.py:1769`).
- `merged.is_merged` returns False for a round that has not ended (`merged.py:75-77`). So
  the `is_merged` skip at `merge.py:1818` can't jump over the reply step or the end check
  for a PR that already reads MERGED.
- The reply step checks every thread before it posts anything. It judges the record
  (`_judge`), reads the viewer, then reads every acting thread and looks for a person's
  comment (`merge.py:1310-1340`). Only then does it make the first mutation. Each status is
  written before the next call. This follows the repo's rule to validate before the first
  write and to save each result before the next step.
- `waited` is set on both `merge_requires` paths before `_round_end` uses it
  (`merge.py:1911`, `:2061`). The `"required"` pin can't be empty: `_round_on_head` already
  refused an empty head or one that isn't a sha (`merge.py:1074-1083`).
- The new strict mode of `_review_threads` (`every=True`, `merge.py:690-694`) only changes
  behaviour when the flag is set. The default caller works as before.
- `_merge_rounds` can't loop forever. Each `"again"` needs `open_round` to open a new
  round, and the cap and the pass pool limit that. Its handling of `NOT_ENDED` and
  `REPLY_STOPPED` matches the return codes `merge_wave` passes through (`merge.py:211-216`).
- The tests cover the risky paths: the head pin under both `merge_requires` values
  (`tests/test_merge_remark_round_resolve.py:1270`, `:1840`), a queued merge, a failed
  `merge_requested` write, a squash merge proven through `refs/pull/<n>/head`, a person's
  comment, our suffix posted by someone else, and a thread list that can't be read in full.
  The gate logs show the suites green (`gate-logs/T3-suite.log`: 3136 tests OK) and the fix
  red before, green after (`gate-logs/C4-verify.log`).

## Optional cleanups (advisory, not routed)

- `merge.py:1074` (`_round_on_head`) and `merge.py:1412` (`_merged_holds`) repeat the same
  steps: check the head is a sha, return early on equal shas, find the checkout from
  `publish.json`'s `repo`, then call `_contains`. They differ only in how they fetch:
  `_fetch`/`_have` in one, `refs/pull/<n>/head` in the other. One shared helper that takes
  the fetch step as an argument would remove about 15 duplicated lines and keep the two
  error messages in step.
- `merge.py:1253` and `merge.py:1636`: `_round_replies` and `_round_plan` both run
  `_round_commit`, parse the host with `urlsplit`, and call
  `reply_threads` + `_judge` in the same order. `_round_plan`'s docstring says this is on
  purpose, so the dry run never plans what the live step would refuse. A small shared
  "preflight" function would keep that promise by design instead of by copying.
- `merge.py:1811-1816`: when the record has `merge_requested`, the dry run returns 0
  (`"wait"`). In a dry run `merge_wave` then goes on to the next members, while a live run
  stops on them with `NOT_ENDED` if the PR still reads OPEN. That's the hopeful reading a
  dry run normally takes, and the `"wait"` line says so. Worth one sentence in the
  docstring so nobody reads the later dry-run merge lines as a promise.
- `merge.py:1412-1456` (`_merged_holds`) reads `publish.json` again with
  `publish._publish_record(d)`, although `_round_end` reads the same record at `:1572`. That
  is one extra small file read per round end, so the cost is negligible. Passing the record
  in would make it clear both checks look at the same record.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Prove that each addressed thread belongs to the authorized PR before mutating it — agreeing PR URLs still allowed P's round to reply to and resolve S's thread, then end P and release Q. `template/src/pdca_harness/merge.py:1035`, `template/src/pdca_harness/merge.py:1378`
- [ ] T5 Judgment — Require a complete, readable end entry before releasing dependents — inserting an `ended` entry without a date let Q build from `main` even though P's round merged into `release` and its commit was absent from `main`. `template/src/pdca_harness/remark_round.py:181`, `template/src/pdca_harness/merged.py:122`
- [ ] Validation — fitness-to-purpose — Decide whether the accepted reply plan and merge proof are fit for maintainer use — they authorize public replies and determine when downstream work can proceed. The offline fixture exercises both host merge policies, and a live queue trial is a rollout decision. `brief.md:17`, `brief.md:20`, `brief.md:163`
- [ ] The exact-suffix rule for "our reply" has no test. In `template/src/pdca_harness/merge.py:1057` (`signed = body.endswith(suffix)`), I changed the check to `suffix in body`, so any mention of the suffix counts. The whole new file stayed green (57/57). Brief C asks for "that exact suffix, not any mention of the sha". The code gets this right, but nothing stops a later change from breaking it. Concrete case: the `gh` account is often the operator's own login. Say it writes in T1: "I checked `(addressed in <sha>)`, but line 14 is still wrong". Today that is correctly held as a person's comment. With the planted bug it would be taken as our reply: nothing posted, T1 resolved, P merged over the human's open objection. Add a leg where the viewer's comment holds the suffix mid-body. It should assert no mutation, no merge and the person-hold line.
- [ ] Three smaller checks also survived a planted bug, each with 57/57 green: (1) `merge.py:1176`: a `resolved:<other sha>` status treated as done. Brief C sends any unknown status to the default rule, and so does the code, but no test has this status. (2) `template/src/pdca_harness/remark_round.py:249`: the threads walked in reverse instead of thread-id order. Brief C requires that order, and it decides which thread a failed call leaves for the re-run. (3) `merge.py:1601`: always dropping `merge_requested` when the round ends. Brief D says that after a wait across runs the entry stays beside `ended`. The one test that checks this (`template/tests/test_merge_remark_round_resolve.py:1224`) only covers a PR that already reads MERGED when the re-run starts. That path never reaches line 1601. Nothing covers a re-run whose own wait sees the queue land. The cheapest of these to add is (3): a re-run with `merge_requested` set, the PR OPEN at first and MERGED after one `_sleep`. Assert both `ended` and `merge_requested`. These are small test gaps, not wrong behaviour.
- [ ] For the decision-8 live trial (not checked here, so not a refutation): `merge.py:1000` asks GitHub for `viewer { login __typename }` before any reply. I think, but could not confirm offline, that GitHub refuses that query for a GitHub App installation token (such as Actions' `GITHUB_TOKEN`). If so, every published round would stop in the reply step with nothing posted, and its dependents would be held. The failure is safe (no wrong merge) but would make the feature unusable with that kind of token. Add one `gh auth` setup like that to the trial checklist, beside the pending-review case the iteration-7 sign-off already lists.
- [x] **A round driven but not accepted, inside F's loop: unsaid, and the code's own default is "success", not the brief's fail-closed rule.** F says the shared function "drives the round (`_drive_wave`); publishes it; merges again (A–D)". The Cases' "Round publish" row only covers a round that reached COMPLETE: "not done → refused as today; commit sha → A–D; no-change → …". The brief does not say what happens when the round's `_drive_wave` leaves P DISCONTINUED, waiting on sign-off, or short of its pass cap (pre-wave pool or `budget - spent` used up). The code treats these states differently: `remark_round.line` has a DISCONTINUED branch ("the PR is still open and is the human's to close", `remark_round.py:219-221`) and an "is {st}" branch (`:222-223`). `merge._merge_one` returns **0** for any non-COMPLETE bundle *before* the live-round check (`merge.py:869-870`), and `merge_wave` reads 0 as merged (`merge.py:177-183`). Today the flow never calls the merge again after a round (`flow.py:3601`, `:3616-3620`). F does call it again, so "merges again" on a round left DISCONTINUED reads as a merge. F then "goes on with the members the stop left unattempted", and the wave boundary does not print `STOPPING`. The brief should name the cell: a round not COMPLETE after its drive → no merge call, hold, a line from `remark_round.line`, non-zero, at both the wave boundary and the pre-wave step.
- [x] **The run's `"round"` hold and the exit code when a round ends in this run.** Criterion (2) needs the run to exit 0. D's reader list covers the wave loop's round hold at `flow.py:3517` ("an ended round is added to `published` with no hold"). It does not cover the other two places that set the hold: the wave merge branch adds P to `held_round` *before* driving the round (`flow.py:3595`), and the end of the run turns every name in `held_round` into a `"round"` hold for the caller's exit code (`flow.py:3713`). The brief does not say which outcomes leave a bundle in `held_round` and which take it out. The outcomes are: ended in this run; queued (`merge_requested`); MERGED without proof; reply step refused; round not accepted. Without that, either criterion (2) fails, or Do decides for itself which round outcomes count as holds.
- [x] **A live, not-ended round bundle that the pre-wave walk does not take: the hold line is unsaid, and after this change it would mislead.** Under A and E, `takes` (`flow.py:1765-1776`) takes a round bundle only when it is COMPLETE and marked per E, its PR is on record for the dependent's repo, `_own_target(p) == target`, and the PR reads OPEN (or MERGED with the round not ended). Every other state is left out, and the brief does not say what the dependent's hold line is for any of them:
- [x] **`merge_requested`: a failed write, an unreadable entry, and a present entry whose threads are not all done.** D (Queued) says "Before returning, write a `merge_requested` entry". The brief does not say what happens when that write fails. D (Re-run while still queued) applies only when the entry is present, the PR reads OPEN and every addressed thread is `resolved:<sha>` or `resolved-elsewhere`. Every other combination goes down the normal path. That path ends in `_undo_ready` on a non-green rollup (`merge.py:1080`) or on a failed merge (`merge.py:1122`), and D itself says that pulls a queued PR out of the queue. The unsaid cells are:
- [x] **B's "MERGED → … goes on to D" does not say which `_merge_one` steps are skipped.** A orders the reply step before the expected-checks refusal (`merge.py:951`), the target-base read (`:963`) and the ready-mark (`:988`). D says it starts "After every `gh pr merge` that exits 0". B's MERGED cell, and A's "takes a round bundle … whose PR reads MERGED, so that D can run for it", make no merge call. So the brief does not say whether `expected_checks_error`, `_target_base` and `gh pr ready` still run on a MERGED PR before D. Nor does it say what an `expected_checks_error` does to an otherwise-provable MERGED round (refuse, which leaves the round live, or prove and end it). One sentence would settle it: MERGED at B → D's read and proof only, with no later `_merge_one` step.
- [x] **The main criterion relies on a host behaviour the brief never states, and leg (f) seems to contradict it.** A round opens only after `gh pr merge` fails and the host reports `BLOCKED` with unresolved threads. `_remarks_block` (`merge.py:765-784`) returns "" for anything else, and `flow.py:3569-3587` calls `open_round` only on that stop. So in the Batch, P's first merge was blocked by unresolved T1 + T2. The brief then has T2 recorded `declined` and never resolved: "Threads whose verdict is `held` or `declined` get neither call" (C). Yet criterion (2) expects the second `gh pr merge` for P to succeed with T2 still unresolved on the host. Leg (f), "after round 1 the stub still reports T2 open → no second round … 'remark rounds exhausted'", is the same host state, but there the merge is blocked. F's last bullet says the same: "only `declined` threads still open … the run stops as #838 leaves it". The only difference between (2) and (f) is what the stub returns from the merge. Consider a host whose blocking rule is conversation resolution, which is what the round's own trigger implies. There, any declined thread makes (f) the real outcome, and on such a host criterion (2) would never happen. `open_round` returns `_exhausted` at `used >= cap` (`remark_round.py:539-541`) before it ever checks for new threads. Decision 8 makes this offline fixture *the* success criterion, so the brief should say which host condition the stub models when it lets P merge with T2 open (and why the first merge was blocked but the second is not). Otherwise it should accept that P is blocked again while T2 is unresolved, and change (2) or the declined-thread design to match.
- [x] **"`gh pr merge` is called once for P" is false for the run the criterion describes.** Criterion (2) says "`gh pr merge` is called once for P, with `--match-head-commit` set to a head that contains the round commit". The Batch runs `flow.flow_ids([P, S, Q])` from the start, and "P is blocked by bot threads T1 and T2". The only way that block arises in the run is a first `gh pr merge` that fails (`merge.py:1103-1115`) before the round opens (`flow.py:3569-3579`). So the stub will record at least two `gh pr merge` calls for P. As written the assertion is either red after the fix or quietly rewritten by Do. Scope it to "once after the round's publish", or seed P as already blocked (a `merge-remarks.json` from an earlier run) so the run has only one merge.
- [x] **D's "each reader of `live()` on `3abc3af`" list leaves out two readers.** Grep shows `remark_round.live(` also at `gates.py:389` (the C4 worktree-mismatch row) and `gates.py:583` (PDCA_BASE set to the round's PR head plus `head_check`). Neither appears under "Treat an ended round as over" or "Keep today's live-round behaviour". The catch-all only covers "any reader added later", and these are not later. Keeping live behaviour there is probably right, because `patch.diff` is still only the delta. But the brief claims the list is complete, and Do will be judged against it. Name both readers in the "keep" list, so a reviewer does not flag them as unclassified, and so Do does not route them through `ended()`.
- [ ] size backstop — this slice is behaving oversized: patch is 274 KB (threshold 125 KB); 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human sign-off (issue_923, attempt 8): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~146 KB of the 274 KB patch (tests ~122 KB, docs ~12 KB), so keep the fixes tight. The design held; the findings are local fail-open bugs and missing tests, not brief gaps. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work. Fix in production code: 1. Bind each addressed thread to the authorized PR before any mutation (reviewer C5, merge.py:1035, :1378). With both PR records naming P, a round whose addressed thread key pointed at T4 (a bot thread on sibling S) replied to and resolved T4, left T1 open, wrote P's `ended` and built Q with exit 0. Use host evidence (the thread's PR from the host read) to prove the thread belongs to P's PR; otherwise refuse: nothing posted, no merge, round not ended, Q held, non-zero, a line naming the thread and both PRs. Add a regression test. 2. Validate a persisted `ended` entry on read (reviewer T5, remark_round.py:181, merged.py:122, merge.py:1595). An `ended` holding only `round`, `head` and `base` (no date) was taken as valid, and Q built from `main` while P's round had merged into `release`. Treat any entry that is not complete and readable as not ended: dependents held, non-zero. Extend the wrong-base test (test_merge_remark_round_resolve.py:1386) with the incomplete-entry case. Add tests for checks no test pins today (adversary; each planted bug left 57/57 green): 3. Exact-suffix rule for "our reply" (merge.py:1057, `body.endswith(suffix)`): a leg where the viewer's comment holds ` (addressed in <sha>)` mid-body → person's comment: no mutation, no merge, the person-hold line. 4. `merge_requested` kept beside `ended` after a wait across runs (merge.py:1601): a re-run with `merge_requested` set, PR OPEN at first and MERGED after one `_sleep` → assert both `ended` and `merge_requested`. 5. If cheap: a `resolved:<other sha>` status goes to the default rule (merge.py:1176); threads are walked in thread-id order (remark_round.py:249). Optional cleanups (code review, not required): share the fetch-then-contains proof between `_round_on_head` and `_merged_holds`; one shared preflight for `_round_replies` / `_round_plan`; pass the publish record into `_merged_holds`. Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8). Add to its checklist: a reply while the `gh` account has a pending review, and a run with a GitHub App installation token (does `viewer { login __typename }` work?).
- By / date: Eduard Ralph / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
