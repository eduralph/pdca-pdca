## Summary
**User impact:** On Ubuntu 24.04 and later, the default setup, a sandboxed Claude
step can't run any shell command. Every command fails with a `Permission denied`
error from the sandbox. The plan reviewer limps along on a fallback, and the Check
reviewers fail whenever they are sandboxed. `pdca doctor` reports that all is well
because the sandbox tools are installed, so the user learns about the problem only
when a run breaks.

This PR adds an opt-in, one-time `sudo make sandbox-install`. It lets the sandbox
start on these hosts without loosening Ubuntu's restriction for anything else.
`pdca doctor` now tells the user, before a run, whether the sandbox can start, and
names the command that fixes it.

Reported in [#950](https://github.com/eduralph/pdca-harness/issues/950).

## What to look at
- **The installer**, `template/scripts/install-leaf-sandbox.sh`. It is new and only
  runs when the user starts it with sudo. `make install` never calls it. To see
  everything it would write, without root, run
  `scripts/install-leaf-sandbox.sh --print`.
- **How Claude steps pick up the installed copy.** They use it only when it is
  root-owned and nobody else can change it. Otherwise nothing changes.
- **The new doctor row**, "nested user namespaces (bwrap)".

To try it on an affected host (Ubuntu ≥ 24.04 where
`sysctl kernel.apparmor_restrict_unprivileged_userns` is `1`), in an instance whose
`pdca doctor` shows the `== leaf sandbox ==` section:
1. Run `pdca doctor`. The new row reads **MISSING** and suggests the install command.
2. Run `sudo make sandbox-install`, then `pdca doctor`. The row reads **OK**, and a
   sandboxed headless Claude step can run `echo ok`.
3. Run `sudo make sandbox-uninstall`, then `pdca doctor`. The row reads **MISSING**
   again.

## Root cause
Ubuntu's `bwrap-userns-restrict` AppArmor profile lets `/usr/bin/bwrap` create a user
namespace, but it runs everything bwrap starts under `unpriv_bwrap`, which has
`audit deny capability`. Claude Code's seccomp helper needs a capability inside a
*nested* namespace, so it dies on `setgroups`. A local override cannot loosen a
`deny`, and the harness offered no remedy and no warning.

## Fix
- **Installer** (`template/scripts/install-leaf-sandbox.sh`, new, mode 0755):
  - Copies `/usr/bin/bwrap` into `/usr/local/lib/pdca-harness/sandbox-bin/`, which
    holds nothing else, and loads the AppArmor profile `pdca-harness-bwrap`. The
    profile is `flags=(unconfined)` with `userns,` as its only rule, for that one path.
  - Adds a root-owned refresh script, outside `sandbox-bin/`, and a `DPkg::Post-Invoke`
    hook that runs it after each apt run. The hook ends in `|| true`, so a failed
    refresh never breaks apt. A stale copy is then simply not used.
  - Runs the nested-namespace check as `$SUDO_USER`, not root. If the check fails, the
    host is rolled back to how the run found it, and the script exits non-zero.
  - Prints "not needed" and installs nothing if the stock `bwrap` already passes the
    check.
  - Refuses to run without root, or as root without `$SUDO_USER`, and changes nothing.
  - `--print` writes nothing. `--uninstall` unloads the profile and removes every file.
  - A root-only lock in `/run` serialises install, uninstall and refresh, including a
    rollback.
- **Leaf launch** (`template/src/pdca_harness/leaves.py`): `sandbox_bin_dir()` trusts
  the copy only when all of these hold:
  - the directory and the copy are root-owned, neither is a symlink, and neither is
    group- or other-writable;
  - the directory holds only `bwrap`;
  - the copy is executable;
  - the copy is byte-identical to `/usr/bin/bwrap`.

  `_invoke` then puts the directory first on a Claude leaf's `PATH`, behind only the
  `gh` guard shim directories (now exposed by `guard.shim_dirs()`). The env is copied,
  never mutated. `None` stays `None` when nothing changes, and codex/generic leaves are
  untouched.
- **doctor** (`template/src/pdca_harness/doctor.py`): sandbox dependencies are looked
  up on the `PATH` a Claude leaf gets, so the `bwrap` row and the probe answer for the
  binary the leaf runs. The new row runs
  `<bwrap> --ro-bind / / --dev /dev --proc /proc --unshare-user unshare --user --map-root-user true`
  with a 15 s timeout. It is Linux only, and it is skipped when `bwrap` is absent.
- **Makefile**: `sandbox-install` and `sandbox-uninstall` targets. They skip a second
  `sudo` when already root, so `$SUDO_USER` survives.
- **Docs**: `docs/05-check.md` covers the cause, the install and its cost.
  `docs/08-command-reference.md` documents the make targets.

## Verification
- **Claim:** a Claude leaf gets the installed copy first on `PATH` only when the copy
  can be trusted. Otherwise its env is exactly what it was before.
  - **Checked:** `template/src/pdca_harness/leaves.py:606-696` (trust rule and
    `sandbox_path`), applied at `leaves.py:773` for both interactive and headless
    spawns.
  - **Checked:** shim precedence at `template/src/pdca_harness/guard.py:42-47` and
    `:69`.
  - **Test:** `LaunchPath` in `template/tests/test_leaf_sandbox_install.py:905-1078`.
    It covers user-owned and writable layouts, extra entries, a stale copy, a
    `None` env, codex/generic leaves, shim ordering, and the copy as the only `bwrap`.
- **Claim:** `doctor` probes the same `bwrap` the leaf would run and fails closed.
  - **Checked:** `template/src/pdca_harness/doctor.py:65-78` (`_have` / `_leaf_path`),
    `:192-219` (`_nested_userns_probe`) and the row at `:813-821`.
  - **Test:** `DoctorNestedUserns` in `test_leaf_sandbox_install.py:1081-1291`. It
    covers OK, MISSING with the install hint, no `unshare`, no `bwrap` where the leaf
    looks, non-Linux, and doctor agreeing with the leaf.
- **Claim:** the installer writes only the narrow grant, refuses unsafe runs, and
  restores the host on failure.
  - **Checked:** `template/scripts/install-leaf-sandbox.sh`:
    - `:57-68`: the profile has `userns,` as its only rule;
    - `:130`: the non-fatal apt hook;
    - `:177`: the check runs as `$SUDO_USER`;
    - `:190-208`: the lock;
    - `:353-369`: refusals before the first write;
    - `:376-405`: rollback.
  - **Test:** `InstallerPrint`, `InstallerRefusals` and `InstallerBehaviour` in
    `test_leaf_sandbox_install.py:148-837`. They run the real script in a temp root,
    with only the privileged edges stubbed: `sudo`, `chown`, `apparmor_parser`, and
    the namespace result.
- **Claim:** the opt-in targets exist, and `make install` does not call them.
  - **Checked:** `template/Makefile:69-81`, and `install:` at `:53`, which is unchanged.
  - **Test:** `MakefileTargets` in `test_leaf_sandbox_install.py:1297-1338`.
- **Red → green:** with every non-test hunk reverted, the new file fails (assertion
  failures only, no import errors). With the patch it passes: 59 cells, 1 skipped.
  The skipped cell runs only when a real installed copy exists. The full driver suite
  passes: 3256 tests, 3 skipped.
- **One existing test touched:** `template/tests/test_doctor.py:344-347`.
  `test_present_deps_pass` now stubs the new probe. Without the stub, the test would
  fail on any restricted host, because there the real probe correctly reports MISSING.
- **Not covered by the offline suite:** whether the kernel actually grants `userns` to
  the copy. That needs root and an AppArmor host, so it was checked by hand with the
  steps under *What to look at*. Before this change, on such a host,
  `/usr/bin/bwrap … --unshare-user unshare -Ur true` fails with
  `write failed /proc/self/uid_map: Operation not permitted`. With an
  unconfined-profile copy, the same command exits 0.

**Known limits:**
- The launch check does not require the *parent* directory
  `/usr/local/lib/pdca-harness` to be root-only. The installer creates it that way
  and refuses a writable one.
- `docs/10-upgrading-an-instance.md` does not yet list the new script among the
  template-owned files.

Fixes #950

https://claude.ai/code/session_01Kp2ALf7nj3Yqq6WjLkPE5c
