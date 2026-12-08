# build-notes — issue_1053 (doctor-sandbox-deps-linux-gate), iteration 4

- **Target:** eduralph/pdca-harness @ main.
- **Lane worktree:** HEAD is `23aab39`, the stack-base tip and a descendant of the brief's
  `0304352`. `git diff --stat 0304352 HEAD` over the four touched files is empty, so the
  brief's base line numbers hold.
- **Line references:** to the patched worktree unless marked "base".
- **Prior iterations:** I read `iteration-v3/` (patch, build-notes, both reviews, gate logs) and
  `deferred-findings.json` because the carry-forward points there. I read nothing else from
  prior cycles.

## The carry-forward, and what is different this time

### What round 3 asked

The only finding sent back for a rebuild was **T3 Runtime**: "Decide whether to refresh the
broad runtime evidence on a clean, release-tagged Linux checkout." The failing gate is T3
(advisory). Every other row in the v3 review passed: C1–C5, T1 and T2. The advisory code
review found no bug. T5 and Validation are human-judgment rows, held in
`deferred-findings.json`.

### What I can and cannot change

- **The patch.** The production hunk, both doc edits and the test hunks are re-derived and
  re-verified below. They match v3 except for a cleaner re-wrap of the docs 08 bullet:
  `REQUIRED,` no longer sits alone on a line.
  - I did not change the code for the sake of change. Every review row on it passed.
  - The red→green and the mutation probes were re-run from scratch here.
- **T3.** It is red for a reason the brief puts out of scope, and it is red identically on the
  unpatched base. This patch cannot turn it green. What is new this round:
  1. **Why there is no "clean" run on this host at all.** The gate's failure and the
     reviewer's local failure are two sides of one host property: whether the
     `make sandbox-install` copy of `bwrap` counts as trusted where the suite runs.
     - On the host, the gate's environment, it is trusted. One test fails: my two T3 runs
       below, and every frozen T3 leg of v1–v3.
     - In the reviewer's sandbox, root-owned files appear under another uid, so it is
       untrusted. The other test fails, as `iteration-v3/check-review.md` reports for its local
       runs.
     - Each failing test passes in the other environment, and no test fails in both. The
       second half rests on the reviewer's report for its sandbox; I cannot run there.
     - I checked that I cannot create a third environment: `unshare -r` is denied
       (`kernel.apparmor_restrict_unprivileged_userns = 1`), and the copy is root-owned. See
       "T3" below.
  2. **A concrete clean-host refresh, at no cost.** The target's own CI job,
     `render-check` (`.github/workflows/render-check.yml:20`, `ubuntu-latest`, Python 3.12,
     `fetch-depth: 0` for the release tags), runs both legs T3 is about:
     - `tests.test_render_and_run` (`:43-44`) runs the rendered instance's whole driver suite
       (`tests/test_render_and_run.py:78-87`);
     - `tests.test_update_compat` (`:46-47`).

     A GitHub runner has no sandbox-install copy, so the publisher test passes there and the
     real-copy test skips itself (`template/tests/test_leaf_sandbox_install.py:1293-1294`). The
     draft PR the driver opens on accept therefore *is* the "clean, release-tagged Linux"
     refresh the reviewer asked for. See "For sign-off".
  3. **Why I did not use the external-dependency marker.** This instance sets
     `dependency_halt = true` (instance `pdca.toml`, `[driver]`). A confirmed builder
     declaration sends the bundle down the close fast path: N/A gates, and no reviewer. That
     would throw away a C4 PASS on a patch that *is* verifiable. The T3 red is a host-isolation
     gap in an unrelated suite, not a dependency this build lacks. So it is raised here and
     under "For sign-off", not with the marker.

## Change

### `template/src/pdca_harness/doctor.py:966-971` (base `:966`)

- The `_SANDBOX_DEPS` loop (`:187`) under `== leaf sandbox ==` (`:958`) now iterates
  `deps = {} if sys.platform == "darwin" else _SANDBOX_DEPS` (`:970-971`). The comment at
  `:966-969` says why, including why native Windows keeps the rows.
- **macOS:** no bwrap or socat row. The header still prints whenever `_sandbox_expected`
  (`:361`) holds (`:956-958`, unchanged).
