# Advisory code review — issue 950 (leaf sandbox installer for userns-restricted hosts)

Lens: correctness bugs the patch introduces, and reuse/simplification/efficiency. All
citations are to the patched target at `$PDCA_TARGET`.

## Findings

- (P3, docs, not blocking) `docs/10-upgrading-an-instance.md:22`: the "template owns these"
  table lists the shipped scripts (`scripts/bootstrap-tools.sh`, `scripts/install.ps1`,
  `scripts/size-calibrate`, `scripts/checks/`), but the patch does not add the new
  template-owned `scripts/install-leaf-sandbox.sh` (`template/scripts/install-leaf-sandbox.sh:1`).
  An instance owner reading the upgrade guide won't learn that `copier update` owns and
  overwrites this script. The rubric's "template and rendered output stay in step" rule
  covers this. It is a one-row fix; a follow-up issue reference would also settle it.

## Checked and found clean

- **Launch PATH rule** (`template/src/pdca_harness/leaves.py:600-696`, call site `:773`).
  `_with_sandbox_bin` copies the env and never mutates it. `None` stays `None` when nothing
  changes. A dropped `PATH` is left dropped. The rule applies only when
  `settings_scope_argv` is non-empty, so codex and generic leaves are untouched. Shim
  precedence uses the real set of `guard.shim_env` directories
  (`template/src/pdca_harness/guard.py:42-70`), not name matching. `sandbox_bin_dir` fails
  closed when it hits an error, a symlink, a wrong owner or mode, an extra entry, a
  non-executable file or a stale copy.
- **doctor** (`template/src/pdca_harness/doctor.py:65-78`, `:187-219`, `:813-821`). The
  `bwrap` row, the probe's lookup and the leaf all use the same `PATH` (`_leaf_path`). The
  probe has a timeout. `OSError` and `SubprocessError` map to MISSING. The row is Linux-only
  and is skipped when no `bwrap` is present. The `unshare` miss reports "could not probe".
  Each run re-reads the copy and `/usr/bin/bwrap` a few times through `sandbox_bin_dir()`.
  These are small files and this is not a hot path, so it isn't worth caching.
- **Installer** (`template/scripts/install-leaf-sandbox.sh`).
  - Every refusal happens before the first write (`:353-369`, `check_paths` `:225-252`).
  - The rollback is armed before `phase=writing` (`:376-405`), restores the snapshot and
    directory metadata, and handles the kernel profile state (`:301-335`).
  - The lock is held across the rollback, and the descriptor is closed for the
    `$SUDO_USER` check (`:177-178`).
  - The apt hook cannot fail apt (`:130`).
  - `--uninstall` unloads the profile before it removes anything (`:271-285`).
  - The earlier rounds' carry-forward items (non-fatal hook, stale or unremovable copy,
    restoring modes and profile on a failed re-install, a copy that is the only `bwrap`,
    serialising under the lock) are all addressed in the current text. I found no new
    defect in them.
- **Makefile** (`template/Makefile:69-81`). `SANDBOX_SUDO` skips a second `sudo` when the
  caller is already root, which keeps `$SUDO_USER` intact. `make install` does not
  reference the script.
- **Tests.** C4's log shows the new suite red on the reverted tree (74 assertion failures,
  not errors) and green with the fix. The non-root refusal cell is `skipIf(euid == 0)` as
  the brief requires.

No NEEDS-HUMAN items: neither lens found an implementation defect or an architectural
question in this diff.

<!-- pdca:leaf-complete -->
