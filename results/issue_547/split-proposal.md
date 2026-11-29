<!-- pdca:split-proposal v1 -->
# Split proposal — issue 547

<!-- Each child is a COMPLETE brief, not a sketch. A filled Slug alone makes `state.state`
     classify the materialised file as PLANNED, so `pdca flow` skips Plan and sends it
     straight to Do — a child missing `Repo + branch target` then builds successfully and
     has nowhere to publish. Fill every field. -->

<!-- Delimiters are HTML comments, not headings, DELIBERATELY: each child body is a full
     draft brief and may contain arbitrary headings and fenced code blocks, so anything
     that could also appear inside a child cannot be its boundary. `pdca split --accept`
     parses these markers; keep them exactly as written. -->

## Why this slice is oversized

The brief covers three outcomes that each ship on their own, plus one separate bug found
while planning. Check cannot judge them together, and the brief itself says it must not
reach Do unsplit.

1. **Detect and record review remarks** (part 1). Today a PR blocked by unresolved review
   threads ends in the generic "did not merge" refusal (`merge.py:620-631`) and nothing is
   written. Fixing that is a `merge.py` change with its own red test, and it is useful even
   if nothing else in this brief ever ships: the human at least learns *why* the chain
   stopped and gets the remarks in the bundle.
2. **Merge mode and an out-of-batch COMPLETE, unmerged prerequisite** (part 3, plus the
   plain-`Depends on` gap). Today a plain `Depends on` to such a prerequisite is neither
   merged nor held (`flow.py:794-829`, `hold_unmerged` off at `flow.py:2901-2902`), and a
   `Depends on (merged)` one is held with no step that ever merges it (`flow.py:836-841`).
   This is a `flow.py` change plus a publish-time marker. It does not need part 1's
   remark detection: it only needs `_merge_one`'s existing gates.
3. **Remark rounds** (part 2). A Do→Check round on the PR's own branch, archived as
   `iteration-v<N>`, then reply/resolve/merge. This is by far the biggest piece — it changes
   where Do builds (`driver.py`, `autoiterate.py`, `state.py`, builder worktree base) — and
   it reads the `merge-remarks.json` that outcome 1 writes, so it cannot come first.

**Three children, not four.** The brief's own list has four (547-a/b/c/d) and says 547-b may
fold into 547-c "as long as it keeps its own red test". I folded them: both edit the same
decision in `flow._runnable` (`flow.py:786-835`), so as two children they would `Conflict`
and serialise anyway, and 547-c `Depends on` 547-b. Two cycles over the same lines buy
nothing. child-2 below keeps 547-b's red test as its own leg, so the bug fix is still
checked apart from the stranded-PR feature.

## Wave sketch

- **Wave 1: child-1** (detect and record). No sibling dependency.
- **Wave 2: child-2** (merge mode resumes / holds out-of-batch prerequisites). It does not
  need child-1's result, but both edit `merge._merge_one` (child-1 adds the
  `mergeStateStatus` / `reviewThreads` read; child-2 adds the non-final-wave marker check
  and is called from the resume path). So `Conflicts with: child-1` — they must not build
  on the same base in one wave. The scheduler may run either one first; I list child-1
  first only because it is smaller.
- **Wave 3: child-3** (remark rounds). `Depends on: child-1` — it consumes
  `merge-remarks.json` and the "blocked by N thread(s)" stop that child-1 creates. It also
  `Conflicts with: child-2`: both change the merge branch of the wave boundary in `flow.py`
  and `_merge_one`'s post-ready path (child-3 adds reply/resolve/re-wait/merge after the
  round). Without the conflict edge, `compute_waves` could put child-2 and child-3 together
  in wave 2 and they would collide at fold.

Net: fully serial, three waves. That is honest — all three children touch `_merge_one`, so
there is no real parallelism to be had here.

**Outside this proposal.** The parent declares `Conflicts with: 500, 412, 464`. The ordering
fields below can only name sibling labels (`split._validate_ordering` refuses tracker ids),
so these are written as an *Ordering note* in each child. After `--accept`, the human
should add the real ids to each child's `Conflicts with:` line: 500 (edits `_merge_one`)
and 412 (edits `merge_wave` and the merge branch at `flow.py:3080-3084`) apply to all three
children; 464 (new wave mode at the same boundary and in `config.py`) applies to child-2
and child-3.

