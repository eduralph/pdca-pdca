# build-notes — issue_1053 (doctor-sandbox-deps-linux-gate), iteration 2

Target: eduralph/pdca-harness @ main. The lane worktree's HEAD is `23aab39`, a descendant of the
brief's `0304352`. None of the four files this patch touches differs between the two
(`git diff --stat 0304352 HEAD` lists only `docs/04-do.md`, `leaves.py`,
`test_do_input_hold.py` and `test_evidence_provenance.py`), so the brief's line numbers hold.
References below are to the patched worktree.

## What the carry-forward asked, and what changed

- **C5 (implementation): protect the header-only contract in the darwin test.** The v1 darwin cell
  only checked that no `bwrap (` / `socat (` row appeared. The reviewer inserted a differently
  named REQUIRED MISSING row under `== leaf sandbox ==` and it still passed.
  - v2 reads the section as a whole (`template/tests/test_doctor.py:883-921`, `_leaf_sandbox`).
    `body` is every non-blank line printed between the exact header line `== leaf sandbox ==` and
    the next `== … ==` header. `rows` is every `_Report.row` call made while that header was the
    last one printed, kept as `(status, check, hint, required)`, because `required` is never
    printed.
  - The darwin cell (`:936-948`) asserts `body == []` and `rows == []` (no row of any name or
    status), that `bwrap (` / `socat (` appear nowhere, that the probe did not run, that the
    header is printed exactly once, and `rc == 0` (nothing REQUIRED fails, so doctor passes).
  - The reviewer's mutant, re-run here, now goes red. Evidence is under (a) below.
- **T3 runtime: a pre-existing failure caused by the host.** See the T3 bullet under "Suites and
  hooks" below. This patch neither causes nor touches it, and there was nothing to change in the
  patch for it.
- **Unchanged from v1** (C3 PASS, T2 PASS): the production gate and both doc edits. The
  carry-forward rejected the test, not these.

## Change

