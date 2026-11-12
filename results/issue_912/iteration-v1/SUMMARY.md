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

Review #912: make stack-mode squash/rebase recovery advice name every integration line that the prescribed rerun could continue across targets, omitted prerequisites, and additional named IDs.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The prescribed rerun, union of deletions, all-or-none additions, and regression cases are falsifiable and bounded; brief.md:27, brief.md:121, docs/07-crosscutting.md:1025. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only the two production files leaves the patched tests runnable and produces five assertion failures in 125 tests; template/reviewer-red.log:154, template/reviewer-red.log:257; cases at template/tests/test_stack_squash_merge.py:2058. |
| C3 Change | PASS | The patch addresses the specified advice sites with a per-run record, staged carry, tests, and operator documentation; scope matches brief.md:121; template/src/pdca_harness/flow.py:4002, template/src/pdca_harness/integrate.py:1883. |
| C4 Verification (red→green) | PASS | Restoring production changes independently turns the five-red run into 125 passing tests, including the retained lost-message regression; template/reviewer-green.log:154, template/tests/test_stack_squash_merge.py:2199; frozen corroboration at gate-logs/C4-verify.log:164 and gate-logs/C4-verify.log:424. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix the asymmetric reachability forecast and add its regression — an intermediate reverse conflict suppresses the required deletion and lets D become COMPLETE without P's merge after every printed step is followed; template/src/pdca_harness/flow.py:1778, template/src/pdca_harness/flow.py:1388; reviewer-probe.log:39. |
| T1 Structure | PASS | One record reaches carry, holds, and fold stops, with copied carry-fold state committed only for surviving messages; this preserves the intended state boundary; template/src/pdca_harness/flow.py:4002, template/src/pdca_harness/flow.py:2629, template/src/pdca_harness/integrate.py:1913. |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, six checker tests, 629 relative links, and 14 ADRs pass; diff whitespace is clean; docs/07-crosscutting.md:891; frozen gate evidence at gate-logs/T2-docs.log:11 and gate-logs/host-ci-docs.log:11. |
| T3 Runtime | PASS | Independent offline suite passes all 3035 tests with two skips; the frozen root suite separately records 52 passing render/update tests; template/reviewer-suite.log:1976, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the substantive audit reruns at publish, as recorded by the deferred gate; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm the path-based prior-art disposition and accept the bounded advice-only recovery scope — the brief records merged and closed/rejected checks, but this target has one snapshot commit and no remotes, so overlap cannot be independently settled here; brief.md:169, docs/07-crosscutting.md:1035. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether deleting every named remote line and requiring all-or-none extra IDs is an acceptable operator recovery contract — automation establishes ancestry outcomes, not whether this workflow serves operators; docs/07-crosscutting.md:1030. |

Source paths in the table refer to the inspected patched tree at `$PDCA_TARGET`; logs and `brief.md` are review evidence. The target's tracked diff still exactly matches `patch.diff` after the production-only stash/pop. No production or test source was edited by this review.

**P2 finding: traverse intermediate conflicts symmetrically.** At `template/src/pdca_harness/flow.py:1778`, `_reaches` follows only conflicts declared by the currently visited bundle. Its reverse check at `template/src/pdca_harness/flow.py:1782` considers declarations on the added IDs alone. An intermediate reverse edge is therefore invisible. Actual base planning uses the symmetric map (`template/src/pdca_harness/waves.py:199`, `template/src/pdca_harness/waves.py:215`) in `_closure_members` (`template/src/pdca_harness/flow.py:1737`). The forecast can return false for a path that really puts the dependent on the rerun's line, contrary to brief.md:138.

The executable reviewer probe uses the shipped real-Git fixture and production `_drive_and_act`, with the same leaf/publisher and `gh` test doubles as the supplied cases:

1. Finish O and P. Seed an older integration line for `A,B,D,E,O` with O's work before P merges. Drive `A,B,D,E`; A declares `Conflicts with: B, O`, B has no dependencies, D declares `Depends on: B, P`, and E declares `Depends on: O`.
2. Squash-merge P immediately after B publishes, delete P's branch, and give P the never-counting `_onto_record`. Thus A and B were built before P's merge. E's earlier hold asks to name O; D's later hold asks to drop P.
3. `_reaches(D, [O])` returns false: it reaches B but cannot traverse the reverse B–A conflict to A–O. No message names the old rerun line for deletion. `_every_step` follows every printed step and returns `A,B,D,E,O`; the older line remains on origin (`reviewer-probe.log:34`).
4. Rerunning that exact batch produces `D RESULT: COMPLETE` on the continued line, whose recorded tip is not descended from P's squash merge (`reviewer-probe.log:17`, `reviewer-probe.log:39`). This is an ancestry failure, not a message-format assertion.

