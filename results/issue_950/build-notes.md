# Build notes: issue 950, iteration 4 (Do)

For the human at sign-off. The driver withholds this file from the reviewer.

- **Target:** eduralph/pdca-harness @ main. Base `6e3dc01` (= origin/main), worktree
  `pdca-harness.pdca-wt-l0`.
- **Patch:** `patch.diff` is `git diff HEAD`: 9 files, +2054 / −20. It applies cleanly to
  pristine `6e3dc01` (`git apply --cached --check` against a temporary index of HEAD).
  `install-leaf-sandbox.sh` is a new file with mode 100755.
- **Line references:** `file:N` means the patched tree unless it says "base".

## 1. What this iteration changes: the two round-3 findings

### C5: a trusted copy that is the only `bwrap` was unusable

**Cause, two halves.**

1. **Launch.** Iteration 3's `sandbox_path` put the copy on the leaf's `PATH` only when
   `shutil.which("bwrap", …)` found another `bwrap` there (iteration-3 `leaves.py:675`).
   With the copy as the only `bwrap`, the leaf got no `bwrap` at all.
2. **Doctor.** The probe gate and the `bwrap` row used `_have("bwrap")`, which looked on
   doctor's own `PATH` (iteration-3 `doctor.py:808`). The copy is not on that `PATH`, so
   the row read MISSING and the probe never ran.

**Change.**

- **The leaf `PATH` rule.** `template/src/pdca_harness/leaves.py:663-679` (`sandbox_path`):
  the "only if the rest of `PATH` already has a `bwrap`" line is gone. A trusted
  `sandbox_bin_dir()` (`leaves.py:635-660`, unchanged rule) now always goes first, after
  the registered `gh` shim dirs only (`leaves.py:674-678`). `_with_sandbox_bin`
  (`leaves.py:682-696`) and its call in `_invoke` (`leaves.py:773`; base `:672`) are
  unchanged.
- **Doctor's lookup.** `template/src/pdca_harness/doctor.py:65-69` (`_have`) now looks up a
  leaf-sandbox dependency (`_SANDBOX_DEPS`, `doctor.py:181`) on `_leaf_path()`
  (`doctor.py:72-78`). That is `leaves.sandbox_path(os.environ["PATH"])`, the value
  `_invoke` gives a claude leaf. The `bwrap`/`socat` rows (`doctor.py:807-812`) and the
  probe gate (`doctor.py:819`) now answer for what the leaf resolves, the trusted copy
  included.
- **No fallback name.** `doctor.py:205-207` (`_nested_userns_probe`): no `bwrap` on the
  leaf's `PATH` gives MISSING "could not probe". Iteration 3 fell back to the bare name
  `"bwrap"`, which `subprocess.run` resolves on doctor's own `PATH`. That probes a `bwrap`
  the leaf does not run. On iteration-3 code, the cell
  `test_no_bwrap_where_the_leaf_looks_is_could_not_probe` shows the row
  `OK nested user namespaces (bwrap)` where it must be MISSING (§5).
- **Docs.**
  - `docs/05-check.md`, the doctor paragraph: it looks on the `PATH` a claude leaf gets,
    copy included.
  - `docs/05-check.md`, the `PATH` rule: "also when the rest of that `PATH` has no
    `bwrap`". The old "stands in for" bullet is gone.
  - `docs/08-command-reference.md:402-408`.

**Rejected alternatives, with their costs.**

| Alternative | What it costs |
|---|---|
| (i) A new `_leaf_have(tool)`, used only by the two sandbox rows; `_have` unchanged (about +5 lines in doctor.py) | The unmodified `test_doctor.SandboxDeps._deps` fake (`test_doctor.py:288-299`) patches `doctor._have`, and the rows would bypass it. `test_the_install_hint_names_the_PACKAGE_not_the_binary` (`test_doctor.py:329`) fakes `bwrap` absent. It would then see the host's real `/usr/bin/bwrap` and fail on any host with bubblewrap, this one included. Fixing that means a second edit to `test_doctor.py`, which brief (e) does not allow. |
| (ii) `_have(tool) or sandbox_bin_dir() is not None` for the `bwrap` row | The same cell breaks on any host after `sudo make sandbox-install`: the copy is then really trusted, so a faked-absent `bwrap` still reads OK. |
| (iii) Keep the copy off a `PATH` that has no other `bwrap` | That is iteration 3's rule, which round 3 rejected. |

