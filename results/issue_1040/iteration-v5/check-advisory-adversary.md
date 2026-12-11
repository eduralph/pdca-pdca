# Adversarial review: issue_1040 / settled-round-gate-rows (iteration 5)

**Overall: I could not refute the fix.** I found no input that makes production attest the wrong tree or bytes, or that lets accept through over a `pending` row, the marker, or a snapshot mismatch. What remains is one gap in the tests, one design point for the human, and two notes on the evidence.

**Red→green re-run at `$PDCA_TARGET`.** I copied `template/` into scratch so the target was never written. Green: 21/21 OK. Red: I replaced the 11 production modules with `HEAD` (`ff0cedb`) and kept the new test. It loads, and 21 checks fail, legs and sub-tests counted, the same as `gate-logs/C4-verify.log`. The legs reach production through `flow._drive_wave`, `cli._run`, `driver.run_issue`, `gates._finalize` and `flow.accept_blockers`, not through a copy.

**Mutation probes.** I made 22 one-line mutants of the production hunks. 15 made the suite fail. These include:
- dropping the post-Pass-B re-decision (`flow.py:4224`), last round's P3;
- dropping the hash check on the snapshot (`gates.py:335`), last round's P2;
- dropping the claim, the sign-off-queue filter, the retry guard, the marker, the post-run discard and the digest nulling;
- ignoring `base_commit` in `worktree.py:1001`, and sending Pass B to the primary checkout.

**What I tried and could not break:**
- a base that moves in the middle of Pass A (the lane base comes from `rebuild_for_gate`, and both branches set `base` before `record["base"]`, `worktree.py:1009/1026/1070`);
- a snapshot tampered with on its own;
- `patch.diff` changing during Pass A or Pass B;
- a run that dies mid-write (`gates.py` `_finalize` writes temp file + `os.replace`, JSON last), after the splice, or after Pass B raised;
- a `pdca run` racing a live claim, and the claim checked before it is taken (`driver.settle` re-reads state);
- the auto-iterate decision with `apply_now=False` (it records §9, so the bundle leaves AWAITING_SIGNOFF before the settle step: no Pass B on a round being rebuilt);
- whether the de-duplicated `accept_blockers` list can be cleared by ticking §6 (it can't: a ticked row comes back as a bare blocker; a probe showed §6 and the blockers matching);
- the flag leaking out of `_build_all` (`try/finally`, guarded by leg (e)'s wave in the same process);
- whether `worktree._target` depends on `cfg.worktree` (it doesn't, so with isolation off the verifier pin still resolves);
- something else in the harness rewriting `patch.diff` after Check (only the stub Do writes it).

## Findings

- NEEDS-HUMAN [impl] — **(P3) Nothing tests that Pass A's every-round verifier gets the pinned commit.** The production code does it (`template/src/pdca_harness/gates.py:678`, `:708`), and the brief requires it "in Pass A and in Pass B" (brief Cases, Verifier base). `docs/05-check.md:605` states it too: "the every-round C4 row included". But the mutant `base_pin=verify_pin` → `base_pin=None` at `gates.py:708` passes all 21 tests. Leg (h)'s only every-round row declares `"verifies_base": False` (`template/tests/test_settled_rounds.py:614`).
  - **Concrete case:** leg (h)'s setup, plus an every-round `C4` verifier row that runs after the base moved. On green it records `63b9488…` (the pinned commit). On the mutant it records `origin/main`, which now points at the advanced commit, so it disagrees with the lane and with the settled verifier. The suite stays green either way.
  - **Fix:** let leg (h)'s gating row also receive the ladder, and assert that the value it records is the `before` commit id.

- NEEDS-HUMAN [human] — **(P3, design) Rows are deferred even on a round that auto-iterate can no longer rebuild.** `flow.py:4190` sets `cfg.defer_settled_rows = cfg.auto_iterate` for the whole wave. It does not look at each bundle's remaining budget (`autoiterate.count(d) < cfg.max_auto_iters`).
  - **Concrete case:** probe with `auto_iterate = True`, `max_auto_iters = 0`. The round still defers (`check-settle.patch` is written), the reviewer is shown `T2-slow` as `pending`, and the row then runs once in serial Pass B.
  - **Cost:** nothing is saved. The row leaves the parallel lanes for the serial post-pass, and the review becomes blind to its result for no reason. The same holds on the final round of any bundle whose budget is spent.
  - **Why this is for the human:** the patch follows the brief's "Who defers" exactly. But the brief's Impact line "still strictly less than paying on every round" (brief:255) is false for wall-clock time in a wide wave on those rounds. Deferring per bundle only while budget remains would change the brief's scope, so a human should decide.

- **(Note on the evidence, no action.)** The C4 red count overstates what each leg proves on its own. Legs (d), (d′ owed rows), (i1), (i3) and (i4) go red pre-fix at the `_interrupted` helper's precondition (`test_settled_rounds.py:205`, state `BUILT`), not at their own assertion. The module docstring (`:20-22`) says each leg "goes red on its own assertion". The mutation probes make up for this: the claim mutant fails (i3), the queue-filter mutant fails (i4), the `accept_blockers` mutant fails (d), and the marker mutant fails (i1)/(i2). So each leg's own assertion is live.

- **(Note, brief Cases with no test, outside the legs.)** Each of these mutants also passes the suite:
  - `confirm=True` → `False` in Pass B (`gates.py:367`);
  - dropping the `target` skip in Pass B (`gates.py:361`);
  - dropping the "row no longer configured" branch (`gates.py:355`). This turns that case into an uncaught `IndexError` out of `driver.settle`/`cli._run`.

  The production code handles all three correctly. The brief says to keep the tests to legs (a)–(j), so I don't raise these as findings.

<!-- pdca:leaf-complete -->
