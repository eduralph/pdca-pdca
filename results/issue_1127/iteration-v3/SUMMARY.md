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

Review issue #1127, a same-run hold that keeps `pdca flow` from publishing a sibling bundle one of its own Dos reported as untrusted.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Reconcile the required re-run warning and the timing of the control with the CLI's terminal filter. A fresh flow skipped the held COMPLETE bundle and made zero publish calls. The control installs the COMPLETE files after that filter. (`brief.md:40`, `brief.md:70`, `template/src/pdca_harness/flow.py:5624`, `template/tests/test_flow_forged_sibling_publish.py:223`) |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the test retained, the primary case reached the stub publisher for issue 2 and failed on that observed call. (`template/tests/test_flow_forged_sibling_publish.py:303`, `review-tmp/red.log:741`) |
| C3 Change | PASS | The in-run hold reaches the publication boundary before drafting or publishing, including when a Do exits through a retry refusal or builder failure. (`template/src/pdca_harness/leaves.py:7494`, `template/src/pdca_harness/leaves.py:7557`, `template/src/pdca_harness/flow.py:5119`) |
| C4 Verification (red→green) | PASS | The independent rerun loaded and ran 26 cases per leg. Stashing yielded 25 assertion failures and a green control. Restoring the patch yielded 26 passes and matched the frozen gate. (`review-tmp/red.log:944`, `review-tmp/green.log:29`, `gate-logs/C4-verify.log:937`) |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Exclude held bundles from the same-wave sign-off conflict check. In the non-stub stack path, the probe passed held issue 2 as an accepted sibling in issue 3's check, so a held patch can influence sign-off on unrelated work. (`template/src/pdca_harness/flow.py:320`, `template/src/pdca_harness/flow.py:341`, `template/src/pdca_harness/flow.py:5091`) |
| T1 Structure | PASS | The driver owns the hold in a lock-protected run context and restores the callback after the wave, keeping the decision deterministic. (`template/src/pdca_harness/flow.py:4551`, `template/src/pdca_harness/flow.py:5097`) |
| T2 Shape | PASS | Docs lint, the 76-page render, and its link audit passed locally and in both frozen docs gates. The docs checker tests also passed locally. (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`) |
| T3 Runtime | PASS | The frozen root and driver suites passed. Both local reruns hit the same installed `bwrap` trust failure reproduced on the base, and the disposable checkout lacked release tags for update compatibility. (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`) |
| T4 Contribution | N/A | The PR description and commit message are drafted after Check. The contribution gate runs its substantive audit at publish. (`gate-logs/T4-contribution.log:10`) |
| T5 Judgment | NEEDS-HUMAN [impl] | Suppress recovery commands derived from held split records. The passing split test still printed `drive them with pdca flow 4`, directing the operator to act on the held parent's lineage. (`template/tests/test_flow_forged_sibling_publish.py:729`, `template/src/pdca_harness/flow.py:4485`, `template/src/pdca_harness/flow.py:5277`) |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the run-only hold is sufficient or calls for a persistence follow-up, and confirm prior art by affected path before sign-off. (`docs/04-do.md:1061`, `brief.md:215`, `brief.md:247`) |

The brief records merged and closed-unmerged work by path for `flow.py` and `leaves.py`. It also lists `publish.py`, which this patch leaves untouched. The disposable checkout has one synthetic base commit and no remote, so it could confirm the patch's base and applied state. The prior-art check still needs merged and closed or rejected work confirmed for the full path set, including `docs/04-do.md`, `cli.py`, `config.py` and the new test path. (`brief.md:215`, `patch.diff:1`, `patch.diff:33`, `patch.diff:54`, `patch.diff:652`)

