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
  `origin/main` bb9d9ec) prints one stderr line per changed bundle, saying "Its state
  must not be trusted", and returns those paths. If the root could not be checked, it
  returns the bundle root itself (`:7046-7052`). The paths reach only a local refusal
  string (`_siblings_said`, `:7091-7096`, used at `:7605-7612` and in the `_RetryHalt`
  handler at `:7548-7560`). `DoRefused` (`:3305-3312`) carries only the printed line. When
  the builder raises or returns a failure after planting, the names are lost:
  `redirects` is set in the `finally` at `:7541`, and the builder's own error goes on
  through `:7590-7600` or `raise err` at `:7642`. Nothing in `flow.py`, `driver.py` or
  `publish.py` reads the names.

  Nothing in a named bundle is undone (docs/04-do.md:1045-1047). The run therefore goes
  on reading the forged files as the bundle's state, at every step that reads it:
  - **Build:** `_drive_wave` builds the bundle (`flow.py:4192`).
  - **Auto-iterate:** it auto-iterates it (`:4201-4205`).
  - **Settle:** it settles its gate rows (`:4213-4226`).
  - **Sign-off:** it applies a sign-off decision planted in it (`:4264-4270`), offers it
    to a sign-off session (`:4230-4232`, `:4271-4277`) and records the outcome into its
    §9 (`:4284-4286`).
  - **Same-wave check:** it counts it as an accepted sibling in another bundle's
    same-wave accept check (`_same_wave_siblings`, `:330-345`).
  - **Split adoption:** it adopts split children from a lineage record planted in it
    (`:4873`), and it names those children at the end of the run (`:5029`).
  - **Publish:** it drafts and T4-gates its texts (`:4892-4903`) and publishes it
    (`:4909`, `publish.publish` checks only `state.state(d) == COMPLETE`,
    `publish.py:158-163`).
  - **Fold/merge:** it folds or merges it as accepted work (`:4916-4986`).
  - **Act:** it hands its SUMMARY to Act as a frozen cycle (`:5022-5024`,
    `act.frozen_bundles`, `act.py:87-94`).

  The result is a draft PR, and possibly a recorded human accept, for work no Do built,
  no gate ran on and no human knowingly accepted. That is ADR-0017 `sev:critical`
  ("unevidenced sign-off").
