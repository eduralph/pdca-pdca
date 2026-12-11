# Advisory code review — issue 1040 / settled-round-gate-rows

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Line numbers refer to the patched target at `$PDCA_TARGET`. This review is advisory and does not gate.

**Summary.** I found no P1 or P2 correctness defect.

These paths hold up when traced against the code:
- **Pass A pin.** `_run_checks` writes the snapshot before `for_gate` and unlinks it on `WorktreeError`. It resolves `verify_pin` after the tree is built.
- **Base commit.** `rebuild_for_gate` records the commit it actually reset to on both the warm and the create branch, and the create branch skips the fetch for a pinned commit.
- **Pass B splice.** `run_settled` writes once, through `_assemble_matrix`, and keeps the pin. `_finalize` now writes through a temp file and `os.replace`.
- **Idempotent settle.** The order in `driver.settle` is marker, then run, then splice, then re-assemble, then unlink. Each step can be repeated.
- **Claim-guarded backstop.** `cli._settle_backstop` takes the drive claim and `driver.settle` re-reads the state under it.
- **Wave.** The settle step sits outside `if cfg.auto_iterate:`. The `settle_failed` set and the `unsettled` filter keep an unsettled bundle out of sign-off.
- **Accept dedup.** The dedup in `accept_blockers` normalises text the same way `signoff.ensure_needs_human_item` does, and `_needs_human_block` renders plain `- [ ] <text>`, so pending rows are not added to §6 twice.
- **No lost runtime flag.** Nothing copies `Config` (`dataclasses.replace` and `copy` are not used on it), so `defer_settled_rows` reaches every lane thread of `_build_all`.

The remaining items are low-severity.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/gates.py:344` with `:356` and `:385`: Pass B now catches `OSError` and `ValueError` as well as `WorktreeError`. It then reads the reason as `str(broken).splitlines()[0]` at `:356`, and again in `_mismatch_row` (`gates.py:751`) through `:385`. Neither call is inside a `try`. If the exception's message is empty (`OSError()`, a bare `ValueError()`), this raises `IndexError` after the lane hold is closed.
  - **Effect:** the marker stays, the rows stay `pending`, and every `pdca run <id>` hits the same error. That breaks the brief's rule that "every pending id is resolved, so the backstop never loops".
  - **Likelihood:** low. Python's I/O errors carry a `strerror`.
  - **Fix:** read the reason defensively, e.g. `(str(e).splitlines() or [type(e).__name__])[0]`, in one place used by both sites.
- `template/src/pdca_harness/gates.py:364-372` copies per-row logic from `gates.py:703-708` and `:738-740`. That logic is the `_run_one(...)` kwargs (runner, `worktree_path`, `default_timeout`, `log_dir`, `confirm`, `base_pin`) and the overflow-teardown + `hold.close()` lifecycle.
  - **Risk:** a kwarg or teardown step added to `_run_checks` later would silently not apply in Pass B, and Pass B is the run that reaches the human.
  - **Possible simplification:** a small shared `_run_row(chk, cfg, bundle, wt, log_dir, base_pin)` helper. This is a P3 reuse note and does not block.
- Efficiency nit, `template/src/pdca_harness/gates.py` `settle_blockers` / `pending_rows` / `snapshot_mismatch`: one `settle_blockers(d)` call parses `check-gates.json` up to three times and hashes `patch.diff` more than once.
  - **Callers:** the wave sign-off filter, `accept_blockers` and the `pdca run` backstop.
  - **Cost:** negligible at bundle sizes.
  - **Possible fix:** pass `rec` down from the top-level read. Not worth a round on its own.

Checked against the rubric with no finding:
- template and rendered output stay in step: `rounds` is documented in `template/pdca.toml.jinja`, `docs/09`, `10-adapting.md` and `run-verify.sh`;
- fail-closed guards: an unreadable record, a missing or altered snapshot, or an unreadable pin each refuse or turn red;
- partial state on failure: one splice write, plus the marker;
- stale state: wave and backstop decisions re-read the files;
- lane locks: Pass B takes the lane lock through `for_gate(hold=…)`.

I also confirmed the new test file now pins the post-Pass-B re-decision that iteration-v4 flagged as untestable: `template/tests/test_settled_rounds.py:260-272` uses a gating settled row that fails once.
<!-- pdca:leaf-complete -->
