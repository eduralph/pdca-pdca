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

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-c', 'model_reasoning_effort=high', '-c', 'sandbox_workspace_write.network_access=true', '--json']' returned non-zero exit status 1.).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — adversary

# Adversarial review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Scope: `patch.diff` against the target at `$PDCA_TARGET` (pre-fix base bb9d9ec plus the patch). Every `path:line` below is on the patched target tree.

## The evidence (red→green): I tried to refute it and could not

- **Green and red both reproduce.** Green: `PYTHONPATH=src python3 -m unittest tests.test_flow_forged_sibling_publish` on the patched tree ran 33 tests, all OK. Red: I ran the same module over `git archive HEAD` (the pre-fix source). It ran 33 tests with 30 failures, and the 3 passes are (g) and the two `wave_mode = "none"` cells of (i), as the module docstring says. This matches `gate-logs/C4-verify.log`.
- **The red failures are real failures, not import errors.** Each one is an assertion on behaviour: B handed to `plan`, `settle`, `signoff`, `apply-recorded` or `publish`; C spawned; `('act', '')` in the events; `'80'` in the results. The tests spy on the real `flow` / `driver` / `leaves` / `publish` functions, and `flow.flow_ids` drives them. No test re-implements production code.
- **Correction to the brief.** It says (i) is green before the fix. That holds only in `none` mode. In `stack` mode the pre-fix run raises `UnicodeDecodeError` / `IsADirectoryError` out of `flow_ids` at the fold. The test docstring says so itself, so the brief's statement is wrong but the evidence is honest.

## Findings

- NEEDS-HUMAN [impl] — **A finished id the operator names gets no Do-named hold.** Where: `template/src/pdca_harness/flow.py:4964`, `template/src/pdca_harness/flow.py:4304`, `template/src/pdca_harness/flow.py:5774-5779`, `template/src/pdca_harness/flow.py:5819`.
  - **Cause.** `holding.attach(members=bundles, …)` registers only the bundles `_drive_and_act` drives. `_Holding._now()` reports holds only over those members. `flow_ids` reports the ids it skipped as terminal in `results` (`skipped | _drive_and_act(...)`), but those ids are never members.
  - **Failing case (probe).** Run `flow_ids(cfg, ["10", "20"])` with a live publisher. issue_20 is COMPLETE before the run, with no `publish.json`. A's builder appends to `results/issue_20/patch.diff`, and #1038 names issue_20 ("Do refused … must not be trusted").
  - **Result.** The run ends with `results {'20': 'COMPLETE', …}` and `holds {'20': 'no-pr'}`. The only `flow:` line about issue_20 is the pre-naming one: "Publish it with `pdca publish 20`, then re-run." There is no hold line with "must not be trusted" or "check it by hand before you run `pdca publish 20`". With the stub publisher, `holds` is `{}` and there is no hold line at all.
  - **Why it matters.** The success criterion says "The run prints one stderr hold line for B … the `holds` map … names B". The brief's own case for an accepted but unpushed B says that the earlier "run `pdca publish`" line must be superseded by the hold line.
  - **Fix.** Give `flow_ids`' skipped terminal ids, or every key of `results`, to the hold for reporting and `reasons()`.

