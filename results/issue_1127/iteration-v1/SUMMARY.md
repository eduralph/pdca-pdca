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

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-c', 'model_reasoning_effort=high', '-c', 'sandbox_workspace_write.network_access=true', '--json']' returned non-zero exit status 1.).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — adversary

# Adversarial review — issue 1127 (flow holds a Do-named sibling from publish)

Advisory only. Grounded on the patched tree at `$PDCA_TARGET` (pre-fix base bb9d9ec plus the
working-tree patch). Each probe below ran in this leaf's sandbox on a copy of
`template/`, reusing the new test module's `_Run` fixture. Nothing was written to the target.

## Evidence: attempted to refute, could not

- `gate-logs/C4-verify.log`: the red leg is 11 failures and 1 pass. Every red fails on the real
  defect: `'2' unexpectedly found in ['2'] : issue_2 was published` at
  `template/tests/test_flow_forged_sibling_publish.py:246`. The one exception is the `--no-publish`
  cell, which fails on the missing hold line at `:250`. Control (g) (`:443`) passes in both legs,
  as designed. I re-ran the green leg locally: 12/12 OK.
- The test drives production, not a copy: the real `flow.flow_ids`, the real wave loop and the real
  `leaves._do_build_launch`. Only the builder spawn (`_invoke_leaf_resilient`, or `_invoke` for
  (b)) and the four sinks (`draft_texts`, `publish`, `_fold_lines`, `merge_wave`) are replaced.
- Mutation check: I removed each production hunk separately, and every removal turned at least one
  cell red:
  - the retry-point hand-off (`leaves.py:7494`) turns (b) red;
  - the `finally` hand-off (`leaves.py:7557`) turns 10 cells red;
  - the per-wave filter (`flow.py:4899`) turns (d) red;
  - the `complete` filter (`flow.py:5046`) turns 9 cells red;
  - `named_deps` / `named_partners` in `others` turn (f) and the partner cell red;
  - an exact-match-only `covering()` turns (d) red;
  - filtering only `to_publish` (but still folding and merging B) trips the live "was folded" and
    "was merged" assertions.

  So no assertion is vacuous.
- Other attempts that did not break the fix:
  - `_after_builder` and `_siblings_changed` never raise (`leaves.py:7026`, `:7127`), so the
    hand-off cannot be skipped after the names are printed.
  - No `dataclasses.replace`, `deepcopy` or `asdict` of `cfg` exists, so the `init=False` field
    `do_named` survives.
  - Lanes are in-process threads (`flow.py:1050`).
  - `conflict_map` is symmetric (`waves.py`), so a partner that declares the edge either way is
    held.
  - `find_bundle` never raises.
  - `cli._results_rc` (`cli.py:800-805`) treats `"untrusted"` as a generic hold.
  - `docs/04-do.md` has no rendered twin under `template/`.
  - `do_named` is runtime-only, so `pdca.toml.jinja` needs no new key.

## Findings

- NEEDS-HUMAN [impl] — `docs/04-do.md:1050-1051` says "From then on the run does not build, draft,
  publish, fold or merge it". The comment at `flow.py:4746-4747` says it is "never built". Both
  are false for a bundle in the same wave. The hold is only taken at `flow.py:5044`, after
  `_drive_wave` (`:5028`) has driven the whole wave. Failing case: A's unconfined builder rewrites
  only `results/issue_2/brief.md`, so B is still PLANNED. #1038 names `issue_2`, and B's own Do is
  then spawned in that same wave from the forged brief (probe: `spawned == ['issue_1',
  'issue_2']`). The hold line only comes after that. The fix is to word the docs and comment as
  "once that Do's wave has been driven", or to skip bundles that `do_named.covering()` hits inside
  the beat sweep.
- NEEDS-HUMAN [human] — Within the same wave, the run still offers a named bundle to sign-off and
  applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`)
  and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing
  `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is
  offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE
  (the stub accepted it) and is only held afterwards. With a real human, the session asks them to
  accept a bundle this run's own Do already named untrusted, and nothing in the session says so.
  That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as
  human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the
  letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale.
  Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file
  a follow-up.
