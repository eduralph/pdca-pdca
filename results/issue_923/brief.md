# Brief — issue 923 / merge-mode-remark-round-reply-resolve-merge

- **Slug:** merge-mode-remark-round-reply-resolve-merge
- **Kind:** enhancement
- **Tracker:** eduralph/pdca-harness#923 (child of #840, child of #547)
- **Defect:** After #922, a published remark round stops with "replying to and resolving its threads and merging are not available yet — do them at the PR" (`remark_round.py:213-214`, `ENDS` `:111-113`). A human then answers each review thread, merges the PR, and ends the round by deleting `remark-round.json`. Goal: for the threads #921's rule marked *addressed*, post one reply naming the round commit and resolve the thread. Record the rest as `declined`. Merge P, end the round only once the host proves the merge, and let the wave go on in the same run. Afterwards the bundle alone answers "what changed on this PR after Check, and why".
- **Base this builds on:** the wave fold of #921 + #922 onto main, `pdca-integration/main-r779a4b382b38` @ `3abc3af` (neither PR, #967 / #975, is on main yet). Every `path:line` below is on `3abc3af`, under `template/src/pdca_harness/` unless a path says otherwise. Main has four later commits (secret guard, `doctor.py`); none touches a file this slice edits. From #921: `remark-round.json` (`rounds`, `pinned_head`, `branch`, `pr_url`, and per thread `status` = `open` plus the `round` it belongs to) and the reply plan, which writes `verdict` (addressed / held / declined) and `reply` into each thread entry when SUMMARY.md is assembled (`record_reply_plan`, `remark_round.py:980`). From #922: the round-level `pushed` map, read only through `remark_round.pushed_entry` (`:172-191`); `publish.json`'s `round_commits` (`publish.py:909`); the marker hash moved on a push (`publish.py:910-912`); and the post-push stop line in the wave merge branch (`flow.py:3588-3620`).
- **Human decisions (binding):**
  - Plan, 2026-11-25 (Eduard Ralph), replacing the iteration-4 Plan's decision (1):
    - (1) The re-run "pick-up" of wave members an earlier run never attempted (iteration-v4 brief, Design F) is **out of this slice**. It is a fix to #839's resume gap. It moves to #879, which already asks for every pushed sibling to be marked and merged by a later run.
    - (2) Still one slice. No further split.
    - (3) A round opened before wave 0 draws on an allowance of its own (Design F), never on the waves' pool.
    - (4) At the wave boundary, a merge refusal that opens no round stops all later waves, as today (`flow.py:3584-3587`). This slice does not change that.
    - (5) "Our reply" is matched on the `gh` viewer's login and account kind, before the bot filter (Design C).
    - (6) A round ends only when the PR merged into the bundle's own target base (Design D).
    - (7) `Conflicts with` gains 864 and 879 (Ordering note).
    - (8) A live merge-queue trial is a manual step before anyone turns on merge mode with rounds for real. It is not a gate for this PR. The offline fixture is the success criterion.
  - Confirmed 2026-11-25, first ruled at the iteration-2 sign-off (`iteration-v2/SUMMARY.md` §9, items 5-6) and repeated at iteration 3:
    - (9) After a failed reply the thread stays `open`. The `pushed` map is round-level; there is no per-comment `pushed:<sha>`.
    - (10) Accepting the round's sign-off, with its reply plan, is the permission to reply, resolve and merge in the same run, with no pause before the merge.
  - Kept from iteration 1's auto-iterate finding (`iteration-v1/SUMMARY.md` §9): the host's comments, not the record, decide whether our reply exists.
