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

Review #912: make squash/rebase recovery advice name every integration line that the prescribed re-run could continue, across targets and successive stops.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The union-of-advice invariant, all-or-none additions, and real-git legs make the intended recovery outcome falsifiable; brief.md:28, brief.md:94, brief.md:141. |
| C2 Reproduction (red pre-fix) | PASS | Following the printed steps on the pre-fix production tree lets D finish without its prerequisite merge; independently reproduced 12 assertion failures plus one new-API error, with the two-target ancestry failure at reviewer-red.log:397 and totals at reviewer-red.log:406. |
| C3 Change | PASS | The four changed files address the stated recovery invariant and document its operational limits; no unrelated behavior change was found, and whitespace validation passed; template/src/pdca_harness/flow.py:4024, docs/07-crosscutting.md:1046. |
| C4 Verification (red→green) | PASS | With the same tests retained, stashing production changes reproduced red and restoring them passed all 133 cases, including the required recovery legs; reviewer-red.log:408, reviewer-green.log:154, template/tests/test_stack_squash_merge.py:2102. |
| C5 Causal adequacy | PASS | Cross-target omissions and surviving stop advice must agree before edges are dropped; the kept/lost-stop regressions now discriminate both mistakes, and independent mutations were detected; template/src/pdca_harness/flow.py:2643, template/src/pdca_harness/flow.py:2651, reviewer-mutations.log:21, reviewer-mutations.log:39. |
| T1 Structure | PASS | Recovery advice has one run-owned record shared with carry, dependent holds, folds, and own-base failures, with tentative carry stops reconciled before publication; template/src/pdca_harness/flow.py:4024, template/src/pdca_harness/flow.py:4151, template/src/pdca_harness/integrate.py:1896. |
| T2 Shape | PASS | The revised guide explicitly requires deleting the union on each origin and explains uncovered re-runs; independent docs lint, 70-page render, link audit, and diff whitespace checks passed; docs/07-crosscutting.md:1042, reviewer-docs.log:1, reviewer-docs.log:4, gate-logs/host-ci-docs.log:15. |
| T3 Runtime | PASS | The independent offline suite passed 3,043 tests with two skips; frozen evidence also shows 52 root tests and the render/update coverage passing, while this interpreter's root re-run lacked Copier; reviewer-suite.log:1976, gate-logs/T3-suite.log:83, reviewer-root-suite.log:6. |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the substantive contribution audit is mandatory at publish, as the deferred gate records; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm this child's breadth and current path-based prior art — Plan leaves splitting to sign-off, and the supplied single-commit snapshot cannot independently settle merged or closed/rejected history; brief.md:192, brief.md:169. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether union/all-or-none recovery and unchecked continued lines after edge removal are acceptable, and discharge live GitHub validation — host behavior was stubbed, while the project calls for a human-started live run after stack changes; docs/07-crosscutting.md:1038, docs/07-crosscutting.md:1050, CONTRIBUTING.md:46, AGENTS.md:15. |

The disposable target was readable, contained the expected patch, and restored cleanly after the production-only stash/pop. Its synthetic base is `10b78cb` (labelled pre-fix base `665fae3b528d6ac9a03213cc0cd9658b4fcff5f2`). All source citations above refer to that target with the patch applied. No target-state staleness or independently confirmed patch defect was found.

Independent evidence:

- From `target/template`, ran `PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge` with production changes stashed, then restored: 133 cases, 12 failures and one error → 133 passing. The error is the added multi-repo test referencing the absent pre-fix `integrate.Rerun`; the other twelve are behavioral assertions, including missing merge ancestry. Leg (f), which must stay green on both trees, did not fail in the red run.
- Ran `PYTHONPATH=src python3 -m unittest discover -s tests`: 3,043 tests, two skips, exit 0. Logs are `reviewer-red.log`, `reviewer-green.log`, and `reviewer-suite.log`.
- In-memory mutations that omitted a kept stop from the shared state, or retained its unreconciled wording, each failed its corresponding new regression. The latter actually rebuilt D without P's merge (`reviewer-mutations.log:39`). Production files were not changed by these probes.
- Re-ran docs lint and `render_site.py --out ../review-site --check`, the available production-import scanner, and `git diff --check`. The import scanner is only a new-file heuristic; it has no added test module to inspect here. Production-path confidence comes from the real-git tests and mutations, not that heuristic's green status.

