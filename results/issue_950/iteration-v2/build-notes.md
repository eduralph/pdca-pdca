# Build notes — issue 950 / leaf-sandbox-installer-for-userns-restricted-hosts (iteration 2)

Target: eduralph/pdca-harness @ main (worktree base `6e3dc01`). Line numbers are on the
patched tree unless marked "base". The brief's cited lines have drifted on main: `run_env`
is at base `leaves.py:672` (brief: `:644`), the sandbox rows at base `doctor.py:751-764`
(brief: `:487-497`), and the docs 05 sandbox section at base `docs/05-check.md:849-983`
(brief: `:610`, `:708`).

This iteration keeps iteration 1's shape: an installer script, a PATH rule in
`leaves._invoke`, a doctor row, and two Makefile targets. It reworks the parts the
carry-forward rejected. It does not repeat the rejected approaches: rollback by uninstall,
a trust rule that ignores what else the directory holds and whether the copy is
executable, a doctor that runs the copy directly, an uninstall that ignores the unload
result, and an apt hook that passes the refresh's failure on to apt.

## The carry-forward findings, and what changed for each

### C5: the prepended directory must be safe for lookup, and doctor must probe what the leaf resolves

The reviewer saw two problems. An extra executable in `sandbox-bin/` survived install and
landed first on the leaf's PATH. A non-executable (0644) copy made doctor and the leaf
disagree: the leaf's PATH lookup skipped the copy and found `/usr/bin/bwrap`, while doctor
ran the copy and got EACCES.

- **Launch rule** (`template/src/pdca_harness/leaves.py:620-639`, `sandbox_bin_dir`). The
  directory and its `bwrap` must still be owned by uid 0 and not group/other-writable
  (`_root_owned_unwritable`, `:609-617`, unchanged). Two conditions are new. The
  directory must hold `bwrap` and nothing else (`os.listdir(d) == ["bwrap"]`, `:636`), and
  this process must be able to execute that `bwrap` (`os.access(bwrap, os.X_OK)`,
  `:639`). The fail-closed rule covers anything unprovable: an `OSError` returns None.
- **One PATH computation for both sides** (`leaves.py:642-656`, `sandbox_path`). It takes
  a PATH value and returns that value as a claude leaf gets it. `_with_sandbox_bin`
  (`leaves.py:659-673`) applies it to the spawn env, and `_invoke` calls that at
  `leaves.py:750`. Doctor applies the same function to its own env and resolves the probe's
  `bwrap` with `shutil.which("bwrap", path=…)` (`template/src/pdca_harness/doctor.py:193-194`).
  That is the same lookup an exec over that PATH does. Doctor no longer builds the copy's
  path by hand, which is the iteration-1 code at its `doctor.py:187`. So even if the trust
  rule were wrong about executability, doctor would probe what the leaf runs.
- **Installer, validated before the first write** (`template/scripts/install-leaf-sandbox.sh:150-170`,
  `check_paths`, called at `:272`). An existing `LIB_DIR`/`sandbox-bin/` must be a real
  directory, not a symlink. It must be owned by the effective uid (root, after
  `need_root`) and not group/other-writable (`owned_safe`, `:143-145`). `sandbox-bin/`
  must hold nothing but `bwrap`. Every managed file that exists must be a regular file.
  Any failure refuses the install with nothing written. Without this, `install -d` would
  take over someone else's directory along with its contents, which is the reviewer's
  fixture. After writing, the install checks the single-binary invariant and the
  byte-identity again (`:326-327`) before it runs the nested check. It also normalizes
  the copy's owner and mode (`:311-312`), so an identical but non-executable earlier copy
  is fixed rather than kept.

### T5: a failed re-run must preserve the existing state, and a failed unload must be reported

