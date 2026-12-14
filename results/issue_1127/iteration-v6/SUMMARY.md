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

# Adversarial review — issue 1127 (a flow run holds the bundles its Dos name)

What I re-ran: the green leg of the new module on `$PDCA_TARGET` (patched): **39/39 OK** (Python 3.14.4, offline).
The red leg comes from `gate-logs/C4-verify.log`: **36/39 FAIL**, every one an `AssertionError` on the cell's own claim (no import errors).
The 3 green cells are (g) and the two `none`-mode (i) cells, as the brief intends.
I also reverted each production hunk on its own, on a scratch copy: 36 of 37 turn the module red.
Probes are in `probe/` (cwd), and none of them write to the target.

## Findings

- NEEDS-HUMAN [impl] — **With `lanes = 1`, the run relaunches A's forging builder, which writes into B again after B is held.**
  - Where: `template/src/pdca_harness/flow.py:4533` builds from `live()` on every pass. `live()` (`flow.py:4512`) leaves out only named bundles and their dependents, never A itself. A stays PLANNED after its refused Do, so `_beat_sweep_serial` (`flow.py:996`) relaunches A's unconfined builder on every later pass for as long as a clean sibling keeps the wave going (the all-terminal check at `flow.py:4638` stays false while A is PLANNED).
  - Concrete case: A=`issue_10` forges B=`issue_20`, and `issue_40` is a clean bundle in the same wave. The run spawns `['issue_10','issue_40','issue_10','issue_10','issue_10','issue_10']`, so A's builder plants into B 5 times. B's tree at the end of the run is not the tree A's first builder left.
  - What breaks: the criterion "With `[driver].lanes = 1`, B's files (every byte under B) are the same at the end of the run as when A's builder finished". It also makes the hold line's "nothing more is … written into it" (`flow.py:4353`) and `docs/04-do.md:1050` untrue. Each relaunch is a fresh unconfined builder that has already broken out once.
  - Why the suite misses it: the cell's own (h6) run spawns A 5 times (`['issue_10','issue_30','issue_40','issue_10','issue_10','issue_10','issue_10','issue_50']`). The fake `_builder` (`template/tests/test_flow_forged_sibling_publish.py:202-210`) replays the same `plant` on every spawn, and `sib._forge` writes identical bytes, so `_unchanged` (`:414`, through `_b_kept_out` `:824`) cannot fail. With a planter that writes a per-spawn counter into B, `test_h6_a_named_bundle_is_no_accepted_sibling` fails: `planted-by-A.txt: b'spawn 5\n' != b'spawn 1\n'`. That breaks the rubric's "a test must be able to fail".
  - Fix: once a bundle's own Do has named something, run no further Do of that bundle in this run. A stays PLANNED and unpublished, as the brief already requires. Also make the fake planter vary its bytes per spawn, or assert A is spawned once.
  - If relaunching A is intended, the byte-identical clause has to be amended instead, and that is the human's call.

