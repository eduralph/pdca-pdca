# Advisory code review: #909 (gate run writes only driver-captured evidence)

What I looked at: `gates.py` (`_InputHold`, `_held_rows`, `_write_gate_logs`, the `_run_one` `before` hook, `run_settled`), `cli.py`, `assemble.py`, and the cells appended to `test_evidence_provenance.py`. All lines are cited on `$PDCA_TARGET` with the patch applied. I re-ran `tests.test_evidence_provenance`, `tests.test_gate_logs` and `tests.test_check_resume` on the target: 106 tests, all OK. The gate evidence agrees: C4 is red before the fix and green after it, and T3 passes.

## Correctness

I found no new correctness bug in the hold logic. These paths behave as the brief asks:

- The restore before each row and each confirm attempt (`template/src/pdca_harness/gates.py:1031-1070`) runs through the `before` hook. That hook fires after the `cmd_error` early return and before the base ladder reads `brief.md`.
- The sweep, then the log write, then `_finalize` run in the brief's order (`gates.py:781-789`). The logs are written only when no row raised and nothing was lost.
- `BundleChanged` is caught in both CLI entries: `cli.py:470` and `cli.py:1251`.

I also checked these edge cases and they are harmless:

- **Inode reuse in `_held_as`.** A matched entry is always followed by a byte put-back or a "lost" verdict, so a false match changes nothing.
- **Restore and the #1040 `_identity` attestation.** A restored `patch.diff` gets a new inode, so the settled round drops its pin. That fails toward not attesting.
- **Batch flow.** It catches `Exception` per bundle (`flow.py:72`), so a `BundleChanged` cannot abort a wave.

## Findings

- NEEDS-HUMAN [human] — **The fix uses a different mechanism from the one the brief prescribes.** The brief says planted files are "moved to the quarantine directory with #919's routine", the §6 item comes "from #919's quarantine record … no new `assemble.py` code is expected", and fail-closed "relies on #919's `EVIDENCE_HOLD` marker". The target base has none of these: no quarantine routine and no `EVIDENCE_HOLD` in `state.py`. So the patch does three things the brief did not plan:
  - In the normal path it **deletes** plants through #976's `_scrub_planted` (`template/src/pdca_harness/gates.py:1265`). A forged `SUMMARY.md` or `check-gates.json` is destroyed, and only its name survives on the stderr line and in §6. The §6 item then asks the human to "find which gate's command wrote there", with no artifact left to look at.
  - It adds new §6 code (`template/src/pdca_harness/assemble.py:435`).
  - It replaces the marker with a three-step fallback (`gates.py:1380-1430`): move `patch.diff` and the close marker aside so the bundle reads PLANNED; failing that, move the whole bundle directory to a sibling `.pdca-gate-kept-…` name so it reads UNPLANNED.

  Each choice is coherent and documented in docs 05. Together they are an architectural deviation from the brief's dependency on #919/#920 that the human should ratify, or else re-scope once #919 lands. Moving a bundle directory out of its `issue_<id>` path is the most invasive of the three.

- Efficiency (minor, no action needed) — `restore()` recomputes `do_safety._fingerprint` over **every** top-level entry before each row and each confirm attempt, and again in the sweep (`template/src/pdca_harness/gates.py:1050`). That includes full recursive SHA-256 walks of `sources/`, every archived `iteration-v*/` (each holding its own `gate-logs/`) and the pre-run `gate-logs/`. The cost grows with iteration count × rows × attempts. It is negligible next to a T3 run of about 430 s today, but it is the hot spot if bundles grow. Comparing a cheap `lstat` tuple first (size, mtime_ns, ctime_ns, ino) before hashing would remove most of it without weakening detection, because a write always moves ctime.

- Simplification (minor, no action needed) — In `_held_rows` (`template/src/pdca_harness/gates.py:781-789`), the `hold is None` plus `log_dir is not None` combination is unreachable. `run_gates` (`gates.py:257`) is the only caller that passes `log_dir`, and it always passes a hold. The helper could drop the `nullcontext` branch, or assert the pairing, so a future caller cannot get logs written with no hold.

Nothing in the diff falls in the rubric's noise classes (DCO, metadata). The template and docs move together: `pdca.toml.jinja`, `10-adapting.md`, and docs 05 and 08 are all updated.

<!-- pdca:leaf-complete -->