- **Every other `sys.platform` value**, `win32` and unknown values included, keeps both
  REQUIRED rows and the apt hint, byte for byte. The match is exact, so the default is to fail
  closed (the rubric's "a gate … fails closed"). `"darwin"` is CPython's exact
  `sys.platform` on macOS.
- **The shape mirrors the existing gate at `:983`** (base `:978`):
  `sys.platform.startswith("linux") and _have("bwrap")`. That gate is untouched, so the
  nested-userns row is still Linux-only, with a `bwrap` present.
- **Why not an `if sys.platform != "darwin":` block:** it re-indents the 5-line `r.row(...)`
  call. That pushes the hint line (`:974`) to 101 columns, so it would need a re-wrap too.
  That costs 5 changed lines plus a re-wrap, against 2 changed lines here.

### Docs

- **`docs/05-check.md:976`** adds one sentence: "It skips both on macOS, whose sandbox needs
  neither, and prints the header alone." The sentence "It prints `== leaf sandbox ==`"
  (`:972`) stays true.
- **`docs/08-command-reference.md:405-409`** adds "(not on macOS, whose sandbox needs
  neither)" and re-wraps the bullet.
- **No `template/` copy of either doc exists** (grep over the repo), so the template-sync rule
  is not triggered.

### Not touched

- **`template/pdca.toml.jinja:855-858`:** "with its dependencies (bubblewrap, socat) missing
  it DISABLES itself … doctor checks those dependencies". This describes the Linux sandbox
  those tools serve and makes no platform claim about the rows. Editing a rendered config
  comment also widens the `copier update` merge surface (`tests/test_update_compat.py`).
- **The module docstring (`doctor.py:11-15`):** "its dependencies are checked". macOS's
  sandbox has none of these two, so that stays true.

## Test (`template/tests/test_doctor.py`)

### Helpers

- **`_PlatformSys` (`:38-46`):** the real `sys`, except for `platform`. Every other attribute
  is forwarded live, `version_info` (`doctor.py:861`) included.
- **Why only doctor's own `sys` is swapped.** Faking the *real* `sys.platform` as `"win32"`
  crashes `shutil.which` on a POSIX host, and the real `_have` still calls it for every
  non-sandbox tool. Checked on 3.14.4 and 3.12.15: `AttributeError: 'NoneType' object has no
  attribute 'NeedCurrentDirectoryForExePath'`.
- **`_deps(present, platform="linux")` (`:314-335`; base `:302-313`):** the brief's
  helper change. It pins the platform doctor reads.
  - It is a `contextlib.contextmanager` now. Every caller uses it as `with self._deps(…)` or
    `stack.enter_context(self._deps(True))`. None uses `.start()` or a decorator; I grepped
    every `.py` file in the repo.
  - `_ready` (`:373-380`) calls it, so every existing bwrap/socat cell asserts the Linux
    behaviour on any host.
  - The two cells that also patch `doctor.sys.platform` (`:528`, `:543`; base `:506`, `:521`)
    still work. In `with A, B:`, `B` is evaluated after `A` is entered, so they patch the
    proxy's attribute.
- **Class docstring (`:285-286`):** one added sentence. The new cells find the section by its
  whole header line, which is not the "bare words" substring match the class rule forbids.

### New cells (`:868-981`)

All of them run on a claude plan-advisory instance (`_sandbox_expected` true), the brief's
fixture.

- **`_plan_reviewer_run` (`:883-908`):** runs the real `doctor.run`. It spies on
  `_Report.row` to record `(header, status, check, hint, required)` for every row, then calls
  the real method. `required` is never printed, so only the call shows it.