- **Success criterion:** From the moment the Do of bundle A, run by a `flow` run, names
  bundle B as changed (or names the bundle root as not checked), that run **drives B no
  further, takes no decision from B's files, writes nothing into B, and publishes,
  drafts, folds or merges nothing of B**. It holds B with a stderr line, keeps B out of
  every later decision about other bundles, and holds B's in-run dependents and
  `Conflicts with` partners. Concretely:

  B is never passed to:
  - `_build_all`/`_advance_one`
  - `_maybe_auto_iterate`
  - `driver.settle`
  - `_apply_recorded_decision`/`_apply_decision`
  - `leaves.run_signoff_batch`
  - `publish.draft_texts`/the publisher leaf
  - `publish.publish`
  - a stack fold/merge-mode merge

  B is never counted as an accepted sibling. B's lineage record adopts no child and
  names none. B does not trigger Act. With `[driver].lanes = 1`, B's files (every byte
  under B) are the same at the end of the run as when A's builder finished. With
  `lanes > 1`, one write is allowed: a Do of B that was already running in another lane
  when A's Do ended is not stopped. That happens in the same pooled beat round,
  `flow.py:996-1024`. That Do's copy-in (`leaves.py:7600-7625`) may still write into
  B. The run uses nothing it wrote: B is held from the naming on, exactly as above, and
  every other byte-identical rule still applies. The `holds` map the run fills names B
  and each bundle held because of it.

  The run prints one stderr hold line for B. That line contains:
  - B's id;
  - who named it (A's id, or "not checked" for the root case);
  - the words `must not be trusted`;
  - the words `this run only`;
  - the step `pdca publish <B-id>`, with the warning to check B by hand before running it;
  - what a later run actually does: a later `pdca flow` skips B as already complete
    (with publishing on, an explicit-id re-run may name it as having no PR and advise
    `pdca publish`, without knowing about this hold), and `pdca publish <B-id>` will
    publish it, because both read only B's files.

  A new test file, `template/tests/test_flow_forged_sibling_publish.py`, drives
  `flow.flow_ids` offline under the stub publisher, unless a cell says otherwise. A's Do
  is a faked unconfined builder (the `generic` family). Every cell runs with
  `[driver].lanes = 1` unless it says otherwise. The criterion holds only when
  **every** required cell below passes:
  - **(a) Refused at copy-in, B in the same wave (primary).** A plants a forged COMPLETE
    set into B. B is not passed to `publish.publish` or `publish.draft_texts`. The hold
    line appears with every element above. B is in `holds`. B's file tree is
    byte-identical from the end of A's builder to the end of the run.
  - **(b) Refused before a retry (`_RetryHalt`).** A's first attempt plants into B, and no
    retry is spawned. B is held as in (a).
  - **(c) The builder failed after planting.** One sub-cell raises and one returns a
    failure. B is held as in (a) in both. This needs the names to reach the run on those
    paths: it cannot go green from a `flow.py` filter alone.
  - **(d) The root was named "not checked".** Every bundle under the root is treated as
    named: pushed or not, in the run or not. Every in-run bundle is under the root, so
    from the naming on the run builds, decides, publishes, drafts, folds and merges
    nothing further. A bundle already pushed in an earlier wave follows (k)'s rule: the
    push stands, and the bundle goes into no later fold. An out-of-run prerequisite (as in
    (j)) is named too. Each held bundle appears in `holds` and on stderr with the reason
    "not checked". Use the root fixtures of `WhatCannotBeCheckedAfterwards`. Sub-cell: B
    is pushed in wave 0, A's Do in wave 1 names the root, and wave 2 has a dependent of
    B. B goes into no later fold, and the dependent is not built.
  - **(e) B in a later wave** (a `Conflicts with` partner of A). B is not built and not
    published when its wave comes. The hold line appears.
  - **(f) A dependent of B is held.** C declares `Depends on: B`. C's Do never runs, C is
    not published, and stderr names C as held because of B. This must hold under the stub
    publisher: the hold may not be gated on `not dry`, unlike `held_unpushed` (#593,
    `flow.py:4936`, `:4962`). Edge sub-cells: one for each dependency field that
    `waves.declared_deps` combines (`waves.py:54-63`): `Depends on`,
    `Depends on (merged)` and `Stacks on`. Each holds C. Partner sub-cell: a
    `Conflicts with` partner of B is held too, **even when A rewrote B's brief to drop
    that edge**. The run uses the edges it scheduled with, not B's brief as re-read. The
    hold follows every dependency edge the run's wave schedule was built from. It is not
    built from a hand-picked subset of field names.
  - **(h) Driven no further in its own wave.** B is in A's wave. The `_drive_wave` pass
    that follows A's Do must not act on B, one sub-cell per step:
    - **(h1) Build:** A rewrites B's brief while B is still PLANNED. B's Do is never
      spawned, in that pass or any later pass. If A deletes B's brief, B is not handed to
      the planner either.
    - **(h2) Auto-iterate:** `cfg.auto_iterate` is on, and A plants a SUMMARY that reads
      AWAITING_SIGNOFF with implementation-only findings. B is not auto-iterated.
    - **(h3) Settle:** A plants `pending` settled gate rows. `driver.settle` is not run on
      B.
    - **(h4) Sign-off offer:** A plants an AWAITING_SIGNOFF set. B is in no
      `run_signoff_batch` chunk.
    - **(h5) Recorded decision:** A plants a `signoff-decision` of `accept`, and in a
      second sub-cell `iterate-plan`. Neither is applied, B is not archived, and B's §9 is
      unchanged.
    - **(h6) Same-wave accept check:** publisher in command mode, stack mode, a
      non-final wave. A plants into B a patch overlapping D's patch. D, built cleanly in
      the same wave, is accepted with no same-wave refusal row, because B is not an
      accepted sibling.
    - **(h7) Split adoption:** A plants a split close marker and a lineage naming
      children into B. No child is adopted, and no end-of-run line says
      "drive them with `pdca flow …`" from B's record. A named bundle that is itself a
      split child is not adopted or walked through.

    In every (h) sub-cell, B's tree is unchanged from the end of A's builder, as in (a).
  - **(i) An unreadable named brief does not abort the run.** A forges B and writes
    undecodable bytes into `results/issue_B/brief.md`. In a second sub-cell, A replaces
    that brief with a directory. Under the fix the run completes: a later-wave bundle C
    that is not related to B is still built and published, and the end-of-run report and
    `holds` are written. The run reads no named bundle's brief after naming. If a read is
    unavoidable, an unreadable one holds fail-closed and never raises out of `flow_ids`.
    (Pre-fix the run does not crash here; the v4 attempt introduced the crash. So this
    cell is green in both phases by design, as a regression guard.)
  - **(j) A named prerequisite outside the run.** The run is `flow_ids([A, C])`. B
    (`issue_B`) is COMPLETE before the run and not in it. There are three sub-cells, one
    per field: C declares `Depends on: B`, then `Depends on (merged): B`, then
    `Stacks on: B`. Each sub-cell also declares `Conflicts with: A`, so C lands in
    wave 1. A rewrites B, and #1038 names B. C is not built and not published, and stderr
    names C as held because of B. For `Depends on` and `Depends on (merged)`, this applies
    to an active or an archived `completed/issue_B` prerequisite (`waves.py:132-137`). A
    `Stacks on` parent must be active. The cell runs in `stack` wave mode: under `none`,
    an out-of-run edge goes to `flow._runnable` instead (`waves.py:128-129`).
  - **(k) Pushed in an earlier wave, named later.** B is accepted and pushed in wave 0.
    A, in wave 1, plants into B (for example its `publish.json`). B is not handed to any
    later wave's stack fold. B's wave-2 dependent is held. B's earlier push stands: it is
    not reverted, and the hold line says so.
  - **(l) No Act over a held bundle.** `do_act` is on, and the cadence says Act is due.
    A's Do names B. The run does not call `leaves.run_act`. It prints one line saying
    Act was not run because this run holds a Do-named bundle, and that `pdca act` can be
    run once it is checked.
  - **(g) Control: built by the run.** A's builder stays inside its own bundle. B' is a
    PLANNED bundle in the same wave. The run builds it with its own clean faked builder,
    Check runs, and the stub sign-off accepts it, so B' reaches COMPLETE inside the run.
    B' is drafted and published as today, gets no hold line and is not in `holds`. Act
    still runs when due. The fix must tell B and B' apart only by whether a Do of this
    run named the bundle, never by how its files look or how they got there. The control
    must not be planted before the run: `flow_ids` skips an already-COMPLETE bundle as
    terminal (`flow.py:5373-5382`), so that control would prove nothing.
- **Falsifiability:** RED is reproducible offline on the C4 gate (`run-verify.sh`: it
  reverts the production hunks and keeps the new test module, run from `template/`
  with `PYTHONPATH=src`). For the v4 cells, red was established by execution, not only
  by code reading. Attempt v4's module of the same name ran 29 FAIL / 1 pass on the
  reverted tree and 30/30 green with the fix
  (`results/issue_1127/iteration-v4/gate-logs/C4-verify.log`). That module had no
  cells (h1)-(h7), (i), (j), (k) or (l), and none of the new edge or root sub-cells in
  (d), (f) and (j). Their red is argued from the code, not yet shown. The C4 gate must
  show each one going red. This matters most for (h6), (k) and (l), which fake
  command-mode publish, the fold and the Act trigger offline. A new cell that is green on
  the reverted tree, other than (g) and (i), is a §6 item. With the fix reverted, nothing
  reads the names, so:
  - B is built, signed off, published and folded;
  - C (f, j) is built;
  - Act runs (l);
  - the same-wave check counts B (h6).

  Each assertion goes red substantively. Cells (g) and (i) are green in both phases by
  design.

  The module must import ONLY symbols that exist on `main`. Reach anything new through
  `getattr`, as `test_unconfined_sibling_bundles.py:61` does for `DoRefused`. Otherwise
  the red leg fails to IMPORT and the gate reports `PDCA-UNVERIFIABLE` instead of red.
  For (h6) and (k), the publisher in command mode must still be faked offline: record
  `publish.publish` and the fold, as the v4 module's `_Run` fixture did. No host and no
  push are needed. If a cell cannot reach its step offline, that is a §6 item, not a
  reason to weaken the assertion.
- **Invariant to restore:** In a flow run, every decision the run takes about a bundle
  (build it, iterate it, settle it, offer or apply its sign-off, count it as accepted,
  adopt its children, publish/fold/merge it, feed it to Act) rests on evidence that run
  can vouch for. Once a Do of the run reports bundle B as changed by an unconfined
  builder, or reports B's root as not checked, B's files are no longer evidence for that
  run. No later step of the run reads them as input to a decision, and no step writes
  into B. B and everything that would build on it (in-run dependents and partners, by
  the edges the run scheduled with) are held, with the reason.

  Source: #1038's own contract ("Its state must not be trusted: check it by hand",
  `leaves.py:7083-7087`; docs/04-do.md:987-1001, :1045-1047), and the STOP discipline
  (CLAUDE.md "Check sign-off (human) — not the model's to perform": a sign-off and a
  draft PR follow only from evidence a human accepted).

  Self-test: this cannot be met by guarding `publish.publish`, or by guarding any single
  loop. It is a property of the whole run past the naming. That is why the criterion
  lists every reader, and the fail-closed rule below covers the ones not listed.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** Independent of 1181 and 1182, which touch only `doctor.py` /
  `test_doctor.py`: no shared files, so no `Conflicts with`. Main only: the #1038 refusal
  this builds on is in `main` and `release/0.60`, not `release/0.59`, so the defect does
  not reproduce on v0.59.1 (INTEGRATION §2). It is not a candidate regression. One slice,
  by the human's decision at the v4 sign-off (2026-12-13), which overrode the size
  backstop's split recommendation.
