# Adversarial review: issue 1040, settled-round gate rows

**Evidence re-run (`$PDCA_TARGET`, scratch copies in this sandbox).**
- **Green:** `tests.test_settled_rounds` passes 16/16 on the patched tree.
- **Red:** with `template/src` reverted to the pre-fix commit and the new test kept, I get 15 failures. That matches `gate-logs/C4-verify.log`.
- **Red for the wrong reason, partly.** Five of those failures (d, i1 ×2, i3, i4) fail inside the shared `_interrupted` fixture (`template/tests/test_settled_rounds.py:192`, state `BUILT`), not on the leg's own assertion.
- **The legs can still fail on their own.** I mutation-tested each mechanism and every mutant turned its leg red:
  - the claim in `_settle_backstop`;
  - the sign-off filter;
  - `base_pin`;
  - `lane_base`;
  - the pending, marker and snapshot blockers;
  - the backstop itself;
  - the marker unlink;
  - the no-retry set.

  So the tests run the production path and are not tautologies.

## Findings

- NEEDS-HUMAN [impl] — **(P2) Pass B settles on whatever `patch.diff` holds now, not on the snapshot, and the prescribed remedy then lets accept through.**
  - **Where.** `template/src/pdca_harness/gates.py:303-345` (`run_settled`) never compares `patch.diff` with the recorded `patch_sha256` before it runs rows. `template/src/pdca_harness/cli.py:596` settles before the mismatch check at `cli.py:600`. The wave's settle step (`flow.py:4212-4217`) does no check at all.
  - **Concrete case** (no-patched-tree mode, the mode of legs a–g/i/j):
    1. A wave leaves the settled row `pending` (the `_interrupted` fixture).
    2. `patch.diff` is overwritten with P2.
    3. `cli._run` (or a resumed `_drive_wave`) runs the settled row. The row reads `$PDCA_BUNDLE/patch.diff` and sees P2 (sha `1138…`, not the snapshot's `3a57…`), and the result is spliced in as `pass` with `settled: true`.
    4. `pdca run` returns 1 and tells the human to "Copy check-settle.patch back over patch.diff".
    5. After the human does that and ticks §6, `flow.accept_blockers(d) == []`.

    The accepted bytes are P1, but the settled verdict is for P2. That breaks the owner's invariant (#1040 comment 2). I reproduced this through both `cli._run` and `_drive_wave`.
  - **Lane mode** is only partly protected. The tree is rebuilt from the snapshot, but a row that follows the shipped verify contract ("apply `$PDCA_BUNDLE/patch.diff`", `template/engine/scripts/run-verify.sh:47`) still reads P2.
  - **Unwarranted claims.** The brief says "the accept refusal enforces the snapshot", and `docs/05-check.md:610-612` says "only the snapshot is pinned". The refusal only checks `patch.diff` at accept time, not what Pass B ran on.
  - **Suggested fix.** In `driver.settle` (`driver.py:219`), so both callers get it: while `gates.snapshot_mismatch(d)` is not None, leave the rows `pending`, run nothing, and return False with the mismatch. Add a leg for it.

- NEEDS-HUMAN [impl] — **(P3) The base-ref contract changed, but the rendered template still states the old one.**
  - **The docs claim is false.** `docs/05-check.md:606` says "The shipped `run-verify.sh` resets to either". The shipped script is a skeleton that exits 1 and resets nothing (`template/engine/scripts/run-verify.sh:90-93`).
  - **The contract text is stale.** That script's contract comment, rendered into every instance, still says each base variable "is already a fully-qualified remote-tracking ref (`<remote>/<branch>`)" (`run-verify.sh:19-21`). `template/PCDA/quality-cycle/10-adapting.md:79` says the same about `$PDCA_BASE`.
  - **Why it matters.** In a deferring round, the *every-round gating* C4 verifier also gets a commit id, not only the settled row (`gates.py:646`, `:894`). An instance script that follows the stated contract (for example, splitting the remote from the branch to fetch it) would false-fail gating C4 on every deferring round. That is an IMPL item, so it would trigger a needless auto-iterate.
  - **Rubric.** "Template and rendered output stay in step". Update both rendered texts and correct the docs-05 sentence.

- NEEDS-HUMAN [impl] — **(P3) The post-Pass-B auto-iterate re-decision has no test that can fail.** Replacing `flow.py:4223-4225` with `elif False:` leaves all 16 tests green.
  - This branch is what keeps a *gating* settled row safe inside the loop (brief, Cases, "Decision order" step 3).
  - I checked by hand that it works today: a gating settled row failing on rounds 1–2 gives two auto-iterates and is handed over on round 3. So this is a coverage gap, not a behaviour bug.
  - Fix: add a leg, or answer it with a follow-up issue.

## Attempted, could not refute

- **Both accept paths** go through `accept_blockers` (`flow.py:205`, `cli.py:1585`).
- **No copy of `cfg` resets the runtime flag.** There is no `dataclasses.replace` or copy of `cfg`, the pooled lanes share one `cfg`, and `try/finally` clears the flag.
- **`pending` rows don't block auto-iterate.** They are `no_verdict` items and are skipped (`autoiterate.py:325`).
- **The pin threads through the overflow path** as well as the lane.
- **Pass B raising leaves everything `pending`, all or nothing** (leg j).
- **Leg (h) proves the lane pin and the verifier pin against a real base move:** both mutants turn it red.
- **The other legs exercise production code, not a copy:** every mutant above (claim, filter, blockers, marker, backstop) turns its leg red.

Housekeeping: my first green run wrote gitignored `__pycache__/` directories under `$PDCA_TARGET/template`. I ran nothing else there.

<!-- pdca:leaf-complete -->
