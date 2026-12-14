# Build notes: #1127 `flow-hold-publish-of-do-named-sibling`, iteration 4

Target: `eduralph/pdca-harness @ main`, `origin/main` = `bb9d9ec`. `patch.diff` applies
cleanly to `bb9d9ec`: `git apply --cached --check` against an index read from `bb9d9ec`.
"base :N" below is a line on `bb9d9ec`. "now :N" is the same line in the patched tree. All
paths are under `template/src/pdca_harness/` unless shown otherwise.

## 1. Starting point

This attempt starts from iteration v3's patch, which applies cleanly to `bb9d9ec`. Its design
is kept. The iteration-3 carry-forward did not reject it. As in rounds 1 and 2, it rejected
the patch's **reach**: two more readers of the run's bundles still took a Do-named bundle at
its word. Kept from v3, unchanged in this round:

- `leaves._hand_named` (now leaves.py:7099) hands #1038's names to the run. It is called
  before the `_RetryHalt` (now leaves.py:7494) and in the builder's `finally` (now
  leaves.py:7557), so the names reach the run however the Do ends.
- `Config.do_named` (now config.py:369): a runtime-only field (`init=False`, never read from
  `pdca.toml`, as `defer_settled_rows` at config.py:362). There is no new config key, so
  `template/pdca.toml.jinja` is unchanged.
- `flow._DoNamed` (now flow.py:4590), `_named_by_a_do` (now :4654), `_hold_named`
  (now :4666), `UNTRUSTED_HOLD` (now :3240).
- The `_advance_one` skip (now :951), the `_build_all` filter, `live` in `_drive_wave`, the
  per-wave filter (now :5045), the `complete` filter (now :5201), the fold-list and no-PR
  exclusions (now :5310), and `_runnable`'s `untrusted=` / `named_conflicts=` holds
  (call at now :5072).
- cli.py:788 (docstring) and the docs/04-do.md bullet (now :1048-1072).

This round changes three files relative to v3, measured with `git diff --stat` between an index
holding base+v3 and the worktree: `flow.py` 201 lines, the test module 160 and
`docs/04-do.md` 38. `leaves.py`, `config.py` and `cli.py` are the same as in v3. The module
goes from v3's 26 cells to 30.

## 2. The iteration-3 carry-forward, item by item

### 2.1 C5 / adversary: the same-wave accept check counted a Do-named bundle as an accepted sibling

- **Cause.** `_same_wave_siblings` (base :330, filter base :341-343) took every COMPLETE bundle
  of `same_wave.wave`. A forged B reads COMPLETE, so #782's check of D's accept merged D's
  change onto the line with B's planted patch. A clash then refused D, and the refusal named B
  as "accepted".
- **Fix.** `_same_wave_siblings(cfg, d, same_wave)` (now :331) drops a bundle for which
  `_named_by_a_do(cfg, s)` holds (filter now :345-348). Its one caller, `_same_wave_refused`,
  passes `cfg` (now :317). The docstrings of both and of `_named_by_a_do` say so.
- **Why `_named_by_a_do` and not `held_named`.** The check runs inside `_drive_wave`, while
  D is signed off. `_hold_named` fills `held_named` only after the wave has been driven
  (now :5199). In the wave where A's Do names B, a `held_named` filter would therefore be
  empty. `cfg.do_named` is set around exactly that band (now :5176-5181), so
  `_named_by_a_do` knows B from the moment A's Do names it.
- **Cell.** `NoSayInAnAccept.test_it_refuses_no_accept_of_its_wave` (test :859-883).
  - Setup: stack mode, publishing on, a non-stub publisher (`LeafConfig(mode="command")`).
    Bundle 4 `Conflicts with` A, so wave 0 (A, B, D) is not the last wave. Those are #782's
    four conditions (now :5170-5173).
  - A's builder plants into B a real patch that adds `new.txt`, which D's own patch also
    adds, and makes B read COMPLETE.
  - It asserts that D is accepted (COMPLETE) and published, with no `cannot accept` line, no
    "same-wave" in D's `SUMMARY.md` and no `state.SAME_WAVE_REFUSAL` file. It also asserts
    that B is refused-naming and held.
- **Binding.** Mutation R1, which removes the filter, turns this cell red on
  `'flow: issue_3 — cannot accept' unexpectedly found`. So the real #782 merge check runs in
  this cell and refuses D on B's account without the fix.