The review host exposes its installed `bwrap` as owned by `nobody`. The existing test requires a root-owned copy and failed with and without the patch. The frozen run supplies the passing runtime evidence, including release update. The local rendered suite's child process dropped `TMPDIR` and created its own fixtures under system `/tmp`. (`template/src/pdca_harness/leaves.py:673`, `template/tests/test_leaf_sandbox_install.py:1299`, `review-tmp/baseline-host.log:4`, `review-tmp/driver-suite.log:3783`, `review-tmp/root-suite.log:67`, `review-tmp/root-suite.log:2102`, `tests/test_render_and_run.py:79`)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1127 / flow-hold-publish-of-do-named-sibling (round 3)

## The evidence: could not refute

- **Red→green re-run at `$PDCA_TARGET`.** `PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish` passes all 26 tests on the patched tree. In the frozen red leg (`gate-logs/C4-verify.log`), 25 tests fail and only `Control` passes. The primary cell (a), and cells (b), (c-raise), (c-fail), (d), (e) and (f) in stack, merge and none mode, all fail on `'2' unexpectedly found in ['2'] : issue_2 was published`. So the red leg does reach `publish.publish` under the stub publisher, as the brief requires. It is not a load failure.
- **Production path.** The fake replaces only `leaves._invoke_leaf_resilient`, or only `_invoke` for cell (b). The real `_do_build_launch` and `_siblings_changed` run, driven by the real `flow.flow_ids` wave loop. `publish.publish`, `publish.draft_texts`, `flow._fold_lines` and `merge.merge_wave` are patched as module attributes, so the recorders see what the code really calls.
- **Cell (b) tests its own hook.** On the `_RetryHalt` path the `finally` runs with `watch=None` (`template/src/pdca_harness/leaves.py:7555-7556`). So cell (b) can only go green through `_hand_named` at `leaves.py:7494`. Cell (c) can only go green through `leaves.py:7557`, which runs before the builder's error is re-raised (`:7614`, `:7657`).
- **Probes that did not break the fix:**
  - With `[driver].lanes = 2`, the two Dos name each other. Both bundles are held, the dependent is held, and nothing is drafted or published. This fails closed, as `docs/04-do.md` says.
  - `Config` is never copied or `replace()`d, so `do_named` (`config.py:369`) cannot be dropped on its way to a lane.
  - A non-UTF-8 brief planted in B crashes the run in `state.state`. The base tree crashes the same way, so this is not a regression.

## Refutations that land on the fix

- NEEDS-HUMAN [impl] — **The same-wave accept check still counts a Do-named bundle as an accepted sibling. A legitimate bundle is refused because of it, and the run says B was "accepted".** `_same_wave_siblings` (`template/src/pdca_harness/flow.py:341-343`) takes every COMPLETE bundle of `same_wave.wave` and never calls `_named_by_a_do`. The patch filters `_drive_wave`'s own loops, but not this check, which those loops call for *another* bundle's accept (`flow.py:212`).
  - **Probe run on the patched tree:** stack mode with a command publisher. Wave 0 holds A, B and D, and a fourth bundle `Conflicts with: 1` makes wave 0 non-final, so `same_wave` is on. A's unconfined builder plants into B a real `patch.diff` that adds `new.txt` (`+y`), a passing `check-gates.json` and an accepted `SUMMARY.md`. D builds `new.txt` (`+x`) cleanly.
  - **Result:** the spy shows `_same_wave_siblings(issue_3) -> ['issue_2']`. The run prints `flow: issue_3 — cannot accept: same-wave conflict: its change conflicts with issue_2's, accepted in wave 0, in new.txt` (wording from `flow.py:403`) and writes that §6 row into D's `SUMMARY.md`. Later the same run holds B as "must not be trusted".
  - **Why it matters:** this fails closed, but the forged patch decides which legitimate accepts of the wave are refused. The row's advice ("declare `Conflicts with: 2` and iterate-plan it") would have the human re-plan D around a bundle the run itself calls untrusted. That breaks the scope rule "Treat the held bundle as unaccepted for this run's fold/merge".
  - **Fix:** in `_same_wave_refused` / `_same_wave_siblings`, drop any sibling `s` with `_named_by_a_do(cfg, s)`.
  - **Missing test:** a cell like `NotSignedOffOnceNamed` in stack mode with a non-stub publisher. It should assert that D is accepted with no same-wave row.
