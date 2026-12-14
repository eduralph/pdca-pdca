# Result — issue 1127 / flow-hold-publish-of-do-named-sibling

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: An unattended `pdca flow` can refuse a forging Do and then publish the
  sibling bundle that same Do forged, in the same run.

  #1038 (commit 90cac18, PR #1125) makes a Do whose builder ran unconfined compare
  everything under the bundle root, outside its own bundle, with a record taken at
  launch. `_siblings_changed` (`template/src/pdca_harness/leaves.py:7012-7088` on
  `origin/main` bb9d9ec) prints one stderr line per changed bundle, saying "Its state
  must not be trusted", and returns those paths. If the root could not be checked, it
  returns the bundle root itself (`:7046-7052`). The paths reach only a local refusal
  string (`_siblings_said`, `:7091-7096`, used at `:7605-7612` and in the `_RetryHalt`
  handler at `:7548-7560`). `DoRefused` (`:3305-3312`) carries only the printed line.
  Nothing in `flow.py`, `driver.py` or `publish.py` reads them. `git grep` for
  `strayed|_siblings|DoRefused|must not be trusted` in those files finds no consumer.

  As docs/04-do.md:1045-1047 says, nothing in the named bundle is undone, so a forged
  set (patch.diff, passing `check-gates.json`, accepted `SUMMARY.md`) still reads
  `COMPLETE`. The wave loop in `_drive_and_act` takes every runnable bundle of the
  wave that reads COMPLETE (`flow.py:4876-4877`). It drafts and T4-gates its texts with
  the publisher leaf (`:4892-4903`) and publishes it (`_publish_bundle`, `:4909`,
  `:1078-1114`, then `publish.publish`). `publish.publish` checks only
  `state.state(d) == COMPLETE` (`publish.py:158-163`). The bundle is then folded or
  merged as accepted work (`:4916-4986`). So a draft PR is opened for work no Do built,
  no gate ran on and no human accepted. This is ADR-0017 `sev:critical` ("unevidenced
  sign-off"). The issue's line refs (`flow.py:4830-4834`) predate later edits; the
  lines above are current on bb9d9ec.
- Success criterion: In a `flow` run, when the Do of bundle A, run by the run
  itself, names bundle B as changed outside A's bundle, the run does not publish B.
  Specifically, the run does not call `publish.publish`, `publish.draft_texts`, the
  publisher leaf or the wave fold/merge on B. Instead the run holds B and prints on
  stderr one line that names B as not published this run. The line says why: the Do
  of A named it changed, so its state must not be trusted. It also says what to do:
  check it by hand, then `pdca publish <B>`. It also says plainly that the hold lasts
  only for this run: a later `pdca flow` or `pdca publish` will see B as COMPLETE and
  publish it, so B must be checked before either is run.

  A new test file, `template/tests/test_flow_forged_sibling_publish.py`, drives
  `flow.flow_ids` offline under the stub publisher. A's Do is a faked unconfined
  builder (the `generic` family). The criterion holds only when **every** one of these
  required cells passes:
  - **(a) Refused at copy-in, B in the same wave (the primary cell).** A plants a
    forged COMPLETE set into B. B is never passed to `publish.publish` or
    `publish.draft_texts`, and the stderr hold line for B appears, including its
    this-run-only wording.
  - **(b) Refused before a retry (`_RetryHalt`).** A's first attempt plants into B and
    no retry is spawned. B is held, as in (a).
  - **(c) The builder failed after planting.** There are two sub-cells. In one, the
    faked builder raises. In the other, it returns a failure. In both, B is held, as
    in (a). Today the names are lost on both paths: `redirects` is set in the
    `finally` at `leaves.py:7541`, but the builder's error goes on through
    `:7590-7600` or `raise err` at `:7642` without them. So this cell needs its own
    plumbing and cannot go green from a `flow.py` filter alone.
  - **(d) The bundle root was named "not checked".** Every other bundle of the run that
    has not been published yet is held. Use the root case fixtures in
    `WhatCannotBeCheckedAfterwards`.
  - **(e) B is in a later wave than A.** For example, B is a `Conflicts with` partner
    of A, so it lands one wave after A. B is held when its wave reaches publish.
  - **(f) A dependent of B is held.** C declares `Depends on: B`. C's Do is never run,
    C is never published, and stderr names C as held because of B. Assert this
    under the stub publisher. The Do-named hold must not be gated on `not dry`. The
    `held_unpushed` reach (#593) is filled only when `not dry` (`flow.py:4936`,
    `:4962`), so it cannot stand in for this cell.
  - **(g) Control.** A's builder stays inside its own bundle. Bundle B' has a COMPLETE
    set that the fixture plants **before the run starts**. No Do of the run named B'.
    B' is still published, as it is today. This control is deliberately byte-identical
    to the forged set. The fix must tell the two apart only by whether a Do of this
    run named the bundle, never by how its COMPLETE files look or how they got there.
    Do must not take a shortcut that keys the hold on anything else.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Make a flow run hold, and never publish, any bundle that a Do of that
  same run named as changed outside its own bundle (#1038), or every bundle under a
  root that Do named as not checked. Name each hold on stderr with its reason. Treat
  the held bundle as unaccepted for this run's fold/merge and dependent/partner holds.
  Add the test file. Update the #1038 limits text in `docs/04-do.md` (around
  `:1045-1047`) to say that a flow run holds such bundles from publish for that run
  only, and that a later `pdca flow` or `pdca publish` will publish them unless they are
  checked first.
  / out of scope: undoing or rewriting anything in the named bundle (#1038's rule:
  nothing is written there); persisting the hold across runs. A later run or a manual
  `pdca publish` still sees COMPLETE, and the human checks it by hand per
  docs/04-do.md. To make that gap visible, the hold line (criterion) and the
  `docs/04-do.md` amendment must both say that a later `pdca flow` will publish B. A
  persisted hold would be a follow-up issue: it needs a marker outside B, because
  #1038 writes nothing into B. A bundle the run already published in an earlier wave, before the
  forging Do ran (it cannot be unpublished; #1038's line already names it); bundles
  outside the run's drive set (the run never publishes them); the single-bundle
  library `flow.flow()` (`flow.py:861-935`), which publishes only the bundle it
  built, and that Do was refused; evidence provenance in general (#854); changing
  what `_siblings_changed` detects.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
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

Review of #1127, a same-run `pdca flow` hold for bundles its own Do reports as changed or unchecked.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide how to correct the required rerun warning — the brief says a later `pdca flow` publishes an already-COMPLETE bundle, but the explicit-id path skips it and checks for a missing PR, and the CSV sweep excludes it. `brief.md:34`, `template/src/pdca_harness/flow.py:5585`, `template/src/pdca_harness/flow.py:5396`. |
| C2 Reproduction (red pre-fix) | PASS | The frozen pre-fix run reached the stub publisher after Do had named the sibling. The publication assertion failed and the untouched control passed. `template/tests/test_flow_forged_sibling_publish.py:315`, `gate-logs/C4-verify.log:329`, `gate-logs/C4-verify.log:523`. |
| C3 Change | PASS | The change stays within same-run handling and preserves the successful publication path for a COMPLETE bundle no Do named. The patched control passed locally. `template/src/pdca_harness/flow.py:5080`, `template/tests/test_flow_forged_sibling_publish.py:563`. |
| C4 Verification (red→green) | PASS | The frozen gate recorded 15 assertion failures with production hunks reverted and all 16 cases passed with the patch. All 16 patched cases also passed locally. The pre-fix result comes from the frozen gate. `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:523`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve known conflict holds when a reported bundle's brief changes — the focused check held the partner with the scheduled edge, then admitted it with the live map, allowing it to build without the work it was scheduled behind. `template/src/pdca_harness/waves.py:390`, `template/src/pdca_harness/flow.py:4954`, `template/src/pdca_harness/flow.py:1308`. |
| T1 Structure | PASS | Detection stays in Do and hold decisions stay in the deterministic wave driver. The callback is runtime-only and its lifetime is bounded by the wave. `template/src/pdca_harness/leaves.py:7099`, `template/src/pdca_harness/config.py:369`, `template/src/pdca_harness/flow.py:5061`. |
| T2 Shape | PASS | Local docs lint, the 76-page render, the link audit, and host checker tests passed. Both frozen docs gates also recorded clean renders and link audits. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The frozen run passed 61 root tests and 3,985 driver tests with five skips. The local rerun covered all 16 patched regressions and 79 existing hold, wave and missing-PR tests. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`. |
| T4 Contribution | N/A | Publication texts are drafted after Check. The contribution gate deferred its substantive audit to the publish rerun. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Exclude reported bundles from the post-build wave work — a reported AWAITING_SIGNOFF bundle still reached decision handling and a sign-off session in the focused check, and settled checks and sign-off can write into the bundle before the hold. `template/src/pdca_harness/flow.py:4264`, `template/src/pdca_harness/flow.py:4281`, `template/src/pdca_harness/flow.py:222`, `template/src/pdca_harness/driver.py:240`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether a run-only hold is sufficient for unattended operation and whether to track a persistent hold — a fresh invocation has no record of the report and direct publication can still trust the on-disk COMPLETE state. `docs/04-do.md:1057`, `template/src/pdca_harness/publish.py:158`. |

- The existing rerun tests confirmed that a named COMPLETE bundle with no PR is skipped and reported as held, and the CSV sweep reports no work when only COMPLETE bundles remain. The warning in the patch needs to tell operators to check the bundle before another invocation while describing the actual command behavior. `template/tests/test_flow_no_pr_hold.py:296`, `template/tests/test_flow_no_pr_hold.py:898`, `docs/04-do.md:1058`.
- The production-path check was corroborated independently. The new test imports the production package, calls `flow.flow_ids`, and substitutes the publisher at its interface. The primary red assertion checks that this interface was called. `template/tests/test_flow_forged_sibling_publish.py:48`, `template/tests/test_flow_forged_sibling_publish.py:241`, `template/tests/test_flow_forged_sibling_publish.py:248`, `gate-logs/C5-prod-path.log:10`. The symptom-guard check found no probe substituting for a root-cause fix. The callback is an optional run observer for a detection result produced on both the retry and final paths. `template/src/pdca_harness/leaves.py:7106`, `template/src/pdca_harness/leaves.py:7494`, `template/src/pdca_harness/leaves.py:7557`.
- Prior art was checked using merged history at `bb9d9ec` for all five changed paths and changed-file lists for the eleven closed-unmerged PRs identified in the brief. The new test had no history on that base. The merged predecessor covered detection in Do and explicitly left the flow hold as follow-up. The closed candidates covered builder confinement, remark rounds, stack and prerequisite handling, or gate iteration. `brief.md:215`. [Merged PR #1125](https://github.com/eduralph/pdca-harness/pull/1125)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lens: refute the red→green evidence and the verdict, and find an input that breaks the fix.
All `path:line` refs are to the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **A named bundle is still signed off, auto-iterated and settled in the same wave, and the run writes an accept into it (P2).** `_drive_wave` drops a named bundle only from `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`). Three loops later in the same pass still walk the whole `wave`, all before `_hold_named` (`flow.py:5080`): the auto-iterate loop (`flow.py:4253-4256`), the settle loop (`flow.py:4264-4277`), and the sign-off `pending` list (`flow.py:4281-4283`), which is fed into `_apply_recorded_decision` / `run_signoff_batch` (`flow.py:4318-4340`). **Failing case, run as a probe on the patched tree:** A and B are in one wave. A's unconfined builder plants into B a `patch.diff`, a passing `check-gates.json`, a `SUMMARY.md` with `## 6. NEEDS-HUMAN` / `- (none)` and an empty §9 (so B reads AWAITING_SIGNOFF), and a `signoff-decision` file reading `accept`. The sign-off leaf is in command mode. The run opens no session. It prints `flow: issue_2 — applied the 'accept' sign-off decision already recorded in the bundle; no new session`. It writes `- Outcome: merged-wider` / `- By / date: T / 2026-12-13` into B's §9 through `signoff.record` (`flow.py:222`) and deletes the planted `signoff-decision` (`flow.py:242`). Only then does it print B's hold line, which says "must not be trusted… Check it by hand (what each named path is…)". B ends COMPLETE with a sign-off that names the operator and that this run wrote, so the next `pdca flow` / `pdca publish` publishes it. With the stub sign-off, `_stub_signoff` does the same with no planted file: it ticks every §6 box and records the accept. A planted `iterate-plan` reaches `driver.run_issue` (`flow.py:252-253`), which archives the named bundle's files. This contradicts the patch's own claims: "Such a bundle is driven no further in that wave" (`flow.py:4568`), "it is driven no further in this run" (`flow.py:4235`), and the brief's out-of-scope rule "nothing is written there". This is the round-1 finding class (the hold is taken only after `_drive_wave`), now closed for the build beat only. **Fix:** add `not _named_by_a_do(cfg, d)` to all three loops. Add a cell in which B reads AWAITING_SIGNOFF and carries a planted `signoff-decision`. It should assert that no decision is applied and that B's `SUMMARY.md` bytes do not change.

- NEEDS-HUMAN [human] — **A bundle pushed in an earlier wave and named later is still handed to every later fold.** `_hold_named` skips any bundle in `pushed` (`flow.py:4594`). Such a B stays in `accepted` and goes into each later stack fold (`flow.py:5188-5191`). The fold reads B's `publish.json` again each time (`integrate.py:263`, `_published_ref`). It merges the tip of whatever branch that record names, as long as the tip extends the head the run carried (`integrate.py:1583-1606`). So if A's builder rewrites B's `publish.json`, which #1038 then names, that record steers a later fold. The brief scopes out "already published… it cannot be unpublished", and `docs/04-do.md:1060-1061` gives the reason as "that push cannot be taken back". But leaving B out of *later* folds would not take a push back, and the brief's invariant lists "folded". This is from code reading only and was not run: it needs a real push. An unconfined builder that can push could also push onto B's branch directly, which #1038 cannot see, so this closes only part of that gap. The human decides whether this needs a follow-up issue.

## Refutation attempts that failed (evidence holds)

- **Red→green, run again locally** on a copy of `$PDCA_TARGET/template`. Green: 16/16. Red, with `flow.py`, `leaves.py` and `config.py` restored from HEAD: 15 F, and only the control `Control.test_a_complete_set_no_do_named_is_still_published` passes. This matches `gate-logs/C4-verify.log`. Restoring **only** `leaves.py` also turns the same 15 red, so cell (c) cannot go green from a `flow.py` filter alone, as the brief requires.
- **Can the tests fail?** I removed each guard one at a time, and each removal turned at least one test red:
  - the fold filter `flow.py:5191`
  - the `_advance_one` skip `:954`
  - `named_partners` `:1308`
  - the named-deps block `:1318`
  - the no-PR filter `:5250`
  - the `_build_all` filter `:4243`
  - the wave filter `:4934`
  - the before-retry hand-off `leaves.py:7494`
  - the `finally` hand-off `leaves.py:7557`, which turned 14 red
  - handing names over only on the copy-in path, which turned (c) red

  The tests run the real `_drive_and_act`, the real Do, and the real retry wrapper for (b). None of them is a tautology.
- **Control (g)** plants the same bytes before A's sibling record is taken, and stays published. So the hold depends only on whether a Do of the run named the bundle.
- **`[driver].lanes = 2` probe**, same wave: B is not published, and both bundles are held. This is the fail-closed behaviour the brief accepts.
- **Ways the hold could be lost that I checked and found none:**
  - No `dataclasses.replace` / `copy` / `deepcopy` of `Config` would drop the `init=False` field `do_named`.
  - `_drive_and_act` runs once per `flow_ids` / `flow_batch` (`flow.py:5451`, `:5630`), so no new `_DoNamed` starts partway through a run.
  - `_drop_builder_tmp` never raises (`leaves.py:6442`), so the `finally` always reaches `_hand_named`.
  - `cli._results_rc` handles the new `"untrusted"` reason like any other hold (`cli.py:800-805`): exit 3, or 1 for a bundle that does not read COMPLETE.
- **Minor, no action:** in the single-wave cells (a)–(c), the `folded` / `merged` assertions in `_held` cannot fail, because no fold or merge runs after the last wave (`flow.py:5130`). The fold and merge legs are pinned by other cells instead (`AfterAPublishThatOnlyTried`, `ADependentOfIt.test_merge_mode`). The fold-filter mutation above confirms this.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lens: bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is in the patched tree at `$PDCA_TARGET`. The gates are not disputed: C4, T2 and T3 pass, and T4 is deferred to publish. Overall: the `leaves.py` plumbing is right. Names are handed on before the retry halt (`leaves.py:7494`) and in the builder's `finally` (`leaves.py:7557`), so cells (b) and (c) are really covered. The publish, draft, fold and no-PR exclusions in `_drive_and_act` all key on `held_named` alone. One gap is still there in the same wave.

- NEEDS-HUMAN [impl] — **A named bundle in the same wave is still put through the sign-off steps of `_drive_wave`.** The patch keeps a named bundle out of only `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`), `_advance_one` (`flow.py:954-955`) and the `_warn_abandoned` lists (`flow.py:4301-4302`, `:4351`). Three later steps in the same pass still go over the whole `wave` / `names` without checking `_named_by_a_do`:
  1. The auto-iterate loop (`flow.py:4253-4256`).
  2. The settle pass, which runs `driver.settle`, i.e. gates over the planted tree (`flow.py:4264-4277`).
  3. The sign-off queue (`pending`, `flow.py:4281-4283`). Its items go to `_apply_recorded_decision` (`flow.py:4318-4322`) and then to `leaves.run_signoff_batch` (`flow.py:4325-4340`).

  **Failing case:** A's unconfined builder plants into B a `patch.diff`, a passing `check-gates.json` and a `signoff-decision` reading accept, but no accepted §9. B then reads AWAITING_SIGNOFF. In that same wave, #1038 names B, and then the run itself:
  - applies the forged decision (`_apply_recorded_decision` → `signoff.record`), or
  - opens a sign-off session for the human over B, or
  - auto-iterates B (writing an `iterate-do` decision into B).

  `_hold_named` later stops the publish. But the run has already written a real-looking §9 acceptance into B. A later `pdca publish` (which the hold line itself suggests) then sees a sign-off recorded by the driver, not a forged one. That launders the forgery the issue is about. It also contradicts `docs/04-do.md:1050-1053` ("no longer plans or builds it") and the `_advance_one` docstring ("no beat of it starts once it is named").

  **Fix:** filter `_named_by_a_do(cfg, d)` out of those three places too. Simplest is once at the top of each pass: `live = [d for d in wave if not _named_by_a_do(cfg, d)]`. Then the `all(...terminal or settled)` exit at `flow.py:4341` must also skip named bundles, or the wave spins to `max_passes` on a B that never moves.

  **Test gap:** no cell in `template/tests/test_flow_forged_sibling_publish.py` plants a non-COMPLETE AWAITING_SIGNOFF set. Add one that asserts B's §9 is not written and no `run_signoff_batch` chunk contains B.

- **P3, wording only, no fix needed this round:** in a real (non-stub) stack-mode run, an earlier-wave bundle whose push failed is first held "unpushed". That prints its line at `flow.py:5171-5174`. If a later Do names it, `_hold_named` (`flow.py:4593-4626`) prints a second hold line for it, and `holds` swaps `"unpushed"` for `"untrusted"` (`flow.py:5276`). The exit code is the same (3). Both lines are correct, but the human gets two "held" lines for one bundle. Only the stub path is tested (`AfterAPublishThatOnlyTried`), which would not show this. Leaving it is fine; if anyone touches it, mention it in the hold line or skip the unpushed line.

- **P3, docs drift:** the new comment at `flow.py:3224-3228` says `cli._results_rc` reads `"untrusted"` as a hold. The behaviour is right: any non-empty `holds` gives 3, and a PLANNED bundle with no `base`/`unmerged` hold gives 1. But the `_results_rc` docstring (`template/src/pdca_harness/cli.py:754-789`) lists every hold reason except the new one. Adding one bullet there would keep the exit-code contract in one place.

- Reuse and efficiency: nothing to raise. `_DoNamed` takes a lock because lane threads write it, which is right. `covering()` fails closed when it cannot resolve a path, as the brief asks. Its `absolute()`/`resolve()` calls for each beat are trivial next to a beat. `_same_path` affects only the wording of the hold line. `_runnable` looks up each dependency once (`flow.py:1318-1320`), which is cheap.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide how to correct the required rerun warning — the brief says a later `pdca flow` publishes an already-COMPLETE bundle, but the explicit-id path skips it and checks for a missing PR, and the CSV sweep excludes it. `brief.md:34`, `template/src/pdca_harness/flow.py:5585`, `template/src/pdca_harness/flow.py:5396`.
- [ ] C5 Causal adequacy — Preserve known conflict holds when a reported bundle's brief changes — the focused check held the partner with the scheduled edge, then admitted it with the live map, allowing it to build without the work it was scheduled behind. `template/src/pdca_harness/waves.py:390`, `template/src/pdca_harness/flow.py:4954`, `template/src/pdca_harness/flow.py:1308`.
- [ ] T5 Judgment — Exclude reported bundles from the post-build wave work — a reported AWAITING_SIGNOFF bundle still reached decision handling and a sign-off session in the focused check, and settled checks and sign-off can write into the bundle before the hold. `template/src/pdca_harness/flow.py:4264`, `template/src/pdca_harness/flow.py:4281`, `template/src/pdca_harness/flow.py:222`, `template/src/pdca_harness/driver.py:240`.
- [ ] Validation — fitness-to-purpose — Decide whether a run-only hold is sufficient for unattended operation and whether to track a persistent hold — a fresh invocation has no record of the report and direct publication can still trust the on-disk COMPLETE state. `docs/04-do.md:1057`, `template/src/pdca_harness/publish.py:158`.
- [ ] **A named bundle is still signed off, auto-iterated and settled in the same wave, and the run writes an accept into it (P2).** `_drive_wave` drops a named bundle only from `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`). Three loops later in the same pass still walk the whole `wave`, all before `_hold_named` (`flow.py:5080`): the auto-iterate loop (`flow.py:4253-4256`), the settle loop (`flow.py:4264-4277`), and the sign-off `pending` list (`flow.py:4281-4283`), which is fed into `_apply_recorded_decision` / `run_signoff_batch` (`flow.py:4318-4340`). **Failing case, run as a probe on the patched tree:** A and B are in one wave. A's unconfined builder plants into B a `patch.diff`, a passing `check-gates.json`, a `SUMMARY.md` with `## 6. NEEDS-HUMAN` / `- (none)` and an empty §9 (so B reads AWAITING_SIGNOFF), and a `signoff-decision` file reading `accept`. The sign-off leaf is in command mode. The run opens no session. It prints `flow: issue_2 — applied the 'accept' sign-off decision already recorded in the bundle; no new session`. It writes `- Outcome: merged-wider` / `- By / date: T / 2026-12-13` into B's §9 through `signoff.record` (`flow.py:222`) and deletes the planted `signoff-decision` (`flow.py:242`). Only then does it print B's hold line, which says "must not be trusted… Check it by hand (what each named path is…)". B ends COMPLETE with a sign-off that names the operator and that this run wrote, so the next `pdca flow` / `pdca publish` publishes it. With the stub sign-off, `_stub_signoff` does the same with no planted file: it ticks every §6 box and records the accept. A planted `iterate-plan` reaches `driver.run_issue` (`flow.py:252-253`), which archives the named bundle's files. This contradicts the patch's own claims: "Such a bundle is driven no further in that wave" (`flow.py:4568`), "it is driven no further in this run" (`flow.py:4235`), and the brief's out-of-scope rule "nothing is written there". This is the round-1 finding class (the hold is taken only after `_drive_wave`), now closed for the build beat only. **Fix:** add `not _named_by_a_do(cfg, d)` to all three loops. Add a cell in which B reads AWAITING_SIGNOFF and carries a planted `signoff-decision`. It should assert that no decision is applied and that B's `SUMMARY.md` bytes do not change.
- [ ] **A bundle pushed in an earlier wave and named later is still handed to every later fold.** `_hold_named` skips any bundle in `pushed` (`flow.py:4594`). Such a B stays in `accepted` and goes into each later stack fold (`flow.py:5188-5191`). The fold reads B's `publish.json` again each time (`integrate.py:263`, `_published_ref`). It merges the tip of whatever branch that record names, as long as the tip extends the head the run carried (`integrate.py:1583-1606`). So if A's builder rewrites B's `publish.json`, which #1038 then names, that record steers a later fold. The brief scopes out "already published… it cannot be unpublished", and `docs/04-do.md:1060-1061` gives the reason as "that push cannot be taken back". But leaving B out of *later* folds would not take a push back, and the brief's invariant lists "folded". This is from code reading only and was not run: it needs a real push. An unconfined builder that can push could also push onto B's branch directly, which #1038 cannot see, so this closes only part of that gap. The human decides whether this needs a follow-up issue.
- [ ] **A named bundle in the same wave is still put through the sign-off steps of `_drive_wave`.** The patch keeps a named bundle out of only `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`), `_advance_one` (`flow.py:954-955`) and the `_warn_abandoned` lists (`flow.py:4301-4302`, `:4351`). Three later steps in the same pass still go over the whole `wave` / `names` without checking `_named_by_a_do`:
- [ ] **The success criterion is narrower than the invariant, so Check could pass a fix that fails the brief's own self-test.** The Invariant says "this cannot be met by guarding `publish.publish` for one bundle. It spans the draft-texts pre-pass, the publish call, the fold/merge boundary and the dependent/partner holds". The Success criterion tests only case (i), with B in the same wave, B absent from `publish`/`draft_texts`, one hold line and one control. Cases (ii) `_RetryHalt` and (iii) failed-after-planting are only "a test cell is wanted". The same goes for the "not checked" root that holds every bundle, B in a later wave, and the dependent/`Conflicts with` holds. With a stub publisher the real fold/merge hold paths do not run: `held_unpushed` is filled only under `if not dry:` (`flow.py:4936`, `:4962`). So a filter at `flow.py:4876` alone (`complete` minus the named bundles) turns the one required test green. It would leave case (iii) unplumbed, and dependents built on a line that lacks B. Case (iii) needs its own plumbing: the names live in `redirects`, set in the `finally` at `leaves.py:7541`, while the builder's own exception goes on through `except BaseException` (`:7591-7600`) and carries none of them. The planner should either make cases (ii), (iii), the root case and a dependent-held cell (non-dry, or asserting `_runnable` holds) required parts of the criterion, or narrow the Invariant and Scope to what the criterion checks.
- [ ] **A second unattended run still publishes the forged bundle.** The brief puts it out of scope: "persisting the hold across runs (a later run or a manual `pdca publish` still sees COMPLETE …)". The issue is filed as `sev:critical`, "unevidenced sign-off", and the exposure is an *unattended* flow. After this fix the next `pdca flow` (a resume, the zero-id sweep, a cron rerun) reads B as COMPLETE and opens its draft PR. Nothing in that run knows B was named. So the fix moves the critical outcome one run later instead of closing it. The planned hold line says only "check it by hand, then `pdca publish <B>`", not "do not re-run `pdca flow` over it before you check it". A human should decide whether that is acceptable for P1 / sev:critical. If not, either a minimal persisted marker is in scope, or the hold line and the `docs/04-do.md:1045-1047` amendment must say outright that a later flow run will publish B.
- [ ] **The control cell is not defined well enough to check.** The control cell is "a bundle that reached COMPLETE normally is still published as today". The brief does not say how an offline fixture reaches COMPLETE "normally": through Check gates plus a recorded sign-off, or through a set planted before the run. A planted set matches the forged case byte for byte. A control built that way would only show that a bundle the run did not name is published. That is still a valid control, but the planner should say so, so that Do does not use a harness shortcut that skips the path under test.
- [ ] Within the same wave, the run still offers a named bundle to sign-off and applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`) and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE (the stub accepted it) and is only held afterwards. With a real human, the session asks them to accept a bundle this run's own Do already named untrusted, and nothing in the session says so. That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale. Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file a follow-up.
- [ ] A bundle in the run that depends on a Do-named bundle outside the run's ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds). With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait, because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and published stacked on the named bundle's branch. The brief puts "outside the run's drive set" out of scope because "the run never publishes them", but that reason does not cover their dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve known conflict holds when a reported bundle's brief changes — the focused check held the partner with the scheduled edge, then admitted it with the live map, allowing it to build without the work it was scheduled behind. `template/src/pdca_harness/waves.py:390`, `template/src/pdca_harness/flow.py:4954`, `template/src/pdca_harness/flow.py:1308`.; T5 Judgment — Exclude reported bundles from the post-build wave work — a reported AWAITING_SIGNOFF bundle still reached decision handling and a sign-off session in the focused check, and settled checks and sign-off can write into the bundle before the hold. `template/src/pdca_harness/flow.py:4264`, `template/src/pdca_harness/flow.py:4281`, `template/src/pdca_harness/flow.py:222`, `template/src/pdca_harness/driver.py:240`.; **A named bundle is still signed off, auto-iterated and settled in the same wave, and the run writes an accept into it (P2).** `_drive_wave` drops a named bundle only from `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`). Three loops later in the same pass still walk the whole `wave`, all before `_hold_named` (`flow.py:5080`): the auto-iterate loop (`flow.py:4253-4256`), the settle loop (`flow.py:4264-4277`), and the sign-off `pending` list (`flow.py:4281-4283`), which is fed into `_apply_recorded_decision` / `run_signoff_batch` (`flow.py:4318-4340`). **Failing case, run as a probe on the patched tree:** A and B are in one wave. A's unconfined builder plants into B a `patch.diff`, a passing `check-gates.json`, a `SUMMARY.md` with `## 6. NEEDS-HUMAN` / `- (none)` and an empty §9 (so B reads AWAITING_SIGNOFF), and a `signoff-decision` file reading `accept`. The sign-off leaf is in command mode. The run opens no session. It prints `flow: issue_2 — applied the 'accept' sign-off decision already recorded in the bundle; no new session`. It writes `- Outcome: merged-wider` / `- By / date: T / 2026-12-13` into B's §9 through `signoff.record` (`flow.py:222`) and deletes the planted `signoff-decision` (`flow.py:242`). Only then does it print B's hold line, which says "must not be trusted… Check it by hand (what each named path is…)". B ends COMPLETE with a sign-off that names the operator and that this run wrote, so the next `pdca flow` / `pdca publish` publishes it. With the stub sign-off, `_stub_signoff` does the same with no planted file: it ticks every §6 box and records the accept. A planted `iterate-plan` reaches `driver.run_issue` (`flow.py:252-253`), which archives the named bundle's files. This contradicts the patch's own claims: "Such a bundle is driven no further in that wave" (`flow.py:4568`), "it is driven no further in this run" (`flow.py:4235`), and the brief's out-of-scope rule "nothing is written there". This is the round-1 finding class (the hold is taken only after `_drive_wave`), now closed for the build beat only. **Fix:** add `not _named_by_a_do(cfg, d)` to all three loops. Add a cell in which B reads AWAITING_SIGNOFF and carries a planted `signoff-decision`. It should assert that no decision is applied and that B's `SUMMARY.md` bytes do not change.; **A named bundle in the same wave is still put through the sign-off steps of `_drive_wave`.** The patch keeps a named bundle out of only `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`), `_advance_one` (`flow.py:954-955`) and the `_warn_abandoned` lists (`flow.py:4301-4302`, `:4351`). Three later steps in the same pass still go over the whole `wave` / `names` without checking `_named_by_a_do`:. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