### 2.2 T5 / adversary: a split record planted in a held bundle still sent the human to drive its "children"

- **Cause.** `_warn_stranded_split_children` (base :4328, called at base :5029) read the close
  marker and split record of every bundle in the drive set, and of every seed. Its parent
  check was `if parent.name in reported or not _split_marked(parent)` (base :4370). It then
  printed "drive them with `pdca flow X`" for children named only by a forged record.
- **Fix.** The function takes `untrusted: _DoNamed | None` (now :4432). The call passes the
  run's `do_named` (now :5358).
  - A parent that a Do of the run named is not examined at all (now :4481-4484), and its
    record is not read.
  - The check uses `covering(parent)` on the run's `_DoNamed`, not `held_named`. A seed is
    never added to `bundles` (docstring now :4462-4466), and `_hold_named` walks only
    `bundles`, so a named seed parent is never in `held_named`. Mutation R2b skips a named
    parent only when it is in the drive set, which covers every bundle in `held_named` and
    possibly more. It still leaves the seed-parent cell red, so a `held_named` filter would
    too.
- **Cells.**
  - `NoChildAdoptedFromIt.test_a_split_record_planted_in_it_adopts_nothing` (test :753).
    This is v3's cell, now with `assertNotIn("left in-flight")` and
    `assertNotIn("pdca flow 4")`.
  - New: `test_a_seed_parent_it_named_sends_no_one_to_its_children` (test :779).
    - Setup: P (5) is split before the run, and its child 6 is already done. P is an id of
      the run, so it is a seed, examined before any Do.
    - A's builder adds 8, which waits PLANNED outside the run, to P's record.
    - Asserts: #1038 names P; 8 is not spawned and still reads PLANNED; no "left in-flight";
      no `pdca flow 8`.
- **Binding.** R2 (parent filter removed) turns both cells red. R2b (filter only for a parent
  in the drive set) turns the seed-parent cell red.

### 2.3 Code-review P3s

- **The pass-budget hint was not filtered** (base :4790). It is now
  `[... if d.name not in held_named]` (now :5099), with a comment. No cell pins it, because it
  cannot be reached with anything in `held_named` under today's arithmetic. The comment
  already in the tree (now :5094-5096) names an allowance of 0 as the only input that reaches
  it. That allowance breaks at k=0, before any Do runs, so nothing has been named yet. The
  filter is there so that the guard, which stays for "a wave that came to spend more than it
  was handed", does not name a held bundle with a plain resume hint.
- **Path logic was duplicated** between `_same_path` and `_DoNamed.covering`. Both now use one
  `_path_forms(p) = {Path(p).absolute(), Path(p).resolve()}` (now :4718-4722):
  - `covering` (now :4619-4628) still fails closed on an exception;
  - `_same_path` (now :4725-4731) still returns False, because it only chooses wording.
  - All 30 cells pass, the root case (d) among them.

## 3. Same-class fixes beyond the carry-forward

Three rounds of findings were each "one more reader takes a named bundle at its word". So this
round I audited **every** step that reads a bundle of the run after a Do can have named it,
not only the two that were reported. Each step is listed with its verdict:

