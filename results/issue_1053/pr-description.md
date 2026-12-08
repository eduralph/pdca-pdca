## Summary
**User impact:** On a Mac, `pdca doctor` fails for any instance that uses Claude
Code's sandbox, such as one with a claude plan reviewer or a confined claude Check
leaf. It reports two required tools, `bwrap` and `socat`, as missing and tells you to
`apt install` them. Neither tool exists for macOS, and Claude Code's Mac sandbox needs
neither, so no fix makes doctor pass.

This PR makes doctor skip those two checks on macOS. Linux and native Windows keep
them as they are.

Reported in [#1053](https://github.com/eduralph/pdca-harness/issues/1053).

## What to look at
- **The change:** one platform check in doctor's leaf-sandbox section, plus a sentence
  in each of the two docs pages that describe that section.
- **On macOS after this PR:** `== leaf sandbox ==` is still printed, followed directly
  by `== workspace ==` with no rows between them. No row is added in place of the two
  dropped ones.
- **Why Windows keeps the rows:** Claude Code's sandbox does not run on native Windows,
  so every claude leaf refuses to start there. The two failing rows are what makes
  doctor fail in that case. Without them doctor would pass while no claude leaf can
  run. Their `apt` hint is still wrong for Windows; that is left for a separate change.
- **To try it on a Mac:** render an instance from this branch, configure a command-mode
  claude plan reviewer, make sure neither `bwrap` nor `socat` is on `PATH`, and run
  `pdca doctor`. No required failure should name either tool. Then run
  `cd template && PYTHONPATH=src python -m unittest tests.test_doctor`.

## Root cause
doctor prints the `bwrap` and `socat` rows, both REQUIRED, whenever the instance
expects the leaf sandbox, on every platform
(`template/src/pdca_harness/doctor.py:966-971` on `main`, from `_SANDBOX_DEPS` at
`:187`, guarded only by `_sandbox_expected` at `:361`). Only the nested
user-namespace probe below them checks the platform (`:978`), so a Mac gets two
REQUIRED MISSING rows for tools its sandbox never uses.

## Fix
- `doctor.py`: the loop iterates `{}` when `sys.platform == "darwin"` and
  `_SANDBOX_DEPS` otherwise. A comment explains why Windows keeps the rows. The match
  is exact, so any platform other than macOS (including unknown values) still gets
  both rows. The header and the Linux-only user-namespace check are unchanged.
- `docs/05-check.md` (after `:975`) and `docs/08-command-reference.md:405-410`: say
  that the two tools are not looked up on macOS.
- `template/tests/test_doctor.py`: the `_deps` helper (`:302-313` on `main`) gains a
  `platform` parameter, `"linux"` by default. It replaces the `sys` that doctor reads
  with one reporting that platform, so the existing bwrap/socat tests assert Linux
  behaviour on any host, a Mac included. Four new tests are added.

## Verification
- **Claim:** on macOS, with the sandbox expected and neither tool installed, doctor
  prints the leaf-sandbox header with no rows under it, and the missing tools cause
  no required failure anywhere in the output.
  - **Checked:** `doctor.py:966-971` on `main` emits the rows unconditionally. After
    the fix only the loop's source changes; the header (`:956-958`) is untouched.
  - **Test:** `test_darwin_prints_the_leaf_sandbox_header_alone`. It **fails on
    `main`** (both rows appear, MISSING and REQUIRED, and doctor prints `REQUIRED checks
    failed`) and **passes with the fix**. It also compares doctor's exit code and
    required failures against the same run with both tools installed. So a replacement
    row under any header, with any name, fails it, and so would gating the header.
- **Claim:** Linux and native Windows are unchanged: both rows REQUIRED and MISSING,
  with the existing `apt` hints, and doctor exits 1.
  - **Test:** `test_linux_keeps_both_rows_required_missing` and
    `test_native_windows_keeps_both_rows_required_missing` pass before and after. The
    Windows test fails if the check is narrowed to "Linux only".
- **Claim:** the nested user-namespace row still appears only on Linux, and only when
  `bwrap` is present (`doctor.py:978` on `main`).
  - **Test:** `test_the_userns_row_stays_linux_only_with_a_bwrap_present` checks the
    exact rows for linux, darwin and win32.
- **Claim:** the existing doctor tests no longer depend on the host's platform.
  - **Checked:** every existing bwrap/socat assertion goes through `_deps` (directly
    or through `_ready`), which now pins `"linux"`. With the process-wide
    `sys.platform` faked to `"darwin"`, every sandbox test passes with the pin. Without
    it, the existing bwrap/socat tests fail.
- **Suites:** `tests.test_doctor`: 78 tests pass. The full offline suite fails one
  test, `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude
  subtest, `PATH` mismatch at `template/tests/test_leaf_workspace_admission.py:1462`).
  It fails the same way on `main` without this change, on a host where
  `make sandbox-install`'s `bwrap` is installed. The `render-check` CI job on this PR
  runs on a host without that copy, so it is the clean run. Docs lint, site render
  and the link audit are clean.

Fixes #1053
