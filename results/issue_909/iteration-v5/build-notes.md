# Build notes — issue #909 / gate-run-writes-only-driver-captured-evidence

Target: `eduralph/pdca-harness @ main`, worktree HEAD `9fdec42` (detached). Every `path:line`
below is on the target branch with this patch applied, unless it says "main" (the line before
the patch). Patch files: `docs/05-check.md`, `template/src/pdca_harness/{gates,cli,driver}.py`,
`template/tests/test_settled_rounds.py`, and the new `template/tests/test_gate_provenance.py`.
`patch.diff` applies cleanly to a pristine `git archive 9fdec42` export, and reproduces the six
files byte for byte. I checked that outside any git repo: inside one, `git apply` silently
skips paths outside the cwd, which made my first check hollow.

## What changed, and why

The brief's invariant: a bundle file counts as evidence only if its owning beat wrote it.
The gate run now meets it at every entry point that writes a bundle record. That is
`run_gates` (so Check and `pdca gates <id>`) and `run_settled`. It follows the sizer's flow
(#918, `leaves.py:2615-2634` composition note, `_sizer_hold` `:2659`, `_after_sizer` `:2880`)
and calls the shared `do_safety` helpers with the label `"gate run"`.

1. **Logs are captured in memory and written after the rows** (criterion (a)).
   - `_run_one` used to write `gate-logs/<rule>.log` inside the row loop (main `gates.py:1008-1028`).
   - It now sets `duration_secs` and appends `(row, label, partial(_write_gate_log, …))` to a
     `logs` list (`gates.py:1510-1514`).
   - `_write_logs` (`gates.py:1517`) writes them in row order once every row has run. It also
     sets `log`/`log_error` then, so the key order stays `…, duration_secs, log|log_error`.
   - The #370 "clear the previous run's logs" (main `gates.py:672-678`) moved into
     `_write_logs(clear=True)` with its comment. The settled round passes `clear=False` and
     still keeps `gate-logs/` (`gates.py:382`).
   - `_write_gate_log` is unchanged (main `:1102`).
   - `_rows_on`'s `log_dir` parameter became `logs` (`gates.py:762`). Nothing outside
     `gates.py` passed `log_dir`; I grepped the repo and tests.
2. **The run is held to the provenance rule** (criteria (b), (c), (d)). New section at
   `gates.py:855-1315`:
   - `_launch` (`:968`) builds the listing and hold right before the first row command.
     Inside `_run_checks` that is after `_snapshot_patch` and the verifier pin. Inside
     `run_gates` it is after the stale-snapshot unlink and the marker (main `:235-241`).
   - `_watched`/`_look` (`:1044`/`:1031`) take a cheap listing after each row (see "Beyond
     the brief" below).
   - `_after_rows` (`:1205`) does the comparison, clean-up and ONE line. It mirrors
     `_after_sizer`: sealed/unlisted read first, `leaves._opened_to_owner`,
     `do_safety._scrub_planted`, put back, every name through `json.dumps`, distrust/rerun
     clauses, and an interrupt inside a put-back re-raised after the line.
   - `_rows_held` (`:1188`) is the context manager that ties these together. A row that
     raises, or a `KeyboardInterrupt`, is cleaned up and the line printed, then the original
     exception is re-raised.
3. **Hook points without re-indenting the loops.**
   - `_run_checks` (`gates.py:703-707`) enters the hold on the existing `rows_on` ExitStack
     and rebinds `run = _watched(...)`. The row loop and the `host_ci` loop (main
     `:679-716`) are byte-identical.
   - The ExitStack unwinds LIFO, so the comparison runs while the lane lock is still held,
     and before the lane and overflow tree are released.
   - `_write_logs` runs after the `with` block (`gates.py:746-747`), then the record
     (`_finalize`, unchanged).
   - `run_settled` (`gates.py:359-376`) does the same inside `with tree:`. It catches
     `GateRefused` and returns `None`, so `driver.settle`'s existing `is None → return False`
     (`driver.py:248`) leaves the marker and accept stays refused. No caller change.
4. **`GateRefused`** (`gates.py:881`) is a `RuntimeError` with `.output`, built like
   `DoRefused`. Its message names no path, so `flow._isolate` (`flow.py:72-79`) prints no
   second line naming files, and skips the bundle `left BUILT`. `pdca gates` catches it and
   exits 1 with no traceback (`cli.py:1252-1255`). `driver.py` changes are comments only
   (`:108-110`, `settle` docstring `:242-245`).
5. **Docs** (`docs/05-check.md`):
   - New `#### What a gate run may write` (`:598-658`): the rule, what is held, the
     refusal, `pdca gates` / Pass B / shut-bundle behaviour, and the five accepted residuals
     verbatim from the brief.
   - The #1040 paragraph is rewritten per the brief's Supersedes ruling (`:689-702`): a
     Pass-A row write now refuses the round, both files are put back, and the bundle stays
     BUILT.
   - The `_attests` stderr message no longer says "written while the round's rows ran"
     (`gates.py:751-753`). A row write is refused before that check, so it now fires only
     for a write between the snapshot and the first row.

### The hold's four departures from the sizer (brief "Citations expected")

All four live in `gates.py`. `do_safety._take_hold`, `_do_owned_names` and the builder's and
sizer's behaviour are untouched.

1. **Do's own paths are held and put back.** `_launch` reads `owned` from
   `_do_owned_names` and adds every `_mine` path to `before` (`gates.py:996-997`). It calls
   `_take_hold(d, rest, [], who="gate run")` with `owned=[]`, so `_left_to_do` drops nothing.
2. **No size cap for Do/Plan files.** `_is_input` (`:915`) covers Do's paths (including a
   top-level test path; see review fix below), Plan-owned names, the rubric snapshot,
   `stack-base`, `stack-base-tip` and `check-settle.patch`. Each is read whole by
   `_read_whole` (`:926`), so not via `do_safety._read_held`, which caps at
   `_HOLD_FILE_MAX`. Everything else goes to the capped `_take_hold` (`:1013-1017`).
3. **The brief's test path is put back by its nested path.** `_put_back` (`:1157`) calls
   `do_safety._put_back_entry(d / name, …)` with the nested name, after `_parents_made`
   recreates a parent a row removed. It refuses to write through a parent that is a link
   or a file.
4. **The rubric snapshot is put back.** `_take_hold` skips it (`do_safety.py:679`) and
   `_Hold.settle` never puts it back (`do_safety.py:576`). So the gate run holds it as an
   input, and `_put_back` has no snapshot exclusion.

**Identity, not just content:** `_ids` (`:944`) records mode, inode, size, mtime and ctime
for every node of every listed entry. That is inputs and all other owned entries, directories
included. `_audit` (`:1064`) counts an entry as changed when its fingerprint *or* its ids
differ. No read a row does moves any of these. The full offline suite stays green
(4127 tests), and so do the instance's own gate scripts, which only read the bundle. I
checked `engine/scripts/*.sh`, `run-prod-path.py` and `pdca contribcheck` (`cli.py:1323`)
for bundle writes and found none.

### Beyond the brief: the per-row look (`_look`), and why

The brief's design compares end states. While reviewing, I found a case that rule cannot see
and the invariant forbids. An owned input absent at launch can be planted by one row, read by
a later row, and removed by a third. `stack-base` is the realistic one: it is absent for
every unstacked bundle under the default `[driver].wave_mode = "stack"` (`config.py:411`). A
planted marker becomes the next C4 row's `PDCA_VERIFY_BASE` via `_base_ladder` →
`publish.applied_stack_base`, so red→green is measured against a forged base. The bundle then
ends exactly as it began.

`_look` lists the bundle after each row: one `os.listdir`, plus a lookup of each Do path
that was absent at launch. It records any owned name absent at launch in `launch.seen`.
`_audit` reports one that is gone again as `went`, and the run is refused. It is hooked in by
wrapping `run`, so again no loop changes.

Proof that it binds: with `_look` stubbed to a no-op,
`test_c_a_stack_base_planted_then_removed_still_counts` fails ("the gate run was not
refused"). With it, the cell passes.

What it does not close is a plant+use+remove inside ONE command. That is the command forging
its own input, which no bundle rule can see. For the driver-computed base export it cannot
matter either: `_run_one` computes the export before the command starts. **Flagged for the
human:** this is a small scope addition (~30 lines) the brief did not spell out. It is
justified by the invariant, and the docs mention it (`docs/05-check.md:619-624`).

## Changed existing tests (and why)

Only one existing test changed:
`template/tests/test_settled_rounds.py::SettledRounds::test_d_prime_bytes_that_change_while_the_rows_run_are_attested_by_none`
(`:513`). The brief rules (Supersedes) that a Pass-A round with `patch.diff` written by a row
records no verdict and puts the file back. Its old expectations pinned exactly the superseded
outcome: `patch_sha256: null`, then iterate-do required.

- **SRDA, SRDAB** (Pass A; a write, and a write put back): now the run is refused in pass 1
  (one `gate run refused` line naming `"patch.diff"`), and `patch.diff` is put back. The
  wave's pass 2 then Checks cleanly, settles (`_runs == ["0"]`, `_pending == []`) and offers
  the bundle (`signoff_saw[saw:] == [(d.name, [], False)]`).
- **SRDB** (Pass B): the outcome is unchanged in substance. The rows stay pending, the
  bundle is not offered, and `pdca run` settles it. Now it also asserts the line, that the
  marker is present, and that no manual copy-back is needed, since the edit was put back.
- The old assertion `self.signoff_saw == []` read a list shared across the three subtests.
  It now reads this subtest's slice, because SRDA now legitimately reaches sign-off.

With the fix reverted, all three subtests fail. Everything the brief says must pass
unmodified does: `test_gate_logs`, `test_check_resume`, `test_cycle_evidence`,
`test_verify_base`, `test_host_ci`, `test_flow_slice`, and also `test_gate_confirm`,
`test_overflow`, `test_sizer_provenance`. The sibling cell
`test_d_prime_an_edit_put_back_while_the_settled_rows_run_is_attested_by_none` passes
unmodified, and still binds: the row is now refused, not merely discarded, and its
assertions (rows pending, accept refused, settles on `pdca run`) all still hold.

## The test: `template/tests/test_gate_provenance.py` (20 tests, 47 subtests)

It imports only `cli`, `gates`, `state` and `config` (`Config`, `LeafConfig`,
`_normalize_host_ci`), all on main. `REFUSED` is reached via `getattr`
(`test_gate_provenance.py:46`). The cells map onto the brief:

| Brief | Cells |
|---|---|
| (a) | `ACleanRunIsUnchanged` (`:368`): pass/fail/confirm-once flaky/advisory rows. A probe row proves no log of this run is in the bundle while the rows run; the stale log is gone afterwards; `gate-logs/` = exactly this run's rows; key order ends `duration_secs, log`; unowned `bases.txt`/`lane.txt`/`hostci-cwd` stay. `AHostCiRowLogsAfterBothLoops` (`:410`): real git lane, `host_ci` row sees no log, final logs = configured + `host-ci-0`. |
| (b) | The repro verbatim (`:197`). The forged set, including a newline-bearing name to prove `json.dumps` escaping (`:209`). Each Check/sign-off/Plan/driver plant (`:232`, 17 subtests). Earlier record and logs put back (`:249`). Inputs put back whatever size, including >1 MiB `patch.diff`, deleted `brief.md`, `chmod 000`, nested test file rewritten and its parent `rm -r`'d, `notes.json` 600→644, rubric snapshot, `iteration-v1/`, `sources/` (`:265`). Over-cap entry named and refused (`:294`). |
| (c) | `patch.diff`, `brief.md`, `stack-base` each rewritten, read by a later row (asserted), restored (`:338-345`). The absent `stack-base` planted then removed (`:347`). |
| (d) | `pdca gates` at BUILT (`:463`). `pdca gates` over AWAITING_SIGNOFF with a pinned record, keeping the marker (`:487`). `run_settled` plant and plant+patch (`:505`). `chmod 555`/`000` bundle (`:527`). Read-only non-empty dir (`:548`). Row writes `check-settle.patch` in a deferring round (`:560`). Interrupt / raising row (`:573`). Can't-hold bundle (`:595`). |

## Refutation (forced)

- **(a) Genuine red? Yes.** I saved the production diff, reverted `gates.py`, `cli.py` and
  `driver.py` with `git apply -R`, and ran
  `cd template && PYTHONPATH=src python3 -m unittest -v tests.test_gate_provenance`:
  **Ran 20 tests, FAILED (failures=48), errors=0**. Every cell fails on its own assertion,
  never on import. Examples:
  - "None is not an instance of GateRefusedMissing : the gate run was not refused"
  - "Lists differ: ['T2-advisory.log', 'T3-fail.log', 'T3-flaky.log', 'T3-pass.log'] != ['stale.log']"
    (logs written mid-run)
  - `pdca gates` "0 == 0"
  - `run_settled` returned the spliced record

  This matches the C4 verifier's red leg, which reverts the non-test hunks and keeps
  `template/tests/*`. The rewritten settled cell also fails (3/3 subtests). I restored with
  `git apply`, checked the files with `cmp` against backups, and the cells went green again.
- **(b) Production path? Yes.**
  - The cells call the production entry points `gates.run_gates`, `gates.run_settled` and
    `cli._gates`.
  - Real `sh -c` gate commands are spawned through `progress.run_with_heartbeat`.
  - Real `worktree.for_gate` with a git lane in the `host_ci` cell.
  - Real `publish.applied_stack_base` for the base export.
  - The only patch is `gates._attempt` in the interrupt cell. The wrapper calls the real
    `_attempt` first, so the command really runs and plants, then raises.
- **(c) Fixture includes the fault? Yes.** The fault is a gate command writing the bundle,
  and each refusal cell's configured row performs that write itself: plant, rewrite,
  `chmod`, `rm -r`, `chmod 555`/`000` on the bundle, writing the round's snapshot.
  - Nothing is pre-curated: the bundle is a real BUILT bundle with a nested test path,
    0o640 `patch.diff`, 0o600 `notes.json` and a rubric snapshot.
  - The clean cells include the near-misses: unowned writes, a stale `gate-logs/`, a
    confirm-once re-run and a `host_ci` row. They prove the rule does not fire falsely.

## Suites run (project runner, wrapped in `timeout`)

- Offline driver suite, `cd template && timeout 1500 env PYTHONPATH=src python3 -m unittest
  discover -s tests`: **Ran 4127, failures=1, errors=1, skipped=19**. Both failures are
  pre-existing and environmental. Unmodified main at `9fdec42` gives the same pair (baseline
  run: Ran 4107, failures=1, errors=1):
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    AF_UNIX socket denied by this sandbox.
  - `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests`: nested
    bwrap not permitted here.
- Root suites, `timeout 1200 python3 -m unittest discover -s tests`: Ran 56, OK (skipped=3).
  The `copier` Python module is not importable here; the CLI is.
- Docs: `docs/publishing/tools/lint_docs.py` OK; `render_site.py --check` wrote 79 pages and
  the link audit is OK.
- The pristine `9fdec42` export with `patch.diff` applied runs `test_gate_provenance`,
  `test_settled_rounds` and `test_gate_logs` green (62 tests).

## Commit-readiness

- The repo's commit hooks (`.pre-commit-config.yaml`) are the machine-local-file guard and
  gitleaks. No Python formatter is configured.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` (as the hook runs it) is
  clean on all six files.
- No added line exceeds 100 columns, the code's convention.
- `py_compile` passes, and an AST check finds no unused imports.
- `.claude/*` and `.mcp.json` sandbox placeholders in the worktree, including one under
  `template/src/pdca_harness/.claude`, are untracked and excluded: files were named
  explicitly.
- No commit, push or PR was made.

## Alternatives ruled out (with costs)

- **Explicit `try/except BaseException` around both row loops.** This was my first cut. It
  re-indented main `gates.py:679-716` (38 lines, 3 of them re-wrapped for the 100-column
  limit) plus 10 lines of handler, and duplicated the handler in `run_settled`. The context
  manager costs one line per call site (`gates.py:362`, `:707`) and leaves the loops
  untouched.
- **Reuse `do_safety._Hold.settle` for the put-back.** It hard-skips the rubric snapshot
  (`do_safety.py:576`), which departure (4) must put back, and carries cross-retry
  `stranded` bookkeeping the one-shot gate run does not need. Reusing it would need a
  second snapshot path (~10 lines) on top of the call. `_put_back` is 28 lines (`gates.py:1157-1184`) and mirrors
  `settle`'s semantics (counted back only when the fingerprint matches; an interrupt stops
  the rest and is re-raised after the line).
- **Extend `_take_hold` with uncapped/nested holds.** That edits `do_safety`, which the brief
  puts out of scope ("NOT changed").
- **A full fingerprint audit after every row, instead of `_look`'s listing.** It costs N
  rows × hashing every owned byte (iteration archives run to tens of MB), versus one
  `listdir` per row. End-of-run identity already catches every change to an entry present
  at launch, so only names absent at launch need a per-row look.
- **`run_settled` raising `GateRefused`.** `driver.settle` (`driver.py:248`) would then have
  to catch it, adding 3 lines and a second "not settled" path. Returning `None` reuses its
  existing branch, where the marker stays and accept is refused.

## Known limitations (for the human at sign-off)

- **`pdca run` over a refused Check.** `GateRefused` propagates out of `driver.advance`
  (`driver.py:111`), and `cli._run` does not catch it, so the one line is followed by a
  traceback. `DoRefused` behaves the same today. The brief requires the clean exit only for
  `pdca gates`, and `pdca flow` is clean (`flow._isolate`). Suggested follow-up (P3): catch
  both refusals in `pdca run`.
- **A race inside `_take_hold`.** If an entry turns unreadable between `_launch`'s own
  unreadable pre-check (`gates.py:999-1012`) and `_take_hold`'s capped read, `_take_hold`
  prints its Do-worded line ("leaves: … Do refused: … neither the gate run nor the builder
  was started"). It is converted to `GateRefused`, with no second line. This only happens on
  a race, because the pre-check refuses with the gate wording first.
- **The state named on a refused `chmod 000` bundle.** It is read while the bundle is open
  to its owner, so it gives the files' state (BUILT), not the sizer's "unreadable".
  Deliberate.
- **Cost per gate run.** Two content hashes of every owned entry (launch and end), the
  capped hold (≤ 64 MiB) plus uncapped inputs held in memory, and one `listdir` per row.
  That is the same order as one sizer pass.
- **Accepted residuals** (docs 05 `:646-658`): `SIGKILL` between plant and clean-up; a
  background process writing after the comparison; writes into another bundle; an over-cap
  entry changed, which is named and refused but stays changed; a put-back the host refuses.
  Also a plant+use+remove inside a single command (above).

## Backport note (`release/0.60`, per the brief)

Same fix to `run_gates` / `pdca gates` (hold, audit, refuse, logs after the loops), minus
`run_settled`, the `check-settle.*` inputs and the settled-round cells
(`test_d_a_settled_row…`, `test_d_pdca_gates_over_a_round_awaiting_signoff…`,
`test_d_a_row_that_writes_the_rounds_snapshot…`). On `v0.60.0` the peers live in
`leaves.py`, not `do_safety.py`, so the helper references need re-pointing. Check that
`_rows_on` (#1040) exists there; if not, the hook goes where `_run_checks` builds `run`.
