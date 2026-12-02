# Build notes — issue 950 / leaf-sandbox-installer-for-userns-restricted-hosts (iteration 3)

Target: eduralph/pdca-harness @ main (worktree base `6e3dc01`). Line numbers are on the
patched tree unless marked "base". The brief's cited lines have drifted on main: `run_env`
is at base `leaves.py:672` (brief: `:644`), and the sandbox rows are at base
`doctor.py:751-764` (brief: `:487-497`). `guard.shim_env` is at base `guard.py:40-59`, and
the `bootstrap-tools.sh:1-30` style and the Makefile section at base `Makefile:31-60` are
as the brief cites.

This iteration starts from iteration 2's patch (`iteration-v2/patch.diff`, applied
unchanged to the base) and reworks the parts the round-2 carry-forward rejected. It does
not resubmit any rejected approach. Three are gone: the leaf rule that took any copy with
the right owner and mode however stale; the "any leading `pdca-guard-*` directory" shim
rule; and the restore that reset directory modes and reloaded nothing for a loaded
profile with no file.

## The carry-forward findings, and what changed for each

### C5 (a): doctor must judge availability against the bwrap the leaf will use

Round-2 repro: a trusted copy was the only `bwrap` on the leaf's effective PATH. The leaf
resolved the copy. `doctor`, whose `_have("bwrap")` looks on doctor's own PATH, printed
`MISSING bwrap` and skipped the probe.

The fix is in the leaf rule, not in doctor's lookup. `leaves.sandbox_path`
(`template/src/pdca_harness/leaves.py:663-682`) now puts the copy on PATH only when the
rest of the PATH already resolves a `bwrap` (`:675-676`). The copy replaces the `bwrap`
the leaf would run anyway. It never supplies one where the leaf has none. So "the leaf
has a bwrap" and "doctor's PATH has a bwrap" are the same statement:

- the leaf's PATH differs from doctor's only by `sandbox-bin/`;
- `sandbox-bin/` holds nothing but `bwrap` (`leaves.py:654-657`);
- it is added only in front of a `bwrap` that is already there.

The comment at `doctor.py:801-807` states this. Which `bwrap` the leaf then runs is still
what the probe resolves, through the same `sandbox_path` (`doctor.py:194-195`). That is
iteration 2's code, kept.

Cell: `test_doctor_and_the_leaf_agree_on_the_bwrap`
(`template/tests/test_leaf_sandbox_install.py:1008-1057`). bwrap's presence is NOT faked
here: doctor looks for real on a PATH the cell builds. Across 7 states, doctor's `bwrap`
row is OK exactly when the env the real `_invoke` hands its spawn resolves a `bwrap`, and
the probe runs that same one. The states are: trusted copy; trusted copy with no other
bwrap on PATH (the round-2 repro); stale copy; copy not executable; another command beside
it; user-owned; no copy and no bwrap. On iteration 2's code it fails with
`doctor: MISSING bwrap; the leaf resolves …/sandbox-bin/bwrap`, the reviewer's repro
word for word. Launch-side twin: `test_a_copy_with_no_bwrap_to_stand_in_for_changes_nothing`
(`:843-854`).

Rejected alternatives, with their cost:

- **Doctor's `bwrap` row looks on the leaf's PATH**
  (`shutil.which("bwrap", path=leaves.sandbox_path(PATH))` instead of `_have`). This is
  one changed line, but it breaks unmodified `test_doctor.py` on any host with
  bubblewrap. `SandboxDeps._deps` fakes only `doctor._have` (base `test_doctor.py:288-299`),
  so `test_the_install_hint_names_the_PACKAGE_not_the_binary` (`:329-340`) would get a real
  OK row and lose its `sudo apt install bubblewrap` hint. That would be a second deviation
  from brief (e).
- **`_have(tool) or <copy trusted>`.** Also about one line, but host-dependent: once the
  brief's own leg (f) runs `sudo make sandbox-install` on this host, the same
  `test_doctor.py` cell fails there.

The chosen rule costs 2 lines (`leaves.py:675-676`). It keeps `test_doctor.py`'s fakes in
control on every host.

