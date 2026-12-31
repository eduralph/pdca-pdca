# Build notes: issue 982, a Check leaf the harness cannot confine

Line numbers are on the patched tree unless marked `HEAD:`, which is the target branch at
`02318bc`.

## What was wrong

`_check_leaf_confinement` returned "not confined" for gemini, and for any other family outside the
allowed Claude Code shapes (`HEAD:leaf_confine.py:1313-1318`). `_confine_and_seed` then spawned the
leaf like any other (`HEAD:leaves.py:6528`). Nothing refused it, and nothing in the bundle said so.

## What changed

**The decision** (`template/src/pdca_harness/leaf_confine.py`)
- `:1300` `_posture_reason`: one reading of `[leaves.sandbox] posture_reason`, for the spawn and
  for doctor. Blank or not a string counts as none.
- `:1342-1351` the unconfined branch raises `_LeafUnaccepted` when there is no reason, and
  otherwise returns the confinement with the reason in `accepted` (`:1157`). Today's stderr
  warning still comes first.
- `:944` `_LeafUnaccepted` is a subclass of `_LeafNotSpawned`, so a caller that does not know it
  still refuses. It carries the confinement, so doctor can say what is weaker.
- A claude or codex leaf is refused before this branch, so no reason reaches it.

**The record** (`state.py`, `leaves.py`)
- `state.py:160-166` names it, `:226` archives it on iterate, `:304` makes Check its owner,
  `:363-376` maps an error log to its record and lists the records.
