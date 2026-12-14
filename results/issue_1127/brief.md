# Brief — issue 1127 / flow-hold-publish-of-do-named-sibling

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.
> The field labels below are parsed by the driver — keep the `- **Label:** value`
> shape. The success criterion is the load-bearing field: it is the sentence
> Check tests "did this work" against.

- **Slug:** flow-hold-publish-of-do-named-sibling
- **Defect:** An unattended `pdca flow` can refuse a forging Do, then go on driving,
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
- **Success criterion:** Once the Do of bundle A, run by a `flow` run, names bundle B as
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
- **Falsifiability:** RED is reproducible offline on the C4 gate (`run-verify.sh` reverts
  the production hunks, keeps the new test module, and runs it from `template/` with
  `PYTHONPATH=src`). For cells (a)-(l), red was shown by execution: v7's module of the
  same name ran 43 FAIL / 46 on the reverted tree and 46/46 with its fix. Re-checked at
  Plan: `results/issue_1127/iteration-v7/gate-logs/C4-verify.log` in this instance
  (pdca-pdca) shows "Ran 46 tests … OK" and "Ran 46 tests … FAILED (failures=43)". This is
  evidence for Plan and Check, not an input Do needs. The cells are fully specified here.

  Cells (m), (n), (o), (p) and the (Z) audit are new. Their red is argued from the code:
  - (Z): pre-fix the run calls `state.state`, `draft_texts` and `publish` on B, which
    opens its files;
  - (m1): `run_slot` advances every `ds` entry in turn (`flow.py:1033-1047`);
  - (n): a directory brief raises out of `brief.stacks_on`;
  - (o): pre-fix B is published;
  - (p): pre-fix there is no hold line.
  The C4 gate must show each going red. A new cell other than (g) that is green on the
  reverted tree is a §6 item. (g) names nothing, so (Z) records nothing there. (i) is not
  exempt: it goes red through (Z).

  The module imports ONLY symbols that exist on `main`. Anything new is reached through
  `getattr`, as `test_unconfined_sibling_bundles.py:61` does for `DoRefused`. Otherwise
  the red leg fails to import and the gate reports `PDCA-UNVERIFIABLE`. (Z) wraps
  `flow._advance_one` and `leaves._siblings_changed`, both on `main`, and uses only the
  stdlib (`sys.addaudithook`, Python ≥ 3.8). For (h6) and (k), fake command-mode publish
  and the fold offline, recording `publish.publish` and the fold: no host, no push. The
  shape that worked in v7 is a temp instance root beside a local target. Make a bare
  `origin.git` (`git init --bare`), clone it as the primary checkout, commit and push a
  base `main`, and point `cfg.repo_checkouts` at the clone. Spy on `publish.publish` and
  the fold entry points, wrapping offline stand-ins for anything that would call `gh`.
  The v7 file stays in the bundle for reference
  (`results/issue_1127/iteration-v7/test_flow_forged_sibling_publish.py`, `class _Run`
  at `:140`), but the brief does not depend on Do reading it. A cell that cannot reach its step offline is a §6 item, not a
  reason to weaken the assertion.
- **Invariant to restore:** In a flow run, every decision about a bundle rests on
  evidence that run can vouch for. Once a Do of the run names bundle B (or the root),
  B's files stop being evidence for that run: no later step reads them, writes them or
  decides from them. B, and everything the run scheduled to build on it or beside it, is
  held with the reason.

  **Structural form** (principles.md §1.2: this is a "where work happens" fix, so the
  target is the smallest change that restores the invariant, not the smallest diff):
  - The hold is a property of how the run reaches a bundle, not of each place that does.
    A reader or writer added to `flow.py` later is held without its own check.
  - The record of names lives exactly as long as the run that holds it, and only that
    run's code reaches it. It is not stored on `Config` or on any object shared with
    another run. v7 stored a callback on `Config` (`cfg.do_named`). Replace it, or
    justify in build-notes why it must stay.
  - It is safe to record from lane threads.
  - Asking whether a bundle is held has no side effect. Hold lines are printed when a
    hold begins, never from inside a query.
  - Every hold question the run cannot answer answers "held". No hold question ever
    raises out of `flow_ids`.

  Source: #1038's contract ("Its state must not be trusted: check it by hand",
  `leaves.py:7083-7087`; docs/04-do.md:1045-1047), and the STOP discipline (CLAUDE.md,
  "Check sign-off (human)": a sign-off and a draft PR follow only from evidence a human
  accepted). This is an internal project invariant (principles §5 Tier C, no external
  canon); the §6 catalogue is empty.

  Self-test: guarding `publish.publish`, or any single loop, fails (Z) and (n). A finite
  per-site list that covers today's code can pass every cell. That no new reader needs a
  check of its own is a design property, judged at Check through the review bars below
  (build-notes lists each place the hold is consulted). It is not part of the testable
  criterion.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** Independent of 1181 and 1182, which touch only `doctor.py` /
  `test_doctor.py`: no shared files, so no `Conflicts with`. Main only: the #1038 refusal
  is in `main` and `release/0.60`, not `release/0.59` (INTEGRATION §2), so this is not a
  candidate regression. One slice, by the human's decision at the v4 and v7 sign-offs
  (2026-12-13, 2026-12-14). Both overrode the size backstop's split recommendation, and
  the v7 re-plan confirmed it again.