- **Design (binding):**
  - **A. Where the reply step runs.**
    - Inside `merge._merge_one` (`merge.py:862`). Today a live round is refused there before any `gh` call (`:879-884`).
    - After this change, a round whose current publish is not done (`pushed_entry` None, or unreadable) is still refused there, as today.
    - A round whose publish is done (a commit sha or `"no-change"`) and that has not ended goes on:
      - past the `is_merged` skip (`:928-929`) and the merge marker (`:939-946`);
      - the reply step runs before the expected-checks, target-base and ready-mark steps (`:951`, `:963`, `:988`).
    - Every caller of `_merge_one` reaches it: `merge_wave` and the pre-wave merge (`flow._merge_prereqs`) alike.
    - The PR at that point is still the draft #838's `_refuse` left. So a refusal in the reply step is a plain stop through `_next` (`:525`) with nothing to undo, not `_refuse` (`:532`).
    - An empty `patch.diff` is not a close/no-fix for a bundle with a round record, ended or not. These read its PR instead: `_merge_one`'s no-fix return (`:886-887`), `merged.is_merged` (`merged.py:74-75`), and `merged.merged_into` (`merged.py:117-118`, the `has_patch(d) is False` return). The `has_patch is None` fail-closed reading stays as it is.
    - `flow._merge_prereqs`' `takes` (`flow.py:1765-1776`) uses E's marker rule for a round bundle. It also takes a round bundle whose round has not ended and whose PR reads MERGED, so that D can run for it (today `takes` needs OPEN, `:1775-1776`).
    - **Dry run.** The dry-run return stays where it is (`merge.py:923-926`). For a round whose publish is done, the dry run prints the reply step's plan (C, last bullet) just before that return's `merge --dry-run` line, then returns there as today. A round whose publish is not done is refused in a dry run as today. For a bundle with no round record, the dry plan is byte-for-byte unchanged.
  - **B. Before any mutation.**
    - The PR must read OPEN.
      - MERGED → nothing is posted, the records stay, a line says so, and the step goes on to D's read and proof **only**. No later `_merge_one` step runs for it: not the `expected_checks_error` refusal (`merge.py:951`), not `_target_base` (`:963`, which can `gh pr edit`), not `gh pr ready` (`:988`), not the rollup, not `gh pr merge`. D's right-base test reads the target from `publish._resolve_target(d)`, with no host write. So a malformed `expected_checks` never stops a round from ending on a PR that has already merged; it still refuses every merge this run would make.
      - CLOSED, a state that cannot be read, or a `pr_url` with no host (as `_review_threads` treats it, `merge.py:638-640`) → refuse, nothing posted.
    - The round commit is read from ONE place: `remark_round.pushed_entry`, the record #922 writes first (`publish.py:904-908`).
    - `publish.json`'s `round_commits[-1]` must name the same sha. Empty, absent or a different sha (the `unrecorded` state #922 reports after a failed second write, `publish.py:898-902`) → refuse, nothing posted. The line names both values and says to record the commit by hand, as that publish line says.
    - Then read the PR head (`merge._pr_head`, `merge.py:335`). For a round that pushed a commit, the head must contain that sha. For a `"no-change"` round, it must contain the round's `pinned_head`. A head that does not, or a head read that fails → refuse, nothing posted.
  - **C. Reply, resolve, de-duplicate.**
    - The step walks every thread whose `round` is the current round (`rounds`), **whatever its status**, in thread-id order.
    - It does not use `_this_round` (`remark_round.py:856-862`): that keeps only `status == "open"` and would hide the `replied:` threads a re-run must finish. `_this_round` and its callers stay as they are.
    - What the step does, by the thread's recorded status:
      - `open` → by `verdict`, as below.
      - `replied:<sha>`, where `<sha>` is the round commit → read the host as below:
        - our reply there, thread unresolved → resolve only;
        - our reply there, thread already resolved → no call, record `resolved:<sha>` (not `resolved-elsewhere`; we resolved it, and the write after it failed);
        - our reply not there → post it again, then resolve.
      - `resolved:<sha>` → no call; counts as done.
      - `resolved-elsewhere` or `declined` → no call.
      - Anything else (`replied:` with another sha, an unknown status) → the default rule (Cases): nothing more is posted on that PR this run, and the line names the thread and its status.
      - A thread of an earlier round is never acted on, whatever its status.
    - `remark_round.exhausted` (`remark_round.py:302-317`) lists as still open the threads that read `open` or `replied:<sha>`.
    - **Reading the thread.** For an `addressed` thread (or a `replied:` one), first page the thread's whole comment connection with a new per-thread query. Follow `_review_threads`' paging rule (`merge.py:617-683`): a cursor already followed, or a next page with no cursor, means unknown, never an endless read. Each comment node reads `body` and `author { __typename login }`, as `_THREADS_QUERY` does (`merge.py:550-565`). The same read reports whether the thread is resolved.
    - **Our reply.** Read the `gh` viewer once per host, before the first thread: GraphQL `viewer { login __typename }`, sent as `_review_threads` sends its query. A comment is ours exactly when BOTH hold:
      - its body ends with ` (addressed in <full 40-char round sha>)` (that exact suffix, not any mention of the sha);
      - its author matches the viewer: `remark_round._bare(author login) == _bare(viewer login)` (`remark_round.py:241`, case and a trailing `[bot]` dropped) AND the author's `__typename` equals the viewer's.
    - That test runs on each comment **before** the bot filter (`remark_round._is_bot`, `:257-261`). So our own reply is never skipped as a bot's, even when the viewer's login is a listed review bot.
    - Found → record `replied:<sha>` and post nothing.
    - Absence cannot be proven (a failed page, an unknown, a viewer read that fails) → refuse, post nothing.
    - A record that says `replied:<sha>` while the host shows no such comment (it was deleted) → post it again. The host decides, not the record.
    - **A person's comment.** Any comment in the thread that is neither ours nor a listed review bot's (`_is_bot`) → no call on that thread, its status stays as it is, and the PR is not merged this run. Stop through `_next`, naming the PR, the thread and the commenter's login (never the text). A comment ending in our suffix by anyone else, a listed bot included, is a person's comment for this rule. A person's word in a bot thread is the human's, as #922 holds a human's thread (`remark_round.py:31-34`).
    - This replaces the tracker's leg (g) ("a non-collaborator thread is never replied to or resolved"). #922 scopes a round to review-bot threads only (`_is_bot`, `_bot_thread` `:270-274`), and the base has no `ignored: non-collaborator` status, so a non-collaborator's thread never enters a round. What can still happen is a person writing inside a bot thread, which is what leg (g) tests.
    - **Posting.** Otherwise post one GraphQL `addPullRequestReviewThreadReply` with body `<reply> (addressed in <sha>)`, then one `resolveReviewThread`. Send both through `gh api graphql --hostname <host of pr_url>`, as `_review_threads` sends its query (`merge.py:642-643`). Write each step to `remark-round.json` (`replied:<sha>`, then `resolved:<sha>`) before the next call. For a `"no-change"` round, nothing is posted on any thread.
    - **Failures.** A call fails if `gh` exits non-zero OR the answer carries GraphQL `errors`. The first failed call stops the step: the remaining threads stay as they are for the re-run, and the run returns non-zero. A failed reply leaves the thread `open` (decision 9). A record write that fails after a mutation succeeded stops the step the same way, with a line naming the file; the re-run's de-duplication finds the posted reply.
    - An addressed thread that the host reports already resolved (and that has no reply of ours), or no longer finds, gets no call and is recorded `resolved-elsewhere`. An outdated thread is replied to and resolved like any other.
    - Threads whose verdict is `held` or `declined` get neither call and are recorded `declined`; they never re-trigger a round.
    - **Dry run** (stub publisher): from the record alone, with no `gh` call, print each read and mutation the step would make, one line each, then the existing dry-plan line (A, Dry run). Nothing is sent and nothing is written.
  - **D. After the merge: when a round ends.**
    - After every `gh pr merge` that exits 0 for a bundle with a live round, under **both** `merge_requires` values, the round ends only on proof. Exit 0 proves nothing: GitHub CLI also returns 0 on its already-merged path without applying `--match-head-commit`, and a merge queue only queues.
    - **The read.** One `gh pr view --json state,headRefOid,baseRefName` (as `merged._pr_view`, `merged.py:232`). It must read MERGED. While it reads OPEN, read again through `merge._sleep` for what is left of `merge_wait_secs`. Whatever is left (zero included), read **at least once more** after one poll interval before calling the merge queued. A host that reports MERGED a moment after the merge call is never a false "queued" stop.
    - **Right base.** The `baseRefName` the host reports must be the bundle's own target base (`publish._resolve_target(d)[:2]`, as `_target_base` reads it, `merge.py:812`), and `merged.counts_into(rec, repo, base)` (`merged.py:139`) must hold. Merged into any other branch → the round is not ended, and a line names the PR, the base it merged into and the target base (the MERGED-without-proof bullet below).
    - **Head contains the commit.** The merged head (`headRefOid`) must contain the commit named in B. Equal shas need no fetch. Otherwise, in the target checkout:
      - fetch `refs/pull/<n>/head` from `cfg.base_remote`, the remote `_merge_one` already fetches (`merge.py:1125-1129`). `<n>` is the number in `pr_url`'s `/pull/<n>`; a `pr_url` without one → unreadable.
      - ask `git merge-base --is-ancestor <round commit> <merged head>`.
      - GitHub keeps that ref after a merge, after the head branch is deleted, and after a squash or rebase merge (`headRefOid` is still the PR's own head, not the squash commit).
      - The fetch failing, or either object missing after it → unreadable, with a line saying which object is missing.
    - All three hold → write the end into `remark-round.json`: an `ended` entry naming the round, the merged head, the base and the date. The record stays as the audit trail.
    - **Ended vs live.** `remark_round.live(d)` keeps its meaning: a round record exists (`remark_round.py:132-135`). `read()` (`:138-147`) still returns an ended record. A new predicate, `remark_round.ended(d)`, sits beside it: true when the record has a readable `ended` entry for its current round; unreadable → not ended. Each reader of `live()` on `3abc3af`, and what it does with an ended round:
      - **Treat an ended round as over** (it no longer holds or refuses):
        - `merge._merge_one` (`merge.py:879`);
        - `merged.is_merged` / `merged_into` (`merged.py:71`, `:115`; they then read the PR, never `patch.diff`, per A);
        - `flow._runnable` (`flow.py:832`);
        - `flow._merge_way_out` (`:1657`);
        - the pre-wave cap line (`:1831`);
        - the wave loop's round hold (`:3517`): an ended round is added to `published` with no hold and no line, and is never re-published;
        - the terminal-skip hold (`:4003`).
      - **`flow._merge_way_out` for a round that has NOT ended** (`flow.py:1657-1658`, which today returns `remark_round.line(p)` before any other check):
        - a round whose current publish is not done (or unreadable) → `remark_round.line(p)`, as today;
        - a round whose publish is done → run the function's own checks first, in their order (`:1659-1700`: not COMPLETE, an `Onto branch` record, no PR on record, a record for another base, PR CLOSED, not marked per E, no readable brief or another target, `patch.diff` unreadable). The first that applies is the line. Only when none applies does it return the round's line;
        - PR state that cannot be read (`merged.pr_state` None) → "its PR's state could not be read; re-run", never the round's line.
        So a dependent is never told the round ends by itself when no run will take its prerequisite.
      - **Keep today's live-round behaviour**, because `patch.diff` there is only the last round's delta:
        - `publish.publish` (`publish.py:170`), still routed to `_publish_round`, which for an ended round pushes nothing, prints the round's line and returns 0;
        - `remark_round.open_round` (`:490`), which opens no round on an ended record;
        - `pdca revert` (`revert.py:41`), still refused;
        - `pdca cleanup` (`cleanup.py:320`), still the "no action" row, with the ended line;
        - `drift` (`drift.py:94`);
        - sign-off (`cli.py:1581`, `:1592`);
        - the publish-failure lines (`flow.py:499`, `:669`);
        - the terminal hint (`flow.py:2181`);
        - `worktree` (`worktree.py:88`, `:106`, `:141`, via `pinned_head`);
        - `builder_notice` / `head_check` (`remark_round.py:754`, `:783`);
        - the gates: the C4 worktree-mismatch row (`gates.py:389`) and `PDCA_BASE` set to the round's PR head plus `head_check` (`gates.py:583`).
      - Any reader added later that this list does not name keeps today's live-round behaviour.
    - `remark_round.line` and `ENDS` say the round ends by itself after a verified merge. An ended round's line names the merged head.
    - **Queued.** Still OPEN after the wait and the extra read → return non-zero, the round is not ended, dependents stay held, and the ready-mark is NOT undone (a queue needs it ready). Before returning, write a `merge_requested` entry into `remark-round.json` (round, head, date). The line says the merge is queued and that a re-run ends the round once the PR reads MERGED.
      - That write fails → still non-zero and not ended. The line names the file and the error, says the merge is queued, and names the manual step: do not re-run until the PR reads MERGED at the host, or add the entry by hand (a re-run without it would take the ordinary merge path, whose failure undoes the ready-mark and pulls the PR out of the queue).
    - **Re-run with a `merge_requested` entry.** The record has a `merge_requested` key → D's wait only, whatever the entry holds and whatever the threads' statuses are:
      - an entry that cannot be read, or that names a round other than the current one, counts as present (wait only), and the line names it and says to remove it if it is stale;
      - a thread of the round not yet `resolved:<sha>` / `resolved-elsewhere` / `declined` → no reply step this run; the line names that thread;
      - no second `gh pr merge`;
      - no rollup step;
      - never `_undo_ready` (`merge.py:1080`, `:1122`), since turning the PR back to draft would pull it out of the queue.
      - Still OPEN → the queued line again, non-zero. That line also names the way out if the queue dropped the PR: re-queue it at the PR, or remove the `merge_requested` entry so the next run merges it again.
      - CLOSED → B's refusal, nothing posted. The entry stays (the record keeps only what happened); the line says to reopen the PR, or remove the entry once it is closed for good.
      - MERGED → D's proof; on an end, the entry stays beside `ended` as audit trail.
    - **MERGED without proof** (another base, a head that lacks the commit, or anything unreadable) → return non-zero, the round is not ended, and a line names the PR, the merged head, the base and the missing commit. That one is the human's.
    - A re-run that meets a round bundle whose PR already reads MERGED runs the same check before `is_merged` may skip it.
  - **E. What the PR holds, recorded when the round is published.**
    - #922's round publish, on its push path (`publish.py:904-912`) and its no-change path (`:723-735`), also records in `remark-round.json` the sha256 of the `patch.diff` bytes that publish read, for that round. The push path already moves `merge_eligible_patch` to that hash where the PR is marked. The no-change path leaves `merge_eligible_patch` as it is.
    - A bundle with a round record counts as marked for merge exactly when all three hold:
      - `publish.json` has `merge_eligible: true`;
      - the current round's `pushed_entry` is done;
      - the sha256 of today's `patch.diff` equals the hash recorded for that round.
    - A bundle without a round record keeps `merged.marked_for_this_patch` (`merged.py:274-281`) as it is.
    - Every reader of the marker uses that one rule: the pre-wave walk's `takes` (`flow.py:1765-1776`, which for a round bundle also drops its `has_patch(p) is True` test, since a `"no-change"` round's `patch.diff` is empty) and `_merge_way_out` (`:1695`). Nothing reads `iteration-v*/` to work out what the PR holds.
    - A round record with no recorded hash for its current round is not marked (fail closed). No migration is needed, because #922 is unreleased.
  - **F. One merge path that can open a round.**
    - A single flow function merges a list of bundles. It alone:
      - calls `remark_round.open_round` (`remark_round.py:490`);
      - drives the round (`_drive_wave`);
      - publishes it (`publish.publish`);
      - merges again (A–D).
    - It repeats while `open_round` lets a new round open. A new review-bot thread with round budget left opens a new round. With none left, #921's "remark rounds exhausted" line is printed (`remark_round.exhausted`).
    - After a bundle merges, the function goes on with the members the stop left unattempted, and each of them may open its own round. So within one run, a sibling S blocked by bot remarks gets its own round, budget allowing.
    - **Wave boundary.** `flow.py:3565-3620` calls it in place of `merge_wave` + `open_round` + #922's post-push stop line.
      - The generic `wave {k} did not merge; STOPPING` (`:3584-3587`) stays for every refusal that opens no round, and for a queued or unproven merge (decision 4).
      - Rounds there are driven from the waves' pool as today (`budget - spent`).
      - `open_round`'s `pushed` is today's set (`:3552`) plus every bundle whose round publish returned 0 earlier in this run through this function. So round 2 can open in the same run after round 1's publish.
      - The merge keeps `merge_wave`'s `pushed` rule (`merge.py:161-183`: a bundle this run pushed no branch for is not marked).
    - **Pre-wave step.** `flow._merge_prereqs` (`flow.py:1827-1843`) calls it for the prerequisites its walk takes.
      - A refusal that opens no round holds only that bundle's dependents, and the run goes on, as `_merge_prereqs` does today.
      - `open_round`'s `pushed` is true for a bundle that is marked for the patch it holds (E, or `marked_for_this_patch`). That marker is the evidence that its PR holds this patch, which is what "this run pushed it" proves at a wave boundary.
    - **Pre-wave allowance (decision 3).**
      - Rounds opened by the pre-wave step draw on a pool of their own: one wave `allowance`, the same per-wave allowance `_pass_pool` counts (`flow.py:2881`).
      - Each such round is driven with `max_passes = min(allowance, what that pool has left)`, and its passes are **not** added to the run's `spent`. So no wave's allowance shrinks because of one.
      - Several pre-wave rounds in one run share that one pool.
      - `open_round`'s `passes_left` there is what is left of that pool.
    - A bundle reached twice is merged once. A first attempt that does not merge is not tried again in this run.
    - **A round driven but not accepted.** After `_drive_wave` the function reads the round bundle's state itself; it never reads `_merge_one`'s 0 for a non-COMPLETE bundle (`merge.py:869-870`) as a merge. The round bundle not COMPLETE (DISCONTINUED, waiting on sign-off, PLANNED or BUILT with its pass cap used up), or its round publish returning non-zero or raising → no further `_merge_one` call for it this run; one line `flow: <name> — <remark_round.line(p)>` (the publish-failure text where publish failed, as `flow.py:3604-3615` writes it); it stays held; the function returns non-zero. At the wave boundary that is the `STOPPING` line, and the members after it stay unattempted. In the pre-wave step it holds that bundle's dependents, and the run goes on.
    - **The run's `"round"` hold** (`held_round`, `flow.py:3517`, `:3595`; turned into exit-code holds at `:3713`). A round bundle enters it when this run opens its round, or meets it live in a wave or the pre-wave step. It leaves it only when `remark_round.ended(p)` reads true after this run's D. Every other outcome keeps it there, so the run exits non-zero: queued (`merge_requested`), MERGED without proof, the reply step refused, a mutation failed, the round not accepted, its publish failed. An ended round is never added. So criterion (2)'s run, where P's round ends, exits 0.
    - If no new eligible thread is there (only `declined` threads still open, or a CHANGES_REQUESTED review that resolving threads does not clear), the run stops as #838 leaves it, plus one line listing the declined threads still open.
    - **Declined threads and the host's merge rule.** The harness never decides what blocks a merge; the host does. A round opens because the host refused the merge with review-bot remarks standing (`_remarks_block`, `merge.py:739`). Whether the next merge passes with a `declined` thread still unresolved is the host's rule, and both outcomes are handled:
      - a host that requires conversation resolution blocks again on T2 → leg (f): no second round past the cap, "remark rounds exhausted", P held. That is by design: a declined thread is the human's to resolve or answer at the PR;
      - a host whose block was a review bot's standing CHANGES_REQUESTED review (a bot's change request is not held for the human, `remark_round._human_remarks`, `:335-365`), which the bot lifts once it re-reviews the round commit → the second merge passes with T2 unresolved → criterion (2).
  - **G. Merge head.** The merge stays pinned to the head `_merge_one` reads (`--match-head-commit`, `merge.py:1101`). If an earlier sibling's merge put P behind its base, that head is the update commit `gh pr update-branch` made (`:1031-1047`). Under `merge_requires = "required"` there is no pin (`:1010`); D is what proves the merged head there.