| Reader | Verdict |
|---|---|
| beat sweep `_advance_one`, `_build_all`, `_drive_wave` loops and reports | covered (v1-v3) |
| `_same_wave_siblings` (#782) | **fixed, §2.1** |
| split adoption: a named **parent** | covered (v3 filter, now :5191) |
| split adoption: a named **child** / walk-through (`_adoptable`) | **fixed, §3.1** |
| `_hold_named`, per-wave filter, `complete`, draft/T4, publish, fold list, merge | covered (v1-v3) |
| `_runnable` dependent/partner holds | covered (v2/v3). **Wording fixed, §3.3** |
| end-of-run no-PR check | covered (v2/v3, now :5310) |
| end-of-run stranded report: named parent | **fixed, §2.2** |
| end-of-run stranded report: named **child** | **fixed, §3.2** |
| pass-budget `_warn_abandoned` | filtered, §2.3 |
| `_reschedule` re-levelling during a split adoption | residual, §5 |
| `_maybe_run_act`, `_report_late_rewrites` (pushed, then named) | deferred to the human (§5) |

### 3.1 `_adoptable` adopted and walked through a named split CHILD

- **Cause.** v3 kept a named **parent** out of adoption, but not a named **child**.
  - Case: P, a bundle of the run, splits into 6, and A's unconfined builder rewrites 6 to read
    as a split of its own whose record names 7.
  - `_adoptable` (base :3691) walked through 6 (split-marked) and adopted 7 into the next wave.
  - With the fix only partly in place (mutation R4), stderr reads
    `flow: issue_6 split → adopted children issue_7 into wave 1` and `issue_7` is spawned.
  - By reading the code (no cell for it), a named child that reads COMPLETE would be taken as
    "already terminal". Where the run publishes for real, it would then reach the
    adoption-time no-PR check, whose line gives a step taken from the state it reads.
- **Fix.** `_adoptable` and `_adopt_split_children` take `untrusted: _DoNamed | None`
  (now :3751, :3988). The call passes `untrusted=do_named` (now :5194, forwarded at :4116).
  - A child that a Do of the run named is checked before its state is read (now :3890-3896).
    It is not adopted, walked through or no-PR-checked.
  - One line names it: `flow: issue_6 — child of issue_5 NOT adopted: <why> (an unconfined
    builder, #1038), so its state must not be trusted and this run neither drives nor
    publishes it.`
  - The line ends with `_check_named_first` (now :4709-4715): check it by hand before
    `pdca flow 6` or `pdca publish 6`.
- **Why not adopt it and then hold it.** An adopted child goes through Plan
  (`_replan_unparked`) and `_reschedule`. Those would read, and in Plan's case write, a bundle
  that a Do of this run named. The brief puts writing in the named bundle out of scope.
  Leaving it out costs 7 lines in `_adoptable` plus one parameter on each of the two functions.
- **Cell.** New `NoChildAdoptedThatItNamed.test_a_named_child_is_not_adopted_or_walked_through`
  (test :813-848).
  - P splits as the run's waves begin (`before`, after `flow_ids` took its drive set), so P
    is a bundle of the run and not a seed.
  - Asserts:
    - #1038 names 6, and 6's file tree is byte-identical after the run;
    - neither 6 nor 7 is spawned, planned or published, and 7 still reads PLANNED;
    - no "adopted children" line, and no line names `issue_7` at all;
    - exactly one "NOT adopted" line and one end-of-run line (§3.2) name 6, each with
      "Do of issue_1", "must not be trusted" and "by hand".
- **Binding.** R4 (the `_adoptable` check removed) turns it red on `issue_7 was driven`.

### 3.2 The stranded walk also walked a named child

The same walk that §2.2 fixes for a parent walked a named child too. It walked through a
split-marked child to that child's "children", or judged the child by the state it reads.
Now a named child is collected as `suspect` and neither walked nor judged (now :4506-4509).
After any stranded line, one line per suspect child is printed (now :4531-4534):
`flow: issue_5 split; this run did not drive its child issue_6: <why> (an unconfined builder,
#1038), so its state must not be trusted. Check it by hand … before you drive it (`pdca flow
6`) or publish it (`pdca publish 6`).` The cell is the one in §3.1. R3 (the child check
removed) turns it red on `'pdca flow 7' unexpectedly found`.

### 3.3 `_runnable`'s lines for a dependent or partner told the human to `pdca publish` a prerequisite with nothing to publish

- **The defect.**
  - v3's dependent line said "publish them (`pdca publish <id>` for 2)".
  - Its partner line said "check {p} by hand, publish it (`pdca publish 2`)".
  - A named prerequisite can read PLANNED: A's builder rewrote only its brief, or deleted an
    edge from it. `pdca publish` of such a bundle has nothing to publish.
- **The fix.** Each line now points at the prerequisite's own hold line (now :1594-1607):
  "check each by hand and take the step its own hold line names". `_hold_named` already gives
  `pdca publish` for a COMPLETE bundle and `pdca flow` for one that is not (now :4694-4699).
- **The pins.** Each cell asserts `assertNotIn("pdca publish", line)` on the dependent's or
  partner's own hold line. It is the general form because v3's dependent wording,
  "`pdca publish <id>` for 2", has no literal `pdca publish 2`.
  - `test_a_partner_whose_edge_the_builder_deleted_is_held_too` (test :716, assertion :743).
    R5 (the old partner wording) turns it red.
  - New: `ADependentOfIt.test_a_dependent_of_one_with_nothing_to_publish` (test :679-699).
    A's builder appends a line to B's brief, so B reads PLANNED, and C `Depends on` B. The
    cell asserts:
    - #1038 names B;
    - B is held with step `flow`;
    - C is not spawned or published;
    - C's one hold line names B and "must not be trusted", and gives no `pdca publish`.
  - R6 (v3's dependent wording) turns that cell red, and only that cell.

### 3.4 One wording source

`_DoNamed.why(cfg, d)` (now :4632-4651) returns the clause and the short reason that v3
computed inline in `_hold_named`. The hold line, the "NOT adopted" line, the stranded-child
line and `_runnable`'s reason now all read it. I checked the strings against v3's
`_hold_named`: they are byte-identical, moved and not changed (`git diff` against base+v3,
the `dos =`, `where =` and three `return` pairs).

## 4. Rejected alternatives, with their costs

- **Set `cfg.do_named` for the whole run**, so that every post-wave step could ask
  `_named_by_a_do` with no new parameter.
  - What it would take: `_drive_and_act` runs from now :4734 to :5400 (the next `def` is
    `_report_late_rewrites` at now :5401), which is about 665 lines.
    - Wrapping its body in `try/finally` would re-indent the whole body. A ~650-line hunk is
      unreviewable for what it changes.
    - The other way is a wrapper plus a rename (`_drive_and_act` → an inner function, ~10
      lines). But `flow._drive_and_act` is the seam tests patch: this module patches it at
      test :274, as `drive`, to run `before()`. Every such patch would then intercept the
      wrapper and not the body.
  - What it would gain: nothing the explicit `untrusted=` arguments don't give. Those cost
    3 parameters (`_adoptable`, `_adopt_split_children`, `_warn_stranded_split_children`) and
    3 arguments: 2 call sites in `_drive_and_act` (now :5194, :5358) and the forwarding call
    (now :4116). They also keep each step's dependence visible.
- **Filter the stranded report with `held_named`**, as v3's notes sketched (§5 there). It
  misses a seed parent the run does not drive, which is never in `held_named`. Mutation R2b
  skips no less than that filter would, and it leaves the seed-parent cell red (§2.2). The
  `_DoNamed` filter costs the same: one parameter and one condition.
- **Filter the same-wave check with `held_named`.** That would be a no-op in the wave where
  the Do names B, as §2.1 explains.
- **Drop named bundles from the adoption's `remaining` list**, the later waves that
  `_reschedule` re-levels. I did not try it. By reading, a dependent of a named bundle would
  then find its prerequisite outside the run's set. It would be held by the generic
  unresolved-dependency rule, not by `_runnable`'s #1127 line, which says why. Cell (f)
  asserts the "must not be trusted" reason on that line.

## 5. Residuals (not fixed; for the human)

- **`_reschedule`** (now :3921), which runs when a split adoption re-levels the later waves,
  reads the briefs of those waves' bundles, a named one included. By reading the code, a
  builder that forged a later-wave bundle's brief edges could make this re-levelling print a
  `_report_held` line (now :3513) for that bundle with a plain reason. It cannot publish it:
  `_hold_named` holds the bundle before any draft, and the per-wave filter (now :5045) holds it
  in every later wave. This needs a same-wave split adoption and a forged later-wave brief
  together. I found it by reading and did not probe it. Fix sketch: pass `do_named` to
  `_reschedule` and skip a named bundle's edges, which is one parameter and about 3 lines. I
  suggest a P3 follow-up, not this patch, because it touches the levelling that #469/#473 own.
- **Deferred findings** (deferred-findings.json, "need human judgment, not build work") are
  untouched:
  - Act running over a forged COMPLETE bundle (`_maybe_run_act`'s any-complete);
  - dependents of named bundles outside the run;
  - the persisted hold, which the brief puts out of scope. A follow-up is the human's call per
    the brief's Plan-review response (2).
  - The hold line's wording "a later `pdca flow` or `pdca publish` will see B as COMPLETE and
    publish it". This is the criterion's own text, kept as written. The deferred finding
    questions it against the CLI's terminal filter.
  - A bundle pushed and then named (`_report_late_rewrites`).

## 6. Refuting my own test

**(a) Is the red genuine? Yes.** I ran the C4 runner, `engine/scripts/run-verify.sh`, from
the instance root with `PDCA_WORKTREE` set to this worktree and `PDCA_BUNDLE` set to a scratch
copy of `patch.diff`. It reverts every production hunk with
`git apply -R --exclude=tests/* --exclude=template/tests/*`:

- green leg: "Ran 30 tests … OK";
- red leg: "Ran 30 tests … FAILED (failures=29)". The one green cell is
  `Control.test_a_complete_set_no_do_named_is_still_published`, which is green in both legs by
  design. Every red is a FAIL (none is an ERROR), and there is no `unittest.loader._FailedTest`,
  so the module loads on `main`;
- verdict: "PDCA-EVIDENCE: C4 PASS — red without the fix, green with it".
- Afterwards the worktree's diff hashes the same as `patch.diff` (sha256 `56eb32e1…`), so the
  runner restored it.

Every red-leg assertion is the defect itself:

| Count | Red-leg assertion |
|---|---|
| 12 | issue_2 was published (`['2']` ×11; `['2', '3']` in the same-wave cell) |
| 5 | no hold line for issue_2 |
| 2 | issue_2 planned again |
| 2 | B's §9 written `Outcome: merged-wider` (planted decision; stub session) |
| 1 | issue_2's Do spawned from the rewritten brief |
| 1 | B's files archived into `iteration-v1/` (planted iterate-plan) |
| 1 | B's SUMMARY.md re-assembled (settled round) |
| 1 | `auto-iterate.json` written into B |
| 1 | `['issue_1', 'issue_1']`: A rebuilt because B's change moved the wave |
| 1 | the run's own no-PR line where the hold line belongs |
| 1 | `left in-flight` for the seed parent's planted child |
| 1 | issue_7 driven through the named child |

This round's cells are the 4 new ones (seed parent, named child, same-wave, dependent of a
PLANNED bundle) and 2 amended ones (planted split record, deleted-edge partner): v3's 26 plus
4 makes 30. On the red leg most of them fail on the first missing hold, because the whole fix
is reverted. The mutation table (§7) shows that each piece added
this round is load-bearing on its own, with the rest of the fix in place.

**(b) Does the test drive the production path? Yes.**

- Every cell calls `flow.flow_ids`: the real wave loop, `_drive_wave`, `_runnable`, split
  adoption (`_adopt_split_children` / `_adoptable`), the end-of-run stranded report, and the
  real #782 check (`_same_wave_refused` → `integrate.same_wave_clash` on a real git line in the
  same-wave cell). The Do is the real `leaves.do_build`, and the #1038 check is the real
  `_siblings_changed`.
- Only the builder's spawn is faked: `leaves._invoke_leaf_resilient`, or `leaves._invoke`
  under the real retry wrapper in the retry cell.
- `publish.draft_texts`, `publish.publish`, `_fold_lines`, `merge.merge_wave` and
  `leaves.do_plan` are recorders, so the cells see what the run hands each one. The sign-off
  session (`leaves.run_signoff_batch`) is recorded, then the real stub runs. The reviewer
  leaves are the real stubs.
- C5 gate: "1 added driver-suite test(s) import the production package 'pdca_harness'".

**(c) Does the fixture include the fault? Yes.**

- In every cell, the forging builder really writes into the named bundle during A's real Do,
  between the real launch record and the real post-builder check. #1038 itself names it:
  `_refused_naming` asserts its "must not be trusted" line with that path.
- This round's cells:
  - the same-wave cell plants a real conflicting patch, which the real #782 merge check reads;
  - the seed-parent cell really rewrites the split record of a split parent that existed
    before the run;
  - the named-child cell really makes a split child read as a split, with a record naming a
    PLANNED bundle outside the run;
  - the new dependent cell really rewrites B's brief, so B reads PLANNED, and C's
    `Depends on` edge is real.
- The control plants byte-identical COMPLETE bytes before the run, with no Do naming them, and
  is published. So the hold keys only on "named by a Do of this run".

## 7. Mutation table

Each row removes one piece of the fix in the worktree and runs the module with the command
the C4 runner's green leg uses (run-verify.sh:186): `cd template && PYTHONPATH=src python3 -m
unittest tests.test_flow_forged_sibling_publish`, bounded by `timeout 900`. I could not run
`run-verify.sh` per mutation, because it reverts the whole patch and not one piece. The scratch
`.mutate.py` restores each file byte for byte and asserts its sha256; `sha256sum -c` confirmed
`flow.py` and `leaves.py` restored after each batch.

Two batches ran:

- **First batch:** every row but R6, with 29 cells. It ran before the dependent cell (§3.3)
  was added, and before an edit that only reworded the `_drive_and_act` docstring.
- **Second batch:** R5 and R6, with all 30 cells, on the final production code.

C4 ran on the final tree.

| Piece removed | Cells red |
|---|---|
| R1 `_same_wave_siblings` keeps a named bundle | 1 of 29: `test_it_refuses_no_accept_of_its_wave` |
| R2 stranded walk examines a named parent | 2 of 29: seed-parent cell, planted-split-record cell |
| R2b stranded walk skips a named parent only if the run drives it | 1 of 29: seed-parent cell |
| R3 stranded walk walks or judges a named child | 1 of 29: named-child cell |
| R4 `_adoptable` adopts or walks through a named child | 1 of 29: named-child cell |
| R5 partner line gives `pdca publish` again | 1 of 29, and 1 of 30: deleted-edge partner cell |
| R6 dependent line gives v3's "`pdca publish <id>` for 2" again | 1 of 30: the new dependent cell |
| V1 `_advance_one` skip (v1-v3 piece, re-checked) | 1 of 29: rewritten-brief cell |
| V8 `finally` hand-off in leaves (re-checked) | 27 of 29 |
| V9 `untrusted=None` to `_runnable` (re-checked) | 5 of 29: dependents ×3, both partner cells |
| V11 `complete` filter (re-checked) | 12 of 29 |

v3's other rows (M1-M7, V2-V7, V10) cover lines this round did not touch. v3's §7 has them.
The pass-budget filter (§2.3) is not pinned, because it cannot be reached with a non-empty
`held_named`.

## 8. Gates run (through the project's runners, from the instance root, under `timeout`)

- **C4** `run-verify.sh`: PASS (§6).
- **C5** `run-prod-path.py`, re-run on the final patch: "1 added driver-suite test(s) import
  the production package 'pdca_harness'".
- **T2** `run-docs-check.sh`: "docs lint clean, site render + link audit clean". The docs have
  not changed since that run; only the test module has.
- **T3** `run-suite.sh`, re-run on the final patch: the driver suite "Ran 3999 tests", the
  root suite "Ran 56 tests". An earlier run before the 30th cell ran 3998. The 5 failures and
  errors come from the sandbox, not the patch, and are the same in both runs. v2 and v3 saw
  the same 5:
  - 3 root errors: `copytree` of the worktree hits the sandbox's placeholder `.mcp.json` /
    `.claude/*` (`PermissionError`) in `test_render_and_run`, `test_render_cli_name` and
    `test_update_compat`;
  - 1 driver error: `socket.AF_UNIX` is denied (`test_leaf_workspace_admission`, at the
    test's own fake bus);
  - 1 driver failure: bwrap trust on this host (`test_leaf_sandbox_install`).
  - Every suite that imports or mocks `flow`/`leaves`/`config`/`cli` passed. These include
    `test_unconfined_sibling_bundles`, `test_flow_adopt_split`, `test_flow_adopt_recovery`,
    `test_publish_none_adopt_pr`, `test_flow_same_wave_conflict`,
    `test_flow_same_wave_accept_trial`, `test_flow_conflict_partner_hold`,
    `test_flow_hold_exit_code`, `test_flow_no_pr_hold` and the new module at 30 cells.
  - The 3 root render tests could not run here. The patch adds no template file and no
    config key, so render parity is not in play.
- **Commit hooks.** The target has no formatter or linter. Its `.pre-commit-config.yaml` has
  two hooks:
  - `forbid-machine-local-files`: none of the 6 changed paths matches its regex.
  - gitleaks: `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` over each changed
    file and over `patch.diff`, all clean ("no leaks found").
  - I did not run `pre-commit` itself. Its staged-blobs hook reads stage-0 blobs, which would
    mean staging in this worktree (the test file is intent-to-add only).
- All added lines are ≤100 columns, with no tabs or trailing whitespace. Every touched Python
  file parses.

## 9. Housekeeping

- External dependencies: none, as the brief says. There is no NEEDS-HUMAN external-dependency
  item.
- Hidden helper files in the output directory are not deliverables: `.c4-bundle/` (the scratch
  `PDCA_BUNDLE` for the gate runs), `.mutate.py`, `.mutation-run.log`, `.pre-mutation.sha`,
  `.flow.diff` and `__pycache__/`.
- The worktree is left at `bb9d9ec` plus the patch. The test file is intent-to-add only.
  Nothing is committed, pushed or opened as a PR. The sandbox placeholders (`.mcp.json`,
  `.claude/*`) were not touched.