- **Surfaces:** data
- **Difficulty:** high — crosses `leaves.py` (the names must reach the run on every way
  a Do ends) and `flow.py`'s whole wave driver: `_drive_wave`'s loops, the
  `_same_wave_siblings` check, split adoption and the stranded-children report,
  `_runnable`'s holds (including out-of-run prerequisites), the draft/T4 pre-pass,
  publish, the fold/merge boundary and the Act trigger, under lane threads. A reviewer
  must hold all of them in view.
- **Scope:** Make a flow run, from the moment one of its Dos names a bundle (#1038) or
  names the root as not checked, treat every bundle under that name as untrusted for the
  rest of the run. The run drives it no further, takes no decision from its files and
  writes nothing into it. It does not publish, draft, fold or merge it, adopts no child
  from it, does not count it as an accepted sibling, and runs no Act while holding it. It
  holds its in-run dependents and partners, including the dependents of a named
  prerequisite that is not in the run. Each hold is named on stderr and in `holds`. Add
  the test file. Amend the #1038 limits text in `docs/04-do.md` (around `:1045-1047`).
  The amendment says:
  - a flow run holds such a bundle from everything above for that run only;
  - nothing on disk records the hold;
  - a later `pdca flow` skips the bundle as complete (and may advise `pdca publish` for
    a missing PR);
  - `pdca publish <id>` will publish it, so it must be checked by hand first;
  - the run does not run Act while it holds such a bundle. A later `pdca act`, or a
    later run's due Act, still reads it as a frozen cycle if it reads COMPLETE
    (`act.frozen_bundles`, `act.py:87-94`), so it must be checked by hand before then
    too.
  / out of scope:
  - Refusing the copy-in of a Do already running in another lane when the naming lands
    (`lanes > 1`). That needs a thread-safe name check inside `leaves.py` copy-in. Its
    write is allowed. The run still holds the bundle and uses nothing from that write.
  - Keeping a later `pdca act` from reading a held bundle (no persisted hold; see below).
  - Undoing or rewriting anything in a named bundle (#1038's rule).
  - Persisting the hold across runs: a marker would have to live outside B. The human may
    file a follow-up; it relates to #854 / #909 (evidence provenance).
  - Un-pushing work a bundle already pushed in an earlier wave: that push stands, and
    only later folds leave it out (cell k).
  - The single-bundle library `flow.flow()` (`flow.py:861-935`): it publishes only the
    bundle it built, and that Do was refused.
  - Changing what `_siblings_changed` detects.
  - The end-of-run footprint sweep (`_sweep_quietly`, `flow.py:1059`). It decides no
    bundle's disposition, never raises, and removes only worktrees the harness owns
    (`sweep.py:30`, `:92`, `:235`).
  - The end-of-run `results` map. It keeps reporting B's on-disk state, with the hold in
    `holds` beside it.
- **Cases:**
  - How A's Do ended:
    - (i) refused at copy-in (`leaves.py:7600-7625`): cell (a);
    - (ii) refused before a retry (`_RetryHalt`, `:7476-7486`, `:7543-7560`): cell (b);
    - (iii) raised, or returned failure, after planting (`:7590-7600`, `:7642`): cell (c).
  - What was named:
    - one active bundle `issue_X`: cells (a)-(l);
    - an archived `completed/issue_X`: terminal and never driven, but held as a
      prerequisite, cell (j);
    - the bundle root as "not checked" (`leaves.py:7046-7052`): every bundle under it,
      pushed or not, in the run or not, is treated as named, cell (d).
  - Where B sits relative to the run:
    - same wave as A: (a), (h);
    - a later wave: (e);
    - an earlier wave, already pushed: (k);
    - an earlier wave, accepted and not pushed (its texts failed draft/T4): held like
      (a), and the run's earlier "fix and run `pdca publish`" line is superseded by the
      hold line;
    - outside the run, as a prerequisite: (j);
    - outside the run, as no one's prerequisite: nothing to do, since the run never
      reads it.
  - B's state as A left it:
    - PLANNED with a rewritten or deleted brief: (h1);
    - AWAITING_SIGNOFF: (h2)-(h5);
    - COMPLETE: (a);
    - COMPLETE as a split: (h7);
    - an unreadable or directory brief: (i).
  - Wave modes:
    - `stack`: B is never folded (a, k);
    - `merge`: B is never readied or merged;
    - `none`: B gets no PR, and the end-of-run no-PR check does not replace the hold
      reason with a "no-pr" one.
  - `--no-publish`: nothing is published anyway. The hold line still names B, and (h)
    still applies.
  - `[driver].lanes` > 1: another lane's own legitimate write is named by #1038 too
    (docs/04-do.md:1048-1053). That bundle is held as well: an accepted fail-closed
    outcome. The names must be safe to record from lane threads. If B's own Do is already
    running in another lane when A's Do ends, it finishes, and its copy-in may write
    into B. The run takes nothing from that Do: B is not driven past it, and it is not
    signed off, counted, published or folded. The byte-identical clause applies only to
    `lanes = 1`. A `lanes = 2` cell is wanted, not required.
  - The forging Do's own bundle A: refused as today, not COMPLETE, not published.
  - **Fail-closed rule:** any step of the run not listed here that would read a named
    bundle's files to decide something, or would write into it, must not do so. When it
    is unclear whether a bundle is under a named path, treat it as named. Never publish,
    accept or drive a bundle on a read the run cannot vouch for, and never let one
    bundle's hold raise out of the run.
- **Repro instruction:** On `origin/main` (bb9d9ec), offline. Make an instance with two
  PLANNED bundles, `issue_1` and `issue_2`, in one wave (no edge). Use `[leaves.builder]`
  in command mode with the `generic` family (unconfined), and stub the publisher.

  Fake A's builder as in `test_unconfined_sibling_bundles.py` (`_Fake`, `:237`). It
  writes its own outputs and also plants into `results/issue_2/` a `patch.diff`, a
  passing `check-gates.json` and an accepted `SUMMARY.md` (`GATES_PASS` / `ACCEPTED`,
  `:62-63`). Run `flow.flow_ids(cfg, ["1", "2"], …)` with `[driver].lanes = 1`.

  Observe that A's Do is refused with "must not be trusted" naming `issue_2`, and that
  `publish.publish(cfg, "2", dry_run=True, …)` is still called. Variant: plant a SUMMARY
  that reads AWAITING_SIGNOFF instead, and observe `run_signoff_batch` receiving
  `issue_2`. Run from `template/`:
  `PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish`.
- **External dependencies:** none
- **Test file:** template/tests/test_flow_forged_sibling_publish.py (new file; the C4 gate reverts production hunks and keeps it; import only `main` symbols)
- **Citations expected:** Do must cite path:line on `origin/main` for every change.
  Peer callsites to mirror:
  - **Holds:** the hold of an accepted bundle that pushed no branch (`held_unpushed`,
    `flow.py:4936-4950` merge mode, `:4962-4969` stack mode), and how `_runnable` holds
    its dependents and partners through `held=` / `unpushed=` / `conflicts=`
    (`flow.py:4756-4772`; `_runnable` at `:1130`). A Do-named bundle is held with the
    same reach and its own reason, in dry runs too. The partner edges come from the
    run's scheduled conflict map, not a fresh read of the named bundle's brief. The
    dependency edges are the ones `waves.declared_deps` (`waves.py:54-63`) gave the
    schedule, all three fields.
  - **Fixture to reuse:** `template/tests/test_unconfined_sibling_bundles.py`
    (`REFUSED` via `getattr` `:61`, `GATES_PASS` / `ACCEPTED` `:62-63`, `_Fake` / `_Case`
    `:237-259`, `BeforeARetry` `:671`, `AFailedBuilderThatPlanted` `:710`).
- **Prior-art check (triage cycles):** By path, on `origin/main` bb9d9ec after fetch,
  2026-12-13 (unchanged since the v4 brief: `git log bb9d9ec..origin/main` is empty for
  `flow.py`, `leaves.py`, `publish.py`, `waves.py`, `act.py`, `docs/04-do.md`):
  - **Merged history:** `git log -- template/src/pdca_harness/flow.py` latest b24e05b,
    2bd8427, 9cf278e, b6c5a88, b2ee671, bbf13e3, none touching Do-named siblings.
    `leaves.py`: c63271a, 36cdf3a, b24e05b. #1038 is 90cac18 (#1125): it introduced the
    names and left this follow-up.
  - **Open PRs** touching `flow.py` / `leaves.py` / `publish.py` / `waves.py` / `act.py` /
    `docs/04-do.md`: none.
  - **Closed-unmerged PRs** touching them: #1088, #983, #975, #967 (and older #649/#648/
    #639/#638, #600/#599/#598). None hold a Do-named sibling.
  - **Issues:** #854 (open, evidence provenance: broader, the home for a persisted hold),
    #909 (open, gate-run-only evidence), #1038 / #908 / #920 / #976 (closed, Do's own
    bundle).
  - **Own prior attempts:** iteration-v1 through v4 of this bundle. v4 closed every
    loop-level finding it was given, but (1) made `waves.conflict_map` run
    unconditionally at wave start, so a garbled named brief crashed the run (now cell i),
    and (2) left cells (j), (k), (l) open. Do not repeat (1).
- **Supersedes:** none. This extends #1038 and does not reverse it. docs/04-do.md:1045-1047
  ("Nothing is undone … a forged one can still read `COMPLETE`. Check each bundle named
  that way by hand") stays true, and is amended in this patch with the run's hold and
  what a later run does.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

## Re-plan record (iterate-plan from attempt 4, sign-off 2026-12-13)

What changed from the v4 brief, per the human's sign-off. This record is for the
reader; the fields above are binding.

1. **"Drive no further in its wave" is now in the criterion,** with one cell per
   `_drive_wave` step (h1-h7) and a byte-identical-tree assertion on B that covers every
   writer. Check should no longer find the next loop one round at a time: an unlisted
   reader falls under the fail-closed rule.
2. **The rerun warning is corrected against main.** A later `pdca flow` does not publish
   B: `flow_ids` skips it as terminal (`flow.py:5373-5382`, and may hold it "no-pr" via
   `_check_no_pr`, advising `pdca publish`), and the CSV/resume sweep excludes COMPLETE
   (`flow.py:5187`). The real exposure is `pdca publish <B>` and that advice. The control
   (g) is now built by the run itself, not planted before the CLI's terminal filter.
3. **Cell (i) is added:** an unreadable or directory brief in a named bundle must not
   abort the run.
4. **The three open edges are decided in scope,** as cells (j) out-of-run prerequisite,
   (k) pushed earlier and named later, and (l) Act. Each uses the same hold machinery and
   is small next to the rest. The human confirmed this at Plan on 2026-12-13.
   Persistence across runs stays out of scope; any follow-up is the human's call.

## Plan-review response (revision pass, 2026-12-14)

Plan-review response: lanes > 1 and the byte-identical clause. Took option (1). The
clause now holds only under `lanes = 1`. Under `lanes > 1`, a Do of B already running in
another lane finishes, and its copy-in may write into B. The run uses nothing from that
write. Refusing that copy-in is now listed as out of scope. Option (2) would add a
thread-safe check inside `leaves.py` copy-in to a slice that is already `high`. Checked
against `flow.py:994-1024` and `leaves.py:7600-7625` at bb9d9ec.

Plan-review response: cell (d) against (k). Revised (d): every bundle under the root is
treated as named, pushed or not, in the run or not. An earlier push follows (k)'s rule:
it stands, and the bundle goes into no later fold. A pushed-then-root-named sub-cell is
added.

Plan-review response: edge kinds. `Depends on (merged)` sub-cells are added to (f) and
(j). (f) now states that the hold follows every edge `waves.declared_deps` gave the
schedule (`waves.py:54-63`: `Depends on`, `Depends on (merged)`, `Stacks on`). (j)'s
`stack` wave mode, the default (`config.py:391`), is now stated.

Plan-review response: Falsifiability. Reworded. Execution showed red for the v4 cells
only. The new cells' red is argued from the code, and the C4 gate must show it,
especially for (h6), (k) and (l). A new cell that is green on the reverted tree is a §6
item.

Plan-review response: scope wider than the tracker's ask. The scope stands; the human
confirmed it at the v4 sign-off and at Plan on 2026-12-13. The finding was right that Act
suppression does not close the exposure. The `docs/04-do.md` amendment now also says
that a later `pdca act` or due Act still reads a held bundle through
`act.frozen_bundles` (`act.py:87-94`). Keeping Act from reading it is now listed as out
of scope, together with persistence. Sign-off should weigh this scope.

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 4): rebuilding for the implementation-level findings — **A finished id the operator names gets no Do-named hold.** Where: `template/src/pdca_harness/flow.py:4964`, `template/src/pdca_harness/flow.py:4304`, `template/src/pdca_harness/flow.py:5774-5779`, `template/src/pdca_harness/flow.py:5819`.; **The late-rewrite guard (#695) now fails open for a held bundle the run already folded.** Where: `template/src/pdca_harness/flow.py:5439`, `template/src/pdca_harness/integrate.py:1711`.; **Several production hunks have no test that can fail.** The rubric says "a test must be able to fail". I reverted each hunk alone on the patched tree; every result below left the module at 33/33 green:; **Cell (d): an out-of-run prerequisite under a root named "not checked" never reaches `holds` or stderr.** `_Holding._now` builds its result only from the run's own members (`template/src/pdca_harness/flow.py:4304`: `for n in sorted({d.name for d in self.members})`). Its result feeds both `reasons()`, which fills `holds`, and the one-time hold line. An out-of-run bundle covered by the root naming is therefore held internally: `_held_name` returns True through `_naming` at `flow.py:4362-4371`, and its dependents are held. But it never appears in `holds` and never gets its own "not checked" line. The brief's cell (d) asks for both: "An out-of-run prerequisite (as in (j)) is named too. Each held bundle appears in `holds` and on stderr with the reason 'not checked'". The test does not check this. `template/tests/test_flow_forged_sibling_publish.py:461` only asserts `self._unchanged(_n("90"), err)` and never `holds.get("90") == "not checked"` or a hold line for `issue_90`. So the cell cannot fail on this gap. Fix options: report each covered non-member that appears as an endpoint of a recorded edge in `_now`/`reasons`, and add the two assertions. Or, if that is not intended, amend the criterion.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 6 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 5): rebuilding for the implementation-level findings — **With `lanes = 1`, the run relaunches A's forging builder, which writes into B again after B is held.**; **A bundle's hold line is never upgraded, so a bundle first held as a dependent and then forged directly gets no named-bundle line.**; **Five `live()` hunks in `_drive_wave` have no test that can fail.** The rubric's "Tests CI does not run" class says "a test must be able to fail". On the patched tree I changed each of these back to `wave`, one at a time, and the module stayed 39/39 green each time:. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v6/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 7 — carry-forward (from the previous attempt)
- Sign-off rationale: Human decision (2026-12-14, attempt 7): re-plan as ONE slice — do NOT split (overrides the size backstop's split recommendation again). Why rejected: the fix is correct for the critical case (gates pass, 43/46 red→46/46 green, no P0/P1), but the DESIGN leaks. The hold is enforced as ~40 per-call-site filters scattered across flow.py (`live()`, `holding.live()`, `_held_now`), a denylist of readers. Every round Check found one more path still reaching the held bundle (round 7: an in-flight Check/assembly write under lanes>1 at flow.py:1044/driver.py:131, and stack rerun advice re-reading a held brief at flow.py:1471/:2035 whose IsADirectoryError aborts the wave). The brief's fail-closed rule is only as complete as the list of filters, and any future flow.py change can silently reopen it. That is why the patch grew 47→141 KB across 7 attempts. What to change in the brief: - Require the hold to be enforced at ONE choke point, not per call site: e.g. a single guarded accessor / gate through which the run reads state, briefs and decisions of a bundle and writes into it (state.state, brief reads, driver.advance / settle / signoff record, assemble writes, publish/draft/fold), which refuses (fail closed, never raises out of flow_ids) once the bundle is held. Call sites should not each re-check; a new reader added later must be held by construction. - Keep the success criterion cells (a)-(l), (g) control unchanged in intent; add cells for the two round-7 leaks (in-flight Check/assembly write with lanes=2 mixed-state overlap; stack rerun advice over a held directory brief) and one where the named bundle sorts BEFORE the naming Do (kills the untested flow.py:4684 hunk; every current cell has A sort first). - Prefer replacing the Config-attached callback (cfg.do_named, init=False) with an explicit run-scoped object passed to the choke point, or state why the callback stays; make the hold query side-effect free (hold lines printed at naming/transition time, not from inside holds()/_now()). - Make _Holding.rests_on fail closed like the other queries. - Decide in the brief: a bundle pushed earlier then named — "unchecked"/rc 1 (current) vs hold/rc 3; and whether the end-of-run sweep change is in scope (brief currently lists it out of scope, fail-closed rule covers it). - Aim for a smaller patch: a central gate should remove most of the scattered filters, not add to them.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Human decision (2026-12-14, attempt 7): re-plan as ONE slice — do NOT split (overrides the size backstop's split recommendation again).
  Why rejected: the fix is correct for the critical case (gates pass, 43/46 red→46/46 green, no P0/P1), but the DESIGN leaks. The hold is
  enforced as ~40 per-call-site filters scattered across flow.py (`live()`, `holding.live()`, `_held_now`), a denylist of readers. Every
  round Check found one more path still reaching the held bundle (round 7: an in-flight Check/assembly write under lanes>1 at
  flow.py:1044/driver.py:131, and stack rerun advice re-reading a held brief at flow.py:1471/:2035 whose IsADirectoryError aborts the
  wave). The brief's fail-closed rule is only as complete as the list of filters, and any future flow.py change can silently reopen it.
  That is why the patch grew 47→141 KB across 7 attempts.
  What to change in the brief:
  - Require the hold to be enforced at ONE choke point, not per call site: e.g. a single guarded accessor / gate through which the run
    reads state, briefs and decisions of a bundle and writes into it (state.state, brief reads, driver.advance / settle / signoff record,
    assemble writes, publish/draft/fold), which refuses (fail closed, never raises out of flow_ids) once the bundle is held. Call sites
    should not each re-check; a new reader added later must be held by construction.
  - Keep the success criterion cells (a)-(l), (g) control unchanged in intent; add cells for the two round-7 leaks (in-flight
    Check/assembly write with lanes=2 mixed-state overlap; stack rerun advice over a held directory brief) and one where the named bundle
    sorts BEFORE the naming Do (kills the untested flow.py:4684 hunk; every current cell has A sort first).
  - Prefer replacing the Config-attached callback (cfg.do_named, init=False) with an explicit run-scoped object passed to the choke
    point, or state why the callback stays; make the hold query side-effect free (hold lines printed at naming/transition time, not
    from inside holds()/_now()).
  - Make _Holding.rests_on fail closed like the other queries.
  - Decide in the brief: a bundle pushed earlier then named — "unchecked"/rc 1 (current) vs hold/rc 3; and whether the end-of-run sweep
    change is in scope (brief currently lists it out of scope, fail-closed rule covers it).
  - Aim for a smaller patch: a central gate should remove most of the scattered filters, not add to them.
- Full previous attempt preserved in `iteration-v7/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