**Before child-2 is built:** the parent's Motivation asks the human to confirm which edge
type the getwyrd/wyrd #772 chain used and which harness version ran it (the issue's
`has_contribution` mechanism has never existed on main). That check belongs to child-2's
Plan.

<!-- pdca:child child-1 -->
- **Slug:** merge-mode-detect-review-remark-block
- **Kind:** enhancement
- **Defect / goal:** In merge mode, a non-final wave's PR with a green check rollup that GitHub blocks because of unresolved review threads (or a CHANGES_REQUESTED review) ends in the generic "did not merge — a conflict, no merge rights …" refusal (`template/src/pdca_harness/merge.py:620-631`) and nothing is written to the bundle. `_merge_one` (`merge.py:463-638`) never reads `mergeStateStatus` or review threads. The driver should name the block, list each remark with its file:line, and write the remarks into the bundle.
- **Success criterion:** With `wave_mode = "merge"` and `gh` stubbed: a PR whose rollup reads green, whose `gh pr view --json mergeStateStatus` is `BLOCKED`, and which has N unresolved threads from the GraphQL `reviewThreads` query (`gh api graphql`) makes `merge.merge_wave` return non-zero, with stderr containing "blocked by N unresolved review thread(s)" and each thread's path:line; `merge-remarks.json` is written into the bundle with one object per thread (id, path, line, body, author, url); the PR is returned to draft through `merge._undo_ready` and is not left marked ready. Legs: (i) with `merge_requires = "required"` the rollup gate is skipped (`merge.py:536`) and the block only shows as a failed `gh pr merge` (`merge.py:620-631`) — detection runs there too and gives the same message and file; (ii) `BLOCKED` with zero unresolved threads and no CHANGES_REQUESTED review (REVIEW_REQUIRED, required approvals, a ruleset) keeps the generic refusal, never "blocked by 0 thread(s)", and writes no `merge-remarks.json`; (iii) `mergeStateStatus = UNKNOWN` right after `gh pr ready` is polled on the same budget as the #462 rollup wait, then treated as not blocked by remarks; (iv) an outdated thread (`line: null`) reports `originalLine`; (v) a CHANGES_REQUESTED review with no threads is named as such in the message.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** Stub `gh` in front of `subprocess.run` the way `template/tests/test_merge.py` does: rollup green, `mergeStateStatus` `BLOCKED`, two unresolved threads, `gh pr merge` exits non-zero. Today `merge_wave` prints the generic refusal, there is no "review thread" text in stderr, and no `merge-remarks.json` exists.
- **Falsifiability:** RED offline with stubbed `gh`: the stderr assertion and the file-exists assertion both fail on main because `_merge_one` reads neither field.
- **Scope (one logical fix) / out of scope:** `merge._merge_one` and a small helper beside it that reads `mergeStateStatus` (as `merged._pr_view` reads PR fields, `template/src/pdca_harness/merged.py:187`) and the unresolved `reviewThreads` / reviews; refuse through `merge._refuse` (`merge.py:453`) and undo the ready-mark through `merge._undo_ready` (`merge.py:438`). Docs: the merge-mode bullet of `docs/07-crosscutting.md` (:858 onward) gains one sentence on the new stop and file. / Out of scope: acting on the remarks (child-3), any new config knob, resuming stranded PRs (child-2), stack mode, the final wave's PR (it stays a draft for the human), a reviewer-bot-specific parser (threads are read generically), changing `merge_requires` semantics.
- **External dependencies:** none — every test stubs `gh`, including the GraphQL call.
- **Test file:** `template/tests/test_merge_review_remarks.py` (new). Import only modules (`from pdca_harness import merge, merged, state`), never a symbol the change adds, so the red leg imports and fails on assertions (C4 treats an import failure as UNVERIFIABLE).
- **Citations expected:** path:line on main for every change; peer callsites `merge._refuse` (merge.py:453), `merge._undo_ready` (merge.py:438), `merged._pr_view` (merged.py:187), the #462 rollup wait budget.
- **Ordering note:** outside this split, conflicts with 500 (edits `_merge_one`) and 412 (edits `merge_wave`). Add those ids to `Conflicts with:` after accept.
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** new-feature
- **Conflicts with:** child-2

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
- **Slug:** merge-mode-resume-or-hold-out-of-batch-prerequisite
- **Kind:** bug + enhancement
- **Defect / goal:** In merge mode, a dependent whose prerequisite is COMPLETE, published by an earlier run, and still unmerged is handled wrongly. (a) **Bug:** with a plain `Depends on`, the prerequisite is neither merged nor held — `hold_unmerged` is off in merge mode (`template/src/pdca_harness/flow.py:2901-2902`), so `flow._runnable` (`flow.py:786-835`) builds the dependent on a base without the prerequisite's change. (b) **Gap:** with `Depends on (merged)`, the dependent is held "until their PR merges" (`flow.py:836-841`), but no step ever merges it, so the chain is dead forever. Goal: a prerequisite PR that was opened as a non-final wave of a merge-mode run is merged through `merge._merge_one`'s gates before the dependent builds; anything else that is unmerged holds the dependent, with the reason.
- **Success criterion:** Over the `StackFoldGit` real-git fixture (`template/tests/test_integrate_stack_bases.py`) with `gh` stubbed, `wave_mode = "merge"`: (1) **bug leg, its own red test:** an out-of-batch COMPLETE, unmerged plain-`Depends on` prerequisite with no marker — the dependent is held, naming the prerequisite, and is not built; (2) a prerequisite that carries the new non-final-wave marker (recorded at publish/merge time by a merge-mode run), is unmerged, and is now clean (threads resolved, rollup green) is merged through `_merge_one`'s gates, and the dependent then builds on the merged base — for both a plain `Depends on` and a `Depends on (merged)` edge; (3) a marked prerequisite that `_merge_one` refuses holds the dependent with the refusal reason; (3b) a COMPLETE draft PR with no marker (a final-wave or single-bundle PR waiting for the human, `merge.py:515-517`) gets no `gh pr ready` and no `gh pr merge` call, and its dependent is held, naming it.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** Drive `pdca flow <dependent>` in merge mode over `StackFoldGit` with the prerequisite bundle COMPLETE and its PR open and unmerged. Plain edge: the dependent is built and its base lacks the prerequisite's commit. `(merged)` edge: the dependent is held and no merge is ever tried. **Before building:** confirm with the human which edge type the getwyrd/wyrd #772 chain used and which harness version ran it (the issue's `has_contribution` mechanism is not on main — `git log -S has_contribution` is empty), so the red test reproduces the real case.
- **Falsifiability:** RED offline: leg (1) fails because the dependent builds; leg (2) fails because no merge is attempted and the marker does not exist; leg (3b) passes today and must keep passing (it is the guard against widening the merge rule too far).
- **Scope (one logical fix) / out of scope:** The out-of-batch prerequisite decision in `flow._runnable` (`flow.py:786-841`) for merge mode; a marker in the bundle written when a merge-mode run publishes or merges a non-final wave PR (`publish.json` records no wave today); a call into `merge._merge_one` for marked prerequisites. Docs: `docs/07-crosscutting.md` merge-mode bullet (:858 onward) must say the merge rule widens from "this run's PRs" (`merge.py:481-482`) to "PRs a merge-mode run opened as a non-final wave". / Out of scope: reading review threads (child-1), fixing remarks (child-3), stack mode, any change to how final-wave PRs are left for the human, PRs published before the marker existed (they hold, which is the safe default — say so in the docs).
- **External dependencies:** none — `gh` is stubbed; the git fixture is local.
- **Test file:** `template/tests/test_merge_resume_stranded_prereq.py` (new). Import only modules (`from pdca_harness import cli, flow, merge, merged, publish, state`).
- **Citations expected:** path:line on main for every change; peer callsites `flow._runnable` (flow.py:786-835), `hold_unmerged` (flow.py:2901-2902), `merge._merge_one` (merge.py:463), the "keeps its draft" rule (merge.py:515-517) and the "only the PRs this run opened" rule (merge.py:481-482).
- **Ordering note:** outside this split, conflicts with 500 (`_merge_one`), 412 (`merge_wave`, flow.py:3080-3084) and 464 (wave mode in `flow.py` / `config.py`). Add those ids to `Conflicts with:` after accept.
- **Surfaces:** data
- **Difficulty:** medium
- **Disposition hint:** bug-fix
- **Conflicts with:** child-1

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.
<!-- pdca:end child-2 -->