Reproduce from this review directory; the command exits 1 with the failing ancestry assertion:

```bash
TMPDIR="$PWD/target/template/reviewer-tmp" \
PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH="$PDCA_TARGET/template/src:$PDCA_TARGET/template" \
python3 reviewer-probe.py
```

Make the forecast follow symmetric conflicts at every intermediate node, or derive a conservative forecast from the same graph as base planning, and retain this case as a production-path regression. The existing direct-conflict test at `template/tests/test_stack_squash_merge.py:2173` does not cover the reverse intermediate edge.

All six frozen gate logs were readable. The C5 scanner's frozen pass merely says no new test file was added (`gate-logs/C5-prod-path.log:10`); it is not causal coverage. I reran the available production-import scanner and inspected the existing test imports and production driver calls. Docs checks and the offline driver suite were rerun directly because the instance-root wrapper paths are not part of this target. Copier is unavailable in this reviewer interpreter, so root render/update coverage is supported by the frozen log's executed tests (`gate-logs/T3-suite.log:39, gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83`), not claimed as a local rerun. The brief names no external dependency; its explicit real-Git/stubbed-`gh` criterion was exercised. No configured project human-only list is present in this target; the available integration template contains only an unfilled placeholder.

The prior-art entry explicitly names all four affected paths, merged changes #626/#839, closed-unmerged work, and rejected parent attempts (`brief.md:169`). Local investigation returned only the synthetic pre-fix snapshot commit and no remotes; the human decision above concerns confirming that recorded disposition with full repository history, not an assertion that the check was omitted.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_912 (squash-recovery-names-the-rerun-line)

**Verdict: refuted.** The red→green evidence is real. But I found two inputs where, after following every printed step, a dependent still ends COMPLETE on an older line that lacks the squash-merged prerequisite's merge commit. That is the exact outcome the brief's invariant forbids. Both cases are in this patch's own scope: the `_reaches` forecast, and `_gone_branch` reached through `_merge_published`. Both also fail on the pre-fix base, so they are gaps the patch leaves open, not regressions.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:1762-1783` (`_reaches`), used at `flow.py:1388`, misses a `Conflicts with` edge that *another* bundle declares toward the held dependent. It only follows edges declared by `d` (and by what `d` reaches), plus reverse `Conflicts with` from the added ids themselves (`:1782`). `_closure_members` (`flow.py:1699`) reads `waves.conflict_map`, which is symmetric (`waves.py:199-216`). So the docstring's claim at `:1767-1769` ("it holds whenever `_closure_members` on that re-run would reach a seam") is false. The brief says under-approximating here is the defect. **Failing case** (ReissueCarry fixture; publish stubbed so it keeps briefs): O and P are finished, out of batch. P is squash-merged and its record never counts. There is an older line of `B, D, O` without P's merge. B has `Depends on: O` and `Conflicts with: D`. D has only `Depends on: P`. Batch is `B, D`. B is held first (wave 0) and asks to name O. No drop is recorded yet, so it names no line. D is held in wave 1 and gets only "drop issue_P from issue_D's brief, then re-run", because `_reaches(D, [O])` is False. Following every step gives the re-run `B, D, O`, which continues the older line. D (partner B, seam O) reaches COMPLETE on `pdca-integration/main-r87c28135ef75`, which lacks P's merge. No line of the run named that line. Fix: walk the symmetric conflict relation over every bundle the walk can see, not just `d`'s own `Conflicts with` field.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:1249-1250`. `build_bundle_base` calls `_merge_published(..., batch=batch)` with no `rerun`, and `flow.py:1849-1850` (`_bundle_bases`) has none to pass. So a dependent's own-base build that hits a gone, squash-merged member falls back to a throwaway `Rerun(batch)` at `integrate.py:1828`. It names the line of the batch minus that member alone, and records nothing in the shared record. This is the same "each site works from a different id set" defect the brief targets, at a fourth site. It reaches the operator through `_announce_base_holds` (`flow.py:1906`), so the iteration-4 rule does not apply. **Failing case:** P is finished, carry-held (squash-merged, record never counts). A is built in wave 0 and folded, then squash-merged with its branch deleted (record never counts) before wave 1. D has `Depends on: A`, so it gets an own base built from A. X has `Depends on: R, P`. There is an older line of `R, D, X`. Batch is `P, A, R, D, X`. The carry names `(for this batch without issue_P: …)`. D's base hold names `(for this batch without issue_A: pdca-integration/main-rad595179c19a)`, not "without issue_P, issue_A". Following every step gives the re-run `R, D, X`, and X reaches COMPLETE on the older line `pdca-integration/main-rfe98583049bc`, which lacks P's merge. The `Rerun` docstring (`integrate.py:1888-1892`) and the docs (`docs/07-crosscutting.md:896-899`, "a fold's stop adds its own … Each line names that re-run as far as the run knows it") claim all sites share one record, and this site does not. Fix: pass `rerun` through `_bundle_bases` → `build_bundle_base` → `_merge_published`, and add a leg for it.

