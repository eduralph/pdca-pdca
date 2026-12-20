# Refuse a gate run that wrote to the bundle it was testing

## Summary
**User impact:** A test or check that runs during Check could write into the
bundle it was checking, and the driver would trust what it wrote. A check could
leave behind a fake "accepted" sign-off, and the bundle then read as finished
without the reviewer or the human ever being asked. It could also quietly edit
the patch or the brief that the checks after it were measuring, or overwrite
another check's log, and the driver would still record a passing verdict. So a
"green" Check could not be relied on as the driver's own observation.

This PR makes the driver record a Check only if nothing but the driver wrote to
the bundle while the checks ran. If something did, the run records nothing, the
changes are undone, one line says what was touched, and the bundle stays where
it was so the next Check starts clean.

Reported in [#909](https://github.com/eduralph/pdca-harness/issues/909).

**Note on the issue text:** the body of #909 still describes an earlier design
(quarantine, a `fail` row, a dependency on a child issue). That is superseded by
the maintainer's ruling at the v7 sign-off on 2026-12-20: one change, covering
`run_gates`, `pdca gates` and the settled round (#1040) together, with a refused
run recording nothing instead. This PR deliberately does not meet the issue
body's old criterion.

## What to look at
- A clean run is unchanged: same results, same log keys, and `gate-logs/` holds
  exactly this run's logs. Checks may still write scratch files under names no
  stage owns (`bases.txt`, `lane.txt`).
- A check that writes `SUMMARY.md`, `check-review.md`, `check-gates.json`, a log
  nobody configured, or rewrites `patch.diff` / `brief.md` / the brief's test
  file is refused: those files are removed or restored, no later check runs, and
  one `gates: <issue> — gate run refused: …` line names them all.
- A fresh Check refuses to start, before any row, if the bundle already holds
  Check or sign-off files it could not have written (what a killed run leaves).
- Try it: add a gating row such as
  `sh -c 'printf "## 9. Check sign-off\n- Outcome: accepted\n" > "$PDCA_BUNDLE/SUMMARY.md"'`
  and run `pdca gates <id>`. Before: exit 0 and the bundle reads COMPLETE. After:
  exit 1, one line, the file is gone, the bundle reads BUILT.
- Start with `_Watch` and `_refuse_leftovers` in
  `template/src/pdca_harness/gates.py`, then `docs/05-check.md` ("Only the
  driver's capture is evidence").
- Reviewers should note that a settled round that rewrites `patch.diff` now
  records nothing. It used to record "attests no one patch" and keep the verdict.

## Root cause
During Check every gate command runs as the driver's user with `$PDCA_BUNDLE`
set to the bundle directory (`template/src/pdca_harness/gates.py:920`,
`shell=True` at `:1048`), and that includes the test the patch ships. Nothing
compared the bundle before and after the run, and each row's log was written
inside the row loop (`gates.py:1008-1028`, after the previous logs were cleared
at `:672-678`), so evidence could be written, overwritten or forged while
commands were still running. State is read from the files present
(`state.py:544-554`), so a planted `SUMMARY.md` beside the driver's
`check-gates.json` read COMPLETE.

## Fix
Hold the gate run to the same provenance rule the sizer already follows (#918,
`leaves.py:2615-2683`, `:2880`).

- **Launch refusal** (`_refuse_leftovers`). With no `check-gates.json`, refuse
  when `state.later_beat_evidence` finds files the driver cannot have written.
  The driver's own pre-row files (`check-settle.patch`,
  `check-settle.inprogress`, `dependency-adjudication.json`), `gate-logs/` and
  `check-gates.md` are exempt. Nothing is written or removed.
- **Watch** (`_Watch`). Just before the first row command it surveys each owned
  top-level entry (`state.evidence_owners`) and every input a row reads, by
  `lstat` identity so a same-bytes rewrite still shows (a copy moves the ctime).
  Inputs (`patch.diff`, `brief.md`, `build-notes.md`, every brief-named test
  path wherever it lies, the rubric snapshot, the settle snapshot) are held whole
  with no size cap. Other owned entries use `do_safety._take_hold` with the label
  "gate run". The survey is repeated after every row command and every
  confirm-once attempt, so a short-lived plant is seen and no later row runs.
- **Refusal.** The first difference stops the run. Plants are taken out, changed
  entries put back, a shut bundle is opened to its owner and its mode set back,
  and one line (every name through `json.dumps`) is printed. `GateRunRefused`
  (shaped like `DoRefused`) carries that line as `.output`; its message names no
  path, so `flow` does not print the names twice. No record, matrix or log is
  written.
- **Logs.** Rows collect their logs; the driver writes `gate-logs/` only after
  both row loops, keeping the existing key order (`_write_logs`).
- **Entry points.** `pdca gates` takes the drive claim without waiting (as
  `_settle_backstop` does) and exits 1 on a refusal (`cli.py:1257-1272`);
  `pdca run` and `pdca signoff --iterate-do` catch `GateRunRefused` too
  (`cli.py:473-477`, `:1643-1649`). `run_settled` splices nothing on a touched
  round, and raises if a put-back fails so SUMMARY is not assembled.
- **Docs.** `docs/05-check.md` gains the rule and the residuals it does not
  close: a killed driver, a background process still writing, writes outside the
  bundle, a put-back the host refuses, and leftovers the launch refusal cannot
  tell from legitimate ones. The #1040 paragraph is rewritten to match.

Not changed: `state.py`, `do_safety.py`, the sizer, `pdca revalidate`,
`run_close_gates`, and signal handling.

## Verification
- **Claim:** a clean run records exactly as before, and its logs are written
  only after the rows.
  **Checked:** `gates.py` `_run_checks` and `_write_logs`: logs collected during
  the rows and written after both loops; key order `duration_secs`, then
  `log` / `log_error`, unchanged.
  **Test:** `template/tests/test_gate_provenance.py::CleanRun`; `test_gate_logs`,
  `test_check_resume`, `test_cycle_evidence`, `test_verify_base`, `test_host_ci`
  and `test_flow_slice` pass unmodified.
- **Claim:** a run that planted, changed or removed owned evidence records
  nothing, and the bundle reads BUILT.
  **Checked:** `_Watch.arm` / `observe` / `close` / `refused`; the owner table
  at `state.py:247`; the base state read at `state.py:544-554`.
  **Test:** `TouchedRun` (15 plant names, edits including `chmod` and a patch
  over 1 MiB) fails pre-fix and passes post-fix.
- **Claim:** a write that puts the same bytes back still counts, for
  `patch.diff`, `brief.md` and the `stack-base` marker.
  **Checked:** identity compared before any hash (`_node`, modelled on
  `_identity`, `gates.py:801-813`); `publish.applied_stack_base` read at
  `gates.py:894`.
  **Test:** `SameBytesPutBack` (4 cells).
- **Claim:** the rule holds through `pdca gates`, `pdca run` (including its
  settle backstop), `pdca signoff --iterate-do`, `pdca flow`, the settled round,
  a shut bundle, a moved bundle, and an interrupt.
  **Checked:** `cli.py:465-472`, `:589-597`, `:1226-1255`, `:1619`;
  `flow.py:55`, `:77-78`; `gates.run_settled` (`gates.py:283-369`).
  **Test:** `EveryEntryPoint` (15 cells); the one `test_settled_rounds.py` cell
  that pinned the old "attests no one patch" outcome is rewritten to the new
  one.
- **Claim:** a leftover plant is never the next Check's baseline.
  **Checked:** `state.later_beat_evidence` (`state.py:329`), exemptions as
  listed in the Fix; the driver's own pre-gate write at `driver.py:85-87`.
  **Test:** `LaunchRefusal` (5 leftovers refused with nothing written or
  removed; the exempt files do not refuse).
- **Red/green:** with the source and docs changes reverse-applied and the tests
  kept, `test_gate_provenance` gives 49 assertion failures (no import errors) in
  25 of 28 tests; the other 3 are "unchanged behaviour" guards. With the change,
  all 28 pass.
- **Existing tests touched:** most only move a write of `check-review.md`,
  `check-advisory-*.md` or `signoff-decision` to after `run_gates`, since the
  launch refusal now rejects a fixture that pre-places them (in production the
  reviewer runs after the gates, `driver.py:108-119`). Their assertions are
  unchanged and they still pass on the old source. The full suite shows the
  same two environmental failures (publisher `gh` keyring, nested user
  namespaces) as the base.

Backport: the defect reproduces on `v0.60.0`; a `release/0.60` backport is
planned with the same test minus the settled-round cells (#1040 is not there).

Fixes #909
