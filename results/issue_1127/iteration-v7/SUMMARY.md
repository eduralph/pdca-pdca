# Result — issue 1127 / flow-hold-publish-of-do-named-sibling

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: An unattended `pdca flow` can refuse a forging Do, then go on driving,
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
- Success criterion: From the moment the Do of bundle A, run by a `flow` run, names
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
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Make a flow run, from the moment one of its Dos names a bundle (#1038) or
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

Issue #1127 asks `pdca flow` to hold any bundle a Do reports as changed, or all bundles if the root could not be checked, for the rest of that run.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a testable boundary for post-naming reads, writes and publishing, with an explicit exception for copy-in from a Do already running in another lane (`brief.md:48`, `brief.md:66`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the primary same-wave test reproduced the named sibling reaching the publish path (`template/tests/test_flow_forged_sibling_publish.py:492`, `gate-logs/C4-verify.log:1499`). |
| C3 Change | PASS | The change carries Do's findings into the active run on both the retry and finalization paths, within the brief's run-local scope (`template/src/pdca_harness/leaves.py:7504`, `template/src/pdca_harness/leaves.py:7567`, `template/src/pdca_harness/flow.py:4501`). |
| C4 Verification (red→green) | PASS | The independent rerun matched the frozen gate, with 43 assertion failures among 46 tests before the fix and all 46 passing after restoration (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:2475`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the hold apply to writes from an in-flight Check or assembly beat. A controlled two-lane check observed the summary writer invoked after the hold was active (`template/src/pdca_harness/flow.py:1044`, `template/src/pdca_harness/driver.py:131`, `template/src/pdca_harness/assemble.py:668`). |
| T1 Structure | PASS | Hold propagation uses the deterministic wave schedule and keeps the existing gate and sign-off decision points (`template/src/pdca_harness/waves.py:396`, `template/src/pdca_harness/flow.py:5071`, `template/src/pdca_harness/flow.py:4660`). |
| T2 Shape | PASS | The rendered config and reference agree on lane guidance. Docs lint, the 76-page link audit and all six checker tests passed independently (`template/pdca.toml.jinja:44`, `docs/09-configuration-reference.md:47`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The frozen run completed 61 root tests and 4,015 driver tests with five skips. Local reruns hit the host's sandbox-binary ownership check and lacked release tags for update compatibility (`gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and audited by the required gate at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep held briefs out of stack rerun advice. A controlled check reached the held brief through the original batch and its simulated read error escaped the wave, aborting unrelated work (`template/src/pdca_harness/flow.py:1471`, `template/src/pdca_harness/flow.py:2035`, `template/src/pdca_harness/waves.py:331`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether run-local containment and manual inspection before a later invocation are fit for unattended use, since later publish and Act still consume on-disk bundle state (`docs/04-do.md:1069`). |

- **P2 — A pooled assembly can write after the hold.** The lane check runs before `driver.advance`. Mixed-state waves can have a Do and an assembly beat active at the same time. With the assembly paused just before its final write, the diagnostic reported the hold as active when the summary writer was invoked. The two-lane regression serializes its beats with a lock, so it leaves this overlap untested. Cover mixed-state overlap and protect Check and assembly writes at the hold boundary. `template/src/pdca_harness/flow.py:1044`, `template/src/pdca_harness/driver.py:119`, `template/tests/test_flow_forged_sibling_publish.py:941`.
- **P2 — Stack rerun advice can reopen a held brief.** Even after the later wave excludes the held bundle, the advice for an unrelated squash-merged prerequisite rebuilds the conflict map from the original batch. The diagnostic confirmed that the held brief was visited and that its simulated `IsADirectoryError` propagated out of `_runnable`. Use the run's trusted edges or apply the hold before the advice reads briefs, and cover that branch with a regression. `template/src/pdca_harness/flow.py:1451`, `template/src/pdca_harness/flow.py:2033`, `template/src/pdca_harness/flow.py:5177`.
- **Runtime evidence.** The frozen log shows the render and update tests executing. Both the local driver suite and the suite run from a locally rendered template encountered the same host failure. The installed `bwrap` reported UID 65534, and the unchanged ownership check requires UID 0. The disposable target has no release tags, so the local update cases skipped. `gate-logs/T3-suite.log:39`, `gate-logs/T3-suite.log:77`, `template/src/pdca_harness/leaves.py:663`.
- **Prior art.** Checked merged history at `bb9d9ec` for all nine affected paths and compared all 14 closed-unmerged PR file lists with those paths. The predecessor introduced sibling-change detection. The overlapping rejected work addressed builder confinement, remark rounds, stack ordering, or gate policy. [Base commit](https://github.com/eduralph/pdca-harness/commit/bb9d9ecdb3455c0587c970f115e69f933bbef0bb) · [Predecessor PR](https://github.com/eduralph/pdca-harness/pull/1125) · [Closed-unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1127 / flow-hold-publish-of-do-named-sibling (iteration 7)

Lens: refute the red→green evidence, find the input that breaks the hold, find where the
verdict rationalized. All `path:line` refs are on the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **One production hunk still has no cell that can fail.**
  `template/src/pdca_harness/flow.py:4684` (`if all(state.state(d) in _TERMINAL or
  _settled(d) for d in live()):` in `_drive_wave`). I reverted 37 hunks one at a time
  (`live()`, `_held_now`, `covers`, `rests_on`, `only=names`, the Act guard, and every
  `holding.live(...)` in `_drive_and_act`). 36 turned the module red. Reverting this one
  back to `wave` left it 46/46 green. Why: every cell names A `issue_10`
  (`template/tests/test_flow_forged_sibling_publish.py:76`), so A sorts first in its wave.
  After naming, A is never terminal (its Do was refused), so `all()` stops on A before it
  reads B. **Concrete cell that kills it:** `flow_ids(["05", "20", "30"])`, lanes 1, D=`05`
  clean, B=`20`, A=`30` plants `sib._forge(B)`, and assert `_driven_no_further(issue_20)`.
  - Patched tree: green.
  - With the 4684 mutant: red ("issue_20 was handed to `state` after the Do named it").
  - Production fully reverted: red (B is built, drafted, target-read and published).

  The mutant cannot change a decision today, since A keeps `all()` False. It still reads a
  held bundle, which the criterion forbids, and the rubric says "a test must be able to
  fail". Low severity (P3). A cell where the namer sorts after the bundle it names also
  covers a blind spot the whole module shares: every cell has A first.

- NEEDS-HUMAN [human] — **For a bundle pushed earlier and then named, `holds` and the exit
  code depart from the letter of the criterion.** Cell (d) says "Each held bundle appears in
  `holds` and on stderr with the reason 'not checked'". Cell (k) asks only that "B's earlier
  push stands … and the hold line says so". On the patched tree that B gets
  `holds[B] = "unchecked"`, and `cli._results_rc` exits 1, not 3:
  - `flow.py:5518-5521`: `_report_late_rewrites(..., held=...)` marks the carried branch
    unchecked.
  - `flow.py:5538-5539`: `late` is written after `holding.reasons()`, so it outranks the
    hold.
  - `docs/04-do.md:1063-1065` documents it: "names the branch as not checked, and the run
    exits 1".

  The tests encode the departure (`test_flow_forged_sibling_publish.py:637`, `:809`,
  `:832` assert `_late_unchecked(B)`). The rule came from a round-4 reviewer finding (the
  #695 guard failing open), not from the brief. It is defensible fail-closed: judging the
  branch would mean reading B's forgeable `publish.json`. But every run where a Do names an
  earlier-pushed bundle now reports failure (rc 1) instead of a hold (rc 3). The human
  should accept that and amend (d)/(k), or ask for the brief's reason with rc 3.

## Refutation attempts that did not land

- **The evidence.** I re-ran C4 in scratch copies.
  - Patched tree: 46/46 green.
  - Production files (`config.py`, `flow.py`, `leaves.py`, `queue.py`, `waves.py`)
    reverted to the base commit, new module kept: 43 fail. Only (g) and the two
    `wave_mode="none"` (i) cells pass, as the brief allows.

  The cells drive `flow.flow_ids` through the real `leaves._do_build_launch` /
  `_siblings_changed` / `_tell_run`. Only the builder spawn is faked. This is not a
  parallel re-implementation, and C5 agrees.
- **Unspied reads.** The cells spy only `state.state` and the brief readers. I wrapped
  `builtins.open`, `io.open` and `os.open` over every cell and logged any open under a
  watched bundle after the naming beat, inside `flow_ids`.
  - Patched tree: no production open of a held bundle. The only hits are the planting
    builder's own writes and the fixture's snapshot.
  - Reverted tree: the same probe catches `SUMMARY.md`, `same-wave-refusal.json`,
    `close-disposition`, `brief.md`, `commit-msg.txt` and `pr-description.md`, so the
    probe itself works.
- **Symlink alias.** `issue_20 -> issue_21` with an in-place rewrite would name only
  `issue_21` and dodge the name-only `_naming` match (`flow.py:4266-4280`). It is blocked
  upstream: #1038 refuses an unconfined Do before launch when the root holds a link to a
  directory ("is a symbolic link to a directory, and no link is followed").
- **A copied Config loses `do_named`.** No `dataclasses.replace` or copy of `cfg` exists
  anywhere in the package (`grep`), so `leaves._tell_run` (`leaves.py:7099-7117`) always
  reaches the run's `_Holding`.
- **Exit code hides a hold.** Any non-empty `holds` gives rc ≥ 3 (`cli.py:800-805`), and
  `flow_batch` passes `holds` too (`flow.py:5746-5748`).
- **End-of-run crash.** `integrate._takers` keys every carried name
  (`integrate.py:1544-1556`), so the new `takers[name]` cannot `KeyError`.
  `rewritten_carried` reads only the bundles it is handed (`integrate.py:1711`), and the
  held one is excluded.
- **Stale live sets.** `bundles`, `accepted` and `pushed` are only mutated in place
  (`bundles[:] =`, `accepted +=`, `pushed.add`), so `_Holding.attach` never reads a stale
  copy.
- **Merge and `none` modes.** `merge.merge_wave` and the no-PR check take the filtered
  `complete` / `holding.live(accepted)`, and no Do runs between the filter and the merge.
  No cell covers these modes, but the brief does not require one.

Housekeeping: my first green run, from `$PDCA_TARGET/template`, wrote gitignored
`__pycache__/` there. No tracked file changed. Every later run used scratch copies under
cwd with `PYTHONDONTWRITEBYTECODE=1`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lenses: correctness bugs the patch introduces, and reuse/simplification/efficiency. Every
`path:line` is on the patched target at `$PDCA_TARGET`.

**Method.** I read every production hunk against the target. Then I reverted the new
production hunks one at a time in a scratch copy and ran
`tests.test_flow_forged_sibling_publish` after each revert. There were 40 single-hunk
reverts: each `live()` / `holding.live()` filter in `_drive_wave` and `_drive_and_act`,
the `_held_now` checks in the beat sweeps and pooled round, `has_named`,
`_tell_run` before a retry, `rests_on`, `covers` in adoption and in the stranded walk,
the Act guard, `reported`, the late-rewrite `held`, the queue `only=` filter, and the
re-levelled `learn`. **39 of the 40 make the module fail.** This closes round 5's
"`live()` hunks with no test that can fail" finding, except for the one in the first
bullet below.

I found no new correctness bug in these places:
- the lock and `RLock` use across lane threads;
- the `finally` placement of `_tell_run` (`_after_builder` is documented "Never raises");
- `Config.do_named`: it is `init=False`, but nothing in the package `dataclasses.replace`s
  or copies a `Config`, so no lane loses the callback;
- the prefix matching in `_Holding._naming` (it needs a `/` boundary, so `issue_1` never
  covers `issue_10`);
- the `takers[name]` lookups in `_report_late_rewrites`.

The gate evidence agrees. C4 shows 43 of 46 cells red on the reverted tree and 46 of 46
green with the fix.

## Findings

- NEEDS-HUMAN [impl] — **One `_drive_wave` hunk still has no test that can fail.**
  At `template/src/pdca_harness/flow.py:4684` the line reads
  `if all(state.state(d) in _TERMINAL or _settled(d) for d in live()):`. If it is changed
  back to `for d in wave`, the module stays 46/46 green.
  - Why: every cell names the bundles `A, B, C, D, E = "10", "20", "30", "40", "50"`
    (`template/tests/test_flow_forged_sibling_publish.py:76`), so the naming Do A always
    sorts before the bundle it named, B.
  - A's Do was refused, so A is never terminal or settled. `all()` therefore stops on A
    before it would read `state.state(B)`. The test's read spy (`:327-328`) never sees
    that read.
  - On a real run where the named bundle sorts first (for example `issue_05` named by
    `issue_10`), the reverted line would read the held bundle's state to decide whether
    the wave ends. That breaks "takes no decision from B's files".
  - The rubric says "a test must be able to fail". Fix: add a cell where the named bundle
    sorts before the naming Do, or where every other bundle of the wave is terminal, and
    assert that no `state` read of B follows the mark.

- **`_Holding.rests_on` fails open when it hits an error.** At
  `template/src/pdca_harness/flow.py:4457-4469`, any exception returns `None`, which means
  "rests on no held bundle". The child is then adopted and levelled.
  - The class's other queries (`holds_name`, `has_named`, `covers`) fail closed, and the
    brief's fail-closed rule says "When it is unclear … treat it as named".
  - The likely cause, an unreadable child brief, is caught later by levelling, so this is
    low severity (P3).
  - Fix: return a sentinel that refuses adoption, or call `holds_name` (which fails
    closed) inside a loop over each dependency.

- **Simplification (nit):** at `template/src/pdca_harness/flow.py:4620-4621`, `pending`
  now calls `queue.awaiting_signoff(cfg, only=names)` and then filters again with
  `if e.bundle.name in names`. With `only=` the second test is always true and can be
  dropped.

- **Simplification (nit):** the caller at `template/src/pdca_harness/flow.py:5520`
  already builds `held` from `integrate._bundle_name(n)`, and calls `_bundle_name` twice
  for each `n`. `_report_late_rewrites` then normalises the same values again at
  `:5594`. Normalise them in one place.

- **Efficiency (no action needed):** every `_Holding.holds()` call goes through
  `_held_name`, which calls `_now()`. `_now()` recomputes `_held()`, a fixpoint over the
  whole edge map, and may print. `_drive_wave.live()` runs this for every bundle about
  eight times a pass (`flow.py:4555-4698`). It only runs after a Do has named something,
  and the sets are small, so it does not matter in practice. If it ever shows up in a
  profile, cache `_held()` by `len(self._named)` and the number of edges.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the hold apply to writes from an in-flight Check or assembly beat. A controlled two-lane check observed the summary writer invoked after the hold was active (`template/src/pdca_harness/flow.py:1044`, `template/src/pdca_harness/driver.py:131`, `template/src/pdca_harness/assemble.py:668`).
- [ ] T5 Judgment — Keep held briefs out of stack rerun advice. A controlled check reached the held brief through the original batch and its simulated read error escaped the wave, aborting unrelated work (`template/src/pdca_harness/flow.py:1471`, `template/src/pdca_harness/flow.py:2035`, `template/src/pdca_harness/waves.py:331`).
- [ ] Validation — fitness-to-purpose — Decide whether run-local containment and manual inspection before a later invocation are fit for unattended use, since later publish and Act still consume on-disk bundle state (`docs/04-do.md:1069`).
- [ ] **One production hunk still has no cell that can fail.** `template/src/pdca_harness/flow.py:4684` (`if all(state.state(d) in _TERMINAL or _settled(d) for d in live()):` in `_drive_wave`). I reverted 37 hunks one at a time (`live()`, `_held_now`, `covers`, `rests_on`, `only=names`, the Act guard, and every `holding.live(...)` in `_drive_and_act`). 36 turned the module red. Reverting this one back to `wave` left it 46/46 green. Why: every cell names A `issue_10` (`template/tests/test_flow_forged_sibling_publish.py:76`), so A sorts first in its wave. After naming, A is never terminal (its Do was refused), so `all()` stops on A before it reads B. **Concrete cell that kills it:** `flow_ids(["05", "20", "30"])`, lanes 1, D=`05` clean, B=`20`, A=`30` plants `sib._forge(B)`, and assert `_driven_no_further(issue_20)`.
- [ ] **For a bundle pushed earlier and then named, `holds` and the exit code depart from the letter of the criterion.** Cell (d) says "Each held bundle appears in `holds` and on stderr with the reason 'not checked'". Cell (k) asks only that "B's earlier push stands … and the hold line says so". On the patched tree that B gets `holds[B] = "unchecked"`, and `cli._results_rc` exits 1, not 3:
- [ ] **One `_drive_wave` hunk still has no test that can fail.** At `template/src/pdca_harness/flow.py:4684` the line reads `if all(state.state(d) in _TERMINAL or _settled(d) for d in live()):`. If it is changed back to `for d in wave`, the module stays 46/46 green.
- [ ] **The byte-identical criterion cannot be met under `lanes > 1` without a second change inside `leaves.py` copy-in.** The criterion says, with no condition, that the run "writes nothing into B" and that "B's files (every byte under B) are the same at the end of the run as when A's builder finished". With `[driver].lanes` > 1, the pooled beat sweep (`flow.py:996-1024`) can have B's own Do running in another lane when A's Do names B. That Do's copy-in (`leaves.py:7600-7625`) then writes into B after the naming. A filter in `flow.py` cannot stop that write. Only a check of a shared, thread-safe name set at copy-in can. The brief calls a `lanes = 2` cell "wanted, not required" and only says the names "must be safe to record from lane threads". It never says whether B's in-flight copy-in must be refused. The planner should do one of two things. (1) Limit the byte-identical clause to `lanes = 1` and say what happens to a Do that is already running in another lane. (2) Make the copy-in refusal part of the scope and add a required cell for it.
- [ ] **Cell (d) conflicts with cell (k) and the fail-closed rule.** Cell (d) says that when the root is named "not checked", "every other bundle of the run **not yet pushed** is held". In the root case, bundles pushed in earlier waves are named too (`leaves.py:7046-7052` returns `[root]`, which covers every bundle). Cell (k) says a named bundle that was already pushed "is not handed to any later wave's stack fold". As (d) is written, earlier-pushed bundles stay eligible for later folds (`flow.py:4983-4986` `_fold_lines(... accepted ...)`) after the root has been named untrusted. (d) also does not say whether out-of-run prerequisites under the root (cell (j)'s case) hold their in-run dependents. The planner should restate (d) as: every bundle under the root, whether pushed or not, in the run or not, is treated as named, with (k)'s "the push stands, no later fold" rule. Otherwise Check will be testing against two different rules.
- [ ] **The prerequisite edge kinds are under-specified.** Cells (f) and (j) cover only `Depends on` and `Stacks on`. `waves.py` also schedules `Depends on (merged)` (comment at about `waves.py:131-133`: "an archived (completed/) prereq satisfies Depends on / Depends on (merged) (#171)"). The fail-closed rule may cover it, but no cell does. A Do that hand-builds the dependents set from two edge kinds would pass every required cell. The planner should add a `Depends on (merged)` sub-cell to (f) or (j), or state that the hold follows every dependency edge `waves` scheduled with.
- [ ] **The Falsifiability evidence is stronger than it says.** The red claim is "established by execution ... attempt v4's module of the same name ran 29 FAIL / 1 pass". The v4 module did not have cells (h1)-(h7), (i), (j), (k) or (l). The Re-plan record says these were added after v4 (items 1, 3 and 4). So the execution evidence covers the v4 cells only. Red for the new cells rests on code reading. The planner should reword this as "established for the v4 cells; the new cells' red is argued from code". The C4 gate should then be relied on to show that each new cell actually goes red, especially (h6), (k) and (l), whose offline faking of command-mode publish and the fold is the harder part.
- [ ] **The scope is much wider than the tracker's ask, and that was decided, not hidden. It is recorded here so sign-off sees it.** The issue asks only: "in a flow run, skip publishing (and hold, with a reason) any bundle a Do in that run named as changed". The brief adds three things: holding B from build, iterate, settle, sign-off, the same-wave check and split adoption (h1-h7); holding the dependents of out-of-run prerequisites (j); and suppressing the Act trigger (l). The Act suppression is a separate behaviour change to `_maybe_run_act` (`flow.py:5022-5024`). It also does not close the exposure it targets: `act.frozen_bundles` (`act.py:87-94`) will still read B as frozen material on the next `pdca act` or the next due run. The brief's own doc amendment should say that, next to the `pdca publish` warning. The human confirmed this scope at the v4 sign-off and at Plan on 2026-12-13, so this is not a request to reopen it.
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
- Iteration delta (if iterating): Human decision (2026-12-14, attempt 7): re-plan as ONE slice — do NOT split (overrides the size backstop's split recommendation again). Why rejected: the fix is correct for the critical case (gates pass, 43/46 red→46/46 green, no P0/P1), but the DESIGN leaks. The hold is enforced as ~40 per-call-site filters scattered across flow.py (`live()`, `holding.live()`, `_held_now`), a denylist of readers. Every round Check found one more path still reaching the held bundle (round 7: an in-flight Check/assembly write under lanes>1 at flow.py:1044/driver.py:131, and stack rerun advice re-reading a held brief at flow.py:1471/:2035 whose IsADirectoryError aborts the wave). The brief's fail-closed rule is only as complete as the list of filters, and any future flow.py change can silently reopen it. That is why the patch grew 47→141 KB across 7 attempts. What to change in the brief: - Require the hold to be enforced at ONE choke point, not per call site: e.g. a single guarded accessor / gate through which the run reads state, briefs and decisions of a bundle and writes into it (state.state, brief reads, driver.advance / settle / signoff record, assemble writes, publish/draft/fold), which refuses (fail closed, never raises out of flow_ids) once the bundle is held. Call sites should not each re-check; a new reader added later must be held by construction. - Keep the success criterion cells (a)-(l), (g) control unchanged in intent; add cells for the two round-7 leaks (in-flight Check/assembly write with lanes=2 mixed-state overlap; stack rerun advice over a held directory brief) and one where the named bundle sorts BEFORE the naming Do (kills the untested flow.py:4684 hunk; every current cell has A sort first). - Prefer replacing the Config-attached callback (cfg.do_named, init=False) with an explicit run-scoped object passed to the choke point, or state why the callback stays; make the hold query side-effect free (hold lines printed at naming/transition time, not from inside holds()/_now()). - Make _Holding.rests_on fail closed like the other queries. - Decide in the brief: a bundle pushed earlier then named — "unchecked"/rc 1 (current) vs hold/rc 3; and whether the end-of-run sweep change is in scope (brief currently lists it out of scope, fail-closed rule covers it). - Aim for a smaller patch: a central gate should remove most of the scattered filters, not add to them.
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