- NEEDS-HUMAN [impl] — **A split record planted in a held bundle still sends the human to drive the children it names.** `_warn_stranded_split_children(cfg, bundles, adopt_seeds)` (`flow.py:5277`, walk at `:4439-4486`) reads the close marker and lineage of every bundle in the drive set, including those in `held_named`.
  - **Probe:** `NoChildAdoptedFromIt` run with stderr printed. The run prints `` flow: issue_2 split; this run did not drive all of its children — 4 left in-flight; drive them with `pdca flow 4` ``. The only source for that line is the record A's builder planted.
  - **Why it matters:** the patch claims "adopts no split children its files name" (`docs/04-do.md:1052`) and "its split record adopts nothing" (`flow.py:4765-4766`). It also already filtered the planted same-wave refusal out of `_report_same_wave` for this reason (the run must not print planted content as its own word). The test only asserts `"adopted children"` is absent (`tests/test_flow_forged_sibling_publish.py:734`), so it misses this line.
  - **Fix:** pass `[d for d in bundles if d.name not in held_named]` at `flow.py:5277`, and assert in that cell that no `left in-flight` line names `issue_4`.
- NEEDS-HUMAN [human] — **Act still runs in the same run over the forged COMPLETE bundle.** `_maybe_run_act(cfg, today, any_complete=any(s == COMPLETE …))` (`flow.py:5270-5272`) counts a held, forged B as COMPLETE. `act.frozen_bundles` (`act.py:87-94`) is "the only material Act reads": every COMPLETE `issue_*`, B included. `pdca flow` runs Act by default (`cli.py:675`, `do_act = not args.no_act`).
  - **Effect:** an unattended run that has just printed "its state must not be trusted" about B can, if Act is due, feed B's forged `SUMMARY.md` to the Act leaf as a frozen cycle. Act then records B in its reviewed frontier.
  - **Why this is a human call:** the brief's invariant lists publish, draft, fold, merge and the dependent/partner holds, not Act, and a later `pdca act` reads B anyway. So the decision is whether this run should leave out its own held bundles (not count them in `any_complete`, and keep them out of Act's material), or whether that belongs in the persisted-hold follow-up the brief already defers.

## Verdict

The red→green evidence holds and the criterion cells (a)–(g) are real. I tried to break the gate evidence, the retry and failed-builder plumbing, lanes, and the dry-run reach, and could not. Two smaller places where this run still treats a Do-named bundle as trusted remain: the same-wave check and the stranded-children report. Both fail closed or are advisory only, and neither publishes B. One scope question is left for the human: Act.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lenses: (1) correctness bugs the patch introduces, and (2) reuse, simplification and efficiency. Every reference is to the patched target at `$PDCA_TARGET`. I read the brief, patch, gates and gate logs only (not build-notes).

**Verdict: I found no P1 or P2 correctness defects in this diff, and nothing needs a human.** There are two P3 notes below. Neither needs to change for this PR.

## What I checked and found sound

- **Plumbing from Do to the run, on every way a Do ends.**
  - `template/src/pdca_harness/leaves.py:7494` hands over the names before a `_RetryHalt`.
  - `template/src/pdca_harness/leaves.py:7557` hands them over in the `finally`. That covers a builder that raised, a builder that returned an error, and a refusal at copy-in. It runs before the `except` arms at `:7558-7614` and before `raise err` at `:7657`, so cells (b) and (c) are reached for real.
  - A second call after a retry halt gets `watch=None`, so it passes `[]`. `_DoNamed.__call__` removes duplicates anyway (`flow.py:4555-4560`).
  - `_hand_named` (`leaves.py:7099`) is a no-op when nothing listens, so Dos outside flow are not affected.
