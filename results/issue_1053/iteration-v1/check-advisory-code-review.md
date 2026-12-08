# Advisory code review: issue_1053 (doctor bwrap/socat rows skipped on macOS)

**Verdict: no blocking issues on either lens.** No NEEDS-HUMAN items.

## Correctness

- `template/src/pdca_harness/doctor.py:970`: the gate `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` follows the Cases table. darwin drops both rows. linux, win32 and every other value keep them. The `== leaf sandbox ==` header (`:958`) is still printed. The userns gate at `:983` is unchanged. Doctor has no other `sys.platform` reader (only `:970` and `:983`), so nothing else changes behaviour.
- `template/tests/test_doctor.py:38-46,331-332`: the `_PlatformSys` proxy replaces only `doctor.sys`. Every other attribute (for example `sys.version_info` at `doctor.py:861`) still reaches the real `sys`. `shutil.which` keeps the host's real platform, so the win32 cell avoids crashing in the Windows branch of `which`.
  - The existing cells at `test_doctor.py:526` and `:541` patch `doctor.sys.platform` after entering `_ready()`/`_deps()`. They now patch the proxy's attribute, and that still works.
  - The other suite that drives `doctor.run` (`test_leaf_sandbox_install.py:1126-1146`) patches `doctor.sys.platform` itself and defaults to `"linux"`. Its darwin cell (`:1184-1188`) asserts only the header and the absence of the userns row, and both still hold under the patch.
  - So both suites that import the changed code stay host-independent.
- The new cells can fail. The darwin cell spies on `_Report.row`, whose signature matches `doctor.py:63`, and asserts there are no dep rows. C4 (`gate-logs/C4-verify.log`) confirms that cell goes red when the production hunk is reverted. The linux and win32 cells guard against over-gating, and the userns subTest covers all three platforms.
- T3 is red (`gate-logs/T3-suite.log`), but neither failure is in code this diff touches:
  - `test_render_and_run.RenderAndRun.test_render_then_slice`;
  - `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (a `PATH` difference).
  - Neither imports the doctor sandbox rows or the `_deps` helper, so I don't attribute either to this patch.

## Reuse / simplification (optional, non-blocking)

- `template/tests/test_doctor.py:526` and `:541`: now that `_deps` pins `"linux"` by default, these cells' own `mock.patch.object(doctor.sys, "platform", "linux")` is redundant. The patch didn't touch these lines, so leaving them is fine. Dropping them later would be a small cleanup, not a defect.
- `template/tests/test_doctor.py:331-333`: `_deps` builds and enters an `ExitStack` when it is *called*, not in `__enter__`. So the patches are live before the `with` statement takes ownership. `_ready` (`:374-378`) already works the same way, and every call site enters the result straight away, so nothing leaks today. Noted only for consistency, not as a finding.

<!-- pdca:leaf-complete -->
