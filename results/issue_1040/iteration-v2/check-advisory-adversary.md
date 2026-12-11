# Adversarial review — issue 1040 / settled-round gate rows

**Evidence re-run (not a finding).** I re-ran the red→green myself. On the patched tree, `cd template && PYTHONPATH=src python3 -m unittest tests.test_settled_rounds` gives 30/30 OK. With the nine production modules and three role bodies reverted to `HEAD` (pre-fix `ff0cedb`), 27 tests fail. The three that pass are the guard legs (e) and (f)×2, as the brief predicts. The module imports only pre-existing names, so the red is a real red and not run-verify's 77. This matches `gate-logs/C4-verify.log`. The legs go through production entry points (`flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._signoff`, `flow._apply_decision`) and do not use a copy.

Two last-round holes are now closed:
- Leg (e) catches deferral keyed on `cfg.auto_iterate` alone, through `self.reviews == [1]` (`template/tests/test_settled_rounds.py:285`).
- Leg (a′) catches deferral set only around the first Check (`template/tests/test_settled_rounds.py:266-271`).

Findings:

- NEEDS-HUMAN [impl] — **The tree is recorded after earlier rows have run, so a row that moves `$PDCA_WORKTREE`'s HEAD blocks the settled row on every round.**
  - Pass A records the round's tree lazily, at the first deferred row (`template/src/pdca_harness/gates.py:652`). By then every earlier `[[gates.checks]]` row has already run in that worktree.
  - `tree_of` reads `worktree.head(wt)` (`gates.py:292`). Pass B reads the HEAD of a freshly rebuilt worktree before any row runs (`gates.py:393`). Any earlier row that commits, or resets HEAD, in `$PDCA_WORKTREE` therefore makes `_drift` report "the base advanced" (`gates.py:330`), even though nothing upstream moved. `unrun_all` then splices a gating `worktree-mismatch` fail (`gates.py:397`). That row is a C4 element, so it is IMPL (`assemble.py:826`) and triggers a rebuild. The next round does exactly the same thing.
  - **Concrete case, reproduced** (`work/green/tests/probe_head_move.py`, modelled on `BothPassesAttestOneTree`):
    - Row 1: `gating = true`, `cmd = git -C "$PDCA_WORKTREE" … commit --allow-empty`.
    - Row 2: `rounds = "settled"`, `max_auto_iters = 2`.
    - Result: auto-iterations = 2, settled-row runs = **0**. `iteration-v1`, `iteration-v2` and the handed-over record all show `T3-slow: unverifiable` plus `worktree-mismatch: fail — "the base advanced from <the row's own commit> to <base>"`.
  - So the whole budget goes on a defect the builder cannot fix, and the slow row never runs. The documented C4 contract makes this realistic: it says "`$PDCA_WORKTREE` — run/reset here" and resets to `$PDCA_BASE` (`template/engine/scripts/run-verify.sh:14-37`). For an `Onto branch` bundle, `PDCA_BASE` is the PR head (`gates.py:817`), not the worktree's base. A C4 row normally comes before the slow row in the config.
  - The docs line "if the base advanced … a gating `worktree-mismatch` row says why" (`docs/05-check.md:16-19`) is false in this case.
  - Fix: take `tree_of(bundle, wt)` right after `worktree.for_gate` returns in `_run_checks` (about `gates.py:622`), before any row runs. Then both passes compare the tree that was rebuilt, not what a gate did to it. Add a regression test with a HEAD-moving first row.