The instance-scoped gate wrappers are unavailable here; their absence is expected. Every configured gate has a readable frozen log. Those logs show both C4 legs, docs and host-CI link audits, root and driver suite success, the limited production-path heuristic, and the deferred publish audit. The local root-suite command exited 77 because `/usr/bin/python3` cannot import Copier; it did not reproduce render/update coverage. This is a local host caveat, not a patch failure or an unsatisfied dependency in the frozen run, whose root suite actually executed successfully.

For the human decisions: `brief.md:169` records a prior-art check by all four affected paths, including closed-unmerged PRs, but `git log --all -- <those paths>` in this supplied target returns only the synthetic base and it has no remotes. Refresh that check in the maintained repository before sign-off. The brief explicitly retains the scope decision from Plan; no new scope expansion beyond the supplied carry-forward requirements was identified.

Live host behavior remains unexercised by this review and by the supplied gates. The local fixture can exhibit the forbidden missing-merge failure, so it establishes the specified offline recovery result; it does not establish real GitHub behavior. `CONTRIBUTING.md:39` provides the live procedure, and `AGENTS.md:15` reserves starting it to a human. In the authorized sandbox, use a work directory beneath the supplied writable root and run:

```bash
mkdir -p review-live
python3 tools/live/stack_mode_live.py preflight
python3 tools/live/stack_mode_live.py setup --workdir "$PWD/review-live"
python3 tools/live/stack_mode_live.py run --workdir "$PWD/review-live"
python3 tools/live/stack_mode_live.py judge --workdir "$PWD/review-live"
```

Require complete passing observations rather than an incomplete judge result. For the specific recovery promise, compare the run's named lines with the re-run batch after all prescribed omissions/additions, delete every named line on its own origin, and confirm each completed dependent's recorded base contains its prerequisite merge. Also accept explicitly that partial additions, out-of-batch recovery, and continued lines whose prerequisite edges were removed are outside the promise (`docs/07-crosscutting.md:1046`). The supplied integration document is a generic template with its human-only enumeration still TODO (`template/docs/INTEGRATION.md.jinja:80`), so it supplies no additional concrete project-specific checks.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue #912 (squash-recovery-names-the-rerun-line)

Short version: I could not break the fix. I found one test gap the builder can close.

## What I re-ran

- **Green leg.** I re-ran it at `$PDCA_TARGET`: `PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge` from `template/` gives 133 tests, OK.
- **Red leg.** I took this from the frozen `gate-logs/C4-verify.log`: 12 failures and 1 error on the base. All 12 failures are the behavioral assertion: the dependent is COMPLETE on a line without the merge (`_assert_built_with`). None is a text-only assertion. Leg (f) passes on both sides, as the brief says it should.
- **Production path.** The C5 gate passed without checking anything ("patch adds no new test file"), so I read the tests myself. The legs drive `flow._drive_and_act` with only the leaves stubbed (Do, publish, `gh`). `_merged_once` wraps `flow._fold_lines` only to time a merge, and it calls the real function. Nothing here copies production code.
- **Helper leniency.** `_every_step` deletes every line name it sees, whatever the sentence around it, including "carried … onto L" lines. That could let a leg pass on a line no message told the operator to delete. I checked every leg: each one also asserts that the line that matters appears in a delete sentence. So no leg passes only because the helper deletes too much.

## Findings

- NEEDS-HUMAN [impl] — **Nothing tests the edge drop that a dependent's own hold records.** The line is `template/src/pdca_harness/flow.py:1382`, `rerun.drop_on((repo, base), …)` in `_runnable`. I replaced it with `pass` in a scratch copy and all 133 tests in `test_stack_squash_merge.py` still pass. They pass because every leg either has the carry record the drop (P is in the batch), or has the dependent's own message name the line. The one leg where a later hold asks to name an id, `tests/test_stack_squash_merge.py:2217`, prints C's naming hold *before* D's drop hold, because C sorts first. So the later message never depends on the recorded drop. The code itself is correct. I ran this probe against it, and it passes with the line in place and fails with it removed:
  - Batch `A, Z`, one target.
  - A has `Depends on: P` and `Conflicts with: O`. Z has `Depends on: O`.
  - O is finished, with its PR open, so it can be carried. P is squash-merged, its branch is deleted, and its record is `_onto_record("P")`, which never counts.
  - An older line of `A, Z, O` holds O but not P's merge.
  - A's hold prints first: "drop issue_P from issue_A's brief, then re-run". It names no line.
  - Z's hold then names O. With `:1382` in place, it adds "Naming issue_O too gives the re-run another line, pdca-integration/main-re9deaddf732d … delete it on origin if it is there", because `lines_unchecked` (`integrate.py:2041`) finds the drop A's hold recorded.
  - With `:1382` removed, Z says nothing about lines. Following every printed step gives the re-run `A, Z, O`, and A is COMPLETE on `pdca-integration/main-re9deaddf732d`, which lacks P's merge.
  - A second probe with two naming holds (Y names O1, Z names O2, then the all-or-none rule) shows the same pattern.

  Fix: add a leg shaped like this, where the hold asking for the drop prints before the hold asking to name an id. A variant where a later counting stop (base hold or fold) leaves an id out after a hold-recorded drop would pin the `but=None` branch too.

