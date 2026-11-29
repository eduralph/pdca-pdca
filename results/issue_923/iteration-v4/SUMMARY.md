# Result — issue 923 / merge-mode-remark-round-reply-resolve-merge

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On `StackFoldGit` (`template/tests/test_integrate_stack_bases.py:126`) with `gh` stubbed, leaves stubbed except the publisher (which is not in stub mode), `wave_mode = "merge"`, `merge_requires = "all"`, `review_bots` listing the stub bot, and `remark_rounds = 1`. The stub records PR state and head, rollup, threads, the per-thread comment reads, both GraphQL mutations and `gh pr merge`, and can queue a merge or take the already-merged path. It answers `viewer { login }` with the login our replies are posted as, and the fixture's remote (`origin.git`) carries `refs/pull/<n>/head` for P's PR, pushed from the `human` clone. The test records P's `pr_url` as `https://example.test/pull/<n>`, not the fixture helper's `/pr/<iid>` form (`test_integrate_stack_bases.py:175`), so D can read `<n>`. The batch: P and S in wave 0, Q (`Depends on: P`) in wave 1. P is blocked by bot threads T1 (`a.py:12`) and T2 (`b.py:3`). `remark-responses.json` marks T1 addressed and T2 not, and the round's delta touches `a.py`. Run as `flow.flow_ids([P, S, Q])`, through the round's accept:
  (1) one reply for T1 whose body ends with ` (addressed in <full round sha>)`, and one resolve for T1; none for T2. `remark-round.json` reads T1 `resolved:<sha>`, T2 `declined`, and an `ended` entry;
  (2) `gh pr merge` is called once for P with `--match-head-commit` set to a head that contains the round commit; S merges; Q builds; all in the same run, which exits 0;
  (3) after the run, `pdca status` shows P as COMPLETE, and `iteration-v1/` holds the first accepted `patch.diff` and SUMMARY.md (the archive #921's reopen made).
  Legs:
  (a) a failing resolve for T1 → no `gh pr merge` this run, non-zero exit, T1 reads `replied:<sha>`, S is not attempted. Re-running `flow.flow_ids([P, S, Q])` posts no second reply, resolves T1, merges P, **merges S** (its pending mark, though no run attempted it), builds Q, and exits 0;
  (b) the reply exists on the host but T1's record still says `open` → no second reply, and the record is fixed. The record says `replied:<sha>` but the host shows no such comment → the reply is posted once more;
  (c) a paging error while checking for an existing reply → refusal, nothing posted;
  (d) the PR head does not contain the round commit → refusal before any mutation;
  (e) a thread held by a this-round §6 row and marked `addressed: true` → no reply, no resolve, `declined`;
  (f) after round 1 the stub still reports T2 open → no second round, and the stop line contains "remark rounds exhausted" naming the PR and T2. With `remark_rounds = 2` and a NEW bot thread T3 on the round commit, a second round opens for T3 only, in the same run;
  (g) a person's comment inside T1 → no call on T1, P not merged, a stop line naming the PR, T1 and the login;
  (h) a reply answered with GraphQL `errors` and exit 0 → no resolve, non-zero exit, T1 stays `open`;
  (i) T1 already resolved on the host → no call, `resolved-elsewhere`;
  (j) the PR CLOSED → refusal, nothing posted. The PR MERGED with the round commit → nothing posted, the round ends, the wave goes on;
  (k) the record write failing after the reply → stop, and the re-run posts no second reply;
  (l) **queued merge:** `gh pr merge` exits 0 and the PR stays OPEN past `merge_wait_secs` → no `ended`, a `merge_requested` entry, Q not built, P stays ready, non-zero exit. A re-run while the PR is still queued → no second `gh pr merge`, no `gh pr ready --undo`, P stays ready, non-zero. After the stub lands it, the next re-run ends the round and builds Q;
  (m) **already-merged path:** `gh pr merge` exits 0 while the host reports P MERGED at a head without the round commit, under `merge_requires = "all"` and again under `"required"` → no `ended`, Q not built, non-zero, and a line names both shas;
  (n) **two no-change rounds:** with `remark_rounds = 2`, round 1 and round 2 both accepted with an empty delta, then the merge queues and lands → the re-run takes P (marked per E), ends the round and builds Q. No code path reads an `iteration-v*/patch.diff`;
  (o) **retry with a new thread:** after leg (a)'s failed resolve, the stub adds bot thread T3 on the round commit and `remark_rounds = 2` → the re-run's pre-wave merge opens round 2 for T3 (not a refusal), drives it, and merges P after it;
  (p) **sibling with its own remarks, same run:** S also blocked by a bot thread, `remark_rounds = 1`, budget enough → after P merges, S opens its own round in the same run, and both merge before Q builds;
  (q) **rounds off (`remark_rounds = 0`):** P merges and S's merge is refused on a human's thread → S's PR returns to draft, Q (no edge to S) builds, the run exits non-zero naming S. Re-running after the thread is resolved merges S and exits 0. With an `S` ↔ `Q` `Conflicts with` edge instead, Q is held, not built;
  (r) **every id finished:** batch `[P, S]` both COMPLETE with S carrying the pending mark → `flow.flow_ids([P, S])` merges S;
  (s) a dry run (stub publisher) prints the reply/resolve plan and sends no mutation and no `gh` call; a dry run of a bundle with no round prints exactly today's plan;
  (u) **records disagree:** `pushed[<round>]` names the round commit but `publish.json`'s `round_commits` is empty or ends in an older sha → refusal, nothing posted, a line naming both;
  (v) **suffix by someone else:** a comment ending in ` (addressed in <sha>)` whose author is not the `gh` viewer → treated as a person's comment, as in leg (g);
  (w) **merged head off every branch:** P merged by squash and its head branch deleted, with `refs/pull/<n>/head` on the fixture remote → the round ends. The same with that ref absent → no `ended`, non-zero, a line naming the missing object;
  (x) **after the end:** for P with an `ended` round, `publish.publish` pushes nothing and returns 0, `pdca revert` is refused, and `pdca cleanup`'s row is "no action";
  (y) **pick-up claims:** S's pending pick-up while another run holds S's claim → S is not merged, Q (`Conflicts with: S` in this variant) is held, and the line names the other run. With S's PR CLOSED instead → not taken, its mark stays, and the line names both ways out;
  (t) `test_merge.py`, `test_merge_review_remarks.py`, `test_merge_resume_stranded_prereq.py`, `test_merge_remark_round_open.py`, `test_merge_remark_round_publish.py`, and the flow and publish suites stay green.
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

Review #923, which completes published review-bot remark rounds and resumes unfinished merge-mode wave members from their recorded state.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives falsifiable criteria for host-confirmed round completion, retry without duplicate replies, and pending-wave recovery with rounds enabled or disabled. The production-path scenarios exercise those decisions in `template/tests/test_merge_remark_round_resolve.py:539`, `:584`, `:760` and `:871`. |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, the criterion recorded zero replies and the new file produced 28 assertion failures across 25 tests. With a valid pending mark seeded on the pre-fix base, both retry batches still skipped S and returned 0. `template/tests/test_merge_remark_round_resolve.py:548`, `:882` and `:915`. |
| C3 Change | NEEDS-HUMAN | Set the integration order with the open #864 changes so the combined wave path refuses to merge a stale PR when the current publish pushed nothing. `template/src/pdca_harness/flow.py:3870`. [#910](https://github.com/eduralph/pdca-harness/pull/910) [#979](https://github.com/eduralph/pdca-harness/pull/979) |
| C4 Verification (red→green) | PASS | The stashed tree reproduced the missing reply, and after restoring and matching the patch all 103 remark-round tests passed. The frozen gate also shows its new test file go from 28 assertion failures to 25 passing tests. `gate-logs/C4-verify.log:1032`, `:1035` and `:2618`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require proof that the round landed on its intended base before releasing dependents. A host reporting MERGED on another branch ended the round, built Q and returned 0 while main lacked the round commit. `template/src/pdca_harness/merge.py:1434` and `template/src/pdca_harness/merged.py:139`. |
| T1 Structure | PASS | All eight changed Python files compiled and the disposable Git tree reverse-checked against the supplied patch. The new test remained discoverable through the normal suite. `template/tests/test_merge_remark_round_resolve.py:49`. |
| T2 Shape | PASS | The local documentation lint and 70-page link audit passed, as did six checker tests and both base-sourced checkers. The frozen host parity run confirms the lint and site render. `gate-logs/T2-docs.log:10` and `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The independent driver suite ran 3,104 tests with two skips and the Copier-backed root suite ran 47. The disposable snapshot lacks release tags, so the five prior-release update cases are verified by the frozen 52-test root run. `gate-logs/T3-suite.log:67` and `:83`. |
| T4 Contribution | N/A | The contribution draft is absent by design during Check. The substantive audit reruns at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve work outside a busy pending bundle's dependents and conflict partners. With S claimed elsewhere, the CLI returned 1 before attempting P, while leg y enters below that CLI claim. `template/src/pdca_harness/cli.py:610` and `template/tests/test_merge_remark_round_resolve.py:1019`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that signing off on the reply plan should authorize automatic replies, resolution and merge, and whether the intended GitHub account, permissions and queue need a live trial before rollout. The accept flow exercised a local Git remote with simulated GitHub writes and queue transitions. `template/src/pdca_harness/remark_round.py:1129` and `template/tests/test_merge_remark_round_resolve.py:399`. |

## Additional observations for the builder

- A write failure on S's pending mark was reported, but P's merge check still ran and stopped the wave. Once P's check became green, the re-run built Q and returned 0 with zero merge attempts for S. The failed write can strand an untouched sibling with no state from which to resume. `template/src/pdca_harness/merge.py:208` and `:252`.
- With both P and S already COMPLETE and pending, and S declaring P as its prerequisite, reissuing `[S, P]` held S, then merged P and exited 3 without attempting S. Pending-only pickups follow argument order, so this case requires an extra run. `template/src/pdca_harness/flow.py:1440` and `:2037`.
- With the exact reply suffix authored by a different listed bot, the patch issued two mutations and merged P. Design C says the suffix from any author other than the authenticated viewer must hold the PR. Leg v tests a human account only, so it misses the bot exemption taking precedence. `template/src/pdca_harness/merge.py:1069` and `template/tests/test_merge_remark_round_resolve.py:954`.

## Evidence and limits

- The production-path scanner found the new test's `pdca_harness` imports, and the independent runs exercised the actual flow against local Git repositories. The patch scan found no newly introduced optional-capability probe or guard on a path requiring that capability. `gate-logs/C5-prod-path.log:10`.
- The supplied target is the disposable snapshot of the specified wave base `3abc3af`. I restored the patch after stashing and checked it against the supplied diff. The test and docs gates used the target's entry points because the round's wrappers are scoped to the gate instance.
- I matched changed file paths against 20 open and 342 closed or merged upstream PRs, including 159 merged and eight closed-unmerged PRs that touch at least one affected file. The closest merged precedents cover review-block reporting and marked-prerequisite pickup. The closed-unmerged candidates cover earlier base-update and stack work. The open #921 and #922 changes are the prerequisites already in the supplied wave base. [#849](https://github.com/eduralph/pdca-harness/pull/849) [#859](https://github.com/eduralph/pdca-harness/pull/859) [#637](https://github.com/eduralph/pdca-harness/pull/637) [#648](https://github.com/eduralph/pdca-harness/pull/648) [#967](https://github.com/eduralph/pdca-harness/pull/967) [#975](https://github.com/eduralph/pdca-harness/pull/975)
- The brief specifies an offline acceptance fixture. A read-only GitHub check confirmed that the merged PR's reported head matched its retained pull ref after the head branch was gone. The authenticated mutations and queue transitions still rest on the offline fixture. If a live trial is required, use an authorized disposable merge-queue repository with an eligible bot thread and a dependent bundle. Run `pdca flow <round-id> <dependent-id> --no-act`, accept the addressed reply plan, and repeat the command while the PR is queued and after it lands. Check for one reply and resolve, zero second merge requests while queued, and an `ended` record and dependent build only after the PR reports a merge into the expected base. [Merged PR used for the read-only check](https://github.com/eduralph/pdca-harness/pull/859)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #923 (remark round reply, resolve, merge, resume)

What I re-checked and could not break: the green leg (I re-ran `tests.test_merge_remark_round_resolve` on the patched target: 25/25 OK). All 25 tests in the new file fail in the C4 red leg (`gate-logs/C4-verify.log:2036-2558`). The tests import and drive the real `flow` / `merge` / `publish` modules, not a copy (C5). The offline suite is green (3104 tests, `gate-logs/T3-suite.log:3070-3072`). The two GraphQL mutations and the thread query match GitHub's schema. The queued path never runs `_undo_ready` (`template/src/pdca_harness/merge.py:1645-1651`). A disagreement between `pushed` and `round_commits` is refused before any post (`merge.py` `_round_commit`). A dry run sends nothing. The merged-head proof through `refs/pull/<n>/head` fails closed when the ref is missing.

Where it breaks, or where the evidence is weaker than the gate row says:

- NEEDS-HUMAN [impl] — **The resume legs never reach the pick-up in the red run.** `check-gates.json` C4 says "red without the fix, green with it". That is true, but legs (q), (r) and (y) go red at their *first-run* check that S carries `merge_pending` (`template/tests/test_merge_remark_round_resolve.py:879`, `:913`, `:1014`; `gate-logs/C4-verify.log` shows `AssertionError: None is not True` at exactly those lines). Leg (a) goes red even earlier, at `:591` (T1 still `open`). The brief's Falsifiability calls a red from a missing mark "a fixture gap" and asks for red *at the skip* (`flow.py` terminal skip, empty-drive-set return). The red never gets that far, so nothing shows that the re-run halves (the pick-up in `_merge_prereqs`, `flow.py:1972-2110`, and the `picks_up` branch, `flow.py:4315-4319`) would fail without the fix. Fix: add a variant that writes `merge_pending: true` into S's `publish.json` by hand and then runs the re-run. On `3abc3af` that would fail on "no `gh pr merge` for S", which is the stated reason.

- NEEDS-HUMAN [impl] — **A pick-up in an all-finished run can never open a remark round.** The pre-wave pool is `left=_pass_pool(allowance, wave_list)` (`flow.py:3658-3659`), and `_pass_pool` is `allowance * len(wave_list)` (`flow.py:3168`). In a run whose ids are all finished, `wave_list` is empty, so the pool is 0 and `open_round` refuses with "pass budget spent" (`remark_round.py:671-673`). I confirmed it with a probe on the fixture. Batch `[P, S]` both COMPLETE, S pending, `remark_rounds = 1`, a new bot thread T4 on S. The re-run printed `remark round not opened for https://example.test/pull/55: pass budget spent — no pass of this run's pool is left to drive the round in` with no pass spent, held S `pending`, and exited 3. Re-running the same batch hits the same wall every time, and the hold line says "resolve that, then re-run", which cannot help. G says a new thread "with budget left opens a new round" and leg (r) is exactly this batch shape, so this is a missed case. Give the pre-wave step at least one wave allowance when it has pick-ups, or say in the line that the batch needs a bundle to drive.

- NEEDS-HUMAN [impl] — **A batch with a split-parent seed skips the pick-up.** When `flow_ids` has a terminal split parent, it goes into `_drive_and_act` with `adopt_seeds`. If the seed offers no child to adopt, `_drive_and_act` returns `{}` at `flow.py:3603-3609`, before `_merge_prereqs` runs at `flow.py:3660`. The new `picks_up` guard (`flow.py:4315`) only covers `not seeds`. Failing case: batch `[Parent (COMPLETE, split, children already driven), S (COMPLETE, merge_pending)]`. S is never picked up, no line names it, and the run exits 0. F says the pick-up "runs even when every named id is finished".

- NEEDS-HUMAN [impl] — **"Our reply" is matched on the raw login, after the bot filter.** In `_thread_state` (`merge.py:1069-1071`), a comment is tested with `remark_round._is_bot` first and skipped if it matches. Only after that is it checked as ours, with a raw `login == viewer`. The same module matches bot logins through `_bare` (case and a trailing `[bot]` dropped, `remark_round.py:318-338`), because GitHub reports bot logins in more than one form. Two concrete ways this breaks: (1) when `gh` runs on an app or Actions token, GitHub may report the viewer as `name[bot]` and the comment author as `name`. Our own reply then reads as a person's comment, so after a failed resolve (the leg (a) shape) every re-run stops on T1 and never finishes. (2) When the viewer's login is a listed review bot, our reply is skipped as a bot, the host check returns "absent", and a `replied:<sha>` thread gets a second reply on every re-run. I can't confirm GitHub's exact login forms offline, and the stub only uses a `User` viewer (`test_merge_remark_round_resolve.py:299`, `:314`), so treat (1) as likely, not proven. Fix: test "ours" before `_is_bot`, and compare `_bare(login) == _bare(viewer)` (plus the author kind).

- NEEDS-HUMAN [human] — **Leg (q) as written does not match the code or the test.** The brief's leg (q) says that in one run "P merges and S's merge is refused … Q (no edge to S) builds, the run exits non-zero naming S." But G keeps "`wave {k} did not merge; STOPPING`" for every refusal that opens no round, and the code does that (`flow.py:3875-3876`). So in the first run Q is not built. The test adds a middle run (`test_merge_remark_round_resolve.py:876-888`) and checks that Q builds only there, through the pick-up. The reviewer may have read "leg (q) passes" as the brief's behavior. A human should say which one is wanted for a sibling refused at the wave boundary with no edge to Q: stop all later waves (as now), or hold only S's dependents and partners in the same run.

- Minor, audit accuracy only (not routed): if a resolve succeeds and the `resolved:<sha>` write then fails, the re-run sees the thread resolved on the host before it looks for our reply (`merge.py` `_thread_state`, "resolved" is returned first) and records it `resolved-elsewhere` (`merge.py:1278-1284`). The record then says someone else resolved a thread the harness resolved itself. This is within the letter of brief C, but it works against the goal that "the bundle alone answers what changed on this PR after Check". Recording `resolved:<sha>` when the thread was `replied:<sha>` and our reply is on the host would keep the audit trail right.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_923 (merge-mode remark round: reply, resolve, merge)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency. Grounded on
the patched tree at `$PDCA_TARGET`. Every gate passed (C4 red→green, T3 suite green); these
are advisory only.

The reply step (`merge._round_replies` / `_thread_state`), the end-of-round proof
(`_round_end` / `_merged_holds`), the per-round patch hash (`publish._publish_round`,
`merged.marked_for_merge`) and the reader split on `remark_round.ended` match brief §A–E. I
found no record written before its mutation, no mutation before the person-comment or
unreadable-page stop, and no path that ends a round on `gh pr merge`'s exit code alone. The
findings below are edge cases and small cleanups.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:3659`: the pre-wave step's
  `_RoundRun.left` is `_pass_pool(allowance, wave_list)`, the same pool the waves use, and
  `spent += prewave.spent` charges it to them. This has two effects. (1) In a run where every
  named id is finished (leg r's shape), `wave_list` is empty, so the pool is 0: a pending
  pick-up blocked by a new bot thread can never open a round there. It gets `open_round`'s
  no-pass refusal instead, even with `remark_rounds` budget left. (2) When there are waves, a
  pre-wave round that spends a full `allowance` makes wave 0 hit `spent >= budget`
  (`flow.py:3716`) and be abandoned, so a retry round for P can starve the Q it was merged
  for. Brief G says "`passes_left` is what is left of the run's pool", so this follows the
  letter of the design. Someone should still decide whether a pre-wave round gets its own
  allowance.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/merge.py:1839` → `:1394-1401`: after a
  `gh pr merge` that exits 0, `_round_end` gets `cfg.merge_wait_secs - waited`. Under
  `merge_requires = "all"` the rollup wait can use up the whole budget, which leaves 0. The
  loop then reads the PR exactly once, right after the merge call. If the host has not yet
  shown MERGED at that moment (a delay between the merge and the read), the run records
  `merge_requested`, prints the "queued" line, exits non-zero and holds dependents until a
  re-run. That is safe (it fails closed), but it is a false stop on an ordinary direct merge.
  Give the post-merge check at least one `poll_interval` re-read whatever budget is left.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:4315-4318`: `picks_up` checks
  `merge_pending` on every id in `skipped`, DISCONTINUED ones included. An all-finished batch
  whose only pending id is DISCONTINUED therefore still enters `_drive_and_act`: the pre-wave
  claims plus a `gh pr view` per finished id, all for nothing, since brief F says a
  DISCONTINUED id is never picked up. The exit code is not changed. Filter on
  `state.COMPLETE`, as `_finished_named` does.
- `template/src/pdca_harness/flow.py:4305-4312, 4330`: `round_holds()` runs after
  `_drive_and_act` and sets `holds[iid] = "round"` for a terminal id whose round has not
  ended. That overwrites the `"pending"` hold `_drive_and_act` set (`flow.py:3980`) for the
  same id when its pick-up failed. Both give exit 3, so only the label is wrong. A
  `setdefault` would keep the more specific "pending".
- NEEDS-HUMAN [human] — `template/src/pdca_harness/flow.py:1984-1991`: the pick-up claims
  every finished named id before it reads `publish.json`, as brief F asks. So a finished id
  with **no** pending mark, held by another live run, now goes into `pending` /
  `unjudged`. The run then ends held on it (exit 3), with a line saying it "may carry a
  pending merge". Before this change such a re-run exited 0. This follows the design, but it
  changes the exit code for ordinary concurrent re-runs, which the human should confirm.
- `template/src/pdca_harness/merge.py:175` (`PENDING` comment) / `:1612-1614`: a bundle with
  no round keeps `merge_pending` after its `gh pr merge` exits 0, and the mark is cleared only
  when a later read sees the PR merged. This is documented and fails closed. The side effect:
  the next re-run of an all-finished batch always enters `_drive_and_act` (`picks_up`), just
  to read the PR and clear the mark. That costs one extra `gh` read per merged member per
  re-run. No fix needed; recorded so nobody mistakes it for a resume bug.
- Reuse — `template/src/pdca_harness/merge.py:1042-1052`: `_thread_state` copies
  `_graphql`'s error checks inline (rc None / non-zero / not JSON / `errors`). It does this
  only because `_gone` needs the raw answer first. A small helper that returns
  `(answer, why)` would let both share one check and keep their failure messages from
  drifting apart.
- Reuse — `template/src/pdca_harness/merge.py:221`: the patch adds `_write_publish_record`,
  but `_merge_one`'s marker write (`merge.py:1628`) still makes the same
  `leaves._replace_record(...)` call inline. That line was already there; switching it to
  the helper is a one-line cleanup.

## Tests

`template/tests/test_merge_remark_round_resolve.py` covers every brief leg (criterion, a–y),
and each resume leg checks that `merge_pending` is on disk before the re-run, as the
falsifiability section asks. No leg covers the post-merge read with the wait budget already
used up (the `[impl]` item at `merge.py:1839`). No leg covers a pre-wave round that spends
wave 0's allowance (the `[human]` item at `flow.py:3659`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Set the integration order with the open #864 changes so the combined wave path refuses to merge a stale PR when the current publish pushed nothing. `template/src/pdca_harness/flow.py:3870`. [#910](https://github.com/eduralph/pdca-harness/pull/910) [#979](https://github.com/eduralph/pdca-harness/pull/979)
- [ ] C5 Causal adequacy — Require proof that the round landed on its intended base before releasing dependents. A host reporting MERGED on another branch ended the round, built Q and returned 0 while main lacked the round commit. `template/src/pdca_harness/merge.py:1434` and `template/src/pdca_harness/merged.py:139`.
- [ ] T5 Judgment — Preserve work outside a busy pending bundle's dependents and conflict partners. With S claimed elsewhere, the CLI returned 1 before attempting P, while leg y enters below that CLI claim. `template/src/pdca_harness/cli.py:610` and `template/tests/test_merge_remark_round_resolve.py:1019`.
- [ ] Validation — fitness-to-purpose — Confirm that signing off on the reply plan should authorize automatic replies, resolution and merge, and whether the intended GitHub account, permissions and queue need a live trial before rollout. The accept flow exercised a local Git remote with simulated GitHub writes and queue transitions. `template/src/pdca_harness/remark_round.py:1129` and `template/tests/test_merge_remark_round_resolve.py:399`.
- [ ] **The resume legs never reach the pick-up in the red run.** `check-gates.json` C4 says "red without the fix, green with it". That is true, but legs (q), (r) and (y) go red at their *first-run* check that S carries `merge_pending` (`template/tests/test_merge_remark_round_resolve.py:879`, `:913`, `:1014`; `gate-logs/C4-verify.log` shows `AssertionError: None is not True` at exactly those lines). Leg (a) goes red even earlier, at `:591` (T1 still `open`). The brief's Falsifiability calls a red from a missing mark "a fixture gap" and asks for red *at the skip* (`flow.py` terminal skip, empty-drive-set return). The red never gets that far, so nothing shows that the re-run halves (the pick-up in `_merge_prereqs`, `flow.py:1972-2110`, and the `picks_up` branch, `flow.py:4315-4319`) would fail without the fix. Fix: add a variant that writes `merge_pending: true` into S's `publish.json` by hand and then runs the re-run. On `3abc3af` that would fail on "no `gh pr merge` for S", which is the stated reason.
- [ ] **A pick-up in an all-finished run can never open a remark round.** The pre-wave pool is `left=_pass_pool(allowance, wave_list)` (`flow.py:3658-3659`), and `_pass_pool` is `allowance * len(wave_list)` (`flow.py:3168`). In a run whose ids are all finished, `wave_list` is empty, so the pool is 0 and `open_round` refuses with "pass budget spent" (`remark_round.py:671-673`). I confirmed it with a probe on the fixture. Batch `[P, S]` both COMPLETE, S pending, `remark_rounds = 1`, a new bot thread T4 on S. The re-run printed `remark round not opened for https://example.test/pull/55: pass budget spent — no pass of this run's pool is left to drive the round in` with no pass spent, held S `pending`, and exited 3. Re-running the same batch hits the same wall every time, and the hold line says "resolve that, then re-run", which cannot help. G says a new thread "with budget left opens a new round" and leg (r) is exactly this batch shape, so this is a missed case. Give the pre-wave step at least one wave allowance when it has pick-ups, or say in the line that the batch needs a bundle to drive.
- [ ] **A batch with a split-parent seed skips the pick-up.** When `flow_ids` has a terminal split parent, it goes into `_drive_and_act` with `adopt_seeds`. If the seed offers no child to adopt, `_drive_and_act` returns `{}` at `flow.py:3603-3609`, before `_merge_prereqs` runs at `flow.py:3660`. The new `picks_up` guard (`flow.py:4315`) only covers `not seeds`. Failing case: batch `[Parent (COMPLETE, split, children already driven), S (COMPLETE, merge_pending)]`. S is never picked up, no line names it, and the run exits 0. F says the pick-up "runs even when every named id is finished".
- [ ] **"Our reply" is matched on the raw login, after the bot filter.** In `_thread_state` (`merge.py:1069-1071`), a comment is tested with `remark_round._is_bot` first and skipped if it matches. Only after that is it checked as ours, with a raw `login == viewer`. The same module matches bot logins through `_bare` (case and a trailing `[bot]` dropped, `remark_round.py:318-338`), because GitHub reports bot logins in more than one form. Two concrete ways this breaks: (1) when `gh` runs on an app or Actions token, GitHub may report the viewer as `name[bot]` and the comment author as `name`. Our own reply then reads as a person's comment, so after a failed resolve (the leg (a) shape) every re-run stops on T1 and never finishes. (2) When the viewer's login is a listed review bot, our reply is skipped as a bot, the host check returns "absent", and a `replied:<sha>` thread gets a second reply on every re-run. I can't confirm GitHub's exact login forms offline, and the stub only uses a `User` viewer (`test_merge_remark_round_resolve.py:299`, `:314`), so treat (1) as likely, not proven. Fix: test "ours" before `_is_bot`, and compare `_bare(login) == _bare(viewer)` (plus the author kind).
- [ ] **Leg (q) as written does not match the code or the test.** The brief's leg (q) says that in one run "P merges and S's merge is refused … Q (no edge to S) builds, the run exits non-zero naming S." But G keeps "`wave {k} did not merge; STOPPING`" for every refusal that opens no round, and the code does that (`flow.py:3875-3876`). So in the first run Q is not built. The test adds a middle run (`test_merge_remark_round_resolve.py:876-888`) and checks that Q builds only there, through the pick-up. The reviewer may have read "leg (q) passes" as the brief's behavior. A human should say which one is wanted for a sibling refused at the wave boundary with no edge to Q: stop all later waves (as now), or hold only S's dependents and partners in the same run.
- [ ] `template/src/pdca_harness/flow.py:3659`: the pre-wave step's `_RoundRun.left` is `_pass_pool(allowance, wave_list)`, the same pool the waves use, and `spent += prewave.spent` charges it to them. This has two effects. (1) In a run where every named id is finished (leg r's shape), `wave_list` is empty, so the pool is 0: a pending pick-up blocked by a new bot thread can never open a round there. It gets `open_round`'s no-pass refusal instead, even with `remark_rounds` budget left. (2) When there are waves, a pre-wave round that spends a full `allowance` makes wave 0 hit `spent >= budget` (`flow.py:3716`) and be abandoned, so a retry round for P can starve the Q it was merged for. Brief G says "`passes_left` is what is left of the run's pool", so this follows the letter of the design. Someone should still decide whether a pre-wave round gets its own allowance.
- [ ] `template/src/pdca_harness/merge.py:1839` → `:1394-1401`: after a `gh pr merge` that exits 0, `_round_end` gets `cfg.merge_wait_secs - waited`. Under `merge_requires = "all"` the rollup wait can use up the whole budget, which leaves 0. The loop then reads the PR exactly once, right after the merge call. If the host has not yet shown MERGED at that moment (a delay between the merge and the read), the run records `merge_requested`, prints the "queued" line, exits non-zero and holds dependents until a re-run. That is safe (it fails closed), but it is a false stop on an ordinary direct merge. Give the post-merge check at least one `poll_interval` re-read whatever budget is left.
- [ ] `template/src/pdca_harness/flow.py:4315-4318`: `picks_up` checks `merge_pending` on every id in `skipped`, DISCONTINUED ones included. An all-finished batch whose only pending id is DISCONTINUED therefore still enters `_drive_and_act`: the pre-wave claims plus a `gh pr view` per finished id, all for nothing, since brief F says a DISCONTINUED id is never picked up. The exit code is not changed. Filter on `state.COMPLETE`, as `_finished_named` does.
- [ ] `template/src/pdca_harness/flow.py:1984-1991`: the pick-up claims every finished named id before it reads `publish.json`, as brief F asks. So a finished id with **no** pending mark, held by another live run, now goes into `pending` / `unjudged`. The run then ends held on it (exit 3), with a line saying it "may carry a pending merge". Before this change such a re-run exited 0. This follows the design, but it changes the exit code for ordinary concurrent re-runs, which the human should confirm.
- [ ] **Recorded thread status on a re-run: the iterator the brief names cannot see the threads legs (a) and (b) need.**
- [ ] **Which sha is "the round commit" when the two records disagree.**
- [ ] **A re-run while the merge is still queued (PR OPEN, ready, in the queue).**
- [ ] **D's proof needs the merged head locally, and the brief does not say how it gets there.**
- [ ] **Readers of an ended round that D does not list, where "not live" reads patch.diff as the whole contribution.**
- [ ] **The pick-up (F) works on bundles the run has already released from its claim.**
- [ ] **The pending mark has no way out except MERGED.**
- [ ] **"Our own reply" is identified by its suffix alone, whoever wrote it.**
- [ ] **`open_round`'s `pushed` for a second round opened at the wave boundary, and the same bundle reached twice before wave 0.**
- [ ] **"An ended round is no longer live" lists only some of `remark_round.live`'s callers, and leaves out the one that can do damage.** Design D (brief line 23) names the readers that must treat an ended round as over: `_merge_one`, `is_merged`/`merged_into`, `_runnable`, `_merge_way_out`, the wave hold, the terminal-skip hold, worktree, gates, cleanup and revert. The target has more callers: `publish.py:170`, `drift.py:94`, `cli.py:1581,1592`, `flow.py:499,669,1831,2181`, and `remark_round.read` itself (`remark_round.py:141`, which returns None when `live()` is False).
- [ ] **The dry-run plan can't be reached where Design A puts the reply step.** Design A runs the reply step "past the `is_merged` skip (`:928-929`) and the merge marker (`:939-946`)". But a dry run returns at `merge.py:924-926`, before `is_merged`. C's last bullet says the dry run must "print each read and mutation it would make", and leg (s) tests that.
- [ ] **One citation is wrong.** Design A puts `merged.merged_into`'s no-fix return at `:124-125`. On the target, `merged.py:124-125` is `into = ...` and `st = pr_state(...)`. The no-fix return is `merged.py:117-118` (`if has_patch(d) is False: return True`). It reads `has_patch`, not `patch.read_text`, so an unreadable patch is not treated as a no-fix there. The bundle-with-round exception has to be placed at `:117`, and it has to keep the `has_patch is None` fail-closed case.
- [ ] **The scope is several fixes under one slug.** Tracker #923 (`notes.json`) asks for four things: reply, resolve, record `declined`, and "then re-run `merge_wave`". The brief adds four more mechanisms, each of which has gone red on its own before:
- [ ] **Thread leg (g) was quietly redefined.** The issue's binding design says "`ignored: non-collaborator` threads are never touched", and its leg (g) is "a non-collaborator thread is never replied to or resolved". The brief's leg (g) is now "a person's comment inside T1", and the non-collaborator case is gone.
- [ ] **The falsifiability evidence comes from a different test.** Line 74 cites `iteration-v3/gate-logs/C4-verify.log` ("32 failures pre-fix, 100 passing post-fix") as proof that C4 "earned this red on the same test path". This brief rewrites the test (new legs l, m, n, o, p, q, r) and tells Do not to carry over v3's resume parts. A v3 log says nothing about whether these new legs go red. In particular, it doesn't show that legs q and r fail on `3abc3af` for the stated reason (`flow.py:4033-4034` returning early, and the `:3997-4004` skip) and not because of a fixture gap. The brief should drop that sentence or limit it to the reply-step legs v3 actually covered.
- [ ] **Some binding decisions can't be checked from this bundle.** Decisions marked "carried" from the iteration-1 and iteration-2 sign-offs, and every supersession that cites `iteration-v3/SUMMARY.md` §9, aren't in `notes.json`. The tracker thread has no comments (`"comments":[]`). The human should confirm at sign-off that these are the rulings they actually made. The most important one is "the round's sign-off on its reply plan is the permission to … merge in the same run, with no pause before the merge".
- [x] size backstop — this slice is behaving oversized: patch is 203 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human sign-off (issue_923, attempt 4): re-plan to close design gaps. NOT a split. Size override: production code is ~80 KB of the 203 KB patch, under the 150 KB logic limit, so keep one slice. Why: the review again found gaps next to the resume/pick-up rules (budget pool, split-parent seed, claims), the same pattern round 3 flagged. Another iterate-do on this brief would repeat it. The brief must settle these as binding design: 1. Pre-wave round budget (flow.py:3659, _pass_pool). Today the pre-wave step draws from the waves' pool. In an all-finished run that pool is 0, so a pick-up blocked by a new bot thread can never open a round ("pass budget spent", forever). With waves, a pre-wave round can use up wave 0's allowance. Decide whether pre-wave gets its own allowance. 2. Leg (q) contradicts Design G. The brief says that when S is refused at the wave boundary, Q (no edge to S) builds in the same run. G and the code stop all later waves ("wave k did not merge; STOPPING", flow.py:3875). Pick one and make the brief, legs and test agree (see also Plan decision 1: hold only dependents and Conflicts-with partners). 3. Where the pick-up runs. It must run for every batch shape: a split-parent seed with nothing to adopt returns {} before _merge_prereqs (flow.py:3603-3609), and a CLI claim on a busy S exits 1 before P is tried (cli.py:610). Say where the pick-up sits so that no early return skips it, and that a busy S holds only its dependents and partners. 4. Exit code for concurrent re-runs. Claiming every finished id before reading publish.json makes an unmarked bundle held by another run end with exit 3 (it was 0). Confirm or narrow it (e.g. only ids that carry a pending mark; COMPLETE only, not DISCONTINUED). 5. Identity of "our reply". Define it as author == gh viewer, compared on _bare(login) plus author kind, checked BEFORE the bot filter. Anyone else's comment ending in the suffix, including a listed bot's, holds the PR (Design C, leg v). Carry forward as implementation bugs for the next Do: - C5: the round ends on MERGED even when the PR was merged into a different base (merge.py:1434, merged.py:139). Require proof that it landed on the intended base before ending the round or releasing dependents. - Post-merge check with no wait budget left reads the PR only once, giving a false "queued" stop (merge.py:1839 -> :1394). Always re-read at least once at poll_interval. - The red run for the resume legs (q, r, y, a) fails at the first-run mark check, not at the skip. Add a variant that seeds merge_pending by hand so the red lands on the pick-up. - round_holds() overwrites a "pending" hold with "round" (flow.py:4305-4330). Use setdefault. Still open for the planner to settle with the human: merge order with #864 (#910/#979); whether a live merge-queue trial is required before rollout; confirm the rulings carried from iterations 1-3 (thread stays open after a failed reply; sign-off on the reply plan permits reply, resolve and merge with no pause).
- By / date: Eduard Ralph / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 16 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
