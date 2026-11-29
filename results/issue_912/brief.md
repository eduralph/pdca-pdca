- **Slug:** squash-recovery-names-the-rerun-line
- **Kind:** bug
- **Tracker:** eduralph/pdca-harness#912, sub-issue of #861 (shapes 2 and 3 of the parent
  brief, plus the iteration-4 adversary regression; follow-up to #626)
- **Defect:** In stack mode, when a prerequisite was squash- or rebase-merged and
  its publish record never counts, the run names a line to delete on origin. Three sites
  print that advice, and each works out the re-run's line from a different id set, none of
  which is the re-run the run's own advice prescribes. (Line numbers are on `origin/main`
  43b112c. They move once #911 lands, so cite the base you build on.)
  - **Two targets / several sites.** In `_carry_finished`, `gone` is built inside the
    per-target loop (`flow.py:1868`, `:1946-1947`) and passed to `reissue_line` at `:1957`.
    The in-run fold's stop passes only `[d.name]` (`integrate.py:1462`). The line name
    hashes the whole batch (`integrate.integration_branch`, `integrate.py:141-157`;
    `batch_key`, `:173-179`). With a never-counting squash-merged id under each of two
    targets, or one held by the carry and another stopping an in-run fold, each message
    names the line of a batch that still holds the other id. `_runnable` has the same fault:
    `flow.py:916` and `:923` name `integrate.integration_branch(cfg, base, asked | set(carryable))`,
    where `asked` is the whole requested batch (`flow.py:778`) with nothing removed.
    Reproduced by #626's adversary: D reached COMPLETE on an older line at `ad4360d37d9d`,
    without P's merge, no warning.
  - **An out-of-batch id the run tells D to name.** Run `P, R, D`; D names `R, O, P`; O is
    outside the batch; an older line of exactly `R, O, D` is on origin. P's line names the
    line of `R, D`. D's plain hold tells the operator to name O. Following both gives the
    re-run `R, O, D`, which continues the older line, and D reaches COMPLETE on a tip
    without the merge. Reproduced by #626's builder.