- **Surfaces:** data
- **Difficulty:** high — the fix crosses `leaves.py`, because the names must reach the run
  on every way a Do ends. It also changes how `flow.py`'s whole wave driver reaches
  bundles, under lane threads.
- **Scope:** From the moment a Do of the run names a bundle (#1038), or names the root as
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
- **Cases:**
  - How A's Do ended:
    - refused at copy-in (`leaves.py:7600-7625`): (a);
    - refused before a retry (`_RetryHalt`, `:7476-7486`, `:7543-7560`): (b);
    - raised, or returned failure, after planting (`:7590-7600`, `:7642`): (c).
  - What was named:
    - an active bundle: (a)-(o);
    - an archived `completed/issue_X`, as a prerequisite: (j);
    - the root as `not checked` (`leaves.py:7046-7052`): (d).
  - Where B sits relative to the run:
    - same wave as A, sorted after A: (a), (h);
    - same wave as A, sorted before A: (o);
    - a later wave: (e);
    - an earlier wave, already pushed: (k);
    - an earlier wave, accepted but not pushed (its texts failed draft/T4): held like (a),
      and the hold line supersedes the run's "fix and run `pdca publish`" line;
    - outside the run, as a prerequisite: (j);
    - outside the run, as no one's prerequisite: never read, so nothing to do.
  - B's state as A left it:
    - PLANNED with a rewritten or deleted brief: (h1);
    - AWAITING_SIGNOFF: (h2)-(h5);
    - COMPLETE: (a);
    - COMPLETE as a split: (h7);
    - an unreadable or directory brief: (i), (n).
  - Wave modes:
    - `stack`: B is never folded (a, k), and the rerun advice reads nothing of B (n);
    - `merge`: B is never readied or merged;
    - `none`: B gets no PR, and the end-of-run no-PR check does not replace B's hold
      cause.
  - `--no-publish`: the hold line still names B, and (h) still applies.
  - `[driver].lanes > 1`: (m). Another lane's own legitimate write is named by #1038 too
    (docs/04-do.md:1048-1053), and that bundle is held as well: an accepted fail-closed
    outcome.
  - The forging Do's own bundle A: refused as today, not COMPLETE, not published. In the
    root case A is not treated as named.
  - **Fail-closed rule:** any step not listed here that would read a named bundle's files,
    write into it, or decide from it does not do so. When it is unclear whether a bundle
    is under a named path, treat it as named. No hold ever raises out of `flow_ids`.
- **Repro instruction:** On `origin/main` (bb9d9ec), offline.
  1. Make an instance with two PLANNED bundles, `issue_1` and `issue_2`, in one wave (no
     edge). Use `[leaves.builder]` in command mode with the `generic` family
     (unconfined), and stub the publisher.
  2. Fake A's builder as `test_unconfined_sibling_bundles.py` does (`_Fake`, `:237`). It
     writes its own outputs and plants into `results/issue_2/` a `patch.diff`, a passing
     `check-gates.json` and an accepted `SUMMARY.md` (`GATES_PASS` / `ACCEPTED`,
     `:62-63`).
  3. Run `flow.flow_ids(cfg, ["1", "2"], …)` with `[driver].lanes = 1`.
  4. Observe: A's Do is refused with "must not be trusted" naming `issue_2`, and
     `publish.publish(cfg, "2", dry_run=True, …)` is still called. An audit hook armed
     after A's `_advance_one` returns records `open` events under `results/issue_2/` from
     `state.state`, `draft_texts` and `publish`.

  Run from `template/`:
  `PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish`.
- **External dependencies:** none
- **Test file:** template/tests/test_flow_forged_sibling_publish.py (new file; the C4 gate reverts production hunks and keeps it; import only `main` symbols)
- **Citations expected:** Do must cite path:line on `origin/main` for every change.
  Peer callsites:
  - **Hold reach and reasons:** mirror how `_runnable` holds dependents and partners
    through `held=` / `unpushed=` / `conflicts=` (`flow.py:1130`; `held_unpushed` at
    `:4936-4950`, `:4962-4969`). A Do-named bundle is held with the same reach and its own
    cause, in dry runs too. Dependency edges are those `waves.declared_deps`
    (`waves.py:54`) gave the schedule. Partner edges come from the run's scheduled
    conflict map.
  - **Fixture to reuse:** `template/tests/test_unconfined_sibling_bundles.py`:
    - `REFUSED` via `getattr` (`:61`);
    - `GATES_PASS` / `ACCEPTED` (`:62-63`);
    - `_Fake` / `_Case` (`:237-259`);
    - `WhatCannotBeCheckedAfterwards` (`:634`);
    - `BeforeARetry` (`:671`);
    - `AFailedBuilderThatPlanted` (`:710`).
  - **Prior attempt, to learn from but not copy:** `iteration-v7/` stays in the bundle
    for reference. The offline publish/fold fixture shape is described under
    Falsifiability, so Do does not need to read it. Its scattered `live()` /
    `holding.live()` / `_held_now` filters are the rejected shape.
- **Prior-art check (triage cycles):** By path, on `origin/main` bb9d9ec after fetch,
  2026-12-14:
  - `git log bb9d9ec..origin/main` is empty for `flow.py`, `leaves.py`, `publish.py`,
    `waves.py`, `act.py`, `driver.py`, `state.py`, `assemble.py`, `docs/04-do.md`.
  - **Open PRs** touching `flow|leaves|publish|waves|act|driver|state|assemble|sweep|config.py`
    or `docs/04-do.md`: none.
  - **Closed-unmerged since 2026-12-10** touching them: #983, #975 (remark rounds,
    unrelated). Older: #1088, #967, #649/#648/#639/#638, #600/#599/#598: none hold a
    Do-named sibling.
  - **Issues:** #1038 (closed, the source), #854 / #909 (open, evidence provenance: the
    home for a persisted hold), #1055 (open, split adoption in the Plan pre-pass: adjacent
    to h7, not overlapping).
  - **Own prior attempts:** v1–v7 in this bundle. v4 crashed on a garbled named brief
    (now cell i). v5–v7 each closed the findings they were given, but left the next
    unlisted reader open. That is the reason for the structural form above.
