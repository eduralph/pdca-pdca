# Build notes: #1127 `flow-hold-publish-of-do-named-sibling`, iteration 3

Target: `eduralph/pdca-harness @ main`, `origin/main` = `bb9d9ec`. `patch.diff` applies
cleanly to `bb9d9ec`: `git apply --cached --check` against an index read from `bb9d9ec`.
"base :N" below is a line on `bb9d9ec`. "now :N" is the same line in the patched tree.

## 1. Starting point

This attempt starts from iteration v2's patch, which applies cleanly to `bb9d9ec`. Its design
is kept. Neither carry-forward rejected it. They rejected its **reach**: a named bundle was
still processed by the rest of its wave, and partner holds read the live briefs. Kept from v2:

- `leaves._hand_named` (now leaves.py:7099-7107) hands #1038's names to the run.
  - It is called before the `_RetryHalt` (now :7494, base after :7482).
  - It is also called in the builder's `finally`, right after `redirects = _after_builder(...)`
    (now :7551-7557, base :7538-7542).
  - So the names reach the run however the Do ends: refused at copy-in, not retried,
    `raise err` (base :7642), or the builder's returned failure.
- `Config.do_named`: a runtime-only field, never read from `pdca.toml` (config.py:363-370,
  next to `defer_settled_rows` at base :361). There is no new config key, so
  `template/pdca.toml.jinja` is unchanged.
- `flow._DoNamed`: a lock-guarded collector. `covering()` fails closed on an unresolvable
  path (now flow.py:4543-4583).
- `_named_by_a_do` (now :4586-4593).
- `_hold_named` (now :4596-4648).
- `UNTRUSTED_HOLD = "untrusted"` (now :3230-3234). It is written into `holds` (now :5315).
- The `_advance_one` skip (now :951-955, base :946-953).
- The `_build_all` filter (now :4255-4256, base :4192).
- The per-wave filter (now :4965-4967, base :4743).
- The `complete` filter (now :5120-5121, base :4876-4877).
- The fold-list exclusion (now :5223-5230, base :4980-4982).
- The no-PR exclusion (now :5284-5290, base :5036-5040).
- The `_runnable` `untrusted=` holds for dependents and partners (now :1282-1291 docstring,
  :1312-1331, :1587-1604).
- The cli docstring and docs/04-do.md.

## 2. The iteration-2 carry-forward, item by item

### P2 / T5: a named bundle was still auto-iterated, settled, pre-applied and signed off in its own wave

**The defect.** v2 dropped a named bundle only from `_build_all` and `_advance_one`. The later
steps of the same pass still walked the whole `wave`:

- auto-iterate (base :4202);
- the settled round (base :4213, which writes the marker at driver.py:240-242);
- the sign-off `pending` list (base :4176 `names`, :4230-4232).

`pending` feeds the pre-apply (`_apply_recorded_decision`) and the session and its
`_apply_decision`. Those write into B:

- `signoff.record` writes §9 (base flow.py:222);
- the decision file is unlinked (:242);
- an `iterate-plan` runs `driver.run_issue` (:252-253), which archives B's files.

**The fix.** In `_drive_wave`, right after the build-all (now :4259-4264), I compute
`live = [d for d in wave if not _named_by_a_do(cfg, d)]` once per pass. That list includes
any bundle the build-all just named. Every later step of the pass reads only `live`:

| Step | Now | Base |
|---|---|---|
| auto-iterate loop | :4272 | :4202 |
| settled round | :4283 | :4213 |
| sign-off queue `names = {d.name for d in live}`, which feeds the pre-apply (:4337-4344) and the session plus `_apply_decision` (:4345-4360) | :4264, :4302-4304 | :4176, :4231 |
| stuck test | :4316 | :4244 |
| exit test | :4361 | :4287 |
| `_warn_abandoned` / `_report_same_wave` | :4322-4324, :4362, :4371-4376 | :4248-4250, :4288, :4296-4300 |

