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

Review #912: make stack-mode squash/rebase recovery name every integration line the prescribed rerun could continue.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The invariant is falsifiable across targets, later stops and added ids; the brief explicitly limits coverage to following the combined printed advice (brief.md:90, brief.md:121). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing production while retaining the patched tests produced 15 assertion failures among 135 executed tests, including dependents built without the merge; no import errors (reviewer-red.log:154, reviewer-red.log:449). |
| C3 Change | PASS | The four affected files stay within recovery advice, its shared record, regression coverage and operator documentation; the restored target diff exactly matches patch.diff (template/src/pdca_harness/flow.py:4024, docs/07-crosscutting.md:891). |
| C4 Verification (red→green) | PASS | Restoring production independently changed the same 135-test run from 15 failures to green; frozen C4 evidence agrees (reviewer-green.log:154, gate-logs/C4-verify.log:616). |
| C5 Causal adequacy | PASS | The demonstrated naming defect is addressed across carry, hold, fold and own-base stops; surviving carry stops are rebuilt from the final retained record, and the independent two-added-id probe rebuilt D with the merge (template/src/pdca_harness/flow.py:1380, template/src/pdca_harness/flow.py:1861, template/src/pdca_harness/flow.py:2643, reviewer-probe.log:14). |
| T1 Structure | PASS | One driver-owned record coordinates deterministic advice; it is passed through the existing integration boundaries and does not enter model control flow (template/src/pdca_harness/flow.py:4024, template/src/pdca_harness/integrate.py:1896). |
| T2 Shape | PASS | Independent docs lint, 70-page rendering/link audit, six checker tests, 629 relative-link checks, ADR index and git diff --check passed (reviewer-docs.log:3, reviewer-doc-checkers.log:9; docs/07-crosscutting.md:1043). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to accept the separate-origin coverage limit — 3,045 offline tests pass, but distinct origins were not exercised: the two-repo regression aliases both repos to one checkout and asserts wording; live GitHub evidence is also absent (reviewer-suite.log:1976, template/tests/test_stack_squash_merge.py:2541, CONTRIBUTING.md:41). |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the deferred gate explicitly owes the substantive audit to its publish rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm the path-based prior-art check remains current — the brief records merged and closed/rejected work on all four affected paths, but this target has one synthetic commit and no remotes, so upstream equivalence cannot be independently settled here (brief.md:169). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the operator recovery contract — users must delete the union of named lines on their respective origins and name all added ids or none; other batch compositions and continued lines after dropped edges remain unchecked (docs/07-crosscutting.md:1038, docs/07-crosscutting.md:1048). |

Source paths above are relative to `$PDCA_TARGET`; brief, frozen logs and reviewer evidence paths are relative to the review sandbox. The target was usable, its prerequisite behavior was present, and its final uncommitted diff was byte-for-byte identical to the input patch. No confirmed implementation defect was found.

Independent verification used `TMPDIR` inside this sandbox. I stashed only the production and documentation paths, retained the patched test module, ran its 135 tests red, restored the stash, and ran the same selection green. The full offline driver suite then passed 3,045 tests with two skips. `reviewer-probe.py` additionally exercised two out-of-batch ids together: the printed all-or-none instruction was present, following every step deleted the older line, and D completed on a tip containing P's merge. No production source was edited by the reviewer.

The instance-root gate wrappers are not available here. I read all six frozen gate logs rather than invoking the template's unimplemented verifier skeleton. The production-path scanner's frozen result only says no new test file was added; direct inspection and execution of `ReissueCarry._run` establish that these added cases actually call `flow._drive_and_act` (template/tests/test_stack_squash_merge.py:615). The available reference scanner was also rerun; it imposes no substantive assertion on edits to existing test files. The root render/update suite could not be independently rerun with this interpreter because Copier is absent and the synthetic target has no release tags; its captured log shows all 52 cases passing, including update compatibility (gate-logs/T3-suite.log:69, gate-logs/T3-suite.log:83). This is a local rerun limitation, not a failed patch verification.