- **Success criterion:** On the `StackFoldGit` real-git fixture (class at
  `template/tests/test_integrate_stack_bases.py:126`; `test_stack_squash_merge.py` loads that
  module as `sb` and uses `sb.StackFoldGit()`, `:76`), `gh` stubbed, driven through
  `flow._drive_and_act` as the existing `ReissueCarry` cases (`:537`) drive it, stack mode. **"Following every printed step"** means,
  in every leg: (1) drop from each named brief every edge any line of the run asks to
  drop; (2) delete on origin the UNION of every line any line of the run names to delete
  (skipping one that is not there); (3) re-run the batch minus every id any line asks to
  re-issue without, plus every id any line asks the operator to name. Where two lines name
  different lines, the operator deletes both; no leg relies on picking one.
  **`_every_step`'s parsing contract (fixed here, not by the patch).** The test helper reads
  the run's stderr `flow:` lines with these rules, taken from the wording on `origin/main`:
  (1) delete: every token matching `pdca-integration/[^\s:;,)]+-r[0-9a-f]{12}` that is not
  followed by `-b` (a bundle base, `bundle_base_branch`, `integrate.py:160`) is a line to delete; this does
  not depend on the sentence around it, so a message that names a line in any wording is
  read as "delete it". (2) re-issue without: the ids after `re-issue without` (`SQUASH_STEP`,
  `integrate.py:1486-1488`) and after `for this batch without` (`reissue_line`,
  `:1509`). (3) drop: `drop <ids> from <D>'s brief` (`flow.py:902`) and `dropping <id>
  from the brief of any bundle of the re-issued batch` (`DROP_PREREQ`, `integrate.py:1497`).
  (4) name: `name <ids> in the same` (`flow.py:890`) and `Naming <ids> too` (`flow.py:924`).
  The fix changes which ids and branch names these sentences carry, not their forms; if Do
  must change a form, build-notes says so and the helper keeps accepting the old form too.
  Fail closed: a `flow:` line that contains `squash- or rebase-merged` and yields no drop
  and no re-issue step under (2)/(3) makes the helper raise `AssertionError`, as does any
  `issue_` id in a (2)-(4) span it cannot read. The helper lands with the tests, so C4's
  red run uses it too: on the base it reads the base's messages and the legs fail on the
  line they name, not on the helper.
  (b) Batch `P, O, R, S, D, E`; P and R target `main`, O and S target `release` (made with
  `sb._git(self.fx.origin, "branch", "release", "main")`, as `:370` does); P's and O's
  records never count; both squash-merged; an older line of batch `R, S, D, E` on each
  base. Every carry line that asks to delete a line names, for its own base, the line of
  batch `R, S, D, E` (the carry knows every id it re-issues without, across both targets,
  before it prints its first line). Following every printed step, no dependent reaches
  COMPLETE on a tip that lacks P's or O's merge commit on its base.
  (b2) Batch `P, A, R, D`, one target; P is held by the carry (squash-merged, never counts)
  and A's in-run fold then stops on its own squash merge (never counts); an older line of
  batch `R, D` on origin. The fold's stop names the line of `R, D`. The carry line printed
  before wave 0 may name the smaller set it knew then (`A, R, D`); the test does not assert
  it names `R, D`, and the stop need not reprint it. Following every printed step (union,
  so both lines), no dependent reaches COMPLETE on a tip lacking P's or A's merge.
  (c) Run `P, R, D`; D `Depends on: R, O, P`; O out of batch, COMPLETE, PR open, a fold
  candidate on D's target; P squash-merged, never-counting record; an older line of
  exactly `R, O, D` on origin. The run's output names the line of `R, O, D` as one to
  delete if it is there (alongside the line of `R, D`). Following every printed step (drop
  P, delete each named line, re-run naming O), D is held or reaches COMPLETE on a tip with
  P's merge commit, never COMPLETE without it.
  (f) Iteration-4 regression, must stay passing (pre-fix `main` passes it). Batch
  `P, X, R, D`; P finished, squash-merged, never-counting record (`_onto_record("P")`); X
  finished with its PR open when the carry reads it, then squash-merged with its branch
  deleted before the carry's fold fetches (`_merged_once("X", …, folded=False)` as in
  `iteration-v4`'s test file); R finished; D `Depends on: R, P`; an older line of
  `R, D, X` holds R without P's merge; a `pre-receive` hook on origin refuses pushes to
  this run's line. Following every printed step, D is not COMPLETE on a tip without P's
  merge. Detail: `/home/eddie/pdca/pdca-pdca/results/issue_861/iteration-v4/check-advisory-adversary.md`.
  (a-kept) Sibling #911's legs (a), (a2) and (a3), present on the base this builds on (see
  Depends on), stay green.
  (d) The rest of `test_stack_squash_merge.py` and `test_flow_*` stay green. Any existing
  assertion the change deliberately replaces (likely `:1443`, `:1449`, `:1547`, `:1589` on
  43b112c, plus any assertion #911's accepted patch added on the line name printed at `flow.py:916`;
  read them off the base you build on) is updated, not deleted,
  and listed in build-notes with why.
  (e) `docs/07-crosscutting.md` (`:832-841` and `:935-941`) says which lines the steps
  name (the lines of the re-run the run's advice prescribes, across every target, with
  every id the run tells you to name), that the operator deletes EVERY line any message
  names, and what the run leaves to the operator: a re-run composed some other way is not
  covered (including a re-issue out of the batch per the carry's `off_line` hint,
  `flow.py:1470`), and nothing checks a continued line for a merge whose edge was dropped.
  Judged by the reviewer, not C4.
- **Invariant to restore:** Taken together, the lines a run's messages ask the operator to
  delete include every integration line on origin that the re-run prescribed by the run's
  own printed advice could continue: for every target of the batch, with every id any
  message asks to re-issue without removed and every id any message asks the operator to
  name added. The delete step goes to every dependent such a re-run would put on a line.
  Each message names the re-run as far as the run knows it when the message prints: every
  carry line knows every id the carry re-issues without (on every target); a later fold
  stop knows those plus its own and names that full set. An earlier carry line may name a
  smaller set and is not reprinted, which is allowed because the operator deletes the
  union. An id enters the shared record only once the "re-issue without it" advice is sure
  to reach the operator (the iteration-4 regression). Source: `integrate.py:1489-1499`
  (`DROP_PREREQ`), `docs/07-crosscutting.md:835-838`. No single function can satisfy it:
  the carry, the `_runnable` hold and the fold stop each print part of the advice for one
  re-run, so all three must agree on which re-run that is.