<!-- pdca:child child-3 -->
- **Slug:** merge-mode-review-remark-round
- **Kind:** enhancement
- **Defect / goal:** After child-1, a merge-mode PR blocked by review remarks stops with the remarks recorded in `merge-remarks.json`, but the fix still has to be made by hand outside the bundle, so the bundle's `patch.diff` no longer matches the PR (the getwyrd/wyrd #793 case). Goal: behind a knob, treat the remarks as late Check findings and run a bounded Do→Check round on the PR's own branch, then reply to and resolve the addressed threads and merge.
- **Success criterion:** With `wave_mode = "merge"`, `gh` stubbed, and `[driver].remark_rounds` set to 1: a PR blocked as in child-1 leads to (1) an `iteration-v<N>` archive in the bundle, made the way an iterate archives (`state.DOWNSTREAM_OF_BRIEF`, `template/src/pdca_harness/state.py:116`), with the remarks carried forward in the existing `deferred-findings.json` shape (`state.CYCLE_EVIDENCE_ONLY`, state.py:174); (2) a builder run whose worktree is the PR branch head, not a fresh branch off base (as an `Onto branch` bundle builds, `brief.onto_branch`, `template/src/pdca_harness/brief.py:281`, and `$PDCA_BASE` in C4); (3) gates and the reviewer run over the new head; (4) the round stops at the human's sign-off — no merge happens without a recorded accept; (5) after accept: a commit onto the PR branch (no force push), one reply per addressed thread naming the commit, one resolve call per addressed thread, a re-wait of the rollup, and a merge; (6) `pdca status` shows the new iteration. Legs: (a) `remark_rounds = 0` / unset — the run stops exactly as child-1 leaves it, no archive, no builder call; (b) past the cap the run stops with a distinct "remark rounds exhausted" message; (c) a remark round counts against the bundle's iterate budget; (d) a remark the reviewer classes as needs-human goes to sign-off §6 as usual and is not auto-resolved; (e) a thread the round did not address is neither replied to nor resolved.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Reproduction:** n/a — new functionality. Today no code path rebuilds on a PR branch.
- **Falsifiability:** RED offline with stubbed `gh` and a stubbed builder leaf: no `iteration-v<N>` appears, the builder is never called with the PR head as base, and no reply/resolve GraphQL calls are made.
- **Scope (one logical fix) / out of scope:** The remark-round path in `driver.py` / `autoiterate.py` / `state.py`; the builder's worktree base when the round runs; the post-accept reply/resolve/re-wait/merge in `merge.py`; the new knob `[driver].remark_rounds` in `config.py` and its comment in `template/pdca.toml.jinja` (default **off**, as the parent recommends, until it has run on a real PR — the human confirms at Plan). Docs: `docs/07-crosscutting.md` merge-mode bullet. Verification names the render/update suites, since the knob reaches instances through `copier update`. / Out of scope: detecting remarks (child-1), stranded PRs (child-2), the final wave's PR, remarks posted after the merge, auto-resolving threads without a round, re-deciding needs-human remarks, stack mode.
- **External dependencies:** none — `gh` (including GraphQL reply/resolve mutations) is stubbed.
- **Test file:** `template/tests/test_merge_remark_round.py` (new). Import only modules (`from pdca_harness import cli, driver, flow, merge, state`).
- **Citations expected:** path:line on main for every change; peer callsites listed under Success criterion, plus child-1's remark reader once it has merged.
- **Ordering note:** outside this split, conflicts with 500 (`_merge_one`), 412 (`merge_wave`, flow.py:3080-3084) and 464 (`config.py` and the wave boundary). Add those ids to `Conflicts with:` after accept.
- **Surfaces:** data
- **Difficulty:** high
- **Disposition hint:** new-feature
- **Depends on:** child-1
- **Conflicts with:** child-2

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.
<!-- pdca:end child-3 -->
