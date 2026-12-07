# build-notes — issue_1053 (doctor-sandbox-deps-linux-gate), iteration 3

Target: eduralph/pdca-harness @ main.

- The lane worktree's HEAD is `23aab39`, a descendant of the brief's `0304352`. None of the four
  files this patch touches differs between the two: `git diff --stat 0304352 HEAD --` over
  them is empty. So the brief's base line numbers hold.
- References are to the patched worktree unless marked "base".

## What the carry-forward asked, and what changed

### T5 [impl]: isolate the darwin test from unrelated REQUIRED core checks

- **The problem.** v2's darwin cell ended with `assertEqual(rc, 0)`.
  - `rc` is the whole run's verdict (`template/src/pdca_harness/doctor.py:1042`).
  - The core section's REQUIRED rows answer for the host: `python >= 3.11` (`:862`),
    `python venv (ensurepip)` (`:864-869`), `make` (`:870`) and `git` (`:884`).
  - The reviewer faked only `make` absent. The section stayed empty, but the cell went red for
    a reason that has nothing to do with the contract.
- **The fix.** v3 no longer asserts a fixed exit code. The darwin cell compares its run with
  **the same run with both tools installed** (`template/tests/test_doctor.py:940-946`).
  - `(rc, _required_failures(rows))` must be equal in both runs. `_required_failures`
    (`:922-927`) lists `(header, status, check)` for each REQUIRED row that did not pass, under
    any header.
  - Every row the cell is not about appears the same way in both runs, so it cancels out,
    whatever the host lacks.
  - The two runs differ only in whether `bwrap` and `socat` are present. So any REQUIRED
    failure their absence causes shows up as a difference, wherever it is printed.
- **Evidence.** The mutation runs under (a) below show both properties:
  - With `make` faked absent, none of the four new cells fails.
  - A REQUIRED row moved under another header is still caught with `make` absent, although
    both runs then exit 1.
- **To support this:**
  - The spy in `_plan_reviewer_run` (`:883-908`) now records every `_Report.row` call of the
    run with the header it falls under, not only the calls under `== leaf sandbox ==`.
    `_required_failures` needs the whole run.
  - The section view is a separate helper, `_leaf_sandbox` (`:910-920`). It still requires the
    header exactly once and returns the printed body and the rows reported there.
- **Unchanged.** The linux / win32 guards keep `rc == 1`, which is host-independent: their two
  REQUIRED MISSING rows set `required_failed` (`doctor.py:63-68`), and that alone makes `run`
  return 1 (`:1042-1044`). The userns cell never asserted an exit code.
- **Dropped:** v2's `_status(out, "plan-advisory:pr") == OK` in the darwin cell. It checked the
  fixture, not the contract. `_leaf_sandbox` requiring the header exactly once already proves
  `_sandbox_expected` held.

### T3 runtime: "decide whether to refresh the broad runtime evidence on a clean host"

- This is a decision about the host, not build work. Nothing in this patch causes it, and the
  in-scope fix cannot clear it. See "T3" under "Suites and hooks": fresh runs, the base
  comparison, the cause, and a proposed follow-up issue.

### Kept from v2

v2 passed C3, C4, C5, T1 and T2, and the advisory code review found no bug. Kept unchanged:

- the production gate and both doc edits;
- `_PlatformSys`;
- `_deps(present, platform="linux")`;
- the guard and userns cells;
- v2's fix for the iteration-1 C5 finding: `body == []` and "no row reported under the
  header", which the probes below re-check.

## Change

- **`template/src/pdca_harness/doctor.py:966-971`** (base `:966`).
  - The `_SANDBOX_DEPS` loop (`:187`) under `== leaf sandbox ==` (`:958`) now iterates
    `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` (`:970`). The comment at
    `:966-969` says why, including why native Windows keeps the rows.
  - On macOS no bwrap/socat row is emitted. The header still prints whenever
    `_sandbox_expected` (`:361`) holds.
  - Every other platform keeps both REQUIRED rows and the apt hint byte for byte, native
    Windows included (the brief's win32 reason).
  - The check has the shape of the existing gate at `:983` (base `:978`):
    `sys.platform.startswith("linux") and _have("bwrap")`, which is untouched. `"darwin"` is
    CPython's exact `sys.platform` value on macOS.
- **`docs/05-check.md:976`.** Adds one sentence: "It skips both on macOS, whose sandbox needs
  neither, and prints the header alone." The sentence "It prints `== leaf sandbox ==`" (`:972`)
  stays true.
- **`docs/08-command-reference.md:405-408`.** Adds "(not on macOS, whose sandbox needs
  neither)" and re-wraps the bullet.