The chosen change is +13 lines in doctor.py (`:65-78`) and needs no change to `test_doctor.py`
beyond the one already held (§3). With a real trusted copy installed, `SandboxDeps` still
passes 9/9 unmodified: the fake intercepts at `_have`, before any lookup.

### T5: a failing reinstall and a concurrent uninstall interleaved

**Cause.** Nothing serialized the runs. A reinstall paused after its writes. Meanwhile
`--uninstall` removed everything. The reinstall then failed, and its rollback restored what
its snapshot held. The profile and the apt hook came back; the copy and the refresh script
were missing (`cp -a` into a removed directory fails).

**Change: one lock, held from before the first read of host state until exit, rollback
included.** All in `template/scripts/install-leaf-sandbox.sh`:

- `LOCK=/run/pdca-harness-leaf-sandbox.lock` and `LOCK_WAIT=60` (`:41-42`). The header
  comment explains why (`:28-32`).
- **`take_lock` (`:185-208`).**
  - Needs `flock`; dies naming util-linux if it is missing.
  - The lock's directory must be root's and not group/other-writable (`owned_safe`).
  - Creates the file `0600` if it is absent.
  - Refuses a symlink, a non-file, a file not root's, or one with any group/other bit
    (`-perm /077`).
  - Opens the file on fd 9. It tries `flock -n` first. If another run holds the lock, it
    says so and waits `flock -w 60`; on timeout it dies with "nothing was changed".
- **Callers.**
  - `--uninstall` calls it (`:344`) before it reads or removes anything.
  - Install calls it at `:368`. That is before `check_paths` (`:369`), the snapshot
    (`:396-403`) and every write.
  - fd 9 stays open until the shell exits, so the EXIT trap `on_exit` (`:376-392`) runs
    the rollback under the lock.
- **The apt refresh takes the same lock** (`:89-96` of the generated script). It creates the
  lock if absent (`umask 077`). It refuses a symlink or non-file and waits up to 60 s. On
  failure it prints why and exits 1, and the hook's `|| true` keeps apt green (`:130`).
  After the wait it re-checks that the install still exists (`:96`): it may have been
  uninstalled meanwhile.
- **The nested check of the copy** runs as `$SUDO_USER` with fd 9 closed (`:176-179`,
  `9<&-`). A process of another user must neither hold nor release root's lock.
- **The installer no longer runs the refresh script.** With the lock, the refresh would
  open the file anew, which is a new open file description. It would then wait on the lock
  this run holds: a 60 s stall, then a failure. `copy_bwrap` (`:164-171`) does the same
  stage-and-rename in the installer, and leaves an identical copy alone. It is called at
  `:407`.
- **`--print` names the lock** (`:145-146`) as "not installed": a real run creates it.
- **Docs:** `docs/05-check.md`, the new "One run at a time" paragraph.

**Rejected alternatives, with their costs.**

| Alternative | What it costs |
|---|---|
| `flock` on a directory (`/usr/local/lib/pdca-harness`, or `/usr/local/lib`) | `flock` needs only an open descriptor, and a 0755 directory is open to everyone. Checked on this host as uid 1000: `flock -n /usr/local/lib true` returns 0. Any local user could hold the lock and stall every install and every apt refresh. |
| A lock file in `/run/lock` | `stat` shows `/run/lock` is mode 1777. Any user can create the name first. Then either `take_lock` refuses it (the user blocks the installer) or accepts it (the user holds the lock). `/run` is 755 root, so only root can create the name there. |
| A lock file in `$LIB_DIR` | The lock must outlive `--uninstall`: deleting it while a run waits would let two runs lock two different inodes. Then `rmdir $LIB_DIR` fails and the uninstall "keeps" `/usr/local/lib/pdca-harness`. That contradicts the brief's case "`--uninstall` → … every installed file removed". |
| No lock; `restore` re-checks each path before putting it back | Every re-check-then-write is a new TOCTOU window. There are 6 host paths plus the kernel's profile, so it still interleaves. It reduces the race; it does not remove it. |
| Keep running the refresh from the installer, with an env var telling it the lock is already held (about +3 lines) | Adds a lock-bypass switch to a script apt runs as root after every dpkg run. `copy_bwrap` is 4 lines (`:168-171`) with no such switch. |

