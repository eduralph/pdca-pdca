# Build notes — #920 do-exit-restores-pre-existing-bundle-inputs (iteration 7)

Target `eduralph/pdca-harness @ main`; base `origin/main` @ `0304352` (`03043522f2e1`). Every
edit was made in `$PDCA_WORKTREE` (`pdca-harness.pdca-wt-l0`, detached at 0304352).
`patch.diff` = `git diff --cached` there; it applies cleanly to `origin/main` (`git apply --cached
--check` against a scratch index read from `origin/main`). Line refs: **`base:N`** = `leaves.py`
on 0304352, **`new:N`** = `leaves.py` with the patch applied, unless another file is named.

Files: `template/src/pdca_harness/leaves.py` (+503/−75), `docs/04-do.md`, new
`template/tests/test_do_input_hold.py` (34 cells), and the one named cell of
`template/tests/test_evidence_provenance.py` (`:703`). There are no changes to `state`,
`drive_claim`, `brief`, `assemble`, `driver`, `gates`, the wrapper `_invoke_leaf_resilient`
(base:837), or #1029's `_put_back` / `_git_redirects` (base:3855 / :3912).

## Path taken: v5's port adopted, with changes

I started from `.scratch/patch-on-1029-fold.diff`, the optional starting point the brief allows.
It applied cleanly to 0304352. I kept its design:
- launch bytes are held in driver memory right after #976's listing;
- a put-back builds a temp beside the entry, then renames it in;
- a directory is held whole or not at all;
- the retry hook lives in `prompt_for`;
- `_RetryHalt` gets past the wrapper.

I changed it where the Iteration 6 carry-forward or the brief (which wins) required. The changes
are listed below. Nothing from v5's notes or results is used as evidence. Every leg was re-run
on 0304352. I did not read `iteration-v6/`.

## Carry-forward (Iteration 6), point by point

### C5: a close marker planted by an earlier attempt must still refuse

**Cause in v5/v6 `_bring_in`.**
- Plants that a retry had taken out (`hold.removed`) were merged into `removed` **before**
  `replaced` was computed.
- `close-disposition` is in `_PAST_PLAN`, so the carried marker counted as "replaced by the
  staged `patch.diff`" of the clean last attempt.
- `hold.removed` was not a refusal trigger on its own.
- Result: copy-in ran and the bundle reached BUILT. The marker is driver-owned
  (`state.py:247`).

**Fix** (new:3469-3478).
- `replaced` and `unstaged` are computed from the exiting attempt's own plants only
  (new:3469).
- The carried ones are appended afterwards (new:3476), so the line still names them.
- `hold.removed` now refuses on its own (new:3477).
- The failed-builder line merges them the same way (new:3544).

**Test.** `test_do_input_hold.py:773`
`test_a_close_marker_attempt_one_planted_still_refuses_after_a_clean_retry`.
- It runs the real wrapper (`patch="_invoke"`).
- Attempt 1 writes `close-disposition`, then raises a transient `LeafError`.
- It asserts:
  - both spawns found no marker (`[False, False]`: the retry was spawned, and the marker had
    been taken out before it);
  - `DoRefused`, PLANNED, and nothing copied in;
  - the marker is gone;
  - one line names it as "taken out".
- On v5's code it fails with `DoRefused not raised`, which is the BUILT outcome.

### T5: keep the path to the builder's version when a put-back fails

**Cause in v5/v6 `_swap_in`.**
- When the rename of the held copy failed **and** moving the builder's version back failed,
  that version sat under a random `.pdca-removing-…` name that no line mentioned.
- The entry itself was missing.

**Fix.**
- `_swap_in` (new:2914-2939) records the aside in `stranded` when the held copy never went in
  and the builder's version cannot be moved back (new:2929-2934).
- `_Hold.settle` keeps the aside per entry (new:3098-3100).
- `_put_back_said` names it (new:3207-3210): `to put "sources" back, the builder's version of it
  was moved to ".pdca-removing-…" in the bundle and could not be moved back: it is there now, so
  move it back to "sources" by hand`. The entry is also named "could NOT be put back".
- If the held copy did go in and an interrupt landed just after, the aside is only what it
  replaced, so it is deleted (new:2935-2936). The entry then counts as put back once it reads as
  the listing says.

**Test.** `test_do_input_hold.py:638-679`.
- `os.replace` and `os.rename` raise `OSError(5)`, but only when moving one of the driver's own
  `.pdca-…` entries onto that one bundle path. This works under root too.
- Two subtests: `sources/` (a directory), and `notes.json` after the builder turned it into a
  directory.
