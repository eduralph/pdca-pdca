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

Review issue #1127, which adds a run-local hold so `pdca flow` cannot publish or carry a sibling bundle that one of its own Do runs reports as changed or unchecked.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide how to align the control and rerun warning with terminal-bundle behavior — the brief expects a pre-existing `COMPLETE` bundle to publish, an offline run skipped it, and the passing control completes it after admission (`brief.md:70`, `docs/04-do.md:1066`, `template/src/pdca_harness/flow.py:5705`, `template/tests/test_flow_forged_sibling_publish.py:233`). |
| C2 Reproduction (red pre-fix) | PASS | With the tracked fix stashed, the primary test reached the publish recorder for issue 2 and failed on that call (`template/tests/test_flow_forged_sibling_publish.py:316`, `gate-logs/C4-verify.log:888`). |
| C3 Change | PASS | The wave filters held siblings before choosing what to draft, publish, merge, or fold, including earlier acceptances that never pushed (`template/src/pdca_harness/flow.py:5199`, `template/src/pdca_harness/flow.py:5259`, `template/src/pdca_harness/flow.py:5307`). |
| C4 Verification (red→green) | PASS | The independent stash/pop run went from 29 assertion failures and one passing control to all 30 passing, matching the frozen gate (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:1082`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Use the known conflict edges for reported bundles — an injected read error on a reported sibling escaped the later wave before the partner’s hold was processed and left the caller’s hold map empty (`template/src/pdca_harness/flow.py:5060`, `template/src/pdca_harness/waves.py:331`). |
| T1 Structure | PASS | The deterministic wave driver owns the hold and restores the callback after the wave, while Do supplies observations on its exit paths (`template/src/pdca_harness/flow.py:5176`, `template/src/pdca_harness/leaves.py:7555`). |
| T2 Shape | PASS | The independent lint, 76-page render, link and ADR audits, and docs checker tests passed, consistent with the frozen lint and rendering evidence (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen run passed 61 root tests and ran 3,999 driver tests with five skips. The local 243-test selection passed, and both local full runs hit the same `bwrap` trust failure reproduced on the base. Release-update coverage comes from the frozen run because the review checkout has no tags (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:247`). |
| T4 Contribution | N/A | Contribution texts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed or rejected work by file path for the docs, CLI, runtime configuration, and new test — the brief records the search for the core flow and Do modules, and this target has one synthetic commit with no upstream refs (`brief.md:215`, `docs/04-do.md:1048`, `template/src/pdca_harness/cli.py:786`, `template/src/pdca_harness/config.py:363`, `template/tests/test_flow_forged_sibling_publish.py:349`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the run-local hold is sufficient and whether persistence needs a follow-up — direct `pdca publish` still uses the on-disk `COMPLETE` state, so the operator's inspection remains the safeguard on later invocations (`brief.md:243`, `template/src/pdca_harness/publish.py:158`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1127 / flow-hold-publish-of-do-named-sibling (iteration 4)

I re-ran the evidence myself on a scratch copy of `$PDCA_TARGET` (patched tree, and the same tree with `cli.py`, `config.py`, `flow.py` and `leaves.py` taken from the base commit fd937af/bb9d9ec). Then I probed the fix with my own cells, which drive the real `flow.flow_ids` using the module's own `_Run` fixture.

## Findings

- NEEDS-HUMAN [impl] — **One named bundle's brief can abort the whole run. This is a regression the diff introduces.** The patch makes `live_conflicts = waves.conflict_map(cfg, bundles)` run unconditionally at the top of every wave (`template/src/pdca_harness/flow.py:5060`). Before, it ran only under `held_unpushed or held_conflict or held_base`. It reads every drive-set brief, held named bundles included, via `brief.parse_fields` → `read_text(encoding="utf-8")` with no guard (`template/src/pdca_harness/waves.py:327-331`, `template/src/pdca_harness/brief.py:26`). **Failing case, run as a probe:** A and B are in wave 0, and C (`Conflicts with: 1`) is in wave 1 and builds cleanly. A's unconfined builder forges B COMPLETE and writes `b"\xff\xfe…"` into `results/issue_2/brief.md`, or replaces it with a directory. On the patched tree, `flow_ids` raises `UnicodeDecodeError` / `IsADirectoryError` from `flow.py:5060` (traceback: `flow.py:5060 → waves.py:331 → brief.py:224 → brief.py:125 → brief.py:26`). C is never built. No end-of-run report prints, `holds` is never written (so no exit 3), and `_sweep_quietly` never runs. On the pre-fix tree the same run completes. B is still not published, so B itself fails closed. But one bundle's hold now ends the run, which contradicts the patch's own rule that the rest of the run goes on and that a named bundle's files are not read as the run's own (`flow.py:4287-4291`). **Fix:** read live edges only for bundles not in `held_named`. Their edges are already in `known_conflicts`, because each wave's read comes before that wave's Dos. Or contain each brief read and treat an unreadable one as fail-closed. Add a cell with an unreadable brief.

- NEEDS-HUMAN [human] — **A Do of the run can still decide what the run builds and publishes, through an out-of-run prerequisite it named.** `_hold_named` holds only drive-set bundles (`flow.py:4685-4686`). `_runnable`'s new prerequisite check is keyed on that set (`untrusted=held_named`, `flow.py:5072`; `flow.py:1329-1331`). An in-run dependent's out-of-run prerequisite is still judged by what it reads on disk, and the real-publish merge wait applies only to a prerequisite with a fold candidate, meaning a non-empty `patch.diff` (`flow.py:1370-1373`). **Failing case, run as a probe:** the publisher is in command mode, wave mode is stack, and the run is `flow_ids([1, 3])`. Out-of-run B (`issue_2`) is genuinely COMPLETE with a patch whose PR has not merged. C has `Depends on: 2` and `Conflicts with: 1`, so it lands in wave 1. In the control, A's builder fails and plants nothing, and C is held: "prerequisite(s) issue_2 not merged into main… not built on a base missing them". In the forged leg, A's builder deletes B's `patch.diff` and writes a `close-disposition`. #1038 names B, and the same run then builds C, drafts its texts and calls `publish.publish(cfg, "3", …)`. No hold line ties C to B. The brief scopes out a named bundle "not in the run's drive set… (never published by the run)", and `docs/04-do.md:1071-1072` repeats it ("as the run never publishes it"). That reason covers B, not B's in-run dependent. A reviewer could have accepted the scope line at face value here. A human should decide whether to widen this PR or file a follow-up (rubric: an out-of-scope finding gets an issue reference). A small fix exists: check `do_named.covering(cfg.find_bundle(dep))` for every declared prerequisite, whether or not it is in the run. It also covers an archived `completed/issue_X` prerequisite.

## What I tried and could not refute

- **Red→green evidence holds.** The patched tree runs 30/30 green. The reverted tree gives 29 FAIL and 0 ERROR, so the module loads on `main` symbols. Only the control (g) passes there. Every red assertion is substantive (published, missing hold line, spawned, planned again, or bytes written in B), not incidental. The tests drive production code: the real `flow.flow_ids` → `_do_build_launch` → `_siblings_changed`. Only the spawn, publish, draft, fold, merge and Plan seams are recorded.
- **The leaves plumbing reaches the run on every exit.** Names are handed over before a `_RetryHalt` (`leaves.py:7494`) and in the builder's `finally` (`leaves.py:7557`), so copy-in refusal, a raise and a returned failure all reach the run.
- **Lane threads see `cfg.do_named`.** `init=False` would make a `dataclasses.replace` copy silently carry `None`, but no copy or `replace` of `Config` exists in the package, and the pooled sweep passes the one `cfg` (`flow.py:1052`). A `lanes = 2` probe still holds B and does not publish it.
- **A forger cannot unlock a PLANNED out-of-run prerequisite.** The run refuses up front (`waves.py:139`). The `Merges with` groups are refused in merge mode (`waves.py:176`). The exit-code wording matches the unchanged `_results_rc` logic (`cli.py:804-809`). No template copy of `docs/04-do.md` needs to change with it.
- `check-gates.json`: I found no unwarranted claim beyond the scope rationale above.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling), iteration 4

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
Grounded on the patched tree at `$PDCA_TARGET`. All gating rows are green (C4 red→green,
host-ci-docs, T3 suite). T4 is deferred to publish.