- **Success criterion:**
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
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Repro instruction:** n/a, new functionality. On `3abc3af`, run the criterion's batch: after the round's accept and publish, the run prints "replying to and resolving its threads and merging are not available yet — do them at the PR" (`remark_round.py:213-214`) through the stop line at `flow.py:3616-3619`, records no GraphQL mutation, and never calls `gh pr merge` for P. A re-run refuses P in the pre-wave step as a live round (`merge.py:879-884`), and Q stays held.
- **Falsifiability:** RED offline on the `StackFoldGit` fixture with the stubbed `gh`; no live host is needed.
  - Criterion (1)–(2) with the production change reverted: no `addPullRequestReviewThreadReply` / `resolveReviewThread` is recorded after the round's publish, and `gh pr merge` is not called for P in the same run. That is the stop line at `flow.py:3616-3619`.
  - The re-run legs (a), (l), (n), (o), (aa), and leg (y)'s second part: seed the round record and `publish.json` by hand (round done, T1 `replied:<sha>`, the round's patch hash) so the red lands on the re-run itself, not on an earlier first-run assertion. With the change reverted, the pre-wave step refuses P as a live round (`merge.py:879-884`), so no merge of P is recorded and Q is not built.
  - The C4 gate (`engine/scripts/run-verify.sh`) reverts only the production hunks and keeps the new test file, so a new test file earns its red. The test must import modules only, so the red leg is an assertion failure, not an import error.
