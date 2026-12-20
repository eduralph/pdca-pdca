# Advisory code review — issue 909 (gate run writes only driver-captured evidence)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I read the target at `$PDCA_TARGET` with the patch applied. Gate evidence: C4-verify passed, red pre-fix and green post-fix (`gate-logs/C4-verify.log`, 148 + 46 + 27 tests OK). T3-suite also passed.

**Verdict: no correctness defect found that needs fixing in this PR (no P1 or P2).** I traced these paths and found them sound:

- **Refused runs exit cleanly in `run_gates`** (`gates.py:255-267`). `raise watch.refused(...)` sits in the `except _Touched` clause, so the sibling `except BaseException` never wraps it. A `GateRunRefused` from `watch.arm()` or from the `_attests` refusal reaches `abort()` while the watch is unarmed, so it is re-raised untouched.
- **Ordering in `_run_checks`.** The watch is armed after the snapshot, tree build and `verify_pin` (`gates.py:725`). `close()` runs inside `with rows_on`, before the overflow tree is torn down. `gate-logs/` is cleared and written only after the final comparison (`gates.py:790-799`). Rows still get `duration_secs` then `log`/`log_error`, because `_write_logs` mutates the same row dicts before `_assemble_matrix` and before `run_settled`'s splice.
- **Every command is followed by `observe`.** That covers the first attempt and the confirm-once re-run (`gates.py:1650`, `:1662`), and `host_ci` rows too, since they run through the same `run()`.
- **The settled round** (`run_settled`, `gates.py:368-395`). A whole clean-up returns `rec` unspliced, and an incomplete one raises. So `driver.settle` (`driver.py:248`) assembles nothing over a partial clean-up, as Cases row 45 requires.
- **`pdca gates` takes the drive claim** (`cli.py:1260-1272`), copying `_settle_backstop`. The claim file lives under `_claims_dir`, outside the bundle (`drive_claim.py:90-97`), so it does not disturb the survey.
- **Driver writes while rows run.** I found no write to an owned bundle name: `_attempt`'s `watch=` is only `progress.bundle_activity` (read). So a clean run cannot refuse itself.
- **Edited existing tests** (`test_settled_rounds.py`, `test_autoiterate.py` and others). The edits move review-leaf outputs to after `run_gates`, to match the real Check order (`driver.py:108-119`), and recast the #1040 "attests no one patch" cell to the superseding outcome. None weakens an assertion beyond what the brief's Supersedes clause rules.

Non-blocking notes (P3 or lower; none needs a human):

- `template/src/pdca_harness/gates.py:1287`: `_Watch.abort` swallows any `Exception` from `_clean()` / `_line()` and prints nothing. If the clean-up itself fails while an interrupted or raising run is unwinding, no line names what was planted. The original exception still propagates, so nothing is recorded, and a leftover later-beat plant is caught by the launch refusal at the next fresh Check. This is a gap in the "say so in one line" contract, not a fail-open. It could print a minimal fallback line through `_refusal(self.d, "…clean-up failed…")` in a nested `try`. Follow-up issue at most.
- `template/src/pdca_harness/gates.py:1081`: `_read_whole` is `do_safety._read_held` (`do_safety.py:522-541`) without the `_HOLD_FILE_MAX` cap and plus the mode. Keeping it separate is defensible, because the brief keeps `do_safety` unchanged. An optional `cap=None` on `_read_held` would remove the duplicate if that constraint is ever relaxed.
- `template/src/pdca_harness/gates.py:1026`: `_node` is close to `do_safety._lstat_id(p, ctime=True)` (`do_safety.py:1200`). The deliberate differences are that directory times are dropped and mode bits are split out, and the docstring explains them. No action needed.
- `template/src/pdca_harness/gates.py:1155-1160`: `_Cleaned` declares mutable defaults (`[]`, `{}`) on a `NamedTuple`, and every instance shares them. No path mutates them today (`_undo` always passes fresh lists, and `_Cleaned(moved=True)` is read-only), so this is a latent hazard only. `()` or `None` defaults would rule it out.

<!-- pdca:leaf-complete -->
