# Build notes — issue 1040 / settled-round gate rows (iteration 2)

Target: `eduralph/pdca-harness` @ `main`, base `ff0cedb`. `S` = `template/src/pdca_harness`.
Anchors are written `base :N` (on `ff0cedb`) and `patched :N` (on base + `patch.diff`).
The patch touches 20 files: 9 production modules, 1 new test, 4 docs pages, 2 PCDA pages,
3 agent prompts and `pdca.toml.jinja`.

## 1. What the change does

- **Row key.** A `[[gates.checks]]` row may declare `rounds = "settled"`; the default is
  `"every"`.
  - `gates.row_rounds` (`S/gates.py` patched :256-283) reads it where the row is consumed.
  - It fails toward `"every"` and warns on stderr naming the row, as `confirm_gating_fail`
    does at `S/config.py` base :620-624. That covers a typo, a non-string, and a
    `"settled"` row whose `id` is empty or shared with another configured row (the splice
    keys on the id).
- **Who defers.**
  - `gates.defers_settled(cfg)` (patched :241-247) is `cfg.in_flow and cfg.auto_iterate`.
  - `cfg.in_flow` is a runtime-only `Config` field, not a `pdca.toml` key (`S/config.py`
    patched :355-362).
  - `flow._flow_span` (`S/flow.py` patched :76-89) sets it, and restores it on any exit,
    around:
    - the whole of `flow.flow`'s loop (patched :950; base :885-907). This covers the first
      Check at base :888 and every rebuilt round's Check inside
      `_apply_decision → driver.run_issue` at base :253;
    - the whole of `_drive_wave` (patched :4246; base :4124). This covers
      `_build_all → _advance_one → driver.advance` at base :939.
  - `pdca run` (`S/cli.py` base :555) never enters a span, so it never defers, whatever
    `[driver].auto_iterate` / `PDCA_AUTO_ITERATE` say (`S/config.py` base :760-762).
- **Pass A.**
  - `run_gates` (patched :221-238; base :194-204) passes `defer_settled` to `_run_checks`.
  - `_run_checks` (patched :648-654; base :402-410) records each applicable settled row as
    `_pending_row`: built with `_row(...)`, as the synthetic host-CI row is
    (base :426-436). It carries:
    - `result = "pending"` and a reason in `path_line` (`PENDING_REASON`, patched :130);
    - the row's own `rule_id`, `gating` and `element`;
    - `tree = {base, patch}`, the tree that run reads (`tree_of`, patched :286-297).
  - `[gates] host_ci` rows are never deferred (that loop, patched :671-687, is unchanged).
    A `target` skip stays a skip (`_applies` is checked before the deferral).
- **`overall`.** `_finalize` (patched :1192-1195; base :944-946) rolls a **gating**
  `pending` up as `unverifiable`, never `pass`. An advisory `pending` row does not count.
- **`render_md`.** It shows `pending` as `NOT RUN — scheduled for the settled round
  (expected; not a finding)` (patched :1300; base :1017).
- **Pass B.**
  - `gates.run_pending` (patched :335-419) runs only the ids still `pending`, with
    `confirm=True`, through `_run_one` with the same arguments `run_gates` uses. It does
    not clear `gate-logs/` (`_run_checks` does, base :399) and never runs `host_ci` rows.
  - It splices all the fresh rows in with **one** `_finalize` write.
  - Resolution is total:
    - a row still configured under that id runs as configured now, and a `target` skip
      records `none`;
    - an id that matches no configured row, or several, becomes `unverifiable`;
    - a `WorktreeError` (tree not reconstructable, lane busy) or a tree that is not the one
      Pass A ran on (`_drift`, patched :322-332) splices the gating `worktree-mismatch` fail
      row and makes every pending row `unverifiable` with the reason. That row comes from
      `_mismatch_row` (patched :576-581), extracted unchanged from the inline `_row(...)` at
      base :386-390, so Pass A and Pass B build the same row.