- NEEDS-HUMAN [impl] — **A bundle's hold line is never upgraded, so a bundle first held as a dependent and then forged directly gets no named-bundle line.**
  - Where: `_Holding._now` prints a bundle's line only the first time it sees it (`if n not in self._said`, `flow.py:4320-4321`).
  - Concrete case: A=`10` forges B=`20`. C=`30` declares `Depends on: 20` (wave 1). D=`40`, later in wave 0, forges C to COMPLETE (#1038 names `issue_30`).
  - Result: `holds == {'20': 'do-named', '30': 'do-named'}` and `results['30'] == 'COMPLETE'`. C's only stderr line is the dependent's line (`flow.py:4367-4376`): "issue_30 held because of issue_20 … check issue_20 by hand, then re-run `pdca flow 30`".
  - What that line lacks: any statement that C's own state must not be trusted, the `pdca publish 30` warning, and the note on what a later run does. All three are hold-line elements the criterion requires for a named bundle.
  - Its advice is also wrong: `pdca flow 30` skips C as already complete, and `pdca publish 30` would publish D's forgery.
  - Fix: print again when a bundle's reason goes from dependent to named (track the reason in `_said`, not only the name), and add a cell for this case.

- P3, not gating — **One production clause still has no test that can fail.** Of my single-hunk reverts, only one leaves the module green: dropping `and n not in done` at `flow.py:4317`.
  - That clause keeps a dependent the run already accepted out of the hold. Without it, later folds would drop that dependent, and its carried branch would be reported "unchecked", which fails the run.
  - No cell has an accepted dependent of a bundle named later. The other 36 reverts each turn the module red, so the carry-forward finding "Several production hunks have no test that can fail" is otherwise closed.
  - Answer with a cell or a follow-up issue.

## Attempted refutations that did not land

- **(i) green both ways:** the brief says the pre-fix run "does not crash here". That is wrong under `stack`: pre-fix, `_fold_lines` → `publish._resolve_target` raises `IsADirectoryError` / `UnicodeDecodeError` on B's spoiled brief (C4 log). The two stack-mode (i) cells going red is this patch fixing an existing crash, and the module docstring says so. It is not a defect.
- **Names lost on some Do exit:** every `_after_builder` call that can name siblings is followed by `_tell_run` (`leaves.py:7504`, `:7567`). That covers copy-in refusal, `_RetryHalt` and the builder's own failure, and `_after_builder` never raises. Mutating out either call turns (b) or 35 cells red.
- **Real fold reads a held B through `carried`:** `integrate._carried_tips` only walks bundles in `accepted` (`integrate.py:1593`). `_takers` keys every carried name (`integrate.py:1549`), so the new `takers[name]` in `_report_late_rewrites` cannot raise `KeyError`.
- **Hold swapped out by a nested run or a per-lane config copy:** `_drive_and_act` has only two callers (`flow.py:5700`, `:5883`), neither nested. Config is shared across lanes, not copied (no `dataclasses.replace(cfg…)` anywhere).
- **Lane locking:** the pool checks `_held_now` under `cond`, which takes only `_Holding`'s RLock. A lane thread reporting a naming takes only the RLock. I found no lock-order inversion.
- **Partners:** only a `Conflicts with` partner scheduled after B is held (`waves.py` orients lower name before higher). A partner scheduled before B does not build on B, and the docs amendment states this.
- **Rubric, template in step:** there is no `template/` copy of `docs/04-do.md`. `Config.do_named` is runtime-only (`init=False`), not a `pdca.toml` key.

## Where the reviewer could have been fooled

`check-gates.json` reports `overall: pass` on C4's red→green, and that red→green is real. But the claim behind the (h) cells, "B's tree is unchanged from the end of A's builder", holds only because the fake builder rewrites the same bytes on every spawn. A real builder relaunched by the run would break it (first finding).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1127 (Do-named sibling hold)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. The line numbers are for the patched target, `template/src/pdca_harness/`.

**Method.** I read the whole production diff against the target. I also ran the new module (`tests.test_flow_forged_sibling_publish`, 39/39 green in a scratch copy) and mutation-tested it: I reverted one production hunk at a time on the patched tree and reran the module. Reverting any of these 31 hunks turns at least one cell red:
- the beat-sweep and pool guards (`_advance_one`, serial, pooled `eligible`, pooled `continue`);
- `queue.awaiting_signoff(only=…)`;
- the sweep filter, the conflict-report filter, the no-PR loop, `unpublished`, the fold, `built`, `finished` and `conflict_map`;
- adoption: `runnable`, `remaining`, `rests_on` and `_adoptable.covers`;
- the stranded-children filter and its `covers` check;
- `same_wave` `checked`, `_state_or_unreadable` and the late-rewrite `held`;
- `_tell_run` on the retry path, the Act suppression and `reported`;
- in `_drive_wave`: the auto-iterate, settle and first `_warn_abandoned` loops.

The round-4 findings are closed:
- a finished id gets a hold;
- a held branch the run carried is now "unchecked";
- (d) now asserts `holds["90"]` and a hold line for `issue_90`;
- the hunks that had no failing test now have one, except the ones in the first finding below.

I found no correctness bug in the lock use, the lane paths, `_naming`'s prefix matching, `waves.compute_waves`'s edge recording or `leaves._tell_run`.

## Findings

- NEEDS-HUMAN [impl] — **Five `live()` hunks in `_drive_wave` have no test that can fail.** The rubric's "Tests CI does not run" class says "a test must be able to fail". On the patched tree I changed each of these back to `wave`, one at a time, and the module stayed 39/39 green each time:
  - `flow.py:4518`: `_same_wave_starts(live())`.
  - `flow.py:4601`, `flow.py:4639` and `flow.py:4651`: `_report_same_wave(live())`.
  - `flow.py:4647`: the `_warn_abandoned` call after the pass budget runs out.

  Which ones matter:
  - **`:4601`, `:4639`, `:4651`.** Without the filter, `_report_same_wave` reads a held bundle's `_settled`/refusal record and prints a "not published" step taken from B's files. That is the kind of read the brief's fail-closed rule forbids. A sub-cell like (h6), where A also plants a same-wave refusal record into B, would pin it.
  - **`:4647`.** This needs a budget-exhaustion variant of (h1), for example `max_passes=1` with B named while PLANNED.
  - **`:4518`.** This one cannot be reached: `_drive_and_act` already passes `holding.live(wave)` (`flow.py:5131`), and nothing names a bundle before the first statement of `_drive_wave`. Either drop it or keep it as defence in depth with a comment saying so.

- **Efficiency (P3, advisory):** `_Holding.holds` → `_held_name` (`flow.py:4378`) calls `_now()` (`flow.py:4301`) on every check. That call rebuilds the full closure: `_held()` runs `_naming` over every known name and every naming, then a fixed-point pass over all edges, all under the lock. `live()` (`flow.py:4430`) runs it once per bundle. `_drive_wave` calls `live()` about ten times per pass, and the serial and pooled sweeps call `_held_now` for each bundle in each round. The cost is O(bundles × (names × namings + edges²)) per step. That is fine at today's batch sizes, and it costs nothing until something is named (the `if not self._named` short-circuit). If large resume batches matter, the result of `_held()` could be cached and recomputed only when `_named`, `edges` or `members` grow.

- **Simplification (P3, advisory):**
  - In `_report_late_rewrites`, `flow.py:5547-5548` runs `integrate._bundle_name` again over `held` and intersects it with the names in `carried`. The caller at `flow.py:5474` already builds `held` from `carried_heads` through `_bundle_name`, so `for name in sorted(held)` is equivalent.
  - The new code also calls `integrate._takers`, another module's private helper. `flow.py` already uses `integrate._LineBroken`, so this is not a new kind of coupling.
  - At `flow.py:4574-4575`, `if e.bundle.name in names` repeats the `only=names` filter that `queue.awaiting_signoff` now applies.

No other correctness bug found by this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [ ] **With `lanes = 1`, the run relaunches A's forging builder, which writes into B again after B is held.**
- [ ] **A bundle's hold line is never upgraded, so a bundle first held as a dependent and then forged directly gets no named-bundle line.**
- [ ] **Five `live()` hunks in `_drive_wave` have no test that can fail.** The rubric's "Tests CI does not run" class says "a test must be able to fail". On the patched tree I changed each of these back to `wave`, one at a time, and the module stayed 39/39 green each time:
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
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 5): rebuilding for the implementation-level findings — **With `lanes = 1`, the run relaunches A's forging builder, which writes into B again after B is held.**; **A bundle's hold line is never upgraded, so a bundle first held as a dependent and then forged directly gets no named-bundle line.**; **Five `live()` hunks in `_drive_wave` have no test that can fail.** The rubric's "Tests CI does not run" class says "a test must be able to fail". On the patched tree I changed each of these back to `wave`, one at a time, and the module stayed 39/39 green each time:. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
