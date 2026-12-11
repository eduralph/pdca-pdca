# Adversarial review: issue 1040 (settled-round gate rows)

Lens: try to refute the red→green evidence and the reviewer's verdict, and find the input that breaks the fix. Line references are to the patched tree at `$PDCA_TARGET`. Everything below was re-run in a scratch copy of it.

## Refutations that landed

- NEEDS-HUMAN [impl] — **A `pdca run` during a live flow's Pass B starts a second Pass B and removes the live run's marker.**
  - **Cause.** `template/src/pdca_harness/driver.py:210-212` (the `run_issue` backstop) and `driver.py:255` (`settle_due`) treat any `check-settle.inprogress` as a dead run's leftover. They never check whether a live run still holds the bundle, although `drive_claim.held(cfg, d)` can answer that.
  - **Why the operator runs it.** For the whole of the flow's Pass B, which can take hours, the SUMMARY on disk is Pass A's. Its §6 row (`template/src/pdca_harness/assemble.py:772`) says "``pdca run <id>`` runs it".
  - **Repro.** Take the claim with `drive_claim.run(cfg).take(d)`, so `held()` returns True. Leave the bundle as a live `settle` leaves it: marker `{"phase":"running"}` and the row still `pending`. Then call `driver.run_issue(d, cfg)`. Result:
    - it runs the slow row again;
    - it unlinks the live run's marker (`driver.py:366`);
    - `settle_blockers(d)` returns `[]` while the live Pass B is still in flight.
  - **With worktree isolation on**, the second run's `for_gate` hits the held lane lock. It then splices in a gating `worktree-mismatch` FAIL and turns every settled row into `unverifiable` (`gates.py:362`). Those are ordinary §6 rows that a tick clears. The live run's later `_finalize` then rewrites `check-gates.json` whatever state the bundle has reached by then.
  - **Why this is new.** Single-step verbs take no drive claim (`drive_claim.py:46`). That is old, but before this diff `pdca run` on an AWAITING_SIGNOFF bundle did nothing (`driver.py:197`). Now it mutates the bundle.
  - **Fix.** Skip or refuse the backstop while `drive_claim.held(cfg, d)` is true, or put a liveness lock or pid in the marker. Reword the §6 row to say the command is for after the flow ends.
- NEEDS-HUMAN [impl] — **Leg (e) cannot fail on the regression it exists to catch.** Brief Design §3 says "Do not key it on `cfg.auto_iterate` alone … Leg (e) pins this."
  - **Mutation.** Change `template/src/pdca_harness/gates.py:234` to `defer_settled=cfg.auto_iterate`. All 14 tests stay green. Leg (e) passes because the `run_issue` backstop settles the deferred row straight away, so the counter is 1, nothing is `pending` and there is no marker.
  - **Fix, verified.** Add `self.assertEqual(self.reviews, [1])` after `template/tests/test_settled_rounds.py:286`. That assertion checks that plain `pdca run` reviewed after the row ran. It fails on the mutant (`[0] != [1]`) and passes on the fix. Rubric: "a test must be able to fail".
- NEEDS-HUMAN [impl] — **The re-decision after Pass B has no test.**
  - **Mutation.** Replace `template/src/pdca_harness/flow.py:849` (`return _maybe_auto_iterate(...)` in `_settle_round`) with `return False`. All 14 tests stay green.
  - **Why it matters.** `docs/05-check.md:593` and `template/pdca.toml.jinja` promise that "a settled gating row that fails is rebuilt within the budget". No leg puts a **gating** settled row through a flow.
  - **Same gap, lower priority.** No test goes red when any of these is mutated:
    - the resume re-review (`driver.py:347`, `_older` inverted or forced False);
    - the Pass B branches that settle every pending row: an unconfigured id becomes `unverifiable` (`gates.py:327`), the mismatch row is spliced in (`gates.py:362`), and a `target` skip becomes `none` (`gates.py:349`);
    - the `settle_blockers` refusal on an unreadable `check-gates.json`;
    - the `row_rounds` rule that an empty or duplicate id falls back to running every round.
- NEEDS-HUMAN [impl] — **The advisory pool is not told that `pending` is expected.**
  - **Gap.** Only the reviewer prompt got the line (`template/src/pdca_harness/leaves.py:7837`). `_advisory_prompt` (`leaves.py:9718`), `template/agents/adversary.md.jinja` and `template/agents/code-review.md.jinja` did not.
  - **The rendered wording reaches no leaf.** Advisory leaves receive the raw `check-gates.json` (`REVIEWER_INPUTS`, `leaves.py:75`, copied at `leaves.py:9842`), never `check-gates.md`.
  - **Consequence.** An advisory bullet such as "`[impl]` — C5 mutants never ran" becomes an IMPL item (`assemble.py:412-424`). That is the exact failure Brief Design §2 warns about: a rebuild every round, with Pass B reached only once the budget is spent.
  - **It also outlives Pass B.** Pass B does not re-run the advisory pool, so such a finding is still in the handed-over §6 after the row has run green.
  - **Fix.** Add the same sentence to `_advisory_prompt`. Whether a model actually writes such a bullet depends on the model, but the adversary lens is told to "default to refuted when uncertain".

## Lower severity (not a §6 item)

- P3, docs: `template/PCDA/quality-cycle/04-validation-tooling.md:67` still says a row's `result` "is one of `pass` / `fail` / `unverifiable` / `deferred` / `none`". That shipped vocabulary is now wrong. The result list in `02-cycle-artifacts.md:108` has the same gap.

## Refutation attempts that failed

- **Red→green evidence holds.**
  - Post-fix: 14 of 14 tests pass.
  - With the production hunks reverted: 11 of 14 fail. The three that pass are (e), plus the advisory-pending and fail-outranks-pending legs of (f). This matches `gate-logs/C4-verify.log`.
  - The red results are assertion failures, not import errors, so this is not a disguised 77.
  - The tests go through production entry points (`flow._drive_wave`, `flow.flow`, `driver.run_issue`, `cli._signoff`, `flow._apply_decision`) with real shell gate commands that count runs on disk. The C5 "production, not a copy" claim is warranted.
- **No Pass B on a round about to be rebuilt.** In the wave path, `_apply_decision(apply_now=False)` leaves the bundle at ITERATE_DO, so `_settle_round` skips it (`flow.py:4245`).
- **No Check escapes the deferral span.** Every `_build_all` and `driver.advance` call is inside `_wave_passes`. Pooled lanes are threads that share `cfg`. Outside a lane, Pass B rebuilds base + patch.diff in the serial tree, exactly as a serial Check does.
- **No false hold.** `_size_backstop` and `run_review` never write `SUMMARY.md`.
- **The splice replaces the row in place.** `_pending_row` has the same identity as the row `_run_one` writes: check label, `gating` defaulting to True, `element` and `rule_id`.
- **No import cycle.** `gates.PENDING_RENDERED` is read when `leaves` is imported, and every module imports cleanly when it is the first import.
- **Out of scope here.** The hold path, the `render_md` wording and `host_ci` survive mutation as expected. The brief makes them reviewer-only, so they are not filed.
<!-- pdca:leaf-complete -->
