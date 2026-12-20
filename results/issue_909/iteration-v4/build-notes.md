# Build notes — issue #909, iteration 4 (gate-run-writes-only-driver-captured-evidence)

Target: `eduralph/pdca-harness @ main`, base `9fdec42` (= `origin/main`; #920 is merged at
`b6e1973`, #976 at `fe3775c`). `patch.diff` is the whole change against that base. It
is the iteration-3 patch (`iteration-v3/patch.diff`) plus this iteration's changes.

- It applies cleanly with `git apply` to a fresh `git archive 9fdec42` export, and
  reproduces all 11 worktree files byte for byte.
- 11 files, +2108 / −61.
- Over v3, only three files change: `template/src/pdca_harness/gates.py` (+214 / −54),
  `template/tests/test_evidence_provenance.py` (+282 / −26) and `docs/05-check.md`
  (+31 / −16).

Below, a citation with no qualifier is `path:line` in the patched tree, which is the
target branch plus this patch. "base `:N`" means `9fdec42`.

## STOP-AND-REPORT — unchanged since iterations 1–3

The brief relies on #919's `EVIDENCE_HOLD` marker, quarantine routine and quarantine
record ("this child relies on #919's `EVIDENCE_HOLD` marker, which `state.state` already
honours on the wave base"). None of them exists on the base:

- `state.state` (`template/src/pdca_harness/state.py:506-514`) consults only the
  in-memory `hold.held(d)` (#1127), then `_state` (`:517-554`).
- `grep EVIDENCE_HOLD` over `template/src` finds nothing.

The brief rules out any `state.py` change, and says that if Do finds the marker missing
for a gate-time stuck plant, "it stops and reports rather than editing `state.py`". So I
built on what the base has:

- the hold puts entries back from driver-held bytes;
- it takes plants out with #976's `do_safety._scrub_planted` (base `do_safety.py:336`);
- it keeps what it moves aside under `.pdca-gate-kept-…`;
- its §6 item comes from the run's own record key `bundle_writes`, through
  `gates.bundle_writes_items` (`gates.py:957`) into `assemble.collect_needs_human`
  (`assemble.py:435`). This replaces the #919 quarantine-record feed the brief names,
  which does not exist. That is why `assemble.py` gains code although the brief expected
  none.

**What only a state marker can close (for the human):** a bundle whose planted record,
`patch.diff` **and** bundle directory are all un-movable and un-deletable. Example: a
macOS `chflags uchg` on all three; a gate command running as the bundle's owner can set
that flag. That bundle reads whatever state the gate command gave it. The run still
raises; it deletes nothing it did not see planted; and its one `gates:` line says
"nothing keeps the bundle from reading past BUILT … do NOT trust it" (`gates.py:1494-1497`,
`:1368-1370`; cell `test_evidence_provenance.py:1843`). Docs 05 lists it as not closed
(`docs/05-check.md:667-671`).

On Linux an unprivileged gate command cannot reach this case:
- `chattr +i` needs `CAP_LINUX_IMMUTABLE`;
- the driver restores the modes it needs (`_make_movable`, `gates.py:924`, applied to the
  bundle and to the results dir).

The deferred-findings list already carries "#919's machinery absent on the base"; this
residual belongs to that decision.

## Iteration 3 carry-forward — how each item is addressed

### 1. C5: stay at or before BUILT even when clean-up cannot move the planted record and the patch

v3's cell at `:1756` stubbed `os.rename` for `check-gates.json` and `patch.diff`, and
then *expected CHECKED*, with the planted record still standing. The fix is a ladder of
fallbacks; each step runs only when the step before it failed (`docs/05-check.md:635-649`):

1. **A plant that cannot be moved aside is deleted where it stands.**
   - `_take_out` (`gates.py:1249-1275`) passes each name that `_scrub_planted` / `_keep`
     could not rename to `_delete_planted` (`gates.py:1277-1293`).
   - `_delete_planted` gives the tree its owner bits and runs `rmtree`, or `unlink` for
     a link or file; it never follows a link.
   - The brief's rule is "deletes nothing it did not see planted". Only names the run
     itself saw appear reach `_take_out`: names not in the pre-run listing that are no
     held entry under another name (`gates.py:1062-1068`), plus the earlier run's own
     `gate-logs/` (`_owned_changed`), which base already `rmtree`s every Check
     (base `gates.py:678`).
   - In a run that has already lost something (where everything else is kept), a
     deletion is named apart in the line (`gates.py:1471-1480`).
   - The run has then lost nothing, so it records **its own** verdict. Cell `:1753`
     uses the same stub as v3's cell (rename only). It asserts `overall` `fail` and the
     C4 row `fail`, while the plant wrote `{"overall": "pass", "rows": []}` (`:1715`).
     The CHECKED it sees is therefore the driver's record, not the gate command's.
2. **Record (or planted `SUMMARY.md`) neither movable nor deletable → `patch.diff` and the
   close marker are moved aside → PLANNED.** This is v3's mechanism (`_fail_closed`,
   `gates.py:1380-1417`). Cell `:1774` stubs `unlink` as well.
3. **New: record and patch both pinned → the bundle directory itself is moved aside →
   UNPLANNED.**
   - `_bundle_aside` (`gates.py:1419-1437`) is called from `_fail_closed` at `:1416-1417`.
   - It gives the results dir its owner bits for the rename, then restores the bits it
     had before the run.
   - The path then holds no bundle. `state._state` reads UNPLANNED: no patch, no close
     marker, no brief (`state.py:528-532`).
   - The kept directory is named `.pdca-gate-kept-<bundle>-<hex>` and is never taken
     for a bundle. Every bundle enumeration globs `issue_*` (e.g. `flow.py:5475`,
     `leaves.py:1710`, `cli.py:1059`, `gates.py:193`).
   - UNPLANNED is where nothing runs unattended: the Plan leaf is interactive and never
     enters the sweep or pool (`flow.py:984-985`).
   - The lane lock is a sidecar beside the lane worktree (`worktree.py:923`), and drive
     claims live in their own dir (`drive_claim.py:97`). Moving the bundle strands no
     lock.
   - The `gates:` line names the kept directory and says how to move it back
     (`gates.py:1488-1493`).
   - Cell `:1822` stubs rename and unlink for both files. It asserts: the path is gone;
     UNPLANNED; exactly one kept directory, whose files equal the pre-run inputs, with
     no `SUMMARY.md`; and one line naming it.
4. Everything pinned, the bundle directory included → the residual reported above (cell
   `:1843`).

Why moving `brief.md` aside is not a further step: `_state` asks about `patch.diff` before
it looks at the brief (#481, `state.py:519-528`). With the patch pinned, a missing brief
changes nothing.

### 2. Case-insensitive filesystem: a case-only rename made the hold delete a held entry

The cause: the hold took every listed name it did not know for a plant. APFS and NTFS list
a case-renamed entry under its new spelling while still finding it under the old one. So:

- the fingerprint of `sources` read unchanged, because the lookup found it under the old
  spelling;
- the new spelling `Sources` was taken out by `_scrub_planted`, a rename then a delete,
  which deleted the held directory;
- the run lost nothing, so it went on to record CHECKED.

The fix moves such an entry back instead of taking it out:

- `take` records each held entry's identity, `(st_dev, st_ino)`, in `ids`
  (`gates.py:1024-1026`).
- Before anything is fingerprinted, `restore` calls `_names_back` (`gates.py:1049`,
  `:1072-1096`). For each unknown listed name, `_held_as` (`:1098-1116`) asks whether it
  **is** a held entry the exact listing lacks, in two ways:
  - the identity matches: any rename by a row, on any filesystem;
  - `os.path.samestat` of what the held name finds equals the new entry: a
    case-insensitive (or normalisation-insensitive) alias, which also covers a file a row
    wrote under another spelling of a held name it removed.
- `_rename_back` (`:1118-1143`) moves the entry back through an unowned name, so a
  case-only rename takes effect on any filesystem. It never renames over another entry;
  `_stands` (below) answers "occupied" when it cannot tell.
- `restore` never passes such an entry to `_take_out`, even when it could not be moved
  back (`stays`, `gates.py:1064-1068`). It is then lost and left where it is, together
  with the name it stands at, and the run fails closed.

Cells (`test_evidence_provenance.py`):

- `:2076`: real Linux rows. `mv sources stash && mv patch.diff Patch.diff`, then a C4 row
  reads both. It reads the originals; the inputs are unchanged; `sources` keeps its inode;
  CHECKED; one line; one §6 item.
- `:2102`: the adversary's exact case, emulated. A row renames `patch.diff` by case, C4
  reads it, and the **last** row renames `sources` → `Sources`.
- `:2125`: `mv patch.diff` out of the bundle, then `printf forged > PATCH.DIFF`. It gets its
  name and bytes back.
- `:2144`: a renamed `sources` whose move-back is refused. Expected: left in place and
  intact, lost, BUILT, named.

The emulation `_case_insensitive` (`:2011-2060`) patches the `os` calls the driver makes
for bundle paths. Its fidelity limits are under (c) below.

### 3. Self-review find, fixed this iteration: fail-open existence checks

My own `_delete_planted` used `os.path.lexists`, which returns False on **any** `OSError`.
A stuck plant the driver cannot even `lstat` (EACCES) would have been counted deleted
("appeared and was taken out") while it still stood. Two other checks had the same shape:

- `_past_built` (from v3) used `lexists` too, and `Path.exists()`, which from Python 3.14
  also answers False on EACCES; 3.11–3.13 raise there.
- `_rename_back` used `lexists` to test the target.

A new helper, `_stands` (`gates.py:914-921`), answers "yes" when it cannot tell. It is used
in `_rename_back` (`:1133`), `_delete_planted` (`:1293`) and `_past_built` (`:1444-1446`).

Cell `:1796` binds it. It plants `SUMMARY.md` (an ACCEPTED sign-off) and the record, and
refuses `lstat`, `rename` and `unlink` on `SUMMARY.md`. Expected: an exception, PLANNED,
and the file named lost. Each half reverted alone turns it red:

- `_delete_planted` back on `lexists`: the run records a dict, so it reads COMPLETE once
  the stub lifts;
- `_past_built` back on `lexists`: `'BUILT' != 'PLANNED'`. That BUILT has an accepted
  `SUMMARY.md` standing, which the next Check's record would turn into a sign-off.

## Iteration 1–2 carry-forwards — still fixed

None of the v3 code for these changed this iteration; the cells still pass.

| Item | Where |
|---|---|
| 1 MiB + 1 B: a change to a hash-only entry is lost from then on, even if the bytes come back | `restore`, `gates.py:1050-1053`. Cells `:1571` (over the limit stops the run at the next row), `:1516` (exactly the limit is put back) |
| Replaced bundle directory → moved aside, the original moved back, no record | `_home` / `_back_home`, `gates.py:1162-1228`. Cells `:1593`, `:1623` (link to another bundle never written through), `:1883` |
| Gate authors told about the contract | `template/PCDA/quality-cycle/10-adapting.md`, the `template/pdca.toml.jinja` comment by the `scope = "bundle"` rows, `docs/08-command-reference.md`, `docs/05-check.md:598-672` |
| `"."` (bundle dir replaced): docs and code agree | `docs/05-check.md:650-654`; `_fail_closed` moves the record and patch aside in a directory that is not the held one (`gates.py:1406`) |
| `pdca gates <id>` catches `BundleChanged` → rc 1 (no traceback); same for `run` / `flow` | `cli.py:1252`, `cli.py:471`. Cell `:1665` |
| Fail-closed when listing or a move fails | `_fail_closed` (`gates.py:1380-1417`), `_past_built` (`:1439-1446`). Cells `:1860` (unlistable bundle), `:1904` (unsearchable results dir) |
| An earlier record stays only with its own logs | `_sweep` / `_owned_changed` (`gates.py:1335-1378`). Cells in `AnEarlierRecordStandsOnlyWithItsOwnLogs` (`:1929`) |

## Peer citations on the base (`9fdec42`)

The brief's line numbers come from an older main. On the base:

- `run_gates`: `gates.py:214`; `_finalize` call `:253`.
- `run_gates_dry`: `:524`. It passes no hold (`gates.py:542` patched; cell `:1702` guards
  that a dry re-gate puts nothing back).
- `_run_checks`: `:600`. The stale-log clear is `:672-678`; the patch moves it to just
  before the post-row write, `_write_gate_logs` (`gates.py:1717-1729` patched).
- Configured loop `:679`; `host_ci` loop `:704`; `_rows_on` `:731`.
- `_run_one`: `:901`. `$PDCA_BUNDLE` env `:920`; per-row base read through `_base_ladder`
  `:966`; confirm-once `:983-990`; in-loop `_write_gate_log` call `:1013` (def `:1102`).
- `_attempt`: `:1032`, with `shell=True` at `:1048`.
- `_finalize`: `:1321`.
- `cli._gates`: `cli.py:1226`, with `run_gates` at `:1249`.
- `assemble.collect_needs_human`: `assemble.py:389`.

How the hold is wired in the patch:

- `run_gates` creates it and passes `hold_inputs=hold` (`gates.py:255-259`), then
  `_finalize(…, writes=hold.record())` (`:267`).
- `_run_checks` keeps it only for a bundle run (`:659`).
- `before=hold.before_row` is passed at `:682`. `_run_one` calls it before the first
  attempt (`:1612`) and before the confirm attempt (`:1686`).
- The rows run inside `hold.rows()` (`:786`).
- The record key is set at `:2051`.

## Forced refutation

**(a) Genuine red? — yes.**

- **C4's red leg, simulated.** Base `9fdec42` code, which is this patch's production hunks
  reverted, with the patched test files: 35 of 81 cells in `test_evidence_provenance` fail,
  and no `_FailedTest` (no import failure). Every #909 cell fails, the new ones included.
  - The cells that pass on base are the module's earlier Do-side cells (#976 / #919 /
    #920) and #909's three deliberate guards:
    - `test_a_clean_run_writes_what_the_base_wrote` (byte-equality with base output);
    - `test_guard_a_dry_regate_puts_nothing_back`;
    - `test_guard_the_logs_are_written_while_the_lane_lock_is_held`.
  - The other three modified modules pass on base (`flow_slice` 108, `host_ci` 22,
    `verify_base` 27). Their edits only move probe files out of the bundle.
- **Against the previous attempt (v3 code + this test file): 8 failures.**
  - case-only rename (`'MISSING\n' != original`: C4 read a vanished `patch.diff`, and
    `sources` was deleted);
  - alias (`patch.diff` gone);
  - Linux rename (`BundleChanged` instead of a record);
  - bundle moved aside (the directory is still there, CHECKED);
  - not-to-be-trusted (text);
  - delete-in-place (two subtests);
  - can't-look-at (`_stands`).

  Not red on v3, by design: the stranded-rename cell (`:2144`) and the patch-aside cell
  (`:1774`). Both guard behaviour v3 already had.
- **Targeted mutations of the patched code** each turn exactly their own cell red:
  - `stays` filter removed → `:2144`;
  - alias branch removed → `:2125`;
  - identity branch removed → `:2076`;
  - `_bundle_aside` call removed → `:1822`;
  - `_delete_planted` fallback removed → `:1753` (both subtests);
  - `lexists` back in `_delete_planted` → `:1796`;
  - `lexists` back in `_past_built` → `:1796`.

**(b) Production path? — yes.**

- Every cell runs `gates.run_gates` (`_GateRun._run`, `test_evidence_provenance.py:1312-1318`)
  with real `sh -c` rows under `$PDCA_BUNDLE`, which are real subprocesses on real files.
- Cell `:1665` drives `cli.main(["gates", …])` and `cli.main(["run", …])`.
- Nothing re-implements the hold. Stubs sit only at the OS boundary: `os.rename`,
  `os.unlink`, `os.lstat` and `os.listdir` refuse one exact path with EPERM or EACCES.

**(c) Fixture includes the fault? — yes, with one emulated topology, declared below.**

- The rows really do the harm: real `mv`, real `printf >` plants, real `chmod 0` on the
  results dir (`:1904`).
- The refusals no unprivileged Linux command can produce are injected at the exact call
  and path the driver uses.
- The case-insensitive cells reproduce the adversary's sequence. `_case_insensitive`
  resolves names the way APFS/NTFS do for every `os` call the hold makes:
  - `_fingerprint` uses `os.lstat`, `os.listdir` and `os.readlink`;
  - `_content` and `_read_held` use `os.open` (`do_safety.py:221`, `:527`);
  - `_put_back_file` uses `os.rename` and `os.replace`. Its one builtin `open` is on a
    fresh unique temp name, where case does not matter.
- Emulation limits:
  - The rows see the real case-sensitive directory. That only makes the cells stricter:
    a C4 `cat patch.diff` reports MISSING where a real APFS would read through the alias.
  - "Replace keeps the old spelling" is the adversarial assumption about APFS. The fix
    does not depend on it: `_names_back` restores the spelling explicitly before any
    put-back.
  - No case-insensitive filesystem is available here. There are no user namespaces
    (`unshare -Urm`: "Operation not permitted"), and the only vfat volume is `/boot/efi`,
    mounted read-only. So no real-APFS/NTFS run was possible:

NEEDS-HUMAN external dependency: case-insensitive filesystem (APFS/NTFS) — the case-only-rename and alias cells (`ARenamedEntryIsMovedBackNotTakenOut`, `template/tests/test_evidence_provenance.py:2069-2167`) run on Linux through an `os`-level emulation (`_case_insensitive`, `:2011-2060`), not on a real case-insensitive filesystem; on a Mac (APFS default) run `cd template && PYTHONPATH=src python3 -m unittest -v tests.test_evidence_provenance.ARenamedEntryIsMovedBackNotTakenOut tests.test_evidence_provenance.TheGateRunFailsClosedWhenItsOwnCleanUpFails` — there the rows' `mv patch.diff Patch.diff` / `mv sources Sources` are real case-only renames, and `_inputs` (`:1014`, keyed by the stored spelling via `rglob`) catches a spelling not restored or a held entry deleted.

```toml
[[doctor.checks]]
id    = "case-insensitive-fs"
cmd   = "python3 -c \"import os,tempfile; d=tempfile.mkdtemp(); open(os.path.join(d,'a'),'w').close(); raise SystemExit(0 if os.path.exists(os.path.join(d,'A')) else 1)\""
hint  = "run the case-sensitivity cells on a macOS (APFS) or Windows (NTFS) host, or a case-insensitive volume (e.g. an ext4 directory with `chattr +F` on a casefold-enabled filesystem)"
level = "WARN"
```

## What was run

Every run used the project's runner with a `timeout` (`docs/INTEGRATION.md` §3: from
`template/`, `PYTHONPATH=src python3 -m unittest …`).

- **Brief's module** (`tests.test_evidence_provenance`): 81 OK on Python 3.11, 3.12, 3.13
  and 3.14. CI's `render-check.yml` runs 3.12, and `requires-python` is `>=3.11`.
- **Related modules** (`test_flow_slice`, `test_host_ci`, `test_verify_base`,
  `test_gate_logs`, `test_check_resume`, `test_cycle_evidence`): 194 OK on 3.11, 3.12 and
  3.14. The brief requires `test_gate_logs`, `test_check_resume` and `test_cycle_evidence`
  to pass **unmodified**; they are not in the patch.
- **Full template suite:** 4139 tests. Two failures, both environmental and identical on
  base `9fdec42`:
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: AF_UNIX `socket()` →
    EPERM under the sandbox's seccomp;
  - `test_real_installed_copy_nests`: the host's AppArmor rule for
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`.

  I re-ran it after the `_stands` change: 4140 tests (the new cell included), with the
  same two failures and nothing else.
- **Root suite** (`python3 -m unittest discover -s tests`, the instance venv for copier).
  - In the worktree it errors on the sandbox's unreadable placeholder files (`.mcp.json`,
    `.claude/*`) that `copytree(REPO)` trips over.
  - On a clean copy (`git archive` plus the 11 patched files), 1 failure:
    `test_render_then_slice`. That cell renders the template, which passes, including its
    check that the rendered `pdca.toml` is valid TOML. It then runs the rendered project's
    own 4139 tests, which fail only on the two cases above plus one more environmental
    case: `test_no_pdca_toml_is_clean_error_not_traceback`. The inner run's env has no
    `TMPDIR`, and `/tmp` is read-only here, so `tempfile` falls back to the cwd (the
    rendered project) and finds its `pdca.toml`.
- **T2 docs:** `docs/publishing/tools/lint_docs.py` OK. `render_site.py --check` wrote 79
  pages, link audit OK. The nested numbered list in `docs/05-check.md:639-647` renders as
  an `<ol>` inside its bullet.

## Alternatives ruled out

- **Matching renamed entries by `casefold()`** (the adversary's first suggestion; about 3
  lines in `_held_as`): rejected on correctness, not cost.
  - It misses a rename to an unrelated name (`mv sources stash`), which identity catches.
  - On a case-sensitive filesystem it would take a fresh plant (`rm patch.diff; printf x >
    Patch.diff`) for the held entry.
  - It does not model APFS's normalisation-insensitivity (NFC/NFD), which `samestat` does.

  Identity plus `samestat` asks the filesystem itself whether it is the same entry.
- **Clearing macOS `uchg` / `uappnd` before a move** (`os.lchflags`) would shrink the
  residual on macOS. The code is about 15–20 lines: a `_unpin(p)` helper masking
  `st.st_flags & (UF_IMMUTABLE | UF_APPEND)`, called from `_make_movable`,
  `_delete_planted`, `_keep` and `_bundle_aside`. The test is the cost: on Linux,
  `os.lchflags` does not exist (`mock.patch.object(os, "lchflags", create=True)`),
  `st_flags` must be synthesised into `os.lstat` results, and `rename` / `unlink` must
  honour the fake flag. That emulates flag semantics wholesale and would test the
  emulation more than the driver. It also leaves `schg` (root) open, so a state marker is
  still the only full close. Left to the human, with the STOP-AND-REPORT.
- **Moving `brief.md` aside** as a further fallback: no effect (`state.py:519-528`).
- **Re-creating an empty or brief-only directory at the bundle path after
  `_bundle_aside`:** a brief-only directory reads PLANNED, the one state an unattended
  wave builds from. An empty path already reads UNPLANNED.
- **Copy-then-delete instead of `_delete_planted`** for an un-renamable plant: the delete
  is the same operation that remains, and the copy adds a write into a bundle the driver
  is failing to control. The plant's bytes are a row's output, already captured in its
  gate log if the row printed them.
- **A `state.py` marker:** forbidden by the brief (out of scope), hence the STOP-AND-REPORT.

## Residuals (stated, not closed)

- The everything-pinned bundle (above).
- The brief's accepted three, as docs 05 lists them (`docs/05-check.md:662-672`):
  - a driver killed mid-run;
  - a background writer a row leaves running;
  - a write into a sibling bundle.
- Also listed there: a row that changes something and undoes it before exiting is not
  seen.
- Not addressed: v3 review T1 (ENOSPC at the final record write). An earlier
  `check-gates.json` can be left pointing at the new run's logs. This predates the patch:
  base clears the logs and rewrites them in the loop (base `gates.py:672-678`, `:1013`)
  long before `_finalize` (`:1321`). The patch narrows the window to the post-row write
  (`gates.py:1717-1729` → `_finalize`). It was neither carried forward nor deferred. A
  follow-up could unlink the earlier record before the log write, so a failed write
  leaves BUILT. That changes persistence order, which this slice does not otherwise touch.

## Commit-readiness

- The target's only commit hooks are secret guards (`.pre-commit-config.yaml`):
  `forbid-machine-local-files` (no touched path matches) and gitleaks. I ran
  `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` over each touched file:
  no leaks.
- No formatter or linter is configured (no ruff, black or flake8 config; no lint step in
  `.github/workflows`).
- Hygiene: `git diff --check` clean; every added code line ≤ 100 characters (base files
  reach 101–106); no unused imports; `py_compile` OK. The Markdown lines over 100
  characters follow the docs' one-paragraph-per-line style (base maxima 533–1114).
- The untracked sandbox placeholders (`.claude/*`, `.mcp.json`) are not in the patch.
- No commit, push or PR was made.

Final state: patch, test and docs as shipped. Full template suite 4140 tests, with only the
two environmental failures above, which base shares; brief's module 81/81 on 3.11–3.14.