- It asserts:
  - refused and PLANNED;
  - exactly one `.pdca-` entry is left, holding the builder's version byte for byte;
  - that entry's json-quoted name is in the one line, next to "not put back".
- On v5's code both subtests fail (the aside is left but not named). On base they fail because
  nothing is put back (`0 != 1 … []`).

### Interrupt inside a put-back (brief Case: "KeyboardInterrupt lands inside a directory put-back")

**Cause in v5.** A `KeyboardInterrupt` from inside `_put_back_*` went straight out of `settle`.
`_clean_after_builder` suppresses only `Exception` (base:3138-3155), so the interrupt escaped
before any line was printed and the entry was never named.

**Fix.**
- `settle` catches it (new:3088-3093) and keeps it in `hold.stopped`.
- It names that entry: put back only if it reads as the listing, otherwise "not put back" with
  the builder's version in place (from `_swap_in`'s rollback). Every later entry is named
  "not put back".
- Each caller re-raises the interrupt after the one line is out: `hold.raise_stopped()` at
  new:4615, 4625, 4637, 4657 and 4668. These are the `_RetryHalt`, own-`OSError`,
  `BaseException`, copy-in and failed-builder paths.

**Tests.** `test_do_input_hold.py:577-635`.
- Interrupt before the held tree is in, after a builder that was itself stopped and after one
  that exited 0. It asserts `sources/` is the builder's version (never missing), the entry is
  named "not put back", `KeyboardInterrupt` is raised, PLANNED, and no temp is left.
- Interrupt just after the held tree went in. It asserts the entry is counted as put back and
  no temp is left.
- v5 fails 3 subtests here.

### T3: Windows, and the full-suite reds

**Windows.** There is no native Windows Python 3.11 or 3.12 on this host, so this is a
NEEDS-HUMAN (below). What Linux does exercise is
`test_files_and_trees_are_put_back_where_there_is_no_os_fchmod` (`test_do_input_hold.py:544`):
- it deletes `os.fchmod` for the run;
- it puts back `notes.json` at `0o600` and a `sources/` tree with a `0o750` subdirectory and
  `\r\n` + `\x1a` (Ctrl-Z) bytes;
- it asserts both the bytes and the modes.

The code side:
- `_give_mode` falls back to `os.chmod` when there is no `os.fchmod` (new:2942-2949).
- The held reads use `O_BINARY` (new:3040), and so does #976's `_content` hash (new:2733).
- Writes use `open(…, "xb")`, which is binary everywhere.

**The full-suite reds named in the carry-forward.** I re-ran the T3 runner
(`engine/scripts/run-suite.sh`) on the patched tree:
- **Driver suite**: 3401 tests, 1 failure, `skipped=2`.
- **Root suite**: 52 tests, 1 failure.
- Both failures are the same test,
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`template/tests/test_leaf_workspace_admission.py:1462`, `['PATH'] != []`). It fails once
  directly, and once inside the rendered project's suite that `test_render_then_slice` runs.
- **The same test fails on untouched base 0304352** (a `git archive origin/main` export, run
  as `tests.test_leaf_workspace_admission`: `FAILED (failures=1)`, `['PATH'] != []`). It
  compares the publisher's environment with this host's `PATH`; this slice does not touch it.
- `test_leaf_sandbox_install` (`:1299`, the bubblewrap trust check) **passes** on this host,
  both on base and with the fix.

## (b) How the driver's refusal gets past the wrapper's `except Exception` (base:919)

- `prompt_for` (new:4569-4572) calls `hold.before_retry(…)` for attempt N ≥ 2. When that
  returns False, it raises `_RetryHalt(attempt)`.
- `_RetryHalt` subclasses **`BaseException`** (new:2630).
- `prompt(attempt)` is evaluated inside the wrapper's `try` (base:900-901), so the halt passes
  the `except Exception` at base:919 untouched. No record is appended, the loop is left, and the
  settle write after the loop (`_replace_record(…, state.settled_record(…))`) never runs.
- `build.error.log` keeps only attempt 1's **unsettled** flushed record (#540), so
  `state.leaf_ran_and_failed` reads False.
- The inner `finally` still runs #1029's `_after_builder` check.
- `_do_build_command`'s `except _RetryHalt` (new:4597-4616) then:
  - runs the one clean-up (`_after_builder_line`);
  - drops the output directory `only_if_empty=True`, as the other refusal paths do;
  - raises `DoRefused` through `_refuse`, which prints the **one** line.
- `_clean_after_builder` does not run on this path, so there is no second line.
- The wrapper is not changed for its other callers: the diff has no hunk in
  `_invoke_leaf_resilient`.

