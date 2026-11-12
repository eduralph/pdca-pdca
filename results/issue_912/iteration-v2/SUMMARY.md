# Result — issue 912 / squash-recovery-names-the-rerun-line

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: In stack mode, when a prerequisite was squash- or rebase-merged and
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
- Success criterion: On the `StackFoldGit` real-git fixture (class at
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
- Repo + branch target: eduralph/pdca-harness @ main   (main only, as the parent;
  INTEGRATION §2)
- Scope (one logical fix) / out of scope: One per-run record of the re-run, and one function beside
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

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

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

Review issue #912: make stack-mode squash/rebase recovery name every integration line that the run's combined advice could cause its prescribed rerun to continue.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The prescribed rerun, union-of-deletions contract, cross-target cases, and limits are explicit and falsifiable; brief.md:30, brief.md:95, brief.md:141. |
| C2 Reproduction (red pre-fix) | PASS | Independently retaining the new tests while stashing production changes reproduced ten failures, including dependents completing without the merge; reviewer-red.log:357, template/tests/test_stack_squash_merge.py:2005. |
| C3 Change | PASS | The four affected files address the specified advice-coordination problem, its real-Git regressions, and operator documentation; template/src/pdca_harness/flow.py:4013, template/src/pdca_harness/integrate.py:1890, docs/07-crosscutting.md:891. |
| C4 Verification (red→green) | PASS | Restoring the production patch changed the same 130-test suite from ten failures to all passing; independent evidence agrees with the frozen gate; reviewer-red.log:359, reviewer-green.log:154, gate-logs/C4-verify.log:527. |
| C5 Causal adequacy | PASS | Real-Git ancestry checks exercise the previously missed reverse conflict, own-base stop, and judged-safe-current-line cases; the added two-ID probe also safely follows every printed step; template/tests/test_stack_squash_merge.py:2239, template/tests/test_stack_squash_merge.py:2325, template/tests/test_stack_squash_merge.py:2350, reviewer-probe.log:14. |
| T1 Structure | PASS | Run-scoped advice state and conservative seam forecasting fit the existing deterministic driver architecture; surviving carry-stop messages determine which tentative exclusions become shared facts; template/src/pdca_harness/flow.py:1768, template/src/pdca_harness/flow.py:2638, template/src/pdca_harness/integrate.py:1890. |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, and git diff whitespace checks passed; the docs specify every-target naming, union deletion, all-or-none additions, and uncovered alternative batches; docs/07-crosscutting.md:895, docs/07-crosscutting.md:1037, gate-logs/T2-docs.log:11. |
| T3 Runtime | PASS | Independent offline discovery passed all 3,040 tests with two skips; the frozen root-suite log additionally shows 52 passing tests, including actual render cases; reviewer-suite.log:1976, gate-logs/T3-suite.log:38, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; the substantive contribution audit reruns at publish, as the deferred gate explicitly records; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded path-based merged/closed/rejected prior-art checks and accept the planned recovery-only scope — the supplied target has one snapshot commit and no remotes, so historical overlap cannot be independently settled here; brief.md:149, brief.md:169, docs/07-crosscutting.md:1041. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the operator contract of deleting every named line and naming all added IDs or none — the exercised reruns preserve merge ancestry, but alternative batches and continued lines after dropped edges remain outside that protection; docs/07-crosscutting.md:1037, docs/07-crosscutting.md:1042, reviewer-probe.log:14. |

Source citations beginning `template/` or `docs/` resolve inside `$PDCA_TARGET` (`target/`). The target contains the patch applied over its disposable base; no target-state mismatch was observed. Review operations restored all four original modified files and left the submitted source unchanged.

Independent verification used `cd target/template` and `PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge`, with bytecode disabled and `TMPDIR` inside this review sandbox. Only `flow.py` and `integrate.py` were stashed for the red leg, preserving the patched test file; restoring them produced the green leg. `PYTHONPATH=src python3 -m unittest discover -s tests` then passed 3,040 tests. The extra real-Git probe created an older line for `R,O,V,D`, squash-merged the never-counting prerequisite `P`, ran `P,R,D` with D depending on `R,O,V,P`, followed all printed drops/deletions/additions, and confirmed D completed with P's merge. Its output includes the all-or-none instruction.

All six frozen gate logs were inspected. The production-path scanner's output only says no new test file was added (`gate-logs/C5-prod-path.log:10`); it supplies no substantive test-path verification. Independently, the fixture calls production `flow._drive_and_act` (`template/tests/test_stack_squash_merge.py:612`) and verifies actual Git ancestry (`template/tests/test_stack_squash_merge.py:2005`). GitHub and model leaves are stubbed as the brief prescribes; Git history, integration folds, and ancestry checks execute for real. No added optional-capability probe or load-time symptom guard was found.

The instance-scoped wrapper scripts are unavailable here. Their absence is expected. Local Python lacks Copier, so the root render/update portion is adjudicated from the frozen log rather than claimed as independently rerun: actual render tests report `ok`, and the root suite finishes `Ran 52 tests` / `OK` (`gate-logs/T3-suite.log:38`, `gate-logs/T3-suite.log:83`). This is a reviewer-host limitation, not an unmet dependency of the recorded gate run. Both frozen docs logs show lint and render/link-audit success; they do not establish execution of every other step in the GitHub workflow.

The brief records prior-art searches for all four affected paths, merged commits, closed-unmerged PRs, and rejected parent attempts. A local path-filtered `git log` returned only the synthetic base commit; `git rev-list --count HEAD` returned `1`, and `git remote -v` returned nothing. The T5 decision therefore concerns corroborating that historical evidence and the scope already reserved for sign-off, not a discovered code defect. No populated instance `INTEGRATION.md` was supplied; the target's integration template leaves its project-specific human-only list as TODO (`template/docs/INTEGRATION.md.jinja:80`).
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #912 (squash-recovery-names-the-rerun-line)

Bottom line: I could not break the fix on the cases the brief names. I found one real test gap the builder can close, one multi-repo case for a human to scope, and two low-risk notes.

## The evidence

- **Red→green holds up.** I reran `tests.test_stack_squash_merge` from `template/` with `PYTHONPATH=src` on my own copies of `$PDCA_TARGET`. Pre-fix (production hunks reverted): 10 failures, the same 10 as `gate-logs/C4-verify.log:320-526`. Every one fails end to end ("D built on … which lacks …"), not inside the `_every_step` helper. Patched: 130/130 OK. Leg (f) (`template/tests/test_stack_squash_merge.py:2215`) passes on both sides, as the brief says it should.
- **C5's pass is empty, but the tests do hit production.** `check-gates.json` C5 says "patch adds no new test file — nothing to assert", so that gate checked nothing. I checked by hand instead. The tests call `flow._drive_and_act` (`template/tests/test_stack_squash_merge.py:599-616`) and stub only `_drive_wave`, `_publish_bundle`, `subprocess.run` (the `gh` stub) and `publish.draft_texts`. `_merged_once` (`:2026`) wraps the real `flow._fold_lines` and calls it. Not a refutation, but the reviewer should not count C5 as evidence.
- NEEDS-HUMAN [impl] — **Nothing tests the path where the carry keeps a fold stop's id in the shared record** (`template/src/pdca_harness/flow.py:2638-2640`, `rerun.take(stops, name)`). I replaced that call with `pass` in a scratch copy. All 130 tests in `test_stack_squash_merge.py` still pass. Leg (f) only covers the opposite case, where the stop's message is lost. **A case that catches it** (probe P3, ReissueCarry fixture):
  - Setup: `release` branched from `main`. R and P are finished on `main`. X is finished on `release`, its PR open when the carry reads it, then squash-merged into `release` (`_onto_record`) with its branch deleted before the carry's `release` fold fetches. P is out of the batch, squash-merged into `main`, and its record never counts. D on `main` has `Depends on: R, P`. E on `release` has `Depends on: X`. Batch is `X, R, D, E`. An older line of `R, D, E` on `main` holds R without P's merge.
  - With the fix: D's hold names `pdca-integration/main-rde057d6c46f4` ("the line of a re-run leaving out issue_X"). After every printed step, D is built with P's merge.
  - With `take` disabled: D is told only "drop issue_P from issue_D's brief, then re-run". After every printed step, D is built on `pdca-integration/main-rde057d6c46f4`, which lacks P's merge.
  - The fix is correct here. The gap is that nothing guards it. Add this as a leg; a later edit to the `why…[0] == said` match or to `Rerun.take` would otherwise bring the defect back unseen.

## The fix

- NEEDS-HUMAN [human] — **Two repos that share a base name (multi-repo).** `lines_unchecked` drops every recorded target whose *base name* equals `but` (`template/src/pdca_harness/integrate.py:2011`, `b != but`). But the record keys drops by `(repo, base)` (`integrate.py:1918`, `:1838`; `flow.py:1382`), and several repos per run are supported (`config.py:838`, `[publisher.checkouts]`). The message says "delete it on origin" and never names the repo (`integrate.py:2023`).
  - Failing case (worked out from the code, not run; the fixture has one origin): repos `org/a` and `org/b`, both `@ main`. P on `org/b` is held by the carry (squash-merged, never counts), so a drop is recorded on `(org/b, main)`. Then an in-run fold of `org/a` stops on a gone, never-counting A. `but="main"` also removes `(org/b, main)`, so that stop names no `org/b` line. Its DROP_PREREQ names `pdca-integration/main-r<batch−P,A>`, but inside a message about `org/a`'s fold. P's carry line named only the line of `batch−P`. An operator who deletes the named line on `org/a`'s origin leaves `org/b`'s older line of `batch−P,A`, and D (`org/b`, `Depends on: P`) continues it without P's merge.
  - A human should decide whether multi-repo batches with a shared base name are in scope. If they are, the message needs to say which origin, which the brief froze as "forms unchanged".
- **Low-risk note, not reproduced: a lost stop can leak into a surviving stop's text.** One copy of the record is shared by every stop of a target's carry fold (`flow.py:2602`), and each stop's text is fixed when it raises (`integrate.py:1849`). After the fold, `_built_on_skipped` (`integrate.py:732-735`, `:2784`) can replace an *earlier* failed id's message.
  - Case: C, X, Y are all clean when read, all squash-merged in the gap between read and fetch, and X is built on C. Y's text then says "for this batch without …, issue_C, issue_X, issue_Y". X's message is replaced, so X is not kept in the record. `_every_step` reads Y's text as "re-issue without X". A later `_runnable` hold on another base reads the record, which lacks X, and names the line of the batch that still has X.
  - It needs three squash merges inside that gap, so it is unlikely. I'm noting it as the inverse of the iteration-4 rule; I'm not asking for a rebuild.
- **Claim wording.** The `_carry_finished` docstring (`flow.py:2523-2531`, "only then prints any line") and `docs/07-crosscutting.md:895` ("The carry's lines know every prerequisite the carry asks to re-issue without, on every target") overstate it. A carry fold stop's text is fixed at raise time, so a stop on the first target (in sorted order) does not know a later target's stop id. Taking the union of all lines covers this (the later stop names the earlier target's lines whenever that target has a drop), and my two-target probe P2 passed. So it is wording only.

## The verdict

- **What I tried and could not break:**
  - Legs (b), (b2), (c), (f) and the iteration-1 follow-ups, rerun as shipped.
  - Probe P1: the carry keeps a fold stop's id, one target. Passes.
  - Probe P2: two targets, with a counting carry stop on `release`. Passes.
  - The `_rerun_puts_on_line` forecast (`flow.py:1768`) against `_closure_members` (`flow.py:1705`). That walk only finds a seam past an edge from `d` to a bundle of the re-run's batch, so the forecast holds whenever own bases are on.
  - The iteration-4 rule outside the carry. The in-run fold raises straight out and prints the stop (`flow.py:4275`). Every held own-base build is printed (`flow.py:4151`).
  - The union in general: each later change to the record names its lines on every base that has a dropped edge (`integrate.lines_unchecked`).
- I found no claim in `check-gates.json` that is wrong on substance. The only weak row is C5's empty pass, covered above.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_912 (squash-recovery-names-the-rerun-line)

Lens: bugs the patch adds, plus reuse/simplification. Advisory only. Line numbers are on the patched tree at `$PDCA_TARGET`.

Gate evidence agrees with what I read: C4 is red on the base (10 failures, e.g. leg (b) `D built on pdca-integration/main-r573f15b4a530 … which lacks f6c466c9ed9d`) and green with the fix. T3 runs 3040 tests OK. All three findings from the last round have a fix and a test: the symmetric conflict check (`flow.py:1768`, `waves.conflict_map`), the record passed through to the own-base build (`flow.py:1858`, `integrate.py:1254`), and the judged-has-merge line (`flow.py:1396`).

## Findings

- NEEDS-HUMAN [impl] — Two stops in one carry fold share a single copy of the record, so a kept stop can name a line built on a lost stop's id. `template/src/pdca_harness/flow.py:2602` makes one `stops = rerun.copy()` per target fold. Each gone-branch stop calls `leave_out` on that copy before it builds its message (`template/src/pdca_harness/integrate.py:1836`, `:1849`). Take two never-counting squash-merged ids X then Y on one target. Y's message (its `DROP_PREREQ` line) names the line of "batch without …, X, Y". Then `_built_on_skipped` (`integrate.py:733`, `:2792`) replaces X's skip text with a "holds the work of …" text, because X's PR head still resolves through `pr_heads`. The take loop (`flow.py:2638-2640`) then correctly drops X but keeps Y. So the run never tells the operator to re-issue without X, yet Y's printed line names a batch without X. The prescribed re-run (batch minus Y, X still in) may have a line no message names. This is the iteration-4 rule again, inside one fold. Fix: give each stop its own snapshot of `rerun` as it was before the fold (or rebuild the kept stops' messages after the take). Add a leg with two gone ids on one target where only the first is overwritten.
- NEEDS-HUMAN [impl] — `lines_unchecked` drops the repo when it skips the caller's own base. `template/src/pdca_harness/integrate.py:2011` filters `rerun.drops` by `b != but` only. The keys are `(repo, base)`, and `_gone_branch` passes `but=base` for its own target. In a multi-repo run where two repos both target `main`, a drop recorded on `(repoB, main)` is hidden when the stop is on `(repoA, main)`. The message then names the line only through `reissue_line`, with nothing saying it also has to be deleted on repoB's origin. Line names hash only the base (`integration_branch`), so the branch name is the same. What gets lost is the hint that it lives on a second origin. Low impact, since messages say "on origin" without a repo anyway. Fix: compare the full `(repo, base)` pair. That needs `_gone_branch` to pass `(repo_spec, base)` and needs the repo keys to use the same form as the one `_runnable` and `_carry_finished` record.
- `template/src/pdca_harness/flow.py:2574-2662` (simplification note, no bug found): the carry loop split into judge / record / fold / print is correct as written. One side effect: a "carried … onto" line is now printed only in step 4, so if a later target's fold raises something that is not an `IntegrationError`, the earlier target's carried line never prints, though `integ` was already updated. That exception stops the run anyway, so this is only something to know about.
- `template/src/pdca_harness/flow.py:1396` (nit): in `(rerun.without and x != mine)`, the `x != mine` part is close to dead code. When `without` is non-empty, the non-naming line hashes a different batch from the run's own line. It's harmless. Keep it only if it's meant as a guard against hash collisions.

The new helpers (`Rerun`, `rerun_lines`, `reissue_line`, `lines_unchecked`, `_rerun_puts_on_line`) reuse `integration_branch`, `waves.conflict_map` and `declared_deps` and don't copy them. I found no other duplicated logic. The test helper `_every_step` follows the parsing contract in the brief, and the new legs run production code through `_drive_and_act`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm the recorded path-based merged/closed/rejected prior-art checks and accept the planned recovery-only scope — the supplied target has one snapshot commit and no remotes, so historical overlap cannot be independently settled here; brief.md:149, brief.md:169, docs/07-crosscutting.md:1041.
- [ ] Validation — fitness-to-purpose — Accept the operator contract of deleting every named line and naming all added IDs or none — the exercised reruns preserve merge ancestry, but alternative batches and continued lines after dropped edges remain outside that protection; docs/07-crosscutting.md:1037, docs/07-crosscutting.md:1042, reviewer-probe.log:14.
- [ ] **Nothing tests the path where the carry keeps a fold stop's id in the shared record** (`template/src/pdca_harness/flow.py:2638-2640`, `rerun.take(stops, name)`). I replaced that call with `pass` in a scratch copy. All 130 tests in `test_stack_squash_merge.py` still pass. Leg (f) only covers the opposite case, where the stop's message is lost. **A case that catches it** (probe P3, ReissueCarry fixture):
- [ ] **Two repos that share a base name (multi-repo).** `lines_unchecked` drops every recorded target whose *base name* equals `but` (`template/src/pdca_harness/integrate.py:2011`, `b != but`). But the record keys drops by `(repo, base)` (`integrate.py:1918`, `:1838`; `flow.py:1382`), and several repos per run are supported (`config.py:838`, `[publisher.checkouts]`). The message says "delete it on origin" and never names the repo (`integrate.py:2023`).
- [ ] Two stops in one carry fold share a single copy of the record, so a kept stop can name a line built on a lost stop's id. `template/src/pdca_harness/flow.py:2602` makes one `stops = rerun.copy()` per target fold. Each gone-branch stop calls `leave_out` on that copy before it builds its message (`template/src/pdca_harness/integrate.py:1836`, `:1849`). Take two never-counting squash-merged ids X then Y on one target. Y's message (its `DROP_PREREQ` line) names the line of "batch without …, X, Y". Then `_built_on_skipped` (`integrate.py:733`, `:2792`) replaces X's skip text with a "holds the work of …" text, because X's PR head still resolves through `pr_heads`. The take loop (`flow.py:2638-2640`) then correctly drops X but keeps Y. So the run never tells the operator to re-issue without X, yet Y's printed line names a batch without X. The prescribed re-run (batch minus Y, X still in) may have a line no message names. This is the iteration-4 rule again, inside one fold. Fix: give each stop its own snapshot of `rerun` as it was before the fold (or rebuild the kept stops' messages after the take). Add a leg with two gone ids on one target where only the first is overwritten.
- [ ] `lines_unchecked` drops the repo when it skips the caller's own base. `template/src/pdca_harness/integrate.py:2011` filters `rerun.drops` by `b != but` only. The keys are `(repo, base)`, and `_gone_branch` passes `but=base` for its own target. In a multi-repo run where two repos both target `main`, a drop recorded on `(repoB, main)` is hidden when the stop is on `(repoA, main)`. The message then names the line only through `reissue_line`, with nothing saying it also has to be deleted on repoB's origin. Line names hash only the base (`integration_branch`), so the branch name is the same. What gets lost is the hint that it lives on a second origin. Low impact, since messages say "on origin" without a repo anyway. Fix: compare the full `(repo, base)` pair. That needs `_gone_branch` to pass `(repo_spec, base)` and needs the repo keys to use the same form as the one `_runnable` and `_carry_finished` record.
- [ ] **The prerequisite has not landed, but the brief treats it as landed.** `dependency-state.json` gives `"911": {"exists": true, "state": "PLANNED"}`. The brief disagrees with that in several places:
- [ ] **"Computed once per run" contradicts the brief's own invariant and leg (b2).**
- [ ] **The success criterion depends on a test-side parser the builder writes, so it can be satisfied by construction.**
- [ ] **One "Cases" line has no test leg and cannot be verified as written.** The brief says: "Fail-closed: when the run cannot tell whether a prescribed re-run would continue a line … that dependent's message names every such line it can name." Nothing in (b)–(f) exercises it, and "every such line it can name" has no deterministic oracle. Either add a leg, for example the `unjudged` path at `flow.py:873` / `:915` with an out-of-batch carryable id, or drop the line from Cases.
- [ ] **The scope still holds several logical changes, which is the reason the parent was sent back four times** (the brief notes the prior attempts went back "as oversized"). This child bundles:
- [ ] **The tracker thread is missing, so the brief's framing could not be checked against it.** This sandbox has no `notes.json` and no `sources/` directory (Glob of the cwd shows only `brief.md`, `dependency-state.json` and `.claude/`). The Plan-decision numbering ("decision 2/3/4") and the #626 / #861 iteration-v4 evidence are cited only by paths under `/home/eddie/pdca/pdca-pdca/results/…`. Those paths are outside this review's inputs and I did not read them. Whether a maintainer constraint in the #912 / #861 thread contradicts the all-or-none rule or the union-only reading is unverified. The human should confirm those decisions against the thread at sign-off.
- [ ] T5 Judgment — Confirm the path-based prior-art disposition and accept the bounded advice-only recovery scope — the brief records merged and closed/rejected checks, but this target has one snapshot commit and no remotes, so overlap cannot be independently settled here; brief.md:169, docs/07-crosscutting.md:1035.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — **Nothing tests the path where the carry keeps a fold stop's id in the shared record** (`template/src/pdca_harness/flow.py:2638-2640`, `rerun.take(stops, name)`). I replaced that call with `pass` in a scratch copy. All 130 tests in `test_stack_squash_merge.py` still pass. Leg (f) only covers the opposite case, where the stop's message is lost. **A case that catches it** (probe P3, ReissueCarry fixture):; Two stops in one carry fold share a single copy of the record, so a kept stop can name a line built on a lost stop's id. `template/src/pdca_harness/flow.py:2602` makes one `stops = rerun.copy()` per target fold. Each gone-branch stop calls `leave_out` on that copy before it builds its message (`template/src/pdca_harness/integrate.py:1836`, `:1849`). Take two never-counting squash-merged ids X then Y on one target. Y's message (its `DROP_PREREQ` line) names the line of "batch without …, X, Y". Then `_built_on_skipped` (`integrate.py:733`, `:2792`) replaces X's skip text with a "holds the work of …" text, because X's PR head still resolves through `pr_heads`. The take loop (`flow.py:2638-2640`) then correctly drops X but keeps Y. So the run never tells the operator to re-issue without X, yet Y's printed line names a batch without X. The prescribed re-run (batch minus Y, X still in) may have a line no message names. This is the iteration-4 rule again, inside one fold. Fix: give each stop its own snapshot of `rerun` as it was before the fold (or rebuild the kept stops' messages after the take). Add a leg with two gone ids on one target where only the first is overwritten.; `lines_unchecked` drops the repo when it skips the caller's own base. `template/src/pdca_harness/integrate.py:2011` filters `rerun.drops` by `b != but` only. The keys are `(repo, base)`, and `_gone_branch` passes `but=base` for its own target. In a multi-repo run where two repos both target `main`, a drop recorded on `(repoB, main)` is hidden when the stop is on `(repoA, main)`. The message then names the line only through `reissue_line`, with nothing saying it also has to be deleted on repoB's origin. Line names hash only the base (`integration_branch`), so the branch name is the same. What gets lost is the hint that it lives on a second origin. Low impact, since messages say "on origin" without a repo anyway. Fix: compare the full `(repo, base)` pair. That needs `_gone_branch` to pass `(repo_spec, base)` and needs the repo keys to use the same form as the one `_runnable` and `_carry_finished` record.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