- **The settled round.** `driver.settle` (`S/driver.py` patched :367-451) drives Pass B
  through the resume marker `check-settle.inprogress` (`state.SETTLE_MARKER`, `S/state.py`
  patched :142):
  - The marker is listed in `DOWNSTREAM_OF_BRIEF` (patched :190-192; base :143/:181), so an
    iterate archives it. It is owned by Check in `EVIDENCE_OWNERS` (patched :280;
    base :228). That entry is required: `template/tests/test_evidence_provenance.py`
    :834-847 gives every `DOWNSTREAM_OF_BRIEF` name exactly one owner, and the driver
    writes the marker during Check.
  - It is JSON `{phase, rows, summary}`. `phase` runs OWED → RUNNING → SPLICED → REVIEWED,
    or HELD. `summary` is the sha256 of the SUMMARY.md the round's own assembly wrote,
    recorded by `_note_assembled` (patched :281-295) right after the CHECKED assembly
    (patched :132; base :130).
  - After the splice:
    - if a settled row is `fail` or `unverifiable`, it re-runs the reviewer leaf only;
    - then `_size_backstop`;
    - then the hold check: the bundle is still AWAITING_SIGNOFF and SUMMARY.md is
      byte-identical to the recorded digest;
    - then it re-assembles (`assemble_summary(..., settling=True)`), records the new
      digest, and removes the marker.
  - The auto-iterate re-decision is the caller's.
- **The flow's decision point.**
  - `flow._settle_round` (patched :860-875) runs `settle` once `_maybe_auto_iterate` has
    declined, then calls `_maybe_auto_iterate` **once** more. It is called:
    - in the single loop (patched :962-970, after base :892);
    - in the wave, per bundle, inside `_isolate`, after the auto-iterate loop and before
      the queue is read (patched :4277-4280, after base :4178-4182).
  - A bundle whose round did not finish (`_settle_owed`, patched :644-651) is offered **no
    sign-off session**:
    - the wave's queue filter excludes it (patched :4284-4286; base :4185);
    - the single loop breaks with the blockers on stderr (patched :965-970);
    - `_settled` (patched :654-659; base :620) counts it, so `_report_same_wave`
      (patched :692-695; base :639) names it with why, not `_warn_abandoned`.
  - `_maybe_auto_iterate` declines on a round whose Pass B started and did not finish
    (`driver.settle_unfinished`, patched :795-798; base :726), because §6 is not that
    round's yet. An OWED round is decided on Pass A's §6 as the brief requires.
- **The `pdca run` backstop.**
  - `driver.run_issue` (patched :206-214; base :187-204), outside a flow and at
    AWAITING_SIGNOFF with `settle_due`, calls `_settle_claimed` (patched :350-364).
  - That takes the bundle's **drive claim** (`drive_claim.run(cfg).take(d)`;
    `S/drive_claim.py` base :171/:246) for the whole Pass B. A live `pdca flow` holds that
    claim for every bundle it drives (`cli._flow_claimed`, base :592), so `pdca run` beside
    it refuses rather than start a second Pass B or remove the live run's marker.
- **Accept guard.**
  - `flow.accept_blockers` (patched :274-304; base :257-280) returns
    `driver.settle_blockers(d)` (patched :317-347) ahead of the §6 read:
    - one line per `pending` row;
    - one for the marker;
    - one when `check-gates.json` is unreadable.
  - All three are read from the files, so no §6 tick waives them.
  - Both accept paths take it: `_apply_decision` (message at patched :222; base :206) and
    `cli._signoff` (message at patched :1553-1555; base :1553).
- **§6.**
  - `assemble._pending_items` (`S/assemble.py` patched :762-780) gives each `pending` row,
    and an owed or unfinished marker, a `NeedsHumanItem(t, HUMAN, no_verdict=True)`. These
    are routed exactly like `_unverifiable_items` (base :425/:728), at patched :430-436.
  - `_unverifiable_items` does not pick up `pending`. `_failed_gating_items` (base :777)
    still selects only `fail`, so a `pending` row is never IMPL on its own.
- **Prompts.** A `pending` row is expected and not a finding. That is said in:
  - the reviewer prompt (`S/leaves.py` patched :7837-7842; base :7837);
  - the advisory prompt (patched :9730-9732; base :9715 `_advisory_prompt`);
  - the three agent templates (`template/agents/{reviewer,adversary,code-review}.md.jinja`;
    `template/.claude/agents/*.jinja` `{% include %}` them).