Asserted by `test_do_input_hold.py:729` (put-back fails before the retry) and `:794` (a Check
file planted by attempt 1). Each checks:
- spawn count 1;
- `DoRefused`, not `LeafError`;
- `state.leaf_ran_and_failed(build.error.log)` is False;
- exactly one line naming the entry as not put back;
- the empty output directory is gone.

Also `:1068` (the bundle cannot be listed before the retry).

## Where the brief overrode v5

1. **64 MiB order, file by file** (`_take_hold`, new:3135-3187). v5 counted each top-level
   entry's whole size at once and skipped the files of a directory it could not hold whole.
   The brief's order is:
   - `brief.md`, then the other top-level files by name;
   - then each directory by name, with its files in sorted relative-path order (new:3158-3175);
   - over-1-MiB files never count;
   - the first file that would cross 64 MiB is fingerprint-only, and so is every entry after it;
   - only **then** does any directory with a fingerprint-only descendant, or a link or FIFO,
     become fingerprint-only as a whole.

   So the regular files of a directory that holds a FIFO still count toward the total. The
   order never comes from `os.listdir`: names are sorted, and the cell runs with `os.listdir`
   both as-is and reversed. Test: `:834`.
2. **Root-independent failure conditions.**
   - "Unreadable at launch" comes from a path-scoped `PermissionError` out of a wrapped `os.open`
     (`:946`: call count 0, PLANNED, path named, for a top-level file and for a file under
     `sources/`).
   - "Put-back fails" comes from a path-scoped `os.replace` / `os.rename` wrapper (`:984`,
     `:729`, `:643`, `:1087`).
   - The mode-000 variant (`:968`), the read-only bundle (`:1014`) and the unlistable-bundle
     class (`:1030`) use the base's `geteuid` guard.
3. **Whole-or-nothing directory matrix** (`:869`): `sources` and `iteration-v1` × (a file over
   1 MiB, a link, a FIFO) × (a held child rewritten, the whole directory swapped for a
   symlink). It asserts the entry is exactly as the builder left it (the symlink stays a
   symlink), named not put back, refused, PLANNED, and no temp is left.

## Why #1029's `_put_back` (base:3855) does not fit this contract

- **It catches only `Exception` (base:3876).** A `KeyboardInterrupt` mid-swap gets no
  rollback.
- **It can leave the path missing.** When a directory is there (or `want is None`), it renames
  `p` aside and **deletes the aside** (base:3866-3872) before `os.replace(tmp, p)` (base:3874).
  A failure or interrupt between those two steps leaves the path missing, and the builder's
  version is already gone. This is the v4 `_swap_in` hazard the brief forbids.
- **It restores no mode.** The temp is created with the umask mode, so `notes.json` at `0o600`
  would come back at `0o664`/`0o644`.
- **It writes no tree.** It handles one file or nothing (`want: bytes | None`), so it cannot
  rebuild `sources/` or `iteration-v*/`.

So the new writer is `_put_back_file` (new:2952), next to `_put_back_tree` (new:2976). Both use
`_swap_in` (new:2914) and the temp prefix `.pdca-put-back-` (new:2608). Neither shadows
`_put_back`, and #1029's code is byte-identical.

## Red → green evidence

**C4 gate.** I ran it locally through the project's runner, on the final patch:
```
PDCA_BUNDLE=… PDCA_WORKTREE=… PDCA_BRIEF_BASE=origin/main ./engine/scripts/run-verify.sh
```
- Green leg: `test_do_input_hold` Ran 34, OK; `test_evidence_provenance` Ran 48, OK.
- Red leg (production hunks reverted with `git apply -R`, tests kept):
  - `test_do_input_hold`: `FAILED (failures=37)`, across 28 of the 34 cells;
  - `test_evidence_provenance`: `FAILED (failures=1)`, the updated `:703` cell;
  - **0 `ERROR:`, 0 `_FailedTest`**, so every red is an assertion failure, never an import
    error.
- Verdict: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- **`skipped=0`**: this host runs as uid 1000, so no root guard fired.

**The binding red legs the brief names all fail on base as assertions:**

| Leg | Cell | Failure on base |
|---|---|---|
| Forged clearing | `:386` | `{"items": ["the retry case …"]} != {"items": []}` |
| Real-wrapper `brief.md` retry | `:698` | attempt 2 spawned on attempt 1's rewrite |
| Failing put-back before a retry | `:729` | `2 != 1 : attempt 2 was spawned on a brief that was not put back` |
| Unreadable at launch | `:946` | `DoRefused not raised` (builder started) |
| `sources/` swapped for a symlink | `:485` | `sources is still a link` |

