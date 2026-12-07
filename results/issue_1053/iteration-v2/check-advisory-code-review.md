# Advisory code review — issue #1053 (doctor bwrap/socat rows skipped on macOS)

I found no correctness bugs from either angle: correctness, or reuse/simplification. Nothing here needs a human, and there are no NEEDS-HUMAN items.

## What I checked

- **The production gate is correct and small.** In `template/src/pdca_harness/doctor.py:970`, `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` drops only the two rows, and only on darwin. The `== leaf sandbox ==` header (`doctor.py:958`) is still printed. The userns gate at `doctor.py:983` (`sys.platform.startswith("linux") and _have("bwrap")`) is unchanged. On win32 and every other platform the rows stay REQUIRED, which is what the brief's Cases table asks for.
- **The test helper swap is safe.** `_PlatformSys` (`template/tests/test_doctor.py:38-46`) replaces only `doctor.sys`. Every attribute except `platform` is passed through to the real `sys`, so `doctor.py:861` (`sys.version_info`) still works and `shutil.which` never takes its Windows branch on a POSIX host. Two existing cells patch `doctor.sys.platform` *inside* `_deps`/`_ready` (`test_doctor.py:528`, `:543`). Inside those helpers that name is now the `_PlatformSys` instance. The patch is still applied and restored correctly, so nothing breaks. `test_leaf_sandbox_install.py:1144` does not use `_deps` and is unaffected.
- **The tests can fail, and they check the right things.** C4 shows the darwin cell red with the production hunk reverted and green with it (`gate-logs/C4-verify.log`). The darwin cell (`test_doctor.py:936-948`) asserts three things that close the iteration-1 gap ("a differently named REQUIRED row under the header still passed"):
  - `body == []`: no printed line under the header;
  - `rows == []`: no `_Report.row` call while that header was the last one printed;
  - `rc == 0`.

  The linux and win32 guards check status, the `required=True` flag (captured through the spy, because it is never printed), the apt hint prefix and the row count. The userns cell covers all three platforms with `bwrap` present.
- **The T3 failures are not from this diff.** `test_render_then_slice` failed on `overloaded_error 529` (`gate-logs/T3-suite.log:83-94`). The publisher PATH check failed at `test_leaf_workspace_admission.py:1462` (`gate-logs/T3-suite.log:1466`). Neither file imports the changed code path. No `test_doctor` cell fails in T3.
- **The docs match the code.** `docs/05-check.md:976` and `docs/08-command-reference.md:406` describe the macOS skip and keep "prints the header" true, as the brief requires. The production change does not touch `template/` docs or `pdca.toml`, so the template-sync rule does not apply.

## Optional cleanups (P3, not blocking, no follow-up needed)

- `template/tests/test_doctor.py:528` and `:543`: their own `mock.patch.object(doctor.sys, "platform", "linux")` is now redundant. `_ready()`/`_deps()` already pin `"linux"` by default (`test_doctor.py:316`, `:334`). Dropping those two patches would leave one place that sets the platform. This is cosmetic only and does not change behaviour.
- `template/tests/test_doctor.py:902-903`: the spy re-splits the whole captured stdout on every `row` call (quadratic). Doctor output is a few dozen lines, so the cost is negligible. Noted only as an efficiency point; no change is needed.

<!-- pdca:leaf-complete -->
