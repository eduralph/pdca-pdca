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

Review of #922, which opens merge-mode remark rounds only for configured review bots and publishes an accepted round as one commit on the existing PR branch from a detached worktree.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable outcomes for the bot-only trigger, human holds, the pinned commit and checkout preservation, with thread resolution and merge handled by #923 (`brief.md:61`, `brief.md:66`). |
| C2 Reproduction (red pre-fix) | PASS | With the production change stashed, the folded base rejected the two configured bot threads as non-collaborators and created no round archive (`template/tests/test_merge_remark_round_open.py:514`, `.review-red.log:1017`). |
| C3 Change | PASS | The patch connects accepted rounds to publish through the in-wave flow and standalone sign-off while keeping the live-round merge refusal in place (`template/src/pdca_harness/flow.py:3601`, `template/src/pdca_harness/cli.py:1587`, `template/src/pdca_harness/merge.py:879`). |
| C4 Verification (red→green) | PASS | Restoring the patch made all 78 focused tests pass, including one plain push with the pinned parent and expected tree and preservation of the dirty operator checkout (`template/tests/test_merge_remark_round_publish.py:502`, `.review-green.log:572`, `gate-logs/C4-verify.log:3279`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Treat blank or unrecognized standing-review states as unreadable — both opened a round in the local flow fixture with `reviewDecision` null, so an indeterminate human change request can slip past the hold (`template/src/pdca_harness/merge.py:691`, `template/src/pdca_harness/merge.py:734`, `.review-opinionated-probe.log:2`). |
| T1 Structure | PASS | The new end-to-end test is discoverable in the shipped driver suite and imports production modules, and the new driver setting appears in the rendered template and configuration reference (`template/tests/test_merge_remark_round_publish.py:47`, `template/pdca.toml.jinja:231`, `docs/09-configuration-reference.md:60`). |
| T2 Shape | PASS | Whitespace checks, docs lint, the 70-page site render and link audit, and the link and ADR checkers passed locally, consistent with the patched-tree host CI log (`.github/workflows/docs-check.yml:35`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The local driver run was green with 3,079 tests reported and two skips, and the Copier root run was green with 47 reported and one skip for missing release tags. The frozen root run passed all 52 tests, including update compatibility (`.review-driver.log:2466`, `.review-root-copier.log:57`, `gate-logs/T3-suite.log:83`). |
| T4 Contribution | N/A | Contribution texts are drafted after Check by design, and publish reruns the required T4 audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the merged history and closed or rejected PRs by changed file path — the brief records merged-history checks for three paths and keyword PR searches, and the local path sweep could see only the synthetic base (`brief.md:74`, `template/docs/fork-discipline.md.jinja:133`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether local Git and the stubbed GitHub results suffice for this rollout — round initiation relies on live conversation resolution and standing-review behavior, and #923 owns the remaining review lifecycle (`brief.md:71`, `docs/07-crosscutting.md:1134`, `docs/07-crosscutting.md:1212`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 922, iteration 9

**Verdict: I could not refute the fix.** I tried to break each of the six iteration-8 sign-off items and the C4 evidence behind them. Each one held up. I found one small gap that is outside the scope sign-off set (ignored files, below). Nothing here needs to go back to Do.

## The evidence (C4)

- `gate-logs/C4-verify.log` is a real red→green run. Green: 61 + 17 tests pass. Red, with the production change reverted: `FAILED (failures=47, errors=5)` on `test_merge_remark_round_open.py` and `FAILED (failures=49, errors=18)` on `test_merge_remark_round_publish.py`. But the red leg reverts the **whole** production change at once. On its own, it does not show that each iteration-8 test is tied to its own fix, which is what sign-off asked for ("each with a test that goes red when the fix is reverted"). I filled that gap myself. I copied `template/` into my sandbox, reverted one fix at a time, and ran only the matching test:
  - **Host-CI tree check** (`template/src/pdca_harness/worktree.py:655-662`), disabled → `test_p … [a post-checkout hook edits a file outside the patch]` goes red (CI ran 4 times instead of 3). **Red as expected.**
  - **Worktree leak** (`template/src/pdca_harness/publish.py:849`): `wt = path` moved back after the return-code check → `test_o … [a post-checkout hook that fails]` goes red, and a `repo.pdca-wt-ovf-*` worktree is left behind. **Red as expected.**
  - **Bad change-request data counts as unknown** (`template/src/pdca_harness/merge.py:728-733`): changed to drop unreadable nodes and read a non-list `nodes` as `[]` → `test_k` subtests `[nodes are not a list]`, `[a review with no state]` and `[a review with no author]` all go red. **Red as expected.**
  - **Patch read as bytes** (`template/src/pdca_harness/worktree.py:639-641`): changed back to `read_text(encoding="utf-8")` → `test_p … [a patch with a Latin-1 line]` goes red ("round publish raised"). **Red as expected.**
  - **Whitespace in `review_bots`** (`template/src/pdca_harness/config.py:951-952`): strip and the inside-whitespace check removed → `test_c` (`" Codex-Bot[bot] "`) and `test_d` (`[a blank entry]`, `[an entry with a space inside]`) go red. **Red as expected.**
  - **Cap checked before the hold** (`template/src/pdca_harness/remark_round.py:538-542`): `_human_remarks` moved ahead of the cap check → `template/tests/test_merge_remark_round_open.py:777` (`test_b`) goes red, because a `latestOpinionatedReviews` call is now recorded (assertion at `:817`). **Red as expected.**
- C5 (`gate-logs/C5-prod-path.log`): the new tests call the real production package (`publish.publish`, `flow.flow_ids`, `worktree.for_publish`, `merge.change_requests`) through a real git fixture with `gh` stubbed. They do not test a copy. The mutations above confirm it: changing the production code turns the tests red.

## The fix: what I tried that did not break it

- **Hooks that change the CI tree.** I called the production `worktree.for_publish(..., patch=, expect_tree=)` directly on a scratch repo with three different post-checkout hooks. A hook that edits a tracked file is **refused**. A hook that creates an untracked, non-ignored file is **refused**. The fresh temporary index in `_tree_of` (`worktree.py:675-684`) also means `assume-unchanged` / `skip-worktree` bits in the worktree's own index cannot hide an edit.
- **Unreadable change-request answers.** No `pageInfo`, a missing `hasNextPage`, `resource: null`, `nodes: {}`, a node with an empty author object, a node whose author has no `__typename`: each one reads as `None` (held), at `merge.py:716-736` and `:686-700`. I found no input that reads as "no change request" when it should read as "unknown".
- **Matching bot names.** `"[bot]"`, `""`, `"codex-bot [bot]"` and `" x "` (a name with a space inside) all make the whole list fail with a warning (`config.py:796-802`). The config check and the matcher both call the same `review_bot_login` (`remark_round.py:241-246`), so the two cannot drift apart.
- **Repairing records after a push.** `publish.py:891-916`: if the `remark-round.json` write fails, the line lists all three edits. If the `publish.json` write fails, it lists the last two. If someone re-runs publish after `pushed` was written, step 3 (`:707-709`) pushes nothing. The docs say the same at `docs/07-crosscutting.md:1194` (a rewound branch is not refused) and `:1204-1210` (both records plus the merge marker).
- **Edited tests.** The edited assertions in `test_merge_remark_round_open.py` follow from the design changes: collaborator threads became bot threads, and the stop lines now name `pdca publish`. Leg (a) of the new file takes over the dropped `T9_BODY` check. The suites the brief says must not be edited (`test_publish*.py`, `test_merge.py`, `test_merge_review_remarks.py`, `test_merge_resume_stranded_prereq.py`) are not in the patch. T3 shows 3079 tests passing.

## Gap outside sign-off's scope (for information; not routed)

- `template/src/pdca_harness/worktree.py:673` and `:679`: the host-CI tree check runs `git add --all`, which skips ignored files. So a post-checkout hook that writes a gitignored file is **accepted**. Concrete case from my probe: the repo's `.gitignore` lists `local.cfg`, and the hook runs `echo CI_SKIP=1 > local.cfg`. Result: `ACCEPTED`, and `local.cfg` is in the CI worktree. The declared commands then run with a file the pushed commit and the host's CI never see. The tree they certify still equals the pushed tree, and the docstring says on purpose that ignored files are part of no tree. Sign-off asked only about "a tracked file outside the patch", and that case is refused. Every local run of host CI already differs from the host's environment in similar ways, so I am not raising this as a NEEDS-HUMAN item.

## Where the reviewer might have rationalized

- The gate summary "C4 PASS — red without the fix, green with it" is true, but it reverts everything at once, so it says nothing about each sign-off item separately. The per-fix mutations above are what support the iteration-8 claim, and they support it. I found no claim in `check-gates.json` that I think is wrong. T4 is `deferred` (the PR text has not been drafted yet). That is expected at this stage, not a pass.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 922 (iteration 9)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Advisory only.

**No correctness bugs found, and no finding needs a human decision.** I read the round publish
(`publish.py:611-919`), the host-CI tree check (`worktree.py:597-684`), the change-request
reader (`merge.py:686-736`), the hold and cap logic (`remark_round.py`, `_human_remarks`,
`exhausted`, `open_round`), the config check (`config.py:789-802`, `:945-952`) and the
flow / sign-off wiring. I checked the iteration-8 carry-forward items against the code and the
tests:

- The host-CI tree is checked against the expected tree before any command runs
  (`worktree.py:655-662`). It is tested with a post-checkout hook that succeeds
  (`test_merge_remark_round_publish.py:1018-1058`).
- Malformed `latestOpinionatedReviews` data reads as unknown (`merge.py:722-733`, via
  `_standing_review` at `:686-700`). It is tested with `nodes: {}`, a node with no state and
  a node with no author (`test_merge_remark_round_publish.py:868-874`).
- `for_publish` now reads the patch as bytes and tears down on any exception
  (`worktree.py:639`, `:663-665`). It is tested with a Latin-1 patch, checking that no
  worktree is left behind (`test_merge_remark_round_publish.py:1059-1064`).
- A failing `worktree add` is torn down in both places (`worktree.py:629-631`;
  `publish.py:849`, where `wt` is set before the return-code check). It is tested with and
  without host CI (`test_merge_remark_round_publish.py:980-997`).
- `review_bots` normalising goes through one shared helper (`config.py:945-952`, used by
  `remark_round._bare`).
- The cap-before-hold order is tested through the flow, and the test asserts that no
  change-request read is made (`test_merge_remark_round_publish.py:748-757`).

I also suspected that the new `_tree_of` check (`worktree.py:669-684`) could falsely refuse
host CI on repos with non-normalised CRLF blobs, because `git add --all` re-hashes into a fresh
index. I tried this locally with `text=auto` and with `text`, and the trees matched both times,
so I am not filing it.

Small cleanups (optional, none of them gate anything):

- `template/src/pdca_harness/publish.py:815-824` — step 9 builds the expected tree with a
  temporary index (`read-tree`, `apply --cached`, `write-tree`). The new
  `worktree._tree_of` (`template/src/pdca_harness/worktree.py:669-684`) runs the same
  temporary-index sequence, with `add --all` added. One helper that takes an "include the
  working tree" flag would keep the two from drifting apart. The tree check depends on both
  sides building the tree the same way (for example, the same `apply` options).
- `template/src/pdca_harness/publish.py:829` — `_certified` is assigned and never read.
  `ci_ok, _ = ...` or a comment saying the pinned sha is already `pinned` would make that
  clearer.
- `template/src/pdca_harness/remark_round.py` `_bot_thread` — `bool(_tid(t)) and
  isinstance(t, dict)`: `_tid` already returns "" for a non-dict, so the `isinstance` check
  is redundant.
- `template/src/pdca_harness/publish.py:829-838` — when host CI is declared, the round
  publish fetches twice: `_pinned_base` runs a full `git fetch origin` (`publish.py`,
  `_pinned_base`), and step 11 then runs `git fetch origin <branch>`. This is harmless and
  matches the brief's step order. Skipping step 11's fetch when CI already fetched would
  save one network round trip.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Treat blank or unrecognized standing-review states as unreadable — both opened a round in the local flow fixture with `reviewDecision` null, so an indeterminate human change request can slip past the hold (`template/src/pdca_harness/merge.py:691`, `template/src/pdca_harness/merge.py:734`, `.review-opinionated-probe.log:2`).
- [x] T5 Judgment — Confirm the merged history and closed or rejected PRs by changed file path — the brief records merged-history checks for three paths and keyword PR searches, and the local path sweep could see only the synthetic base (`brief.md:74`, `template/docs/fork-discipline.md.jinja:133`).
- [x] Validation — fitness-to-purpose — Decide whether local Git and the stubbed GitHub results suffice for this rollout — round initiation relies on live conversation resolution and standing-review behavior, and #923 owns the remaining review lifecycle (`brief.md:71`, `docs/07-crosscutting.md:1134`, `docs/07-crosscutting.md:1212`).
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
- [x] size backstop — this slice is behaving oversized: patch is 200 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- #923 follow-up (from #922 C5): `merge.change_requests` ignores a blank or unrecognised review state; treat only those as unknown (hold), keeping APPROVED/CHANGES_REQUESTED/DISMISSED/COMMENTED/PENDING as now, with a test.