- **Docs.**
  - `docs/09-configuration-reference.md` (`rounds` row after base :232);
  - `docs/05-check.md` (paragraph after base :584, in the "Three properties every row has"
    list that opens with the wall-clock bullet at :550; C6 sentence at :1353);
  - `docs/11-troubleshooting.md` (refusal entry, base :52/:57);
  - `docs/07-crosscutting.md` §Lanes (the `pdca run` claim, base :603);
  - `template/PCDA/quality-cycle/04-validation-tooling.md` (vocabulary, base :67/:70) and
    `02-cycle-artifacts.md` (base :108);
  - a commented SETTLED ROUNDS block in `template/pdca.toml.jinja` (after the CONFIRM-ONCE
    block, base :1150). It sits with the other per-row-key notes rather than inside the
    shipped T4 row at :1183, and it uses `{{ cli_name }}`. The brief marks it optional, and
    no shipped row opts in.

## 2. Iteration-1 carry-forward: how each item is addressed

1. **C5: both passes must attest one tree.**
   - The iteration-1 problem: on a real worktree, advancing the base between the passes let
     Pass B's `worktree.for_gate` re-resolve the base ref (base `S/worktree.py` :1511 →
     :943 → `_commit_id` :138). Two mutually exclusive gate passes then became one all-green
     record.
   - Now each pending row records the tree Pass A read: `tree_of(d, wt)`, which is
     `worktree.head(wt)` (base :1223) plus the sha256 of `patch.diff`.
   - Pass B recomputes it on the tree it reconstructs. On any difference (base advanced,
     patch changed, or no tree recorded), no settled row runs. The gating
     `worktree-mismatch` fail is spliced in, with every pending row `unverifiable`. That is
     an IMPL item, so the re-decision rebuilds within budget. With the budget spent, it
     reaches the human as a failed gating row, and C6 blocks accept.
   - Test `BothPassesAttestOneTree` uses **real git**: a bare origin and a clone, with
     `do_build` writing a real patch. The review stub pushes a commit to origin and fetches
     between round 1's two passes. The rows are `test ! -e late.txt` (gating, every round)
     and `test -e late.txt` (settled), so no single tree can pass both.
   - The test asserts the round rebuilt, that the v1 record holds the mismatch fail and an
     `unverifiable` settled row, and that no record handed over has `(pass, pass)`.
   - **Mutation M1** (drift check disabled): only this test goes red, `0 != 1` on the
     rebuild count.
2. **T5: withhold sign-off until Pass B completes.**
   - Iteration-1 problems:
     - after an injected I/O failure, the wave opened sign-off with a row still pending;
     - after Pass B held, both flow paths opened sign-off on an edited, stale SUMMARY.
   - Now no sign-off session is offered while `_settle_owed`: the wave's queue filter, and
     the single loop's `break`.
   - Pass B's writes are atomic. `_finalize` writes each file through `_write_whole`
     (temp sibling + `os.replace`, patched :1205-1215, as `autoiterate._write_ledger` does).
     A torn write can no longer leave an unreadable `check-gates.json`.
   - The edit-hold compares against the digest recorded **at assembly**, not at Pass B
     start. So an edit made in the hand-over window before Pass B starts, or before a
     resume, is still held, never overwritten.
   - Tests:
     - `test_a_pass_b_that_cannot_write_its_record_offers_no_signoff` (`OSError` from
       `_finalize`);
     - `test_a_write_torn_mid_splice_leaves_the_record_readable` (`Path.write_text` writes
       half, then raises);
     - `test_an_edit_during_pass_b_holds_the_wave_and_is_kept` (the row's own command
       appends to SUMMARY.md while it runs; then a later `flow.flow` with auto-iterate off
       must not overwrite it; then an explicit `pdca run` re-assembles);
     - `test_an_edit_during_pass_b_holds_the_single_bundle_loop`;
     - `test_a_wave_resumed_after_the_splice_keeps_an_edit_made_meanwhile`.
   - **M2** (wave filter removed): those 4 wave tests go red. **M3** (single-loop `break`
     removed): both hold tests go red.
3. **A `pdca run` during a live flow's Pass B started a second Pass B and removed the live
   run's marker.**
   - The backstop now runs only outside a flow (`not cfg.in_flow`) and only under the
     bundle's drive claim, held for the whole Pass B.
   - Test `test_pdca_run_leaves_a_round_a_live_flow_holds_to_that_flow` holds a real flock
     claim, `drive_claim.run(cfg).take(d)`, as `cli._flow_claimed` does. It asserts that
     `pdca run` runs nothing and leaves the marker and the pending row, then settles once
     the claim is released.
   - **M4** (claim refusal ignored): only this test goes red.