- `template/src/pdca_harness/doctor.py:966-971`: the `_SANDBOX_DEPS` loop (`:187`) under
  `== leaf sandbox ==` (`:958`) now iterates `deps = {} if sys.platform == "darwin" else
  _SANDBOX_DEPS` (`:970`).
  - On macOS no bwrap/socat row is emitted. The header is still printed whenever
    `_sandbox_expected` (`:361`) holds.
  - Every other platform keeps both REQUIRED rows and the apt hint, byte for byte, native
    Windows included (the brief's win32 reason).
  - The platform check has the same shape as the existing gate at `:983`
    (`sys.platform.startswith("linux") and _have("bwrap")`), which is untouched. `"darwin"` is
    the exact value CPython uses on macOS.
- `docs/05-check.md:976`: one sentence: "It skips both on macOS, whose sandbox needs neither, and
  prints the header alone." "It prints `== leaf sandbox ==`" (`:972`) stays true.
- `docs/08-command-reference.md:405-408`: adds "(not on macOS, whose sandbox needs neither)" and
  re-wraps the bullet.

## Test (`template/tests/test_doctor.py`)

- `_PlatformSys` (`:38-46`): the real `sys`, but for `platform`. Every other attribute
  (`version_info`, read at `doctor.py:861`) is forwarded to the real `sys`.
- `_deps(present, platform="linux")` (`:314-335`) pins the platform doctor reads, as the brief
  asks. `_ready` (`:373`) calls it, so every existing bwrap/socat cell now asserts the Linux
  behaviour on any host, macOS included.
  - Only `doctor`'s module-level `sys` name is swapped. Patching the real `sys.platform` to
    `"win32"` crashes on a POSIX host: the un-faked tools (`gh`, `claude`, `make`, `git`) go
    through the real `_have` → `shutil.which`, whose Windows branch calls `_winapi`, which is
    `None` there. I hit this in v1.
  - New in v2: `_deps` is a `contextlib.contextmanager`, so nothing is patched until the `with`
    enters, the same as the single patcher it returned before. v1 built an `ExitStack` that
    entered at call time; the v1 advisory flagged that as a consistency point.
  - The two existing cells that patch `doctor.sys.platform` themselves (`:528`, `:543`) still
    work. Each `with` item is evaluated after the one before it is entered, so they patch the
    proxy's attribute. Both pass.
- Class docstring (`:284-286`): one sentence. The class rule is "row NAMES, never the bare words
  'leaf sandbox'", and the new cells read the section by its whole header line, which is not a
  substring match. The sentence says so, so the rule and the cells don't read as contradicting.
- New cells (`:868-967`), all on a claude plan-advisory instance (`_sandbox_expected` true, the
  brief's fixture):
  - `test_darwin_prints_the_leaf_sandbox_header_alone`: the red cell (see above).
  - `test_linux_keeps_both_rows_required_missing` and
    `test_native_windows_keeps_both_rows_required_missing`: guards. Through
    `_assert_both_rows_required_missing` (`:923-934`), the section is exactly
    `[(MISSING, "bwrap (bubblewrap — the leaf sandbox's jail)", required=True),
    (MISSING, "socat (the leaf sandbox's network proxy)", required=True)]`. Each hint starts
    with `sudo apt install bubblewrap — ` / `sudo apt install socat — `. The body is two lines,
    the probe did not run, and `rc == 1`. That is today's behaviour.
  - `test_the_userns_row_stays_linux_only_with_a_bwrap_present`: subtests with both tools
    present. The section's rows are exactly linux `[bwrap, socat, nested user namespaces
    (bwrap)]`, darwin `[]` and win32 `[bwrap, socat]`, and the (faked) probe runs on Linux only.
    The absent case is covered by the three cells above: no probe, and no userns row in their
    exact row lists.

## Refute-your-own-test

- **(a) Is the red genuine? Yes.** I ran the project's C4 runner (`engine/scripts/run-verify.sh`,
  `PDCA_BUNDLE`/`PDCA_WORKTREE` set, from the instance root). It reported
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - Green leg: `Ran 78 tests … OK`.
  - Red leg (the runner reverts every non-test hunk, which means the doctor.py hunk and the two
    docs hunks; the test file stays): `FAILED (failures=2)`.
    - `test_darwin_prints_the_leaf_sandbox_header_alone` fails at `assertEqual(body, [])`. The
      body holds `MISSING bwrap (…) sudo apt install bubblewrap …` and
      `MISSING socat (…) sudo apt install socat …`, and the output ends
      `doctor: REQUIRED checks failed`. That is the reported defect, reproduced.
    - The darwin subtest of the userns cell fails too: two OK rows where `[]` is expected.
    - The linux and win32 guards stay green on both legs, as they must: they assert today's
      behaviour.
  - **Mutation, the reviewer's C5 probe.** With the fix applied, I added a row under the header
    on darwin (`doctor.py`, after the loop) and re-ran the same runner. The green leg went red
    for both mutants, then I removed the mutation. `git diff | cmp - patch.diff` matched
    afterwards.
    - `r.row(MISSING, "macos seatbelt (sandbox-exec)", "mutant", required=True)` →
      `AssertionError: Lists differ: ['MISSING macos seatbelt (sandbox-exec)      mutant'] != []`,
      `PDCA-EVIDENCE: C4 FAIL — bundle test red WITH the fix applied`.
    - `r.row(OK, "macos seatbelt (sandbox-exec)")` (neither REQUIRED nor MISSING) →
      `Lists differ: ['OK      macos seatbelt (sandbox-exec)      '] != []`, C4 FAIL. Any row
      under the header is caught, whatever its name or status.
- **(b) Does it drive the production path? Yes.** It calls the real `doctor.run` with the real
  `_Report.row`. The spy records each call and then calls the real method, so every row still
  prints and still sets `required_failed`. The only fakes are:
  - `_have` for the two sandbox tools;
  - `_nested_userns_probe`, so the host's bwrap is never run;
  - the platform name, on the very `sys` name that `doctor.py:970` and `:983` read.
- **(c) Does the fixture include the fault? Yes.** The instance really expects the sandbox: a
  claude plan-advisory leaf, so `_sandbox_expected` is true and the header prints. Both tools
  are absent and the platform is `darwin`, which is exactly the macOS condition that produced
  the two false REQUIRED MISSING rows (the red leg's output above).

## Suites and hooks

All runs used the project's own runners from the instance root, with `PDCA_WORKTREE` (and
`PDCA_BUNDLE`) set.

- **C4** (`engine/scripts/run-verify.sh`): PASS, as above.
- **T2** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 72 pages rendered,
  `link audit OK`. The evidence line reads
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.
- **T3** (`engine/scripts/run-suite.sh`): I ran it on the patched tree, then on the base in
  the same worktree. For the base I reverse-applied `patch.diff`, ran the suite, re-applied, and
  checked `git diff | cmp - patch.diff` afterwards. Both trees give the same verdict,
  `root suite FAILED (rc 1), driver suite FAILED (rc 1)`.

  | Tree | Root leg: outer run | Root leg: rendered run | Driver leg (template/tests) |
  |---|---|---|---|
  | patched | 52 tests, 1 failure | 3409 tests, 1 failure | 3409 tests, 1 failure (skipped=2) |
  | base | 52 tests, 1 failure | 3405 tests, 1 failure | 3405 tests, 1 failure (skipped=2) |

  - The root leg's outer failure is `test_render_then_slice`, which runs the template suite
    inside a rendered instance. That rendered run fails only on the PATH test described below.
  - The four extra tests on the patched tree are this patch's new cells, and all pass.
  - Every suite that imports `pdca_harness.doctor` passes on both trees. The failing suite does
    not import it: its two mentions of doctor are a comment and an assertion message
    (`test_leaf_workspace_admission.py:1100-1101`). The passing suites include
    `test_leaf_sandbox_install.DoctorNestedUserns`, which drives `doctor.run` with
    `platform="darwin"` (`template/tests/test_leaf_sandbox_install.py:1184-1188`) and asserts
    only the header and the absence of the userns row.
  - **The one failure, in both trees and both legs:**
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    `(family='claude', interactive=True)`, which fails with `['PATH'] != []` at
    `template/tests/test_leaf_workspace_admission.py:1462`. It is the same failure as both of
    v1's frozen T3 legs.
  - **Its cause is the host.** This host has `make sandbox-install`'s trusted copy at
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` (root:root, 755). So `leaves.sandbox_path`
    puts `leaves.SANDBOX_BIN_DIR` (`template/src/pdca_harness/leaves.py:606`) first on a claude
    leaf's PATH. The test compares the PATH the publisher's `git --version` check was asked with
    against the leaf's, so on such a host they differ.
    - A read-only check here: `leaves.sandbox_path(PATH) == PATH` is `False`, and the new
      PATH's first entry is `/usr/local/lib/pdca-harness/sandbox-bin`.
    - The codex and generic subtests get no sandbox path, and they pass.
  - The v1 reviewer's own local failure, the untrusted-bwrap check at
    `test_leaf_sandbox_install.py:1299`, did not occur here, because this host's copy is trusted.
  - **Suggested follow-up, outside #1053's scope.** Under the rubric this gets an issue
    reference, not an in-PR fix. The PATH test, or the publisher check, should account for
    `sandbox_path` on a host with the installed copy. I did not file it.
- **Target pre-commit:** `forbid machine-local files` was Skipped (no matching path), and
  `Detect hardcoded secrets` and `Detect hardcoded secrets (staged blobs, git attributes
  ignored)` both Passed.
  - I ran it with the four files staged, so both gitleaks hooks scanned the new content, then
    unstaged them. The index is clean and `git diff | cmp - patch.diff` matches.
  - The target configures no formatter, and no Python linter runs in its CI
    (`.github/workflows/`). Every added line is ≤ 99 columns.
- **Housekeeping.** The run logs are untracked files in the lane worktree (`.c4-verify.log`,
  `.mutant-verify.log`, `.mutant2-verify.log`, `.t3-patched.log`, `.t3-base.log`). They sit
  inside the harness-owned root and are not in `patch.diff`. The driver reviews from `git
  archive HEAD` plus `patch.diff`, so they never reach a gate, and the harness reclaims the
  worktree. I wrote no file of my own outside the worktree and the bundle. The project's runners
  and tests use their own temp directories.

## Ruled out

- **Keeping v1's darwin assertions and adding the reviewer's row name to an `assertNotIn`.** It
  closes one name and leaves every other one open, so it is the rejected approach again. The
  contract is "no row replaces the dropped ones", which is a property of the section, not of a
  name.
- **`rc == 0` alone.** It catches a REQUIRED non-OK row anywhere, but not an OK or WARN row under
  the header (the second mutant above). It is kept as the end-result check, next to the
  section-emptiness check.
- **Text only, or spy only.** The text catches anything printed under the header, a raw
  `print` included. The spy carries `required`, which the guards need and the text never shows.
  The cost of keeping both is one helper, `_leaf_sandbox` (`:883-921`, 39 lines), shared by all
  four cells.
- **Pinning the whole hint text in the guards.** The brief's "with the existing apt hint" is
  checked as the `sudo apt install <package> — ` prefix of each hint. The rest of the sentence
  is not this fix's to freeze.
- **Linux-only gate**: rejected by the brief. It would drop the REQUIRED rows on native Windows,
  where every claude leaf refuses to start.
- **Gating the `== leaf sandbox ==` header on darwin, or a macOS row in place of the dropped
  ones**: out of scope by the brief. The darwin cell now actively forbids the second.

## For sign-off

- The brief narrows the #1030 ruling's "gated on Linux" to "skipped on macOS", for the win32
  reason. The human confirms that at sign-off.
- T3: see above. Refreshing on a host without `make sandbox-install` (or with
  `leaves.SANDBOX_BIN_DIR` absent) should clear the publisher PATH failure. Nothing in this patch
  bears on it.