- **Repo + branch target:** eduralph/pdca-harness @ main   (main only, as the parent;
  INTEGRATION §2)
- **Repro instruction:** `cd template && PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge`
  on the base. Leg (b): the #626 adversary's setup above (`results/issue_626/SUMMARY.md`
  §5, under `/home/eddie/pdca/pdca-pdca/`). Leg (c): the #626 builder's setup (`results/issue_626/build-notes.md`, "For you to
  decide"; output `result COMPLETE, line is R,O,D's: True, tip has merge: False`). Leg (f):
  the v4 adversary's probe, which passes on pre-fix `main`.
- **Falsifiability:** C4 runs `template/tests/test_stack_squash_merge.py` from `template/`
  with `PYTHONPATH=src` against a clean worktree of the base, reverting only production hunks. Because of
  `Depends on: 911`, the driver builds this bundle in a later wave than #911, only once #911
  is accepted, and its base is then the folded line holding #911's accepted patch (exported
  as `$PDCA_VERIFY_BASE`). If #911 is not accepted, this bundle is not built. Legs (b), (b2), (c)
  go red there: #911 does not change which line is named. Leg (f) is green both sides
  by design; it guards against a regression, not a defect on the base.
- **Scope:** One per-run record of the re-run, and one function beside
  `integrate.reissue_line` (`integrate.py:1502-1510`, the peer to extend) that turns the
  record into a line name: "batch − every id recorded as re-issued without (every target,
  every site) ∪ every id the operator is told to name". The record GROWS during the run; it
  is not computed once up front. In order: (i) the carry adds every id it re-issues without,
  across all targets, before it prints its first line; (ii) each in-run fold stop adds its
  own id, only once its skip message is sure to reach the operator (the iteration-4 rule
  below), and then names the line from the record as it stands; (iii) the `_runnable` hold
  reads the record as it stands when it prints. A message printed earlier names the smaller
  set it knew then and is not reprinted (leg b2, union-only reading below). Users of the
  record: `flow._carry_finished`, the `_runnable` hold (replacing `flow.py:916` /
  `:922-925`, which are sites to FIX, not copy) and `integrate._gone_branch` via
  `_merge_published`. Planned restructure of `_carry_finished`: today each target's
  `why` is filled and its lines printed inside one per-target loop (`flow.py:1868` …
  `:1958`, `gone` built at `:1946`), so a target printed first cannot know a later target's
  ids. Split that loop: first resolve every target's `why` (fold included), then fill the
  record, then print every target's lines. Leg (b) needs this. The forecast of who gets the delete step
  grows from #911's "D is on a line now" to "… OR D has a `Depends on` / `Conflicts with`
  edge to an id the re-run adds" (computed exactly via `_closure_members` against the
  re-run's batch, or that over-approximation; under-approximating is the defect).
  All-or-none rule (Plan decision 2): with two or more out-of-batch ids to name, the advice
  is name all or none, so per target at most two re-runs' lines are named, never 2^k.
  Union-only reading (decision 3): a dependent's own message need not name every line it
  could land on; the docs tell the operator to delete every line any message names. The
  carry's `off_line` hint is NOT modelled in the shared record (decision 4). Fix the
  iteration-4 regression: a fold-stop id is recorded only when its skip message survives
  (for example, do not overwrite skip messages `fold` already recorded at the carry's
  handler, or snapshot and restore the record around `_fold_lines`). Docs at
  `docs/07-crosscutting.md:832-841` and `:935-941`. / Out of scope: WHETHER the
  not-checked step is printed for a D on the run's line (#911, which this builds on); the
  root-cause option (recording dropped prerequisites so a later run checks a continued
  line; file separately if wanted); checking a dependent's branch was updated from the
  base; merge mode; `_runnable`'s third reporting path size and the `merged.py:123` vs
  `flow.py` wording (accepted at #626 sign-off); reprinting an earlier carry line; any
  change to when a dependent is held or built.
- **Cases:** Record counts → no drop, no line. Never counts, D on a line, line judged
  lacking → names the line with its tip, name computed per the invariant (b, c). Line not
  judged → not-checked step (#911's rule), name computed per the invariant. D on its
  own base or the real base in the re-run → drop step only. Line judged having the merge →
  no delete step. Two targets, or ids from several sites → every message names, per base,
  the line of the batch minus all of them (b, b2). Out-of-batch ids the operator is told to
  name → the line of batch-minus-gone plus those ids is named too, in the message that asks
  for the drop (c). A fold stop after carry lines printed → the stop names the full set;
  the earlier line is not reprinted (b2). A fold-stop id whose skip message is lost → not
  in the shared record (f). Dry run → asks no host (`:1245`). Merge mode → unchanged.
  Naming a line that does not exist is acceptable; naming none when the prescribed re-run
  could continue one is the defect.
- **External dependencies:** none
- **Prior-art check (triage cycles):** Merged history by path on `origin/main` 43b112c (`git -C ../pdca-harness log --oneline origin/main -- template/src/pdca_harness/flow.py template/src/pdca_harness/integrate.py template/tests/test_stack_squash_merge.py docs/07-crosscutting.md`): nothing since ae429de (#626, which introduced these messages) and cb632fc (#839, merge mode) changes the line naming; `origin/main` has not moved since the parent's Plan. Open PRs on these paths: #907 (`flow.py` carry, `docs/07`) and #906 (`docs/07`), neither touches line naming. Closed-unmerged PRs on these paths (649, 648, 639, 638, 600, 599, 598) are earlier forms of features since merged; none names re-issue lines. The parent's four attempts (`/home/eddie/pdca/pdca-pdca/results/issue_861/iteration-v1..v4/`) are prior art for this slice: not merged, sent back to Plan as oversized.
- **Supersedes:** none
- **Surfaces:** data
- **Test file:** `template/tests/test_stack_squash_merge.py` (append cases; import only
  modules, never a symbol the change adds). Helpers to reuse: `_line_older_than_the_merge`
  (`:1257`), `_two_merged` (`:1429`), `_assert_names_the_line_to_come` (`:639`),
  `_assert_told_line_not_checked` (`:1459`); `_every_step` (a test-side reading of "following every
  printed step") and `_merged_once` are NOT on `origin/main`: the v4 attempt wrote them, so
  write them here (prior art: `/home/eddie/pdca/pdca-pdca/results/issue_861/iteration-v4/patch.diff`).
  `_onto_record` (`:68`) is on `main`.
- **Citations expected:** path:line on the base this builds on (the folded line holding
  #911's accepted patch; line numbers above are on `origin/main` 43b112c and will have moved)
  for every change.
- **Difficulty:** high
- **Depends on:** 911
- **Conflicts with:** 865
- **Ordering note:** `Depends on: #911` because both rewrite `_runnable`'s squash hold
  branch (`flow.py:901-925`) and the same `docs/07-crosscutting.md` paragraph, and this
  child replaces the line name #911's step prints. `Conflicts with: 865` because
  865 edits the same hold lines and docs. Open PRs #907 and #906 touch `flow.py` /
  `docs/07-crosscutting.md` and may need a rebase at merge.
- **Disposition hint:** likely-fix

Plan-review response: Findings 1-4 are addressed in the brief. (1) "#911, already landed" is gone: the brief now says `Depends on: 911` makes the driver build this only after #911 is accepted, on the folded line holding it, and that it is not built otherwise; (d) and (a-kept) read #911's assertions off that base. (2) "Computed once per run" is replaced by one model: a per-run record that grows in a stated order (carry across all targets → each fold stop → `_runnable`), with the `_carry_finished` loop split named as a planned restructure (`flow.py:1868`…`:1958`). (3) `_every_step`'s parsing contract is now pinned in the criterion, taken from the wording on `origin/main`: line names are read by branch pattern, whatever the sentence; re-issue/drop/name forms are cited; and the helper fails closed. (4) The untestable fail-closed Cases line is removed. Finding 5 (scope) stands: the iteration-4 rule is not a separate change but a limit on when the new record may be filled (without it, this fix brings the v4 regression back, which is why leg f is green on both sides), and the wider "who gets the delete step" forecast is what leg (c), the parent's shape 3, needs. Splitting further is the human's call at sign-off (this is a depth-1 child; this revision pass adds no bundles). Finding 6 stands: this is a split child of #861 (`split-lineage.json`), and decisions 2-4 and the thread are in `results/issue_861/` (`notes.json`, `brief.md`, `split-proposal.md`).

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Fix the asymmetric reachability forecast and add its regression — an intermediate reverse conflict suppresses the required deletion and lets D become COMPLETE without P's merge after every printed step is followed; template/src/pdca_harness/flow.py:1778, template/src/pdca_harness/flow.py:1388; reviewer-probe.log:39.; `template/src/pdca_harness/flow.py:1762-1783` (`_reaches`), used at `flow.py:1388`, misses a `Conflicts with` edge that *another* bundle declares toward the held dependent. It only follows edges declared by `d` (and by what `d` reaches), plus reverse `Conflicts with` from the added ids themselves (`:1782`). `_closure_members` (`flow.py:1699`) reads `waves.conflict_map`, which is symmetric (`waves.py:199-216`). So the docstring's claim at `:1767-1769` ("it holds whenever `_closure_members` on that re-run would reach a seam") is false. The brief says under-approximating here is the defect. **Failing case** (ReissueCarry fixture; publish stubbed so it keeps briefs): O and P are finished, out of batch. P is squash-merged and its record never counts. There is an older line of `B, D, O` without P's merge. B has `Depends on: O` and `Conflicts with: D`. D has only `Depends on: P`. Batch is `B, D`. B is held first (wave 0) and asks to name O. No drop is recorded yet, so it names no line. D is held in wave 1 and gets only "drop issue_P from issue_D's brief, then re-run", because `_reaches(D, [O])` is False. Following every step gives the re-run `B, D, O`, which continues the older line. D (partner B, seam O) reaches COMPLETE on `pdca-integration/main-r87c28135ef75`, which lacks P's merge. No line of the run named that line. Fix: walk the symmetric conflict relation over every bundle the walk can see, not just `d`'s own `Conflicts with` field.; `template/src/pdca_harness/integrate.py:1249-1250`. `build_bundle_base` calls `_merge_published(..., batch=batch)` with no `rerun`, and `flow.py:1849-1850` (`_bundle_bases`) has none to pass. So a dependent's own-base build that hits a gone, squash-merged member falls back to a throwaway `Rerun(batch)` at `integrate.py:1828`. It names the line of the batch minus that member alone, and records nothing in the shared record. This is the same "each site works from a different id set" defect the brief targets, at a fourth site. It reaches the operator through `_announce_base_holds` (`flow.py:1906`), so the iteration-4 rule does not apply. **Failing case:** P is finished, carry-held (squash-merged, record never counts). A is built in wave 0 and folded, then squash-merged with its branch deleted (record never counts) before wave 1. D has `Depends on: A`, so it gets an own base built from A. X has `Depends on: R, P`. There is an older line of `R, D, X`. Batch is `P, A, R, D, X`. The carry names `(for this batch without issue_P: …)`. D's base hold names `(for this batch without issue_A: pdca-integration/main-rad595179c19a)`, not "without issue_P, issue_A". Following every step gives the re-run `R, D, X`, and X reaches COMPLETE on the older line `pdca-integration/main-rfe98583049bc`, which lacks P's merge. The `Rerun` docstring (`integrate.py:1888-1892`) and the docs (`docs/07-crosscutting.md:896-899`, "a fold's stop adds its own … Each line names that re-run as far as the run knows it") claim all sites share one record, and this site does not. Fix: pass `rerun` through `_bundle_bases` → `build_bundle_base` → `_merge_published`, and add a leg for it.; `template/src/pdca_harness/flow.py:1387`: the hold still names no line when the dependent is on the run's line now and that line was judged to **have** the merge, even when `rerun.without` is non-empty. In that case `now` is False, so `reruns` keeps only the "naming" lines that `_reaches` lets through, and the message says only "drop P from D's brief, then re-run". But the re-run the run's own advice prescribes is the batch minus `rerun.without`. That is a different line, never judged, which may be an older line on origin without P's merge. Nothing else names it in two cases. (1) The id was left out by a carry `squashed` hint on the same base: its record counts, so it gets SQUASH_STEP alone and names no line. (2) It was left out by a `squashed_drop` on another target, whose `reissue_line` names only that target's base. The `stale` branch already covers this, by naming the other lines when `rerun.without` is set (`flow.py:1400-1401`). The judged-has-merge path needs the same treatment, for example by counting `here and rerun.without` as `now`, or by naming the without-line whenever it differs from the judged line. A test shaped like leg (b) would show it: D on `main` depends on a squash-merged P outside the batch, the run's line is cut fresh from `main` (so it has the merge), a carry id on `release` is left out, and an older line of the batch minus that id sits on `main`.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — **Nothing tests the path where the carry keeps a fold stop's id in the shared record** (`template/src/pdca_harness/flow.py:2638-2640`, `rerun.take(stops, name)`). I replaced that call with `pass` in a scratch copy. All 130 tests in `test_stack_squash_merge.py` still pass. Leg (f) only covers the opposite case, where the stop's message is lost. **A case that catches it** (probe P3, ReissueCarry fixture):; Two stops in one carry fold share a single copy of the record, so a kept stop can name a line built on a lost stop's id. `template/src/pdca_harness/flow.py:2602` makes one `stops = rerun.copy()` per target fold. Each gone-branch stop calls `leave_out` on that copy before it builds its message (`template/src/pdca_harness/integrate.py:1836`, `:1849`). Take two never-counting squash-merged ids X then Y on one target. Y's message (its `DROP_PREREQ` line) names the line of "batch without …, X, Y". Then `_built_on_skipped` (`integrate.py:733`, `:2792`) replaces X's skip text with a "holds the work of …" text, because X's PR head still resolves through `pr_heads`. The take loop (`flow.py:2638-2640`) then correctly drops X but keeps Y. So the run never tells the operator to re-issue without X, yet Y's printed line names a batch without X. The prescribed re-run (batch minus Y, X still in) may have a line no message names. This is the iteration-4 rule again, inside one fold. Fix: give each stop its own snapshot of `rerun` as it was before the fold (or rebuild the kept stops' messages after the take). Add a leg with two gone ids on one target where only the first is overwritten.; `lines_unchecked` drops the repo when it skips the caller's own base. `template/src/pdca_harness/integrate.py:2011` filters `rerun.drops` by `b != but` only. The keys are `(repo, base)`, and `_gone_branch` passes `but=base` for its own target. In a multi-repo run where two repos both target `main`, a drop recorded on `(repoB, main)` is hidden when the stop is on `(repoA, main)`. The message then names the line only through `reissue_line`, with nothing saying it also has to be deleted on repoB's origin. Line names hash only the base (`integration_branch`), so the branch name is the same. What gets lost is the hint that it lives on a second origin. Low impact, since messages say "on origin" without a repo anyway. Fix: compare the full `(repo, base)` pair. That needs `_gone_branch` to pass `(repo_spec, base)` and needs the repo keys to use the same form as the one `_runnable` and `_carry_finished` record.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — **Nothing tests the edge drop that a dependent's own hold records.** The line is `template/src/pdca_harness/flow.py:1382`, `rerun.drop_on((repo, base), …)` in `_runnable`. I replaced it with `pass` in a scratch copy and all 133 tests in `test_stack_squash_merge.py` still pass. They pass because every leg either has the carry record the drop (P is in the batch), or has the dependent's own message name the line. The one leg where a later hold asks to name an id, `tests/test_stack_squash_merge.py:2217`, prints C's naming hold *before* D's drop hold, because C sorts first. So the later message never depends on the recorded drop. The code itself is correct. I ran this probe against it, and it passes with the line in place and fails with it removed:; `template/tests/test_stack_squash_merge.py:554` builds `integrate.Rerun(batch)` and calls `rerun.drop_on(...)`. `:566-567` then checks the private `rerun.drops` dict. The brief's test rule says "import only modules, never a symbol the change adds". On the base this test fails with `AttributeError: module 'pdca_harness.integrate' has no attribute 'Rerun'` (`gate-logs/C4-verify.log:327`) instead of failing on what it checks. It is the only C4 red-run ERROR. Every other new leg fails on "built on … which lacks <merge>". The test also ties itself to the record's internal layout. Fix: drive the two-repo case through `flow`, or, since the fixture has one origin, check only the printed message. Drop the `rerun.drops` assertion. If the test has to seed the record, say in build-notes that it breaks the import rule.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