- **`test_darwin_prints_the_leaf_sandbox_header_alone` (`:929-946`)**, the red cell. It
  asserts that:
  - the header is printed exactly once (`_leaf_sandbox`, `:910-920`);
  - nothing is printed under it, and no row of any name or status is reported under it;
  - no `bwrap (` and no `socat (` appear anywhere in the output;
  - the userns probe did not run;
  - **no REQUIRED failure comes from the tools' absence, under any header.**
    `(rc, _required_failures(rows))` must equal the same run with both tools present
    (`:940-946`, `:922-927`). This keeps the cell independent of host tooling it is not
    about (round 2's T5 finding) and still catches a substitute row elsewhere (probe m2).
- **`test_linux_keeps_both_rows_required_missing` and
  `test_native_windows_keeps_both_rows_required_missing` (`:963-969`)**, the guards, through
  `_assert_both_rows_required_missing` (`:948-961`). Under the header they require exactly
  two rows, bwrap then socat, each MISSING and REQUIRED. They also require:
  - the hints `sudo apt install bubblewrap — …` / `sudo apt install socat — …`;
  - two body lines;
  - no probe;
  - `rc == 1`. This is host-independent, because the two rows alone set `required_failed`
    (`doctor.py:63-68`, `:1042-1044`).
- **`test_the_userns_row_stays_linux_only_with_a_bwrap_present` (`:971-981`):** both tools
  present. The section's rows are exactly:
  - linux: `[bwrap, socat, nested user namespaces (bwrap)]`;
  - darwin: `[]`;
  - win32: `[bwrap, socat]`.

  The faked probe runs on Linux only. With `bwrap` absent there is no userns row on any
  platform: the guards' exact row lists and the darwin cell cover that.

## Refute-your-own-test

### (a) Genuine red? Yes

The C4 runner, `engine/scripts/run-verify.sh`, was run from the instance root with
`PDCA_BUNDLE` and `PDCA_WORKTREE` set, under `timeout 600`. Log: worktree
`.c4-verify.log`. Result: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.

- **Green leg:** `Ran 78 tests … OK`.
- **Red leg:** the runner reverts the non-test hunks (doctor.py and both docs) and keeps the
  test file and the helper. Result: `FAILED (failures=2)`.
  - `test_darwin_prints_the_leaf_sandbox_header_alone` fails at `assertEqual(body, [], out)`.
    The body is `MISSING bwrap (bubblewrap — the leaf sandbox's jail) sudo apt install
    bubblewrap …` and `MISSING socat (…) sudo apt install socat …`, and doctor printed
    `REQUIRED checks failed`. This is the reported defect, reproduced.
  - The darwin subtest of the userns cell also fails: two rows where `[]` is expected.
  - The linux and win32 guards and all 74 existing cells pass on both legs, so the helper's
    `"linux"` pin keeps them green before and after, as the brief's Falsifiability requires.

**Mutation probes.** Each was a temporary edit to `doctor.py` on top of the full patch, run
through the same C4 runner, then restored. After all of them, `git diff | cmp - patch.diff`
matched. Logs: worktree `.probe-m*.log`.

| # | Mutant | Result |
|---|---|---|
| m1 | On darwin, `r.row(MISSING, "macos seatbelt (sandbox-exec)", "mutant", required=True)` under the header (round 1's C5 mutant) | Red: darwin cell `['MISSING macos seatbelt (sandbox-exec)      mutant'] != []`, plus the darwin userns subtest |
| m2 | Under `== workspace ==`: `r.row(MISSING, "macos sandbox helper", …, required=True)` when darwin and no `bwrap` (outside the section, and named after neither tool) | Red, only through the verdict comparison: `(1, [('== workspace ==', 'MISSING', 'macos sandbox helper')]) != (0, [])` |
| m3 | The `make` row looks up a missing name (round 2's T5 experiment) | None of the 4 new cells fails. 21 existing cells fail; each asserts `rc == 0` on a run that reaches the core rows. That host-dependence was there before this patch. |
| m4 | Linux-only gate: `deps = _SANDBOX_DEPS if sys.platform.startswith("linux") else {}` | Red: `test_native_windows_keeps_both_rows_required_missing` and the win32 userns subtest. This guards the brief's win32 decision. |
| m5 | Header gated: `if sys.platform != "darwin": print("== leaf sandbox ==")` | Red: the darwin cell (header count 0 ≠ 1) and the darwin userns subtest |

### (b) Production path? Yes

- The cells call the real `doctor.run` on a real `Config.load`, with the real
  `_sandbox_expected` and the real `_Report.row`. The spy records each call and then calls the
  real method, so every row still prints and still sets `required_failed`.
- The only fakes:
  - `_have` for the two sandbox tools; every other tool is looked up for real;
  - `_nested_userns_probe`, so the host's `bwrap` never runs;
  - the platform string on the very `sys` name that `doctor.py:970` and `:983` read.
- C5 (`engine/scripts/run-prod-path.py`): `patch adds no new test file — nothing to assert`.
  The module imports production at `template/tests/test_doctor.py:17`.

### (c) Does the fixture include the fault? Yes

- The instance really expects the sandbox: a claude plan-advisory leaf. The header prints
  exactly once in every new cell, which `_leaf_sandbox` asserts.
- Both tools are absent and the platform is `darwin`. That is exactly the condition that
  produced the two false REQUIRED MISSING rows, as the red leg shows.

### The criterion's host-independence item, checked on a simulated macOS host (new this round)

The brief requires existing cells to "assert the Linux behaviour on any host, macOS included".
I cannot run on a Mac. Instead I ran the module with the *process-wide* `sys.platform` set to
`"darwin"` before import, under `timeout 300`:

- **Pin in place:** every `SandboxDeps` cell passes, the new ones included.
  - One unrelated cell fails: `Doctor.test_all_stub_leaves_is_ok_and_exit_zero`, which has no
    sandbox section.
  - The cause is the simulation. A Linux interpreter faking darwin cannot `import ensurepip`
    (`No module named '_sysconfigdata__darwin_x86_64-linux-gnu'`), so the REQUIRED
    `python venv (ensurepip)` row fails. A real Mac's Python has its own sysconfig data.
- **Control, pin removed** (`_PlatformSys` made to report the host's platform): 14 failures.
  They are the same unrelated cell plus every existing bwrap/socat cell that goes through
  `_deps` alone (`:399`, `:410`, `:423`, `:474`, `:511`, `:629`, `:638`, `:722`, `:755`), the
  two guards, and the linux and win32 userns subtests. The two cells that pin `"linux"`
  themselves (`:528`, `:543`) pass either way.
  - The control proves the pin is what keeps those cells host-independent.
  - Neither run is a native macOS run. See "For sign-off".

## Suites and hooks

Every run used the project's own runners from the instance root, with `PDCA_BUNDLE` and
`PDCA_WORKTREE` set, each under an outer `timeout`. The logs are untracked files in the lane
worktree, not in the patch.

- **C4:** PASS, as above.
- **T2** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 72 pages rendered,
  `link audit OK`.
- **Host-CI docs parity** (`engine/scripts/run-host-ci.sh`, run from the patched worktree):
  `PDCA-EVIDENCE: host CI parity on the patched tree — docs lint clean, site render + link
  audit clean`.
- **C5:** no-op, as above.
- **Python 3.12** (`render-check.yml:32` pins it): both changed `.py` files compile under
  3.12.15.

### T3 (`engine/scripts/run-suite.sh`), patched vs base, fresh this round

For the base I reverse-applied `patch.diff`, ran the suite and re-applied the patch. Then
`git diff | cmp - patch.diff` matched. Both trees give
`root suite FAILED (rc 1), driver suite FAILED (rc 1)`.

| Tree | Root leg, outer | Root leg, rendered run | Driver leg (`template/tests`) |
|---|---|---|---|
| patched | 52 tests, 1 failure | 3409 tests, 1 failure (skipped=10) | 3409 tests, 1 failure (skipped=2) |
| base | 52 tests, 1 failure | 3405 tests, 1 failure (skipped=10) | 3405 tests, 1 failure (skipped=2) |

- **The four extra tests** on the patched tree are this patch's cells. All of them pass.
- **All five `test_update_compat` cases pass** on both trees: the lane worktree has the release
  tags.
- **The outer root-leg failure, `test_render_then_slice`** (`tests/test_render_and_run.py:87`),
  runs the rendered instance's driver suite. It fails on that run's single failure.
- **Every suite that imports or mocks `pdca_harness.doctor` passes in both legs, on both
  trees.** That includes `test_leaf_sandbox_install`, whose `test_non_linux_has_no_row`
  drives `doctor.run` on `"darwin"` (`template/tests/test_leaf_sandbox_install.py:1184-1188`).
  The rubric's "every suite that imports or mocks the changed code" holds.
- **The one failure, on both trees and in both legs:**
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  `(family='claude', interactive=True)`, `['PATH'] != []` at
  `template/tests/test_leaf_workspace_admission.py:1462`. It is the same failure as every
  frozen T3 leg of v1–v3. The suite does not import `doctor`, and this patch does not touch
  it.

**The cause is this host, read-only checks:**

- `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is root:root 0755, alone in a root-owned
  directory.
- `leaves.sandbox_bin_dir()` returns that directory (`template/src/pdca_harness/leaves.py:635-660`).
- So `leaves.sandbox_path(PATH) != PATH`, and its first entry is
  `/usr/local/lib/pdca-harness/sandbox-bin` (`:663-679`). A claude leaf's `PATH` gets it. The
  publisher's `git --version` check is asked without it, so the comparison at `:1462` differs
  on `PATH`.
- The codex and generic subtests get no sandbox path, and they pass.
- **The isolation gap:** `test_leaf_workspace_admission.py` never pins `leaves.SANDBOX_BIN_DIR`.
  `test_leaf_sandbox_install.py:1112-1114` does: "By default no installed copy", pointing it at
  a temp path with none.

**Why the reviewer saw a different failure.** In the reviewer's sandbox the copy's uid is not
0, so `sandbox_bin_dir()` is None. Then:

- the publisher test passes;
- the optional `test_real_installed_copy_nests` (`test_leaf_sandbox_install.py:1293-1299`,
  run only when the copy exists) fails at `:1299`, "exists but the leaf rule does not trust
  it".

On the host that real-copy cell runs and passes. A third environment, without the copy, would
pass the first test and skip the second. I cannot make one:

- `timeout 10 unshare -r …` gives `write failed /proc/self/uid_map: Operation not permitted`
  (`apparmor_restrict_unprivileged_userns = 1`);
- the copy is root's, and removing it is not mine to do.

**Out of #1053's scope.** The brief puts `leaves.py` out of scope, and #1052 edits it in
parallel. The rubric routes an out-of-scope finding to an issue reference, not an in-PR fix.

- `gh issue list --state all` found no existing issue. I searched for the test name,
  `SANDBOX_BIN_DIR in:body`, "sandbox-bin publisher PATH" and "host-dependent test
  sandbox-install".
- I did not file one. A public tracker item is the human's call. A ready-to-file draft:
  - **Title:** `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails on a
    host with `make sandbox-install`'s trusted bwrap.
  - **Body:** On a host where `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is installed and
    trusted, `leaves.sandbox_path` puts `SANDBOX_BIN_DIR` first on a claude leaf's `PATH`
    (`template/src/pdca_harness/leaves.py:663-679`). The publisher's `git --version` check is
    asked without it, so the claude subtest fails with `['PATH'] != []`
    (`template/tests/test_leaf_workspace_admission.py:1462`). It fails identically on main @
    `0304352`. Decide which is right:
    - production: ask the check with the leaf's `sandbox_path`ed `PATH`;
    - isolation: the test pins `leaves.SANDBOX_BIN_DIR` to a path with no copy, as
      `test_leaf_sandbox_install.py:1114` does.

    Related, same host property: `test_real_installed_copy_nests` (`:1293-1299`) fails
    wherever the copy exists but reads as non-root-owned, for example inside a reviewer
    sandbox.

### Target pre-commit

- I staged the four files and ran the installed hook,
  `$(git rev-parse --git-common-dir)/hooks/pre-commit` (secret-guard v11). Then I unstaged
  them. The index is clean, and `git diff | cmp - patch.diff` matches.
  - `forbid machine-local files`: Skipped (no matching path).
  - `Detect hardcoded secrets`: Passed.
  - `Detect hardcoded secrets (staged blobs, git attributes ignored)`: Passed.
- The target configures no formatter, and CI runs no Python linter.
- `git diff --check` is clean, and every added line is ≤ 99 columns.

### Housekeeping

- Untracked working files in the lane worktree:
  - `.c4-verify.log`, `.probe-m*.log`, `.t2-docs.log`, `.host-ci-docs.log`,
    `.c5-prod-path.log`, `.t3-patched.log`, `.t3-base.log`;
  - `.doctor.py.patched`, the patched copy each probe was restored from.
- None of them is in `patch.diff`. I wrote nothing outside the worktree and the bundle.
- The bundle's `test_doctor.py` is byte-identical to the worktree's (`cmp`).

## Ruled out

- **Fixing the publisher test in this PR.** It is outside the brief's scope (`leaves.py`, and
  a suite unrelated to doctor), and #1052 edits `leaves.py` in parallel. The rubric routes it
  to an issue. It would also only move the red: the reviewer's sandbox would still fail
  `test_real_installed_copy_nests`.
- **The external-dependency marker for T3.** `dependency_halt = true` would close-fast-path
  the bundle with N/A gates, discarding C4 for a verifiable patch. See above.
- **`_quiet_host()` around the darwin run, keeping `rc == 0`.** Sketch:
  `with self._quiet_host(), self._deps(False, platform="darwin"), …` plus
  `"[doctor]\nmin_free_gb = 0\n"`. That is about 3 lines, like the comparison, but weaker:
  - `python >= 3.11` (`doctor.py:861-863`) and `python venv (ensurepip)` (`:864-869`) still
    answer for the host, and both are REQUIRED. The simulated-macOS run above hit exactly that
    row.
  - It only works if `_deps` is entered after `_quiet_host`, because `_deps` captures
    `doctor._have` on entry. That is an ordering trap.
- **Comparing `rc` alone with the installed run.** On a host without `make` both runs exit 1,
  and only the failing-row list tells m2 apart (v3's probe 4+1). So the cell compares
  `(rc, required failures)`.
- **Comparing the whole output of the two runs.** The disk-free hint and `gh auth status` can
  change between runs. Only REQUIRED rows feed the verdict, and in this config they are
  deterministic: python, ensurepip, make, git, bundle root and posture (`doctor.py:857-954`).
- **Making the 21 existing `rc == 0` cells host-independent too (m3).** That is pre-existing
  behaviour, and the brief scopes test edits to `_deps` and the new cells.
- **Removing the now-redundant platform patches at `:528` / `:543`** (v3 advisory, P3). The
  brief cites `:506` as the existing pattern, both still work over the proxy, and dropping
  them adds two hunks outside the brief's scope.
- **A Linux-only gate:** rejected by the brief. Probe m4 shows the win32 guard catches it.
- **Gating the header, or a macOS row in place of the dropped ones:** out of scope. Probes m1,
  m2 and m5 show the darwin cell forbids both.

## For sign-off

- **The brief's narrowing.** #1030's ruling said "gated on Linux". The brief narrows it to
  "skipped on macOS", for the win32 reason: on native Windows doctor still fails while every
  claude leaf would refuse to start. The human confirms that (T5 / C1 in
  `deferred-findings.json`).
- **T3, the round-3 finding.** The suite is red on this host for a reason unrelated to this
  patch, identical on base (table above), and no environment on this host can make it green.
  Two ways to settle it, not exclusive:
  - Accept the advisory red here. Treat the draft PR's `render-check` job on
    `ubuntu-latest` as the clean, release-tagged Linux refresh: a runner has no sandbox-install
    copy, so both host-dependent tests resolve. A green `render-check` on the PR is that
    evidence. A red one there is a real signal.
  - File the follow-up drafted above, which gives the finding its rubric issue reference.
- **`auto-iterate.json`** records 3 rounds against `max_auto_iters = 3` (instance
  `pdca.toml`). This Check should hand over rather than rebuild again for the same host-caused
  T3.
- **Native macOS (Validation).** Only the platform value was simulated here. On a Mac:
  1. Render an instance from the patched tree.
  2. Configure a command-mode claude plan reviewer.
  3. Make sure neither `bwrap` nor `socat` is on `PATH`.
  4. Run `pdca doctor`. `== leaf sandbox ==` must be followed directly by `== workspace ==`,
     with no row between them, and no REQUIRED failure may name either tool.
  5. Run `cd template && PYTHONPATH=src python -m unittest tests.test_doctor`, which should
     pass in full.
- **Possible follow-up (P3).** On a host without `make`, 21 existing `test_doctor.py` cells
  fail (m3), because they assert `rc == 0` on runs whose core rows answer for the host. That
  was true before this patch, and the four new cells are immune to it.