For the remaining host exercise, a human with the private sandbox token can follow CONTRIBUTING.md:47 from the patched repository: run `python3 tools/live/stack_mode_live.py preflight`, then `setup --workdir <workspace>/live-review`, `run --workdir <workspace>/live-review`, and `judge --workdir <workspace>/live-review`. Inspect the generated report, including the squash-merge observation; this standard scenario does not itself prove the two-origin recovery case. For that coverage decision, the existing wording-only case can be replayed with `cd template && PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge.ReissueCarry.test_a_drop_asked_on_another_repo_with_the_same_base_is_named_with_that_repo`; its passing result establishes the repo-qualified message, not independent branch deletion on two origins.

The prior-art investigation here ran `git log --oneline --all --` with exactly the four affected paths and returned only `5b079f2 pre-fix base 665fae3b528d6ac9a03213cc0cd9658b4fcff5f2`; `git remote -v` returned nothing. The brief's external-dependencies field says none (brief.md:168). The separate-origin and host limitations above concern the actual available verification evidence. The available INTEGRATION template leaves project-specific human-only items unenumerated (template/docs/INTEGRATION.md.jinja:80); no additional project-specific list was supplied.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #912 (round 4)

**Result:** I could not find an input that breaks the production fix. I did find two lines
of the shared record that no shipped test protects. Removing either one leaves all 135 tests
green, and I have a concrete leg for each that catches it. Line numbers below are on the
patched tree at `$PDCA_TARGET`.

- **The red→green evidence holds.** I re-ran `tests.test_stack_squash_merge` on the patched
  tree: 135 tests, OK. The C4 red log (`gate-logs/C4-verify.log:321-618`) shows 15 new legs
  failing on "built on … which lacks <merge>", with no import ERROR (the round-3 `Rerun`
  import problem is gone). Leg (f) is green on both sides, as the brief says it should be. The
  legs run the real code: they drive `flow._drive_and_act` with only `_drive_wave`,
  `_publish_bundle`, `draft_texts` and `gh` stubbed, and `_merged_once` wraps the real
  `flow._fold_lines` (`template/tests/test_stack_squash_merge.py:2029-2055`). I also ran the
  whole template suite on a copy of the tree: 3043 of 3045 pass. The 2 failures are in
  `test_settings_permissions`, because my copy has no repo-root `.claude/settings.json`; they
  have nothing to do with this patch.

- NEEDS-HUMAN [impl] — **No test covers the edge drop a gone-branch stop records, or the
  drop the carry copies from its fold's stop.** The lines are
  `template/src/pdca_harness/integrate.py:1842` (`rerun.drop_on(target, [d.name])` in
  `_gone_branch`) and `integrate.py:1974-1976` (the `other.drops` loop in `Rerun.take`).
  Replacing the first with `pass`, or deleting the loop, still passes all 135 tests. This is
  the same gap round 3 found at `flow.py:1382`, at the other two places a drop gets recorded.
  Both probes below use the `ReissueCarry` fixture. Each one passes on the patch and fails
  both on the pre-fix base and with the line removed, every time with "D built on
  <older line> … which lacks <merge>":
  - **P1 (base-hold stop).** Batch `A, C, D, B, E`. A and C are planned with no edges.
    D has `Depends on: A, C`, B has `Depends on: C`, and E has `Depends on: B`, so wave 1 is
    not the last wave and gets folded. In an `after_publish` hook for C, an earlier run folds
    C onto the line of `C, D, E`. Wrap the run in `_merged_once("A", _onto_record("A"),
    folded=True)` and `_merged_once("B", {}, folded=False)`. Wave 1 builds D's own base, which
    stops on A: the record never counts, so it asks for A's drop. Then wave 1's fold stops on
    B: the record counts, so it asks for no drop. Only A's recorded drop makes B's stop say
    "leaving issue_B out gives the re-run another line, <line of C, D, E> … delete it". Without
    `:1842`, `_every_step` gives `[C, D, E]`, and D is built on the older line without A's
    merge.
  - **P2 (carry stop kept by `take`).** R is finished, with an older line of `R, D, B`. X is
    finished. A has `Depends on: R`, D has `Depends on: R, X`, and B has `Depends on: A`.
    Batch `X, A, R, D, B`. Use `_merged_once("X", _onto_record("X"), folded=False)`, and have
    A squash-merged at publish with a record that counts. The carry's fold stops on X and
    keeps that stop. Wave 0's fold then stops on A and asks for no drop. Without the drop copy
    in `take` (or without `:1842`), A's stop names no line, and D is built on the older line
    of `R, D, B` without X's merge.
  Fix: add these two legs or equivalent ones. No production change is needed.