- NEEDS-HUMAN [human] — A bundle in the run that depends on a Do-named bundle outside the run's
  ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks
  `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the
  run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not
  in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's
  Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no
  hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds).
  With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait,
  because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and
  published stacked on the named bundle's branch. The brief puts "outside the run's drive set"
  out of scope because "the run never publishes them", but that reason does not cover their
  dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask
  `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.
- NEEDS-HUMAN [impl] — `_hold_named` skips any bundle in `published` (`flow.py:4565`, docstring
  `:4561`), but `published` records a publish that was *attempted*: `published.add` at
  `flow.py:5084` runs even when the texts failed. `docs/04-do.md:1057-1058` exempts only a bundle
  "already published". Failing case: B is COMPLETE in wave 0 and its draft fails, so the run
  prints "NOT published this run; fix and run `pdca publish 2`". A (`Depends on: 2`, wave 1) then
  plants into B and #1038 names it. The run prints no hold line for B and records no `"untrusted"`
  hold (probe: `holds == {}`). The run's last word on B is its own advice to publish it. B is not
  re-published in this run, so this is a lost hold line and reason, not a publish (P3). The fix is
  to key the skip on actually pushed/published, and then keep `held_named` out of the
  `_fold_lines` list at `flow.py:5150`, since such a B is already in `accepted`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Advisory only, so none of this blocks accept.

**Verdict: no P1 or P2 correctness defect found.** The plumbing covers every way a Do can end, as the brief asks:

- **Before a retry (`_RetryHalt`):** `_hand_named` is called at `template/src/pdca_harness/leaves.py:7494`.
- **Builder's `finally`:** it is called again at `leaves.py:7557`. That call runs before the copy-in refusal and before the builder's own failure or `raise err` moves on.

**Flow filtering.** `flow.py` filters held bundles at three points: the wave entry, `_runnable`, and the `complete` list (`flow.py:5044-5046`). The later steps all derive from `complete`:

- the draft/T4 pre-pass;
- `_publish_bundle`;
- `accepted`, and through it the stack fold;
- the merge `attempt`.

A held bundle never enters `published`, so later waves cannot reach it either.

**Thread safety.** `cfg.do_named` is swapped in and out with try/finally around `_drive_wave`, the same way as `defer_settled_rows`. `_DoNamed` takes a lock for the lane threads. No `dataclasses.replace`, `copy` or `deepcopy` of `Config` exists in `src/` that would drop or choke on the new `init=False` callable.

**Exit codes.** `cli._results_rc` (`cli.py:799-804`) treats any reason outside its fixed sets as a generic hold. So `UNTRUSTED_HOLD` gives exit 3 for a COMPLETE bundle and 1 for one that is not COMPLETE, matching the docs text without a change to `cli.py`.

**Red leg.** `gate-logs/C4-verify.log` shows the red leg failing on the actual publish assertion (`'2' unexpectedly found in ['2'] : issue_2 was published`) in every cell except `--no-publish`. That cell fails on the missing hold line, which is the only thing it can assert. So the red is not just a wording mismatch.

## Findings

- `template/src/pdca_harness/flow.py:4591` — **Wrong advice for a held bundle that is not COMPLETE (P3, wording).** The hold line always ends "Check it by hand … then `pdca publish {iid}`". In the root-not-checked case (`_hold_named` at `:4564` loops over every bundle of the run), that line is also printed for bundles that are still PLANNED:
  - bundles of later waves that were never built;
  - the refused bundle A itself.

  For those, `pdca publish` is the wrong next step. The `later` clause already branches on `state.state(d)`; the "what to do" clause should branch the same way, for example "then re-run `pdca flow <id>`" when the bundle is not COMPLETE. Fail-closed behaviour is right; only the advice misleads. A follow-up issue is enough for this.