- `leaves.py:6558` `_record_unconfined` is the leaf's `preflight`. `_invoke` calls that right
  before each spawn attempt, and the retry loop already files a refusal raised there (#981).
- `leaves.py:6540` `drop_unconfined_records` clears an earlier Check's records.
  `run_check_leaves` (`:7191-7205`) calls it for a fresh round. If one stays, `_ROUND_REFUSED`
  (`:6537`) refuses every leaf of that round.
- `driver.py:98-102` does the same for a close and a confirmed dependency halt, where no leaf runs.

**What the human sees**
- `assemble.py:463` `unconfined_items`, added in `collect_needs_human` at `:536-537` as a HUMAN
  item with no verdict, like the reviewer-vendor row above it.
- `doctor.py:272-273` keeps the confinement of an unaccepted leaf, `:310` reads the reason as the
  spawn does, `:389-390` adds "and Check will not run it".
- `leaves.py:6817-6819` the placeholder's startup text names the two new causes. The error log's
  header (`:6529`) no longer says "could not confine", which is false for a confined leaf stopped
  by a stale record.
- `config.py:275-279`, `:740-750` comments and the stderr line.

**Docs:** 04 `:892`; 05 `:1088-1089`, `:1248-1259` (the per-family table), `:1297-1298`,
`:1443-1498` (new section), `:1815-1828`; 08 `:474-476`; 09 `:188`; 10 `:167-183`;
11 `:391-411`; `template/pdca.toml.jinja` `:849-851`, `:1030-1036`, `:1045`; architecture 08 `:232`,
`:248-250`, 09 `:67`, 10 `:30`, `:46`.

## Existing tests changed

- `test_driver_slice.py`: `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned`
  (reason set at `:2364`, before its two gemini rows) and
  `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded` (`:2422`). What they pin is
  unchanged.
- `test_leaf_memory_cap.py:87`: the shared fixture has a reason, for the four
  `ArrayFormLeafTables` advisory cells.
- `test_doctor.py`: no change. The three posture tests the brief lists pass as they are.

Before these edits, the 51 test modules that mention the changed code failed in exactly the two
`test_driver_slice.py` tests and the four memory-cap cells, plus the two failures my sandbox causes
(see "Full suite").

## Ruled out

- **Writing the record in `_confine_and_seed`.** The target copy is made between that call and the
  spawn, so a Check that died there would leave a row for a leaf that never started.
- **Passing "this round is refused" as a parameter.** It would change eight signatures
  (`_check_jobs`, `_run_picked_advisory`, `run_advisory_leaves`, `_run_advisory`,
  `_run_advisory_sandboxed`, `run_review`, `_run_review_sandboxed`, `_confine_and_seed`), and
  existing tests stand in for some of them. The context variable is one definition, one read and
  one set/reset, and the pool already copies the context into each job.
- **Raising when a stale record cannot be removed.** The bundle would stay CHECKED, and the resume
  keeps records, so it would spawn leaves beside the stale one.
- **Refusing only the leaf whose record is stuck.** The stuck record may belong to a leaf that is
  no longer configured, and §6 would still show it as this Check's. So the whole round is refused.
- **A row computed from the configuration.** It changes when the configuration does, which
  criterion (c) excludes.

## Known limits

- A leaf whose command is missing has the row too, beside "leaf did not run". The record has to
  come before the spawn, and removing it afterwards could hide a leaf that did run. Docs 05 says so.
- Two advisories with the same id share one record, the last one's, as they already share one
  artifact and one error log.
- An unconfined leaf can reach the bundle, so it could delete its own record. The brief does not
  cover that; bundle provenance is #1289.
- On a normal fresh Check through the driver, a leftover record makes the gate run refuse first
  (`gates._refuse_leftovers`), because Check owns the file. The clearing in `run_check_leaves` is
  the second line, and its test calls that function directly.

## Refuting my own test

`template/tests/test_unconfined_check_leaf.py`, 26 tests.

- **(a) Genuine red? Yes.** The project's C4 wrapper (`run-verify.sh`), given this patch, reported
  "red without the fix, green with it". With the production change reverted, the new test had 72
  failures in 23 of its 26 tests, all assertions, no load error. The other three pass on the base
  as well, since they guard behaviour that must not change: a refused claude or codex leaf stays
  refused with a reason, a stub or a leaf never reached gets nothing, a confined leaf gets no row.
  I also broke the production code in 13 ways, one at a time (a reason accepting a refused claude
  leaf, a confined leaf recorded, a refusal deleting the record, a failed write ignored, and so
  on). The new test caught all 13.
- **(b) Production path? Yes.** Bundles start at BUILT and `driver.run_issue` runs the real Check.
  Only the vendor's CLI is faked, at `progress.run_with_heartbeat`, which receives the final argv
  (`subprocess.run` for the interactive reviewer). The gates are the offline stubs. Two tests call
  `leaves.run_check_leaves` directly, for the reason under "Known limits".
- **(c) Fixture includes the fault? Yes.** The leaves are unconfined ones (gemini, `generic`, a
  custom family) as reviewer and as advisory. The kill is a `KeyboardInterrupt` out of the running
  leaf, and the unwritable and unremovable records are real directories at the record's path.

What it does not show: no real gemini CLI was run.

## Full suite

Run through `run-suite.sh`, before the patch and after. The wrapper reports FAILED for both suites
both times, on this machine, because my own sandbox gets in the way:

- **Driver suite.** Before: 4731 tests, 2 failures. After: 4757 tests, the same 2:
  `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (the sandbox forbids UNIX sockets)
  and `test_real_installed_copy_nests` (the installed `bwrap` copy is not trusted there).
- **Root suite.** Fails after the patch with 3 errors: the sandbox puts unreadable placeholder files
  in the worktree, and these tests copy the whole tree. It failed before the patch too, but I had
  filtered that run's output, so I did not see its errors.

So I ran the affected root tests on temporary copies without the placeholders:

- `test_update_compat.py`: 5 of 5 pass.
- `test_render_cli_name.py`: passes.
- `test_render_and_run.py`: **fails here**. The render succeeds and `pdca.toml` is valid TOML, but
  the rendered project's own suite has 3 failures out of 4757: the two above, and
  `test_no_pdca_toml_is_clean_error_not_traceback`. That one passes in the worktree. The render
  test clears `TMPDIR`, and with `/tmp` read-only Python uses the rendered project as its temp
  directory, where a `pdca.toml` exists.

No failure traces back to this patch, but this machine could not give a clean green for the whole
suite. Check's T3 row, outside this sandbox, should.

Docs check (`run-docs-check.sh`): lint clean, link audit clean. The target's commit hooks are a
file-name rule and gitleaks. No changed file matches the rule, and gitleaks finds nothing in them.
There is no formatter.

## To note on #982 before publish

From the brief's Supersedes, confirmed by the human at Plan on 2026-12-26:

1. Antigravity support is not in this patch. #1097 is the research on that CLI; until it answers,
   antigravity is refused or accepted like any other family.
2. There is no family-level declaration. Confinement is what the harness establishes, so the docs
   table and the spawn's one reading state it, not a key an instance can set.
3. The issue put doctor rows out of scope (#917). That row has landed since and would have become
   false, so its text changed. No row was added.
4. "Taken at its word" is gone from `leaf_confine.py` and docs 05.

The four side findings about custom families are #1290.
