# build-notes — issue_1053 (doctor-sandbox-deps-linux-gate)

Target: eduralph/pdca-harness @ main. The worktree HEAD is `23aab39`, a descendant of the
brief's `0304352`. `doctor.py` line numbers are those of the brief, shifted by the edit itself.
Line references below are to the patched worktree.

## Change

- `template/src/pdca_harness/doctor.py:965-971`: under `== leaf sandbox ==`, the
  `_SANDBOX_DEPS` loop (`:187`) now iterates `deps = {} if sys.platform == "darwin" else
  _SANDBOX_DEPS`. On macOS no bwrap/socat row is emitted. The header (`:958`) is still printed
  whenever `_sandbox_expected` (`:361`) holds. The userns gate (`:983`) is untouched; it
  already needs Linux and a `bwrap`. Every other platform, win32 included, keeps both REQUIRED
  rows and the apt hint unchanged. This follows the brief's narrowing from "Linux only" to
  "skip on darwin", for the win32 false-security reason.
  - The `sys.platform == "darwin"` test mirrors the existing `sys.platform.startswith("linux")`
    shape at `:983`. "darwin" is the exact value CPython uses on macOS.
- `docs/05-check.md:976`: one sentence. The rows are skipped on macOS and the header prints alone.
- `docs/08-command-reference.md:405-408`: adds "(not on macOS, whose sandbox needs neither)".
  The bullet is re-wrapped to stay under the doc's line width.

## Test (`template/tests/test_doctor.py`)

- `_deps(present, platform="linux")` (`:313`) now also pins the doctor's platform, so the
  existing bwrap/socat cells assert the Linux behaviour on any host, macOS included.
  - **Deviation in mechanism, not in effect.** My first attempt patched the global
    `doctor.sys.platform`, which is `sys.platform` itself. It crashed on a POSIX host for
    `"win32"`: the un-faked tools go through the real `_have` → `shutil.which`, and
    `shutil.which` checks `sys.platform == "win32"` and calls `_winapi`, which is `None` here.
  - So `_deps` now replaces only `doctor`'s module-level `sys` name with `_PlatformSys`
    (`:38`), a proxy onto the real `sys` that overrides `platform`. The production code reads
    `sys.platform` through that name, so it still drives the production gate.
  - The existing `mock.patch.object(doctor.sys, "platform", "linux")` cells (`:517`,
    `:532` after the shift) still work. They patch the proxy's attribute, because the `with`
    items enter left to right.
- New cells (`:865-935`):
  - `test_darwin_has_no_bwrap_or_socat_rows` (red pre-fix)
  - `test_linux_keeps_the_bwrap_and_socat_rows_required` (guard: both rows MISSING with
    `required=True`, apt hints present)
  - `test_native_windows_keeps_the_bwrap_and_socat_rows_required` (guard)
  - `test_the_userns_row_stays_linux_only_with_a_bwrap_present` (subtests for linux, darwin
    and win32)
- The instance for each cell is a claude plan-advisory leaf, which makes `_sandbox_expected`
  true. "No REQUIRED MISSING from either" is checked by spying `_Report.row` and inspecting
  the `(status, check, required)` tuples. The printed row does not show `required`.

## Refute-your-own-test

- **(a) Is the red genuine?** Yes. `engine/scripts/run-verify.sh` (the C4 gate) reported
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Red leg: with only the doctor.py hunk reverted, `test_darwin_has_no_bwrap_or_socat_rows`
    FAILs on `assertNotIn("bwrap (", out)`. The output shows `MISSING bwrap (…)` and
    `MISSING socat (…)` and ends with `REQUIRED checks failed`.
  - The linux, win32 and userns guards stayed green on both legs.
- **(b) Does it drive the production path?** Yes. `doctor.run` is the real code. Only
  `_have` for the two sandbox tools, `_nested_userns_probe` and the platform name are faked.
  The platform is faked on the very `sys` name that `doctor.py:970` reads.
- **(c) Does the fixture include the fault?** Yes. The instance really has the sandbox
  expected (a claude plan-advisory). Both tools are absent, which is exactly the condition
  that produced the false REQUIRED MISSING on macOS.

## Suites and hooks

- `template/tests/test_doctor.py`: 78 tests OK.
- `engine/scripts/run-suite.sh`: one failure, which predates this patch:
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`).
  - It reproduces with my changes stashed. On the base tree that class gave
    `FAILED (failures=1)`.
  - It is host-PATH dependent and does not touch doctor.
  - Root `test_render_then_slice` fails only because it runs that same suite inside the
    rendered instance.
- `engine/scripts/run-docs-check.sh`: lint and link audit clean.
- Target pre-commit (forbid-machine-local-files and gitleaks ×2): Passed or Skipped on all
  four files. The target configures no formatter.

## Housekeeping note

I redirected one suite log to `/tmp/claude-1053-suite.log`, which is outside the
harness-owned roots. That was a slip. It is a plain log with no secrets, and I left it for
the harness or human to reclaim; cleanup is not mine to perform.

## Ruled out

- **Linux-only gate:** rejected by the brief. It would drop the REQUIRED rows on native
  Windows, where every claude leaf refuses to start.
- **Gating the whole `== leaf sandbox ==` block on darwin:** out of scope. The brief keeps
  the header.
- **A macOS row in place of the dropped ones:** out of scope.

## For sign-off

The brief narrows the #1030 ruling's "gated on Linux" to "skipped on macOS". The human
confirms that at sign-off.