- NEEDS-HUMAN [impl] — **In `flow.flow`, `_isolate` around `_settle_round` also catches a crash during the rebuild after Pass B. The loop then opens a sign-off session on a bundle that has no SUMMARY.md.**
  - The `_isolate` is at `template/src/pdca_harness/flow.py:962`. `_settle_round` ends in `_maybe_auto_iterate(apply_now=True)` (`flow.py:875`), which runs `_apply_decision → driver.run_issue` (`flow.py:270`), i.e. a full Do and Check.
  - If that rebuild raises, `_isolate` returns `None`. `_settle_owed(d)` (`flow.py:965`) only matches AWAITING_SIGNOFF, so it is False. The loop falls through to `_signoff_and_apply` (`flow.py:971`) → `leaves.run_signoff`. That function has no state guard (`leaves.py:10597`).
  - **Reproduced** (`work/green/tests/probe_isolate.py`): a gating settled row fails on round 1, the re-decision rebuilds, and `do_build` raises `RuntimeError`. The sign-off session opens with the bundle at `PLANNED`. stderr shows "settled round failed … (left PLANNED)" and then "decision 'accept' but no SUMMARY.md". In production that is an interactive model session over a bundle with no SUMMARY.md.
  - Before this change, the same crash in the Pass A auto-iterate (`flow.py:958`, not wrapped in `_isolate`) aborts the flow.
  - Fix: after `_settle_round` returns, `break` unless `state.state(d) == AWAITING_SIGNOFF`. Alternatively, wrap only `driver.settle` in `_isolate`, not the re-decision.

- NEEDS-HUMAN [human] — **A real base change between Pass A and Pass B is treated as an IMPL rebuild, so it costs a full builder round.**
  - The tree check fails closed, which is right. But the resulting C4 `worktree-mismatch` fail goes back to the builder as implementation work (`assemble.py:826`), and the builder can do nothing about a moved base. `BothPassesAttestOneTree` shows this: `autoiterate.count == 1` caused only by an upstream commit (`template/tests/test_settled_rounds.py:729`).
  - Before this change the gap could not occur, because all rows ran inside one lane-lock hold. Now the window between the passes covers the reviewer, the advisory pool and, in a wave, every sibling bundle's Do. Each of those Dos refreshes the shared primary's `origin/<base>` (`worktree.py:1095`).
  - Also, in pooled-lane mode Pass B runs on the main thread, so `lane.current()` is `None`. That puts it in the un-suffixed `.pdca-wt` slot (`worktree.py:791`), not the bundle's own lane. The first time that slot is created, it fetches (`worktree.py:1006`).
  - On a busy upstream (the motivating wyrd-pdca), that is a likely way to burn the budget. An alternative that keeps "one tree" without a rebuild: build Pass B's tree at the recorded `tree["base"]` commit, which `worktree.for_publish` already does for a pinned commit. Whether drift should rebuild or pin is a design decision. The brief only prescribed a rebuild for an unbuildable tree or a busy lane.

- NEEDS-HUMAN [impl] — **Two places that say "ready to accept" still read only §6, not `settle_blockers`.** Severity: P3.
  - `pdca queue` counts only open §6 rows (`template/src/pdca_harness/queue.py:43`). A held round, or one waiting for its settled rows, whose §6 the human has ticked (the flow in `test_an_edit_during_pass_b_holds_the_wave_and_is_kept`) is listed as `[cheap: confirm]` and sorted first. Accept still refuses it (`driver.py:317`).
  - `pdca run` (`cli.py:565`) lists only §6 rows and exits 0. It does this even when `_settle_claimed` refused the round (`driver.py:361`).
  - Accept is still guarded, so this is reporting drift, not a safety hole.

Refutation attempts that failed:
- **Accept bypass.** Only two paths record an accept (`cli.py:1551`, `flow.py:221`), and both go through `settle_blockers`.
- **A harness write to SUMMARY.md between the passes, causing a false hold.** `_size_backstop` and the declining branches of `_maybe_auto_iterate` do not write SUMMARY.md.
- **Torn splice, lost marker, double Pass B beside a live flow.** Covered by tests, and I confirmed them by reading the code.
- **`_finalize` roll-up.**
- **A `run_gates` caller outside Check that defers.** Only `run_gates` passes `defer_settled`, and `cfg.in_flow` is reset by `_flow_span`'s `finally`.
- **Advisory `pending` affecting `overall`.**

I can't judge the reviewer's verdict: `check-review.md` is not among my inputs. The rows in `check-gates.json` match their logs.
<!-- pdca:leaf-complete -->
