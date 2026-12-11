# Advisory code review — issue 1040 (settled-round gate rows)

Lens: correctness bugs the patch introduces, and reuse/simplification/efficiency.
Grounded on the patched tree at `$PDCA_TARGET` (`template/src/pdca_harness/…`).

I found no P1 or P2 correctness defect. I traced these paths and they hold:

- **Pass A deferral.** Deferral is keyed on `cfg.in_flow and cfg.auto_iterate`.
  - `_flow_span` sets `in_flow` around `flow.flow` and `_drive_wave`, and restores it on a raise.
  - Leg (e) asserts `reviews == [1]`, so it fails if deferral is keyed on `auto_iterate` alone.
- **Pass B resume.** The marker phases (OWED, RUNNING, SPLICED, REVIEWED, HELD) cover every point where a run can die:
  - a death mid-run leaves the rows `pending` (the splice is one `_finalize` write);
  - a death between the JSON write and the marker write resumes as SPLICED;
  - a death after the final assembly resumes from the new digest.
- **All-or-nothing splice.** `_finalize` now replaces each file whole (`_write_whole`), JSON first.
- **Same-process claim.** The `run_issue` backstop (`driver._settle_claimed`) runs only when `in_flow` is False. None of the callers that hold a claim reach it at AWAITING_SIGNOFF (`flow._unpark` ends UNPLANNED), so a run never refuses its own claim.
- **Unwaivable refusal.** `flow.accept_blockers` puts `driver.settle_blockers` ahead of the §6 read. It covers an unreadable `check-gates.json`.
- **Mismatch splice.** `run_pending` drops the placeholders and re-lays the rows through `_assemble_matrix`, so the C4 mismatch row sits in its element block. Placeholder rows have no `rule_id`, so the target-skip `none` rows (which carry one) survive.
- **Gates.** C4 shows a real red pre-fix: 27 of 30 tests fail with the production hunks reverted (`gate-logs/C4-verify.log`). The tree-drift leg (`BothPassesAttestOneTree`) makes real Git commits, as the rubric requires.

Minor (P3) observations. None of them gates; settle each with a follow-up issue reference if wanted:

- `template/src/pdca_harness/gates.py:292`: with `[driver].worktree = false`, `for_gate` returns `(None, None)`, so `tree_of` records `base = ""` on both passes. `_drift` (`gates.py:322`) can then catch only a changed `patch.diff`, not a primary checkout whose HEAD moved between Pass A and Pass B. That case is narrow: with isolation off, Do and Check already edit the primary checkout in place. Still, the "both passes attest one tree" invariant holds only when isolation is on. Recording the primary checkout's HEAD when `wt is None` would close the gap; check first that `worktree.head` resolves on a primary checkout, because `_lane_git_dir` may refuse it.
- `template/src/pdca_harness/flow.py:804` → `flow.py:860-875`: `_maybe_auto_iterate` declines when a sign-off decision is already recorded (#453). `_settle_round` then still pays for Pass B (the slow rows) before `_signoff_and_apply` / `_apply_recorded_decision` applies that decision. If the recorded decision is `iterate-do` or `iterate-plan`, Pass B was spent on a round that gets rebuilt, which is the cost this feature exists to avoid. It is rare (an orphaned decision from a run that died), and it errs toward running more, never less, so it is safe. Skipping Pass B when `leaves.signoff_decision(d)` names an iterate decision would avoid it.
- `template/src/pdca_harness/gates.py:648` with `gates.py:276`: `row_rounds` now runs for every applicable row on every `_run_checks` call (publish, integration, dry and host-parity re-gates too). Each call rescans every configured id. The comment says the warning on every pass is deliberate, and the cost is negligible. The effect is that a misdeclared row warns once per gate pass, including passes that could never defer it. This is noted only; no change is needed.
- `template/src/pdca_harness/driver.py:269` (`_write_marker`) calls the private `gates._write_whole` across modules, and `gates.tree_of` (`gates.py:286`) repeats `driver._digest`'s sha256 file read inline. These are small reuse nits. The repo already repeats the temp-file-plus-`os.replace` pattern in about eight places without a shared helper, so this is not new debt.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->