- **One "red" in C4 is a missing symbol, not a failed assertion.** `test_a_drop_asked_on_another_repo_with_the_same_base_is_named_with_that_repo` (`tests/test_stack_squash_merge.py:546`, `:554`) calls `integrate.Rerun(...)` and `fold(..., rerun=…)` directly. On the base it errors with `AttributeError: module 'pdca_harness.integrate' has no attribute 'Rerun'`. So C4's "red without the fix" is only a behavioral red for the other 12. This bends the brief's test rule ("import only modules, never a symbol the change adds"), so that the base run fails on assertions. The builder says so in the file docstring (`:38`), and the one-origin fixture cannot build a two-repo run. Still, the repo-keyed `lines_unchecked` fix from the iteration-2 finding has no end-to-end evidence, only a hand-built record. This is advisory only, and I don't think it needs a rebuild.

## Refutation attempts that failed

- **Soundness of `_rerun_puts_on_line` (`flow.py:1768`).** Compared with `_closure_members` (`flow.py:1705`), every seam is reached through a first-hop edge to a bundle of the re-run's batch (built, finished or bare), or through `d`'s own `Stacks on` / `Onto branch`. The function checks exactly those, plus the symmetric `conflict_map`. I found no way for a re-run to put `d` on a line that it misses. `on_line is None` (no own bases) only happens with publishing off or a stub publisher, where no squash hold prints.
- **Ordering of record changes.** Every later change to the record names lines on every base with a recorded drop, with no filter:
  - a naming hold, via `lines_unchecked(naming=True)`, `flow.py:1362`
  - a counting stop, via `but=None`
  - a non-counting stop, via `reissue_line` plus the other bases
  
  A drop hold names its own base's lines for its dependent. So whichever message last changes the re-run names its line on every drop base. Probes P1 and P2 confirm this when the naming hold prints after the drop.
- **The iteration-4 rule.** In-run fold stops always raise (`skipped is None`) and print as "wave k did not integrate". Base-build stops go straight into `held` (`flow.py:1868`), and `_announce_base_holds` always prints them, including on the stopping path. Carry stops are taken only while their message survives, then rebuilt from the final record.
- **Surviving mutants, both harmless:**
  - Dropping `judged` from `now` (`flow.py:1393`). `_rerun_puts_on_line` already covers it.
  - Recording carry-fold stops into a fresh `Rerun` instead of `rerun.copy()` (`flow.py:2607`). `take` plus `again` rebuild every kept message from the shared record anyway.
- **Mutants the tests do catch:** removing `take`, removing `again`, `_rerun_puts_on_line → False`, ignoring conflict edges, not passing `rerun` to `build_bundle_base`, always skipping the stop's own target, dropping the carry's `drop_on`, dropping the naming-hold lines, and removing the judged-but-left-out rule. Each turns at least one leg red.
- **Suite.** T3's driver suite (3043 tests, `gate-logs/T3-suite.log`) passed, so `test_flow_*` and the existing message assertions are intact. The test diff changes no existing assertion, only the module docstring.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #912 (squash-recovery-names-the-rerun-line)

Lenses: bugs the patch introduces, and reuse / simplification / efficiency. Line numbers are
on the patched target at `$PDCA_TARGET`. I found no logic bug in the production change. I
traced the shared record (`integrate.Rerun`) through all four places that write to it: the
carry, the `_runnable` hold, the in-run fold stop and the own-base build stop. In each place
an id goes into the record only next to a message that is printed. The in-run fold passes
`skipped=None`, so a gone-branch stop always re-raises and gets printed
(`integrate.py:701-703`). A carry stop is taken from its copy only while its message still
stands, and `again` then rebuilds it from the full record. The gates are green: C4 is red
before the fix and green after, and T3 passes with 3043 tests.

