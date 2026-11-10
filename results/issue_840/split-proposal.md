<!-- pdca:split-proposal v1 -->
# Split proposal — issue 840

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

This is not inherited size. The three `Conflicts with:` entries (843, 844, 782) are not
siblings under #547; they are real overlaps in `flow.py`, `publish.py`, `worktree.py` and
`drift.py`. The size comes from #840's own scope, and three build attempts
(`iteration-v1/` … `iteration-v3/`) have already failed on it. The v3 sign-off asked for
this split.

The brief describes one pipeline, but it has three stages. Each one changes a different
thing in the world, and each can stop cleanly and leave the system in a state a human can
work with:

1. **Open and build the round, up to sign-off.** This covers the trigger, the
   collaborator filter, the reopen and archive, `remark-round.json`, the carry-forward
   into `brief.md`, the `pinned_head` base for the worktree, gates and `drift`, the
   addressed rule, the needs-human hold, and the SUMMARY reply-plan section that T4
   checks. Nothing outside the bundle changes yet. All writes are local, and the PR is
   untouched.
2. **Publish the accepted round onto the PR branch.** This covers the round publish
   path, the head guard, the intent record and recovery, the non-fast-forward → head-moved
   handling, the fresh round on a moved head, and `round_commits`. It is the first
   stage that changes the remote: one plain push.
3. **Reply, resolve and merge.** This covers the GraphQL reply/resolve mutations, the
   paged de-duplication, the check that the PR head contains the round commit, recording
   `declined`, and re-running `merge_wave` so the wave continues. Its external side
   effects are comments and resolved threads on someone else's review.

Most of the defects that attempts 1–3 reproduced fall in stages 2 and 3 (publish recovery,
head-moved, duplicate replies). Mixing them with the stage-1 reopen logic is what kept each
attempt too big to get right. Each stage has its own legs from the original success
criterion, so each child keeps a real red→green test.

Two children (1 | 2+3) would also work. But stage 2+3 would still carry legs 4, 5, e, f
and g plus five of the reproduced defects, which is about the size that failed three
times. Three children cost one more cycle and buy two slices that can actually be built.
If the human prefers two, merge child-2 and child-3 and keep child-1 as written.

## Wave sketch

This is a straight stack: **child-1 → child-2 → child-3**, one child per wave. None of
them can run in parallel.

- **child-2 depends on child-1.** It publishes a round that only child-1 can produce:
  `remark-round.json`, `pinned_head`, and a `patch.diff` that is a delta against
  `pinned_head`. Its head-moved path also re-enters child-1's reopen to open a fresh round.
- **child-3 depends on child-2.** It replies with the round commit sha (from
  `round_commits`) and checks that the PR head contains that commit. That commit exists
  only after child-2's publish.
- They would conflict anyway: all three edit `flow.py`'s merge branch
  (`flow.py:3471-3477`) and `remark-round.json`'s schema. The `Depends on:` edges already
  keep them in separate waves, so no `Conflicts with:` between them is needed.