### C5 (b): PATH precedence is reserved for the actual `gh` guard

Round-2 repro: an unrelated leading directory named `pdca-guard-…` stayed ahead of the
copy. (The base's own `doctor.py:577` makes such a directory for the secret-guard dry run.)

`guard.shim_env` now records each shim directory it puts on a PATH
(`template/src/pdca_harness/guard.py:39-47`, `.add` at `:69`). `sandbox_path` keeps only
those ahead of the copy (`leaves.py:677-680`). Iteration 2's `SHIM_DIR_PREFIX` constant is
gone, and `guard.py:60` is back to the base literal.

Cell: `test_a_directory_named_like_the_shim_does_not_outrank_the_copy` (`:886-898`). A
look-alike `pdca-guard-*` directory holding its own `bwrap` goes behind the copy. The real
shim from the real `guard.shim_env`, put in front of that same look-alike, still comes
first. The existing `test_the_gh_guard_shim_still_comes_first` (`:880-884`) still passes.

Rejected alternatives, with their cost:

- **Recognise a shim by its shape**: a temp dir owned by us, mode 0700, holding one `gh`
  with the shim text. About 10 lines of checks, and any process running as the same user
  can still forge it. The registry costs 7 lines and names exactly the directories the
  guard made.
- **Drop shim-first ordering.** Since `sandbox-bin/` holds only `bwrap`, the order is
  functionally irrelevant. But brief (c) requires "the `gh` guard shim still comes first",
  so this would contradict the brief.

### T5 (a): a failed reinstall keeps prior directory modes

Round-2 repro: safe 0750 directories came back 0755 from a failed reinstall, while the
script said it had restored the host.

The snapshot now records `uid:gid mode` for a directory that already exists
(`install-leaf-sandbox.sh:343-344`). `restore_dir` (`:237-247`) puts both back, or removes
a directory the run made (`:280-281`). `install -d -m 0755` (`:352`) is kept on purpose: a
0750 root directory cannot be traversed by the leaf user, so an install has to set 0755.
Only a failed run undoes it.

Cell: `test_a_failed_reinstall_keeps_the_directory_modes` (`:478-488`).

### T5 (b): preserve the active profile state

Round-2 repro: the profile was loaded and its file was gone. A failed run replaced the
loaded profile, deleted the file it had written, reloaded nothing, and printed "the host is
back as this run found it".

- **Refused before the first write** (`check_paths`, `install-leaf-sandbox.sh:195-199`).
  The message names the fix, `sudo … --uninstall`. That works in this state because
  `unload_profile` feeds the profile text on stdin and needs no file (`:211`).
- **`restore` changes the kernel only when this run did.** `loaded_by_run` is set just
  before the install's `apparmor_parser -r` (`:358`). A run that found the profile loaded
  and loaded nothing itself leaves the kernel alone (`:267-268`). Before, every failed
  re-run reloaded.
- **Reload only a file that actually came back** (`profile_back`, `:260`, `:269-273`).
  Otherwise warn and return non-zero, which is the reviewer's "warn and set ok=1". This is
  belt and braces: after the refusal above, it can only happen if a restore copy fails, or
  if the file vanishes between check and snapshot.

Rejected: **snapshot the kernel's compiled policy** (apparmorfs `…/raw_data`) and reload it
with `apparmor_parser -B`. That depends on apparmorfs details, I cannot test it without
root, and it is unneeded once the state is refused up front. The refusal costs 4 lines and
leaves the host untouched, which is the rubric's "validate before the first write".

Cells:

- `test_a_loaded_profile_without_its_file_is_refused_before_any_write` (`:490-507`): two
  subTests, the check passing and failing. Each has nothing written and no
  `apparmor_parser` call. Then `--uninstall` clears the state and an install succeeds.
- `test_a_failed_first_write_keeps_the_earlier_install` (`:452-460`): now also asserts no
  `apparmor_parser` call.

Residual, documented here and not in the product: if before a run the kernel held a
version that differed from its own file (edited without a reload), and that run then
loaded and failed, the restore reloads the file. That is the same state a reboot gives.

### T5 (c): reject a stale copy that refresh can neither replace nor remove

Round-2 repro: with replacement and deletion both blocked, the hook returned 0 but the old
binary stayed, its profile stayed loaded, the leaf rule still took it, and a probe of it
could pass.

- **The leaf rule rejects it.** `sandbox_bin_dir` (`leaves.py:635-660`) now also requires
  the copy to have the same bytes as `SYSTEM_BWRAP` (`/usr/bin/bwrap`, `leaves.py:607`),
  via `_same_bytes` (`:623-632`, regular files, sizes first). A stale copy, or one whose
  source was removed, is not used, whatever made it stale. Doctor then probes what the leaf
  gets.
- **The refresh withdraws its grant** (`install-leaf-sandbox.sh:86-105`). When the copy can
  neither be refreshed nor removed, including when bubblewrap is gone and the copy cannot
  be deleted, the refresh unloads the profile and removes its file, so the grant does not
  come back at boot. It reports a profile that is still loaded. It still exits 1, and the
  hook's `|| true` (`:115`) keeps apt green.

Cells:

- `test_an_upgrade_the_refresh_can_neither_apply_nor_undo_withdraws_the_grant` and
  `test_a_removal_that_leaves_the_copy_behind_withdraws_the_grant` (`:632-657`).
  `sandbox-bin/` is 0555, so no rename into it and no unlink in it. Each cell checks: the
  hook exits 0, the stale copy is unchanged, the profile is unloaded, its file is gone, and
  the REAL leaf rule, pointed at that fake host, refuses the copy. The rule's acceptance of
  the fresh install is asserted first as the baseline. A second hook run also exits 0.
- `LaunchPath.test_untrusted_copy_changes_nothing` (`:785-836`) gains "the copy is stale"
  and "the system bwrap is gone".

Cost of the byte compare: about 7.6 µs per claude `_invoke` with the copy installed
(2 × 80,424 B, page-cached; `timeit` over 2,000 calls on this host). It is 1.75 µs on a
host without the install, where the first `stat` fails.

Rejected: **refresh-side withdrawal only.** The leaf would keep selecting the outdated
binary, and that selection is what the reviewer flagged. **Leaf-side only** would leave a
stale binary with the grant for every other local user until the human acts. The
withdrawal is 9 lines of the generated script (`:96-104`).

### Round-2 advisory P3: a symlinked `sandbox-bin/` was trusted

`_root_owned_unwritable` now refuses a symlink (`os.path.islink`, `leaves.py:613-614`) for
both the directory and its `bwrap`, so the Python rule refuses what the installer refuses
(`install-leaf-sandbox.sh:178`, `:191`). The brief's `os.stat` ownership fake is unchanged.
`islink` uses `lstat`, which no cell patches. Cells: "sandbox-bin is a symlink" and "the
copy is a symlink" in `test_untrusted_copy_changes_nothing`.

### Also hardened (my own find)

`install -d` creates a missing parent, and a rollback would leave it behind. `check_paths`
now refuses when `/usr/local/lib` is missing (`install-leaf-sandbox.sh:176`). Cell:
`test_a_missing_parent_directory_is_refused` (`:551-554`).

### Deferred finding (held for the human)

The human decides whether changing `test_present_deps_pass` is an acceptable deviation from
brief (e), and I did not decide it for them. I did take the part with no judgment in it: I
dropped `create=True` (`template/tests/test_doctor.py:346-347`), so a renamed probe fails
loudly instead of silently running the real, host-dependent probe. One correction to the
advisory's reasoning: C4's red leg does run `test_doctor.py`. There this cell now errors
(`AttributeError`, no `_nested_userns_probe` on the reverted tree). That is a red, not a
load failure (no `_FailedTest`), so the C4 verdict is unchanged; see below.

## Existing test rewritten (brief (e))

`template/tests/test_doctor.py:342-350` `SandboxDeps::test_present_deps_pass` patches
`doctor._nested_userns_probe` to return OK. Unpatched, the real probe answers for the host:
MISSING here, and "could not probe" on a runner without bwrap. No other `test_doctor.py`
test changed. No test pinned the old `== leaf sandbox ==` row count.

## The tests (`template/tests/test_leaf_sandbox_install.py`, 50 cells)

- **(a) `InstallerPrint`** (`:143-198`) and **(b) `InstallerRefusals`** (`:204-232`) are
  unchanged from iteration 2. They run the unmodified script: `--print` (no root, nothing
  written, no temp file, every file with its contents), a non-root refusal naming `sudo`,
  and the brief's text assertions.
- **(b) `InstallerBehaviour`** (`:284-665`) runs the real script with its five host-path
  lines relocated into a temp tree, each asserted present exactly once. Stubs stand in only
  for root and the kernel. `_tree()` compares the whole fake host, the fake kernel's
  profile list included. There are 8 new or changed cells (above), and
  `test_install_on_a_restricted_host` and `test_the_hook_refreshes_an_upgraded_bwrap` now
  also assert that the real leaf rule takes what the installer leaves.
- **(c) `LaunchPath`** (`:737-905`) runs through the real `leaves._invoke`. Only the spawn
  is stubbed, `os.stat` fakes `st_uid` for the two paths, and `leaves.SYSTEM_BWRAP` points
  at a stand-in. Each cell sets the inherited PATH itself, so no cell depends on the host
  having bubblewrap.
- **(d) `DoctorNestedUserns`** (`:910-1080`): the probe is faked at `subprocess.run`, and
  the agreement cell above is new.
- **(e) `MakefileTargets`**: unchanged.

## Refute-your-own-test (forced)

- **(a) Genuine red? Yes, on two trees.**
  - **Base tree (C4).** I ran `engine/scripts/run-verify.sh`, the project's C4 gate, with
    `PDCA_BUNDLE` and `PDCA_WORKTREE` set. Result: `PDCA-EVIDENCE: C4 PASS — red without
    the fix, green with it`. Green leg: `test_doctor` 50 OK, and the new file 50 OK with 1
    skip (the optional real cell). Red leg: the new file `FAILED (failures=62,
    skipped=1)`, every one an assertion failure with 0 errors. `test_doctor` had
    `errors=1` (the `AttributeError` above). No `_FailedTest`. Log:
    `$PDCA_WORKTREE/.cache/c4-run.log`.
  - **Iteration 2's rejected code.** The new cells also go red there. In the gitignored
    `.cache/iter2/` I placed the base `template/` plus iteration 2's production hunks
    (`git apply --exclude='template/tests/*' --exclude='docs/*'`) and this iteration's
    test files. Run as C4 runs them (`cd template && PYTHONPATH=src python -m unittest
    tests.test_leaf_sandbox_install`, under `timeout`): `FAILED (failures=15,
    skipped=1)`. Every failure is a round-2 finding or my own hardening:
    - **C5:** agreement `[trusted copy, no other bwrap on PATH]`, no bwrap to stand in for,
      look-alike shim;
    - **T5 modes:** 0750 dirs;
    - **T5 profile:** 2 subTests, plus the failed-first-write no-`apparmor_parser` check;
    - **T5 stale:** 2 withdraw cells, "the copy is stale", "the system bwrap is gone",
      agreement `[stale copy]`;
    - **advisory P3:** 2 symlink subTests;
    - **my own:** missing parent.

    `test_doctor` passes on that tree.
- **(b) Production path? Yes.**
  - The installer cells run the real script's bytes with only five assignment lines
    relocated, and (a)/(b) run it unmodified.
  - The launch cells record the `env=` the real `leaves._invoke` hands its real spawn
    shapes.
  - Doctor cells call the real `doctor.run`. The agreement cell compares it with the real
    `_invoke` and the real `shutil.which` lookup.
  - The shim cells use the real `guard.shim_env`. The withdraw and install cells ask the
    real `leaves.sandbox_bin_dir` about the fake host the real script produced.

  Nothing in production is re-implemented in the test.
- **(c) Fixture includes the fault? Yes, as far as an offline test can.** Every round-2
  fault is present as a fixture:
  - the copy as the only bwrap on PATH;
  - a look-alike `pdca-guard-*` directory holding a `bwrap`;
  - 0750 directories under a failing reinstall;
  - a loaded profile whose file is gone;
  - `sandbox-bin/` at 0555 with bubblewrap upgraded, or removed;
  - stale, orphaned and symlinked copies.

  The one fault an offline test cannot hold is the real AppArmor denial and grant. That is
  leg (f) below.
- **Optional real cell:** `test_real_installed_copy_nests` was **skipped**.
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` does not exist on this host: it is not
  installed, and I have no root.

## Gates and hooks run

- **C4:** `engine/scripts/run-verify.sh` → PASS (above). It was re-run on the final
  `patch.diff`.
- **T2:** `engine/scripts/run-docs-check.sh` → `docs lint clean, site render + link audit
  clean` (72 pages). I ran it with `TMPDIR` in the worktree's gitignored `.cache/tmp/`.
- **T3:** `engine/scripts/run-suite.sh` → `PDCA-EVIDENCE: root suite OK, driver suite OK`.
  The root suite ran 52 tests, OK. The full offline driver suite ran 3,247 tests, OK, 3
  skipped; it covers every suite that imports `guard`, `leaves` or `doctor`
  (`test_guard_shim.py`, `test_doctor.py` and the rest). That run came before the last
  test-only edit, a `-> None` annotation on one cell, and the final C4 re-run passed on the
  final `patch.diff`.
- **Commit hooks.** The target's only hooks are the secret guard: gitleaks plus
  forbid-machine-local-files (`.pre-commit-config.yaml`). There is no formatter or linter
  config. I ran `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` over all 9
  changed files, as the staged-blob hook does: all clean. No path matches the
  forbid-machine-local-files pattern.
- **Other checks:** `bash -n` passes on the script, and `sh -n` on the refresh script it
  generates. No added Python line exceeds 100 columns. `shellcheck` is not installed here.
- **Docs:** docs 05 (`docs/05-check.md:995-1034`) covers the refresh's withdrawal, the
  loaded-without-file refusal, restoring modes and the profile, and the trust list (now a
  bullet list with "same bytes as /usr/bin/bwrap" and "stands in only for a bwrap the leaf
  already has"). Docs 08 is unchanged from iteration 2. No config key was added, so docs 09
  and `template/pdca.toml.jinja` are unchanged.

## MANUAL-VERIFICATION (BLOCKING, brief (f))

Brief (f) says "the bundle ships a `MANUAL-VERIFICATION.md` item", so I wrote
`MANUAL-VERIFICATION.md` into the bundle. It uses the instance template's shape, with 8
concrete steps and the reviewer's round-2 headless `echo ok` snippet. Outcome, verdict and
by/date are left blank for the human; no result is claimed. Iterations 1 and 2 shipped no
such file.

NEEDS-HUMAN — by-hand leg (f) needs root, AppArmor and bubblewrap on a restricted host.
The brief's External dependencies already declare it as a host property, so it is not a
missing dependency. Run the steps in `MANUAL-VERIFICATION.md` on this host (Ubuntu 26.04.1,
`apparmor_restrict_unprivileged_userns=1`):

1. Before the install: `pdca doctor` shows MISSING with the install hint.
2. After `sudo make sandbox-install`: OK, and the headless claude leaf's Bash `echo ok`
   succeeds inside its sandbox.
3. After `sudo make sandbox-uninstall`: MISSING again.

## Housekeeping

Everything I wrote outside the bundle is inside the worktree, left for the harness to
reclaim:

- The two new files are intent-to-add (`git add -N`), so `git diff` records the script's
  mode 100755.
- The gitignored `.cache/` holds the gate logs (`c4-run.log`, `t2-run.log`,
  `t3-run.log`), the docs check's `TMPDIR` (`.cache/tmp/`), and the iteration-2 check tree
  (`.cache/iter2/`, a scratch `git init`).

The suites made their usual `tempfile` directories under `/tmp` and removed them.
