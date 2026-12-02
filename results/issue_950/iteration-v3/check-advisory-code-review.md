# Advisory code review — issue #950 (round 3)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` (patched tree). Gate evidence: C4 PASS, T3 `Ran 3247 tests … OK (skipped=3)` (gate-logs/T3-suite.log).

**Verdict: clean on both lenses.** I found nothing at P1 or P2, and no NEEDS-HUMAN items.

What I checked:

- **The PATH rule** (`template/src/pdca_harness/leaves.py:700-764`, call site `:776`):
  - It fails closed on every stat, listdir and read error.
  - It returns a copy and never mutates its input. `None` stays `None` when nothing changes.
  - A dropped `PATH` is left dropped.
  - It changes only claude leaves (`settings_scope_argv`).
  - The `gh` shim goes first only when its directory was registered by `guard.shim_env` (`template/src/pdca_harness/guard.py:41-46`, `:69`). That registration happens after the shim directory is put at the head of `PATH` (`leaves.py:3251`), so the ordering holds.
- **The doctor row** (`template/src/pdca_harness/doctor.py:580-607`, `:807-810`):
  - The row is gated by `_sandbox_expected`, which is claude-only, so a codex leaf is never blocked by it.
  - The probe resolves `bwrap` on the same `sandbox_path` that a leaf gets.
  - A timeout or an `OSError` from the probe reports MISSING, so it fails closed.
  - The other `SandboxDeps` tests all use `_deps(False)` and never reach the real probe. The one test that would reach it is mocked (`template/tests/test_doctor.py:792-793`), so the suite stays hermetic.
- **The installer** (`template/scripts/install-leaf-sandbox.sh`):
  - All validation runs before the first write (`:477-492`). This includes the loaded-profile-without-file refusal, which closes the round-2 P3.
  - It snapshots the host before arming rollback (`:497-528`). `restore` covers the profile states this run can produce, including the refresh's own grant-withdraw path. If the refresh unloads the profile, `restore` sees `was_loaded=1`, `loaded_by_run=0` and the file back, and reloads it.
  - The copy is restored by rename (`:435`).
  - The uninstall refuses to remove anything while the profile is still loaded (`:400`).
  - The apt hook cannot fail apt (`:292`).
  - Finding the round-1 and round-2 items fixed is what I observed in the code, not a ruling that they are closed.
- **Partial state, persistence order, workflow paths**: no tracker, branch or worktree state is touched, and no workflow is changed. The rubric classes that apply here are covered by the installer's validate-then-write order and its rollback.

Non-blocking notes (P3 or lower; no action needed):

- `template/src/pdca_harness/doctor.py:595`: the `or "bwrap"` fallback cannot run. The caller has already required `_have("bwrap")` (`:807`), and `sandbox_path` only adds an entry in front of a `PATH` that already resolves a `bwrap`. It is harmless and could be dropped.
- `template/src/pdca_harness/leaves.py:688-697`: `_same_bytes` reads both `bwrap` binaries in full on every `_invoke` (about 100 KB per spawn). Next to the cost of a leaf spawn this is negligible, so I am not recommending a change.

<!-- pdca:leaf-complete -->