- **Invariant to restore:** a merge-mode run ends a remark round, and releases what waits on it, only on the host's own report that the PR merged into the bundle's target base at a head containing the round's work. It posts a thread mutation only once the host's comments show it has not already happened. It never infers either from a return code, a file's presence, an archive or its own record alone. Fail closed: anything not proven holds its dependents. Sources: the #839 marker contract, "the mark means a later merge-mode run may ready and merge that PR unattended once its gates pass, as long as the bundle still holds that patch" (`docs/07-crosscutting.md:1067-1068`), and the fail-closed rule of `merged.py:10-14` ("anything we cannot confirm as merged … returns ``False``"). It spans `merge.py`, `merged.py`, `publish.py`, `remark_round.py` and `flow.py`; no single module can satisfy it.
- **Scope (one logical fix) / out of scope:** Scope:
  - the reply/resolve step with its PR-state, base, head and record-agreement checks, and per-thread comment paging and de-duplication;
  - the `replied` / `resolved` / `resolved-elsewhere` / `declined` statuses and the `ended` and `merge_requested` entries in `remark-round.json`;
  - the new `remark_round.ended()` beside an unchanged `live()`, and the per-reader split D lists;
  - the proof of merge (state, base, head) after `gh pr merge` exits 0 for a round bundle, under both `merge_requires` values;
  - the per-round recorded patch hash and the one marker rule for round bundles;
  - one flow merge path shared by the wave boundary and the pre-wave step, replacing #922's post-push stop line, with the pre-wave step's own round allowance;
  - `remark_round.line` / `ENDS`, and the `docs/07-crosscutting.md` text (`:1210-1221`, `:1229-1235`) saying the harness replies on and resolves the threads it addressed and ends the round after a verified merge.

  Out of scope:
  - the addressed/held rule and the round trigger's conditions (#921, #922), and the round push itself (#922);
  - merging wave members an earlier run never attempted, with rounds on or off, including a run whose named ids are all finished (#879, decision 1);
  - changing what a wave-boundary refusal stops (decision 4);
  - remarks posted after the merge; resolving threads outside a round; re-deciding needs-human remarks; stack mode;
  - proof-of-merge for a bundle with no round (#865 / PR #925);
  - closing the tracker issue of a bundle whose round has ended (`pdca cleanup` keeps its "no action" row, D);
  - a live merge-queue trial (decision 8).
- **Cases:**
  - **PR state at the reply step:**
    - OPEN → B–C.
    - MERGED → leg j, then D.
    - CLOSED → leg j, refused.
    - Unreadable, or a URL with no host → refused, nothing posted.
  - **PR head:** contains the round commit (or `pinned_head` for no-change) → go on; lacks it → leg d; read fails → refused.
  - **Round commit records:** `pushed_entry` and `round_commits[-1]` agree → go on; disagree, empty or absent → refused (leg u).
  - **Comment read:** complete → C; paging error, unknown, or viewer unreadable → refused (leg c).
  - **Our reply (suffix + viewer match):**
    - on the host, not recorded → leg b;
    - recorded, not on the host → leg b, second part;
    - recorded, on the host, thread resolved → `resolved:<sha>` (leg b, third part);
    - neither → post it.
  - **Comment authors in the thread:**
    - listed bots and ours only → act;
    - a person, or anyone else using our suffix (a listed bot included) → held (legs g, v);
    - viewer forms (`[bot]` suffix, case, viewer listed as a bot) → matched by `_bare` + kind (leg z).
  - **Mutation answer:** exit 0 with no `errors` → record, then the next call; non-zero, or `errors` → legs a, h; the record write fails → leg k.
  - **Thread on the host:** open → act; resolved by someone else, or gone → leg i; outdated → act.
  - **Verdict:** addressed → act; held → leg e; declined → `declined`.
  - **Thread's recorded status (current round):**
    - `open` → by verdict;
    - `replied:<round sha>` → host check (legs a, b);
    - `resolved:<sha>`, `resolved-elsewhere`, `declined` → no call;
    - anything else → default rule;
    - an earlier round, any status → never acted on.
  - **Round publish:** not done → refused as today; commit sha → A–D; `"no-change"` → nothing posted, B checks `pinned_head` (legs n, j).
  - **After `gh pr merge` exits 0:**
    - MERGED into the target base with the commit → `ended`;
    - OPEN after the wait and one more read → leg l;
    - MERGED on a later read → leg r;
    - MERGED into another base → leg q;
    - MERGED without the commit → leg m;
    - `refs/pull/<n>/head` missing or no `<n>` → leg w;
    - unreadable → non-zero, round not ended.
  - **`gh pr merge` non-zero:** #838's remarks path → F may open a round; anything else → the generic refusal, as today.
  - **`merge_requires`:** `"all"` → pinned, then D; `"required"` → unpinned, then D (leg m).
  - **Re-run with `merge_requested`** (any entry, readable or not, any thread status): PR OPEN → D's wait only, no second merge, no ready-undo (legs l, aa); CLOSED → refused, entry kept (leg aa); MERGED → D. The queued run's write fails → non-zero, the manual step named (leg aa).
  - **PR MERGED at B:** D's read and proof only; no expected-checks refusal, base edit, ready-mark, rollup or merge (leg ab).
  - **Round bundle after its drive:** COMPLETE and published → merge again (A–D); not COMPLETE, or publish non-zero/raised → no merge call, held, `remark_round.line` (or the publish-failure text), non-zero (leg y).
  - **Run's `"round"` hold:** removed only when `ended` reads true after this run's D; kept for queued, unproven, refused, failed mutation, not accepted, publish failed (criterion 2, legs a, l, m, q, y).
  - **Dependent's way-out line, prerequisite in a round not ended:** publish not done → the round's line; publish done → `_merge_way_out`'s own checks first (no brief, other target, CLOSED, not marked per E, state unreadable), the round's line only when none applies (leg y).
  - **Host's merge rule after the round:** a bot review lifted on the round commit → merges with a declined thread open (criterion 2); conversation resolution required → blocked again, leg f.
  - **Rounds:**
    - budget left with a new thread → new round (legs f, o, p);
    - none left → "remark rounds exhausted" (leg f);
    - no new eligible thread → #838 stop plus the declined-threads line.
  - **Round budget:** wave boundary → the waves' pool; pre-wave step → its own one-allowance pool, never charged to `spent` (leg o).
  - **Wave-boundary refusal with no round, or queued/unproven merge:** `wave {k} did not merge; STOPPING`, as today (decision 4; legs l, m, q).
  - **Pre-wave refusal with no round:** holds that bundle's dependents; the run goes on, as today.
  - **Readers of an ended round:** as listed in D (leg x).
  - **Batch shape:** P first in the wave and S after it, with P's merge stopped → S unattempted in this run, and not retried by a later one (#879, out of scope); S with its own remarks → leg p.
  - **Dry run:** leg s.
  - **Default rule (every cell not listed):** no further mutation for that PR this run. Record in `remark-round.json` / `publish.json` only what is known to have happened. Do not end the round. Return non-zero, hold that bundle's dependents, and print one line naming the bundle, the PR, the thread where there is one, and the outcome.
- **External dependencies:** none — `gh` (both GraphQL mutations, the viewer read, the merge queue, the already-merged path and the other-base merge) is stubbed, and the git fixture is local.
- **Test file:** `template/tests/test_merge_remark_round_resolve.py` (new). Import only modules (`from pdca_harness import cli, driver, flow, merge, merged, publish, remark_round, state`), never a symbol the change adds. Drive the criterion and the re-run legs through `flow.flow_ids`; the reply-step legs may call `merge.merge_wave` or `merge._merge_one` directly.
- **Citations expected:** path:line on `3abc3af` for every change. Peers to mirror:
  - `merge._merge_one` (`merge.py:862`), `_next` (`:525`), `_refuse` (`:532`), `_pr_head` (`:335`), `_login` / `_author_type` (`:603`, `:609`).
  - `_THREADS_QUERY` / `_review_threads` (`:550-565`, `:617-683`) for the paging rule and `--hostname`.
  - `_remarks_block` (`:739`), the rollup and head-pin block (`:1010-1101`), the marker write (`:939-946`), the post-merge fetch (`:1125-1129`).
  - `merge_wave` (`:161-183`).
  - `merged.is_merged` / `merged_into` / `counts_into` / `_pr_view` / `marked_for_this_patch` (`merged.py:56`, `:92`, `:139`, `:232`, `:274`).
  - `publish._publish_round`'s record writes (`publish.py:723-735`, `:887-919`).
  - `remark_round.live` / `pushed_entry` / `line` / `_bare` / `_is_bot` / `exhausted` / `open_round` (`remark_round.py:132`, `:172`, `:194`, `:241`, `:257`, `:302`, `:490`).
  - `flow._merge_prereqs` (`flow.py:1703-1847`, `takes` `:1765-1776`), `_merge_way_out` (`:1637-1700`), `_pass_pool` (`:2881`), the wave loop's pool reads (`:3425`, `:3497-3498`), the wave merge branch (`:3565-3620`).
- **Prior-art check (triage cycles):** by affected path (`template/src/pdca_harness/{merge,merged,flow,publish,remark_round}.py`), `gh pr list --state open|closed --json files`, re-checked 2026-11-25.
  - Open PRs touching them:
    - #975 (#922) and #967 (#921), both folded into this base;
    - #925 (issue 865, `merged.py`);
    - #938 (issue 926, `flow.py` end-of-run holds);
    - #910 (issue 864: `merge_wave` holds an unpushed bundle; `merge.py`, `flow.py`, `cli.py`);
    - #979 (sandbox policy, also carrying `merge.py` / `flow.py` changes);
    - #906, #952, #930 and other stack/line work on `flow.py` / `merged.py`.
  - Closed-unmerged PRs touching `merge.py` / `merged.py` / `remark_round.py`: #637, #639, #648, #649 (behind-PR update, stack lines), all superseded by merged work.
  - Nothing replies to or resolves review threads. Iterations v1–v4 of this bundle (`iteration-v{1..4}/`) are the only earlier attempts.
- **Supersedes:**
  - `docs/07-crosscutting.md:1212-1221` ("Replying to and resolving the threads and merging are not built yet: the run still stops non-zero after the round…") and `:1230-1235` ("Nothing in this release ends a live round. It ends only when you delete `remark-round.json`…"). Same for `remark_round.py:107-113` (`ENDS`) and `:213-214` (`line`).
  - The tracker's leg (g) and "`ignored: non-collaborator` threads are never touched" (#923 body): replaced by the person's-comment rule (C, leg g), since #922 left no such status.
  - The tracker's "then re-run `merge_wave`": replaced by the shared merge path (F).
  - The iteration-v4 brief's Design F and its decision (1) (pick-up with rounds on or off): moved to #879 by decision 1 here.
  - Where the new rulings are recorded: this brief's Human decisions (2026-11-25), plus a tracker comment on #923 (the rulings) and one on #879 (the moved pick-up), drafted at this Plan and posted by the human before publish. Do updates the docs and code text above in the patch.
- **Prior attempts (do not repeat):**
  - Iterations v3 and v4 built a reply step and an end-of-round proof that review passed apart from the two fixes now in C and D. Do MAY start from `iteration-v4/patch.diff`'s `merge._round_replies` / `_thread_state` / `_round_end`, the per-round hash in `publish._publish_round`, and `remark_round.ended`, changed to match this brief:
    - the viewer match before the bot filter (C);
    - `resolved:<sha>` for our own resolved thread (C);
    - the right-base proof and the extra read (D);
    - the pre-wave allowance (F).
  - Do MUST NOT carry over v4's pick-up: `merge_pending` and its writes in `merge_wave`, `flow._finished_named`-driven pick-ups, the `picks_up` branch in `flow_ids`, the claim of every finished id, and the `"pending"` hold. Nor v3's resume parts (`flow._picked_up`, `merged.round_patch_hash` / `marked_for_this_round`). They are #879's to design.
- **Surfaces:** data
- **Difficulty:** high
- **Disposition hint:** new-feature
- **Depends on:** 921, 922
- **Conflicts with:** 843, 782, 865, 926, 864, 879
- **Ordering note:**
  - `Depends on: 921, 922`: this bundle replies with #922's round commit and reads #921's verdicts directly. The wave fold builds and checks it on main + 921 + 922 (`3abc3af`).
  - `Conflicts with`:
    - 843 and 782 edit `flow.py`'s merge branch and `merge.py`.
    - 865 (PR #925) changes how `merged.py` ties a merged PR to a patch hash; whichever lands second keeps E's round rule.
    - 926 (PR #938) changes the flow's end-of-run holds and exit code; whichever lands second keeps both.
    - 864 (PR #910) makes the wave boundary hold a bundle this run did not push; whichever lands second keeps that rule inside F's shared merge path, so a stale PR is never merged after a failed re-publish.
    - 879 takes the pick-up this slice dropped and edits `merge_wave` and the pre-wave step; it should build on this slice's shared merge path once that lands.
  - None is a build-on dependency, so they only must not build on the same base at once. Ids outside a batch are dropped by the scheduler (`waves.py:200-216`).
- **Plan-review response:** This is the iteration-5 re-plan after the v4 sign-off (`iteration-v4/SUMMARY.md` §9, 2026-11-12):
  - v4 item 1 (pre-wave budget) → decision 3, F.
  - Item 2 (leg q vs G) → decision 4; the old leg (q) is gone with the pick-up.
  - Items 3 and 4 (where the pick-up runs; claims and exit codes) → moot under decision 1, moved to #879.
  - Item 5 (our reply's identity) → decision 5, C, legs v and z.
  - The carried implementation bugs:
    - C5 other-base merge → decision 6, D, leg q;
    - the single post-merge read → D's extra read, leg r;
    - red at the first-run mark check → Falsifiability now seeds the re-run legs' state by hand;
    - the `round_holds` overwrite → gone with the `"pending"` hold.
  - Still-open items: #864 order → `Conflicts with` + Ordering note; the live trial → decision 8; the carried rulings → decisions 9 and 10, confirmed.
  - The adversary's audit-accuracy note (our own resolve recorded as `resolved-elsewhere`) → C, leg b.
  - Leg letters (q), (r) and (y) are reused for new legs. The v4 pick-up legs (q), (r), (y) are gone.
  - Plan-review revision, 2026-11-25 (`plan-advisory-plan-reviewer.md`, `plan-advisory-plan-cases.md`; all eight findings taken, none stood against):
    - Host rule vs leg (f) → the stub's merge rule is now explicit (Success criterion, "The stub's merge rule"): criterion (2) runs under a review bot's change request lifted on the round commit; leg (f) under conversation resolution. F says both are the host's call and both outcomes are handled; a declined thread blocking again on a conversation-resolution host is by design.
    - "`gh pr merge` called once" → criterion (2) now says exactly twice (the blocked first call, then one after the round's publish); leg (a) says the same.
    - `gates.py:389` / `:583` → added to D's "keep today's live-round behaviour" list.
    - Round driven but not accepted → F, "A round driven but not accepted"; leg (y).
    - The run's `"round"` hold and the exit code → F, "The run's `"round"` hold".
    - Way-out line for a live, not-ended round the walk does not take → D, `flow._merge_way_out` bullet; leg (y), second part.
    - `merge_requested` cells (failed write, unreadable or other-round entry, threads not done, CLOSED) → D, Queued and "Re-run with a `merge_requested` entry"; leg (aa).
    - MERGED at B → D's read and proof only, no later `_merge_one` step (B); leg (ab).
    These are Plan rulings that apply the brief's fail-closed default rule; none changes a binding human decision. Sign-off may overrule any of them.

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Human sign-off (issue_923, attempt 5): rebuild against the same brief. Keep one slice (decision 2 stands; size override as in rounds 3-4 — production code ~114 KB, under the 150 KB logic limit). The design held this round; the findings are local fail-open bugs and missing tests, not brief gaps. Fix in production code: 1. Unreadable thread data must hold the merge (reviewer C5, remark_round.py:208, merge.py:1166). A malformed `threads` in remark-round.json today yields "nothing to do", so P merges, the round ends and Q builds with exit 0. Treat it as unreadable: refuse, nothing posted, P and Q held, non-zero. 2. Keep an accepted merge request when the read after it fails (reviewer C5 / adversary, merge.py:1402-1405, :1865). When `gh pr merge` exits 0, write `merge_requested` before (or regardless of) the post-merge state read, so a failed read never leads the re-run into a second `gh pr merge` or `gh pr ready --undo`. Add a re-run case asserting both calls stay absent. 3. Stop line after a reply-step refusal (adversary, flow.py:1824, :1856 -> remark_round.py:650). Do not print "remark rounds exhausted" when the merge stopped in the reply step of a published round; say the reply step stopped it, and do not list declined threads as open. 4. `_gone` (code review, merge.py:937-946, :989-990): count a thread as gone only when `gh` exited 0 (or a re-read of the PR's thread list confirms the id is missing). A NOT_FOUND on a non-zero exit fails closed. Add tests for checks no test pins today (adversary; each mutation left all 35 tests green): - account kind in "our reply" (merge.py:1015): viewer Bot `svc[bot]`, a User `svc` posts the suffix -> person's comment, no mutation, no merge; - E's per-round hash compare (merged.py:318): changed patch.diff -> P not taken, no merge, Q held; plus "no recorded hash -> not marked"; - thread gone (merge.py:937): set `gone` on T1 -> rc 0, no mutation, `resolved-elsewhere`; - pin-time check (merge.py:1837-1843): make the stub refuse `--match-head-commit` that differs from the head it reports, then move the head after the reply step -> no merge, non-zero; - the smaller ones: `exhausted` listing `replied:<sha>` (remark_round.py:404), the declined-threads-still-open line (flow.py:1780), `_merge_way_out`'s unreadable-state line (flow.py:1699), `end_entry`'s current-round check (remark_round.py:185), `counts_into` in D's right-base check with base != target (merge.py:1440). Not required this round: preserving round 1's `pushed` / `patch_sha256` entries when round 2 opens (T5); publish.json's round_commits stays the audit trail.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human sign-off (issue_923, attempt 5): rebuild against the same brief. Keep one slice (decision 2 stands; size override as in rounds 3-4 — production code ~114 KB, under the 150 KB logic limit). The design held this round; the findings are local fail-open bugs and missing tests, not brief gaps.
  Fix in production code:
  1. Unreadable thread data must hold the merge (reviewer C5, remark_round.py:208, merge.py:1166). A malformed `threads` in remark-round.json today yields "nothing to do", so P merges, the round ends and Q builds with exit 0. Treat it as unreadable: refuse, nothing posted, P and Q held, non-zero.
  2. Keep an accepted merge request when the read after it fails (reviewer C5 / adversary, merge.py:1402-1405, :1865). When `gh pr merge` exits 0, write `merge_requested` before (or regardless of) the post-merge state read, so a failed read never leads the re-run into a second `gh pr merge` or `gh pr ready --undo`. Add a re-run case asserting both calls stay absent.
  3. Stop line after a reply-step refusal (adversary, flow.py:1824, :1856 -> remark_round.py:650). Do not print "remark rounds exhausted" when the merge stopped in the reply step of a published round; say the reply step stopped it, and do not list declined threads as open.
  4. `_gone` (code review, merge.py:937-946, :989-990): count a thread as gone only when `gh` exited 0 (or a re-read of the PR's thread list confirms the id is missing). A NOT_FOUND on a non-zero exit fails closed.
  Add tests for checks no test pins today (adversary; each mutation left all 35 tests green):
  - account kind in "our reply" (merge.py:1015): viewer Bot `svc[bot]`, a User `svc` posts the suffix -> person's comment, no mutation, no merge;
  - E's per-round hash compare (merged.py:318): changed patch.diff -> P not taken, no merge, Q held; plus "no recorded hash -> not marked";
  - thread gone (merge.py:937): set `gone` on T1 -> rc 0, no mutation, `resolved-elsewhere`;
  - pin-time check (merge.py:1837-1843): make the stub refuse `--match-head-commit` that differs from the head it reports, then move the head after the reply step -> no merge, non-zero;
  - the smaller ones: `exhausted` listing `replied:<sha>` (remark_round.py:404), the declined-threads-still-open line (flow.py:1780), `_merge_way_out`'s unreadable-state line (flow.py:1699), `end_entry`'s current-round check (remark_round.py:185), `counts_into` in D's right-base check with base != target (merge.py:1440).
  Not required this round: preserving round 1's `pushed` / `patch_sha256` entries when round 2 opens (T5); publish.json's round_commits stays the audit trail.
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 6 — carry-forward (from the previous attempt)
- Sign-off rationale: Human sign-off (issue_923, attempt 6): rebuild against the same brief. Keep one slice. Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~133 KB of the 240 KB patch (tests ~96 KB, docs ~10 KB). The plan-time items in §6 (round not accepted, held_round exit code, way-out line, merge_requested cells, MERGED at B, host merge rule vs leg f, "merge called twice") are settled in the brief's 2026-11-25 revision and are not build work. Fix in production code: 1. Thread-gone check fails open (reviewer C5, merge.py:930-949 `_still_listed`, merge.py:677/705/973). After a thread read answers NOT_FOUND, the PR's thread list must be read completely and validly before a thread counts as gone. An exit-0 list that carries GraphQL `errors`, lacks `hasNextPage`/page info, or has a node with no id must fail closed: no `resolved-elsewhere`, nothing posted, P not merged, round not ended, Q held, non-zero. Add the three cases as tests asserting the round and Q stay held. 2. Dead-end way-out line for a round bundle (adversary, flow.py:1704-1718, `by_hand`). For an in-round bundle, drop "or merge the PR by hand" (a manual merge never ends the round: `takes()` still needs the marker, flow.py:1967; `_runnable` holds Q, flow.py:837). Name a step that clears the hold (put back the published patch.diff, or set the round's patch_sha256 by hand). Same for the not-marked, other-target and unreadable-patch.diff lines. Extend test_e_a_round_bundle_is_marked_only_for_the_patch_its_round_published to assert the advice text. 3. A person's comment holds P forever (adversary, merge.py:1051, :1268-1272 before :1284). A thread the host shows resolved, with no reply of ours, takes the `resolved-elsewhere` path even when a person commented — the human's resolve is the answer. If a thread is still unresolved, keep the hold, but make the line name a step that works. Add a re-run case (alice comments in T1, operator resolves T1 at the host, re-run → proceeds). Cover leg (v) the same way. 4. Dry run disagrees with the live run (code review, merge.py:1563-1580 `_round_plan` vs :1236-1253). Move per-thread classification into one helper used by both; have `_round_plan` call `_round_commit` and print the refusal it would hit. Add a leg (s) case with an unknown status/verdict and one with disagreeing round-commit records. Optional cleanups (code review): share the fetch-then-contains proof between `_round_on_head` and `_merged_holds`; reuse the publish record read in `_round_replies`. Carry forward settled rulings: thread stays open after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; live merge-queue trial is a rollout decision (decision 8).
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human sign-off (issue_923, attempt 6): rebuild against the same brief. Keep one slice. Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~133 KB of the 240 KB patch (tests ~96 KB, docs ~10 KB). The plan-time items in §6 (round not accepted, held_round exit code, way-out line, merge_requested cells, MERGED at B, host merge rule vs leg f, "merge called twice") are settled in the brief's 2026-11-25 revision and are not build work.
  Fix in production code:
  1. Thread-gone check fails open (reviewer C5, merge.py:930-949 `_still_listed`, merge.py:677/705/973). After a thread read answers NOT_FOUND, the PR's thread list must be read completely and validly before a thread counts as gone. An exit-0 list that carries GraphQL `errors`, lacks `hasNextPage`/page info, or has a node with no id must fail closed: no `resolved-elsewhere`, nothing posted, P not merged, round not ended, Q held, non-zero. Add the three cases as tests asserting the round and Q stay held.
  2. Dead-end way-out line for a round bundle (adversary, flow.py:1704-1718, `by_hand`). For an in-round bundle, drop "or merge the PR by hand" (a manual merge never ends the round: `takes()` still needs the marker, flow.py:1967; `_runnable` holds Q, flow.py:837). Name a step that clears the hold (put back the published patch.diff, or set the round's patch_sha256 by hand). Same for the not-marked, other-target and unreadable-patch.diff lines. Extend test_e_a_round_bundle_is_marked_only_for_the_patch_its_round_published to assert the advice text.
  3. A person's comment holds P forever (adversary, merge.py:1051, :1268-1272 before :1284). A thread the host shows resolved, with no reply of ours, takes the `resolved-elsewhere` path even when a person commented — the human's resolve is the answer. If a thread is still unresolved, keep the hold, but make the line name a step that works. Add a re-run case (alice comments in T1, operator resolves T1 at the host, re-run → proceeds). Cover leg (v) the same way.
  4. Dry run disagrees with the live run (code review, merge.py:1563-1580 `_round_plan` vs :1236-1253). Move per-thread classification into one helper used by both; have `_round_plan` call `_round_commit` and print the refusal it would hit. Add a leg (s) case with an unknown status/verdict and one with disagreeing round-commit records.
  Optional cleanups (code review): share the fetch-then-contains proof between `_round_on_head` and `_merged_holds`; reuse the publish record read in `_round_replies`.
  Carry forward settled rulings: thread stays open after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; live merge-queue trial is a rollout decision (decision 8).
- Full previous attempt preserved in `iteration-v6/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 7 — carry-forward (from the previous attempt)
- Sign-off rationale: Human sign-off (issue_923, attempt 7): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~141 KB of the 258 KB patch (tests ~111 KB, docs ~11 KB), so keep the fixes small. The design held; every finding below is a local bug or a missing test, not a brief gap. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work. Fix in production code: 1. Both records must name the same PR before any host mutation (reviewer C5, merge.py:1228 `_round_replies`; publish.py:699 already refuses this). The reply step reads publish.json but compares only the commit records. With different `pr_url`s at the same commit, the run replied on the original PR, merged the other one, wrote `ended` and built Q while the original PR stayed OPEN. Refuse when publish.json's `pr_url` is not the round's `pr_url`: nothing posted, no merge, round not ended, Q held, non-zero, and a line naming both URLs. Add a test. 2. Reject malformed merge proof (reviewer T5, merge.py:1425 `_merged_holds`/`_round_end`, remark_round.py:190 `end_entry`). A branch name (not a commit sha) in `headRefOid` produced an `ended` entry that `end_entry` cannot read, and sibling S merged without the wave stopping. Validate the merged head as a sha before writing `ended`; otherwise no `ended`, wave stops, non-zero. Add a test. 3. Diagnose an incomplete `merge_requested` entry (reviewer T5, merge.py:1260). An entry holding only `round` suppressed the stale-entry recovery hint; print the hint for any entry that is not fully readable. Add a test. 4. Pin the head under `merge_requires = "required"` too (code review, merge.py:1889, :1983-1991). Human chose the cheap approach: pass `--match-head-commit` set to the head the reply step read (`seen["headRefOid"]`), or re-read the head and run `_contains` once, so a branch rewritten between the reply step and the merge is not merged. The post-merge proof in D stays. Add a test under "required". Add tests for checks no test pins today (adversary): 5. The "not MERGED" guard in `_round_end` (merge.py:1542). Leg: the stub's second `gh pr merge` for P sets the PR CLOSED and exits 0 (`plan[(P, 2)]` closes the PR and returns "queue") → no `ended`, Q not built, non-zero, a line naming CLOSED. A second case: the PR closes during a queued re-run's wait (merge.py:1493 loop exit). 6. Pool and hold bookkeeping (flow.py:3836 `spent += run.spent`; flow.py:1867 `run.rounds.update`, :1892 `run.rounds.add`). Add a case where a round driven at a wave boundary is counted against the waves' pool (a later wave on a tight pool), and assert `holds[P] == "round"` after a refused, a queued and an unproven round. Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8), and it should also try a reply while the `gh` account has a pending (unsubmitted) review on the PR (adversary: `addPullRequestReviewThreadReply`, merge.py:881, sends no `pullRequestReviewId`). C3 overlap cleared by the human.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human sign-off (issue_923, attempt 7): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~141 KB of the 258 KB patch (tests ~111 KB, docs ~11 KB), so keep the fixes small. The design held; every finding below is a local bug or a missing test, not a brief gap. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work.
  Fix in production code:
  1. Both records must name the same PR before any host mutation (reviewer C5, merge.py:1228 `_round_replies`; publish.py:699 already refuses this). The reply step reads publish.json but compares only the commit records. With different `pr_url`s at the same commit, the run replied on the original PR, merged the other one, wrote `ended` and built Q while the original PR stayed OPEN. Refuse when publish.json's `pr_url` is not the round's `pr_url`: nothing posted, no merge, round not ended, Q held, non-zero, and a line naming both URLs. Add a test.
  2. Reject malformed merge proof (reviewer T5, merge.py:1425 `_merged_holds`/`_round_end`, remark_round.py:190 `end_entry`). A branch name (not a commit sha) in `headRefOid` produced an `ended` entry that `end_entry` cannot read, and sibling S merged without the wave stopping. Validate the merged head as a sha before writing `ended`; otherwise no `ended`, wave stops, non-zero. Add a test.
  3. Diagnose an incomplete `merge_requested` entry (reviewer T5, merge.py:1260). An entry holding only `round` suppressed the stale-entry recovery hint; print the hint for any entry that is not fully readable. Add a test.
  4. Pin the head under `merge_requires = "required"` too (code review, merge.py:1889, :1983-1991). Human chose the cheap approach: pass `--match-head-commit` set to the head the reply step read (`seen["headRefOid"]`), or re-read the head and run `_contains` once, so a branch rewritten between the reply step and the merge is not merged. The post-merge proof in D stays. Add a test under "required".
  Add tests for checks no test pins today (adversary):
  5. The "not MERGED" guard in `_round_end` (merge.py:1542). Leg: the stub's second `gh pr merge` for P sets the PR CLOSED and exits 0 (`plan[(P, 2)]` closes the PR and returns "queue") → no `ended`, Q not built, non-zero, a line naming CLOSED. A second case: the PR closes during a queued re-run's wait (merge.py:1493 loop exit).
  6. Pool and hold bookkeeping (flow.py:3836 `spent += run.spent`; flow.py:1867 `run.rounds.update`, :1892 `run.rounds.add`). Add a case where a round driven at a wave boundary is counted against the waves' pool (a later wave on a tight pool), and assert `holds[P] == "round"` after a refused, a queued and an unproven round.
  Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8), and it should also try a reply while the `gh` account has a pending (unsubmitted) review on the PR (adversary: `addPullRequestReviewThreadReply`, merge.py:881, sends no `pullRequestReviewId`). C3 overlap cleared by the human.
- Full previous attempt preserved in `iteration-v7/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 8 — carry-forward (from the previous attempt)
- Sign-off rationale: Human sign-off (issue_923, attempt 8): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~146 KB of the 274 KB patch (tests ~122 KB, docs ~12 KB), so keep the fixes tight. The design held; the findings are local fail-open bugs and missing tests, not brief gaps. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work. Fix in production code: 1. Bind each addressed thread to the authorized PR before any mutation (reviewer C5, merge.py:1035, :1378). With both PR records naming P, a round whose addressed thread key pointed at T4 (a bot thread on sibling S) replied to and resolved T4, left T1 open, wrote P's `ended` and built Q with exit 0. Use host evidence (the thread's PR from the host read) to prove the thread belongs to P's PR; otherwise refuse: nothing posted, no merge, round not ended, Q held, non-zero, a line naming the thread and both PRs. Add a regression test. 2. Validate a persisted `ended` entry on read (reviewer T5, remark_round.py:181, merged.py:122, merge.py:1595). An `ended` holding only `round`, `head` and `base` (no date) was taken as valid, and Q built from `main` while P's round had merged into `release`. Treat any entry that is not complete and readable as not ended: dependents held, non-zero. Extend the wrong-base test (test_merge_remark_round_resolve.py:1386) with the incomplete-entry case. Add tests for checks no test pins today (adversary; each planted bug left 57/57 green): 3. Exact-suffix rule for "our reply" (merge.py:1057, `body.endswith(suffix)`): a leg where the viewer's comment holds ` (addressed in <sha>)` mid-body → person's comment: no mutation, no merge, the person-hold line. 4. `merge_requested` kept beside `ended` after a wait across runs (merge.py:1601): a re-run with `merge_requested` set, PR OPEN at first and MERGED after one `_sleep` → assert both `ended` and `merge_requested`. 5. If cheap: a `resolved:<other sha>` status goes to the default rule (merge.py:1176); threads are walked in thread-id order (remark_round.py:249). Optional cleanups (code review, not required): share the fetch-then-contains proof between `_round_on_head` and `_merged_holds`; one shared preflight for `_round_replies` / `_round_plan`; pass the publish record into `_merged_holds`. Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8). Add to its checklist: a reply while the `gh` account has a pending review, and a run with a GitHub App installation token (does `viewer { login __typename }` work?).
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human sign-off (issue_923, attempt 8): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~146 KB of the 274 KB patch (tests ~122 KB, docs ~12 KB), so keep the fixes tight. The design held; the findings are local fail-open bugs and missing tests, not brief gaps. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work.
  Fix in production code:
  1. Bind each addressed thread to the authorized PR before any mutation (reviewer C5, merge.py:1035, :1378). With both PR records naming P, a round whose addressed thread key pointed at T4 (a bot thread on sibling S) replied to and resolved T4, left T1 open, wrote P's `ended` and built Q with exit 0. Use host evidence (the thread's PR from the host read) to prove the thread belongs to P's PR; otherwise refuse: nothing posted, no merge, round not ended, Q held, non-zero, a line naming the thread and both PRs. Add a regression test.
  2. Validate a persisted `ended` entry on read (reviewer T5, remark_round.py:181, merged.py:122, merge.py:1595). An `ended` holding only `round`, `head` and `base` (no date) was taken as valid, and Q built from `main` while P's round had merged into `release`. Treat any entry that is not complete and readable as not ended: dependents held, non-zero. Extend the wrong-base test (test_merge_remark_round_resolve.py:1386) with the incomplete-entry case.
  Add tests for checks no test pins today (adversary; each planted bug left 57/57 green):
  3. Exact-suffix rule for "our reply" (merge.py:1057, `body.endswith(suffix)`): a leg where the viewer's comment holds ` (addressed in <sha>)` mid-body → person's comment: no mutation, no merge, the person-hold line.
  4. `merge_requested` kept beside `ended` after a wait across runs (merge.py:1601): a re-run with `merge_requested` set, PR OPEN at first and MERGED after one `_sleep` → assert both `ended` and `merge_requested`.
  5. If cheap: a `resolved:<other sha>` status goes to the default rule (merge.py:1176); threads are walked in thread-id order (remark_round.py:249).
  Optional cleanups (code review, not required): share the fetch-then-contains proof between `_round_on_head` and `_merged_holds`; one shared preflight for `_round_replies` / `_round_plan`; pass the publish record into `_merged_holds`.
  Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8). Add to its checklist: a reply while the `gh` account has a pending review, and a run with a GitHub App installation token (does `viewer { login __typename }` work?).
- Full previous attempt preserved in `iteration-v8/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 9 — carry-forward (from the previous attempt)
- Sign-off rationale: Human sign-off (issue_923, attempt 9): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~147 KB (146,969 bytes) of the 290 KB patch, so keep the fixes tight. The design held; the findings are one fail-open bug and two local gaps, not brief gaps. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work. Fix in production code: 1. Check the `ended` entry's base, not just its shape (reviewer C5 + adversary, remark_round.py:182-189 `end_entry`, merged.py:118-139 `merged_into`). A complete, well-formed `ended` entry whose `base` is not the dependent's target base (e.g. the entry and the host say `release`, publish.json says `main`) still released Q: the retry built Q from `main` and exited 0. Every reader that treats the round as ended must compare `end["base"]` with the bundle's target base (`publish._resolve_target`) and the base the dependent counts into; on a mismatch, treat the round as not ended: Q held, non-zero, a line naming both bases. Add the case to the wrong-base test (test_merge_remark_round_resolve.py:1402-1429). 2. Empty thread PR URL crashes the reply step (adversary, merge.py:1342 with :1370-1371). The binding check tests `where.get("on")` for truth, so `{"on": ""}` passes and the loop raises `KeyError: 'resolved'`. Test for presence (`if "on" in where:`) so it fails closed with the other-PR line, before any mutation. Add a test where the host returns `pullRequest.url` as "". Add a test for a check no test pins today: 3. Queued no-change retry with the publisher's own hash (reviewer T5, test_merge_remark_round_resolve.py:1321, publish.py:737). All tests stayed green with the five no-change hash writes suppressed; without the hand-seeded hash, Q stayed held after the queued PR landed. Drive leg (n) / the queued no-change retry from the hash the publisher writes, not one the test seeds, so suppressing those writes turns it red. Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8). Its checklist: a merge queue, a reply while the `gh` account has a pending review (and whether the de-dup read counts an unsubmitted pending reply as ours; if so, count only SUBMITTED comments), and a run with a GitHub App installation token (`viewer { login __typename }`). Optional cleanups (code review, not required): one shared preflight for `_round_replies` / `_round_plan`; a `_host(pr_url)` helper; reuse `_judge`'s "done" rule on the queued path; "or the repo was renamed" in the other-PR line; dry-run wording in `_reply_stopped`.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human sign-off (issue_923, attempt 9): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is ~147 KB (146,969 bytes) of the 290 KB patch, so keep the fixes tight. The design held; the findings are one fail-open bug and two local gaps, not brief gaps. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work.
  Fix in production code:
  1. Check the `ended` entry's base, not just its shape (reviewer C5 + adversary, remark_round.py:182-189 `end_entry`, merged.py:118-139 `merged_into`). A complete, well-formed `ended` entry whose `base` is not the dependent's target base (e.g. the entry and the host say `release`, publish.json says `main`) still released Q: the retry built Q from `main` and exited 0. Every reader that treats the round as ended must compare `end["base"]` with the bundle's target base (`publish._resolve_target`) and the base the dependent counts into; on a mismatch, treat the round as not ended: Q held, non-zero, a line naming both bases. Add the case to the wrong-base test (test_merge_remark_round_resolve.py:1402-1429).
  2. Empty thread PR URL crashes the reply step (adversary, merge.py:1342 with :1370-1371). The binding check tests `where.get("on")` for truth, so `{"on": ""}` passes and the loop raises `KeyError: 'resolved'`. Test for presence (`if "on" in where:`) so it fails closed with the other-PR line, before any mutation. Add a test where the host returns `pullRequest.url` as "".
  Add a test for a check no test pins today:
  3. Queued no-change retry with the publisher's own hash (reviewer T5, test_merge_remark_round_resolve.py:1321, publish.py:737). All tests stayed green with the five no-change hash writes suppressed; without the hand-seeded hash, Q stayed held after the queued PR landed. Drive leg (n) / the queued no-change retry from the hash the publisher writes, not one the test seeds, so suppressing those writes turns it red.
  Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8). Its checklist: a merge queue, a reply while the `gh` account has a pending review (and whether the de-dup read counts an unsubmitted pending reply as ours; if so, count only SUBMITTED comments), and a run with a GitHub App installation token (`viewer { login __typename }`).
  Optional cleanups (code review, not required): one shared preflight for `_round_replies` / `_round_plan`; a `_host(pr_url)` helper; reuse `_judge`'s "done" rule on the queued path; "or the repo was renamed" in the other-PR line; dry-run wording in `_reply_stopped`.
- Full previous attempt preserved in `iteration-v9/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 10 — carry-forward (from the previous attempt)
- Sign-off rationale: Human sign-off (issue_923, attempt 10): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is 148,945 bytes of the 298 KB patch, so about 1 KB is left: keep the fixes minimal and do not refactor. The design held; the findings are one fail-open bug, one fail-closed crash and three missing tests, not brief gaps. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work. Fix in production code: 1. Bind a recorded end to the PR it proves (reviewer C5, remark_round.py:181 `end_entry`, merged.py:131 `merged_into`). With a complete, well-formed current-round `ended` entry, the round's `pr_url` at PR 50 and publish.json's `pr_url` at PR 51 (host: 50 OPEN, 51 MERGED), `flow.flow_ids([Q])` read PR 51, built Q and exited 0 while P's round PR stayed OPEN. Every reader that treats the round as ended must check that the round's PR and publish.json's PR agree (as the reply step already does since attempt 7); on a mismatch, treat the round as not ended: Q held, non-zero, a line naming both URLs. Extend the two-PR regression (test_merge_remark_round_resolve.py:1947) to a persisted end. 2. Queued retry crashes on a malformed thread status (reviewer T5, merge.py:1294). With a current `merge_requested` entry, the PR OPEN and T1's status `[]`, the retry raised an unhashable-list TypeError before its first poll and left Q held even though P would land on that poll. Treat an unreadable status as "not done" without crashing, so the retry still polls, without posting, a second `gh pr merge`, or `gh pr ready --undo`. Extend the queued retry fixture (test_merge_remark_round_resolve.py:1215). Add tests for three guards no test pins (adversary; production code is right, no production change): 3. merged.py:320-321 `marked_for_merge`: an unreadable patch.diff (EACCES or a directory) must not count as an empty no-change patch. 4. merged.py:129 `merged_into`: an ended no-change round on org/a @ main must not release a dependent targeting org/b @ main. 5. merge.py:1267-1268: a pr_url with no host is refused, nothing posted (the brief's Cases row). New ruling (human, attempt 10): once a thread is declined or resolved (resolved:<sha>, resolved-elsewhere, or resolved at the host), later comments in it, including a person's, are ignored and do not hold the merge. Current behaviour is correct; do not add reads for those threads. Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8), covering a merge queue, a reply while the `gh` account has a pending review, and a GitHub App installation token. C3 overlap cleared by the human. Optional cleanups are out of scope this round (size).
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human sign-off (issue_923, attempt 10): rebuild against the same brief. Keep one slice (decision 2 stands). Size rule (standing): keep iterating with iterate-do until production code logic goes beyond 150 KB; this round it is 148,945 bytes of the 298 KB patch, so about 1 KB is left: keep the fixes minimal and do not refactor. The design held; the findings are one fail-open bug, one fail-closed crash and three missing tests, not brief gaps. The plan-time §6 items are settled in the brief's 2026-11-25 revision and are not build work.
  Fix in production code:
  1. Bind a recorded end to the PR it proves (reviewer C5, remark_round.py:181 `end_entry`, merged.py:131 `merged_into`). With a complete, well-formed current-round `ended` entry, the round's `pr_url` at PR 50 and publish.json's `pr_url` at PR 51 (host: 50 OPEN, 51 MERGED), `flow.flow_ids([Q])` read PR 51, built Q and exited 0 while P's round PR stayed OPEN. Every reader that treats the round as ended must check that the round's PR and publish.json's PR agree (as the reply step already does since attempt 7); on a mismatch, treat the round as not ended: Q held, non-zero, a line naming both URLs. Extend the two-PR regression (test_merge_remark_round_resolve.py:1947) to a persisted end.
  2. Queued retry crashes on a malformed thread status (reviewer T5, merge.py:1294). With a current `merge_requested` entry, the PR OPEN and T1's status `[]`, the retry raised an unhashable-list TypeError before its first poll and left Q held even though P would land on that poll. Treat an unreadable status as "not done" without crashing, so the retry still polls, without posting, a second `gh pr merge`, or `gh pr ready --undo`. Extend the queued retry fixture (test_merge_remark_round_resolve.py:1215).
  Add tests for three guards no test pins (adversary; production code is right, no production change):
  3. merged.py:320-321 `marked_for_merge`: an unreadable patch.diff (EACCES or a directory) must not count as an empty no-change patch.
  4. merged.py:129 `merged_into`: an ended no-change round on org/a @ main must not release a dependent targeting org/b @ main.
  5. merge.py:1267-1268: a pr_url with no host is refused, nothing posted (the brief's Cases row).
  New ruling (human, attempt 10): once a thread is declined or resolved (resolved:<sha>, resolved-elsewhere, or resolved at the host), later comments in it, including a person's, are ignored and do not hold the merge. Current behaviour is correct; do not add reads for those threads.
  Carry forward settled rulings: the thread stays `open` after a failed reply; the round's sign-off on the reply plan authorizes reply, resolve and merge with no pause; the live merge-queue trial is a rollout step (decision 8), covering a merge queue, a reply while the `gh` account has a pending review, and a GitHub App installation token. C3 overlap cleared by the human.
  Optional cleanups are out of scope this round (size).
- Full previous attempt preserved in `iteration-v10/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