- **Supersedes:** none. This extends #1038 and does not reverse it.
  docs/04-do.md:1045-1047 ("Nothing is undone … a forged one can still read `COMPLETE`.
  Check each bundle named that way by hand") stays true, and is amended with the run's
  hold and what a later run does.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Re-plan record (iterate-plan from attempt 7, sign-off 2026-12-14)

For the reader; the fields above are binding. Decided with the human at Plan,
2026-12-14:

1. **One slice, no split**, again overriding the sizer (`sizing.json`: oversized, 4
   children proposed).
2. **By construction, not by listing.** The new (Z) audit cell detects any post-naming
   file access under a named bundle, in any module. It is mechanism-neutral and catches
   a reader nobody listed. Its known limit (stat-only decisions) is covered by the step
   cells. (Amended by the plan review: v7's tree-unchanged assertion is kept alongside it
   for child-process writes, and #1038's own walk is exempt.)
3. **`results[B]` is the pre-naming state**, not a re-read.
4. **Pushed-earlier-then-named:** `holds[B]` is the Do-named cause, not v7's
   `unchecked`. B's branch is not re-judged from B's files. The exit code is 1 either way,
   because A's Do was refused.
5. **The end-of-run sweep is in scope**, by construction. The hold line points at
   `pdca sweep`.
6. **Smaller patch as a review bar:** no per-call-site hold checks in the wave loops, and
   a `flow.py` delta above v7's (+568/−56) is a §6 item.
7. **New cells:** (m) in-flight beats at lanes = 2, (n) stack rerun advice over a held
   directory brief, (o) B sorting before A. (Z) also kills v7's untested `flow.py:4684` (v7 tree)
   hunk shape.
8. **Design properties stated as properties, not mechanisms** (principles §3.1):
   - the record of names is run-scoped (no `Config` attribute);
   - hold queries have no side effects;
   - every hold question fails closed (v7's `_Holding.rests_on` did not).

## Plan-review response (revision pass, 2026-12-14)

Plan-review response: findings 1–7 were revised in place.
- (Z) now exempts #1038's walk frames.
- The hold line and docs text no longer read B or assume COMPLETE; new cell (p) asserts this for h1/h5.
- The untestable "by construction" clause moved from the criterion to the review bars, and the self-test was corrected.
- (Z) records `subprocess.Popen` argv/cwd and keeps a tree-unchanged snapshot; "strictly stronger" was dropped.
- (i) is no longer exempt from the red rule.
- The criterion carries the lanes > 1 in-flight exception.
- The naming moment is defined at `_advance_one`'s return, with delivery required before `_isolate` contains a raise.

Plan-review response: finding 8 stands, corrected. `iteration-v7/C4-verify.log` exists in this instance and was re-checked (46 OK fixed, 43/46 FAIL reverted). It is Plan/Check evidence, not a Do input. The offline fixture shape is now described in the brief itself, so Do does not depend on `iteration-v7/`.

Plan-review response: finding 9 stands. The width is the human's decision from the v4 and v7 sign-offs, recorded above. (l) and the end-of-run sweep are now a review-bar item that sign-off must confirm explicitly.

## Iteration 8 — carry-forward (from the previous attempt)
- Sign-off rationale: Human decision (2026-12-14, attempt 8): iterate-do with targeted bug fixes. Keep the v8 design: the hold.py single choke point is right, and the flow.py delta (+55/-11) is well under budget. Do not re-plan or split. Fix these implementation bugs: - hold.py:133 root-case fail-open (CRITICAL, reproduced 3/3 with lanes=2): `key not in self._everyone` lets every root-naming Do excuse the others, so with two of them a forged COMPLETE bundle is drafted and published. Excuse only the bundle's own Do (hold `key` whenever some OTHER Do named the root). A root naming that arrives after `_said_root` must also print hold lines for, and prune, the bundles it newly holds. Add a lanes=2 root-case cell. - Never re-drive a bundle in this run once its Do named a sibling or the root. In-place pruning changes the wave's length, so the no-progress check (flow.py ~4220/~4280) reads it as progress and relaunches A's forging builder, which writes into B again. Make the test fixture plant DIFFERENT bytes on each launch, and drop the builder-frame exemption from (Z): only #1038's walk frames are exempt. - Keep A's refusal effective to the end of the run: a later successful beat must not lower the exit code (cli.py:800 inputs). - publish.py:1167/:1292 base guards (#411/#927) must fail closed while the run holds any bundle (refuse and name the hold, without reading B), not skip held bundles. - hold.py report (:212/:329): `holds` and the stderr lines must cover EVERY held key, including the begin() fallback and a later root naming, not only _named|_held|_begun. - The end-of-run conflict report (_report_conflict_holds -> _own_prereqs, flow.py ~5073) must not read a held bundle's brief. - The automatic end-of-run sweep must not clean or remove a lane worktree still owned by a held bundle (sweep.py:341); leave it for an explicit `pdca sweep`. - P3: remove _driving entries by identity, not equality (hold.py:474); avoid the duplicate realpath in Run.cause (hold.py:142-144).
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human decision (2026-12-14, attempt 8): iterate-do with targeted bug fixes. Keep the v8 design: the hold.py single choke point is right, and the flow.py delta (+55/-11) is well under budget. Do not re-plan or split. Fix these implementation bugs:
  - hold.py:133 root-case fail-open (CRITICAL, reproduced 3/3 with lanes=2): `key not in self._everyone` lets every root-naming Do excuse the others, so with two of them a forged COMPLETE bundle is drafted and published. Excuse only the bundle's own Do (hold `key` whenever some OTHER Do named the root). A root naming that arrives after `_said_root` must also print hold lines for, and prune, the bundles it newly holds. Add a lanes=2 root-case cell.
  - Never re-drive a bundle in this run once its Do named a sibling or the root. In-place pruning changes the wave's length, so the no-progress check (flow.py ~4220/~4280) reads it as progress and relaunches A's forging builder, which writes into B again. Make the test fixture plant DIFFERENT bytes on each launch, and drop the builder-frame exemption from (Z): only #1038's walk frames are exempt.
  - Keep A's refusal effective to the end of the run: a later successful beat must not lower the exit code (cli.py:800 inputs).
  - publish.py:1167/:1292 base guards (#411/#927) must fail closed while the run holds any bundle (refuse and name the hold, without reading B), not skip held bundles.
  - hold.py report (:212/:329): `holds` and the stderr lines must cover EVERY held key, including the begin() fallback and a later root naming, not only _named|_held|_begun.
  - The end-of-run conflict report (_report_conflict_holds -> _own_prereqs, flow.py ~5073) must not read a held bundle's brief.
  - The automatic end-of-run sweep must not clean or remove a lane worktree still owned by a held bundle (sweep.py:341); leave it for an explicit `pdca sweep`.
  - P3: remove _driving entries by identity, not equality (hold.py:474); avoid the duplicate realpath in Run.cause (hold.py:142-144).
- Full previous attempt preserved in `iteration-v8/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 9 — carry-forward (from the previous attempt)
- Sign-off rationale: Human decision (2026-12-14, attempt 9): iterate-do. Keep the hold.py choke-point design (flow.py +55/-13 is well under budget). Do not re-plan or split. Why rejected: B itself is held correctly (47/47 cells), but the dependent/partner half of the hold is a one-time snapshot taken when B is named, not a rule enforced by construction. Run.begin() returns early unless a new naming arrived (`self._begins == self._news`), and _close only walks _ahead() (the current and later waves). So bundles that join the schedule after the naming, earlier-wave accepted dependents and root-case members outside the requested ids all escape. Reproduced: a split child adopted after the naming with `Conflicts with: <B>` built and published unheld. What to change: - MUST: decide the dependent/partner hold when asked (hold.held(d) / Run.cause), from the edges the run scheduled with, not from a set stored at naming time. Do not fix it by re-running _close at split adoption (that is one more call site). Cover: bundles adopted after the naming (item 3), dependents accepted in an earlier wave that would otherwise go into later stack folds (item 4), and root-case bundles outside the requested ids, each with a hold line and a `holds` entry (item 5). Add cells: split child adopted after the naming with `Conflicts with: B`, one with `Depends on: B` / `Stacks on: B`, and a dependent accepted in an earlier wave. - MUST: hold.py _close — when a named key is outside the run (`n not in self._edges`), treat its partner set as empty, not unknown. Today every bundle ahead is held "with" an out-of-run named prerequisite, and its hold line is false. Keep None = unknown only for a scheduled bundle whose brief did not read. Add an unrelated wave-1 bundle to cell (j) and assert it is built and published. - MUST: cli._report_single / _report_entry (cli.py:808-820) must not open a held bundle's files. It currently prints a planted SUMMARY §6 item from a held bundle. Arm the (Z) audit around the CLI reporter in a cell. - SHOULD: end-of-run conflict advice (integrate.py:3089) must use scheduled edges, not whether a held bundle's brief exists.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human decision (2026-12-14, attempt 9): iterate-do. Keep the hold.py choke-point design (flow.py +55/-13 is well under budget). Do not re-plan or split.
  Why rejected: B itself is held correctly (47/47 cells), but the dependent/partner half of the hold is a one-time snapshot taken when B is named, not a rule enforced by construction. Run.begin() returns early unless a new naming arrived (`self._begins == self._news`), and _close only walks _ahead() (the current and later waves). So bundles that join the schedule after the naming, earlier-wave accepted dependents and root-case members outside the requested ids all escape. Reproduced: a split child adopted after the naming with `Conflicts with: <B>` built and published unheld.
  What to change:
  - MUST: decide the dependent/partner hold when asked (hold.held(d) / Run.cause), from the edges the run scheduled with, not from a set stored at naming time. Do not fix it by re-running _close at split adoption (that is one more call site). Cover: bundles adopted after the naming (item 3), dependents accepted in an earlier wave that would otherwise go into later stack folds (item 4), and root-case bundles outside the requested ids, each with a hold line and a `holds` entry (item 5). Add cells: split child adopted after the naming with `Conflicts with: B`, one with `Depends on: B` / `Stacks on: B`, and a dependent accepted in an earlier wave.
  - MUST: hold.py _close — when a named key is outside the run (`n not in self._edges`), treat its partner set as empty, not unknown. Today every bundle ahead is held "with" an out-of-run named prerequisite, and its hold line is false. Keep None = unknown only for a scheduled bundle whose brief did not read. Add an unrelated wave-1 bundle to cell (j) and assert it is built and published.
  - MUST: cli._report_single / _report_entry (cli.py:808-820) must not open a held bundle's files. It currently prints a planted SUMMARY §6 item from a held bundle. Arm the (Z) audit around the CLI reporter in a cell.
  - SHOULD: end-of-run conflict advice (integrate.py:3089) must use scheduled edges, not whether a held bundle's brief exists.
- Full previous attempt preserved in `iteration-v9/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
