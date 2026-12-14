# Build notes — issue 1127 / flow-hold-publish-of-do-named-sibling (iteration 2)

Target: eduralph/pdca-harness @ main. The worktree is at bb9d9ec (`origin/main`). Citations
marked "base :N" are bb9d9ec. Plain `flow.py:N` and similar are lines in the patched
worktree, i.e. base + this `patch.diff`.

## Starting point

The carry-forward does not reject iteration 1's approach. It names two implementation-level
findings in it, so I applied iteration 1's `patch.diff` (it applies cleanly on bb9d9ec) and
fixed both findings on top of it. The other 5 findings are in `deferred-findings.json` and
are the human's call, not build work, so I left them alone (see "Not addressed" below).

The approach I kept from iteration 1:
- `_hand_named` hands what #1038 named to the run, from every way a Do ends
  (leaves.py:7099-7107; called at :7494 before a retry and at :7557 in the builder's
  `finally`).
- `cfg.do_named` is a runtime-only Config field (config.py:363-370).
- The run's collector is `_DoNamed` (flow.py:4522-4562), and `_hold_named` holds the named
  bundles (flow.py:4575-4626).
- The wave loop drops held bundles from `complete`, from later waves and from `_runnable`.

## Finding 1 — a named bundle in the same wave was still built

Iteration 1 took the hold only after `_drive_wave` had driven the whole wave (base :4865).
A bundle B named by A's Do, still PLANNED (A rewrote only B's `brief.md`), was then built
in that same wave, from that brief. Meanwhile the docs and a comment said the run "does not
build" it.

Of the two fixes offered, I chose the stronger one: skip named bundles inside the beat
sweep, then word the docs and comments to say exactly what is now true.
- **Why not rewording alone.** That leaves B planned, built (by an unconfined builder),
  checked and offered for sign-off from bytes another builder planted. That is exactly the
  state #1038 says not to trust, and it costs a Do, a Check and a human's attention.
- **Cost of the skip.** 12 code lines: a 3-line predicate plus 5 filtered expressions,
  laid out below. Rewording alone would change about 6 lines of docs and comments. Both
  versions reword the docs anyway.

The changes:
- `_named_by_a_do(cfg, d)` (flow.py:4565-4572): `cfg.do_named` is the run's `_DoNamed` and
  covers `d`. It is False outside a wave and when nothing has been named. `covering()`
  returns early on an empty collector (flow.py:4549-4550), so a run that names nothing
  pays nothing.
- `_advance_one` (flow.py:954-955, base :946-953) returns False for a named bundle, so no
  beat of it starts. That covers the serial sweep (base :989) and the pooled one (base
  :1042), including a bundle named earlier in the same round. A beat another lane had
  already started runs to its end; that is the documented lanes>1 limit.
- `_drive_wave` filters named bundles out of `_build_all` (flow.py:4242-4243, base
  :4192). Without this, the Plan pre-pass of the next pass would re-plan a bundle that
  A's builder left UNPLANNED: `_plan_if_unplanned` → `leaves.do_plan` (flow.py:847-855).
- `_warn_abandoned` no longer names a named bundle (flow.py:4301-4303 and :4351, base :4248
  and :4296). Otherwise the run printed "resume with `pdca flow 2`" next to the hold line's
  "check it before running either". The hold line, printed once the wave has been driven,
  is that bundle's one line. Every named bundle of the wave gets one: it is in `bundles`,
  and none of the wave is in `pushed` yet.
- The wording now matches the code:
  - docs/04-do.md:1048-1064;
  - the comment at flow.py:4779-4784;
  - the `_drive_and_act` docstring;
  - `_hold_named`'s docstring;
  - the hold line ("From here on this run does not build, draft, …").

The docs claim only this: the run no longer plans or builds the bundle once it is named, and
holds it from publish, draft, fold and merge once the wave has been driven. They do not claim
that sign-off, the settled round or auto-iterate skip it in that wave. Those are untouched;
see the deferred items.

## Finding 2 — the skip keyed on an attempted publish