- **Rollback restores a snapshot; it no longer uninstalls.** Before the first write, the
  install copies every managed file that exists into a `mktemp -d` directory (`:299-305`).
  It also records whether `LIB_DIR` and `sandbox-bin/` existed and whether the profile was
  loaded (from the kernel's `/sys/kernel/security/apparmor/profiles` list). On any failure
  after that, `on_exit` (`:279-295`) runs `restore` (`:213-240`):
  - files the run added are removed, and files it replaced are copied back. The copy goes
    back by rename, staged outside `sandbox-bin/`, so a leaf running it at that moment
    cannot hit ETXTBSY, and the directory never shows a second entry;
  - the kernel goes back to its earlier state. If the profile was loaded before, the
    restored file is reloaded. If this run loaded it, it is unloaded;
  - directories this run created are removed.

  If anything cannot be restored, the script says what failed, keeps the snapshot, and
  prints its path. For a host with no earlier install, "as it was" means everything is
  removed, so the brief's Case "check still fails after install → everything removed"
  still holds.
- **Uninstall unloads first and checks the result** (`:180-193`, `:195-209`).
  `unload_profile` judges success by the kernel's loaded list, not by the exit status of
  `apparmor_parser -R`. If the profile is still loaded, or is loaded with no
  `apparmor_parser` on the host, the uninstall exits non-zero with nothing removed, so a
  re-run can retry. A file that cannot be removed also exits non-zero and is named. A
  directory left behind because it holds files this script did not install gets a
  warning, and the run still exits 0. Everything the script installed is gone, and the
  leaf rule no longer trusts the directory because it has no `bwrap`.

### Advisory: the apt hook must never fail apt

- The hook is now `test ! -x R || R || true` (`:98`).
- The refresh script (`:61-90`) runs under `set -u`, not `set -e`. When it cannot refresh
  the copy, it **removes** it rather than leave it stale. The copy is the one binary with
  the userns grant, and keeping an old one after a bubblewrap security fix would be the
  wrong default. It then says so on stderr and exits 1. With the copy gone, leaves fall
  back to `/usr/bin/bwrap` and fail closed, and doctor goes MISSING, which is the
  reviewer's suggested outcome. If bubblewrap is removed, the copy is removed and the
  script exits 0.
- I chose to keep the refresh's exit status honest and swallow it in the hook, instead of
  making the script always exit 0. The installer runs the same script at `:310` and needs
  its status to roll back. Both options cost the same number of lines; the difference is
  only which caller sees the failure.

### Iteration-1 advisory P3s also addressed

- `out.get("PATH", os.environ.get("PATH", ""))` put back a PATH that `drop_env` had
  removed. `_with_sandbox_bin` now returns `run_env` unchanged when the env has no PATH
  (`leaves.py:668-670`). Cell: `test_a_dropped_path_is_not_put_back`
  (`template/tests/test_leaf_sandbox_install.py:729`).
- The optional real cell now asserts that the leaf rule trusts the copy before probing.
  That way a failure points at ownership or mode rather than giving a misleading hint
  (`test_leaf_sandbox_install.py:881`). The attribute is restored through
  `_setattr_for_test`.
- Not done, with the reason: an ancestor-chain ownership check, from iteration 1's
  advisory P3 #3. The reviewer marked it "This PR needs no change; noting for #919". It
  is also outside the brief's (c) contract: "iff that directory and its `bwrap` are owned
  by uid 0", with ownership faked "by patching `os.stat` for those two paths". A walk up
  the ancestors would find the temp dir's user-owned parents and could not be faked
  within that contract. The installer does refuse a symlinked `sandbox-bin/` or copy, and
  an existing directory it does not own.

## Rejected alternatives (and why)

- **Clean extra entries out of `sandbox-bin/` instead of refusing.** Deleting files whose
  origin is unknown, in a root-owned directory, is worse than naming them and asking the
  human. Refusing costs one `find` plus a `die` (`:160-164`).
- **Remove files even when the profile will not unload.** Rejected under the rubric's
  "validate … before the first write". The step most likely to fail runs first, and if it
  fails nothing has changed.
- **Make the script's paths overridable by environment variables, for tests.** A root-run
  security script should not take its targets from the environment. Instead, the test
  rewrites the five host-path assignment lines (`install-leaf-sandbox.sh:29-33`) in a copy
  of the real script, and asserts that each line exists exactly once
  (`test_leaf_sandbox_install.py:273-276`). That is the shell version of the brief's
  `setattr` on `SANDBOX_BIN_DIR`, and the same move `tests/test_bootstrap.py:41-53` makes
  when it copies `bootstrap-tools.sh` into a temp dir.
- **Text-only assertions for rollback and uninstall** (iteration 1). The reviewer showed
  that both bugs passed those assertions. The brief's text assertions stay
  (`test_leaf_sandbox_install.py:181-191`), and behavioural cells now carry the claims.

## The tests (`template/tests/test_leaf_sandbox_install.py`, 43 cells)

- **(a) `InstallerPrint`** (`:102-159`): this runs the unmodified script with `--print`
  and checks exit 0. It checks that nothing appears at the host paths and that no temp
  file was written. It checks the copy path, and that the profile has the exact header
  and only `userns,`. It checks that the refresh script sits outside `sandbox-bin/`,
  which holds only `bwrap`. It checks that the hook's only command is
  `test ! -x R || R || true`.
- **(b) `InstallerRefusals`** (`:163-191`): this runs the unmodified script as the
  non-root test user, plain and with `--uninstall`. Each run must exit non-zero, print a
  line naming `sudo`, and create nothing (`skipIf(euid == 0)`). The text cells are the
  ones the brief asks for: the nested check under `sudo -u "$SUDO_USER" --`, the EXIT trap
  armed before the first `install -d`, and `--uninstall)`.
- **(b) `InstallerBehaviour`** (`:243-542`, Linux): the real script with its five host
  paths moved into a temp tree, run as the test user. Stubs replace only what needs root
  or a kernel:
  - `id -u` returns 0;
  - `sudo -u U --` logs U and execs the command;
  - `install` drops `-o/-g`, and `chown` does nothing;
  - `apparmor_parser` loads and unloads entries in a fake loaded-profile list;
  - `unshare` only needs to exist.

  The ownership checks (`[ -O ]`, `find -perm /022`) are real. The fake `bwrap` decides by
  `$0`: the installed byte copy nests only while the fake kernel lists the profile.
  `_tree()` captures every path under the temp root with its mode and bytes, including the
  fake kernel list, and the cells compare it before and after. Every run also asserts that
  `$TMPDIR` is empty afterwards (no leaked snapshot or temp file). The cells cover:
  - install on a restricted host;
  - "not needed";
  - a failed check (nothing left, stderr shows `uid_map`, the profile loaded then
    unloaded);
  - idempotent re-run (tree and mtimes unchanged);
  - **a failed first write over a working install** (the reviewer's T5 repro);
  - **a failed re-install over an older install** (the earlier profile and stale copy
    restored, and the earlier profile reloaded);
  - a profile that will not load;
  - **`sandbox-bin/` holding another command** (the reviewer's C5 repro);
  - writable or symlinked directories, and a symlinked copy;
  - no `$SUDO_USER` or `$SUDO_USER=root`, each refused in one line;
  - no bubblewrap;
  - no `apparmor_parser`;
  - uninstall back to the pristine tree;
  - **an uninstall whose unload fails with rc 43** (the reviewer's repro: non-zero,
    nothing removed, no success line);
  - the hook refreshing an upgraded bwrap;
  - **a refresh that cannot write** (the copy is removed, the hook exits 0, and the
    refresh itself exits non-zero);
  - bubblewrap removed.
- **(c) `LaunchPath`** (`:622-733`): through the real `leaves._invoke` (only
  `subprocess.run` and `progress.run_with_heartbeat` are stubbed, as in iteration 1). Only
  `st_uid` is faked via `os.stat`, for exactly the two paths; the mode stays real and the
  cells `chmod` the files. The untrusted cases are nine subTests, and each first confirms
  the trusted baseline:
  - directory or `bwrap` user-owned, group-writable or other-writable (six cases);
  - **`bwrap` not executable**;
  - **another command beside it**;
  - **a hidden file beside it**.

  The other cells check that a missing copy keeps `run_env` None, that codex and generic
  leaves are unchanged, that the real `guard.shim_env` shim stays first, and that a
  dropped PATH stays dropped.
- **(d) `DoctorNestedUserns`** (`:739-888`): through the real `doctor.run`, faking only
  the probe's `subprocess.run` (matched by argv), `_have`, and `sys.platform`. It covers
  OK, MISSING with both hints, the REQUIRED exit 1, unshare absent, non-Linux, and bwrap
  absent. **`test_doctor_probes_the_bwrap_the_leaf_runs`** (`:835`) is new and is the
  C5 agreement property. Across four states of the copy (trusted, not executable,
  another command beside it, user-owned), the probed `bwrap` must equal
  `shutil.which("bwrap", path=<PATH of the env the real _invoke hands its spawn>)`. It
  must be the copy exactly when trusted.
- **(e) `MakefileTargets`** (`:894-931`): unchanged from iteration 1.
- **Failure messages never print a spawn env.** `_shown` (`:584-588`) and
  `_assert_inherits` (`:640-642`) report only `PATH`. The env is a copy of this process's
  environment, so the plain `assertIsNone(run_env)` that iteration 1 used would print every
  variable, tokens included, into a CI log the first time it failed. I found this when the
  iteration-1 check below printed this session's environment into my scratch log. That
  log has since been overwritten, and the C4 log has no such dump.

## Existing test rewritten (brief (e))

- `template/tests/test_doctor.py:342-350` `SandboxDeps::test_present_deps_pass` now also
  patches `doctor._nested_userns_probe` to return OK. It uses `create=True`, so it is
  harmless on a tree without the probe. "Deps present" now includes a bwrap that can nest
  a namespace. Unpatched, the test runs the real probe and answers for the host: rc 1 on
  this AppArmor host, and "could not probe" on a CI runner without bwrap. No other
  `test_doctor.py` test changed. On the C4 red leg, `test_doctor.py` ran 50 tests and
  passed.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** `engine/scripts/run-verify.sh` (the C4 gate; it reverts every
  non-`tests/` hunk) reports `PDCA-EVIDENCE: C4 PASS — red without the fix, green with
  it`. Green leg: 43 cells, OK (1 skipped, the optional real cell), and `test_doctor` 50,
  OK. Red leg: 37 of the 42 cells that run fail, which is 50 failures counting subTests.
  All are assertion failures, with 0 errors and no `_FailedTest`. The 5 cells green on
  both legs are the fail-closed or no-change guards:
  - `test_claude_family_is_the_one_the_rule_applies_to`;
  - `test_absent_copy_keeps_run_env_none`;
  - `test_non_linux_has_no_row`;
  - `test_bwrap_absent_shows_only_the_bwrap_row`;
  - `test_make_install_does_not_call_it`.

  Each of these has a positive partner that goes red.

  **The new cells also go red against iteration 1's rejected implementation.** I set this
  up in the worktree's gitignored `.cache/iter1/`: the base `template/`, iteration 1's
  production hunks applied (`iteration-v1/patch.diff`, tests excluded), and this
  iteration's test file. Iteration 1's script has only two of the five relocatable
  constant lines (`LIB_DIR`, `SYSTEM_BWRAP`), so in that scratch copy only I added the
  other three: `APPARMOR_DIR` and `APT_CONF_DIR` with `PROFILE`/`APT_HOOK` derived from
  them, plus an unused `AA_PROFILES`. That refactor changes no logic; it lets the
  behavioural cells run iteration 1's code rather than fail in `setUp`. I ran it with the
  runner's own invocation (`cd template && PYTHONPATH=src python -m unittest …`) under
  `timeout 300`. Result: `FAILED (failures=18, skipped=1)`, in exactly the cells tied to
  the carry-forward:
  - `test_a_failed_first_write_keeps_the_earlier_install` and
    `test_a_failed_reinstall_restores_what_it_replaced` (T5: the earlier install was
    gone);
  - `test_an_uninstall_that_cannot_unload_fails_and_removes_nothing` (T5: rc 0 and a
    success line);
  - `test_a_sandbox_bin_holding_anything_else_is_refused` and 5 subTests of
    `test_a_writable_or_linked_directory_is_refused` (C5: installed anyway);
  - 3 subTests of `test_untrusted_copy_changes_nothing` (not executable, another command,
    hidden file) and 2 of `test_doctor_probes_the_bwrap_the_leaf_runs` (C5: doctor probed
    `…/sandbox-bin/bwrap` while the leaf resolves `/usr/bin/bwrap`);
  - `test_apt_hook_runs_only_the_refresh_script_and_never_fails_apt` and
    `test_a_refresh_that_fails_removes_the_copy_but_not_apt` (advisory: the hook exits 1);
  - `test_removing_bubblewrap_takes_the_copy_with_it`;
  - `test_a_dropped_path_is_not_put_back` (P3).

  The other 30 cells pass on iteration 1's code. So the new cells fail on the round-1
  defects, not on incidental wording.
- **(b) Production path? Yes.** The installer cells run the real script's bytes, with
  only five assignment lines relocated, and each of those asserted present exactly once.
  (a) and (b) also run the unmodified script. (c) calls the real `leaves._invoke` and
  records the `env=` given to the real spawn shapes. (d) calls the real `doctor.run`, and
  the agreement cell compares it with the real `_invoke`'s env. The shim-ordering cell
  uses the real `guard.shim_env`. No production logic is re-implemented in the test. The
  stubs stand in for root (`id`, `chown`, `install -o/-g`), for the user switch (`sudo`),
  and for the kernel (`apparmor_parser` with its loaded list, and `bwrap`'s namespace
  result).
- **(c) Fixture includes the fault? Yes, as far as an offline test can.** The faulty
  states the reviewer reported are all present as fixtures:
  - an extra executable in a pre-existing `sandbox-bin/`;
  - a non-executable copy;
  - a working install hit by a failing first write;
  - an older install hit by a failing check;
  - `apparmor_parser -R` returning 43;
  - a refresh that cannot write.

  So are user-owned and writable directories and copies, symlinks, an absent copy, a
  probe exiting 1 with the real `uid_map` stderr, and a missing `unshare`. The one fault
  an offline test cannot hold is the real AppArmor denial, which needs root on a
  restricted host. That is the brief's blocking by-hand leg (f), below.
- **Optional real cell:** `test_real_installed_copy_nests` was **skipped**:
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` does not exist on this host. It is not
  installed, and I have no root.

## Gates and hooks run

- C4: `engine/scripts/run-verify.sh` → PASS (above).
- T2: `engine/scripts/run-docs-check.sh` → `docs lint clean, site render + link audit
  clean`. I ran it with `TMPDIR` inside the worktree's gitignored `.cache/`, so its
  render stayed inside my roots. The target's `.github/docs-check/docs_links.py` reports
  645 links, 0 broken, and `adr_index.py` reports 14 ADRs, 0 problems.
- T3: `engine/scripts/run-suite.sh` → `PDCA-EVIDENCE: root suite OK, driver suite OK`.
  The root suite ran 52 tests and the driver suite 3240, with 3 skipped. That run was
  before the last test-only edit (the env-safe failure messages). The edited test file
  then passed again on C4's green leg, against the final `patch.diff`.
- Commit hooks: the target's only hook is the secret guard (gitleaks plus
  forbid-machine-local-files, `.pre-commit-config.yaml`). There is no formatter or linter
  config. I ran `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` over each of
  the 9 changed files, the way the hook's staged-blob scan does: all clean. No path in the
  patch matches the forbid-machine-local-files pattern. `bash -n` passes on
  the script. `shellcheck` is not installed here, so it did not run. Python lines added
  are ≤ 100 columns, as in the surrounding code. Long lines appear only in the script's
  message strings and the docs 08 table row, which matches `bootstrap-tools.sh` and the
  existing table. The new script is mode 100755 in the patch, like
  `scripts/bootstrap-tools.sh`.
- Docs: docs 05 (`docs/05-check.md:959-1028`) explains the cause, the doctor row, the
  installer and its files, the validation and restore behaviour, the non-fatal refresh,
  the unload-first uninstall, the PATH trust rule (including "nothing else" and
  "executable"), and **the cost**. Docs 08 gets a make-targets row (`:43`) and a doctor
  row (`:400-406`). No config key was added, so docs 09 and `template/pdca.toml.jinja` are
  unchanged. `pdca.toml.jinja:858` still reads true: it says doctor checks the sandbox
  dependencies.

## Housekeeping

Everything I wrote outside the bundle is inside the worktree, and I left it for the harness
to reclaim:
- the two new files are marked intent-to-add (`git add -N`), so `git diff` records the
  script's mode 100755;
- the worktree's gitignored `.cache/` holds my gate logs (`c4-run.log`, `t3-run.log`), the
  docs check's `TMPDIR` (`.cache/tmp/`; the runner removed its own render), and the
  iteration-1 check tree (`.cache/iter1/`).

The test suites made their usual `tempfile` directories under `/tmp` and removed them.

## MANUAL-VERIFICATION (BLOCKING, brief (f))

NEEDS-HUMAN — by-hand leg (f). It needs root, AppArmor and bubblewrap on a restricted host.
That is a host property, already declared in the brief's External dependencies, not a
missing dependency. I did not write `MANUAL-VERIFICATION.md` into the bundle, because the
driver owns that file (`template/src/pdca_harness/state.py:248`). On this host (Ubuntu
26.04.1, `apparmor_restrict_unprivileged_userns=1`), run these steps from a rendered
instance that has a claude command-mode reviewer and a `[leaves.sandbox]` exemption (or a
claude plan-advisory leaf), so that `== leaf sandbox ==` shows:

1. `pdca doctor`: expect `MISSING nested user namespaces (bwrap)`. The hint should name
   `sudo scripts/install-leaf-sandbox.sh (or make sandbox-install)` and the sysctl.
2. `scripts/install-leaf-sandbox.sh --print`: review the six entries.
3. `make sandbox-install` (or `sudo make sandbox-install`): expect `installed: …` and
   exit 0. `ls -la /usr/local/lib/pdca-harness/sandbox-bin` should show a root-owned 0755
   directory holding only `bwrap`, and `sudo aa-status | grep pdca-harness-bwrap` should
   list the profile.
4. `pdca doctor`: expect `OK nested user namespaces (bwrap)`.
5. Run a headless claude leaf whose Bash call is `echo ok` inside its seeded sandbox, for
   example a plan-advisory run, or the reviewer's snippet in
   `iteration-v1/check-review.md:37-56`. Expect no `apply-seccomp … setgroups` error and
   the call returning `ok`.
6. Re-run `make sandbox-install`. Expect the same output, and `stat` mtimes on the four
   files unchanged.
7. Optional, to see the validation on a real host:
   `sudo touch /usr/local/lib/pdca-harness/sandbox-bin/x`, then `make sandbox-install`.
   Expect a refusal naming `x`, with nothing changed. While `x` is there, `pdca doctor`
   should show MISSING, because the leaf rule no longer trusts the directory. Then
   `sudo rm /usr/local/lib/pdca-harness/sandbox-bin/x`.
8. `make sandbox-uninstall`, then `pdca doctor`. Expect MISSING again;
   `sudo aa-status | grep pdca-harness` should show nothing, and
   `/usr/local/lib/pdca-harness` should be gone.
