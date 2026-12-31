## Summary
**User impact:** when the combined-code check between two waves of a run fails, the run stops with a fixed sentence that does not say which check failed, on which commit, or why. The check output is not saved anywhere, so there is nothing to investigate afterwards, not even to tell a flaky test from a real failure. The sentence can also blame "a combination" of fixes when only one fix is involved.

This PR keeps that output on disk and makes the message say what failed and where to read it.

Reported in [#1251](https://github.com/eduralph/pdca-harness/issues/1251).

## What to look at
This applies to instances with `[driver].regate_between_waves` turned on. To try it, configure a repo-wide gate that fails (for example `echo why; exit 1`) and run two issues where the second depends on the first. The run stops after the first, as before, and now names:

- the repository and branch, the integration line and the commit tested;
- each gate that failed or reached no verdict, with its evidence line;
- the directory under `process/regate-logs/` holding the full output.

The same facts appear when a later run holds back dependent work because already finished work does not pass on the integration line.

Each non-green re-gate gets a new directory, and old ones are never changed or removed by the driver, so delete them by hand. If nothing could be saved (no gate ran a command, or the directory cannot be written), the message says so and gives the reason. A green re-gate writes nothing.

Two limits remain, both in code shared with the per-issue gate logs:

- gate ids that differ but map to the same file name (`suite/io` and `suite_io`) overwrite each other's log;
- output that is not valid UTF-8 can be captured as empty.

## Root cause
The between-waves re-gate ran its gates without keeping any log, and the caller kept only the overall verdict. The stop message was therefore a fixed string, and the end-of-run sweep removed the worktree.

## Fix
- `gates.run_integration` reads the line and commit before the first gate runs, collects each gate's output, and writes the logs only when the verdict is not `pass`. It uses the existing gate-log writer. The result also carries `commit`, `log_dir` and `log_note`.
- Logs are staged and then moved into place, so a write that fails part-way does not leave a cut-off file among the kept ones. A failure while keeping logs does not change the verdict or the stop.
- `flow.py` builds the wave-stop and hold messages from the same facts. It says "combination" only when two or more fixes are on the failing line. Any other target that was also not green gets its own line.
- Docs: the re-gate paragraph in `docs/07-crosscutting.md`, a new troubleshooting entry, and the "A stopped run" section of the architecture docs.
- Two expected sentences in `test_gates_overall_unverifiable.py` change on purpose, because the old wording claimed a combination for a single fix.

## Verification
Paths are under `template/`, with line numbers as of this change.

| Claim | Where to check | Test in `tests/test_regate_evidence.py` |
|---|---|---|
| Every gate that ran keeps its full output | `src/pdca_harness/gates.py:591-606`, `:625` | `test_a_every_row_that_ran_keeps_its_full_output_under_checks_header` |
| Logs survive the run, and a second run keeps the first one's files | `src/pdca_harness/gates.py:625` onwards | `test_b_a_red_regates_logs_outlive_the_run`, `test_b_a_second_regate_of_the_same_commit_keeps_the_first_ones_files` |
| The stop message names the cause | `src/pdca_harness/flow.py:2667`, `:2718`, `:5598` | `test_c_a_red_regate_is_reported_with_its_cause`, `test_c_a_regate_with_no_verdict_is_reported_the_same_way` |
| The hold message says the same | `src/pdca_harness/flow.py:3435-3436` | `test_d_the_carry_line_says_the_same` |
| One fix is not called a combination | `src/pdca_harness/flow.py:2703` | the `test_e_*` cases |
| Verdicts and green runs are unchanged | `src/pdca_harness/gates.py:598-599`, `:891` | the `test_f_*` cases |

The new tests run real shell gates; the flow cases use real git folds. With the production change reverted, they and the two updated sentence checks fail on assertions (the green and verdict guards, and a few wording cases, pass both ways). With it applied, both test files pass. The root and driver suites and the docs lint, render and link audit also pass.

Fixes #1251