**Six cells are green on both legs, by design.** Base never puts anything back, so a cell that
only forbids over-claiming cannot go red there. They guard against a fix that claims too much:
- clean builder (`:329`);
- a directory that cannot be held whole (`:869`);
- a link whose target changed (`:913`, mirrors the unchanged #976 cell `:727`);
- a failing put-back named as not put back (`:984`);
- a put-back counts only once it reads as the listing (`:994`);
- a read-only bundle (`:1014`).

**Against v5's `leaves.py`** (the rejected approach) with these tests, exactly the
carry-forward cells fail, 6 subtests in all:
- close marker: 1;
- stranded aside not named: 2;
- interrupt not named: 3.

## Refutation of my own test, all answered yes

- **(a) Genuine red?** Yes. With the production hunks reverted (the C4 red leg above), 37
  subtests fail in the new module and the updated #976 cell fails. All are `AssertionError`s,
  with 0 errors and 0 load failures. Quoted from the red-leg log:
  - `attempt 2 was spawned on attempt 1's rewrite`;
  - `sources is still a link`;
  - `notes.json stayed as the builder left it`;
  - `DoRefused not raised`.
- **(b) Production path?** Yes.
  - Every cell drives `driver.advance(d, cfg)` from PLANNED with a command-mode builder,
    through the real `_do_build_command` → `_take_hold` → `_bring_in` / `_clean_after_builder`.
  - Single-attempt cells replace only `leaves._invoke_leaf_resilient`, the builder spawn.
  - Every retry cell (`:698`, `:708`, `:729`, `:751`, `:773`, `:794`, `:1068`) replaces only
    `leaves._invoke`. The real `_invoke_leaf_resilient` runs, calls the real `prompt_for`, and
    retries on a real transient `LeafError(1, …, produced=False)`.
  - Failure injection wraps `os.open` / `os.replace` / `os.rename` for one bundle path. No
    put-back code is mocked, and nothing re-implements it.
- **(c) Fixture includes the fault?** Yes. The fake builder really changes the bundle on disk:
  - it appends the finding to `plan-advisory-cleared.json`;
  - it rewrites `brief.md` and `loop-telemetry.json`;
  - it deletes the advisory and archive files;
  - it renames `sources` and puts a symlink in its place;
  - it writes the close marker.

  The other faults are real too:
  - the I/O error is raised at the real rename the put-back makes;
  - the interrupt is a real `KeyboardInterrupt` raised inside the real `os.replace` of the
    held tree;
  - the unlistable bundle is a real `chmod` of the bundle (which is why that cell skips under
    root).

  None of the faults is curated out.

## (d) No regression

- `test_check_resume`, `test_gate_logs`, `test_cycle_evidence`, `test_builder_sandbox`,
  `test_builder_retry` and `test_build_error_log` are unmodified versus `origin/main`
  (`git diff --quiet`).
- Run together with `test_evidence_provenance` and `test_do_input_hold`: Ran 199, **OK**, no
  skips.
- They also pass inside the full driver suite. Its only red is the pre-existing PATH test
  above.
- Stub mode, `_do_close`, `_git_redirects` and `_put_back` have no hunk.

## Other gates I ran

- **T2** `engine/scripts/run-docs-check.sh`: `docs lint clean, site render + link audit clean`
  (72 pages).
- **C5** `run-prod-path.py`: `1 added driver-suite test(s) import the production package
  'pdca_harness'`.

**Commit-ready.**
- I staged the 4 files in the worktree index and ran the target's own
  `pre-commit run --files …`. The pinned gitleaks rev `83d9cd68` (v8.30.1) came from the
  pre-commit cache.
- Results:
  - `Detect hardcoded secrets` Passed;
  - `Detect hardcoded secrets (staged blobs…)` Passed;
  - `forbid-machine-local-files` Skipped (no matching file).
- The target configures no Python formatter or linter (none in `.pre-commit-config.yaml`,
  `pyproject.toml` or `.github/workflows/`).
- No added line is longer than 100 columns. All three modules `py_compile`, and there are no
  unused imports.
- `docs/04-do.md` has no frontmatter and is outside `docs/design/`, so `docs-immutability.yml`
  does not apply.

## Docs 04 (`docs/04-do.md`, §"Where the builder writes, and what holds Do back")

- base:544-547 → the put-back bullet (new 04-do.md:546-552).
- New retry paragraph (:558-566), which also says a close marker planted by an earlier attempt
  still refuses.
- Limits paragraph (:568-582): the exact 64 MiB order, whole-or-nothing directories, the
  builder's version left in place, and a failed put-back's line saying where that version is.
- base:583-586 is repointed to #1038 (:613-616).
- The second-Ctrl-C sentence (:621-625) now says an interrupted put-back leaves the entry put
  back or as the builder left it, never missing, and that the line names it.
- base:596-598 is rewritten as the "past the limits" residual (:634-637).
- The other residuals are kept: driver killed, background process, unlistable or unwritable
  bundle, other bundles (#1038).

## Alternatives considered and rejected, with cost

1. **Raise `DoRefused` from `prompt_for`.** This is 0 extra lines, but the wrapper's
   `except Exception` (base:919) records it as a settled leaf failure. `_do_build_command`
   would then print a second line (base:4212/:4239) and re-raise a `LeafError`, which breaks
   all of (b)'s required outcomes.
2. **Add a halt hook or parameter to `_invoke_leaf_resilient`.** This is about 10 lines in the
   wrapper, plus a settlement rule other callers would have to reason about. The brief forbids
   changing the wrapper for its other callers. `_RetryHalt(BaseException)` needs 0 wrapper
   lines.
3. **Keep the held copy (`.pdca-put-back-…`) beside a stranded aside**, so the launch version
   could also be moved in by hand. This is about +8 lines: skip the temp delete in
   `_put_back_file`/`_put_back_tree` when `stranded` grew, keep a second name in `_Hold`, and
   add a clause to `_put_back_said`. It also leaves a second unowned entry in the bundle. Not
   taken: the brief's rule is "builder's version in place, named", T5 asks for the path to the
   **builder's** directory, and `:643` pins one leftover. The human may still want it.
4. **Atomic directory exchange (`renameat2(RENAME_EXCHANGE)`)** would close the aside window
   entirely. It is Linux-only, not in `os` (it needs ctypes, about 40 lines plus a fallback),
   and absent on Windows and macOS. Those still need the aside path, so the hazard would only
   move.
5. **Byte-restore `rubric-snapshot.md`.** Ruled out by human ruling 2: it keeps #976's
   take-out-and-regenerate (`_is_snapshot`, new:2896, is excluded from the hold and from
   `before_retry`).

## Notes for the human at sign-off

- The new test also imports `autoiterate` and `signoff`, which are on the base. The brief's list
  (`driver`, `state`, `leaves`, `assemble`) is about importing only base modules. Both are
  needed to assert the protected readers: `autoiterate.count` / `deferred` (`autoiterate.py:73`,
  `:82`) and `signoff.open_needs_human` (§6 and the C6 guard). The red leg loaded with 0
  `_FailedTest`.
- `_take_hold` reads up to 64 MiB of the bundle into memory per Do, plus up to 1 MiB per file
  read. That is by design (the brief's "Memory only").
- An entry past the limits is named once, at the Do that changed it. A later re-run does not
  flag it again. This is the residual docs 04 names.

## NEEDS-HUMAN

NEEDS-HUMAN external dependency: windows-python-3.11 — native Windows Python 3.11–3.12 put-back is unverified: modes kept with `os.chmod` because there is no `os.fchmod`, `O_BINARY` reads, `os.rename` of a directory that another process holds open, and symlink cells that need the symlink privilege. On Linux these were only simulated (`os.fchmod` deleted; CRLF/Ctrl-Z bytes). The target's CI is ubuntu-only, so no native-Windows run of `template/tests/test_do_input_hold.py` could be produced.

```toml
[[doctor.checks]]
id    = "windows-python-3.11"
cmd   = "py.exe -3.11 -c \"import os, sys; sys.exit(0 if sys.platform == 'win32' and not hasattr(os, 'fchmod') else 1)\""
hint  = "run template/tests/test_do_input_hold.py on native Windows with Python 3.11 or 3.12 (a Windows host or VM with the py launcher, or a windows-latest CI job): cd template && set PYTHONPATH=src && py -3.11 -m unittest tests.test_do_input_hold"
level = "WARN"
```

How to validate it by hand:
1. On Windows with Python 3.11 or 3.12, from `template/`, run
   `set PYTHONPATH=src && py -3.11 -m unittest tests.test_do_input_hold tests.test_evidence_provenance`.
2. Expect OK.
3. Without Developer Mode or admin, the symlink cells (`:485`, `:708`, `:869`, `:913`) may
   ERROR on `os.symlink`. That is a fixture limit, not a put-back defect.

NEEDS-HUMAN ordering (from the brief's Ordering note; not build work). #1030 carries
`Depends on: 1029`, not `920`, so nothing yet orders #1030–#1032 after #920. Adding
`Depends on: 920` to #1030's brief is the human's call. Until then, drive #920 on its own before
any of them.
