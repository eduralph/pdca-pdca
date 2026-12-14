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

Issue #1127 makes an unattended `pdca flow` hold bundles named by a refused Do, along with their scheduled dependents and partners, for the rest of the run.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art search for the full set of changed paths — the brief records merged and closed/rejected checks for the original paths, and the one-commit target cannot verify coverage of the additional paths (`brief.md:443`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, the primary case recorded a publish call for the forged sibling after the Do refusal. Only the clean control passed out of 55 cases (`template/tests/test_flow_forged_sibling_publish.py:625`, `C4-red.txt:3174`). |
| C3 Change | PASS | The patch stays within the approved run-scoped hold, including cleanup and reporting. The existing detector still determines which paths are named, and the hold belongs to the calling run (`template/src/pdca_harness/leaves.py:7133`, `template/src/pdca_harness/hold.py:660`). |
| C4 Verification (red→green) | PASS | Independently reran the supplied regression module with the fix stashed and restored. It went from 50 failures and 4 errors to 55 passes, matching the frozen gate (`C4-red.txt:3585`, `C4-green.txt:58`, `gate-logs/C4-verify.log:3546`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the hold apply while rescheduling split children in `wave_mode = "none"` — the patched run opened the named prerequisite’s patch and brief and used its forged target to advise the operator (`template/src/pdca_harness/waves.py:255`, `template/src/pdca_harness/waves.py:267`, `C5-reschedule-forged-target.txt:4`). |
| T1 Structure | FAIL | The run-wide boundary leaves prerequisite resolution outside its protection. Split rescheduling can reach bundle files through a dependency even after the bundle leaves the drive lists (`template/src/pdca_harness/hold.py:400`, `template/src/pdca_harness/flow.py:3894`, `template/src/pdca_harness/waves.py:274`). |
| T2 Shape | PASS | Docs lint, the 76-page render and link audit, the workflow’s checker tests, and its base-version link and ADR scanners passed locally (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | Frozen evidence shows 61 root tests and 4,024 driver tests, with 5 driver skips. Both local suite reruns hit the same host-only Bubblewrap ownership failure (`gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `T3-driver.txt:3782`, `T3-root-with-copier.txt:2102`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution gate reported deferred and runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make pooled eligibility reads safe against concurrent naming — lane 1 opened the held bundle’s forged summary twice after A returned, before any beat of B had started (`template/src/pdca_harness/flow.py:1063`, `template/src/pdca_harness/state.py:510`, `C5-lane-entry.txt:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the Plan’s explicit choice to suppress Act and its cadence check and leave held lanes for manual sweep — this extends the operational effect beyond holding publication (`brief.md:352`, `docs/04-do.md:1067`). |

### Supplemental checks on the patched target

- **Split rescheduling.** I reused the split-child fixture with `wave_mode = "none"` and `Depends on: 2`. When the named prerequisite’s target was rewritten, the audit recorded three opens under `issue_2` and stderr used the forged target to explain why `issue_5` could never land on its base. With the original target left intact, the audit recorded six opens across partitioning and wave computation. The shipped split-child cases exercise stack mode (`template/tests/test_flow_forged_sibling_publish.py:986`, `C5-reschedule-forged-target.txt:1`, `C5-reschedule.txt:1`).
- **Pooled eligibility.** I paused lane 1 immediately before the file-backed state read of B. Lane 0 completed A’s beat and reached its next bundle, then lane 1 resumed. The trace records both summary opens and no `_advance_one` call for B. This is eligibility work outside the in-flight beat exception in cell (m) (`brief.md:214`, `template/src/pdca_harness/state.py:548`, `C5-lane-entry.txt:1`).
- **Prior art.** The brief records path-based review for `flow.py`, `leaves.py`, `publish.py`, `waves.py`, `state.py` and `docs/04-do.md`. The available record does not establish both merged and closed/rejected coverage for every affected path, including `cli.py`, `integrate.py`, `merge.py`, `merged.py` and the architecture docs (`brief.md:443`).
- **Verification host.** The local driver rerun ran 4,024 cases with 19 skips and one failure. The rendered-instance rerun hit the same failure in its nested driver suite. The installed Bubblewrap binary is owned by UID 65534, which the unchanged trust check rejects. The target has no release tags, so update compatibility is grounded in the frozen log, where all five update cases executed and passed (`template/tests/test_leaf_sandbox_install.py:1293`, `template/src/pdca_harness/leaves.py:664`, `tests/test_update_compat.py:247`, `gate-logs/T3-suite.log:77`).
- **Gate evidence.** The bundle test imports production `pdca_harness` and exercises `flow.flow_ids`, independently confirming the C5 production-path scan. The `flow.py` delta is +60/−13 against the brief’s +568/−56 review threshold (`template/tests/test_flow_forged_sibling_publish.py:70`, `template/tests/test_flow_forged_sibling_publish.py:402`, `gate-logs/C5-prod-path.log:10`, `brief.md:348`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1127 (flow holds a Do-named sibling)

**Verdict: refuted on one concrete path.** With `[driver].wave_mode = "none"`, a split child adopted after the naming that depends on B makes the run open B's `patch.diff` and `brief.md`. That breaks the success criterion ("that run never again reads B's files"). The rest of the design stood up to every attack listed at the end.

How I checked:
- **The red→green evidence holds.**
  - The suite runs 55/55 green on `$PDCA_TARGET`.
  - In `gate-logs/C4-verify.log`, 54 of 55 cells are red on the reverted tree. Only (g), the control, stays green, as the brief requires.
  - The 4 red-leg ERRORs come from production code reading B (`IsADirectoryError` / `UnicodeDecodeError` / `FileNotFoundError` on `issue_2/brief.md` and `issue_10/brief.md`). None is a harness or import fault.
- **Mutation testing.** I ran 39 single-hunk mutants on a scratch copy: 22 were caught, and 17 survived. The survivors are covered under findings 2 and 3.
- **Scratch cells.** I wrote extra cells that reuse the shipped `_Run` fixture and its (Z) hook.

## Findings

- NEEDS-HUMAN [impl] — **None-mode split adoption reads the held bundle.**
  - **Path:** after the naming, `flow._adopt_split_children` (`template/src/pdca_harness/flow.py:4096`) → `_reschedule` (`flow.py:3894`) → `waves.partition_schedulable` (`template/src/pdca_harness/waves.py:516`) → `never_land` (`waves.py:254-256`) → `_never_lands`. That function opens the prerequisite's `patch.diff` through `merged.has_patch(p)` (`waves.py:267`, before it asks `state.state` at `:269`). It then opens the prerequisite's `brief.md` through `brief.repo_target` / `onto_branch` (`waves.py:274-275`). None of these consult `hold`.
  - **Failing case:** the shipped `AChildAdoptedAfterTheNaming` cell (`template/tests/test_flow_forged_sibling_publish.py:984-1015`) with `self.cfg.wave_mode = "none"`. A=1 names B=2, and P=7 splits into C=5 with `Depends on: 2` (also `Depends on (merged): 2` and `Stacks on: 2`).
    - (Z) records 6 `open` events on `results/issue_2/patch.diff` and `results/issue_2/brief.md`, on MainThread, in all three variants.
    - The stack-mode and merge-mode controls record none.
  - **Why the cells missed it:** `never_land` runs only in none mode, and every adoption cell runs in stack mode. The brief lists `none` among the wave modes in scope.
  - **Claims this falsifies:**
    - `docs/04-do.md:1046-1047`: "the run reads, writes and decides nothing more from it".
    - The `waves.declared_deps` docstring (`waves.py:63`): "the one place a prerequisite edge is read". `never_land` reads `_DEP_FIELDS` itself.
    - The `hold.py:25` premise that every decision reads `state.state` first.
  - **Fix direction:** have `_never_lands` ask the hold (or `state.state`) before `has_patch` / `repo_target`, or make `never_land` skip a held prerequisite. Add the none-mode adoption cell.

- NEEDS-HUMAN [impl] — **The transitive "held with" rule has no cell that can fail.**
  - **Code:** the recursion at `template/src/pdca_harness/hold.py:198-199` (`or self._with(k, seen) is not None`) is what holds a dependent of a *held-with* bundle.
  - **Mutation:** deleting it leaves all 55 cells green.
  - **Concrete leak under that mutant:** B=10 in wave 0; C=15 `Depends on: 10` in wave 1; D=17 `Depends on: 15` in wave 2; A=20 (`Conflicts with: 17`) names B in wave 3. All are command-mode stand-ins, and every one before A is pushed.
    - With the recursion removed, `issue_17` is handed to **both** stack folds after the naming (`late_folds = [['issue_17'], ['issue_17','issue_25']]`), and it is missing from `holds`.
    - With the patch as shipped it is held (`holds['17'] = 'held with issue_15'`) and folded no more.
  - **Why it matters:** this is the iteration-9 carry-forward item 4 ("dependents accepted in an earlier wave that would otherwise go into later stack folds"). `ADependentAcceptedInAnEarlierWave` (`test_flow_forged_sibling_publish.py:1021-1063`) covers only a direct dependent.
  - **Same gap, smaller:** the fail-closed branch for a scheduled bundle whose brief did not read (`hold.py:193-194`, kept by the same carry-forward) also survives deletion with 55/55 green.
  - **Ask:** add a transitive accepted-earlier cell and an unread-brief cell.

- **Other hunks no cell can fail (advisory, P3):** these guards can each be deleted alone with 55/55 green:
  - the `_isolate` hold check (`flow.py:68-69`; `state.state` already answers HELD);
  - the `_publish_record` guards (`merged.py:309-310`, `publish.py:774-775`);
  - `hold.unheld` in `_known_targets` and `_fresh_plan_briefs` (`leaves.py:1668`, `:10529`);
  - the by-name progress check (`flow.py:4223`, `:4283`; it became redundant once the namer is stopped).

  They are reasonable as defence in depth, but the suite does not show that any of them is load-bearing. Any build-notes claim that one of them is "the one place" for its class of access is not backed by a failing cell.

- **Exponential hold query (P3, follow-up issue):** `Run._with` (`hold.py:182-207`) recurses through every dependency path with no memo. It runs on every `state.state` call while anything is held, whenever the queried bundle is not held.
  - Measured on `hold.Run` directly, with one unrelated named bundle:
    - 20 bundles, each depending on all earlier ones: 0.38 s per `cause()`;
    - 30 bundles, each depending on the previous two: 1.6 s per `cause()`.
  - Plans that dense are unusual, but the fix (memoise per query) is cheap.

## Attacks that failed

- **Exit code:** `results[A]` is A's state from before its Do, so the run exits 1.
- **Root case with two Dos:** the v8 fail-open is closed; the v8-style mutant is caught.
- **Lane threads:** they inherit the run's context, and the lane pool is the only thread spawn in `src/`.
- **In-flight beat (lanes = 2):** `driver.advance` dispatches nothing on HELD.
- **Drive claims:** they live under `process_dir`, outside every bundle.
- **Root scans:** the scans in `queue`, `record`, `act.frozen_bundles` and `gates.promotion_candidates` all call `state.state` first.
- **Same-wave snapshot:** `same_wave` is an unpruned tuple, but `_same_wave_siblings` filters it by state first (`flow.py:347-348`).
- **Late-rewrite check:** it iterates the pruned `accepted` list, not the `carried` keys.
- **End-of-run sweep:** it is given `[]`, not `None`, so it rediscovers no bundles.
- **In-run re-plan:** a bundle re-planned after the naming to `Depends on` / `Stacks on` B reads nothing of B. It is built from the edges it was scheduled with, as the brief prescribes.
- **Mutants caught:** each of the following was caught by at least one cell: root fail-open, the `_running` re-check, the CLI `is_cause` check, the sweep, base guards, `_child`, the empty edge set for out-of-run bundles, `_last`, the Act check, and each pruning list.
- **Pooled beat sweep:** the `_running(d)` re-check (`flow.py:1063`) is a state check in the pooled sweep, and the (m1) cell needs it. I judge it within the review bar, because it is the same check the serial sweep makes.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1127 (iteration 10)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and gates nothing. Line numbers refer to the patched target at `$PDCA_TARGET`.

**Overall:** I found no P1 or P2 correctness bug.

I traced these paths and they hold:
- **Choke points.** All the run's access to a bundle goes through `_isolate`, `state.state` (which answers `HELD`, and `HELD` is in `HALTED`), the two `_publish_record`s, `declared_deps` / `conflict_map` and `_child`.
- **In-place pruning.** `_build_all` gets a copy of `wave` (`flow.py:4231`), and `run_slot` iterates its own per-slot lists. The only call that prunes in the middle of a pass is `_advance_one`, so no `for d in wave` loop has its list changed under it.
- **`before` keyed by name.** `before` is now a dict keyed by bundle name (`flow.py:4223`, `:4283`). A pruned wave no longer counts as progress, so A's builder is not launched again.
- **Lane threads.** Each lane runs under `contextvars.copy_context()` (`flow.py:1073`). No other thread on the Do path drops the run's context: the only other threads are `progress.py:319`/`:329`, which are output drains.
- **Root case with two Dos.** `_everyone - {key}` (`hold.py:177`) excuses only a Do's own bundle.
- **Gate evidence.**
  - C4: 54/55 tests red on the reverted tree. The one green test is the control (g), `ControlBuiltByTheRun`, as the brief expects.
  - T3: the whole suite is green.

Findings, all P3:

- NEEDS-HUMAN [impl] — **Some hold queries are not guarded, and one fails open on an error.** The module says "a question this record cannot answer answers held, and nothing here raises". Two places break that:
  - `hold.scheduled_deps` (`template/src/pdca_harness/hold.py:559`) returns `None` on an exception. `None` sends `waves.declared_deps` back to reading the held brief, so an unanswerable question becomes a read of B. `scheduled_conflicts` does the opposite: it returns `ANY` on an exception, which fails closed.
  - `Run.holding()` (`hold.py:242-249`) does not catch exceptions, unlike `cause()`. Its callers are `_maybe_run_act` (`flow.py:844`), `publish.held_base_refusal` (`publish.py:1182`) and `sweep._held_lane`. An exception there would leave the run instead of answering "held".

  Neither path can realistically raise today, since both do only dict and path work. Making `scheduled_deps` return `[]` on an exception, and wrapping `holding()`, would match the module's own contract.
- **When the root is named as not checked, the lists that name every hold get very long** (`hold.py:242-249`, `:351-360`). `_reach` lists `completed/issue_*` too. So `holding()` returns every archived bundle and then also adds the summary entry "every other bundle under … (not checked)". The Act-skipped line (`flow.py:848`) and every base-guard refusal (`publish.py:1186`) join that whole list into one stderr line, which in a long-lived instance can name hundreds of ids.

  When `_everyone` is set, the summary entry alone would do for those two messages. The brief's "each with its own line" requirement is about the hold lines, not these.

  A smaller point at `hold.py:435-438`: `holds[_id(key)]` folds `issue_7` and `completed/issue_7` into the same key `"7"`. The cause is the same `not checked` value in practice, so nothing is lost today.
- **The edges are the first ones read, never updated** (`hold.py:310`, `self._edges.setdefault`). If Plan rewrites a bundle's brief inside the run (an `iterate-plan` re-plan, `flow.py:586`) and adds `Depends on` / `Stacks on` naming a held bundle, the hold still uses the old edges and does not hold the dependent. Only the held bundle's own brief has to stay frozen ("never B's brief as re-read"). An unheld bundle's re-plan is legitimate new scheduling input. I have not reproduced this, so it is low confidence and needs a cell before anyone acts on it.
- NEEDS-HUMAN [human] — **Review bar: a guard added for the hold inside a beat sweep** (`template/src/pdca_harness/flow.py:1063`, `changed = _running(d) and _advance_one(cfg, d)`). The brief says a hold check placed in "the beat sweeps" is a finding. This guard does what `_beat_sweep_serial` (`flow.py:1008`) already does, and it asks the bundle's state, not the hold. It is needed only because cell (m1) watches `_advance_one` calls; `_isolate` (`flow.py:55`) would already skip the beat. I think it is defensible, but the human should confirm it against the "no per-call-site check" bar.

Nothing in the diff duplicates an existing helper. `waves.declared_deps(..., missing=[])` replaces the `bp.exists()` guard in `integrate._prerequisites` with the same behaviour, so it does not add a second path.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm the prior-art search for the full set of changed paths — the brief records merged and closed/rejected checks for the original paths, and the one-commit target cannot verify coverage of the additional paths (`brief.md:443`).
- [x] C5 Causal adequacy — Make the hold apply while rescheduling split children in `wave_mode = "none"` — the patched run opened the named prerequisite’s patch and brief and used its forged target to advise the operator (`template/src/pdca_harness/waves.py:255`, `template/src/pdca_harness/waves.py:267`, `C5-reschedule-forged-target.txt:4`).
- [x] T5 Judgment — Make pooled eligibility reads safe against concurrent naming — lane 1 opened the held bundle’s forged summary twice after A returned, before any beat of B had started (`template/src/pdca_harness/flow.py:1063`, `template/src/pdca_harness/state.py:510`, `C5-lane-entry.txt:1`).
- [x] Validation — fitness-to-purpose — Confirm the Plan’s explicit choice to suppress Act and its cadence check and leave held lanes for manual sweep — this extends the operational effect beyond holding publication (`brief.md:352`, `docs/04-do.md:1067`).
- [x] **None-mode split adoption reads the held bundle.**
- [x] **The transitive "held with" rule has no cell that can fail.**
- [x] **Some hold queries are not guarded, and one fails open on an error.** The module says "a question this record cannot answer answers held, and nothing here raises". Two places break that:
- [x] **Review bar: a guard added for the hold inside a beat sweep** (`template/src/pdca_harness/flow.py:1063`, `changed = _running(d) and _advance_one(cfg, d)`). The brief says a hold check placed in "the beat sweeps" is a finding. This guard does what `_beat_sweep_serial` (`flow.py:1008`) already does, and it asks the bundle's state, not the hold. It is needed only because cell (m1) watches `_advance_one` calls; `_isolate` (`flow.py:55`) would already skip the beat. I think it is defensible, but the human should confirm it against the "no per-call-site check" bar.
- [x] **(Z) conflicts with #1038's own mechanism, and changing that mechanism is out of scope.** Every unconfined Do records the whole bundle root at launch and walks it again afterwards: `_sibling_record` (`leaves.py:6913`) → `_sibling_walk` (`leaves.py:6791`), which runs `os.scandir(here)` on every directory under the root except the Do's own (`leaves.py:6866-6867`). That includes the named bundle B. The test config makes the builder the `generic` (unconfined) family for the instance (Repro step 1). So any Do that starts after the naming makes `os.scandir` events under B, and (Z) counts them. This hits (i) ("an unrelated later-wave bundle C is built"), (n) ("an unrelated bundle is still built and published"), and any other cell with a later build. (Z) "applies to every lanes = 1 cell", yet the brief puts "Changing what `_siblings_changed` detects" out of scope. As written, Do can only pass (Z) in those cells by excluding held bundles from the sibling walk, which changes what #1038 detects. Otherwise those cells fail no matter how good the fix is. The brief needs to settle this: exempt the #1038 walk (`_sibling_walk`/`_siblings_changed` frames) from (Z), or allow the walk to skip held bundles and say so.
- [x] **The hold-line and docs text is wrong for a named B that is not COMPLETE.** The hold line must say "a later `pdca flow` skips B as complete", and the docs amendment says the same ("a later `pdca flow` skips it as complete"). That is only true when B reads COMPLETE. The cases cover a B that A left PLANNED with a rewritten brief (h1) and an AWAITING_SIGNOFF B with a planted `signoff-decision` of `accept` (h5). A later `pdca flow` does not skip those. It builds B from the forged brief, or applies the forged recorded decision (`_apply_recorded_decision`, `flow.py:681`). An operator who trusts the hold line would be misled in exactly the sev:critical case. The "what a later run actually does" text needs to depend on B's state, and a cell should assert it for an h1/h5-style B.
- [x] **One clause of the success criterion cannot be tested by any cell.** "Any reader or writer later added to the run is held by construction: nothing is enforced by a per-call-site check" cannot be checked by a test. (Z) and the step cells are met by any implementation that touches nothing under B today, including a complete, finite per-site list. So the self-test claim "guarding … any finite list of readers fails (Z) and (n)" is false: a finite list that covers today's code passes both. This property is already a Check review bar (the build-notes list of places that consult the hold). It should live only there and come out of the criterion, so Check's "did this work" stays falsifiable.
- [x] **"(Z) is strictly stronger than byte-identical" is false for subprocesses.** `sys.addaudithook` only sees the Python process. Publish and fold reach B's `patch.diff` through `git` child processes: `git("apply", str((d / "patch.diff").resolve()))` at `publish.py:337`, and `git apply --check`/`git apply` at `publish.py:565-566`. Any read or write a child process makes under B raises no `open` event in the parent. v7's byte-identical-tree assertion caught subprocess writes; (Z) does not. Either keep a tree-unchanged assertion next to (Z), or also record `subprocess.Popen` events whose argv or cwd names a path under B, and drop the "strictly stronger" wording.
- [x] **The (i) red/green rule contradicts (Z).** (i) is "Green in both phases by design", and the Falsifiability section exempts (g) and (i) from going red. But (Z) "applies to every lanes = 1 cell", and on the reverted tree the run still calls `state.state`/`draft_texts`/`publish` on B. The brief itself argues (Z)'s red from that. So (i) with (Z) armed goes red before the fix. Say whether (Z) is armed in (i). If it is, (i) is no longer the "green in both phases" regression guard the §6 rule exempts.
- [x] **The criterion and cell (m) disagree.** The criterion says the run "never again reads B's files, writes into B". Cell (m) and the Out-of-scope list allow a beat of B already in flight in another lane to finish and write after the naming. The criterion should carry the same exception ("no beat of B starts, and the run takes nothing from one that was running"). As written, a literal Check of the criterion fails any correct lanes = 2 run.
- [x] **"Returns or raises" does not fit `_advance_one`.** The naming moment is defined as when "the `_advance_one` call that ran A's Do beat returns or raises". But `_advance_one` runs the beat inside `_isolate(d, "build/check", …)` (`flow.py:952`) and returns a bool, so `DoRefused` and the builder's own exception never leave it. The names cannot reach the run on the raise path through `_advance_one`'s result. They need a channel that exists before `_isolate` swallows the exception. The Difficulty line hints at this, but the criterion should name the boundary that matters (where the names are delivered to the run), not a raise that never reaches the run.
- [x] **The falsifiability evidence and the reusable fixture are not in the inputs.** The red evidence for (a)-(l) cites `results/issue_1127/iteration-v7/gate-logs/C4-verify.log`, and the brief says "`iteration-v7/` is in the bundle; its `_Run` fixture … is reusable". Neither is in this review's inputs (`brief.md`, `notes.json`, an empty `sources/`), so I could not verify them. Do reads only `brief.md`. If `iteration-v7/` does not reach Do's sandbox, the (h6)/(k) offline publish and fold fakes, and the red claimed for (a)-(l), have nothing behind them.
- [x] **The scope is much wider than the issue asks.** The thread asks to "skip publishing (and hold, with a reason)". The brief adds holding Act and its cadence (l), the end-of-run sweep, rerun advice (n), split adoption (h7), and an access-control layer for the whole run. The human approved this as one slice at the v4 and v7 sign-offs, and the sizer's split was overridden again. I note it only because (l) and the sweep add behaviour the reporter never asked for. Each needs the human's acceptance at sign-off, not just Check's.
- [x] size backstop — this slice is behaving oversized: patch is 165 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] Within the same wave, the run still offers a named bundle to sign-off and applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`) and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE (the stub accepted it) and is only held afterwards. With a real human, the session asks them to accept a bundle this run's own Do already named untrusted, and nothing in the session says so. That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale. Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file a follow-up.
- [x] A bundle in the run that depends on a Do-named bundle outside the run's ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds). With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait, because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and published stacked on the named bundle's branch. The brief puts "outside the run's drive set" out of scope because "the run never publishes them", but that reason does not cover their dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.
- [x] **The success criterion is narrower than the invariant, so Check could pass a fix that fails the brief's own self-test.** The Invariant says "this cannot be met by guarding `publish.publish` for one bundle. It spans the draft-texts pre-pass, the publish call, the fold/merge boundary and the dependent/partner holds". The Success criterion tests only case (i), with B in the same wave, B absent from `publish`/`draft_texts`, one hold line and one control. Cases (ii) `_RetryHalt` and (iii) failed-after-planting are only "a test cell is wanted". The same goes for the "not checked" root that holds every bundle, B in a later wave, and the dependent/`Conflicts with` holds. With a stub publisher the real fold/merge hold paths do not run: `held_unpushed` is filled only under `if not dry:` (`flow.py:4936`, `:4962`). So a filter at `flow.py:4876` alone (`complete` minus the named bundles) turns the one required test green. It would leave case (iii) unplumbed, and dependents built on a line that lacks B. Case (iii) needs its own plumbing: the names live in `redirects`, set in the `finally` at `leaves.py:7541`, while the builder's own exception goes on through `except BaseException` (`:7591-7600`) and carries none of them. The planner should either make cases (ii), (iii), the root case and a dependent-held cell (non-dry, or asserting `_runnable` holds) required parts of the criterion, or narrow the Invariant and Scope to what the criterion checks.
- [x] **A second unattended run still publishes the forged bundle.** The brief puts it out of scope: "persisting the hold across runs (a later run or a manual `pdca publish` still sees COMPLETE …)". The issue is filed as `sev:critical`, "unevidenced sign-off", and the exposure is an *unattended* flow. After this fix the next `pdca flow` (a resume, the zero-id sweep, a cron rerun) reads B as COMPLETE and opens its draft PR. Nothing in that run knows B was named. So the fix moves the critical outcome one run later instead of closing it. The planned hold line says only "check it by hand, then `pdca publish <B>`", not "do not re-run `pdca flow` over it before you check it". A human should decide whether that is acceptable for P1 / sev:critical. If not, either a minimal persisted marker is in scope, or the hold line and the `docs/04-do.md:1045-1047` amendment must say outright that a later flow run will publish B.
- [x] **The control cell is not defined well enough to check.** The control cell is "a bundle that reached COMPLETE normally is still published as today". The brief does not say how an offline fixture reaches COMPLETE "normally": through Check gates plus a recorded sign-off, or through a set planted before the run. A planted set matches the forged case byte for byte. A control built that way would only show that a bundle the run did not name is published. That is still a valid control, but the planner should say so, so that Do does not use a harness shortcut that skips the path under test.
- [x] C1 Spec — Decide how to correct the required rerun warning — the brief says a later `pdca flow` publishes an already-COMPLETE bundle, but the explicit-id path skips it and checks for a missing PR, and the CSV sweep excludes it. `brief.md:34`, `template/src/pdca_harness/flow.py:5585`, `template/src/pdca_harness/flow.py:5396`.
- [x] **A bundle pushed in an earlier wave and named later is still handed to every later fold.** `_hold_named` skips any bundle in `pushed` (`flow.py:4594`). Such a B stays in `accepted` and goes into each later stack fold (`flow.py:5188-5191`). The fold reads B's `publish.json` again each time (`integrate.py:263`, `_published_ref`). It merges the tip of whatever branch that record names, as long as the tip extends the head the run carried (`integrate.py:1583-1606`). So if A's builder rewrites B's `publish.json`, which #1038 then names, that record steers a later fold. The brief scopes out "already published… it cannot be unpublished", and `docs/04-do.md:1060-1061` gives the reason as "that push cannot be taken back". But leaving B out of *later* folds would not take a push back, and the brief's invariant lists "folded". This is from code reading only and was not run: it needs a real push. An unconfined builder that can push could also push onto B's branch directly, which #1038 cannot see, so this closes only part of that gap. The human decides whether this needs a follow-up issue.
- [x] C1 Spec — Reconcile the required re-run warning and the timing of the control with the CLI's terminal filter. A fresh flow skipped the held COMPLETE bundle and made zero publish calls. The control installs the COMPLETE files after that filter. (`brief.md:40`, `brief.md:70`, `template/src/pdca_harness/flow.py:5624`, `template/tests/test_flow_forged_sibling_publish.py:223`)
- [x] **Act still runs in the same run over the forged COMPLETE bundle.** `_maybe_run_act(cfg, today, any_complete=any(s == COMPLETE …))` (`flow.py:5270-5272`) counts a held, forged B as COMPLETE. `act.frozen_bundles` (`act.py:87-94`) is "the only material Act reads": every COMPLETE `issue_*`, B included. `pdca flow` runs Act by default (`cli.py:675`, `do_act = not args.no_act`).
- [x] **The end-of-run footprint sweep was changed, but the brief puts it out of scope.** `flow.py:5389` now calls `_sweep_quietly(cfg, holding.live(bundles))`. The brief's out-of-scope list names exactly this sweep: "The end-of-run footprint sweep (`_sweep_quietly`, `flow.py:1059`). It decides no bundle's disposition, never raises, and removes only worktrees the harness owns". The change can be defended under the brief's own fail-closed rule, because `sweep.target_checkouts` reads each bundle's brief to find the checkout. But it has a visible effect. A target checkout reached only through a held bundle, or through a held dependent or partner, is not reclaimed at the end of the run, and the operator has to run `pdca sweep`. The brief contradicts itself here: one clause lists the sweep as out of scope, the fail-closed rule covers it. A human should confirm which clause wins.
- [x] **The byte-identical criterion cannot be met under `lanes > 1` without a second change inside `leaves.py` copy-in.** The criterion says, with no condition, that the run "writes nothing into B" and that "B's files (every byte under B) are the same at the end of the run as when A's builder finished". With `[driver].lanes` > 1, the pooled beat sweep (`flow.py:996-1024`) can have B's own Do running in another lane when A's Do names B. That Do's copy-in (`leaves.py:7600-7625`) then writes into B after the naming. A filter in `flow.py` cannot stop that write. Only a check of a shared, thread-safe name set at copy-in can. The brief calls a `lanes = 2` cell "wanted, not required" and only says the names "must be safe to record from lane threads". It never says whether B's in-flight copy-in must be refused. The planner should do one of two things. (1) Limit the byte-identical clause to `lanes = 1` and say what happens to a Do that is already running in another lane. (2) Make the copy-in refusal part of the scope and add a required cell for it.
- [x] **Cell (d) conflicts with cell (k) and the fail-closed rule.** Cell (d) says that when the root is named "not checked", "every other bundle of the run **not yet pushed** is held". In the root case, bundles pushed in earlier waves are named too (`leaves.py:7046-7052` returns `[root]`, which covers every bundle). Cell (k) says a named bundle that was already pushed "is not handed to any later wave's stack fold". As (d) is written, earlier-pushed bundles stay eligible for later folds (`flow.py:4983-4986` `_fold_lines(... accepted ...)`) after the root has been named untrusted. (d) also does not say whether out-of-run prerequisites under the root (cell (j)'s case) hold their in-run dependents. The planner should restate (d) as: every bundle under the root, whether pushed or not, in the run or not, is treated as named, with (k)'s "the push stands, no later fold" rule. Otherwise Check will be testing against two different rules.
- [x] **The prerequisite edge kinds are under-specified.** Cells (f) and (j) cover only `Depends on` and `Stacks on`. `waves.py` also schedules `Depends on (merged)` (comment at about `waves.py:131-133`: "an archived (completed/) prereq satisfies Depends on / Depends on (merged) (#171)"). The fail-closed rule may cover it, but no cell does. A Do that hand-builds the dependents set from two edge kinds would pass every required cell. The planner should add a `Depends on (merged)` sub-cell to (f) or (j), or state that the hold follows every dependency edge `waves` scheduled with.
- [x] **The Falsifiability evidence is stronger than it says.** The red claim is "established by execution ... attempt v4's module of the same name ran 29 FAIL / 1 pass". The v4 module did not have cells (h1)-(h7), (i), (j), (k) or (l). The Re-plan record says these were added after v4 (items 1, 3 and 4). So the execution evidence covers the v4 cells only. Red for the new cells rests on code reading. The planner should reword this as "established for the v4 cells; the new cells' red is argued from code". The C4 gate should then be relied on to show that each new cell actually goes red, especially (h6), (k) and (l), whose offline faking of command-mode publish and the fold is the harder part.
- [x] **The scope is much wider than the tracker's ask, and that was decided, not hidden. It is recorded here so sign-off sees it.** The issue asks only: "in a flow run, skip publishing (and hold, with a reason) any bundle a Do in that run named as changed". The brief adds three things: holding B from build, iterate, settle, sign-off, the same-wave check and split adoption (h1-h7); holding the dependents of out-of-run prerequisites (j); and suppressing the Act trigger (l). The Act suppression is a separate behaviour change to `_maybe_run_act` (`flow.py:5022-5024`). It also does not close the exposure it targets: `act.frozen_bundles` (`act.py:87-94`) will still read B as frozen material on the next `pdca act` or the next due run. The brief's own doc amendment should say that, next to the `pdca publish` warning. The human confirmed this scope at the v4 sign-off and at Plan on 2026-12-13, so this is not a request to reopen it.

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
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (#1127): `waves._never_lands` reads a held prerequisite's `patch.diff`/`brief.md` (and prints advice from its forged target) when a split child is adopted after the naming under `wave_mode = "none"` — ask the hold/state first; add a none-mode adoption cell. (P2, leaves the "by construction" claim with one gap)
- Follow-up (#1127): with `lanes > 1`, a lane's eligibility read can open a held bundle's `SUMMARY.md` in the race window around the naming (`flow.py:1063` → `state.py:510`); no beat starts, but it is a read after naming. (P3)