`published.add` (base :4915, flow.py:5120) runs even when the texts failed. So a bundle tried
in wave 0 and named in wave 1 got no hold line and no `"untrusted"` hold. Its last word was
the run's own "fix and run `pdca publish 2`".
- `_hold_named` now takes `pushed` (flow.py:4575-4576, :4594; call at :5080). `pushed`
  holds the bundles whose `_publish_bundle` pushed their branch this run (base :4910,
  :1085-1114). A bundle pushed before the Do named it is past holding: the push cannot be
  taken back, and #1038's own line names it. A bundle whose publish only got as far as
  trying (texts failed, or publish stopped before the push) is held. So is every named
  bundle in a dry run, which pushes nothing; that matches the brief's "A dry run never
  'publishes' B either".
- **Fold list** (flow.py:5188-5191, base :4982). Such a B is already in `accepted`, so it
  is now kept out of later folds. In a real run it is already in `held_unpushed` (base
  :4963-4969), so this changes only the dry-run plan. It never removes a branch that a
  fold put on the line.
- **End-of-run no-PR check** (flow.py:5250, base :5040). In none mode, publishing for real,
  `_check_no_pr` would print a second "flow: issue_2 held — its accepted patch is on no
  PR … Publish it with …" line. That masks the hold's "check it by hand first", which the
  brief's none-mode case forbids. Held bundles now skip that check.
- **Rejected: key on "publish returned 0" instead of `pushed`.**
  - `_publish_bundle` returns only `pushed` (base :1114). 18 test modules mock it to return
    a bool (`grep -l 'mock.patch.object(flow, "_publish_bundle"' template/tests/*.py`), so
    changing the return shape means editing all 18.
  - An out-parameter avoids that (about 5 lines), but its semantics are worse. A bundle
    pushed and folded in wave k' would then be dropped from every later fold list once
    named. `integrate._carried_tips` checks only the listed bundles for a rewritten carried
    branch (integrate.py:1593), so that drop would silently weaken #633's rewrite check for
    a branch that is still on the line.
  - **Residual, for the human:** a bundle whose branch was pushed but whose `gh pr create`
    then failed counts as pushed, so it is not held. #1038's line and #926's end-of-run
    no-PR line both name it.

## Also changed (iteration-1 code-review P3s, cheap and in the touched lines)