- **Not touched:**
  - `template/pdca.toml.jinja:855-858`: its "dependencies (bubblewrap, socat)" sentence describes
    the sandbox those tools serve and makes no platform claim about the doctor rows. Touching a
    rendered config comment would also widen the `copier update` surface for no gain.
  - The module docstring (`doctor.py:11-15`): it says "its dependencies are checked". The
    macOS sandbox has none of these two, so that stays true.

## Test (`template/tests/test_doctor.py`)

- **`_PlatformSys` (`:38-46`).** The real `sys`, except for `platform`. Every other attribute,
  `version_info` (`doctor.py:861`) included, is read live from the real `sys`.
- **`_deps(present, platform="linux")` (`:314-335`; base `:302-313`).** Pins the platform doctor
  reads, as the brief asks. It is a `contextlib.contextmanager`, so nothing is patched before
  the `with` enters.
  - `_ready` (`:373-380`) calls it, so every existing bwrap/socat cell now asserts the Linux
    behaviour on any host, macOS included.
  - Only `doctor`'s module-level `sys` name is swapped. Patching the real `sys.platform` to
    "win32" crashes on a POSIX host: the un-faked tools go through the real `_have` →
    `shutil.which`, whose Windows branch needs `_winapi`.
  - The two cells that patch `doctor.sys.platform` themselves (`:528`, `:543`; base `:506`,
    `:521`) still work. In a `with A, B:` statement, `B` is evaluated after `A` is entered, so
    they patch the proxy's attribute, and both pass.
- **Class docstring (`:285-286`).** One added sentence: the new cells read the section by its
  whole header line, which is not the "bare words" substring match the class rule forbids.
- **New cells (`:868-981`)**, all on a claude plan-advisory instance (`_sandbox_expected` true,
  the brief's fixture):
  - `test_darwin_prints_the_leaf_sandbox_header_alone` (`:929-946`), the red cell. It asserts:
    - header printed exactly once (inside `_leaf_sandbox`);
    - `body == []`, nothing printed under the header;
    - no `_Report.row` call under it, of any name or status;
    - no `bwrap (` and no `socat (` anywhere in the output;
    - the probe did not run;
    - the host-independent verdict comparison above.
  - `test_linux_keeps_both_rows_required_missing` and
    `test_native_windows_keeps_both_rows_required_missing` (`:963-969`), the guards. Through
    `_assert_both_rows_required_missing` (`:948-961`) they assert that:
    - the section's rows are exactly `[(MISSING, bwrap…, required=True), (MISSING, socat…,
      required=True)]`;
    - the hints start with `sudo apt install bubblewrap — ` / `sudo apt install socat — `;
    - the body has two lines;
    - there was no probe;
    - `rc == 1`.
  - `test_the_userns_row_stays_linux_only_with_a_bwrap_present` (`:971-981`): subtests with both
    tools present.
    - The section's rows are exactly: linux `[bwrap, socat, nested user namespaces (bwrap)]`,
      darwin `[]`, win32 `[bwrap, socat]`.
    - The (faked) probe runs on Linux only.
    - The absent case is the three cells above: no probe, and no userns row in their exact row
      lists.

## Refute-your-own-test

### (a) Genuine red? Yes

I ran the project's C4 runner, `engine/scripts/run-verify.sh`, from the instance root with
`PDCA_BUNDLE` and `PDCA_WORKTREE` set, under `timeout`. It printed
`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