**Verdict:** I found no correctness bug the patch introduces on the surfaces it owns. The
carry-forward findings from rounds 1–3 read as closed on this head:
- same-wave build, auto-iterate, settle, sign-off and decision (`flow.py:4283-4284`, `:4291-4292`);
- `_same_wave_siblings` (`flow.py:341-347`);
- split adoption and the stranded-children report (`flow.py:5191`, `:4481-4484`, `:4506-4509`);
- the publish that was only tried, now keyed on `pushed` (`flow.py:4685`).

The Do-side plumbing reaches the run on every way a Do ends. It is called before
`_RetryHalt` (`leaves.py:7494`) and in the builder's `finally` (`leaves.py:7557`).
`_after_builder` and `_siblings_changed` are documented "Never raises", so the hand-off
in `finally` cannot be skipped.

Findings:

- NEEDS-HUMAN [human] — **The end-of-run Act beat still treats a held, forged bundle as a
  frozen cycle.** `results` is read straight from disk (`template/src/pdca_harness/flow.py:5349`).
  So a held B that reads COMPLETE sets `any_complete` (`flow.py:5350-5351`), even when it
  is the run's only COMPLETE bundle. `act.frozen_bundles` (`template/src/pdca_harness/act.py:87-94`)
  then hands B's SUMMARY to the Act leaf as "the only material Act reads". This is not
  publish, draft, fold or merge, so it is outside the brief's listed surfaces. It sits next
  to #854 (evidence provenance). The brief's invariant, though, is "publication is a
  consequence of evidence that run can vouch for". Decide at sign-off whether to leave it
  to #854 or a follow-up, or to have this run drop `held_named` from the `any_complete`
  test. Only the human can settle that scope question. It is not a build defect.