`before` became a dict keyed by name (now :4245, base :4184), so the stuck test can compare
`live` alone. The docstring paragraph is at now :4230-4236.

**Why one `live` list is accurate for the whole pass.** A name can only come from a Do, and Dos
only run inside `_build_all`. The pooled sweep joins every lane before each round returns
(`_run_beat_round_pooled`, flow.py:1021-1027), so no Do is still running after it. None of the
later steps runs a Do:

- `_apply_decision` runs `driver.run_issue` only for `iterate-plan` (or with `apply_now`, which
  is False here). That only archives, and UNPLANNED is in `state.HALTED`.
- `iterate-do` is deferred (`apply_now=False`).
- `_maybe_auto_iterate(apply_now=False)` records its decision through `_apply_decision` and
  rebuilds nothing.
- `driver.settle` runs gate rows only.

**Why a list rather than six predicate calls.** The reviewer suggested adding
`not _named_by_a_do(cfg, d)` to each loop. That gives the same effect at 6+ sites, each
re-walking `_DoNamed.covering()` with its `resolve()` calls per bundle per step. Each site is
one more place to forget. And the reviewer's list missed the stuck test, the exit test and
`_report_same_wave`, which also read B. One `live` (two lines, :4263-4264) puts every step on
the same set.

**Cells** (`NotSignedOffOnceNamed`, test :422-490). A's builder plants a `patch.diff` and an
open-§9 `SUMMARY.md` into B, so B reads AWAITING_SIGNOFF, plus one of the following:

- a planted `accept` decision;
- a planted `iterate-plan` (the reviewer's "archives the named bundle's files" case);
- nothing more (so the stub sign-off session, which accepts, comes next);
- a `pending` settled gate row;
- an `[impl]` advisory finding with `auto_iterate = True`;
- a planted same-wave refusal record.

Each cell asserts:

- B's **whole file tree** is byte-identical to how A's builder left it. This is stronger than
  the SUMMARY.md-only assertion the reviewer proposed.
- B still reads AWAITING_SIGNOFF.
- No session was opened over B.
- B's hold line gives `pdca flow 2` and "(now AWAITING_SIGNOFF)".

### C5: partner holds used the live conflict map

**The defect.** v2's `_runnable` found the partners of a named bundle in the live briefs. A
builder that deleted B's `Conflicts with` edge therefore freed partner C. The scheduler had put
C one wave after B (waves.py:390-397) so that it would build on a line holding B's work.

**The fix.** `_drive_and_act` keeps `known_conflicts` (now flow.py:4813-4819), the union of every
`waves.conflict_map` the run has read. Each wave reads the live briefs just before `_runnable`
(now :4982-4984). Wave 0 reads them before any Do of the run, so the union holds every edge
`compute_waves` levelled the waves by. `_runnable` takes it as `named_conflicts` (now :1153,
:1298) and reads only the partners of **named** bundles off it (now :1312-1315).

The partners of `held_unpushed` / `held_conflict` / `held_base` keep the live map (now
:4991-4993). v2 had added `or held_named` to that `conflicts=` argument. I reverted it, because
named partners no longer read that argument.

**Cell:** `ADependentOfIt.test_a_partner_whose_edge_the_builder_deleted_is_held_too`
(test :681). B's brief declares `Conflicts with: 3`, and A's builder deletes the line. C must
be held with "`Conflicts with` issue_2", stay unbuilt and unpublished, and remain PLANNED.

## 3. Same-class fixes beyond the carry-forward

I walked every step between the naming Do and `_hold_named` that reads a bundle's files as
the run's own:

- **Split adoption.** `_adopt_split_children` (base :4873-4875) reads `state.CLOSE_MARKER` and
  `split.LINEAGE` from the bundle. A forged split record in B would adopt, drive and publish
  its "children" on B's say-so.
  - Fix: filter with `do_named.covering(d) is None` (now :5103-5114).
  - Not `_named_by_a_do`: `cfg.do_named` has already been restored at that point (:5101-5102),
    so `_named_by_a_do` would read False.
  - Cell: `NoChildAdoptedFromIt` (test :713). Bundle 4 stays PLANNED and undriven, and no
    "adopted children" line is printed.
- **The end-of-wave report.** `_report_same_wave` prints the `why`/`step` text of a bundle's
  `state.SAME_WAVE_REFUSAL` file, so planted text would print as the run's own words. It now
  reads `live` (in the table above). Cell:
  `test_a_refusal_planted_in_it_is_not_reported_as_the_runs` (test :478).
- **The stuck test.** Over `wave`, the change A's builder made in B counted as the wave's
  progress. That spent a second pass and rebuilt A. It now reads `live` (:4316). Cell:
  `test_what_it_reads_moves_the_wave_no_further` (test :402) asserts `spawned == ['issue_1']`.
- **Hold-line wording for a bundle that is not COMPLETE** (now :4640). It now reads "will drive
  issue_N on from the state it reads then (now <state>)". v2 said "build or publish it", which
  is wrong for an AWAITING_SIGNOFF bundle (its next step is a sign-off). The step stays
  `pdca flow <id>`.
- **`cli._results_rc` docstring** (now cli.py:786-792). This answers v2's code-review P3: an
  `"untrusted"` hold gives 3 for a bundle that reads COMPLETE and 1 for one that does not.
  Docstring only; behaviour is unchanged.
- **docs/04-do.md** (now :1048-1068). The #1127 bullet now lists every step that leaves a named
  bundle alone, including no Plan, Do or Check, and states the edge rule ("every `Conflicts
  with` edge the run has read since it set its waves"). It still says that a later `pdca flow`
  or `pdca publish` takes the bundle as it reads.
- **V2 is pinned now.** A new cell, `test_nor_by_a_later_pass_of_its_wave` (test :386), uses a
  third bundle C that builds cleanly and is accepted while A stays PLANNED. That forces a
  second pass, whose Plan pre-pass would plan B, whose brief was deleted. The cell asserts the
  second pass ran: "a full pass made no progress" is printed only by pass 2, because pass 1
  ends in C's sign-off. Before this cell, removing the `_build_all` filter turned nothing red.

## 4. Rejected alternatives, with their costs

- **For C5, the union map for every partner hold**, not only named ones. This changes
  #629/#674/#738 for a legitimate mid-run edge drop: an `iterate-plan` re-plan by the run's own
  Plan leaf rewrites a brief. That would be a behaviour change to three existing holds, in a
  case with no forger in it. I did not try it, so I make no claim about which of their tests
  would move. The named-only map costs the 1 parameter plus 2 lines in `_runnable`
  (:1298, :1314).
- **For C5, a snapshot of every brief under the bundle root at the start of the run.** That
  reads every brief under the root, not only the run's, and still misses an adopted child's
  edges. The per-wave union reads only the run's bundles (`waves.conflict_map(cfg, bundles)`,
  already called each wave at base :4762) and picks up an adopted child's edges at its first
  wave. Cost: 3 lines (:4982-4984).
- **A filter at each site instead of `live`.** See the P2 section: 6+ predicate sites against
  2 lines, and the sites the reviewer did not list would still read B.

## 5. Residuals (not fixed; for the human)

- **`_warn_stranded_split_children`** (base :4383-4466, called at the end of the run, now
  :5277) reads the split records of every bundle of the run, named or not. A named COMPLETE
  bundle carrying a forged split record can make this end-of-run **report** print "drive them
  with `pdca flow X`" for its "children".
  - It drives, builds and publishes nothing, and B's own hold line comes first.
  - Fix sketch: pass `held_named` in, and skip a parent that is in it in the walk. That is one
    new parameter, one call-site argument and a 1-2 line filter (about 4-6 lines) plus one cell.
  - Left out to keep the patch on the publish path. I suggest a P3 follow-up.
- **Deferred findings.** The deferred-findings.json items both carry-forwards hand to the
  human (5 per round, "need human judgment, not build work") are untouched. They include the
  persisted hold, which the brief puts out of scope; a follow-up is the human's call per the
  brief's "Plan-review response (2)".

## 6. Refuting my own test

**(a) Is the red genuine? Yes.** The C4 runner (`engine/scripts/run-verify.sh`) reverts the
production hunks with `git apply -R --exclude=tests/* --exclude=template/tests/*`:

- green leg: "Ran 26 tests … OK";
- red leg: "Ran 26 tests … FAILED (failures=25)", where the one green cell is `Control`, green
  in both legs by design;
- verdict: "PDCA-EVIDENCE: C4 PASS — red without the fix, green with it".

Every red-leg assertion is the defect itself:

| Count | Red-leg assertion |
|---|---|
| 11 | `'2' unexpectedly found in ['2'] : issue_2 was published` |
| 4 | no hold line for issue_2 |
| 1 | issue_2's Do spawned from the rewritten brief |
| 2 | issue_2 planned again |
| 1 | B's files archived into `iteration-v1/` (planted iterate-plan) |
| 2 | B's §9 written `Outcome: merged-wider` (planted accept; stub session) |
| 1 | B's SUMMARY.md re-assembled (settled round) |
| 1 | `auto-iterate.json` written into B |
| 1 | `['issue_1', 'issue_1']` (A rebuilt because B's change moved the wave) |
| 1 | the run's own no-PR line where the hold line belongs |

The mutation table (§7) shows each piece of the fix is load-bearing on its own.

**(b) Does the test drive the production path? Yes.**

- Every cell calls `flow.flow_ids`: the real wave loop, `_drive_wave`, `_runnable`, the real
  Do (`leaves.do_build`) and the real #1038 check (`_siblings_changed`).
- Only the builder's spawn is faked: `leaves._invoke_leaf_resilient`, or `leaves._invoke` under
  the real retry wrapper in the retry cell.
- The reviewer and sign-off leaves are the real stubs. The sign-off session is recorded, then
  the real stub runs.
- `publish.draft_texts`, `publish.publish`, `_fold_lines`, `merge.merge_wave` and
  `leaves.do_plan` are recorders, so the cells see what the run hands each one.
- C5 gate: "1 added driver-suite test(s) import the production package 'pdca_harness'".

**(c) Does the fixture include the fault? Yes.**

- The forging builder really writes into B's directory during A's real Do, between the real
  launch record and the real post-builder check. #1038 itself names B:
  `_refused_naming` asserts its "must not be trusted" line with B's path.
- The root cell really renames the bundle root and puts a symlink in its place.
- The retry cell's first attempt really plants, then fails transiently.
- The edge cell's builder really deletes the edge.
- The split cell really writes the close marker and the lineage file.
- The control plants byte-identical COMPLETE bytes before the run, with no Do naming them, and
  is published. So the hold keys only on "named by a Do of this run".

## 7. Mutation table

Each row removes one piece of the fix in the worktree, runs the C4 runner and records the
green-leg reds. `.mutate.py` restores the file byte for byte; `sha256sum -c` confirmed both
files restored afterwards.

| Piece removed | Cells red (of 26) |
|---|---|
| M1 auto-iterate loop over `wave` | 1: `test_it_is_not_auto_iterated` |
| M2 settle loop over `wave` | 1: `test_its_settled_round_is_not_run` |
| M3 sign-off queue over `wave` | 4: decision, iterate-plan, session, auto-iterate cells |
| M4 stuck test over `wave` | 1: `test_what_it_reads_moves_the_wave_no_further` |
| M5 stuck-branch `_report_same_wave(wave)` | 1: the planted-refusal cell |
| M6 named partners off the live map | 1: the deleted-edge partner cell |
| M7 adoption not filtered | 1: `test_a_split_record_planted_in_it_adopts_nothing` |
| M8 exit test over `wave` | **0**, see below |
| V1 `_advance_one` skip | 1: rewritten-brief cell |
| V2 `_build_all` filter | 1: `test_nor_by_a_later_pass_of_its_wave` |
| V3 hold skip keyed on `published` not `pushed` | 2: both `AfterAPublishThatOnlyTried` cells |
| V4 fold-list exclusion | 1 |
| V5 no-PR exclusion | 1 |
| V6 step always `pdca publish` | 11 |
| V7 pre-retry hand-off | 1: the `_RetryHalt` cell (b) |
| V8 `finally` hand-off | 24 |
| V9 `untrusted=None` | 5 (dependents ×3, both partner cells) |
| V10 per-wave filter | 1: the root cell (d) |
| V11 `complete` filter | 11 |

**M8 is unpinned by design.** The exit test over `wave` and over `live` differ only when every
live bundle is terminal and a named one is not. The naming Do's own bundle is refused, so it
is live and non-terminal in the pass that names. It becomes terminal only if a later Do of it
in the same wave succeeds. Then the `wave` form spends one more pass (`used` + 1 against the
run's pool) that drives nothing and ends on the stuck test, which reads `live`. A cell for it
would need a later wave whose budget the extra pass exhausts. I kept `live` so the exit test
reads the same set as every other step of the pass, as the docstring says (now :4233-4234).

## 8. Gates run (through the project's runners, from the instance root, under `timeout`)

- **C4** `run-verify.sh`: PASS (§6).
- **C5** `run-prod-path.py`: PASS.
- **T2** `run-docs-check.sh`: "docs lint clean, site render + link audit clean".
- **T3** `run-suite.sh`: the driver suite "Ran 3993 tests", the root suite 56. The 5 failures
  and errors are the sandbox, not the patch; v2 saw the same 5:
  - 3 root errors: `copytree` of the worktree hits the sandbox's placeholder `.mcp.json` /
    `.claude/*` (`PermissionError`) in `test_render_and_run`, `test_render_cli_name` and
    `test_update_compat`;
  - 1 driver error: `socket.AF_UNIX` denied (`test_leaf_workspace_admission`);
  - 1 driver failure: bwrap trust on this host (`test_leaf_sandbox_install`).
  - Every suite that imports or mocks `flow`/`leaves`/`config`/`cli` passed. These include
    `test_unconfined_sibling_bundles`, `test_flow_conflict_partner_hold`,
    `test_flow_same_wave_conflict`, `test_flow_hold_exit_code`, `test_flow_no_pr_hold` and the
    `_drive_wave` pass-pool tests. T3 ran the test module at 24 cells. The two cells added
    afterwards (test-only) ran in C4 and in every mutation run.
- **Commit hooks.** The target has no formatter or linter (no hook or workflow runs one). Its
  `.pre-commit-config.yaml` has two hooks:
  - `forbid-machine-local-files`: no changed path matches its regex.
  - gitleaks: I ran `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` over each
    changed file and over `patch.diff`, and all were clean.
  - I did not run `pre-commit` itself. Its staged-blobs hook reads stage-0 blobs, which would
    mean staging in this worktree (the test file is intent-to-add only).
- All added lines are ≤100 columns, with no tabs or trailing whitespace. Every touched Python
  file parses.

## 9. Housekeeping

- External dependencies: none, as the brief says. There is no NEEDS-HUMAN external-dependency
  item.
- Hidden helper files in the output directory are not deliverables: `.c4-run.log`,
  `.t3-run.log`, `.t2-run.log`, `.c5-run.log`, `.mutate.py`, `.mutation-run.log`,
  `.pre-mutation.sha`, `.check-index`.
- The worktree is left at `bb9d9ec` plus the patch. The test file is intent-to-add only.
  Nothing is committed, pushed or opened as a PR. The sandbox placeholders (`.mcp.json`,
  `.claude/*`) were not touched.
