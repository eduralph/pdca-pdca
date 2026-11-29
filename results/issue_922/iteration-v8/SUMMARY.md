# Result — issue 922 / merge-mode-remark-round-publish

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On `StackFoldGit` (as `test_merge_remark_round_open.py` loads it) with `gh` stubbed (PR state, rollup, #838's `mergeStateStatus` / `reviewThreads` reads, the new `latestOpinionatedReviews` read, and `gh pr list --head <branch> --state open` answering P's open PR), builder/reviewer/sign-off leaves stubbed, publisher **not** in stub mode, `wave_mode = "merge"`, `remark_rounds = 1`, `review_bots = ["codex-bot", "lint-bot"]`, a batch of P (wave 0) and Q (`Depends on: P`, wave 1), P blocked by T1 (`a.py:12`, author `lint-bot`, `__typename: Bot`) and T2 (`b.py:3`, author `codex-bot`, `__typename: Bot`), the operator's checkout of the target dirty (a staged edit, an unstaged edit, an untracked file), run as `flow.flow_ids([P, Q])` through the round's stub `accept`:
  (1) `origin/<P's branch>` has exactly one new commit, whose parent is `pinned_head`; no recorded `git push` carries `--force` or `--force-with-lease`; no `gh pr create` / `gh pr edit` / `gh pr ready` is recorded; the commit message is the round's newly drafted `commit-msg.txt`, and the first publish's `commit-msg.txt` is in `iteration-v1/`; the branch's tree equals base + `iteration-v1/patch.diff` + `patch.diff`;
  (2) `publish.json` keeps `mode` and `pr_url` and has `round_commits` = [that sha]; `merged.marked_for_this_patch(P, publish.json)` is true for the round's `patch.diff`; `remark-round.json` has `pushed` = `{"1": <sha>}` and T1 and T2 still read `status: open`; with `remark-responses.json` removed, `remark_round.reply_problems(P)` still names T1 and T2; `remark_round.line(P)` names the sha;
  (3) the run exits non-zero with a line naming the sha and the PR; Q is not built; no GraphQL mutation and no `gh pr merge` is recorded;
  (4) the operator's checkout is unchanged by the round publish: `HEAD`, every `refs/heads/*` ref, the index (`git write-tree`), `git status --porcelain=v2 --untracked-files=all --ignored` output, `git stash list` and `git worktree list` equal their values just before the round publish starts. Take that snapshot after P's first, ordinary publish (whose own stash/restore, `publish.py:1150-1171`, is out of scope and does not restore staged edits as staged) — e.g. make the operator's edits and snapshot from a wrapper around `publish.publish` that fires only once `remark_round.live(P)` holds.
  Legs: (a) T3 (`c.py:7`, author `alice`, `User`) open beside T1 and T2 → no `iteration-v1/`, no `remark-round.json`, no builder call, nothing pushed, Q not built; the stop line names T3 and `alice` and says the thread is the human's; T3's body appears nowhere in `brief.md`; (b) each alone → the same: T3; a thread with a deleted author (`author: ""`); a thread by `some-app[bot]` of type Bot (not listed); a thread by `codex-bot` whose `__typename` is `User`; (c) `review_bots = ["Codex-Bot[bot]"]` still matches T2's `codex-bot`; (d) `review_bots` unset, empty, `"codex-bot"` (a string), `["codex-bot", 3]`, or `["codex-bot", "[bot]"]` → the last three give a `config:` warning; in every case no round, nothing archived, the line names T1 and T2; (e) the stub moves `origin/<branch>` past `pinned_head` before the publish → non-zero, the line carries git's rejection, `round_commits` absent, no `pushed` entry; with the branch deleted instead → the fetch step fails and no branch is recreated on origin; (f) an empty round `patch.diff` → no commit, no push, `pushed` = `{"1": "no-change"}`, `line` says no code change, a second `publish <id>` returns 0 and pushes nothing; (g) a pre-receive hook on the fixture's bare origin rejects the first push → non-zero, line names `pdca publish <id>`; with the hook removed, `cli` `publish <id>` pushes one commit and writes both records; a second `publish <id>` pushes nothing and returns 0; then a second `flow.flow_ids([P, Q])` on that pushed, live round → `_merge_one`'s refusal line names the sha, the flow prints the cap line ("remark rounds exhausted"), no hold line, no `latestOpinionatedReviews` call is recorded, nothing is pushed, Q is not built; (h) `merge_eligible` absent from `publish.json` → `merge_eligible_patch` not written; an unreadable `publish.json`, an unreadable `remark-round.json`, a `remark-round.json` whose `pushed` is a list or whose `pushed["1"]` is `""` or `7` (and `line` then says the entry cannot be read), `rounds: 0`, a `remark-round.json` whose `pr_url` or `branch` differs from `publish.json`'s, a gitlink change in `patch.diff`, or a T4 row failing on the round's `commit-msg.txt` → refused, nothing pushed, no `pushed` entry; (i) from (g)'s state before the hook is removed, `cli` `publish <id> --dry-run`, and `cli` `signoff <id> --accept` with a stub publisher on an accepted round → the round's plan is printed, nothing pushed, `publish.json` and `remark-round.json` byte-identical; (k) T1 and T2 plus a CHANGES_REQUESTED by `alice` (`User`) → no round, the line names `alice`; the same by `codex-bot` with `__typename: User` → no round; `reviewDecision: CHANGES_REQUESTED` with no opinionated change request → no round; the `latestOpinionatedReviews` stub failing, or answering `hasNextPage: true` → no round; with the change request by `codex-bot` of type Bot instead → the round opens as in the criterion; a `merge-remarks.json` thread entry with no `id` beside T1 and T2 → no round; only id-less threads → no round, the line lists them with `?`; `threads: null` with a change request by `codex-bot` of type Bot → no round, the line says the threads are unknown (`?`); `remark_rounds = 0` with T3 open → no hold line and no `latestOpinionatedReviews` call recorded; (l) the `gh pr list` stub answers no open PR, or an open PR with a different URL → non-zero, the line names the open-PR step, no new `commit-msg.txt` drafted, `origin/<branch>` unchanged, no `pushed` entry; (m) a pre-commit hook in the target checkout that rewrites and stages `a.py` → non-zero, the line names the tree check, nothing pushed, nothing recorded; a hook that also rewrites the bundle's `patch.diff` to match → still refused; a hook that exits 1 → the commit step fails; a stub publisher leaf that appends a line to the bundle's `patch.diff` while drafting the texts → non-zero, the line names step 12's check, nothing pushed, nothing recorded; (n) T1 and T2, with `latestReviews` showing `alice` COMMENTED and `latestOpinionatedReviews` showing `alice` CHANGES_REQUESTED → no round, the line names `alice` (an implementation reading `latestReviews` opens one); (o) criterion (4)'s checks hold after (e), (g)'s rejected push and (m), with the checkout also holding an ignored file and an untracked file at a path `patch.diff` adds, checked out on a local branch named `<branch>` at another commit, and with `status.showUntrackedFiles=no`; (p) `[gates] host_ci` declared (a command that records the tree it ran in) and `origin/<branch>` moved past `pinned_head` → the recorded tree is `pinned_head` + `patch.diff`, the push is rejected, nothing recorded; with the branch not moved → the recorded tree equals the pushed commit's tree; (j) `test_merge_remark_round_open.py` (updated from collaborator threads to bot threads with `__typename: Bot`, and its `gh api graphql` stub, `:218-222`, made to answer the change-request query by query text), `test_publish*.py`, `test_merge.py`, `test_merge_review_remarks.py` and `test_merge_resume_stranded_prereq.py` **unedited**, and the flow suites stay green, and the root suites (`python3 -m unittest discover -s tests`) stay green because `pdca.toml.jinja` changes.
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

Review #922’s merge-mode remark rounds, which should open only for listed review bots and publish an accepted patch as one commit on the existing PR while keeping the round and its dependents held.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the bot and human hold cases, the expected pushed tree, and the checkout invariants in an executable two-wave scenario. Main history and relevant closed PRs were checked by affected path (brief.md:61, brief.md:74). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the publish criterion reached the old collaborator filter and failed because the bot-only stop produced no round record (template/tests/test_merge_remark_round_publish.py:498, gate-logs/C4-verify.log:1840). |
| C3 Change | PASS | The patch keeps the agreed scope from bot eligibility through round publish and wave stop. Thread replies, resolution, and the subsequent merge remain with #923 (template/src/pdca_harness/flow.py:3595, template/src/pdca_harness/merge.py:855). |
| C4 Verification (red→green) | PASS | Both focused modules failed against the stashed production base and all 77 tests passed after restoration, exercising a real Git push and the two round records through production flow (template/tests/test_merge_remark_round_publish.py:508, gate-logs/C4-verify.log:2976). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require the CI worktree to match the expected commit tree and hold on malformed review results — a successful checkout hook let a different tree pass CI, and invalid review nodes let a bot round publish (template/src/pdca_harness/worktree.py:625, template/src/pdca_harness/publish.py:824, template/src/pdca_harness/merge.py:706). |
| T1 Structure | PASS | A live round’s PR-head delta takes the dedicated publish path before ordinary branch handling, and the flow holds later waves when the round stops (template/src/pdca_harness/publish.py:165, template/src/pdca_harness/flow.py:3616). |
| T2 Shape | PASS | The rendered example and configuration reference agree on opt-in bot matching. Local docs lint, site render, link audit, and host workflow checkers passed (template/pdca.toml.jinja:225, docs/09-configuration-reference.md:60). |
| T3 Runtime | PASS | The local driver suite ran 3,078 tests and finished green with two skips. The local root run passed 47 tests and skipped update compatibility for lack of a release tag. The frozen root log shows all 52 tests passing, including update compatibility (tests/test_update_compat.py:245, gate-logs/T3-suite.log:67). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check by design. The substantive T4 audit runs at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the post-push repair instructions cover both records and the merge marker — following the documented repair left a pushed round with a stale marker. Clarify that an ancestor rewind can still fast-forward (docs/07-crosscutting.md:1190, docs/07-crosscutting.md:1198, template/src/pdca_harness/publish.py:888). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the offline publish evidence is sufficient for the intended rollout — live GitHub reads succeeded and conversation resolution is enabled on main, and the blocked-to-pushed sequence used stubbed `gh` and a local bare origin (template/tests/test_merge_remark_round_publish.py:182, template/tests/test_merge_remark_round_publish.py:498). |

### Findings reproduced against the patched target

- **Host CI can certify a different tree.** I used the round’s existing local Git fixture and tree-recording CI command, with a successful `post-checkout` hook appending a line to tracked `c.py`, outside the patch. Publish returned 0 and recorded the pushed SHA. The CI worktree hashed to `668827a011dbf2fe657c4d55ef600edddefb5ed5` and the pushed tree to `be0cb49ebe7a37f5d1127eef60f5ea2a1197333b`. CI received the hook edit and the commit excluded it. The snapshot protects against changes to the bundle patch, and the CI worktree still needs its own tree check before running the declared commands. The current regression test covers a moved branch and a patch edited and restored during publish (template/src/pdca_harness/worktree.py:625, template/src/pdca_harness/publish.py:1415, template/tests/test_merge_remark_round_publish.py:985).
- **Unreadable change-request data can be taken as an empty review list.** With two listed bot threads, `hasNextPage: false`, and either `nodes: {}` or a review with an author and no `state`, the production flow opened the round and publish returned 0 in both cases. The hold needs an unknown result when the response cannot establish the state of standing reviews (template/src/pdca_harness/merge.py:706, template/src/pdca_harness/remark_round.py:352).
- **The documented repair can leave a successful push without usable local records.** I injected an `OSError` into each record write in turn after a real local push. When the first write failed, recording the SHA only in `remark-round.json` left `round_commits` absent and the merge marker stale. When the second write failed, adding the SHA to `round_commits` still left `marked_for_this_patch` false. The repair needs to explain how to complete the remaining record updates, including the hash of the confirmed pushed patch when a merge marker already existed (template/src/pdca_harness/publish.py:881, template/src/pdca_harness/merged.py:274, docs/07-crosscutting.md:1198).
- **A branch rewind can still allow the push.** I rewound the local fixture’s remote branch from the pin to its ancestor just before round publish. Git accepted the fast-forward and publish recorded the commit, as the brief allows. The docs currently say a branch someone moved is refused (docs/07-crosscutting.md:1190).

### Evidence boundaries

- I checked main’s recent commit history for all 14 affected paths and intersected relevant closed PRs’ file lists with those paths. #849 and #859 supply the merged detection and marker precedents. The closed searches surfaced no rejected round-publish implementation, and #921’s prerequisite PR is open and present in the supplied folded base. [#849](https://github.com/eduralph/pdca-harness/pull/849) [#859](https://github.com/eduralph/pdca-harness/pull/859) [#967](https://github.com/eduralph/pdca-harness/pull/967)
- Main’s protection reports required conversation resolution enabled and zero required approvals. The production thread and standing-review readers each returned an empty list on the live prerequisite PR. The end-to-end fixture exercises the blocked state and publish in local Git, so acceptance of the live-host coverage remains a sign-off decision. [Prerequisite PR #967](https://github.com/eduralph/pdca-harness/pull/967)
- I reran the production-import scanner and confirmed that the focused suite called production flow and publish. The instance-scoped gate wrappers’ frozen outputs supplied the recorded gate environment and the tagged update-compat results (gate-logs/C5-prod-path.log:10, gate-logs/T3-suite.log:67).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 922 (merge-mode remark round publish), iteration 8

Verdict: I could not break the main path. The red→green proof holds, and each fix the
iteration-7 sign-off asked for has a test that fails when that fix is reverted. Three
smaller findings are below. One is a real crash and worktree leak on an unusual input.
One is a test gap. One is a design question about which human comments the hold can see.

## Evidence re-run

- I re-ran `template/tests/test_merge_remark_round_publish.py` against `$PDCA_TARGET`
  (Python 3.14, real git). All 16 tests pass. `gate-logs/T3-suite.log` shows the driver suite
  green (3078 tests, 2 skipped), and the brief's leg (j) suites are not edited by the diff.
- The C4 red leg (`gate-logs/C4-verify.log`) is coarse. On the folded base every test fails
  for one reason ("no open thread is a collaborator's"), so C4 alone does not show that the
  iteration-8 fixes are each tested. I checked that separately: I broke each fix in a copy of
  the patched tree, one at a time, and ran the matching test. Every one went red:
  - Host CI given the bundle's `patch.diff` instead of the snapshot (`publish.py:824`):
    `test_p` "patch.diff edited and put back" fails.
  - `wt = path` moved after the `worktree add` return-code check (`publish.py:840-847`):
    `test_o` "a post-checkout hook that fails" fails.
  - The new `overflow_remove` dropped from `worktree.for_publish` (`worktree.py:625-627`):
    `test_o` "…, host CI declared" fails.
  - The `_ARCHIVE` / `is_dir` check on `contribution` removed (`publish.py:684-685`): `test_h`
    `contribution ["."]` fails. (`[]` is still refused because the archive name is not a string.)
  - `open_round` returning `""` instead of `exhausted(cfg, d)` (`remark_round.py:530`), or the
    cap line removed from `flow._merge_prereqs`: `test_g` fails, in its later-run subtest and in
    its main body.
  - Change requests ignored (`merge.py:709-710`): `test_n` and `test_k` fail. Bot-type check
    removed (`remark_round._is_bot`): `test_b` and `test_k` fail. Snapshot comparison, tree
    check or parent check removed: each `test_m` subtest fails. Merge marker always written,
    or never written: `test_h` and the criterion fail. Open-PR URL not compared: `test_l` fails.
- The tests drive production code (`flow.flow_ids` → `publish.publish` → `_publish_round`)
  with real git and only `gh` stubbed. They do not reimplement anything. Criterion (4)'s
  snapshot (`_checkout_state`) compares HEAD, every local branch, the index, the status
  including ignored files, the stash, the worktree list and every file's bytes. It also checks
  which git commands ran against the operator's checkout.

## Findings

- NEEDS-HUMAN [impl] — A `patch.diff` that is not valid UTF-8 crashes the round publish when
  `[gates] host_ci` is declared, and it leaves a worktree registered beside the operator's
  checkout. The round path reads the snapshot as bytes (`publish.py:710`) and decodes it
  leniently for the gitlink check (`publish.py:735`). `git apply --cached` accepts such a
  patch, so steps 5 and 9 pass (`publish.py:813`). Step 10 then passes the snapshot to
  `worktree.for_publish`, which calls `patch.read_text(encoding="utf-8")` (`worktree.py:633`)
  after the worktree already exists. That raises `UnicodeDecodeError`, but only `WorktreeError`
  is caught there (`worktree.py:649`) and in `_host_ci_passes` (`publish.py:1411`). So the
  overflow tree is never removed, and the exception leaves `_publish_round`, whose `finally`
  only removes the commit worktree (not created yet) and the temp dir. I reproduced this by
  calling `for_publish(d, repo, sha, patch=<diff adding a line "caf\xe9">)` on a scratch repo:
  it raised `UnicodeDecodeError`, and `git worktree list` then showed
  `repo.pdca-wt-ovf-<pid>-0`. This breaks "the worktree is removed" and criterion (4)'s
  unchanged `git worktree list` for that input. Through the flow you get "its round publish
  raised (UnicodeDecodeError…)"; through `pdca publish` you get a traceback. The ordinary
  publish never gets here, because it decodes `patch.diff` strictly at `publish.py:190` before
  creating any tree. The round path is the first caller to hand `for_publish` bytes it has not
  decoded. Likelihood is low: it needs a non-UTF-8 source file in the delta, and Check has to
  let it through. Fix: read bytes in `for_publish` (or catch `ValueError` with the
  `WorktreeError` cleanup), and add one host-CI subtest with a Latin-1 line.
- NEEDS-HUMAN [impl] — No test checks the order the brief requires: the cap check (step 5)
  before the hold (step 6), and "a re-run at its cap makes no change-request read". In a copy,
  I added a `_human_remarks(...)` call (which makes the `latestOpinionatedReviews` query) just
  before `used = _rounds(old)` (`remark_round.py:536`). Both `test_merge_remark_round_publish`
  and `test_merge_remark_round_open` still passed (61 tests OK). `test_g`'s re-run cannot catch
  this, because the reopen archived `merge-remarks.json`, so `open_round` returns at
  `remark_round.py:530` before either check. The only test that reaches the cap check with a
  remarks file, `test_b_rounds_already_used_open_none_and_say_exhausted`
  (`test_merge_remark_round_open.py:776-811`), does not check the calls it made. The code is
  correct today (`:536` comes before `:540`). One assertion there, "no
  `latestOpinionatedReviews` call", would lock the order in.
- NEEDS-HUMAN [human] — The hold only sees inline review threads (first comment only,
  `merge.py:558`) and CHANGES_REQUESTED reviews (`merge.py:576`, `:710`). Two kinds of human
  writing are invisible to it: a person's top-level review submitted as COMMENTED with no
  inline thread (e.g. "please don't merge, the approach is wrong"), and an ordinary PR
  conversation comment. On a PR whose only threads are bot threads, a round therefore opens and
  pushes a commit even though a person has written on the PR. The brief chose
  `latestOpinionatedReviews` knowing it "skips comment-only reviews", and this child never
  merges, so the merge itself is still protected here. But the 2026-11-20 decision ("Comments
  from anyone else are not acted on. That PR is not merged") reads wider than "threads and
  change requests". #923's planned pre-merge check ("no unresolved thread") would miss these
  comments too. The human should decide at #923's Plan whether comment-only reviews and
  conversation comments by non-bots also hold the PR. This is the same kind of gap as the
  accepted "reply inside a bot thread" limit, but it is not written down anywhere.

## Refutation attempts that did not land

- A round accepted on a later `flow` run (deferred sign-off) is not pushed by that run.
  `test_g`'s subtest asserts this. The output tells the operator clearly what to do: two lines
  say "`pdca publish 50` pushes it", and the cap line comes after them. This matches the brief
  ("the ordinary publish loop still skips a live round").
- Re-running `pdca publish` after a successful push whose record write failed does not create
  a second commit. With no `pushed` entry it rebuilds the commit on `pinned_head`, and the
  plain push is rejected as a non-fast-forward because origin is already at the round commit.
- `pdca publish --no-pr` on a live round still pushes. That matches `--no-pr`'s own help
  ("push the branch but don't open the draft PR") and the docstring at `publish.py:157-159`.
- The flow's draft/T4 pre-pass cannot judge a round's texts: live rounds are added to
  `published` (`flow.py:3516-3520`) before `to_publish` is built.
- Linked-worktree ref sharing (hooks in the throwaway tree can write the operator's refs) is
  left out on purpose. The sign-off parked it as undecided and said not to change it in this
  rebuild.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 922 (merge-mode remark round publish)

Lens: correctness bugs the patch introduces, plus reuse / simplification. Advisory only.

Overall: the main path is sound. `_publish_round` (`template/src/pdca_harness/publish.py:611-903`) follows the brief's step order. Patch bytes are read once (`:710`) and that snapshot is used for the empty check, the gitlink check, the expected tree, host CI (`:824`, through the new `patch=` argument at `worktree.py:597`/`:632`) and the marker hash (`:896`). The worktree is assigned before `worktree add` (`:843`), so the `finally` at `:876-879` removes it even when only a post-checkout hook failed. `for_publish` now does the same (`worktree.py:625-627`). The push is plain (`:872`), and the records are written only after it, in the order the brief asks (`:888-900`). The carry-forward items from iteration 7 are all handled: the snapshot reaches CI, the worktree no longer leaks, an empty or `.` `contribution` is refused at step 2 (`:684-687`), the test asserts are tighter, the flow prints the cap line (`flow.py:1831-1833`, `remark_round.py:526-530`), and the stop line no longer tells you to re-run after a failed record write (`publish.py:882-886`). I found no bug that pushes a wrong tree or touches the operator's checkout. The findings below are small.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/config.py:794-795`: the `review_bots` check accepts an entry that is only whitespace or has spaces around it (`" "`, `" codex-bot"`). It counts as a valid login, so no `config:` warning is printed, but `_is_bot` (`remark_round.py:259`) can never match it. A typo then silently means "no round opens". Strip the entry before checking it (or reject any entry with whitespace in it), and do the same in `_bare`. While there, the check repeats `remark_round._bare` (`remark_round.py:241-244`) inline. One shared helper would keep the warning and the matcher from drifting apart, but this is cosmetic.
- `template/src/pdca_harness/remark_round.py:349-351` with `:542-545`: an open thread by a listed Bot that has no `id` is held, which is correct (leg k). But the hold line then says "These are not a listed review bot's", which is wrong for that thread. Low impact: the PR is still held. Wording could be something like "not answerable by a round".
- `template/src/pdca_harness/publish.py:855-866`: the outputs of `rev-parse HEAD^{tree}` and `rev-list --parents` are not checked for errors. If either fails, the step fails closed (an empty tree or parent list does not match), so nothing wrong gets pushed. But the message blames "a commit hook changed it", or prints `parents are []`, and hides the real git error. Cosmetic.
- `template/src/pdca_harness/publish.py:649-650`: the shared `fail()` text says "Nothing was pushed or recorded". From step 8 on, the first publish's texts have already been moved into the archive and fresh ones drafted (`:797-806`). A host-CI failure also writes `host-ci.json` (`publish.py:1396-1401`). The brief allows both, and a retry handles them (the `dst.exists()` skip at `:800`), so this is only slightly misleading wording.
- `template/src/pdca_harness/publish.py:669` / `:893-898`: `publish.json` is read at step 2 and written back whole at step 13, after the publisher leaf, T4 and host CI have run. Nothing in those steps writes `publish.json` today (its only other writers are `:466` and `:586`, on other paths), so no data is lost. Any future writer in that window would have its change overwritten. Not actionable now.
- Context, not a new finding: the open question from the iteration-7 sign-off still stands. The push and commit run in a linked worktree, which shares refs with the operator's repo, so hooks there can write the operator's `refs/heads/*` or `refs/stash`. The sign-off left it undecided and this rebuild correctly leaves it alone (`publish.py:839-872`).

Gate evidence: C4 passes (`gate-logs/C4-verify.log`: red without the fix, green with it), T3 passes with the root and driver suites green, and C5 shows the new test imports `pdca_harness`. The new tests check the specific failure step and that nothing changed: `test_merge_remark_round_publish.py:795`, `:934`, `:974`; texts not drafted at `:799-806`; certified tree equals pushed tree at `:1016`, `:1023-1024`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Require the CI worktree to match the expected commit tree and hold on malformed review results — a successful checkout hook let a different tree pass CI, and invalid review nodes let a bot round publish (template/src/pdca_harness/worktree.py:625, template/src/pdca_harness/publish.py:824, template/src/pdca_harness/merge.py:706).
- [ ] T5 Judgment — Make the post-push repair instructions cover both records and the merge marker — following the documented repair left a pushed round with a stale marker. Clarify that an ancestor rewind can still fast-forward (docs/07-crosscutting.md:1190, docs/07-crosscutting.md:1198, template/src/pdca_harness/publish.py:888).
- [x] Validation — fitness-to-purpose — Decide whether the offline publish evidence is sufficient for the intended rollout — live GitHub reads succeeded and conversation resolution is enabled on main, and the blocked-to-pushed sequence used stubbed `gh` and a local bare origin (template/tests/test_merge_remark_round_publish.py:182, template/tests/test_merge_remark_round_publish.py:498).
- [ ] A `patch.diff` that is not valid UTF-8 crashes the round publish when `[gates] host_ci` is declared, and it leaves a worktree registered beside the operator's checkout. The round path reads the snapshot as bytes (`publish.py:710`) and decodes it leniently for the gitlink check (`publish.py:735`). `git apply --cached` accepts such a patch, so steps 5 and 9 pass (`publish.py:813`). Step 10 then passes the snapshot to `worktree.for_publish`, which calls `patch.read_text(encoding="utf-8")` (`worktree.py:633`) after the worktree already exists. That raises `UnicodeDecodeError`, but only `WorktreeError` is caught there (`worktree.py:649`) and in `_host_ci_passes` (`publish.py:1411`). So the overflow tree is never removed, and the exception leaves `_publish_round`, whose `finally` only removes the commit worktree (not created yet) and the temp dir. I reproduced this by calling `for_publish(d, repo, sha, patch=<diff adding a line "caf\xe9">)` on a scratch repo: it raised `UnicodeDecodeError`, and `git worktree list` then showed `repo.pdca-wt-ovf-<pid>-0`. This breaks "the worktree is removed" and criterion (4)'s unchanged `git worktree list` for that input. Through the flow you get "its round publish raised (UnicodeDecodeError…)"; through `pdca publish` you get a traceback. The ordinary publish never gets here, because it decodes `patch.diff` strictly at `publish.py:190` before creating any tree. The round path is the first caller to hand `for_publish` bytes it has not decoded. Likelihood is low: it needs a non-UTF-8 source file in the delta, and Check has to let it through. Fix: read bytes in `for_publish` (or catch `ValueError` with the `WorktreeError` cleanup), and add one host-CI subtest with a Latin-1 line.
- [ ] No test checks the order the brief requires: the cap check (step 5) before the hold (step 6), and "a re-run at its cap makes no change-request read". In a copy, I added a `_human_remarks(...)` call (which makes the `latestOpinionatedReviews` query) just before `used = _rounds(old)` (`remark_round.py:536`). Both `test_merge_remark_round_publish` and `test_merge_remark_round_open` still passed (61 tests OK). `test_g`'s re-run cannot catch this, because the reopen archived `merge-remarks.json`, so `open_round` returns at `remark_round.py:530` before either check. The only test that reaches the cap check with a remarks file, `test_b_rounds_already_used_open_none_and_say_exhausted` (`test_merge_remark_round_open.py:776-811`), does not check the calls it made. The code is correct today (`:536` comes before `:540`). One assertion there, "no `latestOpinionatedReviews` call", would lock the order in.
- [x] The hold only sees inline review threads (first comment only, `merge.py:558`) and CHANGES_REQUESTED reviews (`merge.py:576`, `:710`). Two kinds of human writing are invisible to it: a person's top-level review submitted as COMMENTED with no inline thread (e.g. "please don't merge, the approach is wrong"), and an ordinary PR conversation comment. On a PR whose only threads are bot threads, a round therefore opens and pushes a commit even though a person has written on the PR. The brief chose `latestOpinionatedReviews` knowing it "skips comment-only reviews", and this child never merges, so the merge itself is still protected here. But the 2026-11-20 decision ("Comments from anyone else are not acted on. That PR is not merged") reads wider than "threads and change requests". #923's planned pre-merge check ("no unresolved thread") would miss these comments too. The human should decide at #923's Plan whether comment-only reviews and conversation comments by non-bots also hold the PR. This is the same kind of gap as the accepted "reply inside a bot thread" limit, but it is not written down anywhere.
- [ ] `template/src/pdca_harness/config.py:794-795`: the `review_bots` check accepts an entry that is only whitespace or has spaces around it (`" "`, `" codex-bot"`). It counts as a valid login, so no `config:` warning is printed, but `_is_bot` (`remark_round.py:259`) can never match it. A typo then silently means "no round opens". Strip the entry before checking it (or reject any entry with whitespace in it), and do the same in `_bare`. While there, the check repeats `remark_round._bare` (`remark_round.py:241-244`) inline. One shared helper would keep the warning and the matcher from drifting apart, but this is cosmetic.
- [x] **The new `pushed` field has no stated shape check. A malformed value is a cell the default rule cannot settle.** Step 2 (brief:27) checks `pinned_head`, `branch`, `pr_url` and `rounds`, but not `pushed`. Step 3 (brief:28) reads `pushed[str(rounds)]`, and `line` (brief:43) has wording only for a sha or for `no-change`. Four states are unsaid:
- [x] **The two records can disagree on `pr_url` or `branch`, and the brief does not say which one wins.** Step 7 (brief:32) checks the open PR against "the record's `pr_url`", and the flow's `open_round` takes `pr_url` and the branch from `publish.json` (`remark_round.py:375-378`, `:414-416`). Steps 7, 11 and 12 use "<branch>" without naming a source. A `remark-round.json` whose `pr_url` or `branch` differs from `publish.json`'s fails no step: `gh pr list --head <branch>` can find a PR matching one record and not the other. Name the source for each field, or add "both records agree" to step 2.
- [x] **`patch.diff` is read at four separate times, and only one pair of reads is compared.**
- [x] **The brief doesn't say where the new hold sits in `open_round`'s order, so two cells are unsaid.**
- [x] **"Other states unchanged" in `line` keeps wording this change makes false.** Brief:43 rewrites only the COMPLETE wording. The non-COMPLETE branch still says "round publish not available yet" (`remark_round.py:168`), and the module docstring says "A later stage (#922) pushes the round's commit; until then …" (`remark_round.py:9-12`). After this child, a live round in PLANNED or IN-PROGRESS state, or one that stops in the in-wave path without COMPLETE (brief:41), would say the publish does not exist. There are two more cells:
- [x] **A remarks file with `threads: null` (the thread read failed) has no hold cell.** `_remarks_block` writes `threads: null` when the thread read fails but a change request stands (`merge.py:687`, `:694-707`). The hold rule (brief:23) checks only "an open thread on P is not a bot thread" against the raw list. When the list is `null` and every change request is a bot's, no clause holds. #921's `_remarks` then gives `[]` and `open_round` returns silently (`remark_round.py:217-219`, `:379-381`). So the PR stops as #838 leaves it, without the line saying the threads are unknown and the human's. That is probably fine, but it is unsaid. State it as "unknown threads → held, `?`" next to the `change_requests: null` clause, or explicitly accept the silent stop.
- [x] **Leg (j) says `test_merge_review_remarks.py` "stays green", but the design will break it, and updating it is not in scope.** The brief requires `_remarks_block` to stop reading change requests from `latestReviews` (`merge.py:690-692`) and to read `latestOpinionatedReviews` through a second `gh api graphql` call. That test's `_Gh` stub gives change requests only as `latestReviews` in `gh pr view` (`tests/test_merge_review_remarks.py:160-162`). It also answers **every** `gh api graphql` call as a `reviewThreads` page and counts those calls in `self.cursors` / `graphql_ok` (`:133-150`). So, for example, `test_changes_requested_without_threads_is_named` asserts `changes_requested_by == ["dave"]` from `latestReviews` (`:633`, `:646`), and the brief's design makes that value come from somewhere else. `test_threads_that_cannot_be_read_are_unknown_not_none` uses `graphql_ok=0` and then expects "by dave" (`:670`, `:684`, `:691`), but with that setting the new query fails too. `test_an_author_that_is_not_an_object_is_no_author` (`:736-744`) has the same problem. The Scope line lists updating only "#921's test" (`test_merge_remark_round_open.py`). This leaves two options, and the brief has to pick one: (a) add rewriting the #838 suite's review stubs to the scope, which is real extra review surface; or (b) leg (j) is unachievable as written. The same dispatch-on-`graphql` stub shape is in `tests/test_merge_resume_stranded_prereq.py:171`, `:191` and `tests/test_merge_remark_round_open.py:218-240`.
- [x] **The new `latestOpinionatedReviews` read quietly changes #838's detection, and no leg covers that.** The brief says "#838's block detection keeps its meaning: `requested` is true when that list is non-empty or `reviewDecision == "CHANGES_REQUESTED"`". Today `requested` comes from `latestReviews`, which arrives with the same `gh pr view` read as `mergeStateStatus` (`merge.py:575`, `:690-693`). Under the brief it depends on a separate GraphQL call that can fail. On a BLOCKED PR with no threads, a CHANGES_REQUESTED review and `reviewDecision` null (the brief says this repo always reports null, line 17), a failed new read leaves `change_requests = null` and `requested = False`. Then `_remarks_block` returns "" (`:694-698`): no `merge-remarks.json` and the generic refusal, where today the remark is named. The PR is still not merged, but this is a behaviour change to a merged feature (#849). The brief should state it as accepted, or say that `null` counts as `requested` for #838's block detection too.
- [x] **The 2026-11-20 merge-protection decision is only partly honoured, and the round trigger itself rests on an unverified host setting.** The binding decision says "a PR with open comments must not be merged" and that comments from anyone else mean "That PR is not merged". On the folded base, a PR only reaches `_remarks_block` or `open_round` after `gh pr merge` fails and `mergeStateStatus == "BLOCKED"` (`merge.py:681`, `flow.py:3562-3572`). The brief admits this ("`merge_wave` today tries `gh pr merge` first", line 18). It moves the pre-merge thread check to #923, but only "on a round's PR". So on a host without "require conversation resolution", a merge-mode PR with an open human or bot thread is merged by #838's path both after this child lands and after #923. The brief's own live check found `reviewDecision` null on every PR of this repo, but it never says whether this repo requires conversation resolution. If it does not, no thread ever makes the merge BLOCKED, no round ever opens on this repo, and the fully stubbed criterion (which stubs `mergeStateStatus` BLOCKED) cannot show otherwise. The human should confirm the host setting, or widen #923's pre-merge check to every merge-mode PR in the ordering note.
- [x] **"Checked on the raw `threads` list" leaves out the case where every thread has no id.** The brief says an entry with no string `id` "counts as a non-bot thread" and holds P with a named line. But `open_round` returns `(False, "")` as soon as the filtered `_remarks` list is empty (`remark_round.py:379-381`, filter at `:220-221`). Leg (k) tests an id-less entry only *beside* T1 and T2. If the new hold check is put after that early return, as the "remaining checks run unchanged" wording suggests, a PR whose only open threads have no id stops with no hold line. If it is put before, the stop line prints `?` ids. Name the intended order, or add the id-less-only case to leg (k).
- [x] **This is still more than one logical change.** The Scope line bundles three separately testable changes: (1) a new trigger policy (`[driver].review_bots`, the Bot type read on threads, removing the collaborator rule, template and docs rows); (2) a new data source for #838's change requests (`latestOpinionatedReviews`, the new `change_requests` key in `merge-remarks.json`); and (3) the round publish itself (a 13-step `publish.publish` path, flow and sign-off wiring, `line` wording). The title and tracker body of #922 are about (3) only. The tracker body has no review-bot or `latestOpinionatedReviews` content: its Design is only the publish path. (1) and (2) come from later human rulings. The "Why this brief changed" note says six attempts stayed at 67–90 KB of logic and docs, and the growth was in tests. Splitting off (1)+(2), which change #921's and #838's merged behaviour and need their own test-stub rewrites (see the first finding), would shrink the review surface of the attempt-7 publish path. The human kept the bundle whole at the v6 sign-off, so this needs an explicit re-confirmation, not a planner fix.
- [x] size backstop — this slice is behaving oversized: patch is 186 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep this as one bundle; the worktree design and the brief stand. Attempt 8's main path held up under all three reviews (right tree pushed, operator's checkout untouched, human remarks hold the PR). This is a focused rebuild: fix only these gaps, each with a test that goes red when the fix is reverted. Do not redesign or widen scope. - Host CI certifies the pushed tree (C5): after `worktree.for_publish` builds the CI tree (worktree.py:625, publish.py:824), check that its tree equals the expected tree (pinned_head + patch snapshot) before running the declared commands; refuse otherwise. Test: a successful post-checkout hook that edits a tracked file outside the patch must not let CI pass on a different tree. - Malformed change-request data is unknown, not empty (C5): in the latestOpinionatedReviews reader (merge.py:706, remark_round.py:352), `nodes` that is not a list, or a node without a readable author/state, returns None (unknown -> held, listed `?`). Test: `nodes: {}` and a node with no `state` -> no round. - Non-UTF-8 patch with host_ci declared (worktree.py:633, :649; publish.py:1411): read the patch as bytes in `for_publish` (or treat ValueError like WorktreeError, with cleanup) so no worktree is left behind. Test: a host-CI subtest whose patch adds a Latin-1 line -> clean failure or success, `git worktree list` unchanged. - Lock the step order (cap before hold): in `test_b_rounds_already_used_open_none_and_say_exhausted` (test_merge_remark_round_open.py:776-811) assert no `latestOpinionatedReviews` call is recorded. - `review_bots` entries with whitespace (config.py:794-795, remark_round.py:241-244, :259): strip or reject them, with a `config:` warning for an entry that can never match; share one helper between the config check and `_bare`. - Docs (T5, docs/07-crosscutting.md:1190, :1198; publish.py:881-888): the repair after a failed record write must cover both records and the merge marker (`round_commits`, `pushed`, and `merge_eligible_patch` for the pushed patch's hash). Say that a branch rewound to an ancestor of the pin can still fast-forward and is not refused. Not in this rebuild: the hold not seeing comment-only reviews or PR conversation comments by people (decide at #923's Plan); live-host validation; linked-worktree ref sharing (still undecided).
- By / date: Eduard Ralph / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
