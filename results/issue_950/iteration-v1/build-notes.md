# Build notes — issue 950 / leaf-sandbox-installer-for-userns-restricted-hosts

Target: eduralph/pdca-harness @ main (worktree base `6e3dc01`). Line numbers below are
on the patched tree unless marked "base". The brief's cited lines had drifted on main:
`run_env` is at base `leaves.py:672` (brief said `:644`), the sandbox rows at base
`doctor.py:751-764` (brief said `:487-497`).

## What changed, and why

1. **`template/scripts/install-leaf-sandbox.sh` (new, mode 0755).** Install / `--print` /
   `--uninstall`. File texts come from one function each (`profile_text`, `refresh_text`,
   `apt_hook_text`), so `--print` and the real install write the same bytes.
   - Paths: copy `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` (nothing else ever goes in
     `sandbox-bin/`); refresh script `/usr/local/lib/pdca-harness/refresh-sandbox-bwrap`
     (outside `sandbox-bin/`, so it is never on PATH); profile
     `/etc/apparmor.d/pdca-harness-bwrap` (`abi <abi/4.0>`, `include <tunables/global>`, and
     inside the profile only `userns,`); apt hook
     `/etc/apt/apt.conf.d/99pdca-harness-sandbox-bwrap` whose only command is
     `test ! -x R || R` for that refresh script.
   - Order: refuse non-root (names `sudo`), refuse no `$SUDO_USER` or `$SUDO_USER=root`,
     refuse missing `/usr/bin/bwrap` (names `bubblewrap`) or `unshare` (`util-linux`). Then
     the nested check against `/usr/bin/bwrap` **as `$SUDO_USER`** (`sudo -u "$SUDO_USER"`).
     If it passes, "not needed", nothing written, exit 0. Only then does it require
     `apparmor_parser` (names `apparmor`). A host that doesn't need the fix doesn't need
     AppArmor tools. That's a small reading of the Case "apparmor_parser missing →
     refused", consistent with the out-of-scope "non-AppArmor hosts … exits 0".
   - Rollback: `trap rollback EXIT` is armed before the first write (`install -d`) and
     disarmed (`installed=1`) only after the nested check passed with the copy. Any failure
     in between, including a `set -e` abort in the refresh script or `apparmor_parser -r`,
     runs `uninstall` and exits non-zero. The host ends either fully installed and checked,
     or as it was (rubric: partial state on failure). On a re-run that fails, a previous
     install is removed too, which matches the brief's Case ("everything removed").
   - Idempotent: `write_file` leaves an identical file alone; the refresh script leaves an
     identical copy alone (`cmp -s`). It stages the new copy at `$LIB_DIR/.bwrap.new`, which
     is outside `sandbox-bin/`, and then does `mv -f`, so `sandbox-bin/` never holds a
     second entry.
   - Style and sudo policy are modelled on `template/scripts/bootstrap-tools.sh:1-30`:
     `set -euo pipefail`, a header that states the policy, and never called from
     `make install`.