4. **Leg (e) could not fail on the regression it exists to catch.**
   - Keying deferral on `cfg.auto_iterate` alone would defer the row in Pass A, and the
     backstop would settle it. Counter = 1 and no pending row would hold either way.
   - Leg (e) now also asserts that the reviewer saw the row **already run**
     (`self.reviews == [1]`; the stub review records the counter at review time).
   - **M5** (`defers_settled` → `cfg.auto_iterate`): leg (e) goes red, `[0] != [1]`.
5. **The re-decision after Pass B had no test.**
   - `test_a_settled_gating_fail_is_re_decided_and_rebuilt_within_budget`: a **gating**
     settled row is red on round 1 (confirm-once runs it twice) and green on round 2.
   - It asserts `autoiterate.count == 1`, `reviews == [0, 2, 2]` (Pass A review, the
     re-review on the settled red, round 2's review), v1 = `fail`, handed over = `pass`,
     and COMPLETE.
   - **M6** (`_settle_round` returns without re-deciding): this test and the C5 test go red.
     The C5 rebuild also depends on the re-decision.
6. **The advisory pool was not told that `pending` is expected.**
   - `_advisory_prompt` and `adversary.md.jinja` / `code-review.md.jinja` now say it, as do
     the reviewer prompt and `reviewer.md.jinja`.
   - Test `ReviewersAreToldPendingIsExpected`.
7. **Also fixed in this round:**
   - P3 wording. Both accept-refusal messages name the settled row
     (`flow._apply_decision`, `cli._signoff`).
   - A death between the splice's JSON and Markdown writes left `check-gates.md` showing
     `NOT RUN`. The resume re-renders it (`gates.rewrite_record`, patched :422-427), tested
     by `test_a_stop_between_the_record_and_its_matrix_is_re_rendered`.
   - A death after the final assembly but before the unlink was being *held* on resume: the
     harness's own new SUMMARY did not match the old digest. The marker now takes the new
     digest before the unlink (`S/driver.py` patched :447-450). Tested by
     `test_a_death_after_the_final_assembly_is_resumed_not_held`; **M7** (that write
     removed) turns only that test red.

The 14 deferred human-judgment findings in `deferred-findings.json` are not build work, and
I did not act on them.

## 3. Success-criterion legs → tests (`template/tests/test_settled_rounds.py`)

| Leg | Test(s) |
|---|---|
| (a) wave path, row runs once, on round 3 | `SettledRowRunsOncePerHandover.test_a_the_wave_runs_the_settled_row_once_on_the_round_handed_over` |
| (a′) single-bundle loop | `…test_a_prime_the_single_bundle_loop_runs_it_once_too` |
| (b) v1/v2 records hold `pending` + reason | both (a) tests, via `_assert_one_run_on_the_round_handed_over` |
| (c) handed-over record/SUMMARY hold no `pending` | same helper, which reads what the sign-off stub was handed |
| (d) unwaivable refusal | `UnwaivableRefusal.test_d_a_pending_row_refuses_accept_whatever_section_6_says` (also `cli._signoff` → 1 and `flow._apply_decision` → `"blocked"`); `…test_d_an_unfinished_settled_round_refuses_accept_with_no_row_pending`; `…test_an_unreadable_record_refuses_accept_too` |
| (e) `pdca run` never defers | `PdcaRunNeverDefers.test_e_…` (counter 1, no pending, **reviewer saw it run**) |
| (f) roll-up | `Rollup` ×3 (gating → `unverifiable` + `render_md` wording; advisory → unchanged; gating fail outranks) |
| (g) fail-closed declaration | `FailClosedDeclaration.test_g_…` (typo → 3 runs, stderr names the id); `…test_a_settled_row_the_round_cannot_key_runs_every_round` (dup/empty id) |
| (h1) / (h2) resume | `Resume.test_h1_…`, `Resume.test_h2_…`, both asserting `"check-settle.inprogress" in state.DOWNSTREAM_OF_BRIEF` |
| (i) reviewer re-run | `ReviewerReadsTheSettledEvidence.test_i_…` ×2 (`[0,0,0,1]` on a failing settled row, `[0,0,0]` on a passing one) |
| Cases: no fresh row for a pending id | `Resume.test_a_pending_row_no_longer_configured_resolves_unverifiable`, `…whose_target_no_longer_applies_records_none`, `…test_a_tree_pass_b_cannot_reconstruct_splices_the_mismatch_row` |

The brief names four reviewer-only surfaces:

- **`host_ci` exclusion.** By construction: the deferral sits only in the
  `cfg.gates_checks` loop, and `run_pending` matches only `cfg.gates_checks` (patched :368).
- **`gate-logs/` retention.** `run_pending` never calls `rmtree`.
- **Edit-hold.** Now has tests (T5 above).
- **`render_md` wording.** Now asserted in leg (f).

The busy-lane case patches `worktree.for_gate` to raise `WorktreeError`. The offline fixture
has no git target, and the real-git test above covers the drift branch of the same code.

## 4. Design choices and rejected alternatives (costs shown)

- **Pin Pass B to Pass A's base** instead of detecting drift. Rejected.
  - It would need an explicit-commit parameter threaded through `worktree.for_gate`
    (base :1511) → `rebuild_for_gate` (:943) → the `_commit_id` resolution (:138), plus the
    overflow path.
  - It would also change the gate-script env contract. `PDCA_BRIEF_BASE` /
    `PDCA_VERIFY_BASE` are **ref names** that instance scripts reset to; this instance's
    own `run-verify.sh` reads them.
  - That is at least 3 functions in `worktree.py` plus a contract every instance's scripts
    consume. It would still hand the human a round verified on a base publish no longer
    commits to.
  - Drift detection is `tree_of` (12 lines), `_drift` (11), and 5 lines in `run_pending`.
    It fails closed into an ordinary rebuild, whose next round runs wholly on the new base.
- **Re-run every row in Pass B, so all rows share one tree.** Rejected. It pays every
  `"every"` row twice on the handed-over round, which is the round this feature exists to
  cheapen. For this instance that means C4 `run-verify.sh` plus the T3 suite (~3.9k tests)
  plus T2 docs again. Detection already gives the one-tree guarantee at zero extra gate runs.
- **A `defer_settled` parameter instead of the runtime `cfg.in_flow`.** Rejected.
  - Base call sites reaching `run_gates` through a flow: `flow.py` :253, :567, :888 and
    :939; `driver.py` :105 and :199; `cli.py` :555 and :1581.
  - Threading it means changing the signatures of `gates.run_gates`, `driver.advance`,
    `driver.run_issue`, `flow._apply_decision`, `flow._advance_one` and `flow._build_all`.
    It also means passing it through `_maybe_auto_iterate`, `_signoff_and_apply`,
    `_apply_recorded_decision` and `_settle_round`: about 10 functions.
  - The attribute costs 1 field, a 14-line context manager (`_flow_span`, patched :76-89),
    2 `with` sites and a 7-line predicate (`defers_settled`, patched :241-247, mostly
    docstring). It also cannot be missed by a future call path inside the span, which is
    exactly the "first-Check-only" defect leg (a′) exists for.
- **Re-review decided by mtime** (the brief's "`check-review.md` predates
  `check-gates.json`"). Replaced by the marker phase (SPLICED → REVIEWED).
  - mtimes have coarse granularity on some filesystems: two writes in one tick compare
    equal.
  - The resume's own `rewrite_record` rewrites `check-gates.json`. That would make the JSON
    newer than a review that had already read the settled evidence, so a resume would
    re-review needlessly.
  - The phase costs two marker writes and no new file. The behaviour the brief asks for is
    unchanged: re-review only on a non-green settled row the reviewer has not yet read.
- **`drive_claim` peek-then-act.** Rejected. `S/drive_claim.py` base :265 says there is no
  peek-without-acquiring primitive under `flock`, and a peek-then-act is a TOCTOU race.
  `take` holds the claim for the whole Pass B.
- **SUMMARY snapshot at Pass B start** (iteration-1 shape). Replaced by the digest recorded
  at assembly. A start-time snapshot adopts an edit made while the round waited for its Pass
  B, for example behind earlier wave bundles' serial Pass Bs, and then overwrites it.
- **`size_signal` treating `pending` as not-a-verdict.** I tried it (`S/size_signal.py`
  `_NOT_A_VERDICT`) and reverted it. Brief :124 says that path is "unchanged and out of
  scope": an unknown result already counts as churn, which is fail-safe.

Residual windows. Each fails closed: accept stays refused and stderr names the step.

- **A death between `assemble_summary(settling=True)` and the marker's digest write**
  (`S/driver.py` patched :446-449). The resume sees the old digest and holds. `pdca run`
  re-assembles.
- **`settle` hits an unreadable `check-gates.json`.** It returns False without running.
  `settle_blockers` refuses accept with a line naming the file.
- **An `OSError` inside Pass B under `pdca run`** propagates, as an `OSError` from
  `run_gates` in `advance` already does. The marker stays RUNNING, so accept is refused and
  the next run resumes. In a flow, `_isolate` contains it and the bundle is offered no
  session.
- **`^C` is not contained by `_isolate`** (by design, base `S/flow.py` :54). The marker
  stays and the next run resumes it; the tests use exactly this as their fault injection.

Scope note: `_finalize`'s atomic writes apply to every caller (Check, dry re-gate, close,
publish and integration re-gates). The only observable difference is a transient
`.check-gates.json.<pid>.tmp` sibling during the write. An unmatched bundle filename is "no
state" (`S/state.py` base :221).

## 5. Self-refutation (forced)

- **(a) Genuine red? Yes.**
  - `run-verify.sh` reverts every production hunk (`git apply -R
    --exclude=template/tests/*`) and re-runs the test. Result: 30 run, **27 failures, 0
    errors**, no `unittest.loader._FailedTest`, so the module imported. The test imports
    only pre-existing names; `"pending"`, `"settled"` and `"check-settle.inprogress"` are
    literals.
  - The 3 green on the red leg are the brief's guard legs: (e), (f)-advisory and
    (f)-fail-outranks. (c) is folded into (a)/(a′), which are red.
  - Beyond the full revert, seven targeted mutants were each run through the same runner
    (green leg on the mutated tree). Each turned its own test(s) red, as listed in §2:
    - M1 drift check: 1 red;
    - M2 wave sign-off filter: 4 red;
    - M3 single-loop break: 2 red;
    - M4 claim: 1 red;
    - M5 deferral keyed on `auto_iterate` alone: 1 red;
    - M6 no re-decision: 2 red;
    - M7 marker digest before the unlink: 1 red.
  - **M9** (`accept_blockers` without `settle_blockers`) turned 4 red: the three (d)
    refusal tests and the wave edit-hold test.
  - All mutants were reverted. `git diff` was then byte-identical to `patch.diff`.
  - The mutants ran before the agent-path fix to `ReviewersAreToldPendingIsExpected` (§7).
    That fix touches only that test, and no mutant targets it.
- **(b) Production path? Yes.**
  - The tests drive `flow._drive_wave` (the `pdca flow <id>` path), `flow.flow`,
    `driver.run_issue`, `gates._finalize` / `render_md`, `flow.accept_blockers`,
    `cli._signoff` and `flow._apply_decision`.
  - Only the model leaves are stubbed: `leaves.run_review` and
    `run_signoff`/`run_signoff_batch`, plus `do_build` in the git test, with a real patch.
    The test files' existing stub-leaf `Config` is used.
  - The gate rows are real shell commands run by the real `_run_checks` / `_run_one`, and
    they count their own runs in a file.
  - `run-prod-path.py`: "1 added driver-suite test(s) import the production package".
- **(c) Fixture includes the fault? Yes.**
  - Every fault is injected into the real code path, not curated out:
    - `KeyboardInterrupt` from the real `gates._run_one` (death while the slow row runs),
      from `driver._size_backstop` (death after the splice), and from `run_review` (death in
      the re-review);
    - `KeyboardInterrupt` from `gates.render_md` (between the JSON and MD writes) and from
      `Path.unlink` of the marker (after the final assembly);
    - `OSError` from `gates._finalize`, and a half-written `Path.write_text`;
    - a real `git push` advancing origin between the passes;
    - a real flock drive claim held;
    - a gate row that edits SUMMARY.md while it runs;
    - a misspelt `rounds`, and duplicate or empty ids.

## 6. Verification evidence (project runners, from the instance root)

- **C4 `engine/scripts/run-verify.sh`**: rc 0. "PDCA-EVIDENCE: C4 PASS — red without the
  fix, green with it". Green: `Ran 30 tests … OK`. Red: `FAILED (failures=27)`. The
  worktree was restored byte-identical (`cmp` of `git diff`).
- **T2 `run-docs-check.sh`**: rc 0, "docs lint clean, site render + link audit clean"
  (76 pages).
- **Prod-path `run-prod-path.py`**: rc 0.
- **T3 `run-suite.sh`**: see §7.
- **Commit-readiness.**
  - No formatter is configured. `git diff --check` is clean.
  - Every added Python line is ≤100 columns. The only longer added lines are Markdown
    paragraphs (house style: base `docs/09` has 84 lines over 100) and one TOML
    inline-table comment in `pdca.toml.jinja`. That file already has 21 lines over 100 on
    base, and an inline table cannot be wrapped.
  - Pre-commit hooks:
    - `forbid-machine-local-files` matches none of the 20 paths;
    - `gitleaks stdin --redact --ignore-gitleaks-allow` is clean on every changed file.
  - No bare `pdca <subcommand>` was added to any `.jinja` file
    (`tests/test_render_cli_name.py` regex); `pdca.toml.jinja` uses `{{ cli_name }}`.
  - Sandbox placeholders (`.mcp.json`, `.claude/*`) are untracked and absent from
    `patch.diff`, which has 20 `diff --git` entries.
- No commit, push or PR was made.

## 7. T3 suite results and environmental notes

**Why the suite ran on clones.** `run-suite.sh`'s root suite copies the working tree, and
the sandbox's placeholder files in the worktree (`.mcp.json`, `.claude/*`: unreadable
devices) make `shutil.copytree` fail with EACCES. So I ran T3 through the same
`engine/scripts/run-suite.sh` with `PDCA_WORKTREE` pointing at two placeholder-free local
clones in `$TMPDIR`, made with `git clone --shared` so they keep the tags `test_update_compat`
needs:

- **patched:** `ff0cedb` with `patch.diff` applied;
- **base:** `ff0cedb` alone, as a control.

| Run | Root suite (52) | Rendered instance's suite (inside `test_render_then_slice`) | Driver suite |
|---|---|---|---|
| patched | 1 failure (`test_render_then_slice`) | 3940 run: failures=2, errors=1, skipped=30 | 3940 run: failures=1, errors=1, skipped=18 |
| base | 1 failure (`test_render_then_slice`) | 3910 run: failures=2, errors=1, skipped=30 | 3910 run: failures=1, errors=1, skipped=18 |

- **The failing-test sets are identical** on base and patched (`diff` of the sorted
  `FAIL:` / `ERROR:` names). The 30 extra tests are this patch's, and all pass both from
  the template source and inside the rendered instance.
- The root suite's `test_render_cli_name` passes; it scans every rendered `*.jinja` for a
  bare `pdca <subcommand>`. All five `test_update_compat` tests pass.
- Every failure is environmental and present on base:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `PermissionError: [Errno 1] Operation not permitted`. The sandbox forbids the `AF_UNIX`
    socket the test opens.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`:
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap exists but the leaf rule does not trust
    it`. This is host install state.
  - `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback`. This fails only inside
    the rendered run: `0 != 2`.
    - `tests/test_render_and_run.py:79` runs that suite with
      `env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}`, so no `TMPDIR`.
    - This sandbox mounts `/tmp` read-only (`touch /tmp/x` → "Read-only file system").
      Without `TMPDIR`, `tempfile.gettempdir()` falls back to the cwd. Probed:
      `env -i PATH=/usr/bin:/bin python3 -I -c 'import tempfile; print(tempfile.gettempdir())'`
      prints the cwd.
    - The cwd is the rendered project, so `mkdtemp()` lands inside it, and
      `config._find_root` (`S/config.py` :1006-1014, a plain walk up from the cwd) finds
      that project's `pdca.toml`.
  - `test_render_then_slice` fails only because those three fail inside it.

**A defect the rendered run caught, and its fix.** The first patched T3 run showed my
`ReviewersAreToldPendingIsExpected` erroring inside the rendered instance with
`FileNotFoundError: …/out/agents/reviewer.md.jinja`. A rendered project ships the role
bodies as `agents/<name>.md` (`copier.yml` :35). The test now looks for `.md.jinja`, then
`.md`, exactly as `template/tests/test_autoiterate.py` :2258-2264
(`TagContractPrompts._role`) does. The second run above is clean for it. C4 was re-run after
the fix: rc 0, green 30/30, red 27 failures, no load failure, and the worktree restored
byte-identical.

**No NEEDS-HUMAN external dependency.** Everything the brief's criterion needs ran offline
here. The environmental failures above are this sandbox's (and this host's), not
dependencies of the slice, and base shows the same ones.
