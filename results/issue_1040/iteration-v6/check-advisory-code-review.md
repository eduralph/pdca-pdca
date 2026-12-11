# Advisory code review — issue_1040 (settled-round gate rows), iteration 5 rebuild

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.
Grounded on `$PDCA_TARGET` with the patch applied. Gates: C4 is red pre-fix and green
post-fix (24 tests), T3 passes, and host-CI docs pass.

**Verdict: no P1 or P2 correctness defect found.** I checked each of the six iteration-5
sign-off items against the code:

1. Pass B builds from the snapshot, and the snapshot is re-hashed against the pin before
   `for_gate` (`template/src/pdca_harness/gates.py:307-310`). A write to `patch.diff`
   that is later put back is caught by the inode/size/mtime/ctime identity check
   (`gates.py:292`, `:338`). The leg for it is at
   `template/tests/test_settled_rounds.py:377`.
2. A non-deferring `pdca gates` keeps the pin. It keeps the pin's digest only if its own
   rows read exactly those bytes (`gates.py:235-239`). The leg is at
   `test_settled_rounds.py:354`.
3. Leg (h) now asserts that the every-round verifier gets the pinned `before` commit
   (`test_settled_rounds.py:692`).
4. Error reasons are read through one defensive `_reason`, so an empty exception message
   cannot raise (`gates.py:478-481` in the diff; used by `_mismatch_row` and by Pass B's
   unverifiable rows).
5. `_rows_on` is now the single per-row runner both passes use, covering the `_run_one`
   kwargs, the overflow teardown and the lane hold (`gates.py` `_rows_on`, called from
   `_run_checks` and `run_settled`).
6. `settle_blockers` reads the record once and passes it to `_mismatch`
   (`gates.py:416-431`).

Nothing remaining needs a human decision. Two small P3 points:

- `template/src/pdca_harness/gates.py:643`: the verifier pin
  (`worktree.commit_of(bundle, cfg, _base_ladder(...))`) is resolved after
  `rows_on.enter_context(...)` has taken the lane lock and possibly an overflow tree. The
  `shutil.rmtree` at `:650` runs after it too. Both are outside the `with rows_on:` at
  `:652`. Before this patch, the lock and overflow teardown were guarded by the
  `try/finally` that covered everything after `for_gate`. Now, if anything in this short
  window raises (for example, a `subprocess` error from `_git_out` under
  `_commit_id`), the lane lock and the overflow tree are released only when the frame or
  traceback is garbage-collected, not deterministically. The fresh `check-settle.patch`
  is also left without a record. `publish.applied_stack_base` and `_commit_id` are written
  not to raise, so this is unlikely. The fix is to move the `verify_pin` block, and the
  `rmtree`, inside `with rows_on:`, before the row loop. The "after the tree is built,
  before any row runs" ordering stays the same. (Rubric: Locks and shared worktrees.)
- `template/src/pdca_harness/driver.py:235-248`: `driver.settle` parses
  `check-gates.json` up to four times. That is `gates.unsettled` at `:235`, `:236` and
  `:248`, `snapshot_mismatch` at `:237`, and `run_settled`'s own read at
  `gates.py:287`. It also hashes `patch.diff` twice, because `run_settled` repeats the
  mismatch check at `gates.py:293`. The pre-flight at `cli.py:589` adds two more reads.
  This is the same pattern iteration 5's fix 6 removed from `settle_blockers`, now on the
  settle path. The cost is negligible (small JSON, one hash per call) and it is off the
  hot path, so it is only a tidy-up: let `run_settled` own the mismatch check, and have
  `settle` read the record once. It is not a correctness issue: `run_settled` re-checks
  under its own identity guard, so the extra reads carry no time-of-check/time-of-use
  risk.

The rubric's other recurring defect classes came out clean:

- **Partial state:** `_finalize` writes each file to a temp sibling and renames it with
  `os.replace`, JSON last. The marker is removed only after re-assembly.
- **Persistence order:** the pin records the commit `rebuild_for_gate` actually built on
  (`worktree.py` `record["base"] = base`), not a ref read earlier.
- **Fail closed:** an unreadable pin, a snapshot that no longer matches the recorded
  bytes, or a lane that cannot be rebuilt gives the gating `worktree-mismatch` red and
  turns the owed rows `unverifiable`. A `rounds` value that cannot be read runs every
  round and warns on every `run_gates` call.
- **Stale state:** `cli._settle_backstop` and the wave re-read the files before deciding.
- **Locks:** `pdca run` takes the drive claim without waiting before settling, and
  settles nothing when it is refused.
- **Tests that can fail:** C4 shows all 24 tests red pre-fix and green post-fix.

<!-- pdca:leaf-complete -->