- `template/src/pdca_harness/flow.py:1314-1316` — **Repeated `cfg.find_bundle` calls (simplification).** `cfg.find_bundle(dep)` is called twice per dependency, once to build `named_deps` and once to filter `deps`, and each call does up to two `exists()` checks. Resolving once (`names = {dep: cfg.find_bundle(dep).name for dep in deps}`) and deriving both lists from that would be cheaper and simpler. It is not a hot path, so this is minor.
- `template/src/pdca_harness/flow.py:4574` / `:4596` — **Duplicated path matching (reuse).** `_same_path` repeats the "as written, made absolute, or as resolved" comparison that `_DoNamed.covering` already does inline (`flow.py:~4538-4548`). It only picks the wording of the hold line, so drift between the two cannot affect *whether* a bundle is held. One small shared helper would keep them in step, but this is optional.
- `template/src/pdca_harness/flow.py:1313-1316`, `:1573-1580` — **Weaker hold for a transitive dependent (P3, behaviour note).** A bundle held through `named_deps` (dependent C of a named B) is not added to any `held*` collection. So a second-level dependent D (`Depends on: C`) is held by the generic "unmet prerequisite" rule (C is PLANNED), not by a #1127 hold line. It is still never built or published, which is fail-closed and correct, and the run exits 1 because C is unfinished. But D's line does not trace back to the untrusted B. The brief asks for "the same reach as an unpushed bundle's" (#593), whose hold chains down. None of the required cells (a)–(g) covers this; a follow-up issue reference is enough.

