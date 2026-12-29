# Build notes: issue 1297, every command respects an unfinished beat

Base: `2aaa156` (`main` plus the slices #1294, #1295, #1296 as integrated here). All `path:line`
are in `template/src/pdca_harness/`; "a → b" is the line on the base and the line after the patch.

## The rule, and where it lives

One rule for every command, in `unfinished.py`:

1. **Ask at intake** (`stopped` / `stop_line`, there since #1294). Changes nothing, exit 1.
2. **Judge once more right before a host step that cannot be undone** (`may_act`, new, `:1086`):
   the record is rewritten as it is, which shows that it can go. It stays, as the step can fail.
3. **Settle right before the first write** (`may_write` / `before_write`, there since #1294).
4. **After a host step that is done, write the step's own record whatever the bundle reads by now**
   (`record_step`, new, `:1101`), and say that the step is done and that this file is the driver's.

New helpers: `short` (`:950`, the "(held by the record …)" for another bundle's line), `under`
(`:963`, held bundles under a root, for the base guards), `may_act`, `in_the_way` (`:1095`),
`record_step`, `_after_step` (`:1120`). `settle_all` was split into judging (`_settle_all`,
`964 → 1005`) and wording, because (g) needs the reasons and not the finished sentence, which says
"goes no further". `settle_all`'s output is unchanged. Record format, place, lock and judging are
untouched.

## Changes per file

| File | base → new | What |
|---|---|---|
| `publish.py` | 183 → 189 | intake, before the not-COMPLETE guard; does not settle |
| | 85 → 87, 1822 → 1857 | settle before the texts leaf and before the body is corrected |
| | 466 → 478, 654 → 668 | judge once more before each push (new PR, and onto a PR's branch) |
| | 549 → 562, 674 → 689 | `publish.json` through `record_step`; exit 1 if held by then |
| | 1177 → 1193 | `held_base_refusal(cfg, d, branch)` also asks the disk, in a run and outside |
| | 1583 → 1610, 1612 → 1643 | `host-ci.json`: not written or removed in a held bundle |
| `revert.py` | 37 → 41 | intake |
| | 132 → 134, 166 → 172 | judge once more before the push and before the PR is closed |
| | 152 → 155, 173 → 180 | `revert.json` through `record_step`; the old `_record` (89) is gone |
| `merge.py` | 808 → 822 | intake of one attempt; the state is read first, then the hold |
| | 819 → 835, 865 → 883, 921 → 944, 722 → 724 | each write settles for itself |
| | 763 → 766, 784 → 789 | target base: own hold first; judge before the PR is retargeted |
| | 933 → 957, 1048 → 1076 | judge before the ready-mark and before the merge |
| `cleanup.py` | 443 → 452 | a held bundle's row: nothing asked, planned, closed or written |
| | 153 → 155, 220 → 227 | settle before `notes.json`; asked again before an issue is closed |
| | 667 → 681, 676 → 692 | a record in the way fails the row; a NAMED held one makes it exit 1 |
| `split.py` | 894 → 899, 940 → 950, 1288 → 1307 | accept: intake; settle parent and children together, all or none; judge before the first issue is filed |
| `leaves.py` | 3186 → 3188 | `do_split` settles before its first write |
| | 1784, 7947 → 7950 | comments of the root scans (behaviour comes through `hold.unheld`) |
| `revalidate.py` / `cli.py` | 86 → 89 / 1459 → 1481, 1466 → 1489 | settle before the stamp / intake, and the line |
| `manual_test.py` | 40 → 42 | intake of `try` |
| `record.py` | 56 → 57 | the "excluded" line names the record |
| `waves.py` | 149 → 150, 531 → 534 | an unmet prerequisite that is held is named with its record |
| `cli.py` | 553 → 555 | `init-issue` settles what stood there before, or makes nothing |
| | 674 → 680 | `flow <ids>`: a named held bundle stops the run before the first write |
| | 934 → 945 | `split`, both halves |
| | 1161 → 1178, 1184 → 1205 | `waves`: a named one exits 1, a scan leaves it out |
| `flow.py` | 4004 → 4030, 5704 → 5772 | `unfinished_named`, for the CLI and for `flow_ids` |
| | 1220, 1398 → 1403 | a publish that stopped for a record is not told "run `pdca publish`" |
| | 1824 → 1837, 3746 → 3760 | "not ready" and "left un-terminal" lines name the record |
| | 3859 → 3876, 4099 → 4138, 4727 → 4771 | a split's held child: not adopted, with the line; named as in flight at the end |
| | 5281 → 5338, 5332 → 5389, 5405 → 5464 | a run that stopped at one for its record exits 1; the fold says why it left it out |
| `hold.py` | 587 | `unheld` answers from the disk too; `scheduled` (609) stays the run's own |
| `state.py` | 35 | comment on `HELD` |

Docs: `05-check.md` has the rule in one place ("What commands do with a held bundle"); 08, 10, 11,
ADR-0026, architecture 04/06/08/09/10 and `template/PCDA/quality-cycle/` 03/08 follow the brief's
list. What stays open is stated there: #1289, a write into another bundle, a row that edits the
record, who approved a tick or a decision.

## Decisions worth a look at sign-off

- **`flow 8` when 8 depends on a held 7 that was not named.** In stack mode this refuses to start
  (exit 2, `DependencyGraphError`), as for every unresolved prerequisite today. The line now names
  the record. I did not change the exit code: the rule is older than this issue.
- **`held_base_refusal` takes `cfg` now.** Outside a run nothing else tells which root to look
  under. Both callers are in `publish.py`; no test names the function.
- **The base guards go by the records and by the bundles** (`under`). By the bundles alone the guard
  failed open where `completed/` cannot be listed. By the records alone it misses a root that is
  itself named `completed`, whose records are one level up. If the records cannot be read, every
  bundle there is held, as `found` has it since #1294.
- **`host-ci.json` does not settle the record.** It is no evidence (`state.EVIDENCE_OWNERS`), so the
  record is not of it, and a refusal must leave the record, (e).
- **`cleanup`'s held line is on stdout**, as the text of that bundle's row in the report.
- **`_target_base` asks for the bundle's own hold first** (`merge.py:766`). Once the base guards ask
  the disk, a bundle that is held midway through its own merge attempt would otherwise be named as
  the possible producer of its own base. A test found that in my first version.
- **After (g), the way out can be "delete the record" only.** When the record also covers
  `publish.json`, putting files right cannot release the bundle, as the driver has just written it.
  The line says so.

## Ruled out

- **Settle at intake, once per command** (one line per command instead of steps 2 and 3). Smaller:
  the patch adds 34 lines with such a call; one per command would be about 10. It breaks (e): a
  `publish` that the host refuses would
  have taken the record away while the row still runs. A mutation that does this fails 7 tests.
- **Refuse (g) with the ordinary line and not write the step's record.** Saves `record_step` and
  `_after_step` (about 50 lines). Then a pushed branch or a closed PR is recorded nowhere, and the
  line claims that the command "goes no further".
- **Make `hold.holding()` answer from the disk**, so `held_base_refusal` needs no change (saves about
  15 lines). The end-of-run sweep and the Act check use it too, and the brief keeps it the run's own.
- **A guard in each CLI function only.** `flow`'s merge mode, `flow_ids` and the split's walk do not
  pass there.

## Evidence

**(a) Genuine red? Yes.** The project's C4 runner (`engine/scripts/run-verify.sh`) reverts the
production change and runs the new file: 32 tests, 98 failures (subtests counted), no errors. With the change: 32 tests, OK, 38 s.
Five of the 32 tests stay green without the change, and are meant to:
`the_same_commands_act_on_it_once_the_record_is_deleted` (the control: the same commands do act, so
the refusals are not vacuous), `no_command_removes_or_rewrites_the_record_of_a_live_run` (leg j),
`a_batch_goes_on_without_it_and_its_partners_are_driven` (the CSV part of b, given by #1294),
`one_that_the_run_holds_too_is_named_once_for_the_run_s_own_cause` and
`the_schedule_of_a_run_is_the_run_s_own` (what must not change).
Beyond reverting everything at once, I broke single lines of the change on temporary copies of
`src`: 42 distinct mutations (settle too early, no second look before a step, a record not written,
a name left out, a guard that sees the run only, …). The first pass missed six, so the tests for the
push onto a PR's branch, the fold's reason, a hold after publishing, the un-terminal line, the
library's `flow()` and the schedule were added. After that each of the 42 is caught.

**(b) Production path? Yes.** Every leg runs `python -m pdca_harness.cli` (or a merge attempt through
`merge.merge_wave`) in a new process, on a real git repository with a real `origin`. The base guards
and root scans are called directly, in a run and outside one. Two snippets wrap production code
without replacing it: `GATES` calls `gates.run_gates` on a path, as an archived bundle has no drive
claim, and `KILLED_MEANWHILE` has a second gate run killed at a chosen function, which then runs as
it is. It stands for a gate run the drive claim does not reach. Only the host is a script (`gh`),
as the brief says.

**(c) Fixture includes the fault? Yes.** The driver process gets a real SIGKILL in an open window,
after or before its row planted the accept; the row then goes on by itself and writes. No record is
written by hand. The fixture is imported from `test_unfinished_gate_run.py`.

**Full suites** (`engine/scripts/run-suite.sh`): not green in my session, and not fully run either.
- Driver suite: 4690 tests, 1 error, 1 failure, 23 skipped.
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` ends in `PermissionError`, as my
  sandbox forbids the socket it opens. `test_real_installed_copy_nests` says that the installed
  `bwrap` copy is not one the rule trusts, as seen from inside the sandbox.
- Root suite: 57 tests, 3 errors, `test_render_then_slice`,
  `test_namespaced_cli_name_reaches_every_rendered_command` and `UpdateCompat.setUpClass`. All three
  copy the working tree and cannot read the placeholder files (`.mcp.json`, `.claude/…`) that my
  sandbox puts there. **So the template render and the update check have not been run on this patch
  by me.** Check's T3 row runs them.

None of the five fails in code this patch touches, and the same five failed in the same way in an
earlier run of mine, before the last edits. I did not run the suite on the bare base here. After
this run only one assertion of the new test file was reworded (an `IndexError` on the red leg became
a failure); C4 above is from after that.

**Docs** (`engine/scripts/run-docs-check.sh`): lint clean, site render and link audit clean.
**Host CI parity** (`engine/scripts/run-host-ci.sh`): lint clean, site render and link audit clean.
**Commit hooks**: the target has no formatter, only a secret guard. `gitleaks` over `patch.diff`:
no leaks. `git diff --check`: clean.

No existing assertion was changed, and no existing test file was touched (h). No external dependency
beyond the brief's.