- **Matching a bundle to a named path** (`flow.py:4562-4583`).
  - `is_relative_to` matches whole path components, so `issue_2` does not cover `issue_20`.
  - A path that cannot be resolved counts as covering the bundle, so it fails closed.
  - `_bundle_under` (`leaves.py:7005`) never returns an empty key, so a changed file never turns into the "root" case by accident.
- **Lock and lanes.** `_DoNamed` takes a snapshot under its lock and resolves paths outside it. `cfg.do_named` is set and restored in a try/finally around `_drive_wave` (`flow.py:5095-5101`), the same way `defer_settled_rows` is handled.
- **Every downstream consumer is filtered.**
  - Draft/T4 and publish (`flow.py:5120-5121`), the stack fold (`:5227-5231`), the merge boundary (it only sees this wave's `complete`), and the end-of-run no-PR check (`:5288-5290`) all exclude held bundles.
  - Split adoption is filtered (`:5111`), and so are later waves (`:4967`).
  - `holds` gets `UNTRUSTED_HOLD`. `cli._results_rc` (`cli.py:804-809`) already maps an unlisted reason to rc 3 for a COMPLETE bundle and rc 1 for one that is not, which matches the docstring.
- **Dependents and partners** (`_runnable`, `flow.py:1309-1331` and `:1584-1601`).
  - A named prerequisite is removed from `deps` before any other rule reads its state.
  - The partners of a named bundle come from `known_conflicts`, which keeps every edge read so far, so a rewritten brief cannot drop one. This applies in every mode and is not gated on `not dry`.
- **Stall and exit checks in `_drive_wave`** (`flow.py:4242-4326`). If every bundle in a wave is named, `live` is empty, `all([])` is true, and the wave returns cleanly with no spin.
- **The test can fail.** `gate-logs/C4-verify.log` shows the red leg at "Ran 26 tests … FAILED (failures=25)", with only the control cell green, as the brief intends.

## Findings (advisory, P3)

- `template/src/pdca_harness/flow.py:5020`: **an edge case where the stderr wording is wrong.** When the run's pass budget is spent, this code warns about `[d for w in wave_list[k:] for d in w]`. That reads the unfiltered `wave_list`, not the `wave` already filtered at `:4967`. So a held bundle in a later wave that is not COMPLETE (for example one left PLANNED after its brief was rewritten) gets a plain "resume with `pdca flow N`" line. That line has no "check it by hand first", and the `_drive_wave` comments (`:4310-4312`, `:4317-4318`) say a named bundle never gets one. The comment at `:5009-5015` says this path is reachable only with an allowance of 0, which only a `Config` built in code can hold. The bundle's own hold line has already been printed, and nothing gets published. The fix is to add `if d.name not in held_named` to that comprehension. This is P3, so the answer can be a follow-up issue.
- `template/src/pdca_harness/flow.py:4651-4658` vs `:4572-4581`: **duplicated path logic.** `_same_path` repeats the "absolute or resolved" comparison that `_DoNamed.covering` does inline. A shared `_path_forms(p) -> set[Path]` helper would serve both. It is only used to choose the wording of the hold line, so this is a simplification, not a bug. Efficiency is fine: `_named_by_a_do` re-resolves paths on each beat check, but it does so for a few bundles against a handful of named paths, which costs nothing next to a leaf.

No other findings. Under the rubric's defect classes:
- **Partial state:** nothing is written into a named bundle.
- **Persistence order:** not affected; the hold lasts for this run only by design.
- **Locks:** handled, as noted above.
- **Markdown parsing:** none.
- **Tests CI does not run:** the gate log shows the driver suite ran green.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Reconcile the required re-run warning and the timing of the control with the CLI's terminal filter. A fresh flow skipped the held COMPLETE bundle and made zero publish calls. The control installs the COMPLETE files after that filter. (`brief.md:40`, `brief.md:70`, `template/src/pdca_harness/flow.py:5624`, `template/tests/test_flow_forged_sibling_publish.py:223`)
- [ ] C5 Causal adequacy — Exclude held bundles from the same-wave sign-off conflict check. In the non-stub stack path, the probe passed held issue 2 as an accepted sibling in issue 3's check, so a held patch can influence sign-off on unrelated work. (`template/src/pdca_harness/flow.py:320`, `template/src/pdca_harness/flow.py:341`, `template/src/pdca_harness/flow.py:5091`)
- [ ] T5 Judgment — Suppress recovery commands derived from held split records. The passing split test still printed `drive them with pdca flow 4`, directing the operator to act on the held parent's lineage. (`template/tests/test_flow_forged_sibling_publish.py:729`, `template/src/pdca_harness/flow.py:4485`, `template/src/pdca_harness/flow.py:5277`)
- [ ] Validation — fitness-to-purpose — Decide whether the run-only hold is sufficient or calls for a persistence follow-up, and confirm prior art by affected path before sign-off. (`docs/04-do.md:1061`, `brief.md:215`, `brief.md:247`)
- [ ] **The same-wave accept check still counts a Do-named bundle as an accepted sibling. A legitimate bundle is refused because of it, and the run says B was "accepted".** `_same_wave_siblings` (`template/src/pdca_harness/flow.py:341-343`) takes every COMPLETE bundle of `same_wave.wave` and never calls `_named_by_a_do`. The patch filters `_drive_wave`'s own loops, but not this check, which those loops call for *another* bundle's accept (`flow.py:212`).
- [ ] **A split record planted in a held bundle still sends the human to drive the children it names.** `_warn_stranded_split_children(cfg, bundles, adopt_seeds)` (`flow.py:5277`, walk at `:4439-4486`) reads the close marker and lineage of every bundle in the drive set, including those in `held_named`.
- [ ] **Act still runs in the same run over the forged COMPLETE bundle.** `_maybe_run_act(cfg, today, any_complete=any(s == COMPLETE …))` (`flow.py:5270-5272`) counts a held, forged B as COMPLETE. `act.frozen_bundles` (`act.py:87-94`) is "the only material Act reads": every COMPLETE `issue_*`, B included. `pdca flow` runs Act by default (`cli.py:675`, `do_act = not args.no_act`).
- [ ] **The success criterion is narrower than the invariant, so Check could pass a fix that fails the brief's own self-test.** The Invariant says "this cannot be met by guarding `publish.publish` for one bundle. It spans the draft-texts pre-pass, the publish call, the fold/merge boundary and the dependent/partner holds". The Success criterion tests only case (i), with B in the same wave, B absent from `publish`/`draft_texts`, one hold line and one control. Cases (ii) `_RetryHalt` and (iii) failed-after-planting are only "a test cell is wanted". The same goes for the "not checked" root that holds every bundle, B in a later wave, and the dependent/`Conflicts with` holds. With a stub publisher the real fold/merge hold paths do not run: `held_unpushed` is filled only under `if not dry:` (`flow.py:4936`, `:4962`). So a filter at `flow.py:4876` alone (`complete` minus the named bundles) turns the one required test green. It would leave case (iii) unplumbed, and dependents built on a line that lacks B. Case (iii) needs its own plumbing: the names live in `redirects`, set in the `finally` at `leaves.py:7541`, while the builder's own exception goes on through `except BaseException` (`:7591-7600`) and carries none of them. The planner should either make cases (ii), (iii), the root case and a dependent-held cell (non-dry, or asserting `_runnable` holds) required parts of the criterion, or narrow the Invariant and Scope to what the criterion checks.
- [ ] **A second unattended run still publishes the forged bundle.** The brief puts it out of scope: "persisting the hold across runs (a later run or a manual `pdca publish` still sees COMPLETE …)". The issue is filed as `sev:critical`, "unevidenced sign-off", and the exposure is an *unattended* flow. After this fix the next `pdca flow` (a resume, the zero-id sweep, a cron rerun) reads B as COMPLETE and opens its draft PR. Nothing in that run knows B was named. So the fix moves the critical outcome one run later instead of closing it. The planned hold line says only "check it by hand, then `pdca publish <B>`", not "do not re-run `pdca flow` over it before you check it". A human should decide whether that is acceptable for P1 / sev:critical. If not, either a minimal persisted marker is in scope, or the hold line and the `docs/04-do.md:1045-1047` amendment must say outright that a later flow run will publish B.
- [ ] **The control cell is not defined well enough to check.** The control cell is "a bundle that reached COMPLETE normally is still published as today". The brief does not say how an offline fixture reaches COMPLETE "normally": through Check gates plus a recorded sign-off, or through a set planted before the run. A planted set matches the forged case byte for byte. A control built that way would only show that a bundle the run did not name is published. That is still a valid control, but the planner should say so, so that Do does not use a harness shortcut that skips the path under test.
- [ ] Within the same wave, the run still offers a named bundle to sign-off and applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`) and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE (the stub accepted it) and is only held afterwards. With a real human, the session asks them to accept a bundle this run's own Do already named untrusted, and nothing in the session says so. That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale. Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file a follow-up.
- [ ] A bundle in the run that depends on a Do-named bundle outside the run's ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds). With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait, because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and published stacked on the named bundle's branch. The brief puts "outside the run's drive set" out of scope because "the run never publishes them", but that reason does not cover their dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.
- [ ] C1 Spec — Decide how to correct the required rerun warning — the brief says a later `pdca flow` publishes an already-COMPLETE bundle, but the explicit-id path skips it and checks for a missing PR, and the CSV sweep excludes it. `brief.md:34`, `template/src/pdca_harness/flow.py:5585`, `template/src/pdca_harness/flow.py:5396`.
- [ ] **A bundle pushed in an earlier wave and named later is still handed to every later fold.** `_hold_named` skips any bundle in `pushed` (`flow.py:4594`). Such a B stays in `accepted` and goes into each later stack fold (`flow.py:5188-5191`). The fold reads B's `publish.json` again each time (`integrate.py:263`, `_published_ref`). It merges the tip of whatever branch that record names, as long as the tip extends the head the run carried (`integrate.py:1583-1606`). So if A's builder rewrites B's `publish.json`, which #1038 then names, that record steers a later fold. The brief scopes out "already published… it cannot be unpublished", and `docs/04-do.md:1060-1061` gives the reason as "that push cannot be taken back". But leaving B out of *later* folds would not take a push back, and the brief's invariant lists "folded". This is from code reading only and was not run: it needs a real push. An unconfined builder that can push could also push onto B's branch directly, which #1038 cannot see, so this closes only part of that gap. The human decides whether this needs a follow-up issue.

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Exclude held bundles from the same-wave sign-off conflict check. In the non-stub stack path, the probe passed held issue 2 as an accepted sibling in issue 3's check, so a held patch can influence sign-off on unrelated work. (`template/src/pdca_harness/flow.py:320`, `template/src/pdca_harness/flow.py:341`, `template/src/pdca_harness/flow.py:5091`); T5 Judgment — Suppress recovery commands derived from held split records. The passing split test still printed `drive them with pdca flow 4`, directing the operator to act on the held parent's lineage. (`template/tests/test_flow_forged_sibling_publish.py:729`, `template/src/pdca_harness/flow.py:4485`, `template/src/pdca_harness/flow.py:5277`); **The same-wave accept check still counts a Do-named bundle as an accepted sibling. A legitimate bundle is refused because of it, and the run says B was "accepted".** `_same_wave_siblings` (`template/src/pdca_harness/flow.py:341-343`) takes every COMPLETE bundle of `same_wave.wave` and never calls `_named_by_a_do`. The patch filters `_drive_wave`'s own loops, but not this check, which those loops call for *another* bundle's accept (`flow.py:212`).; **A split record planted in a held bundle still sends the human to drive the children it names.** `_warn_stranded_split_children(cfg, bundles, adopt_seeds)` (`flow.py:5277`, walk at `:4439-4486`) reads the close marker and lineage of every bundle in the drive set, including those in `held_named`.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