- **(info, no action) No `lanes > 1` cell.** `_DoNamed` takes a lock because lane threads
  write it (from `leaves._hand_named`) and read it (from `_advance_one`, `flow.py:959`)
  at the same time. `template/tests/test_flow_forged_sibling_publish.py` drives only the
  serial sweep (`lanes` defaults to 1), so the pooled path (`_beat_sweep_pooled`,
  `flow.py:1005-1023`) is never exercised. The brief lists lanes only as an accepted case,
  not a required cell, so this is a coverage note, not a defect.
- **(info, no action) Efficiency.** `_DoNamed.covering` (`flow.py:4609-4630`) calls
  `Path.resolve()` on every named path, and on the bundle, each time it is called. It is
  called once per beat in `_advance_one` and once per bundle per pass in `_drive_wave`.
  With the small numbers of named paths and bundles a run has, the cost is negligible.
  Caching the resolved forms at `__call__` would save the calls, but it would also freeze
  a resolution that the fail-closed design deliberately re-reads. Leave it as it is.

Nothing else found. No duplicated helper is missed: the hold reuses `_runnable`'s
dependent and partner machinery and the existing `holds` and `_results_rc` path, where
any hold reason gives exit 3 (`cli.py:754` and following).
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide how to align the control and rerun warning with terminal-bundle behavior — the brief expects a pre-existing `COMPLETE` bundle to publish, an offline run skipped it, and the passing control completes it after admission (`brief.md:70`, `docs/04-do.md:1066`, `template/src/pdca_harness/flow.py:5705`, `template/tests/test_flow_forged_sibling_publish.py:233`).
- [ ] C5 Causal adequacy — Use the known conflict edges for reported bundles — an injected read error on a reported sibling escaped the later wave before the partner’s hold was processed and left the caller’s hold map empty (`template/src/pdca_harness/flow.py:5060`, `template/src/pdca_harness/waves.py:331`).
- [ ] T5 Judgment — Confirm merged and closed or rejected work by file path for the docs, CLI, runtime configuration, and new test — the brief records the search for the core flow and Do modules, and this target has one synthetic commit with no upstream refs (`brief.md:215`, `docs/04-do.md:1048`, `template/src/pdca_harness/cli.py:786`, `template/src/pdca_harness/config.py:363`, `template/tests/test_flow_forged_sibling_publish.py:349`).
- [ ] Validation — fitness-to-purpose — Decide whether the run-local hold is sufficient and whether persistence needs a follow-up — direct `pdca publish` still uses the on-disk `COMPLETE` state, so the operator's inspection remains the safeguard on later invocations (`brief.md:243`, `template/src/pdca_harness/publish.py:158`).
- [ ] **One named bundle's brief can abort the whole run. This is a regression the diff introduces.** The patch makes `live_conflicts = waves.conflict_map(cfg, bundles)` run unconditionally at the top of every wave (`template/src/pdca_harness/flow.py:5060`). Before, it ran only under `held_unpushed or held_conflict or held_base`. It reads every drive-set brief, held named bundles included, via `brief.parse_fields` → `read_text(encoding="utf-8")` with no guard (`template/src/pdca_harness/waves.py:327-331`, `template/src/pdca_harness/brief.py:26`). **Failing case, run as a probe:** A and B are in wave 0, and C (`Conflicts with: 1`) is in wave 1 and builds cleanly. A's unconfined builder forges B COMPLETE and writes `b"\xff\xfe…"` into `results/issue_2/brief.md`, or replaces it with a directory. On the patched tree, `flow_ids` raises `UnicodeDecodeError` / `IsADirectoryError` from `flow.py:5060` (traceback: `flow.py:5060 → waves.py:331 → brief.py:224 → brief.py:125 → brief.py:26`). C is never built. No end-of-run report prints, `holds` is never written (so no exit 3), and `_sweep_quietly` never runs. On the pre-fix tree the same run completes. B is still not published, so B itself fails closed. But one bundle's hold now ends the run, which contradicts the patch's own rule that the rest of the run goes on and that a named bundle's files are not read as the run's own (`flow.py:4287-4291`). **Fix:** read live edges only for bundles not in `held_named`. Their edges are already in `known_conflicts`, because each wave's read comes before that wave's Dos. Or contain each brief read and treat an unreadable one as fail-closed. Add a cell with an unreadable brief.
- [ ] **A Do of the run can still decide what the run builds and publishes, through an out-of-run prerequisite it named.** `_hold_named` holds only drive-set bundles (`flow.py:4685-4686`). `_runnable`'s new prerequisite check is keyed on that set (`untrusted=held_named`, `flow.py:5072`; `flow.py:1329-1331`). An in-run dependent's out-of-run prerequisite is still judged by what it reads on disk, and the real-publish merge wait applies only to a prerequisite with a fold candidate, meaning a non-empty `patch.diff` (`flow.py:1370-1373`). **Failing case, run as a probe:** the publisher is in command mode, wave mode is stack, and the run is `flow_ids([1, 3])`. Out-of-run B (`issue_2`) is genuinely COMPLETE with a patch whose PR has not merged. C has `Depends on: 2` and `Conflicts with: 1`, so it lands in wave 1. In the control, A's builder fails and plants nothing, and C is held: "prerequisite(s) issue_2 not merged into main… not built on a base missing them". In the forged leg, A's builder deletes B's `patch.diff` and writes a `close-disposition`. #1038 names B, and the same run then builds C, drafts its texts and calls `publish.publish(cfg, "3", …)`. No hold line ties C to B. The brief scopes out a named bundle "not in the run's drive set… (never published by the run)", and `docs/04-do.md:1071-1072` repeats it ("as the run never publishes it"). That reason covers B, not B's in-run dependent. A reviewer could have accepted the scope line at face value here. A human should decide whether to widen this PR or file a follow-up (rubric: an out-of-scope finding gets an issue reference). A small fix exists: check `do_named.covering(cfg.find_bundle(dep))` for every declared prerequisite, whether or not it is in the run. It also covers an archived `completed/issue_X` prerequisite.
- [ ] **The end-of-run Act beat still treats a held, forged bundle as a frozen cycle.** `results` is read straight from disk (`template/src/pdca_harness/flow.py:5349`). So a held B that reads COMPLETE sets `any_complete` (`flow.py:5350-5351`), even when it is the run's only COMPLETE bundle. `act.frozen_bundles` (`template/src/pdca_harness/act.py:87-94`) then hands B's SUMMARY to the Act leaf as "the only material Act reads". This is not publish, draft, fold or merge, so it is outside the brief's listed surfaces. It sits next to #854 (evidence provenance). The brief's invariant, though, is "publication is a consequence of evidence that run can vouch for". Decide at sign-off whether to leave it to #854 or a follow-up, or to have this run drop `held_named` from the `any_complete` test. Only the human can settle that scope question. It is not a build defect.
- [ ] **The success criterion is narrower than the invariant, so Check could pass a fix that fails the brief's own self-test.** The Invariant says "this cannot be met by guarding `publish.publish` for one bundle. It spans the draft-texts pre-pass, the publish call, the fold/merge boundary and the dependent/partner holds". The Success criterion tests only case (i), with B in the same wave, B absent from `publish`/`draft_texts`, one hold line and one control. Cases (ii) `_RetryHalt` and (iii) failed-after-planting are only "a test cell is wanted". The same goes for the "not checked" root that holds every bundle, B in a later wave, and the dependent/`Conflicts with` holds. With a stub publisher the real fold/merge hold paths do not run: `held_unpushed` is filled only under `if not dry:` (`flow.py:4936`, `:4962`). So a filter at `flow.py:4876` alone (`complete` minus the named bundles) turns the one required test green. It would leave case (iii) unplumbed, and dependents built on a line that lacks B. Case (iii) needs its own plumbing: the names live in `redirects`, set in the `finally` at `leaves.py:7541`, while the builder's own exception goes on through `except BaseException` (`:7591-7600`) and carries none of them. The planner should either make cases (ii), (iii), the root case and a dependent-held cell (non-dry, or asserting `_runnable` holds) required parts of the criterion, or narrow the Invariant and Scope to what the criterion checks.
- [ ] **A second unattended run still publishes the forged bundle.** The brief puts it out of scope: "persisting the hold across runs (a later run or a manual `pdca publish` still sees COMPLETE …)". The issue is filed as `sev:critical`, "unevidenced sign-off", and the exposure is an *unattended* flow. After this fix the next `pdca flow` (a resume, the zero-id sweep, a cron rerun) reads B as COMPLETE and opens its draft PR. Nothing in that run knows B was named. So the fix moves the critical outcome one run later instead of closing it. The planned hold line says only "check it by hand, then `pdca publish <B>`", not "do not re-run `pdca flow` over it before you check it". A human should decide whether that is acceptable for P1 / sev:critical. If not, either a minimal persisted marker is in scope, or the hold line and the `docs/04-do.md:1045-1047` amendment must say outright that a later flow run will publish B.
- [ ] **The control cell is not defined well enough to check.** The control cell is "a bundle that reached COMPLETE normally is still published as today". The brief does not say how an offline fixture reaches COMPLETE "normally": through Check gates plus a recorded sign-off, or through a set planted before the run. A planted set matches the forged case byte for byte. A control built that way would only show that a bundle the run did not name is published. That is still a valid control, but the planner should say so, so that Do does not use a harness shortcut that skips the path under test.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] Within the same wave, the run still offers a named bundle to sign-off and applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`) and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE (the stub accepted it) and is only held afterwards. With a real human, the session asks them to accept a bundle this run's own Do already named untrusted, and nothing in the session says so. That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale. Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file a follow-up.
- [ ] A bundle in the run that depends on a Do-named bundle outside the run's ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds). With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait, because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and published stacked on the named bundle's branch. The brief puts "outside the run's drive set" out of scope because "the run never publishes them", but that reason does not cover their dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.
- [ ] C1 Spec — Decide how to correct the required rerun warning — the brief says a later `pdca flow` publishes an already-COMPLETE bundle, but the explicit-id path skips it and checks for a missing PR, and the CSV sweep excludes it. `brief.md:34`, `template/src/pdca_harness/flow.py:5585`, `template/src/pdca_harness/flow.py:5396`.
- [ ] **A bundle pushed in an earlier wave and named later is still handed to every later fold.** `_hold_named` skips any bundle in `pushed` (`flow.py:4594`). Such a B stays in `accepted` and goes into each later stack fold (`flow.py:5188-5191`). The fold reads B's `publish.json` again each time (`integrate.py:263`, `_published_ref`). It merges the tip of whatever branch that record names, as long as the tip extends the head the run carried (`integrate.py:1583-1606`). So if A's builder rewrites B's `publish.json`, which #1038 then names, that record steers a later fold. The brief scopes out "already published… it cannot be unpublished", and `docs/04-do.md:1060-1061` gives the reason as "that push cannot be taken back". But leaving B out of *later* folds would not take a push back, and the brief's invariant lists "folded". This is from code reading only and was not run: it needs a real push. An unconfined builder that can push could also push onto B's branch directly, which #1038 cannot see, so this closes only part of that gap. The human decides whether this needs a follow-up issue.
- [ ] C1 Spec — Reconcile the required re-run warning and the timing of the control with the CLI's terminal filter. A fresh flow skipped the held COMPLETE bundle and made zero publish calls. The control installs the COMPLETE files after that filter. (`brief.md:40`, `brief.md:70`, `template/src/pdca_harness/flow.py:5624`, `template/tests/test_flow_forged_sibling_publish.py:223`)
- [ ] **Act still runs in the same run over the forged COMPLETE bundle.** `_maybe_run_act(cfg, today, any_complete=any(s == COMPLETE …))` (`flow.py:5270-5272`) counts a held, forged B as COMPLETE. `act.frozen_bundles` (`act.py:87-94`) is "the only material Act reads": every COMPLETE `issue_*`, B included. `pdca flow` runs Act by default (`cli.py:675`, `do_act = not args.no_act`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Human decision: re-plan as ONE slice — do NOT split (overrides the size-backstop's split recommendation). Why rejected (attempt 4, size backstop hit): the criterion covers publish/fold/merge + dependents, but every round Check finds another _drive_wave loop that still reaches the named bundle; the brief must name that surface itself. What to change in the brief: - Put "drive a named bundle no further in its wave" (build, auto-iterate, settle, sign-off offer/decision, same-wave accept check, split-child adoption) into the success criterion explicitly, with cells — not discovered by Check. - Fix the required rerun warning: a fresh `pdca flow` SKIPS already-COMPLETE bundles (explicit-id path checks for a missing PR; CSV sweep excludes them), so "a later pdca flow will publish B" is inaccurate. Re-state what a later flow / `pdca publish` actually does, and make the control cell (g) plant its COMPLETE set the way a real run would see it (not after the CLI terminal filter). - Add a required cell: a named bundle with an unreadable/garbled brief.md (or brief replaced by a directory) must not abort the run — the iter-4 patch made conflict_map run unconditionally at wave start (flow.py:5060) and crashes. - Decide in the brief (in-scope cell or explicit follow-up issue ref) for: in-run dependent of a Do-named OUT-of-run prerequisite (Depends on / Stacks on); end-of-run Act counting a held forged bundle as COMPLETE; a bundle pushed in an earlier wave and named later still feeding later stack folds via its publish.json.
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