- **Green leg:** `Ran 78 tests … OK`.
- **Red leg:** the runner reverts every non-test hunk (doctor.py and both docs) and keeps the
  test file. Result: `FAILED (failures=2)`.
  - `test_darwin_prints_the_leaf_sandbox_header_alone` fails at `assertEqual(body, [], out)`.
    The body holds `MISSING bwrap (bubblewrap — the leaf sandbox's jail) sudo apt install
    bubblewrap …` and `MISSING socat (the leaf sandbox's network proxy) sudo apt install
    socat …`. That is the reported defect, reproduced.
  - The darwin subtest of the userns cell fails too, with two rows where `[]` is expected.
  - The linux and win32 guards are green on both legs, as they must be: they assert today's
    behaviour.

**Mutation probes.** Each one was a temporary edit to `doctor.py` on top of the full patch,
run through the same C4 runner, then removed. Afterwards `git diff | cmp - patch.diff`
matched.

| # | Mutation | Result |
|---|---|---|
| 1 | The `make` row looks up a missing name: the reviewer's T5 experiment, a host without `make` | None of the four new cells fails. 21 existing cells fail: each asserts `rc == 0` on a run that reaches the core section, and that host-dependence is unchanged from base. |
| 2 | On darwin, `r.row(MISSING, "macos seatbelt (sandbox-exec)", "mutant", required=True)` under the header: the iteration-1 C5 mutant | Red: `Lists differ: ['MISSING macos seatbelt (sandbox-exec)      mutant'] != []`. |
| 3 | On darwin, `r.row(OK, "macos seatbelt (sandbox-exec)")` under the header | Red: `Lists differ: ['OK      macos seatbelt (sandbox-exec)      '] != []`. |
| 4 | Under `== workspace ==`, `r.row(MISSING, "macos sandbox helper", "mutant", required=True)` when darwin and `not _have("bwrap")`. Only the verdict comparison can see it: the section is empty and neither tool is named. | Red: `Tuples differ: (1, [('== workspace ==', 'MISSING', 'macos sandbox helper')]) != (0, [])`. |
| 4 + 1 | Both at once: the comparison on a host without `make` | Red on the mutant alone: `(1, [(…'make'), ('== workspace ==', 'MISSING', 'macos sandbox helper')]) != (1, [(…'make')])`. Both exit codes are 1 and only the row list tells them apart, which is why the row list is compared and not `rc` alone. |

### (b) Production path? Yes

The cells call the real `doctor.run` with the real `_Report.row`. The spy records each call
and then calls the real method, so every row still prints and still sets `required_failed`.
The only fakes are:

- `_have` for the two sandbox tools (every other tool is looked up for real);
- `_nested_userns_probe`, so the host's bwrap never runs;
- the platform name, on the very `sys` name that `doctor.py:970` and `:983` read.

The control run in the darwin cell is the same production `run` with the same fakes, with
`present=True`.

### (c) Does the fixture include the fault? Yes

- The instance really expects the sandbox: a claude plan-advisory leaf, so `_sandbox_expected`
  is true, and the header prints exactly once in every new cell.