External edges: each child keeps the parent's 843 / 844 / 782 conflicts. All three touch
`flow.py`'s wave boundary or accept path. child-1 also touches `worktree.py` / `drift.py`
(844), and child-2 touches `publish.py` (843, 844, and 782's `publish.cut_base`).

Each child ships with `[driver].remark_rounds` defaulting to 0, so a partly landed stack
never changes behaviour for anyone who has not turned it on. Before child-3 lands, a run
with the knob on stops at a defined line, never at an undefined state.

<!-- pdca:child child-1 -->
- **Slug:** merge-mode-remark-round-open-and-build
- **Kind:** enhancement
- **Tracker:** child of #840 (child of #547)
- **Defect / goal:** After 838, a merge-mode PR blocked by review remarks stops the run with the remarks in `merge-remarks.json`, and the fix has to be made by hand outside the bundle. Goal (first stage): behind a new knob `[driver].remark_rounds` (default **0**), a refusal whose `merge-remarks.json` lists collaborator threads reopens the accepted bundle P as a **remark round**, rebuilds it on the PR's own head, and stops at AWAITING_SIGNOFF with a reply plan the human can see and T4 has checked. This child does not push, reply, resolve or merge. After an `accept` on a round, the run stops with one line: `remark round <N> for <pr_url> accepted; round publish not available yet — apply patch.diff to <branch> by hand`. The run exits non-zero, and a re-run does not open another round for the same threads. Until child-2 lands, `publish.publish` refuses any bundle with a live `remark-round.json` with that same line, pushing nothing: the ordinary path would cut a fresh branch off base and `--force-with-lease` a delta-only patch over the PR (`publish.py:314-321`).
- **Design (binding, from #840):**
  - **Trigger:** in `flow._drive_and_act`'s merge branch (`flow.py:3471-3477`), when `merge_wave` returns non-zero and a bundle P of the wave has a fresh `merge-remarks.json` whose `threads` is a non-empty list, `remark_rounds` exceeds the rounds recorded for P, and at least one **eligible** thread id is still `open` (not yet recorded in P's round record), open a round instead of stopping. `threads: []` / `null` → no round; the run stops as 838 leaves it.
  - **Eligibility (Plan decision 1):** the thread query (`merge.py:540-555`) gains `authorAssociation`. Only threads whose first comment is OWNER / MEMBER / COLLABORATOR are eligible. Others are listed in the stop line and in `remark-round.json` as `ignored: non-collaborator`. Their body never reaches `brief.md`, and they never trigger a round on their own.
  - **Reopen:** run the same pre-archive steps iterate-do runs (`_retire_cleared_deferrals`, `_carry_plan_advisory_ticks`), then `driver._archive_iteration(include_brief=False)` (`driver.py:135-137`; helpers at `:318`, `:344`, `:457`). This archives SUMMARY.md (§9 still `accepted`), patch.diff, check-*, gate-logs and merge-remarks.json. **Only after the archive succeeds** write `remark-round.json` (new, in `state.CYCLE_EVIDENCE_ONLY`, `state.py:183`): `{rounds, pr_url, branch, pinned_head, threads: {<id>: {path, line, author, status: "open" | "ignored: non-collaborator"}}}`. If the archive fails, no live round record is left behind. Append `## Remark round N — carry-forward` to `brief.md` through the `_carry_forward_into_brief` channel (`driver.py:369`), with each eligible thread's id, path:line, author, url and body, plus the instruction to write `remark-responses.json`. P reads PLANNED and is re-driven through `_drive_wave` in the same wave iteration. `driver.advance` is unchanged; COMPLETE stays terminal for it.
  - **Build base:** a new first rung in `worktree._target` (`worktree.py:76-100`) for a bundle with a live `remark-round.json` returns `pinned_head` (the sha fetched from origin when the round opened) as the Do worktree's base. Every `_target` caller (`worktree.py:144`, `:185`, `:243`, `:313`, `:358`, `:617`) picks it up. Base-verifying gates get `PDCA_BASE=origin/<branch>` exactly as the `onto` rung does (`gates.py:532-565`: a `<remote>/<branch>` ref, used as-is), so the shipped verifier contract (`run-verify.sh` header, `engine/README.md`, `pdca.toml.jinja`, planner prompt) is unchanged (Plan decision 4). Before that gate runs, the driver fetches the branch and fails the gate with a line containing "PR head moved" naming both shas if `origin/<branch>` is not `pinned_head`, so tested-against == built-on.
  - **`drift` (Plan decision 3):** for a round bundle, `drift` checks the whole contribution (target base + `iteration-v*/patch.diff` in order + `patch.diff`) against the current target base. It never fetches the PR branch.
  - **`patch.diff` after a round** is the DELTA against `pinned_head`.
  - **Addressed rule:** the builder writes `remark-responses.json` (new, in `DOWNSTREAM_OF_BRIEF`, `state.py:121`): `{<id>: {"addressed": bool, "reply": "<one line>"}}`. A thread is *addressed* iff `addressed: true` AND the round's `patch.diff` touches the thread's `path`. It is **held** (never addressed this round) iff a §6 row raised in THIS round's Check names the thread id or its exact `path:line` (±0). The standing Validation row and rows carried from earlier attempts never hold a thread. Everything else is `declined`. This child computes the verdict and records it, but acts on nothing.
  - **Reply plan (Plan decision 2):** the round's SUMMARY.md gets a section listing each eligible thread's id, path:line, the verdict (addressed / held / declined), and the exact reply text. T4 checks the reply texts the same way it checks the commit message and PR body.
  - **Caps:** `remark_rounds` is the only cap on rounds, counted in `remark-round.json`. `auto-iterate.json` / `max_auto_iters` are untouched. `remark_rounds` rejects non-integers (`1.9`, `"2"`) with a config error.
- **Success criterion:** On `StackFoldGit` (`template/tests/test_integrate_stack_bases.py`) with `gh` stubbed (PR state, rollup, 838's `mergeStateStatus` / `reviewThreads` reads, now with `authorAssociation`), builder/reviewer/sign-off leaves stubbed, `wave_mode = "merge"`, run through `flow.flow_ids`, P in a non-final wave blocked by collaborator threads T1 (`a.py:12`) and T2 (`b.py:3`) and a non-collaborator thread T9, `remark_rounds = 1`:
  (1) after `merge_wave`'s refusal: `iteration-v1/` holds SUMMARY.md (§9 `accepted`), patch.diff and merge-remarks.json; `remark-round.json` has `rounds: 1`, `pinned_head` = the stubbed PR head, T1/T2 `open`, T9 `ignored: non-collaborator`; `brief.md` ends with `## Remark round 1 — carry-forward` naming T1 and T2 with path:line, and T9's body appears nowhere in it; `state.state(P)` is PLANNED; the stub builder is invoked once;
  (2) the builder worktree HEAD is `pinned_head`; the per-fix verifier's env carries `PDCA_BASE=origin/<P's branch>` and that ref resolves to `pinned_head`; with the stub moving the branch tip before Check, the gate fails with "PR head moved" naming both shas; `drift` checks base + `iteration-v1/patch.diff` + `patch.diff` against the target base, and no fetch of the PR branch is recorded;
  (3) P reaches AWAITING_SIGNOFF; SUMMARY.md has the reply-plan section with T1 `addressed` (responses mark T1 addressed, delta touches `a.py`) and T2 `declined`; no `gh pr merge`, no GraphQL mutation and no push is recorded;
  (4) after the stub `accept`: the run exits non-zero with the "round publish not available yet" line naming the PR, and nothing is pushed; a re-run opens no second round.
  Legs: (a) `remark_rounds = 0` / unset → the run stops exactly as 838 leaves it (no archive, no builder call); (b) with `remark_rounds = 1` already used → no round, and the stop line contains "remark rounds exhausted" naming the PR and the open threads; (c) a round leaves `auto-iterate.json` absent/unchanged, and `cfg.auto_iterate` off does not prevent it; (d) a §6 row raised this round naming `a.py:12` holds T1 even with `addressed: true`; a carried-over row or the Validation row does not, and a row naming only the basename `a.py` does not; (e) `addressed: true` on T1 with a delta that does not touch `a.py` → `declined`; (f) `threads: []` / `null` → no round; (g) a failed archive (stubbed) → no `remark-round.json` is written; (h) §6 rows the human cleared before the reopen stay cleared in the round's SUMMARY.md; (i) `remark_rounds = 1.9` and `"2"` → config error; (j) dry run, `--no-publish` and `wave_mode = "stack"` → no round; (k) T4 fails a reply text that breaks its rules; (m) after the round's accept, `pdca publish P` and a re-run's publish loop both refuse with the "round publish not available yet" line, and no push, no `gh pr create` and no branch cut is recorded; (l) `test_merge.py`, `test_merge_review_remarks.py` and the flow suites stay green, and the root suites (`python3 -m unittest discover -s tests`, needs copier) stay green because `pdca.toml.jinja` changes.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** n/a — new functionality. Today `merge_wave`'s refusal stops the run (`flow.py:3473-3477`) and nothing rebuilds on a PR head.
- **Falsifiability:** RED offline: after 838's refusal no `iteration-v1/` appears, `state.state(P)` stays COMPLETE, the builder is never called, and `worktree._target` never returns the PR head.
- **Scope (one logical fix) / out of scope:** `flow.py` trigger and re-drive (`:3471-3477`), plus the post-accept stop line for a round; reopen/archive/record/carry-forward reusing `driver.py` helpers; `state.py` names (`remark-round.json` in `CYCLE_EVIDENCE_ONLY`, `remark-responses.json` in `DOWNSTREAM_OF_BRIEF`); the `authorAssociation` read in `merge.py:540-555`; the `pinned_head` rung in `worktree.py`, the round rung in `gates.py` (`PDCA_BASE=origin/<branch>` plus the head check) and the round base in `drift.py`; the addressed/held/declined rule and the SUMMARY reply-plan section with its T4 check; the round refusal at the top of `publish.publish` (`publish.py:120`, before the `Onto branch` dispatch at `:225`); `[driver].remark_rounds` in `config.py` (default 0, integer-only) with its comment in `template/pdca.toml.jinja`; and the `docs/07-crosscutting.md` merge-mode bullet (:969 onward) covering the round, what `patch.diff` means after one, and the cap. / Out of scope: pushing the round commit (child-2); replying, resolving, merging after a round (child-3); detecting remarks (838); stranded PRs (839); stack mode; the final wave's PR; an iteration column in `pdca status`.
- **External dependencies:** none — `gh` is stubbed and the git fixture is local.
- **Test file:** `template/tests/test_merge_remark_round_open.py` (new). Import only modules (`from pdca_harness import cli, config, driver, flow, merge, state, worktree, drift, gates`), never a symbol the change adds. Load `StackFoldGit` by path as `test_flow_same_wave_conflict.py:36-39` does.
- **Citations expected:** path:line on main for every change; peers `flow.py:3471-3477`, `driver.py:135-137`, `:369`, `state.py:121`, `:183`, `worktree.py:76-100`, `gates.py:532-565`, `drift._resolve_base`, `drift.py:49-72`, `merge.py:540-555`, 838's `_remarks_block` (`merge.py:639`), `brief.onto_branch` (`brief.py:292`).
- **Surfaces:** data
- **Difficulty:** high
- **Disposition hint:** new-feature
- **Ordering note:** Outside this split, conflicts with 843, 844 and 782 (`flow.py` wave boundary, `worktree.py` / `drift.py` bases); added to `Conflicts with:` after accept.
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
- **Slug:** merge-mode-remark-round-publish
- **Kind:** enhancement
- **Tracker:** child of #840 (child of #547)
- **Defect / goal:** After child-1, an accepted remark round stops with "round publish not available yet" and the fix has to be applied to the PR branch by hand. Goal: publish the accepted round's delta as one signed commit on the PR's existing branch, safely and recoverably, so the bundle's contribution matches the PR again. After a successful round publish (and until child-3 lands), the run stops with one line: `round commit <sha> pushed to <pr_url>; reply to / resolve the addressed threads, then re-run`. A re-run after the threads are resolved merges through the ordinary `merge_wave` path. Threads already covered by a pushed round commit are recorded `pushed:<sha>` and never re-trigger a round.
- **Design (binding, from #840):**
  - A new path in `publish.publish`, dispatched on a live `remark-round.json` BEFORE the `Onto branch` dispatch (`publish.py:225`). It fetches, and refuses with nothing pushed if `origin/<branch>` is not at `pinned_head` (the `_publish_stacked` guard, `publish._publish_stacked`, `publish.py:472`: "tested-against == committed-onto == pushed-to"). Then it checks out the branch at `pinned_head`, applies `patch.diff`, makes one signed commit, and does a **plain push** (never `--force-with-lease`, see `publish.py:314-321`). `publish.json` keeps `mode: "new-pr"`, `pr_url`, `base`, `repo` and gains `round_commits: [<sha>]`. It never writes `mode: "stacked"`, which `_merge_one` refuses (`merge.py:789-800`). The commit message and PR texts are re-drafted and T4-gated like any publish. The flow calls it explicitly, because the publish loop (`to_publish`, `flow.py:3427`) skips P as already published.
  - **Intent record:** write the round commit sha to `remark-round.json` before pushing. On re-run, accept an `origin/<branch>` tip whose parent is `pinned_head` and whose tree equals `pinned_head` + `patch.diff` as already pushed, and finish the record without pushing again.
  - **Non-fast-forward:** a rejected push re-reads the tip and returns the head-moved result, not a generic failure.
  - **Head moved:** with budget left, the head-moved result opens a fresh round on the new head through child-1's reopen. This works both from the in-wave path and from the ordinary publish loop. The fresh round's carry-forward says the archived delta never reached the PR and must be redone. With no budget left, the stop line names both shas and gives a recovery that works: "raise `remark_rounds` and re-run" really opens the round on the new head. No stop line suggests `pdca publish` where it cannot succeed.
  - **Merge marker:** after the push, rewrite the merge marker `merge_eligible_patch` in `publish.json` (`merged.MARKED_PATCH`, `merged.py:51`; written today at `merge.py:827`) for the round's `patch.diff` (the hash `merged.marked_for_this_patch` compares, `merged.py:250`; `patch_hash` at `:241`), in the same record write as `round_commits`. Without it a re-run's `_merge_prereqs` / `merge_wave` holds P as "not marked for this patch" (`flow.py:1647`, `:1723`). This child replaces child-1's publish refusal with the round publish.
  - The bundle's contribution = `iteration-v*/patch.diff` in order + `patch.diff`.
- **Success criterion:** On `StackFoldGit` with `gh` stubbed, leaves stubbed, `wave_mode = "merge"`, P blocked by T1 (`a.py:12`) and T2 (`b.py:3`), `remark_rounds = 1`, run through `flow.flow_ids` to the round's `accept`:
  (1) exactly one new commit on `origin/<P's branch>`, whose parent is `pinned_head`, pushed without force; `gh pr create` is not called; `publish.json` has `mode: "new-pr"`, the same `pr_url`, and `round_commits` = [that sha]; the branch tree equals base + `iteration-v1/patch.diff` + `patch.diff`;
  (2) the run stops with the "round commit … pushed" line naming the sha and PR; no GraphQL mutation and no `gh pr merge` is recorded; `remark-round.json` reads T1 and T2 `pushed:<sha>`;
  (3) `merged.marked_for_this_patch(P, publish.json)` is true for the round's `patch.diff`; with the stub now reporting no open threads, a re-run calls `gh pr merge` once for P and opens no round.
  Legs: (a) `origin/<branch>` moved past `pinned_head` before publish → refusal, nothing pushed, the line names both shas; with budget left a fresh round opens on the new head and its carry-forward says the earlier delta must be redone; with no budget the line says to raise `remark_rounds` and re-run, and a test that does exactly that sees the round open; (b) a push rejected as non-fast-forward → the head-moved result, not a generic error; (c) the push succeeds but the record write fails (stubbed) → the re-run sees the tip (parent `pinned_head`, tree matches), pushes nothing, and completes the record; (d) a tip whose parent is `pinned_head` but whose tree does not match → refusal, nothing pushed; (e) no stop line in any of these legs contains `pdca publish`; (f) `test_publish*.py`, `test_merge.py`, `test_merge_review_remarks.py`, the flow suites and child-1's test stay green.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** n/a — new functionality. With child-1 on main, an accepted round stops with "round publish not available yet" and nothing reaches the PR branch.
- **Falsifiability:** RED offline: after the round's accept, no commit appears on `origin/<branch>` and `publish.json` has no `round_commits`.
- **Scope (one logical fix) / out of scope:** the round publish path in `publish.py` (dispatch before `:225`, head guard, intent record, plain push, `round_commits`); the explicit round-publish call, the post-push stop line and the head-moved → fresh-round wiring in `flow.py` (in-wave and publish-loop); the `pushed:<sha>` status in `remark-round.json` and its effect on the trigger; the merge-marker rewrite for the round's patch; and the `docs/07-crosscutting.md` sentence on how a round's commit lands on the PR. / Out of scope: replying to or resolving threads, and the automatic merge re-run (child-3); the round build itself (child-1); reconciling a branch someone else pushed to, beyond the head-moved refusal.
- **External dependencies:** none — `gh` is stubbed and the git fixture is local.
- **Test file:** `template/tests/test_merge_remark_round_publish.py` (new). Import only modules (`from pdca_harness import cli, driver, flow, merge, publish, state`), never a symbol the change adds.
- **Citations expected:** path:line on main for every change; peers `publish.py:225`, `:314-321`, `:472` (`_publish_stacked`), `flow.py:3427`, `:3471-3477`, `:1647`, `:1723`, `merge.py:789-800`, `merged.py:241-257`, and child-1's reopen entry point and publish refusal.
- **Surfaces:** data
- **Difficulty:** high
- **Disposition hint:** new-feature
- **Depends on:** child-1
- **Ordering note:** `Depends on: child-1` — it publishes the round child-1 builds. Outside this split, conflicts with 843, 844 and 782 (`publish.py`, `flow.py` publish loop); added to `Conflicts with:` after accept.
<!-- pdca:end child-2 -->

<!-- pdca:child child-3 -->
- **Slug:** merge-mode-remark-round-reply-resolve-merge
- **Kind:** enhancement
- **Tracker:** child of #840 (child of #547)
- **Defect / goal:** After child-2, a published remark round stops with "reply to / resolve the addressed threads, then re-run", and a human has to answer each review thread by hand. Goal: for the threads child-1's rule marked *addressed*, post one reply naming the round commit and resolve the thread. Record the rest as `declined`. Then re-run `merge_wave` so P merges and the wave continues. Afterwards the bundle alone answers "what changed on this PR after Check, and why".
- **Design (binding, from #840):**
  - **Before any call:** verify the PR's current head contains the accepted round commit (`round_commits`); refuse otherwise, with nothing posted.
  - For each addressed thread (child-1's rule: `addressed: true` AND the delta touches `path` AND not held by a this-round §6 row), use the exact reply text shown in SUMMARY.md. Make one GraphQL `addPullRequestReviewThreadReply` naming the round commit sha, then one `resolveReviewThread`, through `gh api graphql` with the host taken from `pr_url` as 838 does. Write each step to `remark-round.json` (`replied:<sha>`, then `resolved:<sha>`) before the next call.
  - **De-duplication:** before replying, page the thread's whole comment connection for a reply naming the sha. If one exists (posted remotely but not recorded locally), record `replied:<sha>` and do not post again. If absence cannot be proven (a paging error), refuse rather than post.
  - Unaddressed and held threads get neither call and are recorded `declined`; they never re-trigger a round. `ignored: non-collaborator` threads are never touched.
  - Then re-run `merge_wave` over the wave (already-merged siblings skip through `is_merged`). `_merge_one`'s gates run as they stand, including 838's remark re-read, so a new thread posted on the round commit blocks again and opens a new round only if budget remains. The merge is pinned to the new head. This replaces child-2's post-push stop line.
- **Success criterion:** On `StackFoldGit` with `gh` stubbed (PR state, rollup, remark reads, and the two GraphQL mutations recorded), leaves stubbed, `wave_mode = "merge"`, P in a non-final wave blocked by T1 (`a.py:12`) and T2 (`b.py:3`), `remark_rounds = 1`, `remark-responses.json` marking T1 addressed and T2 not, the delta touching `a.py`, run through `flow.flow_ids` to the round's `accept`:
  (1) one reply naming the round sha and one resolve for T1, none for T2; `remark-round.json` reads T1 `resolved:<sha>`, T2 `declined`;
  (2) `gh pr merge` is called once for P, pinned to the round commit; a sibling in the wave merges and the next wave builds;
  (3) `pdca status` lists P with its state as any bundle; the archive is `iteration-v1/`.
  Legs: (a) a failing resolve for T1 → no `gh pr merge` this run, non-zero exit, T1 reads `replied:<sha>`; the re-run posts no second reply, resolves T1 and merges; (b) the reply exists remotely but `remark-round.json` still says `pushed:<sha>` → no second reply is posted, and the record is fixed; (c) a paging error while checking for an existing reply → refusal, nothing posted; (d) the PR head does not contain the round commit → refusal before any mutation; (e) a thread held by a this-round §6 row and marked `addressed: true` → no reply, no resolve, `declined`; (f) after round 1 the stub still reports T2 open → no second round, and the stop line contains "remark rounds exhausted" naming the PR and T2; with `remark_rounds = 2` and a NEW thread T3 on the round commit, a second round opens for T3 only; (g) a non-collaborator thread is never replied to or resolved; (h) `test_merge.py`, `test_merge_review_remarks.py`, the flow and publish suites, and child-1's and child-2's tests stay green.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** n/a — new functionality. With child-2 on main, a published round stops and asks the human to reply and resolve by hand; no GraphQL mutation is ever recorded.
- **Falsifiability:** RED offline: after the round's publish, no `addPullRequestReviewThreadReply` / `resolveReviewThread` call is recorded and `gh pr merge` is not called in the same run.
- **Scope (one logical fix) / out of scope:** the reply/resolve calls, paged de-duplication and head-contains-commit check in `merge.py`; the `replied`/`resolved`/`declined` statuses in `remark-round.json`; replacing child-2's stop line with the `merge_wave` re-run in `flow.py` (`:3471-3477`); and the `docs/07-crosscutting.md` sentence saying the harness replies on and resolves the threads it addressed. / Out of scope: the addressed/held rule itself (child-1); the push (child-2); remarks posted after the merge; resolving threads without a round; re-deciding needs-human remarks; stack mode.
- **External dependencies:** none — `gh` (including the GraphQL mutations) is stubbed and the git fixture is local.
- **Test file:** `template/tests/test_merge_remark_round_resolve.py` (new). Import only modules (`from pdca_harness import cli, driver, flow, merge, publish, state`), never a symbol the change adds.
- **Citations expected:** path:line on main for every change; peers `merge._merge_one` (`merge.py:762`), `merge._refuse` (`:525`), the rollup wait condition (`:896`), `_remarks_block` (`:639`), `flow.py:3471-3477`, and child-2's `round_commits`.
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** new-feature
- **Depends on:** child-2
- **Ordering note:** `Depends on: child-2` — it replies with child-2's round commit. Outside this split, conflicts with 843 and 782 (`flow.py` merge branch, `merge.py`); added to `Conflicts with:` after accept.
<!-- pdca:end child-3 -->