**Why a bounded wait (60 s), not an unbounded one.** A hung run, such as a stuck
`apparmor_parser`, must not block apt's post-invoke forever. A refresh that gives up leaves
a stale copy. The leaf rule refuses a stale copy (same bytes as `/usr/bin/bwrap`,
`leaves.py:660`), and doctor shows MISSING. That is fail-closed.

## 2. Map of the whole patch to the Success criterion

- **(a) Print mode.**
  - `install-leaf-sandbox.sh:134-147` (`print_plan`), `:57-68` (profile: only `userns,`),
    `:70-122` (refresh script, outside `sandbox-bin/`), `:124-132` (the apt hook runs only
    it, `|| true`).
  - Cells: `InstallerPrint`, `test_leaf_sandbox_install.py:148-210`.
- **(b) Refusals.**
  - `need_root` `:181-183`; `$SUDO_USER` check `:354-355`; nested check as `$SUDO_USER`
    `:176-179`; rollback trap armed before the first write `:393` vs `:405`;
    `--uninstall` `:342-348`.
  - Cells: `InstallerRefusals` (`:213-241`) and `InstallerBehaviour` (`:299-837`), which
    runs the real script under stubbed `sudo`/`chown`/`install -o`/`apparmor_parser`
    inside a temp root.
- **(c) Launch.**
  - `leaves.py:600-696` (constants, trust rule, `sandbox_path`, `_with_sandbox_bin`),
    applied in `_invoke` at `leaves.py:773`.
  - The `gh` shim registry is `guard.py:39-47` (`_SHIM_DIRS`, `shim_dirs()`); `shim_env`
    registers its dir at `guard.py:69`.
  - Cells: `LaunchPath` (`:905-1078`).
- **(d) Doctor.**
  - `doctor.py:187-219` (`_USERNS_FIX`, `_nested_userns_probe`) and the row
    `doctor.py:813-821`.
  - Cells: `DoctorNestedUserns` (`:1081-1291`).
- **(e) Makefile.**
  - `template/Makefile:20-21` (help), `:28` (`.PHONY`), `:69-81` (targets, via
    `SANDBOX_SUDO`). `install:` (`:53`; base `:51`) is untouched.
  - Cells: `MakefileTargets` (`:1297-1338`).
- **(f) By hand.** The bundle's `MANUAL-VERIFICATION.md`: 9 steps, updated this iteration
  for the lock (steps 2, 3, 7 and 9).

**Brief citations that drifted on base `6e3dc01`:**

| Brief cites | On base it is |
|---|---|
| `leaves.py:644` (`run_env`) | `leaves.py:672` |
| `leaves.py:583-644` (env merge) | `_leaf_env` `:590`, `_invoke` `:600` |
| `doctor.py:166-170` (`_SANDBOX_DEPS`) | `:168` |
| `doctor.py:173` (`_sandbox_expected`) | `:174` |
| `doctor.py:487-497` (sandbox rows) | `:751-764` (row loop `:759`) |
| `guard.py:40-60` (`shim_env`) | matches: `shim_env` `:40` |
| `template/Makefile:31-60` | `.PHONY` `:26`, `install:` `:51` |

## 3. Held for the human: one `test_doctor.py` change outside brief (e)'s letter

`template/tests/test_doctor.py:344-347`. `test_present_deps_pass` now also patches
`doctor._nested_userns_probe` to `(OK, "")`, without `create=True`. This is the only
`test_doctor.py` change. It is not a row-count pin, so it is outside the letter of
brief (e).

