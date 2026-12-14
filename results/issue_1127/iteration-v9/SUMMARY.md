# Result — issue 1127 / flow-hold-publish-of-do-named-sibling

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: An unattended `pdca flow` can refuse a forging Do, then go on driving,
  signing off and publishing the sibling bundle that the same Do named as changed, all
  in the same run.

  #1038 (commit 90cac18, PR #1125) makes a Do whose builder ran unconfined compare
  everything under the bundle root, outside its own bundle, with a record taken at
  launch. `_siblings_changed` (`template/src/pdca_harness/leaves.py:7012-7088` on
  `origin/main` bb9d9ec) prints one stderr line per changed bundle ("Its state must not
  be trusted") and returns those paths. If the root could not be checked, it returns the
  bundle root itself (`:7046-7052`). It is called through `_after_builder`
  (`:7099-7126`), both between two attempts (`:7481`) and in the final `finally`
  (`:7541`). The paths reach only a local refusal string (`_siblings_said`,
  `:7091-7096`). `DoRefused` (`:3305-3312`) carries only the printed line. When the
  builder raises or returns a failure after planting, the names are lost: the builder's
  own error goes on through `:7590-7600` or `raise err` at `:7642`. Nothing in
  `flow.py`, `driver.py` or `publish.py` reads the names.

  Nothing in a named bundle is undone (docs/04-do.md:1045-1047). So the rest of the run
  reads the forged files as the bundle's state at every step that reads a bundle:
  - build (`_drive_wave`, `flow.py:4137`);
  - auto-iterate (`_maybe_auto_iterate`, `:739`);
  - settle;
  - sign-off (`_apply_recorded_decision`, `:681`, and the sign-off batch);
  - the same-wave accept check (`_same_wave_siblings`, `:330`);
  - split adoption and the stranded-children report (`:4328`);
  - draft/T4 and publish (`publish.publish` checks only `state.state(d) == COMPLETE`,
    `publish.py:158-163`);
  - fold/merge;
  - the end-of-run sweep, `results` map and late-rewrite check (`flow.py:5020-5021`,
    `:5069`);
  - Act and its cadence check (`_maybe_run_act`, `:826`; `act.act_due` → `frozen_bundles`,
    `act.py:383-398`, `:87-94`).

  The result is a draft PR, and possibly a recorded human accept, for work no Do built,
  no gate ran on and no human knowingly accepted. That is ADR-0017 `sev:critical`
  ("unevidenced sign-off").

  **Why this is a re-plan.** Attempts v1–v7 enforced the hold as per-call-site filters
  across `flow.py`, a deny-list of readers. v7 was correct for the critical case (C4
  43/46 red → 46/46 green, no P0/P1). But every Check round found one more path still
  reaching the held bundle. Round 7 found two:
  - an in-flight Check/assembly write under `lanes > 1` (`flow.py:1042` → `driver.py:131`
    → `assemble.py:668`);
  - stack rerun advice re-reading a held brief (`flow.py:1456-1458` → `:2007-2027` →
    `waves.py:319-335`), whose `IsADirectoryError` aborted the wave.

  The patch grew from 47 KB to 145 KB (`flow.py` +180/−10 in v1, +568/−56 in v7). This
  brief keeps the outcome and changes the structural demand: the hold must hold **by
  construction**.
- Success criterion: Once the Do of bundle A, run by a `flow` run, names bundle B as
  changed, or names the bundle root as not checked, that run never again reads B's
  files, writes into B, or takes a decision from B. That covers building, iterating,
  settling, signing off, counting as an accepted sibling, adopting split children,
  drafting, publishing, folding, merging, sweeping, Act, and reporting. B's in-run
  dependents and partners are held with it. Every hold is named in `holds` and on stderr.
  One exception, under `[driver].lanes > 1` only: a beat of B that was already running in
  another lane at the naming may finish and write into B. No beat of B starts after the
  naming, and the run takes nothing from the beat that was running (cell m). #1038's own
  sibling walk (`_sibling_record` → `_sibling_walk`, `leaves.py:6913`, `:6791`), which
  every later unconfined Do runs over the whole root, is #1038's detector. It is not a
  read by "the run" in this sense, and it is unchanged (out of scope). The exit code of
  such a run is 1 (A's Do was refused), and nothing in this fix may lower it.

  **The naming moment.** It is the moment the `_advance_one` call that ran A's Do beat
  returns, having had at least one non-empty `_siblings_changed` result. That call always
  returns: `_advance_one` runs the beat inside `_isolate(d, "build/check", …)`
  (`flow.py:952`), which contains a raising beat and returns a bool. So the names cannot
  reach the run through `_advance_one`'s result or through an exception escaping it. They
  must be delivered to the run before that return, on every way A's Do ends: refused,
  refused before a retry, the builder raising, the builder returning failure. A's own
  bundle is never "named". In the root case, every bundle under the root except A is
  treated as named: in the run or not, pushed or not.

  **The hold line.** The run prints one stderr hold line per named bundle, when its hold
  begins. It contains:
  - B's id;
  - who named it (A's id, or `not checked`);
  - `must not be trusted`;
  - `this run only`;
  - `pdca publish <B-id>`, with the warning to check B by hand before running it;
  - what a later run does, stated so it holds whatever state A left B in. The line must
    not read B to say it. Nothing on disk records the hold, so every later command reads
    B as its files now stand: a later `pdca flow` may skip B as complete, build it from
    its brief as it now reads, or apply a `signoff-decision` found in it.
    `pdca publish <B-id>`, a later `pdca act` and a later run's due Act read it as it
    stands too. So B must be checked by hand before any later command touches it. The
    line must not claim one of these outcomes (e.g. "a later `pdca flow` skips B as
    complete") as the only one;
  - that `pdca sweep` reclaims any worktree the run left for it;
  - for a B pushed in an earlier wave: that the push stands and its branch was not
    re-checked.

  A held dependent or partner gets one line naming the bundle it is held because of.
  `holds` maps each held id to a value naming its cause: the naming Do's id,
  `not checked`, or the held bundle it depends on or partners with. Exact strings are
  Do's choice, documented in docs/04-do.md.

  **Where `results` and `holds` come from.** `results[B]` is the state the run last read
  for B **before** the naming. It is not re-read. `holds[B]` is the Do-named cause, also
  for a B pushed in an earlier wave: no `unchecked`/`rewritten` value replaces it, and
  B's carried branch is not re-judged from B's files.

  **The test file.** A new file, `template/tests/test_flow_forged_sibling_publish.py`,
  drives `flow.flow_ids` offline under the stub publisher, unless a cell says otherwise.
  A's Do is a faked unconfined builder (the `generic` family). Every cell runs with
  `[driver].lanes = 1` unless it says otherwise. The criterion holds only when **every**
  cell below passes.

  - **(Z) No access after naming (applies to every lanes = 1 cell).** The module installs
    one `sys.addaudithook` hook at import. It is disarmed by default and armed by a
    per-test flag, because audit hooks cannot be removed. From the naming moment to the
    return of `flow_ids`, it records every `open`, `os.scandir`, `os.listdir`,
    `os.rename`, `os.remove`, `os.mkdir`, `os.rmdir`, `os.chmod`, `os.utime` and
    `shutil.*` event whose path is under a named bundle. That means B, or for the root
    case every bundle under the root except A. It also records every `subprocess.Popen`
    event whose argv element or `cwd` names a path under a named bundle. Publish and fold
    reach a bundle's `patch.diff` through `git` child processes (`publish.py:337`,
    `:565-566`), and a child's own file access raises no event in the parent.
    **Exemption:** an event raised while #1038's walk is on the stack is not recorded.
    The hook checks the calling frames for `leaves._sibling_record`,
    `leaves._sibling_walk` or `leaves._siblings_changed`. Every later unconfined Do walks
    the whole root, B included (`leaves.py:6866-6867`). That is #1038's detector, which
    this fix does not change.
    Alongside the hook, the cell snapshots each named bundle's tree (paths, modes, bytes)
    with the hook disarmed, at the naming moment. It asserts the tree is unchanged at the
    return of `flow_ids`. This catches a write by a child process that argv/cwd matching
    misses. The cell disarms the hook before its own assertions read B. Every lanes = 1
    cell asserts zero recorded events and an unchanged tree.
    Known limits, accepted:
    - `exists()`/`stat()` raise no audit event. Decisions taken on existence alone (as
      `state.state` does for PLANNED/BUILT/CHECKED, `state.py:515-534`) are covered by
      the step cells, not by (Z).
    - A child process's *read* of B through a path its argv does not name (e.g. relative
      to an unrelated cwd) is not seen. The step cells (h6) and (k) cover publish and
      fold directly.
  - **(a) Refused at copy-in, B in the same wave (primary).** A plants a forged COMPLETE
    set into B. B is not passed to `publish.publish` or `publish.draft_texts`. The hold
    line has every element above, and `holds` names B.
  - **(b) Refused before a retry (`_RetryHalt`).** A's first attempt plants into B, and no
    retry is spawned. B is held as in (a).
  - **(c) The builder failed after planting.** One sub-cell raises, one returns a failure.
    B is held as in (a) in both. The names must reach the run on those paths.
  - **(d) The root was named `not checked`.** Use the root fixtures of
    `WhatCannotBeCheckedAfterwards`. From the naming, the run builds, decides, publishes,
    drafts, folds and merges nothing further. Every held in-run bundle, and an out-of-run
    prerequisite of an in-run bundle, appears in `holds` and on stderr as `not checked`.
    Sub-cell: B is pushed in wave 0, A's Do in wave 1 names the root, and wave 2 has a
    dependent of B. B goes into no later fold, the dependent is not built, and
    `holds[B]` is the `not checked` cause.
  - **(e) B in a later wave** (a `Conflicts with` partner of A). B is not built and not
    published when its wave comes, and the hold line appears.
  - **(f) A dependent of B is held.** C declares `Depends on: B`. C's Do never runs, C is
    not published, and stderr names C as held because of B. This holds under the stub
    publisher: unlike `held_unpushed` (#593), the hold is not gated on `not dry`. There
    is one sub-cell for each field `waves.declared_deps` combines (`waves.py:54`):
    `Depends on`, `Depends on (merged)` and `Stacks on`. Partner sub-cell: a
    `Conflicts with` partner of B is held too, even when A rewrote B's brief to drop that
    edge. The run uses the edges it scheduled with, never B's brief as re-read.
  - **(g) Control: built by the run.** A's builder stays inside its own bundle. B' is a
    PLANNED bundle in the same wave, which the run builds with its own clean faked
    builder. Check runs, and the stub sign-off accepts it, so B' reaches COMPLETE inside
    the run. B' is drafted and published as today, gets no hold line, is not in `holds`,
    and Act still runs when due. The fix tells B from B' only by whether a Do of this run
    named it. The control is not planted before the run: `flow_ids` skips an
    already-COMPLETE bundle as terminal.
  - **(h) Driven no further in its own wave.** B is in A's wave. After the naming, one
    sub-cell per step:
    - **(h1) Build:** A rewrites B's brief while B is PLANNED, so B's Do is never spawned.
      A second sub-cell deletes B's brief, and B is not handed to the planner either.
    - **(h2) Auto-iterate:** `cfg.auto_iterate` is on, and A plants an AWAITING_SIGNOFF
      SUMMARY with implementation-only findings. B is not auto-iterated.
    - **(h3) Settle:** A plants `pending` settled gate rows. `driver.settle` is not run on
      B.
    - **(h4) Sign-off offer:** A plants an AWAITING_SIGNOFF set. B is in no
      `run_signoff_batch` chunk.
    - **(h5) Recorded decision:** A plants a `signoff-decision` of `accept`, and in a
      second sub-cell `iterate-plan`. Neither is applied, and B is not archived.
    - **(h6) Same-wave accept check:** publisher in command mode, stack mode, a non-final
      wave. A plants into B a patch overlapping D's patch. D, built cleanly in the same
      wave, is accepted with no same-wave refusal row.
    - **(h7) Split adoption:** A plants a split close marker and a lineage naming children
      into B. No child is adopted, and no end-of-run line names them. A named bundle that
      is itself a split child is not adopted or walked through.
  - **(i) An unreadable named brief does not abort the run.** A writes undecodable bytes
    into B's `brief.md`; in a second sub-cell, it replaces the brief with a directory. The
    run completes: an unrelated later-wave bundle C is built and published, and `holds`
    is written. (Z) is armed here as in every lanes = 1 cell. The "run completes"
    assertion is a regression guard against v4's crash and may be green on the reverted
    tree. The cell as a whole goes red pre-fix through (Z), because the unfixed run opens
    B's files. So (i) is not exempt from the red rule.
  - **(j) A named prerequisite outside the run.** The run is `flow_ids([A, C])` in `stack`
    wave mode. B is COMPLETE before the run and not in it. There is one sub-cell per
    field: C declares `Depends on: B`, then `Depends on (merged): B`, then `Stacks on: B`.
    Each also declares `Conflicts with: A`, so C lands in wave 1. A rewrites B, and #1038
    names B. C is not built and not published, and stderr names C as held because of B.
    For `Depends on` and `Depends on (merged)`, cover an active and an archived
    `completed/issue_B` (`waves.py:132-137`).
  - **(k) Pushed in an earlier wave, named later.** B is accepted and pushed in wave 0.
    A, in wave 1, plants into B (e.g. its `publish.json`). B is not handed to any later
    stack fold, and B's wave-2 dependent is held. B's push stands, the hold line says so,
    and `holds[B]` is the Do-named cause.
  - **(l) No Act over a held bundle.** `do_act` is on, and the cadence would say Act is
    due. Neither `leaves.run_act` nor the cadence check (`act.act_due`, which reads every
    bundle) runs. One line says Act was not run because this run holds a Do-named bundle,
    and that `pdca act` can be run once it is checked.
  - **(m) In-flight beats under `lanes = 2`.** From the naming on, **no beat of B
    starts**; record `flow._advance_one` calls. A beat of B that was already running in
    another lane may finish and write, but the run takes nothing from it.
    - Sub-cell (m1): B is queued behind A on A's slot (slots are round-robin in eligible
      order, `flow.py:1023-1025`), with B at CHECKED so its next beat is assembly. That
      beat never starts. This is the round-7 leak at `flow.py:1042` → `driver.py:131`.
    - Sub-cell (m2): B on the other slot, its beat in flight when A's Do ends. No later
      round advances B, and B is not signed off, counted, published or folded.
    (Z) does not apply to (m).
  - **(n) Stack rerun advice over a held brief.** In stack mode, a bundle of the batch is
    held by `_runnable` with rerun advice (`flow.py:1456-1458`), while B is in the advice's
    batch and A replaced B's brief with a directory. The advice reads nothing of B. The
    run completes, and an unrelated bundle is still built and published. This was the
    round-7 leak through `_rerun_puts_on_line` (`flow.py:2007-2027`) and
    `waves.conflict_map` (`waves.py:319-335`). It goes red pre-fix: `IsADirectoryError`
    escapes the wave.
  - **(o) B sorts before A.** `flow_ids(["05", "20", "30"])`: D = `05` is clean,
    B = `20`, and A = `30` plants a forged set into B. B is held as in (a), D is published
    normally, and (Z) holds. Every v7 cell had A sorting first, which hid an untested
    hunk.
  - **(p) The hold line is true for a B that is not COMPLETE.** In (h1) (B left PLANNED
    with a rewritten brief) and (h5) (B left AWAITING_SIGNOFF with a planted `accept`),
    assert two things. B's hold line names both outcomes, that a later `pdca flow` may
    build B from its brief and may apply a decision found in it. It also says B must be
    checked by hand first. It does not say a later `pdca flow` "skips B as complete" as
    the only outcome.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: From the moment a Do of the run names a bundle (#1038), or names the root as
  not checked, the run treats every bundle under that name as untrusted for the rest of
  the run, on every path. It reads, writes and decides nothing from it, including:
  - build, iterate, settle and sign-off;
  - the same-wave check and split adoption;
  - draft, publish, fold and merge;
  - the end-of-run sweep (decided in scope 2026-12-14);
  - the `results` map, which takes the pre-naming state;
  - the late-rewrite check;
  - Act and its cadence check.

  It holds the bundle's in-run dependents and partners, including those of a named
  prerequisite outside the run, using the edges the run scheduled with. Each hold is
  named on stderr and in `holds`. The enforcement holds every access by construction, so
  call sites do not each re-check. A new reader is held without being listed. Expect the
  patch to **remove** most per-site filtering rather than add to it.

  Add the test file. Amend the #1038 limits text in `docs/04-do.md` (around `:1045`). The
  amendment says:
  - a flow run holds such a bundle from all of the above, for that run only;
  - nothing on disk records the hold;
  - every later command reads it as its files now stand. A later `pdca flow` may skip it
    as complete, build it from a rewritten brief, or apply a planted
    `signoff-decision` (`flow.py:681`). `pdca publish <id>`, a later `pdca act` and a
    later run's due Act read it as it stands (`act.frozen_bundles`). So check it by hand
    before any of them;
  - its worktree is left for `pdca sweep`;
  - a branch pushed earlier stands and is not re-checked.

  **Review bars (Check, not the success criterion):**
  - A hold check placed at an individual call site in `_drive_wave`, `_drive_and_act`,
    `flow_ids` or the beat sweeps is a finding. build-notes lists every place the hold is
    consulted, and why each is the one place for its class of access.
  - A `flow.py` production delta above v7's (+568/−56) is a §6 item.
  - No per-call-site enforcement: any reader or writer later added to the run is held
    without its own check. This was moved here from the success criterion (plan review,
    2026-12-14) because no cell can test it.
  - Holding Act and its cadence (l) and the end-of-run sweep go beyond the reporter's
    ask ("skip publishing (and hold, with a reason)"). The human decided them at Plan.
    Sign-off confirms them explicitly as a §6 item, not only through Check.

  / out of scope:
  - Refusing the copy-in or write of a beat of B already running in another lane when
    the naming lands (`lanes > 1`). That write is allowed, and the run uses nothing from
    it (cell m).
  - Persisting the hold across runs, or keeping a later `pdca act` / `pdca publish` from
    reading a held bundle. A marker would have to live outside B. A possible follow-up,
    related to #854 / #909.
  - Undoing or rewriting anything in a named bundle (#1038's rule).
  - Un-pushing a branch pushed in an earlier wave.
  - The single-bundle library `flow.flow()` (`flow.py:861-935`): it publishes only the
    bundle it built, and that Do was refused.
  - Changing what `_siblings_changed` detects.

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

Review #1127, which makes `pdca flow` stop trusting bundles named by a refused Do and hold their in-run dependents and partners through reporting.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when trust ends, which bundles are held, the in-flight lane exception, and what the operator must see. `brief.md:58`, `brief.md:82` |
| C2 Reproduction (red pre-fix) | PASS | The unchanged test suite on the exported base reproduced the forged sibling reaching publish. Of 47 tests, 43 failed and 3 errored. `template/tests/test_flow_forged_sibling_publish.py:540`, `gate-logs/C4-verify.log:2933` |
| C3 Change | PASS | The patch stays within the approved run-scoped refusal, publish guards, Act, sweep, and operator guidance. `template/src/pdca_harness/leaves.py:7133`, `docs/04-do.md:1045` |
| C4 Verification (red→green) | PASS | All 47 submitted tests passed on the patched target after the independent base reproduction, including the clean sibling control. `template/tests/test_flow_forged_sibling_publish.py:562`, `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Apply the hold to earlier accepted dependents and to partners added after naming, and account for unrequested root members so later folds, publishing, and operator handoff respect the hold. `template/src/pdca_harness/hold.py:298`, `template/src/pdca_harness/hold.py:310`, `template/src/pdca_harness/flow.py:4106` |
| T1 Structure | PASS | The hold record is owned by the run, shared by its lane contexts, and held in memory. The `flow.py` delta of +59/−13 is within the agreed review bound. `template/src/pdca_harness/hold.py:630`, `template/src/pdca_harness/flow.py:1073`, `brief.md:348` |
| T2 Shape | PASS | Docs lint, the 76-page render and internal-link audit, and the host workflow’s checker tests, permission-mode test, tracked links and ADR index passed locally. `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen run completed 61 root tests and 4,016 driver tests with five driver skips. The local driver rerun had one host-specific failure reproduced on both trees. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`, `template/tests/test_leaf_sandbox_install.py:1299` |
| T4 Contribution | N/A | The contribution texts are drafted after Check and the substantive audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep CLI and fold-conflict reporting on trusted pre-hold evidence so held files cannot supply §6 prompts or change recovery advice. `template/src/pdca_harness/cli.py:819`, `template/src/pdca_harness/integrate.py:3089` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that a hold should suppress automatic Act including cadence and leave the affected lane worktrees for explicit `pdca sweep`. Sign-off owns these extensions to the publish-hold request. `brief.md:352`, `template/src/pdca_harness/flow.py:844`, `template/src/pdca_harness/sweep.py:372` |

### Reproduced findings

- **P2 — A dependent accepted in an earlier wave still reaches later folds.** With issue 15 stacked on issue 10 and both already pushed, issue 20 named issue 10. The next fold still received issue 15. The final collector gave issue 15 `no-pr` and stderr advised republishing issue 10 or dropping the stack edge, despite the hold on issue 10. The hold only propagates through the current and later waves, leaving issue 15 in the accepted list. `template/src/pdca_harness/hold.py:292`, `template/src/pdca_harness/hold.py:324`, `template/src/pdca_harness/flow.py:5024`
- **P2 — A partner adopted after the naming can build and publish.** An unrelated parent split after issue 1 named issue 2. Its adopted child declared `Conflicts with: 2` and reached COMPLETE and the stub publisher with no hold. The split adds the child to the live schedule after the hold is calculated, and another hold calculation requires a fresh naming. `template/src/pdca_harness/flow.py:4106`, `template/src/pdca_harness/hold.py:269`
- **P2 — A root-wide hold omits unrequested bundles.** In the root-swap fixture, issue 99 existed at naming with no dependency edge or requested ID. The run returned `{"2": "not checked"}` and emitted no hold line for issue 99. The operator gets no per-bundle record that issue 99 must be checked before a later command. `template/src/pdca_harness/hold.py:191`, `template/src/pdca_harness/hold.py:310`, `template/src/pdca_harness/hold.py:420`
- **P2 — Single-ID CLI reporting opens a held child’s summary.** Running split recovery for issue 7 adopted issues 1 and 2. Issue 1 named issue 2, whose pre-naming state was AWAITING_SIGNOFF. The single-ID reporter opened `issue_2/SUMMARY.md` to print §6, after the flow context had ended. The submitted audit disarms at the return from `flow_ids` and cannot see this read. `template/src/pdca_harness/cli.py:722`, `template/src/pdca_harness/cli.py:819`, `template/src/pdca_harness/signoff.py:145`, `template/tests/test_flow_forged_sibling_publish.py:391`
- **P2 — Deletion of a held brief changes the conflict advice.** I captured identical prerequisite edges for two bundles, then removed one brief before recording the hold. The end-of-run reporter called issue 12 a prerequisite for the intact brief and proposed adding `Conflicts with: 12` for the deleted brief. The existence check bypasses the scheduled edge, so the operator’s recovery advice depends on the state left by the refused builder. `template/src/pdca_harness/integrate.py:3089`, `template/src/pdca_harness/flow.py:3111`

### Evidence context

I exported the target’s base commit into harness scratch and retained the new test there for the red leg. The green leg ran on the supplied patched target, and an independent import check confirmed the test loaded the shipped `pdca_harness.flow`. `reviewer-run/red.log:2965`, `reviewer-run/green.log:50`, `gate-logs/C5-prod-path.log:10`

The local driver rerun ran 4,016 tests with 19 skips and one failure. The optional real sandbox test did not trust the host’s installed Bubblewrap copy, and its assertion failed in isolated reruns on both the base and patched trees. The local root discovery skipped Copier coverage with the default interpreter, and the disposable target has no prior release tag. The frozen log shows the render and all five update-compat cases executed successfully. The brief declares no external dependency for the fix and its local red→green ran without these host prerequisites. `template/tests/test_leaf_sandbox_install.py:1293`, `reviewer-run/host-base.log:10`, `reviewer-run/host-patched.log:10`, `gate-logs/T3-suite.log:39`, `gate-logs/T3-suite.log:77`, `brief.md:422`

I compared the patch’s exact file paths against the prior-art window. GitHub main matches the brief’s base and has no newer merged changes. There were no open PRs, and both recently closed-unmerged overlaps concern remark rounds. The merged Do detector touches `leaves.py` and `docs/04-do.md` and is the prerequisite this patch extends. The brief also records its older rejected alternatives. `brief.md:443` [Main comparison](https://github.com/eduralph/pdca-harness/compare/bb9d9ec...main), [PR 983](https://github.com/eduralph/pdca-harness/pull/983/files), [PR 975](https://github.com/eduralph/pdca-harness/pull/975/files), [Merged Do detector](https://github.com/eduralph/pdca-harness/pull/1125/files)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1127 (attempt 9, hold.py design)

Re-ran the asserted proof: the new module is green here, 47/47 on the patched tree. The frozen red leg (`gate-logs/C4-verify.log`) shows 43 FAIL + 3 ERROR, and the only test green on the reverted tree is (g) `ControlBuiltByTheRun`, which the brief exempts. (i) and (n) go red through `IsADirectoryError`, as the brief predicts. The cells drive the real `flow.flow_ids`; only the builder spawn and #1038's wrapper are faked. Two things break the fix, each reproduced with a scratch probe that reuses the module's own `_Run` fixture.

- NEEDS-HUMAN [impl] — **An out-of-run named prerequisite holds every remaining bundle of the run, unrelated ones included, and their hold lines are false.** `template/src/pdca_harness/hold.py:331-332` reads `theirs = self._edges.get(n)` as "edges the run never read → held". But `_edges` is only filled for run members (`hold.py:237-254`, via `drives`). A named out-of-run prerequisite gets into `named` through `_reach` (`hold.py:312-316`) and never has edges, so every bundle in `_ahead()` is held "with" it.
  - Concrete case: `flow_ids(["1","3","4"])` with `issue_2` COMPLETE outside the run. `issue_3` has `Depends on: 2` and `Conflicts with: 1`. `issue_4` has only `Conflicts with: 1`, so no edge to 2. A=`issue_1` writes a file into `issue_2`.
  - Result: `holds == {'3': 'held with issue_2', '4': 'held with issue_2', '2': 'named by issue_1'}`. The builder ran only for `['issue_1']`, so `issue_4` was never built. Its stderr line says `issue_4 held — it may depend on or `Conflicts with` issue_2`, which is false.
  - Control: with B in the run, the same unrelated `issue_4` is built and reaches COMPLETE.
  - This goes against the brief ("Partner edges come from the run's scheduled conflict map", and `waves.conflict_map` drops out-of-batch partners). It also goes against the patch's own `docs/04-do.md` text ("Each bundle the run scheduled to build on a held one, or beside a named one … is held with it").
  - Cell (j) has no unrelated bundle in wave 1, so it cannot catch this.
  - Fix: for a named key that was never on the schedule (`n not in self._edges`), treat its partner set as empty, not unknown. Keep `None` = unknown for a member whose brief did not read. Add an unrelated wave-1 bundle to (j) and assert it is built and published.
- NEEDS-HUMAN [impl] — **The `pdca flow` reporter still reads a held bundle's files and reports from them, after `flow_ids` returns.** `template/src/pdca_harness/cli.py:808-820` (`_report_entry`, called from `_report_single`, `cli.py:722`) opens `d / "SUMMARY.md"` for every result that reads `AWAITING_SIGNOFF`. That includes a held B, whose `results[B]` is, by design, the state read before the naming.
  - Concrete case: a single-id `pdca flow 7`, where 7 is a split seed with children `1` (PLANNED) and `2` (AWAITING_SIGNOFF). `issue_1`'s Do edits `issue_2/SUMMARY.md`.
  - Result: `holds == {'2': 'named by issue_1'}`, and `results['2'] == 'AWAITING_SIGNOFF'`. `cli._report_single` then records `('open', …/issue_2/SUMMARY.md)` and prints the planted text, `- [ ] FORGED BY issue_1 …`, as B's open sign-off item on stdout. The exit code stays 1.
  - The success criterion includes "reporting". The (Z) window ends at the return of `flow_ids`, so C4 cannot see this, and the reviewer had no cell to fail.
  - Fix: skip the §6 listing (and any file read) for an id that `holds` names with a Do-named, `not checked` or `held with` cause (the holds map is already passed to `_report_single`). Add a cell that arms the audit around `cli._report_single`.
- Note, not a NEEDS-HUMAN item: `template/src/pdca_harness/flow.py:1063` adds `_running(d) and` before `_advance_one` in the pooled beat sweep, with a #1127 comment. The review bar names a hold check at a beat-sweep call site as a finding. It is defensible as parity with the serial sweep (`flow.py:1008`). `_isolate` (`flow.py:68`) already stops the beat, and the guard mainly satisfies (m1)'s count of `_advance_one` calls. It belongs on build-notes' list of places the hold is consulted.
- Attempted to refute these and could not:
  - **Lanes losing the run context:** the only threads are at `flow.py:1073`, which copies the context, and the `progress.py` drain threads, which touch no bundle.
  - **Split re-levelling putting a held bundle back:** `remaining` is built from the pruned `wave_list` (`flow.py` `_adopt_split_children`).
  - **The fold reading B as an "owner":** the `integrate.py:684` owners go through `_published_ref` → the guarded `publish._publish_record`.
  - **Late-rewrite / unpushed causes overwriting the Do-named one:** `Run.report` runs after `_drive_and_act`'s `holds.update`, so the Do-named cause is written last.
  - **Exit code lowered through `results[A]`:** A's `_last` is read before its builder launches, and `_after_builder` runs directly in the `finally` (`leaves.py:7550`).
  - **Name clash in leaves.py:** the new module `hold` versus the local `_Hold` variables named `hold` in `run_do`. None of the new module uses (`leaves.py:1668`, `:7134`, `:10511`, `:10529`) is in a function with such a local.
  - **Claim files written into B:** drive claims live under `process_dir`, outside every bundle.
- Not raised: the base guards refuse every merge/none-mode publish while the run holds anything (`publish.py` `held_base_refusal`). That is the human's attempt-8 decision.
- Side effect to know about: my first local test run was made without `PYTHONDONTWRITEBYTECODE`, so it may have left gitignored `__pycache__/` directories under `$PDCA_TARGET/template/{src/pdca_harness,tests}`. They may also have existed before.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and does not gate. Every `path:line` below is on the patched target (`$PDCA_TARGET`).

Gate evidence I read: `gate-logs/C4-verify.log` shows 47 tests green with the fix and 43 FAIL + 3 ERROR on the reverted tree. The only cell that passes on the reverted tree is the (g) control, as the brief requires.

## Findings

- NEEDS-HUMAN [impl] — **A named prerequisite outside the run holds unrelated bundles too.** In `template/src/pdca_harness/hold.py:327-338` (`Run._close`), the partner check treats `theirs is None` as "an edge the run never read: held". But `capture` only records edges for bundles on the run's schedule (`hold.py:600-602`, `_members()` + `wave`). So a named bundle that is outside the run (cell j: `issue_B` or `completed/issue_B`, which `_reach` adds to `_seen` at `hold.py:308-312`) always has `theirs is None`. As a result, **every** not-yet-held bundle in the current wave and in later waves is held "with" it, whatever its edges.
  - I reproduced this offline against `hold.Run`. A = 1 names out-of-run B = 2, C = 3 declares `Depends on: 2`, and D = 4 is unrelated with no edges, in A's wave. The result is `holds == {'2': 'named by issue_1', '3': 'held with issue_2', '4': 'held with issue_2'}`. D gets a hold line saying it "may depend on or `Conflicts with` issue_2", which is false.
  - `waves.conflict_map` (`template/src/pdca_harness/waves.py:330-331`) calls a `Conflicts with` edge to a bundle outside the batch "moot", so an out-of-run named bundle cannot be anyone's partner. It can only be a prerequisite, and the second loop (`hold.py:340-353`) already handles prerequisites.
  - The same entry also turns C's label into "may depend on or `Conflicts with`" instead of "depends on": the first loop catches C before the dependency loop runs.
  - Fix: in the first loop, skip `n` when it has no captured edges because it was never on the schedule (`n not in self._edges`). Keep "held" only for a scheduled bundle whose brief did not read (`self._edges[n] is None`).
  - Test gap: the cell (j) fixture (`template/tests/test_flow_forged_sibling_publish.py:1062-1079`) only runs `["1", "3"]`. It has no unrelated bundle that should still build and publish, so it cannot catch this. Add one.
- NEEDS-HUMAN [human] — **Merge and none modes refuse every publish and merge for the rest of the run once anything is held.** `publish.held_base_refusal` (`template/src/pdca_harness/publish.py:1175-1190`) returns a refusal whenever `hold.holding()` is non-empty. It does not check whether the held bundle relates to `d`. `_batch_branch_producer` and `_branch_producer` (`publish.py:1197-1198`, `:1327-1328`) and `merge._target_base` (`template/src/pdca_harness/merge.py:771-773`) therefore refuse the base of **every** later bundle the run publishes or merges, including bundles that are clean and unrelated.
  - This is fail-closed, and `docs/04-do.md:1061-1064` documents it. The test pins it: `APublishAfterTheNaming._mode` (`template/tests/test_flow_forged_sibling_publish.py:~1330-1357`) asserts that an unrelated C's publish is refused.
  - The brief's wave-mode cases only ask that B is "never readied or merged". Cell (i)/(g) expects unrelated work to still be published, and that is shown only under the stub publisher.
  - A human should confirm whether blocking unrelated publishes in merge and none modes is acceptable. The alternative is to judge `branch` against the scheduled `pushed` set or other records, skipping only the held bundles' records.
- **Low (efficiency, no action required):** `state.state` (`template/src/pdca_harness/state.py:506-514`) now calls `hold.held` and `hold.read` on every read. Once any hold exists, `Run.cause` (`hold.py:180-196`) does an `os.path.realpath` (syscalls per path component) for every bundle that is not lexically held. `state.state` is the hottest call in the driver loops. This is cheap enough at today's bundle counts, so it is not worth a round on its own. If it ever matters, a per-run cache of key → realpath would make it cheap.

## Clean on this lens

- Lane threads run under `contextvars.copy_context().run` (`template/src/pdca_harness/flow.py:1073`). No other thread spawn site reaches `hold` (only `progress.py`'s pipe drains). So names recorded from a lane reach the run, and queries from a lane see the hold.
- `_drive_wave`'s progress check now keys by name (`flow.py:4220`, `:4282`). If the wave is pruned to empty, `all(...)` is True and the wave returns cleanly. No spin.
- Every caller of `_batch_branch_producer` and `_branch_producer` checks `HeldProducer` before it would put the refusal text into a "the branch {producer} produced" message (`merge.py:772`, `publish.py:1136`, `:1219`).
- `@hold.scoped` reads `holds` from kwargs. Every caller passes it by keyword (`cli.py:691`, `:708`, `flow.py:5286`, `:5467`), and all three decorated functions return `dict[str, str]`, as `Run.report` needs.
- `flow.py`'s production delta is small (about +60 lines), well under v7's +568/−56 bar. The per-bundle checks sit at choke points (`_isolate`, `state.state`, `_publish_record`, `declared_deps` / `conflict_map`, `_child`), not at individual call sites in `_drive_wave` or `_drive_and_act`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Apply the hold to earlier accepted dependents and to partners added after naming, and account for unrequested root members so later folds, publishing, and operator handoff respect the hold. `template/src/pdca_harness/hold.py:298`, `template/src/pdca_harness/hold.py:310`, `template/src/pdca_harness/flow.py:4106`
- [ ] T5 Judgment — Keep CLI and fold-conflict reporting on trusted pre-hold evidence so held files cannot supply §6 prompts or change recovery advice. `template/src/pdca_harness/cli.py:819`, `template/src/pdca_harness/integrate.py:3089`
- [ ] Validation — fitness-to-purpose — Confirm that a hold should suppress automatic Act including cadence and leave the affected lane worktrees for explicit `pdca sweep`. Sign-off owns these extensions to the publish-hold request. `brief.md:352`, `template/src/pdca_harness/flow.py:844`, `template/src/pdca_harness/sweep.py:372`
- [ ] **An out-of-run named prerequisite holds every remaining bundle of the run, unrelated ones included, and their hold lines are false.** `template/src/pdca_harness/hold.py:331-332` reads `theirs = self._edges.get(n)` as "edges the run never read → held". But `_edges` is only filled for run members (`hold.py:237-254`, via `drives`). A named out-of-run prerequisite gets into `named` through `_reach` (`hold.py:312-316`) and never has edges, so every bundle in `_ahead()` is held "with" it.
- [ ] **The `pdca flow` reporter still reads a held bundle's files and reports from them, after `flow_ids` returns.** `template/src/pdca_harness/cli.py:808-820` (`_report_entry`, called from `_report_single`, `cli.py:722`) opens `d / "SUMMARY.md"` for every result that reads `AWAITING_SIGNOFF`. That includes a held B, whose `results[B]` is, by design, the state read before the naming.
- [ ] **A named prerequisite outside the run holds unrelated bundles too.** In `template/src/pdca_harness/hold.py:327-338` (`Run._close`), the partner check treats `theirs is None` as "an edge the run never read: held". But `capture` only records edges for bundles on the run's schedule (`hold.py:600-602`, `_members()` + `wave`). So a named bundle that is outside the run (cell j: `issue_B` or `completed/issue_B`, which `_reach` adds to `_seen` at `hold.py:308-312`) always has `theirs is None`. As a result, **every** not-yet-held bundle in the current wave and in later waves is held "with" it, whatever its edges.
- [ ] **Merge and none modes refuse every publish and merge for the rest of the run once anything is held.** `publish.held_base_refusal` (`template/src/pdca_harness/publish.py:1175-1190`) returns a refusal whenever `hold.holding()` is non-empty. It does not check whether the held bundle relates to `d`. `_batch_branch_producer` and `_branch_producer` (`publish.py:1197-1198`, `:1327-1328`) and `merge._target_base` (`template/src/pdca_harness/merge.py:771-773`) therefore refuse the base of **every** later bundle the run publishes or merges, including bundles that are clean and unrelated.
- [ ] **(Z) conflicts with #1038's own mechanism, and changing that mechanism is out of scope.** Every unconfined Do records the whole bundle root at launch and walks it again afterwards: `_sibling_record` (`leaves.py:6913`) → `_sibling_walk` (`leaves.py:6791`), which runs `os.scandir(here)` on every directory under the root except the Do's own (`leaves.py:6866-6867`). That includes the named bundle B. The test config makes the builder the `generic` (unconfined) family for the instance (Repro step 1). So any Do that starts after the naming makes `os.scandir` events under B, and (Z) counts them. This hits (i) ("an unrelated later-wave bundle C is built"), (n) ("an unrelated bundle is still built and published"), and any other cell with a later build. (Z) "applies to every lanes = 1 cell", yet the brief puts "Changing what `_siblings_changed` detects" out of scope. As written, Do can only pass (Z) in those cells by excluding held bundles from the sibling walk, which changes what #1038 detects. Otherwise those cells fail no matter how good the fix is. The brief needs to settle this: exempt the #1038 walk (`_sibling_walk`/`_siblings_changed` frames) from (Z), or allow the walk to skip held bundles and say so.
- [ ] **The hold-line and docs text is wrong for a named B that is not COMPLETE.** The hold line must say "a later `pdca flow` skips B as complete", and the docs amendment says the same ("a later `pdca flow` skips it as complete"). That is only true when B reads COMPLETE. The cases cover a B that A left PLANNED with a rewritten brief (h1) and an AWAITING_SIGNOFF B with a planted `signoff-decision` of `accept` (h5). A later `pdca flow` does not skip those. It builds B from the forged brief, or applies the forged recorded decision (`_apply_recorded_decision`, `flow.py:681`). An operator who trusts the hold line would be misled in exactly the sev:critical case. The "what a later run actually does" text needs to depend on B's state, and a cell should assert it for an h1/h5-style B.
- [ ] **One clause of the success criterion cannot be tested by any cell.** "Any reader or writer later added to the run is held by construction: nothing is enforced by a per-call-site check" cannot be checked by a test. (Z) and the step cells are met by any implementation that touches nothing under B today, including a complete, finite per-site list. So the self-test claim "guarding … any finite list of readers fails (Z) and (n)" is false: a finite list that covers today's code passes both. This property is already a Check review bar (the build-notes list of places that consult the hold). It should live only there and come out of the criterion, so Check's "did this work" stays falsifiable.
- [ ] **"(Z) is strictly stronger than byte-identical" is false for subprocesses.** `sys.addaudithook` only sees the Python process. Publish and fold reach B's `patch.diff` through `git` child processes: `git("apply", str((d / "patch.diff").resolve()))` at `publish.py:337`, and `git apply --check`/`git apply` at `publish.py:565-566`. Any read or write a child process makes under B raises no `open` event in the parent. v7's byte-identical-tree assertion caught subprocess writes; (Z) does not. Either keep a tree-unchanged assertion next to (Z), or also record `subprocess.Popen` events whose argv or cwd names a path under B, and drop the "strictly stronger" wording.
- [ ] **The (i) red/green rule contradicts (Z).** (i) is "Green in both phases by design", and the Falsifiability section exempts (g) and (i) from going red. But (Z) "applies to every lanes = 1 cell", and on the reverted tree the run still calls `state.state`/`draft_texts`/`publish` on B. The brief itself argues (Z)'s red from that. So (i) with (Z) armed goes red before the fix. Say whether (Z) is armed in (i). If it is, (i) is no longer the "green in both phases" regression guard the §6 rule exempts.
- [ ] **The criterion and cell (m) disagree.** The criterion says the run "never again reads B's files, writes into B". Cell (m) and the Out-of-scope list allow a beat of B already in flight in another lane to finish and write after the naming. The criterion should carry the same exception ("no beat of B starts, and the run takes nothing from one that was running"). As written, a literal Check of the criterion fails any correct lanes = 2 run.
- [ ] **"Returns or raises" does not fit `_advance_one`.** The naming moment is defined as when "the `_advance_one` call that ran A's Do beat returns or raises". But `_advance_one` runs the beat inside `_isolate(d, "build/check", …)` (`flow.py:952`) and returns a bool, so `DoRefused` and the builder's own exception never leave it. The names cannot reach the run on the raise path through `_advance_one`'s result. They need a channel that exists before `_isolate` swallows the exception. The Difficulty line hints at this, but the criterion should name the boundary that matters (where the names are delivered to the run), not a raise that never reaches the run.
- [ ] **The falsifiability evidence and the reusable fixture are not in the inputs.** The red evidence for (a)-(l) cites `results/issue_1127/iteration-v7/gate-logs/C4-verify.log`, and the brief says "`iteration-v7/` is in the bundle; its `_Run` fixture … is reusable". Neither is in this review's inputs (`brief.md`, `notes.json`, an empty `sources/`), so I could not verify them. Do reads only `brief.md`. If `iteration-v7/` does not reach Do's sandbox, the (h6)/(k) offline publish and fold fakes, and the red claimed for (a)-(l), have nothing behind them.
- [ ] **The scope is much wider than the issue asks.** The thread asks to "skip publishing (and hold, with a reason)". The brief adds holding Act and its cadence (l), the end-of-run sweep, rerun advice (n), split adoption (h7), and an access-control layer for the whole run. The human approved this as one slice at the v4 and v7 sign-offs, and the sizer's split was overridden again. I note it only because (l) and the sweep add behaviour the reporter never asked for. Each needs the human's acceptance at sign-off, not just Check's.
- [ ] size backstop — this slice is behaving oversized: patch is 141 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] Within the same wave, the run still offers a named bundle to sign-off and applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`) and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE (the stub accepted it) and is only held afterwards. With a real human, the session asks them to accept a bundle this run's own Do already named untrusted, and nothing in the session says so. That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale. Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file a follow-up.
- [ ] A bundle in the run that depends on a Do-named bundle outside the run's ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds). With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait, because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and published stacked on the named bundle's branch. The brief puts "outside the run's drive set" out of scope because "the run never publishes them", but that reason does not cover their dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.
- [ ] **The success criterion is narrower than the invariant, so Check could pass a fix that fails the brief's own self-test.** The Invariant says "this cannot be met by guarding `publish.publish` for one bundle. It spans the draft-texts pre-pass, the publish call, the fold/merge boundary and the dependent/partner holds". The Success criterion tests only case (i), with B in the same wave, B absent from `publish`/`draft_texts`, one hold line and one control. Cases (ii) `_RetryHalt` and (iii) failed-after-planting are only "a test cell is wanted". The same goes for the "not checked" root that holds every bundle, B in a later wave, and the dependent/`Conflicts with` holds. With a stub publisher the real fold/merge hold paths do not run: `held_unpushed` is filled only under `if not dry:` (`flow.py:4936`, `:4962`). So a filter at `flow.py:4876` alone (`complete` minus the named bundles) turns the one required test green. It would leave case (iii) unplumbed, and dependents built on a line that lacks B. Case (iii) needs its own plumbing: the names live in `redirects`, set in the `finally` at `leaves.py:7541`, while the builder's own exception goes on through `except BaseException` (`:7591-7600`) and carries none of them. The planner should either make cases (ii), (iii), the root case and a dependent-held cell (non-dry, or asserting `_runnable` holds) required parts of the criterion, or narrow the Invariant and Scope to what the criterion checks.
- [ ] **A second unattended run still publishes the forged bundle.** The brief puts it out of scope: "persisting the hold across runs (a later run or a manual `pdca publish` still sees COMPLETE …)". The issue is filed as `sev:critical`, "unevidenced sign-off", and the exposure is an *unattended* flow. After this fix the next `pdca flow` (a resume, the zero-id sweep, a cron rerun) reads B as COMPLETE and opens its draft PR. Nothing in that run knows B was named. So the fix moves the critical outcome one run later instead of closing it. The planned hold line says only "check it by hand, then `pdca publish <B>`", not "do not re-run `pdca flow` over it before you check it". A human should decide whether that is acceptable for P1 / sev:critical. If not, either a minimal persisted marker is in scope, or the hold line and the `docs/04-do.md:1045-1047` amendment must say outright that a later flow run will publish B.
- [ ] **The control cell is not defined well enough to check.** The control cell is "a bundle that reached COMPLETE normally is still published as today". The brief does not say how an offline fixture reaches COMPLETE "normally": through Check gates plus a recorded sign-off, or through a set planted before the run. A planted set matches the forged case byte for byte. A control built that way would only show that a bundle the run did not name is published. That is still a valid control, but the planner should say so, so that Do does not use a harness shortcut that skips the path under test.
- [ ] C1 Spec — Decide how to correct the required rerun warning — the brief says a later `pdca flow` publishes an already-COMPLETE bundle, but the explicit-id path skips it and checks for a missing PR, and the CSV sweep excludes it. `brief.md:34`, `template/src/pdca_harness/flow.py:5585`, `template/src/pdca_harness/flow.py:5396`.
- [ ] **A bundle pushed in an earlier wave and named later is still handed to every later fold.** `_hold_named` skips any bundle in `pushed` (`flow.py:4594`). Such a B stays in `accepted` and goes into each later stack fold (`flow.py:5188-5191`). The fold reads B's `publish.json` again each time (`integrate.py:263`, `_published_ref`). It merges the tip of whatever branch that record names, as long as the tip extends the head the run carried (`integrate.py:1583-1606`). So if A's builder rewrites B's `publish.json`, which #1038 then names, that record steers a later fold. The brief scopes out "already published… it cannot be unpublished", and `docs/04-do.md:1060-1061` gives the reason as "that push cannot be taken back". But leaving B out of *later* folds would not take a push back, and the brief's invariant lists "folded". This is from code reading only and was not run: it needs a real push. An unconfined builder that can push could also push onto B's branch directly, which #1038 cannot see, so this closes only part of that gap. The human decides whether this needs a follow-up issue.
- [ ] C1 Spec — Reconcile the required re-run warning and the timing of the control with the CLI's terminal filter. A fresh flow skipped the held COMPLETE bundle and made zero publish calls. The control installs the COMPLETE files after that filter. (`brief.md:40`, `brief.md:70`, `template/src/pdca_harness/flow.py:5624`, `template/tests/test_flow_forged_sibling_publish.py:223`)
- [ ] **Act still runs in the same run over the forged COMPLETE bundle.** `_maybe_run_act(cfg, today, any_complete=any(s == COMPLETE …))` (`flow.py:5270-5272`) counts a held, forged B as COMPLETE. `act.frozen_bundles` (`act.py:87-94`) is "the only material Act reads": every COMPLETE `issue_*`, B included. `pdca flow` runs Act by default (`cli.py:675`, `do_act = not args.no_act`).
- [ ] **The end-of-run footprint sweep was changed, but the brief puts it out of scope.** `flow.py:5389` now calls `_sweep_quietly(cfg, holding.live(bundles))`. The brief's out-of-scope list names exactly this sweep: "The end-of-run footprint sweep (`_sweep_quietly`, `flow.py:1059`). It decides no bundle's disposition, never raises, and removes only worktrees the harness owns". The change can be defended under the brief's own fail-closed rule, because `sweep.target_checkouts` reads each bundle's brief to find the checkout. But it has a visible effect. A target checkout reached only through a held bundle, or through a held dependent or partner, is not reclaimed at the end of the run, and the operator has to run `pdca sweep`. The brief contradicts itself here: one clause lists the sweep as out of scope, the fail-closed rule covers it. A human should confirm which clause wins.
- [ ] **The byte-identical criterion cannot be met under `lanes > 1` without a second change inside `leaves.py` copy-in.** The criterion says, with no condition, that the run "writes nothing into B" and that "B's files (every byte under B) are the same at the end of the run as when A's builder finished". With `[driver].lanes` > 1, the pooled beat sweep (`flow.py:996-1024`) can have B's own Do running in another lane when A's Do names B. That Do's copy-in (`leaves.py:7600-7625`) then writes into B after the naming. A filter in `flow.py` cannot stop that write. Only a check of a shared, thread-safe name set at copy-in can. The brief calls a `lanes = 2` cell "wanted, not required" and only says the names "must be safe to record from lane threads". It never says whether B's in-flight copy-in must be refused. The planner should do one of two things. (1) Limit the byte-identical clause to `lanes = 1` and say what happens to a Do that is already running in another lane. (2) Make the copy-in refusal part of the scope and add a required cell for it.
- [ ] **Cell (d) conflicts with cell (k) and the fail-closed rule.** Cell (d) says that when the root is named "not checked", "every other bundle of the run **not yet pushed** is held". In the root case, bundles pushed in earlier waves are named too (`leaves.py:7046-7052` returns `[root]`, which covers every bundle). Cell (k) says a named bundle that was already pushed "is not handed to any later wave's stack fold". As (d) is written, earlier-pushed bundles stay eligible for later folds (`flow.py:4983-4986` `_fold_lines(... accepted ...)`) after the root has been named untrusted. (d) also does not say whether out-of-run prerequisites under the root (cell (j)'s case) hold their in-run dependents. The planner should restate (d) as: every bundle under the root, whether pushed or not, in the run or not, is treated as named, with (k)'s "the push stands, no later fold" rule. Otherwise Check will be testing against two different rules.
- [ ] **The prerequisite edge kinds are under-specified.** Cells (f) and (j) cover only `Depends on` and `Stacks on`. `waves.py` also schedules `Depends on (merged)` (comment at about `waves.py:131-133`: "an archived (completed/) prereq satisfies Depends on / Depends on (merged) (#171)"). The fail-closed rule may cover it, but no cell does. A Do that hand-builds the dependents set from two edge kinds would pass every required cell. The planner should add a `Depends on (merged)` sub-cell to (f) or (j), or state that the hold follows every dependency edge `waves` scheduled with.
- [ ] **The Falsifiability evidence is stronger than it says.** The red claim is "established by execution ... attempt v4's module of the same name ran 29 FAIL / 1 pass". The v4 module did not have cells (h1)-(h7), (i), (j), (k) or (l). The Re-plan record says these were added after v4 (items 1, 3 and 4). So the execution evidence covers the v4 cells only. Red for the new cells rests on code reading. The planner should reword this as "established for the v4 cells; the new cells' red is argued from code". The C4 gate should then be relied on to show that each new cell actually goes red, especially (h6), (k) and (l), whose offline faking of command-mode publish and the fold is the harder part.
- [ ] **The scope is much wider than the tracker's ask, and that was decided, not hidden. It is recorded here so sign-off sees it.** The issue asks only: "in a flow run, skip publishing (and hold, with a reason) any bundle a Do in that run named as changed". The brief adds three things: holding B from build, iterate, settle, sign-off, the same-wave check and split adoption (h1-h7); holding the dependents of out-of-run prerequisites (j); and suppressing the Act trigger (l). The Act suppression is a separate behaviour change to `_maybe_run_act` (`flow.py:5022-5024`). It also does not close the exposure it targets: `act.frozen_bundles` (`act.py:87-94`) will still read B as frozen material on the next `pdca act` or the next due run. The brief's own doc amendment should say that, next to the `pdca publish` warning. The human confirmed this scope at the v4 sign-off and at Plan on 2026-12-13, so this is not a request to reopen it.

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
- Iteration delta (if iterating): Human decision (2026-12-14, attempt 9): iterate-do. Keep the hold.py choke-point design (flow.py +55/-13 is well under budget). Do not re-plan or split. Why rejected: B itself is held correctly (47/47 cells), but the dependent/partner half of the hold is a one-time snapshot taken when B is named, not a rule enforced by construction. Run.begin() returns early unless a new naming arrived (`self._begins == self._news`), and _close only walks _ahead() (the current and later waves). So bundles that join the schedule after the naming, earlier-wave accepted dependents and root-case members outside the requested ids all escape. Reproduced: a split child adopted after the naming with `Conflicts with: <B>` built and published unheld. What to change: - MUST: decide the dependent/partner hold when asked (hold.held(d) / Run.cause), from the edges the run scheduled with, not from a set stored at naming time. Do not fix it by re-running _close at split adoption (that is one more call site). Cover: bundles adopted after the naming (item 3), dependents accepted in an earlier wave that would otherwise go into later stack folds (item 4), and root-case bundles outside the requested ids, each with a hold line and a `holds` entry (item 5). Add cells: split child adopted after the naming with `Conflicts with: B`, one with `Depends on: B` / `Stacks on: B`, and a dependent accepted in an earlier wave. - MUST: hold.py _close — when a named key is outside the run (`n not in self._edges`), treat its partner set as empty, not unknown. Today every bundle ahead is held "with" an out-of-run named prerequisite, and its hold line is false. Keep None = unknown only for a scheduled bundle whose brief did not read. Add an unrelated wave-1 bundle to cell (j) and assert it is built and published. - MUST: cli._report_single / _report_entry (cli.py:808-820) must not open a held bundle's files. It currently prints a planted SUMMARY §6 item from a held bundle. Arm the (Z) audit around the CLI reporter in a cell. - SHOULD: end-of-run conflict advice (integrate.py:3089) must use scheduled edges, not whether a held bundle's brief exists.
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
