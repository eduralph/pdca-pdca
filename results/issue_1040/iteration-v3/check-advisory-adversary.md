# Adversarial review — issue 1040 / settled-round-gate-rows (iteration 3)

**Bottom line:** I could not refute the core fix: the red→green evidence holds and the mutation testing backs it up. I have one design question and one cheap test gap.

**Evidence I re-ran.**
- `PYTHONPATH=src python3 -m unittest tests.test_settled_rounds` on `$PDCA_TARGET/template` passes: 40/40 OK.
- `gate-logs/C4-verify.log:17` shows the red leg: 36 of 40 fail with the production hunks reverted. The failures are assertion failures, not import errors (exit 77), so the red-leg import constraint holds.
- The legs drive production entry points (`flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._signoff`, `flow._apply_decision`). Only the leaves are stubbed. Nothing re-implements production.

**Mutation testing.** I applied single-line mutants to a scratch copy of the patched source. The shipped suite caught all of these:
- `defers_settled` keyed on `auto_iterate` alone (`gates.py:245`). This is the iteration-1 complaint that leg (e) could not fail. It is fixed: `test_settled_rounds.py:285` now asserts `reviews == [1]`.
- The gating-`pending` roll-up dropped from `_finalize`.
- `settle_blockers` dropped from `accept_refusals`, which would let a tick waive the refusal.
- `_drift` returning `""`.
- The HOLD check removed.
- The `run_issue` backstop removed.
- `_review_landed` forced False.
- Pass B run with `confirm=False`.
- Either post-Pass-B re-decision removed (wave and single loop).
- `_settle_owed` dropped from the queue filter.
- The patch-digest-during-build check removed.
- The mismatch-row re-lay removed.
- The drive claim skipped in `_settle_claimed`.

**Other attacks that did not land.**
- `cfg.in_flow` is restored on a raise (`_flow_span` uses `finally`). The test at `:770` checks this.
- The integration, publish and dry re-gates never pass `defer_settled`.
- `_pending_row` has the same identity and `gating` default as `_run_one`.
- The template is updated with the config: `template/pdca.toml.jinja` and the docs reference both gain `rounds`.

## Findings

- NEEDS-HUMAN [human] — **Any fetch of the base between Pass A and Pass B throws away a good round and rebuilds it.** Severity P2 (design question). I traced this through the code; I did not reproduce it end to end, because stub-mode Do skips `worktree.ensure` (`template/src/pdca_harness/leaves.py:3209`).
  - **How it happens.** Pass B rebuilds its tree with `worktree.for_gate` (`template/src/pdca_harness/gates.py:399`). That re-reads `base_ref` (for example `origin/main`) from the primary checkout (`template/src/pdca_harness/worktree.py:995`). It then compares that base with the one Pass A recorded (`template/src/pdca_harness/gates.py:340`). If they differ, the settled row is not run. A gating `worktree-mismatch` fail is spliced in instead, which rebuilds the round.
  - **What moves the base, in the same process.** In a multi-bundle wave on one target repo, `_build_all` → `_beat_sweep_serial` (`template/src/pdca_harness/flow.py:4270`, `:1055`) can Check bundle X (Pass A) and then Do sibling Y in the same pass. This is routine once the rounds fall out of step after any auto-iterate. Y's Do runs `worktree.ensure` (`template/src/pdca_harness/leaves.py:7337`), which fetches `base_remote` into the shared primary checkout (`template/src/pdca_harness/worktree.py:1155`). X's Pass B then runs at `template/src/pdca_harness/flow.py:4285`. If upstream moved at all since X's own Do, X fails with "the base advanced".
  - **Outside the process:** a concurrent `pdca flow` on another issue, a publish, or the human's own `git fetch` has the same effect.
  - **Cost per occurrence:** the reviewer re-runs, because the spliced settled rows are `unverifiable` (`template/src/pdca_harness/driver.py:487`). Then a whole Do + Check runs, and one auto-iterate is spent. With the budget gone, the human gets a gating fail that blocks accept, on a patch nothing found wrong. The shipped test treats this as intended: `template/tests/test_settled_rounds.py:869` asserts `autoiterate.count(d) == 1` after such a fetch.
  - **Why this is new.** Before the fix there was one tree build per Check. A base that moves between Do and Check is still accepted silently (`rebuild_for_gate` re-reads `base_ref` without comparing).
  - **The decision.** The fix is safe, but in the target setting (multi-hour rounds, an active upstream, multi-bundle waves) it may cost more than the settled row saves. The alternative is to build Pass B's tree at Pass A's recorded `tree.base` commit, so both passes attest one tree by construction and drift detection only has to catch a changed `patch.diff`. That needs a base override plumbed into `rebuild_for_gate`, so the human should decide between "detect and rebuild" and "pin".

- NEEDS-HUMAN [impl] — **Two cases the brief states have no test leg; each survives a one-line mutant.** Severity P3. In both cases the production code is correct; only the test is missing.
  - **Mutant 1.** `template/src/pdca_harness/gates.py:245` changed to `return bool(cfg.in_flow)`, ignoring `auto_iterate`. Brief Cases says "A flow with auto-iterate off … never defer[s]". The suite stays 40/40 green. The extra Pass A deferral and marker are invisible to the suite, because Pass B then runs the row anyway.
  - **Mutant 2.** `template/src/pdca_harness/driver.py:487` changed to re-run the reviewer on `("fail",)` only. Brief Cases requires the re-run on "fail or unverifiable (timeout included)", and a timeout is the case that motivated the feature. The suite stays 40/40 green.
  - **Probes that catch them.** I wrote two legs in scratch. They pass on `$PDCA_TARGET` and each fails on its mutant:
    - `flow.flow` with `cfg.auto_iterate = False`, asserting `reviews == [1]`.
    - A settled row with `timeout_secs = 1` running `sleep 5`, asserting the reviewer is called twice in the wave.
  - **Lower-value survivors, for the same pass.** Each fails closed or is explanatory only, so none is worth a round alone:
    - `_note_assembled`'s branch that updates an existing marker (`template/src/pdca_harness/driver.py:296`).
    - The §6 item for a marker with no pending row (`template/src/pdca_harness/assemble.py:785`).
    - The `host_ci` id collision in `row_rounds` (`template/src/pdca_harness/gates.py:274`).

Nothing else found.
<!-- pdca:leaf-complete -->