2. **`leaves._invoke` PATH rule.** `template/src/pdca_harness/leaves.py:599-651` (constant at `:606`) adds
   `SANDBOX_BIN_DIR` (module constant), `_root_owned_unwritable`, `sandbox_bin_dir()`
   and `_with_sandbox_bin()`. They are applied at `leaves.py:727`
   (`run_env = _with_sandbox_bin(_leaf_env(env, drop_env), profile)`), so the interactive
   and headless branches share one decision.
   - Applies only when `profile.settings_scope_argv` is non-empty (Claude Code's sandbox).
     The profile is the one `_invoke` already resolved, so the #936 built-in-profile
     override is respected.
   - Trust: `os.stat` on the dir (must be a dir) and on `bwrap` (must be a regular file).
     Both need uid 0 and no `S_IWGRP|S_IWOTH`. Any `OSError` counts as not trusted.
   - Copy, never mutate, as `guard.shim_env` does (`guard.py:44-64`). A `None` env becomes a
     copy of `os.environ` only when the copy is trusted. Otherwise `None` is returned
     unchanged, so the spawn is byte-identical to today's.
   - Ordering with the `gh` guard shim: callers apply `guard.shim_env` *before* `_invoke`
     (`leaves.py:3147` base, `:6582` base). So `_with_sandbox_bin` skips leading PATH
     entries whose basename starts with `guard.SHIM_DIR_PREFIX` and inserts after them. I
     added `SHIM_DIR_PREFIX = "pdca-guard-"` (`guard.py:41`) and used it in `mkdtemp`
     (`guard.py:54`), so the prefix has one source. The test drives the real `shim_env`.
     I rejected changing every `shim_env` caller to also add sandbox-bin: that would be 3
     call sites, and the brief says only `_invoke`'s env changes.

3. **doctor row.** `template/src/pdca_harness/doctor.py:174-202` adds `_USERNS_FIX` and
   `_nested_userns_probe()`. They are called at `doctor.py:796-798`, inside
   `== leaf sandbox ==`, only when `sys.platform.startswith("linux") and _have("bwrap")`,
   and the row is REQUIRED.
   - The bwrap probed is `leaves.sandbox_bin_dir()/bwrap` when trusted (the same function
     `_invoke` uses), else `shutil.which("bwrap")`. `leaves` is imported lazily, so
     doctor stays import-light.
   - The argv is exactly the brief's. It uses `timeout=15`. `unshare` absent →
     `MISSING could not probe`. `OSError`/`TimeoutExpired` → `MISSING could not probe`
     (fails closed). A non-zero exit → `MISSING` with the last stderr line plus
     `sudo scripts/install-leaf-sandbox.sh (or make sandbox-install)` and the sysctl as
     the alternative.

4. **Makefile.** `template/Makefile:69-81` adds `sandbox-install` and `sandbox-uninstall`
   (plus the `.PHONY` and header lines). The recipe is `$(SANDBOX_SUDO) ./scripts/…`, where
   `SANDBOX_SUDO` is `sudo` unless make already runs as uid 0. Why: brief (f) says
   `sudo make sandbox-install`. Under that, a bare inner `sudo` is invoked by root, sudo
   sets `SUDO_USER=root`, and the script's as-the-user check refuses. So the literal "run
   through sudo" recipe would break the brief's own by-hand step. As a user,
   `make -n sandbox-install` prints `sudo ./scripts/install-leaf-sandbox.sh` (asserted).
   `make install` / `.venv/.installed` are untouched (asserted).

5. **Docs.** `docs/05-check.md:959-1016` replaces the hand-written `pdca-bwrap` recipe
   with: the cause, the doctor row, the installer and its files, the PATH trust rule, and
   **the cost** (one program may create user namespaces unconfined, versus the sysctl,
   which lifts the restriction host-wide). `docs/08-command-reference.md:43` adds the
   make-targets row; `:400-406` adds the doctor row. No config key was added, so
   `docs/09` and `template/pdca.toml.jinja` are unchanged. `lint_docs.py`,
   `render_site.py --check` and `.github/docs-check/docs_links.py` are all OK.

## Existing test rewritten (brief (e))

- `template/tests/test_doctor.py::SandboxDeps::test_present_deps_pass` now also patches
  `doctor._nested_userns_probe` to return OK (`create=True`, so it is harmless on a tree
  without it). Why: "deps present" now includes a bwrap that can nest a namespace. Without
  the patch, the test runs the REAL probe and answers for the host: on this AppArmor host,
  rc 1. It failed exactly that way in the first full run. No other `test_doctor.py` test
  changed. The `_deps(False)` tests make bwrap "absent", so the probe never runs.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes.** I ran `engine/scripts/run-verify.sh` (the C4 gate; it reverts
  every non-`tests/` hunk). Red leg: 20 failures out of 26 run (1 skipped), all
  AssertionErrors (`… does not exist`, `None is not an instance of dict`, `no
  sandbox-install: target`, no namespaces row). Green leg: OK. Result: `PDCA-EVIDENCE: C4
  PASS — red without the fix, green with it`. The 5 cells green on both legs are the
  "nothing changes" guards (untrusted, absent, codex/generic, non-Linux, bwrap-absent,
  `make install` untouched). They exist to bind the fail-closed side, and their positive
  partners go red.
- **(b) Production path? Yes.** (c) calls the real `leaves._invoke` and records the `env=`
  that reaches the real spawn shapes. Only `subprocess.run` / `progress.run_with_heartbeat`
  are stubbed, as in `test_leaf_memory_cap.py`. The shim-ordering cell uses the real
  `guard.shim_env`. (d) calls the real `doctor.run`, faking only the probe's
  `subprocess.run` (by argv), `_have` for bwrap/socat/unshare, and `sys.platform`.
  (a)/(b) run the real script with `bash`.
- **(c) Fixture includes the fault? Yes, as far as an offline test can.** The faulty
  states are all present: copies that are user-owned or group/other-writable (dir and
  bwrap, 6 subTests), an absent copy, a probe exiting 1 with the real `uid_map` stderr,
  and `unshare` missing. The refusal cell really runs the script as non-root and checks
  that nothing appeared. The one fault an offline test cannot hold is the real AppArmor
  denial, which needs root. That is the brief's blocking by-hand leg (f) below.
- **Optional real cell:** `test_real_installed_copy_nests` was **skipped**:
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` does not exist on this host (not
  installed; I have no root).

## Gates run

- C4: `engine/scripts/run-verify.sh` → PASS (above).
- T3: `engine/scripts/run-suite.sh` → `root suite OK, driver suite OK` (52 root, 3223
  driver tests, 3 skipped).
- Formatter/hooks: the target's only commit hook is the secret guard (gitleaks +
  forbid-machine-local-files); there is no Python formatter or linter config. No secrets
  and no machine-local files are in the patch. Every added line is ≤ 100 columns, as in
  the surrounding code. `bash -n` passes on the script. `shellcheck` is not installed
  here, so it did not run.

## Housekeeping note

`render_site.py --check --out` wrote a throwaway site build to `/tmp/pdca950-build` while I
ran the docs check. That is outside the worktree, which I should not have done. It is
inert, and I left it for the harness or the human.

## MANUAL-VERIFICATION (BLOCKING, brief (f))

NEEDS-HUMAN: by-hand leg (f). It needs root, AppArmor and bubblewrap on a restricted
host. This is a host property, declared in the brief's External dependencies, not a
missing dependency. On this host (Ubuntu 26.04.1, `apparmor_restrict_unprivileged_userns=1`):

1. `cd <instance> && pdca doctor`. Expect `MISSING nested user namespaces (bwrap)` with
   the hint naming `sudo scripts/install-leaf-sandbox.sh (or make sandbox-install)` and
   the sysctl. (The instance must have a claude sandboxed leaf, so `== leaf sandbox ==`
   shows.)
2. `scripts/install-leaf-sandbox.sh --print`. Review the five entries.
3. `make sandbox-install` (or `sudo make sandbox-install`). Expect `installed: …`, exit 0.
   Check `ls -la /usr/local/lib/pdca-harness/sandbox-bin` shows root-owned 0755 and only
   `bwrap`.
4. `pdca doctor`. Expect `OK nested user namespaces (bwrap)`.
5. Run a headless claude leaf whose Bash call is `echo ok` inside its seeded sandbox (e.g.
   a plan-advisory run). Expect no `apply-seccomp … setgroups` error, and the call
   returns `ok`.
6. Re-run `make sandbox-install`. It is idempotent: same output, files unchanged
   (`stat` mtimes).
7. `make sandbox-uninstall`, then `pdca doctor`. Expect MISSING again, and
   `aa-status | grep pdca-harness` shows nothing.