- **Other lines the tests don't catch, but which don't matter.** I mutated 23 of the new
  lines. Besides the two above, five more survive. I could not build a case where any of them
  changes the outcome:
  - `judged` inside `now` (`flow.py:1393`)
  - `x != mine` (`flow.py:1396`)
  - the `Stacks on` / `Onto branch` early return in `_rerun_puts_on_line` (`flow.py:1781-1782`)
  - `name not in rerun.said` (`flow.py:2644`)
  - the in-run fold getting a copy of the record instead of the record itself (`flow.py:4281`)

  Two examples of why: a bundle that declares `Onto branch` is always a seam (a bundle the
  run keeps on its line), so `now` is already true before the forecast runs. And an in-run
  fold stop ends the run, so nothing reads the record after it. These lines are redundant,
  not gaps. No action needed.

- **What I tried against the production fix, and failed to break:**
  - **The iteration-4 rule at every site.** An in-run fold's gone error always reaches the
    "did not integrate" line (`flow.py:4282-4289`). Every base-build failure gets printed,
    including on the stopping path (`flow.py:4152-4163`). The carry takes a stop only if its
    message survives (`flow.py:2643-2646`).
  - **Every site that prints "re-issue without" or "name … in the same".** The only ones are
    `_gone_branch`, the carry hints, `_BUILT_ON_SQUASHED` (its cause always has a squash
    hint, so step 2 records it) and the `_runnable` naming hold.
  - **Whether every change to the record names lines.** Each change names the re-run's lines
    on every base where an edge was dropped (`integrate.lines_unchecked`). Each hold that adds
    a drop names its own base's lines.
  - **The forecast.** I compared `_rerun_puts_on_line` with `_closure_members` and
    `_base_plans`, including the bare-finished and seam-member paths.
  - **Everything else.** Two targets, the print order across waves, `issue_` prefixes mixed
    into the line hash, and merge mode (the naming branch is never reached there, and
    `_uncounted_squash` returns "" outside stack mode).

- **Don't treat the C5 "pass" as evidence.** It asserted nothing: `gate-logs/C5-prod-path.log`
  says "patch adds no new test file". The new legs do test the real code (I checked by hand,
  see the first bullet), so this is not a defect. But the reviewer should not count C5 as
  proof of it.

- **Docs wording (minor).** `docs/07-crosscutting.md:1031-1033` says a dependent gets the
  delete step for a "`Depends on` or `Conflicts with` edge, declared by either of the two".
  The code reads only the dependent's own `Depends on` (`flow.py:1786`), and reads
  `Conflicts with` from both sides. The code is right: a bundle that depends on D does not put
  D on a line. Only the sentence over-claims. Worth fixing if the builder is already
  rebuilding for the test gap.

- **Housekeeping.** Before I switched to copies, I ran the bundle test once inside
  `$PDCA_TARGET/template`. That left only gitignored `__pycache__` files; no tracked file
  changed. All probes and mutation runs used copies in this leaf's cwd.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #912 (squash-recovery-names-the-rerun-line)

Lens: bugs the patch adds, plus reuse/simplification. Line numbers are on the patched tree at `$PDCA_TARGET`.

**Overall:** I found no correctness bug in the production change. Things I checked that hold up:
- Record keys are all `(repo_spec, base)` from `publish._resolve_target` (`_runnable` `flow.py:1249`, carry `tgt` from `_fold_candidates`, `_gone_branch` `integrate.py:1835-1837`).
- Batch names are normalised the same way everywhere (`_bundle_name`, `batch_key`).
- The in-run fold passes no `skipped`, so a stop there always raises and gets printed (`flow.py:4283-4286`). That makes recording straight into the shared record safe.
- The carry's keep check (`flow.py:2644`) compares `str(exc)` with the stop's own message, so it is exact.
- `reissue_line` has no callers left on the old signature.
- Merge mode is unaffected, because `_uncounted_squash` returns "" outside stack mode (`flow.py:1601`).