- NEEDS-HUMAN [impl] — **The late-rewrite guard (#695) now fails open for a held bundle the run already folded.** Where: `template/src/pdca_harness/flow.py:5439`, `template/src/pdca_harness/integrate.py:1711`.
  - **Cause.** `_report_late_rewrites(cfg, holding.live(accepted), carried_heads, …)` drops B. `integrate.rewritten_carried` judges only `_fold_candidates(bundles)`, so it never checks the branch the run carried onto its line for B in an earlier wave, even though `carried_heads[B]` is still set.
  - **Failing case.** This is the (k) setup: B is pushed and folded in wave 0, and named in wave 1. Then B's branch is rewritten before the run ends. Before the fix this was reported as `"rewritten"` (or `"unchecked"`) with exit 1, and the line named the PRs cut from the integration line. After the fix nothing is reported: B is only "do-named", and the line silently carries commits no PR holds.
  - **The patch contradicts its own docstring.** It says "a late rewrite still outranks it" (`template/src/pdca_harness/flow.py:4918-4919`), and that cannot happen for B.
  - **Rubric.** "A gate, a guard or a state check fails closed."
  - **Fix.** Reading B's record is unsafe, which is why it was dropped. Report B's carried branch as `"unchecked"` from what the run recorded in memory, instead of skipping it.
  - **Not tested.** Reverting the filter leaves all 33 tests green. In (k), `_live_publisher` replaces `integrate.fold`, so `carried_heads` stays empty.

- NEEDS-HUMAN [impl] — **Several production hunks have no test that can fail.** The rubric says "a test must be able to fail". I reverted each hunk alone on the patched tree; every result below left the module at 33/33 green:
  - the adoption `rests_on` child refusal (`template/src/pdca_harness/flow.py:4087`). This is a behaviour the operator sees: "child … NOT adopted: it builds on …".
  - the pooled-lane `eligible` filter (`template/src/pdca_harness/flow.py:1017`) and the held-after-beat return in `_advance_one` (`template/src/pdca_harness/flow.py:956-957`).
  - the no-PR filter (`template/src/pdca_harness/flow.py:5427`).
  - the conflict-hold report filter (`template/src/pdca_harness/flow.py:5418`).
  - the `_base_plans` filters (`template/src/pdca_harness/flow.py:5107-5108`).
  - the late-rewrite filter above (`template/src/pdca_harness/flow.py:5439`).

  The brief calls a `lanes = 2` cell "wanted, not required", so the two lane items are lower priority. `rests_on` and the end-of-run filters change what the run does or reports, and no cell fails without them. Only the retry-path `_tell_run` (`template/src/pdca_harness/leaves.py:7504`) is caught, by cell (b).

- Low (P3, not gating) — **Act is suppressed when nothing is held** (`template/src/pdca_harness/flow.py:5398-5402`). `any_named()` counts any naming at all, including a path that is not a bundle.
  - **Probe.** A's builder writes `results/stray.txt`.
  - **Result.** `holds {}`, B is published, and Act is not run. The printed line says "this run holds a Do-named bundle (the Do of issue_10 named stray.txt …)", which is false.
  - The skip itself fails closed and is defensible. The wording is wrong, and when nothing is held, (g)'s "Act still runs when due" does not hold.

- Low (P3) — **A later fold still reads a held B's record** (`template/src/pdca_harness/integrate.py:684-687` → `template/src/pdca_harness/integrate.py:2485-2498`).
  - **How.** `fold` builds `owners` from the run's `batch`, which includes B. When a merge would undo line work, `_owner_tips` reads B's `publish.json` and may ask `gh` (`merged.merged_head`).
  - **Impact.** This only changes which bundle a refusal message names. The decision itself comes from git, so it is not a decision taken from B's files. Cell (k) cannot see it because the fold is faked there.

## Attempted, could not refute

- **`lanes = 2`, cell (a):** B is held and never drafted or published, and the run completes.
- **B sorted before A in the serial round:** B is held and its tree is unchanged after the naming.
- **A deletes B, or replaces B with a symlink to A:** no crash, B held.
- **`_naming` prefix test:** `issue_2` does not cover `issue_20`.
- **`waves.compute_waves` conflict orientation** (`template/src/pdca_harness/waves.py:411-419`): the "already ordered by a path" branches match `_reaches`' direction.
- **`_after_builder` never raises:** so `_tell_run` is reached when the Do is refused at copy-in, refused before a retry, and when the builder raises or returns a failure.
- **`cfg` is never copied per lane:** so `do_named` reaches the lane threads.
- **The new `do_named` field is runtime-only** (`init=False`, not a `pdca.toml` key): no `template/pdca.toml.jinja` change is needed.
- **`_sweep_quietly(cfg, holding.live(bundles))`:** an empty list is not `None`, so in the all-held root case only the configured checkouts are swept. That narrows the sweep but does no harm.
- **`queue.awaiting_signoff(only=…)`:** nothing in the suites mocks it with the old signature. T3 ran 4002 tests, all OK.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lenses: correctness bugs introduced by the patch, plus reuse, simplification and efficiency.
Every line cited is on the patched target at `$PDCA_TARGET`. This review is advisory and
does not gate the accept.

## Findings

- NEEDS-HUMAN [impl] — **Cell (d): an out-of-run prerequisite under a root named "not checked" never reaches `holds` or stderr.** `_Holding._now` builds its result only from the run's own members (`template/src/pdca_harness/flow.py:4304`: `for n in sorted({d.name for d in self.members})`). Its result feeds both `reasons()`, which fills `holds`, and the one-time hold line. An out-of-run bundle covered by the root naming is therefore held internally: `_held_name` returns True through `_naming` at `flow.py:4362-4371`, and its dependents are held. But it never appears in `holds` and never gets its own "not checked" line. The brief's cell (d) asks for both: "An out-of-run prerequisite (as in (j)) is named too. Each held bundle appears in `holds` and on stderr with the reason 'not checked'". The test does not check this. `template/tests/test_flow_forged_sibling_publish.py:461` only asserts `self._unchanged(_n("90"), err)` and never `holds.get("90") == "not checked"` or a hold line for `issue_90`. So the cell cannot fail on this gap. Fix options: report each covered non-member that appears as an endpoint of a recorded edge in `_now`/`reasons`, and add the two assertions. Or, if that is not intended, amend the criterion.

- NEEDS-HUMAN [human] — **The end-of-run footprint sweep was changed, but the brief puts it out of scope.** `flow.py:5389` now calls `_sweep_quietly(cfg, holding.live(bundles))`. The brief's out-of-scope list names exactly this sweep: "The end-of-run footprint sweep (`_sweep_quietly`, `flow.py:1059`). It decides no bundle's disposition, never raises, and removes only worktrees the harness owns". The change can be defended under the brief's own fail-closed rule, because `sweep.target_checkouts` reads each bundle's brief to find the checkout. But it has a visible effect. A target checkout reached only through a held bundle, or through a held dependent or partner, is not reclaimed at the end of the run, and the operator has to run `pdca sweep`. The brief contradicts itself here: one clause lists the sweep as out of scope, the fail-closed rule covers it. A human should confirm which clause wins.

- **Informational, not a defect of the patch: the brief's claim about cell (i) is wrong for stack mode.** The brief says cell (i) is "green in both phases by design" and "Pre-fix the run does not crash here". The C4 red leg shows `test_i_in_stack_mode_*` failing on the reverted tree, with a crash rather than an assertion. The run raises out of `integrate.fold` → `_fold_candidates`, which reads the named bundle's unreadable brief (`gate-logs/C4-verify.log:1402-1440`). So `main` crashes the run in stack mode with a live publisher, and this patch fixes that as a side effect by keeping held bundles out of `_fold_lines` (`flow.py:5344-5346` region, `holding.live(accepted)`). The two non-stack (i) cells and (g) are the three cells that pass on the reverted tree, as designed. A red (i) is allowed by the Falsifiability field, so nothing needs to change. The SUMMARY and PR text should not repeat the brief's "no crash pre-fix" claim.

- **Efficiency, P3 (no NEEDS-HUMAN).** Once any naming exists, each `_Holding.holds(d)` call (`flow.py:4373`) runs `_held_name` → `_now()`, which recomputes the whole `_held()` closure: it sorts the known names and then repeats a pass over every recorded edge until no new hold is added. It may then run `_held()` again. `_drive_wave`'s `live()` (`flow.py:4491`) is called about ten times per pass, and the serial and pooled beat sweeps call it per bundle per beat, so each call costs O(|wave| × closure). Batches here are small, so this is not a real cost today. One simplification would cache `(named, resting)` and invalidate it in `__call__` and `learn` under `_lock`. That would also take the stderr side effect out of what reads as a predicate.

- **Simplification (no NEEDS-HUMAN).** In `flow.py:4963`, `holding = _holding(cfg) or _Holding()` has a fallback that can never run, because `@_holds_do_named` (`flow.py:4436`) always installs a `_Holding` first. If the fallback ever did run, it would be worse than dead code. The new `_Holding` would not be `cfg.do_named`, so `leaves._tell_run` would never feed it, and the hold would silently do nothing, which is fail-open. Reading `_holding(cfg)` directly, and raising or asserting if it returns None, keeps the guard failing closed.

## Checked and found clean

- **`leaves._tell_run`** (`leaves.py:7099`). It is called on the before-retry path (`:7504`) and in the builder's `finally` (`:7567`), so the names reach the run on refusal, on `_RetryHalt`, and when the builder raises or returns a failure. A path that cannot be placed under the root, and the root itself, both map to `""`, which holds everything (fails closed). If both paths fire, the duplicate namings are removed by `any_named`'s `dict.fromkeys`.
- **Lane threads.** No `dataclasses.replace(cfg, …)` or copy of the config exists anywhere, so the `init=False` field `do_named` is not lost across lanes. `_held_now` takes `_Holding._lock` while `cond` is held (`flow.py:1047-1048`). Lane threads take only `_lock`, so the lock order cannot invert. The `continue` in `run_slot` comes before `inflight.add`, so no bookkeeping is skipped.
- **Conflict-edge orientation** in `waves.compute_waves` (`waves.py:405-419`). This matches `_reaches(deps, src, dst)`, which means "`dst` builds before `src`". The path that was already ordered records the later bundle correctly, and no new `deps` edge is added on those branches, so the levelling is unchanged.
- **`_SameWave`** is a frozen dataclass (`flow.py:136`), so `dataclasses.replace(same_wave, wave=…)` is valid.
- **`queue.awaiting_signoff(only=…)`** keeps every other caller's behaviour, because the default is `None`.
- **New `holds` reasons and the exit code.** `do-named` and `not checked` on a COMPLETE bundle give rc 3. On a PLANNED bundle, and for `do-named-edge`, they give rc 1, because the reasons are not in `_UNBUILT_HOLDS` (`cli.py:746`, `:800-805`). Both outcomes are non-zero.
- **`pdca act log`**, named in the new Act line (`flow.py:5406`), is a real subcommand (`cli.py:302`). The existing line at `flow.py:844` already uses it.
- **No template drift.** `Config.do_named` is runtime-only and is not a `pdca.toml` key, so `template/pdca.toml.jinja` needs no change.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [ ] **A finished id the operator names gets no Do-named hold.** Where: `template/src/pdca_harness/flow.py:4964`, `template/src/pdca_harness/flow.py:4304`, `template/src/pdca_harness/flow.py:5774-5779`, `template/src/pdca_harness/flow.py:5819`.
- [ ] **The late-rewrite guard (#695) now fails open for a held bundle the run already folded.** Where: `template/src/pdca_harness/flow.py:5439`, `template/src/pdca_harness/integrate.py:1711`.
- [ ] **Several production hunks have no test that can fail.** The rubric says "a test must be able to fail". I reverted each hunk alone on the patched tree; every result below left the module at 33/33 green:
- [ ] **Cell (d): an out-of-run prerequisite under a root named "not checked" never reaches `holds` or stderr.** `_Holding._now` builds its result only from the run's own members (`template/src/pdca_harness/flow.py:4304`: `for n in sorted({d.name for d in self.members})`). Its result feeds both `reasons()`, which fills `holds`, and the one-time hold line. An out-of-run bundle covered by the root naming is therefore held internally: `_held_name` returns True through `_naming` at `flow.py:4362-4371`, and its dependents are held. But it never appears in `holds` and never gets its own "not checked" line. The brief's cell (d) asks for both: "An out-of-run prerequisite (as in (j)) is named too. Each held bundle appears in `holds` and on stderr with the reason 'not checked'". The test does not check this. `template/tests/test_flow_forged_sibling_publish.py:461` only asserts `self._unchanged(_n("90"), err)` and never `holds.get("90") == "not checked"` or a hold line for `issue_90`. So the cell cannot fail on this gap. Fix options: report each covered non-member that appears as an endpoint of a recorded edge in `_now`/`reasons`, and add the two assertions. Or, if that is not intended, amend the criterion.
- [ ] **The end-of-run footprint sweep was changed, but the brief puts it out of scope.** `flow.py:5389` now calls `_sweep_quietly(cfg, holding.live(bundles))`. The brief's out-of-scope list names exactly this sweep: "The end-of-run footprint sweep (`_sweep_quietly`, `flow.py:1059`). It decides no bundle's disposition, never raises, and removes only worktrees the harness owns". The change can be defended under the brief's own fail-closed rule, because `sweep.target_checkouts` reads each bundle's brief to find the checkout. But it has a visible effect. A target checkout reached only through a held bundle, or through a held dependent or partner, is not reclaimed at the end of the run, and the operator has to run `pdca sweep`. The brief contradicts itself here: one clause lists the sweep as out of scope, the fail-closed rule covers it. A human should confirm which clause wins.
- [ ] **The byte-identical criterion cannot be met under `lanes > 1` without a second change inside `leaves.py` copy-in.** The criterion says, with no condition, that the run "writes nothing into B" and that "B's files (every byte under B) are the same at the end of the run as when A's builder finished". With `[driver].lanes` > 1, the pooled beat sweep (`flow.py:996-1024`) can have B's own Do running in another lane when A's Do names B. That Do's copy-in (`leaves.py:7600-7625`) then writes into B after the naming. A filter in `flow.py` cannot stop that write. Only a check of a shared, thread-safe name set at copy-in can. The brief calls a `lanes = 2` cell "wanted, not required" and only says the names "must be safe to record from lane threads". It never says whether B's in-flight copy-in must be refused. The planner should do one of two things. (1) Limit the byte-identical clause to `lanes = 1` and say what happens to a Do that is already running in another lane. (2) Make the copy-in refusal part of the scope and add a required cell for it.
- [ ] **Cell (d) conflicts with cell (k) and the fail-closed rule.** Cell (d) says that when the root is named "not checked", "every other bundle of the run **not yet pushed** is held". In the root case, bundles pushed in earlier waves are named too (`leaves.py:7046-7052` returns `[root]`, which covers every bundle). Cell (k) says a named bundle that was already pushed "is not handed to any later wave's stack fold". As (d) is written, earlier-pushed bundles stay eligible for later folds (`flow.py:4983-4986` `_fold_lines(... accepted ...)`) after the root has been named untrusted. (d) also does not say whether out-of-run prerequisites under the root (cell (j)'s case) hold their in-run dependents. The planner should restate (d) as: every bundle under the root, whether pushed or not, in the run or not, is treated as named, with (k)'s "the push stands, no later fold" rule. Otherwise Check will be testing against two different rules.
- [ ] **The prerequisite edge kinds are under-specified.** Cells (f) and (j) cover only `Depends on` and `Stacks on`. `waves.py` also schedules `Depends on (merged)` (comment at about `waves.py:131-133`: "an archived (completed/) prereq satisfies Depends on / Depends on (merged) (#171)"). The fail-closed rule may cover it, but no cell does. A Do that hand-builds the dependents set from two edge kinds would pass every required cell. The planner should add a `Depends on (merged)` sub-cell to (f) or (j), or state that the hold follows every dependency edge `waves` scheduled with.
- [ ] **The Falsifiability evidence is stronger than it says.** The red claim is "established by execution ... attempt v4's module of the same name ran 29 FAIL / 1 pass". The v4 module did not have cells (h1)-(h7), (i), (j), (k) or (l). The Re-plan record says these were added after v4 (items 1, 3 and 4). So the execution evidence covers the v4 cells only. Red for the new cells rests on code reading. The planner should reword this as "established for the v4 cells; the new cells' red is argued from code". The C4 gate should then be relied on to show that each new cell actually goes red, especially (h6), (k) and (l), whose offline faking of command-mode publish and the fold is the harder part.
- [ ] **The scope is much wider than the tracker's ask, and that was decided, not hidden. It is recorded here so sign-off sees it.** The issue asks only: "in a flow run, skip publishing (and hold, with a reason) any bundle a Do in that run named as changed". The brief adds three things: holding B from build, iterate, settle, sign-off, the same-wave check and split adoption (h1-h7); holding the dependents of out-of-run prerequisites (j); and suppressing the Act trigger (l). The Act suppression is a separate behaviour change to `_maybe_run_act` (`flow.py:5022-5024`). It also does not close the exposure it targets: `act.frozen_bundles` (`act.py:87-94`) will still read B as frozen material on the next `pdca act` or the next due run. The brief's own doc amendment should say that, next to the `pdca publish` warning. The human confirmed this scope at the v4 sign-off and at Plan on 2026-12-13, so this is not a request to reopen it.
- [ ] Within the same wave, the run still offers a named bundle to sign-off and applies a decision planted in it: the pre-apply via `_apply_recorded_decision` (`flow.py:4307-4311`) and `leaves.run_signoff_batch` (`flow.py:4316`). Failing case: A plants `patch.diff`, a passing `check-gates.json` and a `SUMMARY.md` with §9 empty into B, so B reads AWAITING_SIGNOFF. B is offered to sign-off twice in that wave (probe: `[['issue_2'], ['issue_2']]`). It ends COMPLETE (the stub accepted it) and is only held afterwards. With a real human, the session asks them to accept a bundle this run's own Do already named untrusted, and nothing in the session says so. That acceptance on forged gate evidence is saved in B, and the next `pdca flow` publishes it as human-accepted, which is the ADR-0017 "unevidenced sign-off" the brief cites. This is within the letter of the brief (publish, draft, fold, merge) but against its STOP-discipline rationale. Decide whether the hold should also cover the rest of the wave's Do/Check/sign-off band, or file a follow-up.
- [ ] A bundle in the run that depends on a Do-named bundle outside the run's ids is not held. `_hold_named` only walks `bundles` (`flow.py:4564`), and `_runnable` checks `named_deps` only against `untrusted` (`flow.py:1312-1316`), which holds only bundles in the run. Failing case: `flow_ids(["1","3"])`, where `issue_2` was COMPLETE before the run and is not in it, and `issue_3` declares `Depends on: 2` (or `Stacks on: 2`) plus `Conflicts with: 1`. A's Do re-plants into `issue_2` and #1038 names it, but `issue_3` is still built in wave 1, with no hold line and `holds == {}` (probe, under the stub publisher; cell (f) requires dry-run holds). With a real publisher, a plain `Depends on` waits for a merge. A `Stacks on` edge does not wait, because `waits` requires `dep in plain_deps` (`flow.py:1354`). So `issue_3` is built and published stacked on the named bundle's branch. The brief puts "outside the run's drive set" out of scope because "the run never publishes them", but that reason does not cover their dependents in the run, which it does publish. Decide: fix in this PR (have `_runnable` ask `do_named.covering(cfg.find_bundle(dep))`), or file a follow-up issue.
- [ ] **The success criterion is narrower than the invariant, so Check could pass a fix that fails the brief's own self-test.** The Invariant says "this cannot be met by guarding `publish.publish` for one bundle. It spans the draft-texts pre-pass, the publish call, the fold/merge boundary and the dependent/partner holds". The Success criterion tests only case (i), with B in the same wave, B absent from `publish`/`draft_texts`, one hold line and one control. Cases (ii) `_RetryHalt` and (iii) failed-after-planting are only "a test cell is wanted". The same goes for the "not checked" root that holds every bundle, B in a later wave, and the dependent/`Conflicts with` holds. With a stub publisher the real fold/merge hold paths do not run: `held_unpushed` is filled only under `if not dry:` (`flow.py:4936`, `:4962`). So a filter at `flow.py:4876` alone (`complete` minus the named bundles) turns the one required test green. It would leave case (iii) unplumbed, and dependents built on a line that lacks B. Case (iii) needs its own plumbing: the names live in `redirects`, set in the `finally` at `leaves.py:7541`, while the builder's own exception goes on through `except BaseException` (`:7591-7600`) and carries none of them. The planner should either make cases (ii), (iii), the root case and a dependent-held cell (non-dry, or asserting `_runnable` holds) required parts of the criterion, or narrow the Invariant and Scope to what the criterion checks.
- [ ] **A second unattended run still publishes the forged bundle.** The brief puts it out of scope: "persisting the hold across runs (a later run or a manual `pdca publish` still sees COMPLETE …)". The issue is filed as `sev:critical`, "unevidenced sign-off", and the exposure is an *unattended* flow. After this fix the next `pdca flow` (a resume, the zero-id sweep, a cron rerun) reads B as COMPLETE and opens its draft PR. Nothing in that run knows B was named. So the fix moves the critical outcome one run later instead of closing it. The planned hold line says only "check it by hand, then `pdca publish <B>`", not "do not re-run `pdca flow` over it before you check it". A human should decide whether that is acceptable for P1 / sev:critical. If not, either a minimal persisted marker is in scope, or the hold line and the `docs/04-do.md:1045-1047` amendment must say outright that a later flow run will publish B.
- [ ] **The control cell is not defined well enough to check.** The control cell is "a bundle that reached COMPLETE normally is still published as today". The brief does not say how an offline fixture reaches COMPLETE "normally": through Check gates plus a recorded sign-off, or through a set planted before the run. A planted set matches the forged case byte for byte. A control built that way would only show that a bundle the run did not name is published. That is still a valid control, but the planner should say so, so that Do does not use a harness shortcut that skips the path under test.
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
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 4): rebuilding for the implementation-level findings — **A finished id the operator names gets no Do-named hold.** Where: `template/src/pdca_harness/flow.py:4964`, `template/src/pdca_harness/flow.py:4304`, `template/src/pdca_harness/flow.py:5774-5779`, `template/src/pdca_harness/flow.py:5819`.; **The late-rewrite guard (#695) now fails open for a held bundle the run already folded.** Where: `template/src/pdca_harness/flow.py:5439`, `template/src/pdca_harness/integrate.py:1711`.; **Several production hunks have no test that can fail.** The rubric says "a test must be able to fail". I reverted each hunk alone on the patched tree; every result below left the module at 33/33 green:; **Cell (d): an out-of-run prerequisite under a root named "not checked" never reaches `holds` or stderr.** `_Holding._now` builds its result only from the run's own members (`template/src/pdca_harness/flow.py:4304`: `for n in sorted({d.name for d in self.members})`). Its result feeds both `reasons()`, which fills `holds`, and the one-time hold line. An out-of-run bundle covered by the root naming is therefore held internally: `_held_name` returns True through `_naming` at `flow.py:4362-4371`, and its dependents are held. But it never appears in `holds` and never gets its own "not checked" line. The brief's cell (d) asks for both: "An out-of-run prerequisite (as in (j)) is named too. Each held bundle appears in `holds` and on stderr with the reason 'not checked'". The test does not check this. `template/tests/test_flow_forged_sibling_publish.py:461` only asserts `self._unchanged(_n("90"), err)` and never `holds.get("90") == "not checked"` or a hold line for `issue_90`. So the cell cannot fail on this gap. Fix options: report each covered non-member that appears as an endpoint of a recorded edge in `_now`/`reasons`, and add the two assertions. Or, if that is not intended, amend the criterion.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
