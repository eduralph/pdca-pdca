# Build notes — issue #1040, iteration 3 (settled-round gate rows)

Target: `eduralph/pdca-harness` @ `main`, base `ff0cedb`. Every `path:line` below is in the
patched tree (base + `patch.diff`). `S` = `template/src/pdca_harness`, `T` =
`template/tests/test_settled_rounds.py`.

## What this iteration is

The start was iteration 2's patch (`iteration-v2/patch.diff`), applied to `ff0cedb`. Its
design stays:
- `rounds = "every"|"settled"`;
- Pass A defers a settled row as `pending` only inside a flow with auto-iterate on
  (`gates.defers_settled`, `S/gates.py:239`);
- Pass B is `driver.settle` → `gates.run_pending`;
- the resume marker is `check-settle.inprogress`;
- accept is refused, and a tick cannot waive it.

This iteration rebuilds what the five iteration-2 findings rejected. It does not resubmit any
of v2's approaches for them. Measured against v2's production code, all 10 tests this
iteration adds fail (40 tests, `FAILED (failures=10)`), each on its finding (§Self-refutation).

## The five iteration-2 findings

### 1. C5: both passes must attest one patch

**v2:** sampled the `patch.diff` digest lazily, at the first deferred row. Earlier rows had
already run by then. A row that replaced `patch.diff` gave the deferred row a digest that
matched Pass B's rebuilt tree.

**v3:**
- **Pass A:** `gates._run_checks` reads `patch.diff`'s digest *before* `worktree.for_gate`
  (`S/gates.py:632-633`). It reads the tree *after* the build and before any row runs
  (`S/gates.py:655`), through `gates._tree` (`S/gates.py:289-305`).
- **A replacement during the build:** `_tree` re-reads the digest after the build. If it
  changed during the build, nothing can say which bytes went in. The patch is then recorded
  `None`, which `_drift` never matches (`S/gates.py:330-343`).
- **Pass B:** reads its tree the same way (`S/gates.py:397`, `:405`).

Any mismatch splices the gating `worktree-mismatch` fail. Every pending row becomes
`unverifiable` with the reason.

Tests:
- `test_a_patch_replaced_while_pass_a_ran_is_never_attested` (`T:884`). A gate row replaces
  `$PDCA_BUNDLE/patch.diff` mid-Pass-A.
- `test_a_patch_replaced_while_its_tree_was_built_is_never_attested` (`T:912`). The
  replacement happens inside the real `for_gate`.

Both drive real git lanes. Each asserts that no record handed to the human has the mutually
exclusive pair `("pass", "pass")`.

### 2. T5: the recovery boundary must tell finished writes from unfinished work

**v2:**
- (a) The marker recorded the final SUMMARY's digest *after* writing it. A death in between
  stranded a clean round in HELD.
- (b) REVIEWED was the only record of the review. A death after the review finished paid for
  it again (`[0,1,1]`).

**v3:** each step is announced before it starts (write-ahead). The phases are OWED → RUNNING
→ SPLICED → REVIEWING → REVIEWED → ASSEMBLING, with HELD as the alternative
(`S/driver.py:236-251`). A resume judges completion from the step's own output:

- **REVIEWING** records `review` = check-review.md's sha256 just before the reviewer is asked
  (`S/driver.py:494-495`). On resume, `_review_landed` (`S/driver.py:308-331`) skips the
  re-run only when both hold:
  - check-review.md changed since then;
  - it is a *settled* account of the leaf: closed by the leaf-completion trailer
    (`assemble.LEAF_COMPLETE_TRAILER`, #541), or the harness's spent-attempts placeholder
    (`assemble.leaf_status` + `state.leaf_ran_and_failed`, #138).

  Otherwise (unchanged, gone, torn, unclosed) the reviewer runs again.
- **ASSEMBLING** records `next` = the sha256 of the exact text about to be written. It is
  written from `assemble_summary`'s new `before_write` hook (`S/assemble.py:581-582`,
  `:682-683`; caller `S/driver.py:512-513`). The file is then replaced whole
  (`state.write_whole`, `S/state.py:346-359`), so it is either the old file or exactly that
  text. On resume:
  - SUMMARY.md equals `next`: the write landed, so only the marker is removed
    (`S/driver.py:453-458`);
  - otherwise the file is still Pass A's, matches `snapshot`, and is re-assembled;
  - anything else is a human edit and is HELD, as before.
- `_note_assembled` (`S/driver.py:285-305`): a re-assembly through `advance` supersedes an
  announced final write (ASSEMBLING → REVIEWED). It keeps REVIEWING's `review`.
- The marker (`S/driver.py:276-282`) and `check-gates.json` / `.md` (`S/gates.py:1215-1216`)
  are replaced whole too. `state.file_digest` / `state.text_digest` (`S/state.py:362-372`)
  replace v2's two private digest helpers.

Tests:
- `test_a_death_right_after_the_final_assembly_returns_is_resumed_not_held` (`T:526`): a
  KeyboardInterrupt right after the real `assemble_summary` returns.
- `test_a_final_summary_torn_mid_write_is_redone_not_held` (`T:551`): half the bytes, then
  OSError.
- `test_a_resume_does_not_pay_again_for_a_review_that_finished` (`T:580`): a review closed
  with the real trailer, then KeyboardInterrupt; asserts `reviews == [0, 1]`.

The opposite direction stays bound by v2's tests:
- `test_a_resume_re_runs_the_reviewer_the_death_cut_off` (`T:411`);
- `test_a_death_after_the_final_assembly_is_resumed_not_held` (`T:504`).

### 3. The tree was recorded after earlier rows had run

Same mechanism as finding 1. The base is `worktree.head(wt)`, read right after `for_gate`
and before the first row (`S/gates.py:655`). Pass B's `for_gate` rebuilds `base + patch.diff`
(`rebuild_for_gate`, `S/worktree.py:1559-1563`). A row that commits in or resets
`$PDCA_WORKTREE` (run-verify.sh does) is therefore not drift.

Test: `test_a_row_that_moves_the_lane_head_does_not_cost_the_settled_row_its_run`
(`T:946`). A real `git commit` runs in the lane from a gating row. It asserts no auto-iterate,
one run of the settled row, its `pass` handed over, and COMPLETE. On v2 it read `2 != 0`.

### 4. `_isolate` around `_settle_round` also caught the rebuild crash after Pass B

**v2:** the re-decision ran inside `_isolate(d, "settled round", …)`.

**v3:**
- `flow._run_settled_round` (`S/flow.py:860-875`) runs Pass B only, and only it is contained
  (`S/flow.py:964`).
- The re-decision `_maybe_auto_iterate(…, apply_now=True)` runs outside `_isolate`
  (`S/flow.py:965`). A crash in that rebuild propagates, as one in the rebuild after Pass A
  does. That first call (`S/flow.py:958`) is unisolated on base too.
- A state guard (`S/flow.py:967-971`): a bundle no longer at AWAITING_SIGNOFF gets no
  session. The loop's `run_issue` drives it on, bounded by `max_iters`, as the REASSEMBLE
  branch does (`S/flow.py:979-985`).
- The wave keeps both steps isolated (`S/flow.py:4285-4289`), as its auto-iterate step
  already was.

Tests:
- `test_a_rebuild_that_crashes_after_pass_b_opens_no_signoff` (`T:741`): the second build
  raises. It asserts RuntimeError, `sessions == []`, two builds, `reviews == [0, 2]`, and
  `cfg.in_flow` restored.
- `test_a_re_decision_that_moves_summary_aside_opens_no_session_on_it` (`T:772`): the
  re-decision moves SUMMARY.md aside with the production `flow._quarantine_summary`, as
  `_repair_unsignable` does. It asserts the only session was at AWAITING_SIGNOFF.

### 5. (P3) Two "ready to accept" places read only §6

One definition of "what refuses accept now": `driver.accept_refusals` (`S/driver.py:386-393`)
= `settle_blockers` + §6's open rows.

- `pdca queue` / `queue.awaiting_signoff`: `QueueEntry.unsettled` (`S/queue.py:26-30`, `:47`).
  An entry is never "cheap" while a settled round is unfinished. The sort is cheap-first
  (`S/queue.py:52-55`).
- `pdca run`: `cli._run` (`S/cli.py:564-581`) lists the settle blockers, then §6. It exits 1
  when the round could not be settled, the code `run` already uses for "did not end ready
  for sign-off" (a hold, `S/cli.py:557-563`).
- `pdca status` (`S/cli.py:1084-1091`) and `cli._queue` (`S/cli.py:1197-1204`) show
  `[settled round unfinished]`, never `[cheap: confirm]` with it.
- The flow report (`cli._report_entry`, `S/cli.py:798`) lists `accept_refusals`.
- `flow.accept_blockers` returns `driver.accept_refusals(d)` after its own ledger write
  (`S/flow.py:304`).

Tests:
- `test_the_queue_status_and_flow_report_do_not_call_it_a_cheap_confirm` (`T:972`);
- `test_pdca_run_does_not_exit_0_on_a_round_it_could_not_settle` (`T:985`), with a live
  claim taken through `drive_claim.run(cfg).take(d)`.

Docs:
- `docs/05-check.md:592-610`: tree identity, resume, `pdca run` exit;
- `docs/08-command-reference.md:116-121`: `run` exits 1;
- `docs/08-command-reference.md:154-158`: the signoff refusal now names the settled round, a
  v2 omission;
- `docs/08-command-reference.md:213-219` and `:228-232`: the status and queue marker.

## Success criterion → tests (`T`)

| Leg | Test(s) |
|---|---|
| (a) wave path | `test_a_the_wave_runs_the_settled_row_once_on_the_round_handed_over` (`:261`) |
| (a′) single loop | `test_a_prime_the_single_bundle_loop_runs_it_once_too` (`:266`) |
| (b), (c) | in `_assert_one_run_on_the_round_handed_over` (`:240-259`), used by (a) and (a′) |
| (d) | `test_d_a_pending_row_refuses_accept_whatever_section_6_says` (`:342`), plus `:363` (marker, no pending row) and `:371` (unreadable record) |
| (e) guard leg | `test_e_run_issue_with_auto_iterate_on_runs_the_row_in_the_check_itself` (`:275`) |
| (f) | `Rollup` (`:295`, `:302`, `:308`) |
| (g) | `test_g_a_misspelt_schedule_runs_every_round_and_names_the_row` (`:315`), plus `:324` (an id that is empty or shared) |
| (h1) / (h2) | `test_h1_rows_still_pending_are_run_by_pdca_run` (`:387`) / `test_h2_rows_already_spliced_are_not_run_again` (`:399`) |
| (i) | `test_i_a_failing_settled_row_re_runs_the_reviewer_once_after_pass_b` (`:606`), `test_i_a_passing_settled_row_does_not` (`:614`) |

The module imports only pre-existing `pdca_harness` modules at the top (`T:35-37`).
`"pending"`, `"settled"` and `"check-settle.inprogress"` are spelled as literals.

## Self-refutation (forced)

**(a) Genuine red? YES.**
- **The project's C4 runner.** `engine/scripts/run-verify.sh`, run from the instance root.
  `$PDCA_WORKTREE` = a clone at `ff0cedb` + this `patch.diff`; `$PDCA_BUNDLE` = this output
  dir.
  - Green leg: `Ran 40 tests … OK`.
  - Red leg (production hunks reverted with `git apply -R --exclude=tests/*
    --exclude=template/tests/*`): `Ran 40 tests … FAILED (failures=36)`.
  - No `unittest.loader._FailedTest`, so the module imported with the fix reverted; this is
    not exit 77.
  - Result: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **The 4 tests green on base.** This is by design:
  - (e) and the two (f) preservation legs. The brief says (c) and (e) "pass pre-fix. They are
    the guard legs".
  - The HEAD-move test (`T:946`). Base never defers, so it has nothing to drift. It binds
    finding 3 and was red on v2 (`2 != 0`).
- **Against v2's production code.** v2's `patch.diff` applied to `ff0cedb`, with this
  iteration's test file. All 10 new tests fail (`FAILED (failures=10)`); the 30 v2-era tests
  pass. Samples:
  - `('pass', 'pass')` handed over (both patch tests);
  - `[] != ['issue_ASSEMBLED']` and `[] != ['issue_TORNSUMM']` (stranded rounds);
  - `[0, 1, 1] != [0, 1]` (re-paid review);
  - `RuntimeError not raised`;
  - `['CHECKED'] != ['AWAITING_SIGNOFF']`;
  - `True is not false` (queue cheap);
  - `0 == 0` (`pdca run` exit).
- **14 single-fix mutants of this iteration.** Each reverts one fix in a scratch clone and
  runs the module. Every one goes red, each on its test(s):

| Mutant (one fix reverted) | Red test(s) |
|---|---|
| M1 tree read lazily at the first deferred row (v2's sampling) | both patch tests (`T:884`, `T:912`), head-move (`T:946`) |
| M2 no before-the-build patch reading | `T:912` |
| M3 no ASSEMBLING early return | `T:504`, `T:526` |
| M4 final write not announced (`before_write` dropped) | `T:504`, `T:526`, `T:551` |
| M5 final SUMMARY.md written in place, not replaced whole | `T:551` |
| M6 `_review_landed` always False | `T:580` |
| M7 `_review_landed` always True | `T:411` |
| M8 REVIEWING not announced before the review | `T:580` |
| M9 re-decision contained with Pass B (v2's `_isolate`) | `T:741` |
| M10 no state guard before the session | `T:772` |
| M11 / M12 / M13 queue / status / flow report read only §6 | `T:972` |
| M14 `pdca run` exits 0 on an unsettled round | `T:985` |

**(b) Production path? YES.**
- **Entry points driven:** the product's own: `flow._drive_wave` (the `pdca flow <id>` path),
  `flow.flow`, `driver.run_issue`, `cli._run`, `cli._status`, `cli._report_entry`,
  `queue.awaiting_signoff`, `flow.accept_blockers`.
- **Gate rows:** real shell commands that count their own runs. `BothPassesAttestOneTree`
  drives real git: a bare origin, a target checkout, `worktree.for_gate` →
  `rebuild_for_gate` on a real lane.
- **Stubbed:** only the leaves (builder, reviewer, sign-off), in the harness's own `stub`
  mode, and the fault injectors.
- **The fault injectors wrap the real function:** the real `assemble_summary` then
  KeyboardInterrupt; the real `for_gate` then a replacement; a `Path.write_text` that tears
  then raises.
- **C5 gate:** `PDCA-EVIDENCE: 1 added driver-suite test(s) import the production package
  'pdca_harness'`.

**(c) Fixture includes the fault? YES.** Each fault is injected for real:
- `patch.diff` is replaced by a gate row through `$PDCA_BUNDLE` during Pass A, and inside a
  real `for_gate`;
- a real `git commit` runs in `$PDCA_WORKTREE` from a gate row;
- KeyboardInterrupt comes after the real final write, and after a review closed with the
  real trailer;
- a torn write (half the bytes, then OSError);
- a RuntimeError from the real second build;
- SUMMARY.md is moved aside by the production `_quarantine_summary`;
- a live drive claim held while `pdca run` runs.

None of the fixtures leaves the faulty element out.

## Rejected alternatives (with costs)

1. **Hash the exact bytes `for_gate` applied** (closes residual 1 below).
   `worktree._apply` (`S/worktree.py:501-511`) runs `git apply <path>`. It would have to read
   the bytes once, pipe them on stdin and return their digest. `rebuild_for_gate`
   (`S/worktree.py:943`) and `_overflow_create` (`S/worktree.py:1406`) would thread it, and
   `for_gate` (`S/worktree.py:1511`) would return a 3-tuple. That reaches its 2 callers
   (`S/gates.py:399`, `:638`) and about 48 references to `for_gate` across 6 test files:
   - `test_gate_input_integrity`: 20;
   - `test_worktree`: 13;
   - `test_overflow`: 11;
   - `test_reviewer_target_git`: 2;
   - `test_builder_sandbox`: 1;
   - `test_gate_confirm`: 1.

   The before/after reading costs 0 lines in `worktree.py` (`S/gates.py:284-305`, `:632-633`,
   `:655`). It leaves only an A→B→A double replacement inside one reconstruction.
2. **Re-render SUMMARY.md on resume and compare it to the file**, instead of the write-ahead
   `next`. Assembly is not a pure function of the files at a later time. It reads:
   - the size signal (`S/assemble.py:482`);
   - the deferred-findings ledger (`S/assemble.py:614`);
   - the doctor registry (`S/assemble.py:1117`).

   A later re-render can differ with no human edit, which is a false HELD: the stranding this
   finding is about. Write-ahead costs one marker write (`S/driver.py:512-513`) and a 6-line
   hook (`S/assemble.py:581-582`, `:679-683`).
3. **mtime or "file changed" alone for the finished review.** A cut-off leaf can leave a
   partial check-review.md, which would be a false "landed" and skip the review the evidence
   needs. The #541 trailer is the harness's existing "this leaf finished" contract, so no new
   convention is needed.
4. **Make every SUMMARY.md write whole-file**, in all `assemble_summary` callers. The
   invariant does not need it: only the settled path resumes against its own write. It
   changes the file name a write-tearing test sees, and 7 other test files patch
   `Path.write_text` (21 references): `test_driver_slice`, `test_split`, `test_split_lineage`,
   `test_plan_advisory`, `test_merge_resume_stranded_prereq`, `test_build_error_log`,
   `test_builder_sandbox_claude`. Base behaviour is kept exactly when `before_write is None`
   (`S/assemble.py:679-681`).
5. **`break` instead of `continue` in the `flow.flow` state guard.** `break` ends the flow
   with the bundle at CHECKED, one beat short of a usable SUMMARY. The REASSEMBLE branch
   already `continue`s for exactly that reason (`S/flow.py:979-985`).
6. **A new exit code for an unsettled `pdca run`.** `run` already exits 1 for "did not end
   ready for sign-off" (a hold, `S/cli.py:557-563`). A new code would be a new contract for
   automation.

## Gates run here (the instance's runners, from the instance root)

**C4, `run-verify.sh`:** PASS (above).

**T2, `run-docs-check.sh`:** `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`
(76 pages; the new anchors resolve).
- The render fetches mermaid 11.4.1 from `cdn.jsdelivr.net`
  (`docs/publishing/tools/render_site.py:504-516`). This sandbox refuses it (`403 user
  denied`).
- I set the tool's own `MERMAID_JS` override to the same pinned file, already cached read-only
  at the host checkout's `.cache/mermaid-11.4.1.min.js`.
- The link audit does not read the asset. This is a sandbox network limit, not a dependency
  of the slice.

**C5, `run-prod-path.py`:** `PDCA-EVIDENCE: 1 added driver-suite test(s) import the
production package 'pdca_harness'`.

**T3, `run-suite.sh`**, on a clone at `ff0cedb` + the final `patch.diff`:
- **Driver suite:** 3950 tests (base's 3910 plus the 40 here), `failures=1, errors=1`. Both
  are environmental and fail the same way on base `ff0cedb` in this sandbox (re-run there):
  - `test_leaf_workspace_admission…keyring_either`: `PermissionError` creating an AF_UNIX
    socket;
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the bwrap trust check on
    host file ownership.
- **Root suite:** 52 tests, 1 failure: `test_render_and_run.test_render_then_slice`. Its
  rendered run fails on those two and on
  `test_flow_slice.test_no_pdca_toml_is_clean_error_not_traceback` (`0 != 2`). The same render
  test on a clean base clone fails identically: `Ran 3910 … FAILED (failures=2, errors=1)`,
  the same three tests. That third test passes in the direct driver-suite run.

**Commit hooks** (the target's `.pre-commit-config.yaml`):
- gitleaks over `patch.diff`: `no leaks found` (local gitleaks 8.21.2; the hook pins
  v8.30.1);
- no path matches the machine-local-file guard;
- no formatter is configured: added Python lines are ≤ 100 columns, and
  `git diff --check` is clean.

## Residuals (known limits)

1. `patch.diff` replaced A→B→A entirely inside one `for_gate` call reads as stable: both
   readings say A while the tree was built from B. It needs two replacements of a
   harness-owned file within one reconstruction. Alternative 1 closes it.
2. With `[driver].worktree = false` there is no lane, so the base is recorded `""` in both
   passes (`S/gates.py:303-304`). Only the patch is attested; a base move in the primary
   checkout between the passes goes unseen. This is a property of isolation-off gate runs,
   which reconstruct nothing to attest.
3. A reviewer leaf that writes no completion trailer is re-run on resume after a death
   between its finish and REVIEWED. That costs a leaf; it never skips one.
4. `state.write_whole` leaves a `.<name>.<pid>.tmp` sibling only if killed mid-write (every
   other exit removes it), as `autoiterate._write_ledger` (`S/autoiterate.py:292-299`) does.
5. The 13 deferred human-judgment findings (`deferred-findings.json`) are not build work and
   are not addressed here.

## External dependencies

None. The brief lists none, and none turned up, so nothing is declared for §6.

## Housekeeping

- Scratch git clones under `$TMPDIR`: `verify-v3`, `final-v3`, `mutants-v3`, `v2-check`,
  `base-clone`, plus a `base-ff0cedb` archive.
- The mutant runner is the untracked `pdca-do-mutants.py` in the worktree. It is not in
  `patch.diff`.
- The test file is staged intent-to-add (`git add -N`) in the worktree so that `git diff`
  includes it.
- Nothing committed or pushed; no PR opened.