- Both tools are absent and the platform is `darwin`, which is exactly the macOS condition that
  produced the two false REQUIRED MISSING rows (the red leg's output above).

## Suites and hooks

Every run used the project's own runners from the instance root, with `PDCA_BUNDLE` and
`PDCA_WORKTREE` set, each under an outer `timeout`.

- **C4** (`engine/scripts/run-verify.sh`): PASS, as above.
- **T2** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 72 pages rendered, `link audit
  OK`. Evidence line: `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.
- **Host-CI docs parity** (`engine/scripts/run-host-ci.sh`, run from the patched worktree as
  the row requires): `PDCA-EVIDENCE: host CI parity on the patched tree — docs lint clean, site
  render + link audit clean`.
- **C5** (`engine/scripts/run-prod-path.py`): `patch adds no new test file — nothing to assert`.
  The cells sit in an existing file that imports the production module
  (`template/tests/test_doctor.py:17`, `from pdca_harness import doctor`), and they drive
  `doctor.run` itself. See (b).
- **Python 3.12** (CI's `render-check.yml` pins it): both changed `.py` files compile under
  3.12.15. Every run above used the instance venv's 3.14.

### T3 (`engine/scripts/run-suite.sh`)

I ran it on the patched tree, then on the base in the same worktree. For the base I
reverse-applied `patch.diff`, ran the suite, re-applied, and checked `git diff | cmp -
patch.diff`. Both trees give the same verdict: `root suite FAILED (rc 1), driver suite FAILED
(rc 1)`.

| Tree | Root leg: outer run | Root leg: rendered run | Driver leg (`template/tests`) |
|---|---|---|---|
| patched | 52 tests, 1 failure | 3409 tests, 1 failure (skipped=10) | 3409 tests, 1 failure (skipped=2) |
| base | 52 tests, 1 failure | 3405 tests, 1 failure (skipped=10) | 3405 tests, 1 failure (skipped=2) |

- The outer root-leg failure is `test_render_then_slice`
  (`tests/test_render_and_run.py:87`). It runs the template suite inside a rendered instance,
  so it fails on the same single test as that rendered run.
- The four extra tests on the patched tree are this patch's new cells. All of them pass.
- Every suite that imports `pdca_harness.doctor` passes in both legs, on both trees:
  `test_doctor`, `test_leaf_sandbox_install` (its `DoctorNestedUserns` cells drive `doctor.run`
  with `platform="darwin"`, `template/tests/test_leaf_sandbox_install.py:1184-1188`),
  `test_dependency_guard`, `test_external_dependency_section6`, `test_plan_advisory`,
  `test_sizing` and `test_split`.
- **The one failure, on both trees and in both legs:**
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  `(family='claude', interactive=True)`. It fails with `['PATH'] != []` at
  `template/tests/test_leaf_workspace_admission.py:1462`.
  - It is the same failure as both frozen T3 legs of v1 and v2.
  - That suite does not import `doctor`, and this patch does not touch it.
- **The cause is this host.** It has `make sandbox-install`'s trusted copy at
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` (root:root, 0755).
  - So `leaves.sandbox_path` puts `leaves.SANDBOX_BIN_DIR`
    (`template/src/pdca_harness/leaves.py:606`, `:663`) first on a claude leaf's `PATH`.
  - The test compares the `PATH` the publisher's `git --version` check was asked with against
    the leaf's `PATH`. On such a host the two differ.
  - Checked read-only here: `leaves.sandbox_path(PATH) == PATH` is `False`, and the first
    entry is `/usr/local/lib/pdca-harness/sandbox-bin`.
  - The codex and generic subtests get no sandbox path, and they pass.
- **Outside #1053's scope.** The brief puts `leaves.py` out of scope, and #1052 edits it in
  parallel. Under the rubric this gets an issue reference, not an in-PR fix.
  - I searched the tracker (`gh issue list --state all` for the test name, "sandbox-bin",
    "SANDBOX_BIN_DIR", "publisher PATH" and similar) and found no issue for it.
  - I did not file one: opening a public tracker item is the human's call. A ready-to-file
    draft:
    - **Title:** `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on a
      host with `make sandbox-install`'s trusted bwrap.
    - **Body:** On a host where `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is installed
      and trusted, `leaves.sandbox_path` prepends `SANDBOX_BIN_DIR` to a claude leaf's
      `PATH` (`leaves.py:606`, `:663`). The publisher's `git --version` check is asked
      without it, so the claude subtest fails with `['PATH'] != []`
      (`test_leaf_workspace_admission.py:1462`). It fails identically on main @ `0304352`.
      Either the check should ask with the leaf's `sandbox_path`ed `PATH` (production), or
      the test should pin `SANDBOX_BIN_DIR` to a path with no trusted copy (isolation).
- The v1/v2 reviewers' local failure, the untrusted-bwrap trust check at
  `template/tests/test_leaf_sandbox_install.py:1299`, did not occur here, because this host's
  copy is trusted. It is the same class of problem: the test depends on what the host
  installed.

### Target pre-commit

- I staged the four files, so both gitleaks hooks scanned the new content, then unstaged them.
  The index is clean and `git diff | cmp - patch.diff` matches.
  - `forbid machine-local files`: Skipped (no matching path).
  - `Detect hardcoded secrets`: Passed.
  - `Detect hardcoded secrets (staged blobs, git attributes ignored)`: Passed.
- The target configures no formatter, and its CI (`.github/workflows/`) runs no Python linter.
- `git diff --check` is clean, and every added line is ≤ 99 columns.

### Housekeeping

- The run logs are untracked files in the lane worktree: `.c4-verify.log`, `.probe-*.log`,
  `.t2-docs.log`, `.c5-prod-path.log`, `.host-ci-docs.log`, `.t3-patched.log`,
  `.t3-base.log`. They are inside the harness-owned root and not in `patch.diff`.
- I wrote nothing outside the worktree and the bundle. The bundle's `test_doctor.py` is
  byte-identical to the worktree's (`cmp`).

## Ruled out

- **`_quiet_host()` around the darwin run, keeping `rc == 0`.** This is the in-tree idiom
  "every row these tests are NOT about reads OK" (`test_doctor.py:383-397`). Sketch:
  `with self._quiet_host(), self._deps(False, platform="darwin"), …` plus
  `"[doctor]\nmin_free_gb = 0\n"` in the config. That is about 3 lines, the same as the
  comparison, but the guarantee is weaker:
  - `python >= 3.11` (`doctor.py:861-863`) and `python venv (ensurepip)` (`:864-869`) still
    answer for the host, and both are REQUIRED. The row's own comment says "clean Ubuntu lacks
    it". Re-running the reviewer's experiment with `ensurepip` instead of `make` would go red
    again: the same finding with another tool.
  - It also only works if `_deps` is entered after `_quiet_host`, since `_deps` captures
    `doctor._have` on entry. That is an ordering trap for the next cell.
- **Dropping the verdict check and keeping only the section checks.** `reported == []` already
  proves the section itself fails nothing. But probe 4, a REQUIRED row under another header
  when the tools are absent, passes everything else in the cell. Keeping the comparison costs
  one extra `doctor.run` and 3 lines.
- **Comparing `rc` alone with the installed run.** Probe 4+1 shows the gap: on a host without
  `make`, both runs exit 1, and only the list of failing rows differs. So the cell compares
  `(rc, required failures)`.
- **Using a control run with `_sandbox_expected` patched False.** It patches production in the
  control and removes the header the cell must see. The installed-tools control varies only the
  input the defect is about, the presence of `bwrap` and `socat`.
- **Comparing the whole output of the two runs.** It would be flaky: `gh auth status`, the
  free-disk row and the footprint counts can change between two runs. Only REQUIRED rows feed
  the verdict, so only they are compared.
- **Making the 21 existing `rc == 0` cells host-independent too** (probe 1). That is
  pre-existing behaviour outside this brief, and the brief scopes test edits to the `_deps`
  helper and the new cells. See "For sign-off".
- **Removing the now-redundant platform patches at `:528` / `:543`** (v2 advisory, P3). The
  brief cites them as the existing pattern, they still work over the proxy, and dropping them
  adds two hunks to a diff the brief scopes narrowly.
- **A Linux-only gate:** rejected by the brief. It would drop the REQUIRED rows on native
  Windows, where every claude leaf refuses to start.
- **Gating the `== leaf sandbox ==` header on darwin, or a macOS row in place of the dropped
  ones:** out of scope by the brief. The darwin cell now actively forbids the second (probes 2
  and 3, and probe 4 under another header).

## For sign-off

- The brief narrows the #1030 ruling's "gated on Linux" to "skipped on macOS", for the win32
  reason. The human confirms that.
- **T3:** the advisory suite stays red on this host for a pre-existing, host-caused reason
  unrelated to this patch, identical on base. Two ways to clear it:
  - refresh on a host without a trusted `SANDBOX_BIN_DIR` copy;
  - file the follow-up drafted above.
  This patch cannot clear it without leaving its scope.
- **Possible follow-up (P3).** On a host without `make`, 21 existing `test_doctor.py` cells
  already fail (probe 1), because they assert `rc == 0` on a run whose core rows answer for the
  host. That was true before this patch. The four new cells are immune to it.