- **The step follows the state** (flow.py:4612-4619). Iteration 1's hold line always ended
  in `pdca publish <id>`, which refuses a bundle that is not COMPLETE. The line now says
  `pdca publish <id>` for a COMPLETE bundle (the criterion's case, forged B) and
  `pdca flow <id>` otherwise. After Finding 1's skip, a held bundle left PLANNED is a
  primary outcome, not a corner case. The docs say so too (docs/04-do.md:1055-1056).
- **`cfg.find_bundle` is called once per prerequisite** in `_runnable` (flow.py:1317-1321).
- **Not changed:**
  - `_runnable`'s dependent and partner lines keep "publish them (`pdca publish <id>` …)",
    which names the goal they wait for.
  - The duplicated path test (`_same_path` vs `covering`) only affects wording.
  - The transitive-dependent wording (`D` of `C` of `B`) is held fail-closed by the generic
    unmet-prerequisite rule.
  These are P3 follow-up material.

## Not addressed (deferred by the carry-forward to the human)

- **The sign-off band of the wave in which B is named.** `_apply_recorded_decision` (base
  :4264-4268) and `run_signoff_batch` (base :4273) still offer a named B that reads
  AWAITING_SIGNOFF, and so do the settled round and auto-iterate. Finding 1's skip covers
  the Plan/Do/Check beats only. Whether the hold should also cover sign-off is the deferred
  question.
- **A bundle in the run that depends on a named bundle outside the run's ids** is not held
  (`_hold_named` walks only `bundles`).
- **The 3 plan-level items** (criterion breadth, persisted hold, control definition). The
  brief's revision already answers them.
- **The brief's sign-off question stands.** Should a follow-up be filed for a persisted hold
  (P1 / sev:critical exposure on unattended re-runs)? The hold line and docs say outright
  that a later `pdca flow` or `pdca publish` publishes B.

## Test: template/tests/test_flow_forged_sibling_publish.py (16 cells)

It drives the real `flow.flow_ids`, the real wave loop and the real Do
(`driver.advance` → `leaves.do_build` → `_do_build_launch`, with the real
`_sibling_record` / `_siblings_changed`), offline, beside a local git clone target.
- The builder is the `generic` family, unconfined. Only its spawn is faked:
  `leaves._invoke_leaf_resilient`, or `leaves._invoke` for the retry cell so the real retry
  wrapper runs.
- Recorders replace the sinks: `publish.draft_texts`, `publish.publish`,
  `flow._fold_lines` (now one list per fold call), `merge.merge_wave` and, new,
  `leaves.do_plan`.
- It imports only symbols on `main`.

Cells added this iteration:
- `NotBuiltOnceNamed.…rewritten_is_not_built` (Finding 1). A's builder appends to B's
  brief; B stays PLANNED. Asserts:
  - B's Do is never spawned and B is never planned;
  - no `flow:   issue_2 [` resume line;
  - one hold line with `pdca flow 2` and "(now PLANNED)".
- `NotBuiltOnceNamed.…removed_is_not_planned_again` (Finding 1, the Plan pre-pass). A's
  builder deletes B's brief, so B is UNPLANNED and a second pass runs. B is never handed to
  `leaves.do_plan`.
- `AfterAPublishThatOnlyTried.…texts_failed_in_an_earlier_wave_is_held` (Finding 2, stack,
  dry run).
  - Setup: B is built cleanly in wave 0 and its texts fail. A (`Depends on: 2`) plants into
    B in wave 1. C (`Depends on: 1`) adds wave 2, so a fold runs after wave 1.
  - The cell asserts the order first (`spawned[:2] == [issue_2, issue_1]`).
  - Then B's one hold line, `holds["2"] == "untrusted"`, B never published, B in fold 0
    (planned before the naming) and in no later fold.
- `AfterAPublishThatOnlyTried.…none_mode_publishing_for_real…` (Finding 2, the no-PR
  check).
  - none mode with a non-stub publisher, so `no_pr` runs.
  - The forger is C. `compute_waves` orients a `Conflicts with` pair by name (waves.py:391-
    392), and none mode builds a `Depends on` only after a merge. My first draft had A as
    forger, ran A first and passed vacuously. I caught that from the recorders, swapped the
    forger, and added `spawned[:2] == [issue_2, issue_3]` so it cannot pass that way again.

Cells kept from iteration 1: (a) at copy-in, plus `--no-publish`; (b) `_RetryHalt`; (c)
raise and returned failure; (d) the root not checked (C's step is now `pdca flow 3`); (e) a
later wave; (f) a dependent in stack, merge and none, plus a `Conflicts with` partner; (g)
the control.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** I ran `engine/scripts/run-verify.sh`, the project's C4 runner,
  on this `patch.diff` with `PDCA_BUNDLE=$PDCA_DO_OUTPUT` and `PDCA_WORKTREE` set.
  - Green leg: `Ran 16 tests … OK`.
  - Red leg, production hunks reverted: `Ran 16 tests`, `FAILED (failures=15)`, then
    `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Every red is the defect, not a wording mismatch:
    - 10 cells fail on `'2' unexpectedly found in ['2'] : issue_2 was published`, so
      `publish.publish(cfg, "2", dry_run=True, …)` is really reached on the red leg, as the
      brief asked me to confirm.
    - The rewritten-brief cell fails on `issue_2's Do was spawned` (spawned
      `['issue_1', 'issue_2']`).
    - The removed-brief cell fails on `issue_2 was planned again`.
    - `--no-publish` and the texts-failed stack cell fail on `want one hold line`.
    - The none-mode cell finds only the no-PR line naming issue_2.
  - Control (g) is green on both legs. Afterwards `git apply -R --check patch.diff` is clean
    on the worktree, so it is exactly base + patch.
- **(b) Production path? Yes.** Real `flow_ids` → `_drive_and_act` → `_drive_wave` →
  `_build_all` → `_advance_one` → `driver.advance` → `leaves.do_build`. The real
  `_hand_named`, `_named_by_a_do`, `_hold_named`, `_runnable` and the real end-of-run
  `_check_no_pr` decide. Only the model CLI spawn, the Plan leaf and the publish, fold and
  merge sinks are replaced, and only to record what they are handed.
- **(c) Fixture includes the fault? Yes.**
  - A's builder really writes into `results/issue_2/` after A's launch record, and #1038
    really names it. Each cell asserts the `leaves: issue_1 … must not be trusted` line
    naming B's path; the none-mode cell asserts issue_3's.
  - The root cell really moves the root and links it back.
  - In the texts-failed cells, B is really built, checked and accepted (stub sign-off)
    before it is forged.
  - The control's B' holds the same `_forge` bytes, planted before the waves by no Do.

### Mutation runs

Each run removes one piece of the fix in place, runs the module, and restores the file in a
`finally` (restore checked byte-equal). Every piece turns at least one cell red:

| Removed | Red cells |
|---|---|
| `_advance_one` skip (flow.py:954-955) | rewritten-brief |
| `_build_all` filter (flow.py:4243) | removed-brief |
| both `_warn_abandoned` filters (:4302, :4351) | both NotBuiltOnceNamed |
| `_hold_named` keyed on `published` again (:5080) | both texts-failed |
| fold-list exclusion (:5191) | texts-failed stack |
| no-PR exclusion (:5250) | none-mode real publisher |
| step always `pdca publish` (:4619) | both NotBuiltOnceNamed, root (d) |
| pre-retry hand-off (leaves.py:7494) | (b) |
| `finally` hand-off (leaves.py:7557) | 14 of 16 |
| `untrusted=held_named` to `_runnable` (:4958) | (f) ×3 and the partner cell |
| per-wave filter (:4934) | root (d) |
| `complete` filter (:5082) | 9 |

## Gates I ran

- **C4** (`run-verify.sh`): PASS, as above.
- **T3** (`run-suite.sh`, both roots, through the project's runner under `timeout`).
  - Driver suite: `Ran 3985 tests`, 1 failure, 1 error, 19 skipped. That is 3981 + 4 new
    cells.
  - Root suite: `Ran 56`, 3 errors.
  - All 5 are my sandbox, the same 5 iteration 1 recorded:
    - The root-suite errors are `shutil.copytree` of the worktree hitting the sandbox's
      unreadable placeholders (`[Errno 13] Permission denied: '…/.mcp.json'`).
    - `test_publisher_gh_finds_no_login_in_the_os_keyring_either` fails on socket creation:
      `PermissionError: [Errno 1]`.
    - `test_real_installed_copy_nests` fails because the host's bwrap copy is not trusted
      inside my sandbox.
  - Every suite that imports or mocks `flow`, `leaves` or `config` passes. After the last
    edit (the `find_bundle` simplification) I re-ran my module plus
    `test_unconfined_sibling_bundles`, `test_flow_conflict_partner_hold`,
    `test_flow_same_wave_conflict`, `test_flow_hold_exit_code`, `test_flow_no_pr_hold` and
    `test_flow_wave_mode_none`: 154 tests, OK.
- **T2**: `docs/publishing/tools/lint_docs.py` → `lint_docs: OK`. I did not run the site
  render: in iteration 1 it failed only on the sandbox's 403 for cdn.jsdelivr.net. The
  amendment adds no link. Check's T2 and host-ci-docs rows run it with network.
- **Commit hooks.** The target's `.pre-commit-config.yaml` is only the secret guard
  (gitleaks, forbid machine-local files); there is no formatter. The patch adds no
  credentials or local files. No added line exceeds 100 columns.

## Housekeeping

`.t3-run.log` and `.c4-run.log` in my output directory are the logs of the two runner calls
above. They are not among the three outputs, and the driver does not copy them. The T3 log
was first written inside the worktree (`template/.t3-run.log`) and moved out once the run
ended, so the worktree is base + patch only.