- NEEDS-HUMAN [impl] — `template/tests/test_stack_squash_merge.py:554` builds
  `integrate.Rerun(batch)` and calls `rerun.drop_on(...)`. `:566-567` then checks the private
  `rerun.drops` dict. The brief's test rule says "import only modules, never a symbol the
  change adds". On the base this test fails with `AttributeError: module
  'pdca_harness.integrate' has no attribute 'Rerun'` (`gate-logs/C4-verify.log:327`) instead
  of failing on what it checks. It is the only C4 red-run ERROR. Every other new leg fails on
  "built on … which lacks <merge>". The test also ties itself to the record's internal
  layout. Fix: drive the two-repo case through `flow`, or, since the fixture has one origin,
  check only the printed message. Drop the `rerun.drops` assertion. If the test has to seed
  the record, say in build-notes that it breaks the import rule.

- `template/src/pdca_harness/flow.py:1406-1427` (the `stale` and `elif reruns` branches of
  `_runnable`), `integrate.py:2046-2055` (`lines_unchecked`) and `integrate.py:2014-2028`
  (`reissue_line`) each build their own "delete X and Y on origin if it is / they are there"
  sentence. Each handles singular vs plural by hand and uses the same
  `f"{s[:1].upper()}{s[1:]}"` capitalising trick (`flow.py:1410`, `:1427`;
  `integrate.py:2055`). One small helper for "name these lines to delete" plus one
  capitalise helper would cut about 20 lines and stop the three wordings from drifting
  apart. `_every_step` reads branch names by pattern, so the tests would not catch a wording
  drift. Simplification only, not a defect.

- `template/src/pdca_harness/integrate.py:1896-1985` (`Rerun`): the record keeps message
  closures (`says`) and their last output (`said`) next to the plain data (`without`,
  `named`, `drops`). It needs the closures so `_carry_finished` can rebuild a carry-fold stop
  after all folds finish (`flow.py:2650-2651`). That use stays inside the carry. In-run and
  own-base stops write `says`/`said` into the run's record, and nothing reads them back. A
  carry-local map of `name → say` would keep `Rerun` as plain data. Optional cleanup, no
  behaviour change.

- `template/src/pdca_harness/flow.py:1768-1788` (`_rerun_puts_on_line`) reads every batch
  member's brief (`waves.conflict_map` over `[d, *others]`) once per line candidate per held
  dependent. It only runs on the squash-hold path, behind `now or …`, which skips it in the
  common case. The cost is negligible, so no change is needed.

The diff is otherwise clean on both lenses. I found no off-by-one, leaked resource, or
missed error path. The `_carry_finished` loop split keeps the per-target `why`/`causes`
dicts by reference (`flow.py:2584`, used again at `:2650`), so the in-place updates in step 3 reach
the prints in step 4. `partners` moved from per-target to shared, which is safe because
bundle names are unique across targets.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm this child's breadth and current path-based prior art — Plan leaves splitting to sign-off, and the supplied single-commit snapshot cannot independently settle merged or closed/rejected history; brief.md:192, brief.md:169.
- [ ] Validation — fitness-to-purpose — Decide whether union/all-or-none recovery and unchecked continued lines after edge removal are acceptable, and discharge live GitHub validation — host behavior was stubbed, while the project calls for a human-started live run after stack changes; docs/07-crosscutting.md:1038, docs/07-crosscutting.md:1050, CONTRIBUTING.md:46, AGENTS.md:15.
- [ ] **Nothing tests the edge drop that a dependent's own hold records.** The line is `template/src/pdca_harness/flow.py:1382`, `rerun.drop_on((repo, base), …)` in `_runnable`. I replaced it with `pass` in a scratch copy and all 133 tests in `test_stack_squash_merge.py` still pass. They pass because every leg either has the carry record the drop (P is in the batch), or has the dependent's own message name the line. The one leg where a later hold asks to name an id, `tests/test_stack_squash_merge.py:2217`, prints C's naming hold *before* D's drop hold, because C sorts first. So the later message never depends on the recorded drop. The code itself is correct. I ran this probe against it, and it passes with the line in place and fails with it removed:
- [ ] `template/tests/test_stack_squash_merge.py:554` builds `integrate.Rerun(batch)` and calls `rerun.drop_on(...)`. `:566-567` then checks the private `rerun.drops` dict. The brief's test rule says "import only modules, never a symbol the change adds". On the base this test fails with `AttributeError: module 'pdca_harness.integrate' has no attribute 'Rerun'` (`gate-logs/C4-verify.log:327`) instead of failing on what it checks. It is the only C4 red-run ERROR. Every other new leg fails on "built on … which lacks <merge>". The test also ties itself to the record's internal layout. Fix: drive the two-repo case through `flow`, or, since the fixture has one origin, check only the printed message. Drop the `rerun.drops` assertion. If the test has to seed the record, say in build-notes that it breaks the import rule.
- [ ] **The prerequisite has not landed, but the brief treats it as landed.** `dependency-state.json` gives `"911": {"exists": true, "state": "PLANNED"}`. The brief disagrees with that in several places:
- [ ] **"Computed once per run" contradicts the brief's own invariant and leg (b2).**
- [ ] **The success criterion depends on a test-side parser the builder writes, so it can be satisfied by construction.**
- [ ] **One "Cases" line has no test leg and cannot be verified as written.** The brief says: "Fail-closed: when the run cannot tell whether a prescribed re-run would continue a line … that dependent's message names every such line it can name." Nothing in (b)–(f) exercises it, and "every such line it can name" has no deterministic oracle. Either add a leg, for example the `unjudged` path at `flow.py:873` / `:915` with an out-of-batch carryable id, or drop the line from Cases.
- [ ] **The scope still holds several logical changes, which is the reason the parent was sent back four times** (the brief notes the prior attempts went back "as oversized"). This child bundles:
- [ ] **The tracker thread is missing, so the brief's framing could not be checked against it.** This sandbox has no `notes.json` and no `sources/` directory (Glob of the cwd shows only `brief.md`, `dependency-state.json` and `.claude/`). The Plan-decision numbering ("decision 2/3/4") and the #626 / #861 iteration-v4 evidence are cited only by paths under `/home/eddie/pdca/pdca-pdca/results/…`. Those paths are outside this review's inputs and I did not read them. Whether a maintainer constraint in the #912 / #861 thread contradicts the all-or-none rule or the union-only reading is unverified. The human should confirm those decisions against the thread at sign-off.
- [ ] T5 Judgment — Confirm the path-based prior-art disposition and accept the bounded advice-only recovery scope — the brief records merged and closed/rejected checks, but this target has one snapshot commit and no remotes, so overlap cannot be independently settled here; brief.md:169, docs/07-crosscutting.md:1035.
- [ ] T5 Judgment — Confirm the recorded path-based merged/closed/rejected prior-art checks and accept the planned recovery-only scope — the supplied target has one snapshot commit and no remotes, so historical overlap cannot be independently settled here; brief.md:149, brief.md:169, docs/07-crosscutting.md:1041.
- [ ] **Two repos that share a base name (multi-repo).** `lines_unchecked` drops every recorded target whose *base name* equals `but` (`template/src/pdca_harness/integrate.py:2011`, `b != but`). But the record keys drops by `(repo, base)` (`integrate.py:1918`, `:1838`; `flow.py:1382`), and several repos per run are supported (`config.py:838`, `[publisher.checkouts]`). The message says "delete it on origin" and never names the repo (`integrate.py:2023`).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — **Nothing tests the edge drop that a dependent's own hold records.** The line is `template/src/pdca_harness/flow.py:1382`, `rerun.drop_on((repo, base), …)` in `_runnable`. I replaced it with `pass` in a scratch copy and all 133 tests in `test_stack_squash_merge.py` still pass. They pass because every leg either has the carry record the drop (P is in the batch), or has the dependent's own message name the line. The one leg where a later hold asks to name an id, `tests/test_stack_squash_merge.py:2217`, prints C's naming hold *before* D's drop hold, because C sorts first. So the later message never depends on the recorded drop. The code itself is correct. I ran this probe against it, and it passes with the line in place and fails with it removed:; `template/tests/test_stack_squash_merge.py:554` builds `integrate.Rerun(batch)` and calls `rerun.drop_on(...)`. `:566-567` then checks the private `rerun.drops` dict. The brief's test rule says "import only modules, never a symbol the change adds". On the base this test fails with `AttributeError: module 'pdca_harness.integrate' has no attribute 'Rerun'` (`gate-logs/C4-verify.log:327`) instead of failing on what it checks. It is the only C4 red-run ERROR. Every other new leg fails on "built on … which lacks <merge>". The test also ties itself to the record's internal layout. Fix: drive the two-repo case through `flow`, or, since the fixture has one origin, check only the printed message. Drop the `rerun.drops` assertion. If the test has to seed the record, say in build-notes that it breaks the import rule.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