## Attempts that did not refute

- **Red→green.** I re-ran `tests.test_stack_squash_merge` from `template/` with `PYTHONPATH=src` on a copy of `$PDCA_TARGET`. Pre-fix production (test file kept): the 5 new legs fail, 120 pass. Patched: 125 OK. This matches `gate-logs/C4-verify.log`. Every red fails at `_assert_built_with` after `_every_step` has followed the base's own advice, so the tests fail on the line the base names, not inside the helper. Leg (f) is green on both sides, as the brief intends.
- **Test reaches production.** C5's "pass" is empty ("patch adds no new test file — nothing to assert"), so I checked by hand. The new legs drive the real `flow._drive_and_act`, with real git folds and real `_gone_branch`. Only `_drive_wave`, `_publish_bundle`, `gh` (`subprocess.run`) and `draft_texts` are stubbed. There is no parallel copy of production.
- **Fixture quirk.** The fixture's `_publish` (`tests/test_integrate_stack_bases.py:159`) rewrites each published bundle's brief and strips its `Depends on` / `Conflicts with`. I re-ran all 95 `ReissueCarry` tests with briefs kept through publish. The patch's tests all stay green, so the quirk hides nothing in them. Only my first probe above fails.
- **Iteration-4 rule.** In-run folds pass no `skipped`, so a `_gone_branch` raise always propagates and is printed at `flow.py:~4262`. The `held_out` catch needs a `_Conflict` and a non-None head, which a gone branch never has. I could not find a path where an in-run stop records into the shared record and its message is then lost. The carry's copy-and-`take` check (`why[name][0] == said`) holds for the push-refused case (leg f).
- **Multi-target ordering (leg b).** I checked the split of `_carry_finished` into judge → record → fold → print. Every carry line reads the full record. A later target's carry-fold stop names earlier targets' lines through `lines_unchecked`. I could not break it.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_912 (squash-recovery-names-the-rerun-line)

Lens: correctness bugs the patch adds, plus reuse and simplification. Line numbers are on the patched tree at `$PDCA_TARGET`.