It is needed because `_deps(True)` fakes `bwrap` present, so the new row runs the real
probe. On an AppArmor-restricted host (this one) that is MISSING, so `rc == 0` fails.

On the C4 red leg it errors with `AttributeError: … does not have the attribute
'_nested_userns_probe'`. That is an ordinary red, not a load failure. It is already in
`deferred-findings.json` for the human; this iteration does not change it. No other
`test_doctor.py` test pinned the `== leaf sandbox ==` row count.

## 4. The test: `template/tests/test_leaf_sandbox_install.py`

59 cells: 58 run and 1 is skipped.

**New this iteration (10 cells):**

- `test_names_the_lock_a_run_creates` `:167`
- `test_an_uninstall_during_a_failing_reinstall_waits_for_its_rollback` `:681`. This is
  round 3's reproduction:
  - a failing reinstall is paused after its writes (sudo-stub `FAKE_PAUSE_ON`, `:262-271`);
  - an `--uninstall` starts and must still be running, with the tree unchanged, after
    0.5 s;
  - on `go`, the reinstall rolls back ("the host is back as this run found it");
  - then the uninstall removes everything: tree == pristine, profile unloaded, no temp
    left.
- `test_only_its_owner_can_open_the_lock` `:707`
- `test_a_lock_another_user_could_hold_is_refused` `:713`, with three subtests: other-readable
  lock, symlinked lock, group-writable lock directory.
- `test_a_run_that_cannot_take_the_lock_changes_nothing` `:731` (install and uninstall,
  `LOCK_WAIT=1`)
- `test_the_refresh_waits_for_the_lock` `:746`
- `test_a_refresh_that_cannot_take_the_lock_does_not_fail_apt` `:762`
- `test_the_copy_goes_first_when_it_is_the_only_bwrap` `:1011`. It replaces iteration 3's
  `test_a_copy_with_no_bwrap_to_stand_in_for_changes_nothing`, which pinned the rejected
  behaviour.
- `test_no_bwrap_where_the_leaf_looks_is_could_not_probe` `:1185`
- `test_a_trusted_copy_that_is_the_only_bwrap_is_found_and_probed` `:1197`

**Changed this iteration:**

- `test_doctor_and_the_leaf_agree_on_the_bwrap` `:1218`: the state "trusted copy, no other
  bwrap on PATH" now expects the copy.
- `DoctorNestedUserns.setUp` (`:1100-1107`) puts a stand-in `bwrap` first on `PATH`, so no
  doctor cell depends on the host's bubblewrap. `test_probe_passes_ok` `:1140` asserts the
  stand-in.
- `test_real_installed_copy_nests` `:1283` restores the real `PATH`.

**Test infrastructure:**

- `_HOST` adds `LOCK` (`:75`), so every installer cell moves the lock into its temp tree.
- Helpers `_variant` `:380` (rewrites one `NAME=value` line, e.g. `LOCK_WAIT=1`), `_start`,
  `_reap`, `_finish`, `_wait_for` and `_lock_held` (`:388-428`; `fcntl.flock` on the lock
  file, the same `flock(2)` lock util-linux's `flock` takes).

**The optional real cell did not run.** `test_real_installed_copy_nests` is skipped because
`/usr/local/lib/pdca-harness` does not exist on this host: the installer has not been run.
This host has `kernel.apparmor_restrict_unprivileged_userns = 1` and I run as uid 1000. I
did not run the installer with sudo: that host-security change is the human's (brief,
"Supersedes").

## 5. Refuting my own test

**(a) Is the red genuine? Yes, in two ways.**