C4 is red on the base for 15 legs, all on the intended assertion, and green with the fix.

Mutation probes (a scratch copy with one line removed, then `tests.test_stack_squash_merge` re-run): the new tests catch removal of
- the carry's `again` re-make loop (`flow.py:2650`),
- the conflict-edge and dependency-edge checks in `_rerun_puts_on_line`,
- the `but=None if counts` choice in `_gone_branch`,
- the carry's phase-2 `drop_on`,
- the `rerun.without and x != mine` clause,
- the unmerged hold's `lines_unchecked`.

Two lines were not caught:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:1781`: no test covers the `Stacks on` / `Onto branch` early return in `_rerun_puts_on_line`. I replaced it with `pass` and all 135 tests in `test_stack_squash_merge.py` still pass. This return is what makes a dependent with a stacked parent get the delete step when it has no edge into the re-run's batch. If it regresses, that dependent gets only "drop P, then re-run", which is the under-approximation the brief calls the defect. A leg is needed with D `Stacks on` (or `Onto branch`) and with no `Depends on` / `Conflicts with` edge to the re-run's batch, held for a never-counting squash-merged P, where an older line of the re-run's batch is on origin.
- `template/src/pdca_harness/integrate.py:1977-1980` (simplification): `Rerun.take` copies `said` and `says` from the copy. But every id the carry takes is then re-made by `again` (`flow.py:2650-2651`), which overwrites `said[name]`. The only other read of `rerun.said` is the `name not in rerun.said` guard (`flow.py:2644`), and that cannot see the same id from two targets. So the `said` copy has no effect: removing it changes no test result. It does no harm. Either drop it, or keep it and say in the docstring that it is there for the guard.
- `template/src/pdca_harness/flow.py:1410`, `:1427`, `template/src/pdca_harness/integrate.py:2055` (reuse): the same "capitalise the first letter of a clause" expression (`x[:1].upper() + x[1:]`) is written out three times. A small helper next to `all_or_none` would remove the copies. This is cosmetic.
- `template/src/pdca_harness/flow.py:1361` (note, not a defect): `rerun.name_too(carryable)` records ids in the shared record from a hold that offers "name them … or wait". From then on, every later line names both re-runs' lines (with and without the named ids). That matches the brief's all-or-none decision 2 and is fine under the union-only reading. I list it only so the human knows that a run with an `unmerged` hold now makes later squash messages longer.

The test helpers look sound. `LINE_NAME` skips bundle-base names: I checked it against `bundle_base_branch` output and it returns no match. `_every_step` fails closed as the brief requires. No test imports a symbol the patch adds.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T3 Runtime — Decide whether to accept the separate-origin coverage limit — 3,045 offline tests pass, but distinct origins were not exercised: the two-repo regression aliases both repos to one checkout and asserts wording; live GitHub evidence is also absent (reviewer-suite.log:1976, template/tests/test_stack_squash_merge.py:2541, CONTRIBUTING.md:41).
- [x] T5 Judgment — Confirm the path-based prior-art check remains current — the brief records merged and closed/rejected work on all four affected paths, but this target has one synthetic commit and no remotes, so upstream equivalence cannot be independently settled here (brief.md:169).
- [x] Validation — fitness-to-purpose — Accept the operator recovery contract — users must delete the union of named lines on their respective origins and name all added ids or none; other batch compositions and continued lines after dropped edges remain unchecked (docs/07-crosscutting.md:1038, docs/07-crosscutting.md:1048).
- [x] **No test covers the edge drop a gone-branch stop records, or the drop the carry copies from its fold's stop.** The lines are `template/src/pdca_harness/integrate.py:1842` (`rerun.drop_on(target, [d.name])` in `_gone_branch`) and `integrate.py:1974-1976` (the `other.drops` loop in `Rerun.take`). Replacing the first with `pass`, or deleting the loop, still passes all 135 tests. This is the same gap round 3 found at `flow.py:1382`, at the other two places a drop gets recorded. Both probes below use the `ReissueCarry` fixture. Each one passes on the patch and fails both on the pre-fix base and with the line removed, every time with "D built on <older line> … which lacks <merge>":
- [x] `template/src/pdca_harness/flow.py:1781`: no test covers the `Stacks on` / `Onto branch` early return in `_rerun_puts_on_line`. I replaced it with `pass` and all 135 tests in `test_stack_squash_merge.py` still pass. This return is what makes a dependent with a stacked parent get the delete step when it has no edge into the re-run's batch. If it regresses, that dependent gets only "drop P, then re-run", which is the under-approximation the brief calls the defect. A leg is needed with D `Stacks on` (or `Onto branch`) and with no `Depends on` / `Conflicts with` edge to the re-run's batch, held for a never-counting squash-merged P, where an older line of the re-run's batch is on origin.
- [x] **The prerequisite has not landed, but the brief treats it as landed.** `dependency-state.json` gives `"911": {"exists": true, "state": "PLANNED"}`. The brief disagrees with that in several places:
- [x] **"Computed once per run" contradicts the brief's own invariant and leg (b2).**
- [x] **The success criterion depends on a test-side parser the builder writes, so it can be satisfied by construction.**
- [x] **One "Cases" line has no test leg and cannot be verified as written.** The brief says: "Fail-closed: when the run cannot tell whether a prescribed re-run would continue a line … that dependent's message names every such line it can name." Nothing in (b)–(f) exercises it, and "every such line it can name" has no deterministic oracle. Either add a leg, for example the `unjudged` path at `flow.py:873` / `:915` with an out-of-batch carryable id, or drop the line from Cases.
- [x] **The scope still holds several logical changes, which is the reason the parent was sent back four times** (the brief notes the prior attempts went back "as oversized"). This child bundles:
- [x] **The tracker thread is missing, so the brief's framing could not be checked against it.** This sandbox has no `notes.json` and no `sources/` directory (Glob of the cwd shows only `brief.md`, `dependency-state.json` and `.claude/`). The Plan-decision numbering ("decision 2/3/4") and the #626 / #861 iteration-v4 evidence are cited only by paths under `/home/eddie/pdca/pdca-pdca/results/…`. Those paths are outside this review's inputs and I did not read them. Whether a maintainer constraint in the #912 / #861 thread contradicts the all-or-none rule or the union-only reading is unverified. The human should confirm those decisions against the thread at sign-off.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm the path-based prior-art disposition and accept the bounded advice-only recovery scope — the brief records merged and closed/rejected checks, but this target has one snapshot commit and no remotes, so overlap cannot be independently settled here; brief.md:169, docs/07-crosscutting.md:1035.
- [x] T5 Judgment — Confirm the recorded path-based merged/closed/rejected prior-art checks and accept the planned recovery-only scope — the supplied target has one snapshot commit and no remotes, so historical overlap cannot be independently settled here; brief.md:149, brief.md:169, docs/07-crosscutting.md:1041.
- [x] **Two repos that share a base name (multi-repo).** `lines_unchecked` drops every recorded target whose *base name* equals `but` (`template/src/pdca_harness/integrate.py:2011`, `b != but`). But the record keys drops by `(repo, base)` (`integrate.py:1918`, `:1838`; `flow.py:1382`), and several repos per run are supported (`config.py:838`, `[publisher.checkouts]`). The message says "delete it on origin" and never names the repo (`integrate.py:2023`).
- [x] T5 Judgment — Confirm this child's breadth and current path-based prior art — Plan leaves splitting to sign-off, and the supplied single-commit snapshot cannot independently settle merged or closed/rejected history; brief.md:192, brief.md:169.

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
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- issue_912: merge order — stacked on #911; its PR #930 must merge before this PR (cite in the PR description; do not merge 912 first).
- issue_912: follow-up tests — three record-writing lines have no test (`integrate.py:1842` gone-branch drop, the `other.drops` loop in `Rerun.take`, the `Stacks on`/`Onto branch` return at `flow.py:1781`); adversary's P1/P2 cases are ready-made.