What I checked and found sound: the carry's split into judge, record, fold, print (`flow.py:2560-2650`). The copy-and-take rule for a stop inside the carry's fold: the fold stores `str(exc)` as the skip message (`integrate.py:707`), so the equality check at `take` time is exact, and a later push failure replaces it, as leg (f) needs. The in-run fold passes no `skipped`, so a gone-branch stop always raises out to the operator. Mixing `P` and `issue_P` forms in `rerun_lines` is safe, because `batch_key` normalises ids (`integrate.py:192`). `reissue_line` never prints an empty "without" list, because every caller records an id first.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:1387`: the hold still names no line when the dependent is on the run's line now and that line was judged to **have** the merge, even when `rerun.without` is non-empty. In that case `now` is False, so `reruns` keeps only the "naming" lines that `_reaches` lets through, and the message says only "drop P from D's brief, then re-run". But the re-run the run's own advice prescribes is the batch minus `rerun.without`. That is a different line, never judged, which may be an older line on origin without P's merge. Nothing else names it in two cases. (1) The id was left out by a carry `squashed` hint on the same base: its record counts, so it gets SQUASH_STEP alone and names no line. (2) It was left out by a `squashed_drop` on another target, whose `reissue_line` names only that target's base. The `stale` branch already covers this, by naming the other lines when `rerun.without` is set (`flow.py:1400-1401`). The judged-has-merge path needs the same treatment, for example by counting `here and rerun.without` as `now`, or by naming the without-line whenever it differs from the judged line. A test shaped like leg (b) would show it: D on `main` depends on a squash-merged P outside the batch, the run's line is cut fresh from `main` (so it has the merge), a carry id on `release` is left out, and an older line of the batch minus that id sits on `main`.
- `template/src/pdca_harness/flow.py:1359`: the "Naming … too gives the re-run" lead reads `rerun.adds()`, which also holds ids that *other* dependents' holds asked to name. The `todo` in the same sentence asks this dependent to name only its own `carryable`. The line it names is still right under the all-or-none rule, which is appended, but the sentence can name ids this hold never mentioned. Minor wording issue. Not routed.
- `template/src/pdca_harness/integrate.py:1825`: `repo_spec, _base = …` uses a leading-underscore name for a value that is read on the next line. It reads like a throwaway and sits beside the real `base` argument. Renaming it (for example `rec_base`) would avoid confusion. Nit.
- `template/src/pdca_harness/flow.py:1762` (`_reaches`): its docstring says it over-approximates `_closure_members`. It follows the same edges (`Depends on`, `Depends on (merged)`, `Conflicts with`, both directions) plus `Stacks on`, so the claim holds. No finding. I note it because the brief says under-approximating is the defect.

On reuse: the patch replaces the old per-site `integration_branch(…, asked | carryable)` and `reissue_line(…, gone)` calls with one record (`integrate.Rerun`) and one line helper (`rerun_lines`). That is the consolidation the brief asks for. I found no duplicated helper and no needless work in a hot path: `_reaches` reads a few briefs, and only on a squash hold.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Fix the asymmetric reachability forecast and add its regression — an intermediate reverse conflict suppresses the required deletion and lets D become COMPLETE without P's merge after every printed step is followed; template/src/pdca_harness/flow.py:1778, template/src/pdca_harness/flow.py:1388; reviewer-probe.log:39.
- [ ] T5 Judgment — Confirm the path-based prior-art disposition and accept the bounded advice-only recovery scope — the brief records merged and closed/rejected checks, but this target has one snapshot commit and no remotes, so overlap cannot be independently settled here; brief.md:169, docs/07-crosscutting.md:1035.
- [ ] Validation — fitness-to-purpose — Decide whether deleting every named remote line and requiring all-or-none extra IDs is an acceptable operator recovery contract — automation establishes ancestry outcomes, not whether this workflow serves operators; docs/07-crosscutting.md:1030.
- [ ] `template/src/pdca_harness/flow.py:1762-1783` (`_reaches`), used at `flow.py:1388`, misses a `Conflicts with` edge that *another* bundle declares toward the held dependent. It only follows edges declared by `d` (and by what `d` reaches), plus reverse `Conflicts with` from the added ids themselves (`:1782`). `_closure_members` (`flow.py:1699`) reads `waves.conflict_map`, which is symmetric (`waves.py:199-216`). So the docstring's claim at `:1767-1769` ("it holds whenever `_closure_members` on that re-run would reach a seam") is false. The brief says under-approximating here is the defect. **Failing case** (ReissueCarry fixture; publish stubbed so it keeps briefs): O and P are finished, out of batch. P is squash-merged and its record never counts. There is an older line of `B, D, O` without P's merge. B has `Depends on: O` and `Conflicts with: D`. D has only `Depends on: P`. Batch is `B, D`. B is held first (wave 0) and asks to name O. No drop is recorded yet, so it names no line. D is held in wave 1 and gets only "drop issue_P from issue_D's brief, then re-run", because `_reaches(D, [O])` is False. Following every step gives the re-run `B, D, O`, which continues the older line. D (partner B, seam O) reaches COMPLETE on `pdca-integration/main-r87c28135ef75`, which lacks P's merge. No line of the run named that line. Fix: walk the symmetric conflict relation over every bundle the walk can see, not just `d`'s own `Conflicts with` field.
- [ ] `template/src/pdca_harness/integrate.py:1249-1250`. `build_bundle_base` calls `_merge_published(..., batch=batch)` with no `rerun`, and `flow.py:1849-1850` (`_bundle_bases`) has none to pass. So a dependent's own-base build that hits a gone, squash-merged member falls back to a throwaway `Rerun(batch)` at `integrate.py:1828`. It names the line of the batch minus that member alone, and records nothing in the shared record. This is the same "each site works from a different id set" defect the brief targets, at a fourth site. It reaches the operator through `_announce_base_holds` (`flow.py:1906`), so the iteration-4 rule does not apply. **Failing case:** P is finished, carry-held (squash-merged, record never counts). A is built in wave 0 and folded, then squash-merged with its branch deleted (record never counts) before wave 1. D has `Depends on: A`, so it gets an own base built from A. X has `Depends on: R, P`. There is an older line of `R, D, X`. Batch is `P, A, R, D, X`. The carry names `(for this batch without issue_P: …)`. D's base hold names `(for this batch without issue_A: pdca-integration/main-rad595179c19a)`, not "without issue_P, issue_A". Following every step gives the re-run `R, D, X`, and X reaches COMPLETE on the older line `pdca-integration/main-rfe98583049bc`, which lacks P's merge. The `Rerun` docstring (`integrate.py:1888-1892`) and the docs (`docs/07-crosscutting.md:896-899`, "a fold's stop adds its own … Each line names that re-run as far as the run knows it") claim all sites share one record, and this site does not. Fix: pass `rerun` through `_bundle_bases` → `build_bundle_base` → `_merge_published`, and add a leg for it.
- [ ] `template/src/pdca_harness/flow.py:1387`: the hold still names no line when the dependent is on the run's line now and that line was judged to **have** the merge, even when `rerun.without` is non-empty. In that case `now` is False, so `reruns` keeps only the "naming" lines that `_reaches` lets through, and the message says only "drop P from D's brief, then re-run". But the re-run the run's own advice prescribes is the batch minus `rerun.without`. That is a different line, never judged, which may be an older line on origin without P's merge. Nothing else names it in two cases. (1) The id was left out by a carry `squashed` hint on the same base: its record counts, so it gets SQUASH_STEP alone and names no line. (2) It was left out by a `squashed_drop` on another target, whose `reissue_line` names only that target's base. The `stale` branch already covers this, by naming the other lines when `rerun.without` is set (`flow.py:1400-1401`). The judged-has-merge path needs the same treatment, for example by counting `here and rerun.without` as `now`, or by naming the without-line whenever it differs from the judged line. A test shaped like leg (b) would show it: D on `main` depends on a squash-merged P outside the batch, the run's line is cut fresh from `main` (so it has the merge), a carry id on `release` is left out, and an older line of the batch minus that id sits on `main`.
- [ ] **The prerequisite has not landed, but the brief treats it as landed.** `dependency-state.json` gives `"911": {"exists": true, "state": "PLANNED"}`. The brief disagrees with that in several places:
- [ ] **"Computed once per run" contradicts the brief's own invariant and leg (b2).**
- [ ] **The success criterion depends on a test-side parser the builder writes, so it can be satisfied by construction.**
- [ ] **One "Cases" line has no test leg and cannot be verified as written.** The brief says: "Fail-closed: when the run cannot tell whether a prescribed re-run would continue a line … that dependent's message names every such line it can name." Nothing in (b)–(f) exercises it, and "every such line it can name" has no deterministic oracle. Either add a leg, for example the `unjudged` path at `flow.py:873` / `:915` with an out-of-batch carryable id, or drop the line from Cases.
- [ ] **The scope still holds several logical changes, which is the reason the parent was sent back four times** (the brief notes the prior attempts went back "as oversized"). This child bundles:
- [ ] **The tracker thread is missing, so the brief's framing could not be checked against it.** This sandbox has no `notes.json` and no `sources/` directory (Glob of the cwd shows only `brief.md`, `dependency-state.json` and `.claude/`). The Plan-decision numbering ("decision 2/3/4") and the #626 / #861 iteration-v4 evidence are cited only by paths under `/home/eddie/pdca/pdca-pdca/results/…`. Those paths are outside this review's inputs and I did not read them. Whether a maintainer constraint in the #912 / #861 thread contradicts the all-or-none rule or the union-only reading is unverified. The human should confirm those decisions against the thread at sign-off.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Fix the asymmetric reachability forecast and add its regression — an intermediate reverse conflict suppresses the required deletion and lets D become COMPLETE without P's merge after every printed step is followed; template/src/pdca_harness/flow.py:1778, template/src/pdca_harness/flow.py:1388; reviewer-probe.log:39.; `template/src/pdca_harness/flow.py:1762-1783` (`_reaches`), used at `flow.py:1388`, misses a `Conflicts with` edge that *another* bundle declares toward the held dependent. It only follows edges declared by `d` (and by what `d` reaches), plus reverse `Conflicts with` from the added ids themselves (`:1782`). `_closure_members` (`flow.py:1699`) reads `waves.conflict_map`, which is symmetric (`waves.py:199-216`). So the docstring's claim at `:1767-1769` ("it holds whenever `_closure_members` on that re-run would reach a seam") is false. The brief says under-approximating here is the defect. **Failing case** (ReissueCarry fixture; publish stubbed so it keeps briefs): O and P are finished, out of batch. P is squash-merged and its record never counts. There is an older line of `B, D, O` without P's merge. B has `Depends on: O` and `Conflicts with: D`. D has only `Depends on: P`. Batch is `B, D`. B is held first (wave 0) and asks to name O. No drop is recorded yet, so it names no line. D is held in wave 1 and gets only "drop issue_P from issue_D's brief, then re-run", because `_reaches(D, [O])` is False. Following every step gives the re-run `B, D, O`, which continues the older line. D (partner B, seam O) reaches COMPLETE on `pdca-integration/main-r87c28135ef75`, which lacks P's merge. No line of the run named that line. Fix: walk the symmetric conflict relation over every bundle the walk can see, not just `d`'s own `Conflicts with` field.; `template/src/pdca_harness/integrate.py:1249-1250`. `build_bundle_base` calls `_merge_published(..., batch=batch)` with no `rerun`, and `flow.py:1849-1850` (`_bundle_bases`) has none to pass. So a dependent's own-base build that hits a gone, squash-merged member falls back to a throwaway `Rerun(batch)` at `integrate.py:1828`. It names the line of the batch minus that member alone, and records nothing in the shared record. This is the same "each site works from a different id set" defect the brief targets, at a fourth site. It reaches the operator through `_announce_base_holds` (`flow.py:1906`), so the iteration-4 rule does not apply. **Failing case:** P is finished, carry-held (squash-merged, record never counts). A is built in wave 0 and folded, then squash-merged with its branch deleted (record never counts) before wave 1. D has `Depends on: A`, so it gets an own base built from A. X has `Depends on: R, P`. There is an older line of `R, D, X`. Batch is `P, A, R, D, X`. The carry names `(for this batch without issue_P: …)`. D's base hold names `(for this batch without issue_A: pdca-integration/main-rad595179c19a)`, not "without issue_P, issue_A". Following every step gives the re-run `R, D, X`, and X reaches COMPLETE on the older line `pdca-integration/main-rfe98583049bc`, which lacks P's merge. The `Rerun` docstring (`integrate.py:1888-1892`) and the docs (`docs/07-crosscutting.md:896-899`, "a fold's stop adds its own … Each line names that re-run as far as the run knows it") claim all sites share one record, and this site does not. Fix: pass `rerun` through `_bundle_bases` → `build_bundle_base` → `_merge_published`, and add a leg for it.; `template/src/pdca_harness/flow.py:1387`: the hold still names no line when the dependent is on the run's line now and that line was judged to **have** the merge, even when `rerun.without` is non-empty. In that case `now` is False, so `reruns` keeps only the "naming" lines that `_reaches` lets through, and the message says only "drop P from D's brief, then re-run". But the re-run the run's own advice prescribes is the batch minus `rerun.without`. That is a different line, never judged, which may be an older line on origin without P's merge. Nothing else names it in two cases. (1) The id was left out by a carry `squashed` hint on the same base: its record counts, so it gets SQUASH_STEP alone and names no line. (2) It was left out by a `squashed_drop` on another target, whose `reissue_line` names only that target's base. The `stale` branch already covers this, by naming the other lines when `rerun.without` is set (`flow.py:1400-1401`). The judged-has-merge path needs the same treatment, for example by counting `here and rerun.without` as `now`, or by naming the without-line whenever it differs from the judged line. A test shaped like leg (b) would show it: D on `main` depends on a squash-merged P outside the batch, the run's line is cut fresh from `main` (so it has the merge), a carry id on `release` is left out, and an older line of the batch minus that id sits on `main`.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