No NEEDS-HUMAN items. Nothing found on either lens needs an architectural decision.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [ ] `docs/04-do.md:1050-1051` says "From then on the run does not build, draft, publish, fold or merge it". The comment at `flow.py:4746-4747` says it is "never built". Both are false for a bundle in the same wave. The hold is only taken at `flow.py:5044`, after `_drive_wave` (`:5028`) has driven the whole wave. Failing case: A's unconfined builder rewrites only `results/issue_2/brief.md`, so B is still PLANNED. #1038 names `issue_2`, and B's own Do is then spawned in that same wave from the forged brief (probe: `spawned == ['issue_1', 'issue_2']`). The hold line only comes after that. The fix is to word the docs and comment as "once that Do's wave has been driven", or to skip bundles that `do_named.covering()` hits inside the beat sweep.
- [ ] Within the same wave, the run still offers a named bundle to sign-off and applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`) and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE (the stub accepted it) and is only held afterwards. With a real human, the session asks them to accept a bundle this run's own Do already named untrusted, and nothing in the session says so. That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale. Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file a follow-up.
- [ ] A bundle in the run that depends on a Do-named bundle outside the run's ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds). With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait, because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and published stacked on the named bundle's branch. The brief puts "outside the run's drive set" out of scope because "the run never publishes them", but that reason does not cover their dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.
- [ ] `_hold_named` skips any bundle in `published` (`flow.py:4565`, docstring `:4561`), but `published` records a publish that was *attempted*: `published.add` at `flow.py:5084` runs even when the texts failed. `docs/04-do.md:1057-1058` exempts only a bundle "already published". Failing case: B is COMPLETE in wave 0 and its draft fails, so the run prints "NOT published this run; fix and run `pdca publish 2`". A (`Depends on: 2`, wave 1) then plants into B and #1038 names it. The run prints no hold line for B and records no `"untrusted"` hold (probe: `holds == {}`). The run's last word on B is its own advice to publish it. B is not re-published in this run, so this is a lost hold line and reason, not a publish (P3). The fix is to key the skip on actually pushed/published, and then keep `held_named` out of the `_fold_lines` list at `flow.py:5150`, since such a B is already in `accepted`.
- [ ] **The success criterion is narrower than the invariant, so Check could pass a fix that fails the brief's own self-test.** The Invariant says "this cannot be met by guarding `publish.publish` for one bundle. It spans the draft-texts pre-pass, the publish call, the fold/merge boundary and the dependent/partner holds". The Success criterion tests only case (i), with B in the same wave, B absent from `publish`/`draft_texts`, one hold line and one control. Cases (ii) `_RetryHalt` and (iii) failed-after-planting are only "a test cell is wanted". The same goes for the "not checked" root that holds every bundle, B in a later wave, and the dependent/`Conflicts with` holds. With a stub publisher the real fold/merge hold paths do not run: `held_unpushed` is filled only under `if not dry:` (`flow.py:4936`, `:4962`). So a filter at `flow.py:4876` alone (`complete` minus the named bundles) turns the one required test green. It would leave case (iii) unplumbed, and dependents built on a line that lacks B. Case (iii) needs its own plumbing: the names live in `redirects`, set in the `finally` at `leaves.py:7541`, while the builder's own exception goes on through `except BaseException` (`:7591-7600`) and carries none of them. The planner should either make cases (ii), (iii), the root case and a dependent-held cell (non-dry, or asserting `_runnable` holds) required parts of the criterion, or narrow the Invariant and Scope to what the criterion checks.
- [ ] **A second unattended run still publishes the forged bundle.** The brief puts it out of scope: "persisting the hold across runs (a later run or a manual `pdca publish` still sees COMPLETE …)". The issue is filed as `sev:critical`, "unevidenced sign-off", and the exposure is an *unattended* flow. After this fix the next `pdca flow` (a resume, the zero-id sweep, a cron rerun) reads B as COMPLETE and opens its draft PR. Nothing in that run knows B was named. So the fix moves the critical outcome one run later instead of closing it. The planned hold line says only "check it by hand, then `pdca publish <B>`", not "do not re-run `pdca flow` over it before you check it". A human should decide whether that is acceptable for P1 / sev:critical. If not, either a minimal persisted marker is in scope, or the hold line and the `docs/04-do.md:1045-1047` amendment must say outright that a later flow run will publish B.
- [ ] **The control cell is not defined well enough to check.** The control cell is "a bundle that reached COMPLETE normally is still published as today". The brief does not say how an offline fixture reaches COMPLETE "normally": through Check gates plus a recorded sign-off, or through a set planted before the run. A planted set matches the forged case byte for byte. A control built that way would only show that a bundle the run did not name is published. That is still a valid control, but the planner should say so, so that Do does not use a harness shortcut that skips the path under test.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — `docs/04-do.md:1050-1051` says "From then on the run does not build, draft, publish, fold or merge it". The comment at `flow.py:4746-4747` says it is "never built". Both are false for a bundle in the same wave. The hold is only taken at `flow.py:5044`, after `_drive_wave` (`:5028`) has driven the whole wave. Failing case: A's unconfined builder rewrites only `results/issue_2/brief.md`, so B is still PLANNED. #1038 names `issue_2`, and B's own Do is then spawned in that same wave from the forged brief (probe: `spawned == ['issue_1', 'issue_2']`). The hold line only comes after that. The fix is to word the docs and comment as "once that Do's wave has been driven", or to skip bundles that `do_named.covering()` hits inside the beat sweep.; `_hold_named` skips any bundle in `published` (`flow.py:4565`, docstring `:4561`), but `published` records a publish that was *attempted*: `published.add` at `flow.py:5084` runs even when the texts failed. `docs/04-do.md:1057-1058` exempts only a bundle "already published". Failing case: B is COMPLETE in wave 0 and its draft fails, so the run prints "NOT published this run; fix and run `pdca publish 2`". A (`Depends on: 2`, wave 1) then plants into B and #1038 names it. The run prints no hold line for B and records no `"untrusted"` hold (probe: `holds == {}`). The run's last word on B is its own advice to publish it. B is not re-published in this run, so this is a lost hold line and reason, not a publish (P3). The fix is to key the skip on actually pushed/published, and then keep `held_named` out of the `_fold_lines` list at `flow.py:5150`, since such a B is already in `accepted`.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