1. **C4 (`engine/scripts/run-verify.sh`, bundle `patch.diff`):**
   `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
   - Green: `test_doctor` 50 OK; the new file 59 OK (skipped=1).
   - Red (every non-test hunk reverted): `test_doctor` errors=1 (the AttributeError in §3);
     the new file has failures=74 counting subtests, skipped=1.
   - 53 of the 59 cells fail on red. The other six:
     - five are the brief's "nothing changes" guards, which hold on `main` by construction:
       `test_absent_copy_keeps_run_env_none`, `test_bwrap_absent_shows_only_the_bwrap_row`,
       `test_non_linux_has_no_row`, `test_make_install_does_not_call_it` and the premise
       check `test_claude_family_is_the_one_the_rule_applies_to`. Each can still fail if
       the fix overreaches;
     - the sixth is the skipped real cell.
   - The worktree was restored afterwards: `git diff HEAD` is byte-identical to
     `patch.diff`.
2. **Against iteration 3's production code.** The same test file ran (`cd template &&
   PYTHONPATH=src python -m unittest tests.test_leaf_sandbox_install`, the gate's own
   command, under `timeout 600`) against iteration 3's script, `leaves.py`, `doctor.py` and
   `guard.py`. The only test change was letting the absent `LOCK=` line through the
   relocation check. Result: 59 run, failures=14, errors=1, skipped=1. All 15 are this
   iteration's new cells or the changed subtest; every iteration-3 cell passes. The
   messages match the reviewer's findings:
   - C5 launch: `['…/no-bwrap-here'] != ['…/sandbox-bin', '…/no-bwrap-here']` and "the
     spawn got no env of its own";
   - C5 doctor: `MISSING bwrap …` with only the copy, and "the leaf resolves None, not
     …/sandbox-bin/bwrap";
   - the no-`bwrap` cell: the probe row was `OK` where it must be MISSING;
   - T5: "the uninstall did not wait for the reinstall";
   - the lock cells: "the refresh did not wait for the lock", no `LOCK_WAIT=` line, and no
     lock in `--print`.

   With the waits relaxed, iteration-3 code also reproduced the round-3 end state:
   "could not restore …/sandbox-bin/bwrap" and "could not restore
   …/refresh-sandbox-bwrap", with the profile and the hook restored.

**(b) Does the test drive the production path? Yes.**

- The installer cells run the real `install-leaf-sandbox.sh`, and the refresh/hook text it
  writes, under `bash`/`sh`. Only the privileged edges are stubbed: `sudo`, `chown`,
  `install -o/-g`, `apparmor_parser`, the kernel's profile list, and the namespace result.
- The launch cells call the real `leaves._invoke` and capture the env it hands the spawn
  (`_leaf_spawn_env` `:853-872`, stub subprocess `:843`). `_leaf_bwrap` (`:875`) resolves
  `bwrap` on that env as the spawn would.
- The doctor cells run the real `doctor.run(cfg)`. Only the probe's `subprocess.run` is
  faked. Cells that delete `present["bwrap"]` go through the real `_have`, `_leaf_path` and
  `leaves.sandbox_path`.
- Ownership is faked only by patching `os.stat` for the two sandbox paths (`_FakeOwner`
  `:116`), as brief (c) prescribes.

**(c) Does the fixture include the fault? Yes.**

- T5: the repro cell creates the real interleaving: a real reinstall process stopped after
  its writes, and a real `--uninstall` process started meanwhile. The lock cells hold the
  real lock file from another process (Python's `fcntl.flock`).
- C5: the cells build a `PATH` with no other `bwrap` (`no-bwrap-here`). They do not
  "stand in" a system `bwrap` beside the copy, and the agreement cell includes that state.

## 6. Gates and hooks run on the final tree

- **C4:** PASS (above).
- **T2** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 72 pages rendered, link
  audit clean.
- **T3** (`engine/scripts/run-suite.sh`): `root suite OK, driver suite OK`. The root suite
  ran 52 tests and the driver suite 3256 (skipped=3). The root suite includes the
  render-then-slice test, which renders an instance and runs its whole suite with
  `PATH=/usr/bin:/bin`, this file included (`tests/test_render_and_run.py:78-87`).
  - **About an earlier failed T3 run.** It failed on my own scratch, not on the patch.
    - I had set `TMPDIR` inside the worktree. The root tests `copytree` the whole worktree
      (`tests/test_render_and_run.py:43`, `tests/test_render_cli_name.py:63`,
      `tests/test_update_compat.py:95-101`), so one copy landed inside the tree it was
      copying, about 60 levels deep (`RecursionError`).
    - The `.pdca-wt` / `.pdca-` / hooksPath driver failures came from the same `TMPDIR`.
    - I deleted nothing. I moved my scratch under `.cache/__pycache__/do-950/`, which every
      one of those copies skips (`ignore_patterns("__pycache__")`), and re-ran T3 with the
      default `TMPDIR`: green.
- **The target's commit hooks** (`.pre-commit-config.yaml`). It configures no formatter or
  linter, only these:
  - gitleaks 8.21.2 found nothing, run on each touched file as `gitleaks stdin` (the
    staged-blob hook's form) and on the full diff;
  - `forbid-machine-local-files` matches no touched path;
  - no machine-local paths in any added line.
- **Other checks:**
  - `git diff --check` is clean;
  - `bash -n` passes on the script, and `sh -n` on the refresh script that `--print`
    emits;
  - added Python lines are ≤ 100 columns;
  - shellcheck is not installed here, so it did not run.
- CI runs only on `ubuntu-latest`, where `bash`, `sh`, `flock`, `cmp`, `install`, `find`
  and `stat` are all present.

## 7. Residuals and limits

- **A refresh can give up.** If an install or uninstall holds the lock for more than 60 s
  while apt upgrades bubblewrap, the refresh gives up: exit 1, and apt stays green. The
  copy is then stale, the leaf rule refuses it, and doctor shows MISSING until
  `sudo make sandbox-install`. That is fail-closed.
- **The refresh checks the lock less strictly than `take_lock`.** It checks only symlink
  and regular file, not owner or mode. Only root can create the name in `/run`, so this
  matters only if an admin loosens the file's mode. Then any user could stall refreshes,
  which is a fail-closed DoS, as above. The installer refuses such a lock and says why.
- **The lock file stays in `/run` until boot.** That is by design: tmpfs, empty, `0600`
  root. `MANUAL-VERIFICATION.md` step 9 says so.
- **The lock file is the one thing created before validation.** It must exist to be locked,
  and validation must run under the lock. It is not part of the install, and `--print`
  marks it "not installed". The "not needed" and non-root paths exit before `take_lock`
  and create nothing.
- **Two cells use a 0.5 s "still waiting" check** (`:693`, `:754`). On a slow machine that
  check passes trivially. It cannot fail falsely: the outcome assertions after the release
  do not depend on timing, and the fixed code waits up to 60 s.

## 8. NEEDS-HUMAN: brief (f), the real fix by hand (BLOCKING)

Does the installed copy let Claude Code's leaf sandbox start? That needs root, AppArmor with
the userns restriction, and bubblewrap. The brief declares it under External dependencies
as a host property verified by hand, so this is not an undeclared-dependency marker.

`MANUAL-VERIFICATION.md` has the steps:

- doctor MISSING before;
- `--print`;
- `sudo make sandbox-install`, then doctor OK;
- a headless claude leaf's `echo ok` inside its sandbox;
- re-run idempotence;
- optional: a held lock makes an uninstall wait;
- optional: the stale-copy rule;
- uninstall, then MISSING again.

The Outcome and Verdict fields are left for the human.

## 9. Housekeeping

- **Scratch.** All of it is in the gitignored `.cache/` of the worktree:
  - `.cache/__pycache__/do-950/` holds `iter3/` (iteration-3 production code plus the
    current tests, with `iter3-red.log`), `probe/`, `sim/`, and the `tmp/` left by the
    `TMPDIR` run;
  - the gate logs are `.cache/t2-run.log`, `.cache/t3-run.log` and `.cache/c4-run.log`.

  Nothing was deleted; the harness reclaims the worktree.
- **New files** are intent-to-add (`git add -N`) in the worktree, so `git diff HEAD`
  includes them. Nothing is committed.
- **No push, no branch, no PR.**
