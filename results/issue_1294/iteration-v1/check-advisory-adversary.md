# Adversarial review — issue_1294 (advisory)

The core claim stands: I could not make a planted file read as evidence after a killed driver.
I did find two ordinary paths, unaffected before the patch, where a killed gate run that planted
**nothing** now ends in `HELD`. Both were run on the patched and the unpatched tree.

## Findings

- NEEDS-HUMAN [human] — `template/src/pdca_harness/cli.py:1620`, `docs/11-troubleshooting.md:80`: **following the documented accept steps after a killed `pdca gates` holds the bundle.**
  - Steps: a bundle at AWAITING_SIGNOFF, `pdca gates 7` SIGKILLed with nothing planted. `pdca status` still shows AWAITING_SIGNOFF.
    1. `pdca signoff 7 --accept` is refused by C6, which lists the open §6 row. The record stays, as criterion (h) wants.
    2. The human ticks that box in `SUMMARY.md`, as the docs say, and accepts again. The result is exit 1 and `HELD`: "gate rows ran on it … `["SUMMARY.md"] changed`".
    3. Taking the line's first way out ("restore what changed") undoes the tick, so C6 refuses again. Only deleting the record gets out.
  - On the unpatched tree step 2 exits 0 and reads COMPLETE. Criterion (b) says such a bundle resumes through `signoff` as it does today.
  - `test_an_accept_that_c6_lets_through_does_so_too` (`template/tests/test_unfinished_gate_run.py:810`) ticks the boxes *before* the kill, so it misses this order.
  - The same happens when a human edits `brief.md` of a PLANNED bundle after a killed `pdca gates`. ADR-0026 (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:90`) admits that only for a killed Do, "once #1295 is built".
  - Why a human: the record cannot tell the operator's tick from one a surviving row made, so this is a safety trade-off. Either accept it, and have the held line, docs 05/11 and the ADR say that your own edit can be the cause and that deleting the record is then the way out; or change the design, for example by having `status` or the C6 refusal mention the leftover record.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:5416`: **the CSV batch's Plan session starts without settling a leftover record, so what the planner writes is taken for a row's.**
  - Failing case: a PLANNED bundle 7, `pdca gates 7` SIGKILLed with nothing planted, then `pdca flow --from-csv x.csv --no-publish` with a planner that revises `issue_7/brief.md`. The bundle reads `HELD` (`["brief.md"] changed`) and is not driven. On the unpatched tree the same command takes it to COMPLETE.
  - Second case, run on the patched tree only: remove a held bundle, then let the CSV planner author `issue_7` again. The new bundle is held against the old one's record.
  - The two sibling Plan paths are guarded: `flow.py:5592` for listed ids, and `leaves.py:1864` for the single-issue flow. Only `do_plan_batch` with no ids is not.
  - Suggested fix: before that session, remove the leftover records that hold nothing, as is done before a sign-off session, and add a test for this path.

## Notes (no action needed on their own)

- **Test gaps, low severity.** Three mutants pass all 61 new tests:
  - the settling command takes an exclusive lock instead of a shared one (`unfinished.py:391`), although the `_leftover` docstring says why it must be shared;
  - the guard in `sources.clear_resolved_marker` is removed (`sources.py:196`; no new test covers a RESOLVED bundle);
  - the HELD check in `_unpark` is removed (`flow.py:710`).
- **Docs nit.** `docs/09-configuration-reference.md:37` does not list `.unfinished-beats/` under `bundle_root`, while the `process_dir` row below it lists its runtime directories.

## Attempted and not refuted

- **Red→green (C4).** Re-run on scratch copies: 61 of 61 pass with the fix, and 60 of 61 fail without it. The tests for (a), (c), (d) and (e) fail on behaviour (`'COMPLETE' != 'HELD'`, `'BUILT' != 'HELD'`), not on load. They run the real CLI in child processes that are really killed, so this is the production path. Many other red results only say that no record exists on the old tree, so they show the mechanism is absent, not a defect.
- **The lost hold (`os.path.lexists`).** Putting it back in `_absent` (`unfinished.py:114`) alone passes the tests, because the strict path lookup at `unfinished.py:127` catches the same case. With both weakened, the shut-archive test fails, so this is overlap and not a gap.
- **Races.** Seven other mutants were all caught: judging under the lock, re-reading the record, the re-check before replacing it, the settle marker, the dependency verdict, the moved-bundle case and the single-issue Plan guard. 12 gate runs beside a constantly polling reader gave no false refusal.
- **Driver writes that skip the settle step.** I planted clean leftover records at each command entry across the 4458-test suite and traced writes to bundle files. The only unsettled ones came from `split.accept` (`split.py:885`), which the brief leaves to a later slice. Limits: 388 tests fail under this injection, so code after those points was exercised less. From the samples and the write trace I put that down to tests writing bundle files themselves, but I did not check each one. Writes by leaf subprocesses are not traced; the second finding is one of those.
- **T3 suite.** Not re-run as a plain suite; I relied on `gate-logs/T3-suite.log` (62 and 4458 tests, OK).

<!-- pdca:leaf-complete -->
