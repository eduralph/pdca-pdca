# Build notes: issue 893, iteration 6

The carry brings a continued line up to date with the base. This iteration rebuilds that change on current main.

- **Target:** `eduralph/pdca-harness` @ `main`.
- **Worktree base:** `cce6652` (= `origin/main`).
- **Citations:** `path:line` is on the patched tree unless marked "base" (= `cce6652`).

## 0. What this round does

**The carry-forward.** Iteration 5's carry-forward says: "rebuild on current main: #952 conflicts". PR #952 holds iteration 5's patch, which was built on `43b112c`. Since then main has added:

- #653: a carried branch whose tip moved past its judged PR head is skipped;
- #912: `integrate.Rerun`, a record of the re-run that the run's printed advice prescribes;
- #926: the no-PR hold;
- #782, #911, and the secret guard (#954 and following).

**Where iteration 5's patch conflicts with `cce6652`.** I applied each file of `iteration-v5/patch.diff` separately (`git apply --cached --include=<file>`) to a temporary index of `cce6652`:

- **Applies cleanly:** `merged.py`, `test_flow_continued_line_refresh.py`, `test_flow_merged_prereq_on_line.py`.
- **Conflicts:** `docs/07-crosscutting.md`, `flow.py`, `integrate.py`, `test_stack_squash_merge.py`.

**What this round changes.** It is iteration 5's patch rebased with `git apply --3way`, and the conflicts resolved by hand (§1).

- The design, the two-attempt rule and iteration 5's tests are unchanged.
- One change goes beyond conflict resolution (§2). #912 added state that the refresh's two runs of the bundle passes would otherwise share, so each run now records into its own copy of that state.
- One regression test covers that change.

## 1. Conflict resolutions

### `template/src/pdca_harness/integrate.py`

**Imports (`:81-91`).** The union of both sides. Iteration 5 adds `contextvars` (`:82`), `Counter` (`:88`) and `NamedTuple` (`:91`).

**`fold` signature (`:509-511`).** Main's `rerun` and `moved` parameters, then iteration 5's `refreshed`.

**`fold` docstring.**
- Main's `rerun` (`:660`) and `moved` (`:665`) paragraphs are unchanged.
- Iteration 5's `refreshed` paragraph (`:671-700`) gains two facts:
  - `rerun` is among the results only the standing run reaches, because each run records its stops in a copy (`:683-684`);
  - both runs record the same in `moved` (`:687-688`).

**Main's #653 moved check.**
- On the base it sits in the bundle loop (base `:690-702`). Iteration 5 turned that loop into `passes()`.
- It now sits inside `passes` (`:853-864`). Its comment gains one sentence saying why the two runs agree on it (§2).
- The merge call passes the run's own record: `_merge_published(..., rerun=stops)` (`:865-867`).

**`conflicting` record (`:887-888`).** This is iteration 5's code, unchanged.
- It records a conflict whenever `head is not None` and the exception is a `_Conflict`. Main's version also required `clashes is not None`.
- The change has no effect, because the clash judgement (`:998-999`) still requires `clashes`.

**Unchanged iteration-5 code.**
- `_gone_branch`'s line goes through `_say` (`:2114`), and so does `_take_in_base`'s (`:2416`).
- `_refresh_line` (`:2421`), `_step_failed` (`:2482`), `_left_off` (`:2489`) and `_last_changed` (`:2508`).
- `_undone_paths` / `_owned` with `unread` (`:2649-2710`).

### `template/src/pdca_harness/flow.py`

**`_runnable`.**
- Docstring `:1216-1224`: iteration 5's text.
  - **For the human:** a grep turned up `docs/design/proposals/accepted/0007-moving-main-base-policy.md:119-120`. That accepted proposal says this same docstring "is rewritten to state rules 3 and 4".
  - The brief does not cite that proposal, so I did not read it further and did not edit it (it is an accepted proposal).
  - Whoever implements 0007 will rewrite this sentence again.
- Squash hold, `after` sentence (`:1389-1393`): iteration 5's sentence. #912 rewrote the code after it (`now` / `mine` / `reruns`, and the `stale` and `reruns` delete branches); that code is main's, unchanged.
- `off_line` hold (`:1441-1458`): iteration 5's text.

**`_fold_lines`.** The `refreshed` parameter (`:2001`), its docstring (`:2032-2034`) and the call (`:2046`), added on top of main's `rerun` / `moved`.

**`_carry_finished`.** #912 restructured it into four steps: judge, record the ids to re-issue without, fold, print every line. Iteration 5's hooks now sit in the fold step:
- the `refreshed` set (`:2692`), passed to the fold (`:2698`);
- the red re-gate after a fold that put the base on the line (`:2722-2731`);
- the docstring (`:2539-2546`);
- the dry-run fold (`:2634`).

Main's stop handling is unchanged: the take at `:2742-2745` and the remake at `:2749-2750`.

### `docs/07-crosscutting.md`

- **`:933-937`, the carry paragraph.** Iteration 5's refresh sentence now comes before main's "Only a clean prerequisite is carried:" list. That list keeps main's #926 (no-PR) and #653 ("branch still at that PR head") items.
- **`:973-976`, main's #912 paragraph ("The line they name is the line of the one re-run …").** Iteration 5's replacement of "may continue it and build the dependent without that merge" is applied to main's new wording.
- **`:1091-1096` and `:1143-1221`.** Applied by `--3way` with no manual edit.
- **Left unchanged: `:1130-1131`.** Main's #912 sentence says "nothing checks a line a re-run continues for the merge of a prerequisite whose edge you dropped". It is still true: with the edge dropped no check runs, and the refresh brings in the base but checks nothing. Rewording it would add docs churn without fixing a false claim.

### `template/tests/test_stack_squash_merge.py`

- Iteration 5's hunk at `43b112c` `:1542` (the "hence the step" flip in `test_a_prerequisite_left_unbuilt_keeps_d_off_the_line_only_this_run`) failed: main's #912 tests had moved its context.
- `--3way` placed it unchanged at `:1567-1571`.
- Every other hunk of iteration 5 applied at an offset.

## 2. New: each run of the passes records its stops in a copy of the re-run record (#912)

### Cause

A stop on a gone branch (`_gone_branch`) records into the `Rerun` the fold is given:
- `leave_out`, `drop_on`;
- `stop`, which keeps `said[name]`, the stop's message made from the record as it stands then.

The carry gives the fold `stops`, a copy (`flow.py:2691`). After the fold, it takes a stop only while that id's line still gives the stop's message: `why[name][0] == stops.said[name]` (`flow.py:2742-2745`). At the end it remakes each stop it took (`:2749-2750`).

The refresh runs the passes twice. If both runs record into one record, two things go wrong:
- the run that does not stand can record a stop that no printed line gives;
- the second run remakes a stop the first also made, with the first run's later stops in it.

### The concrete case (the new test)

Setup: an earlier run of `[C, Y, R, D]` left R on the line. Main then squash-merges C and Y after the carry read their PRs. Both runs of the passes therefore stop on C and on Y.

1. The refreshed run records C's stop (made while `without` held only C), then Y's.
2. That run left C and Y off, so the run on the line as found follows. It remakes C's stop from the shared record, which now also holds Y. So `said[C]` no longer equals the refreshed run's skip text for C.
3. Both runs leave C and Y off, so the refreshed run stands.
4. The carry therefore takes Y's stop alone. C's line names the re-run line of the batch without C alone, not the batch without C and Y.

### Fix (`integrate.py`)

- Each run of the passes gets `rerun and rerun.copy()` (`:952-953`, `:969-970`, comment `:946-947`).
- `_Passes.stops` (`:400`) brings each run's copy back.
- The record adopts the copy of the run that stands, through `Rerun.adopt` (`:2227-2231`, called at `:983-984`).
- A fold with no refresh (`:931`), or with the refresh dropped up front (`:944`), records straight into `rerun`, as main does.

**Cost.** About 15 lines in `integrate.py`:
- `adopt`: 5 lines;
- the field and its docstring: 2;
- the adopt call: 2;
- the two copies and the comment: 4;
- the wrapped `return`: 1;
- a docstring clause: 1.

**Alternatives I ruled out.**
- **Snapshot `rerun` before the refreshed run and restore it before the run on the line as found.** This still needs the standing run's record put back when the refreshed run stands. That is the same copy-and-adopt, done in two more places.
- **Leave the record shared and document it.** Then a line names the wrong re-run line, which is the #912 loss itself.

### Why `moved` (#653) stays shared

The check reads only `read` (shared by design, #633) and `pr`.

- Each run's first pass visits every bundle, because `dropped` starts empty in each run.
- A run that raises part-way is always followed by the other run.

So both runs record exactly the entries one run records (`moved[name] = pr[name]`). A copy would add code that changes nothing.

### Test

`test_two_stops_on_a_refreshed_line_name_the_re_run_without_both` (`template/tests/test_stack_squash_merge.py:2473-2495`).

- It sits in `ReissueCarry`, next to main's `test_a_stop_the_carry_keeps_names_no_id_of_a_stop_its_fold_then_lost` (`:2426`).
- It uses only that class's helpers.
- It asserts:
  - the line is the same (same batch);
  - D is built on a tip with main's tip, so the refreshed line stood;
  - C's line and Y's line each name the re-run line of the batch without both (`_assert_names_the_line_to_come`, `:660`).

### Evidence

- **Mutation.** I copied the source to `.scratch/mut/src`, the worktree untouched, and replaced the two `rerun and rerun.copy()` with `rerun`. Across the three modules, 180 tests ran and exactly one failed: this test. C's line said `(for this batch without issue_C: pdca-integration/main-r9783a3956182)`, not `(for this batch without issue_C, issue_Y: pdca-integration/main-ref1376602881)`.
- **On main's unpatched source** (`git archive HEAD template/src`): the test fails at `:2492`. D is built on a line that lacks main's tip, because there is no refresh.
- **C4's red leg:** the test is one of the 13 squash-file failures.

## 3. Existing tests that moved (reconciled by a run)

**Method.**
- I ran main's unmodified copies of the two files (`git show HEAD:`) against the patched source, with the gate's invocation (`cd template && PYTHONPATH=src <venv python> -m unittest …`).
- The copies are in `.scratch/tests_base`. A symlink `.scratch/templates` → `template/templates` is needed because the shared fixture resolves `templates` from its own path. My first try ran without it and every case errored on setup.

**`test_flow_merged_prereq_on_line.py`: 9 run, 2 fail.**

| Base line | Test | Fails at |
|---|---|---|
| `:291` | `test_a_carried_prerequisite_whose_head_is_on_the_line_counts` | `:308`, `assertEqual(tip, old)` |
| `:315` | `test_the_way_out_is_to_delete_the_line_then_re_run` | `:327` |

**`test_stack_squash_merge.py`: 135 run, 12 fail.**

| Base line | Test | Fails at |
|---|---|---|
| `:1307`, `:1310`, `:1313`, `:1316` | the four `test_an_older_line_is_named_for_*` callers of `_assert_older_line_is_named` | the delete step in `_assert_told_to_drop`, `:1143` |
| `:1324` | `test_the_way_out_past_an_older_line_builds_on_the_merge` | `:1143` |
| `:1339` | `test_the_drop_alone_leaves_d_on_the_older_line` | pinned negative, `:1351` |
| `:1507` | `test_the_drop_alone_past_a_line_not_checked_leaves_d_on_it` | `:1519` |
| `:1550` | `test_a_prerequisite_left_unbuilt_keeps_d_off_the_line_only_this_run` | "hence the step", `:1566` |
| `:1655` | `test_the_drop_alone_past_that_line_leaves_d_on_it` | `:1669` |
| `:1672` | `test_a_prerequisite_to_name_past_an_older_line_brings_both_lines_steps` | `:1689` |
| `:1699` | `test_a_bundle_outside_the_re_issued_batch_keeps_its_edge_and_is_told_when_it_runs` | `:1716` |
| `:1868` | `test_a_reverted_merge_is_not_said_to_be_on_the_base_past_an_older_line` | via `:1143` |

**These are the brief's 14 cases.** By name they are the 14 the brief lists and iteration 5 recorded: `43b112c` `:291`, `:315`; `:1286`, `:1289`, `:1292`, `:1295`, `:1303`, `:1318`, `:1486`, `:1529`, `:1572`, `:1589`, `:1616`, `:1778`. I checked each name with `git show 43b112c:`.

**No other case moved.**
- The other 7 and 123 cases pass unchanged, including main's #912, #653 and #926 cases.
- T3 runs every other file unchanged.

**The updated cases on the patched tree.** These are iteration 5's edits:
- prereq file: `:293`, `:319`, and `:338` (`test_deleting_the_line_still_works`);
- squash file: the helper `:1293`, then `:1309`, `:1312`, `:1315`, `:1318`, `:1326`, `:1341`, `:1510`, `:1554`, `:1660`, `:1678`, `:1705`, `:1875`.

## 4. Refute-your-own-test (forced answers)

### (a) Genuine red? Yes.

C4's red leg reverts every production hunk:

| File | Failing | Total |
|---|---|---|
| new file | 31 | 34 |
| `test_flow_merged_prereq_on_line` | 2 | 10 |
| `test_stack_squash_merge` | 13 (the 12 updated cases and the new two-stops test) | 136 |

- All are assertion failures: there are 0 `ERROR:` lines and no `_FailedTest`, so there is no import failure.
- The 3 new-file cases that stay green on the red leg are the ones the brief pins as unchanged, as in iterations 4 and 5:
  - (vi) `test_a_line_that_has_the_base_gets_no_new_commit`;
  - (x) `test_a_re_run_with_no_carry_starts_the_line_fresh_with_no_refresh`;
  - `test_a_line_not_known_to_lack_the_merge_keeps_the_delete_step_alone`.
- §2's change has its own mutation proof: one failure exactly.

### (b) Production path? Yes.

- Every case drives `flow._drive_and_act` → `_carry_finished` → `_fold_lines` → the real `integrate.fold`, on the `StackFoldGit` fixture's real git and bare origin, with only `gh` stubbed.
- In the new test, the stops come from the production `_gone_branch` → `Rerun.stop`, and the carry's own `take` / `again` produce the printed lines.

### (c) Fixture includes the fault? Yes.

- C and Y really are squash-merged on main after the carry read their PRs (`_merged_once(..., folded=False, at="C")`), and their branches are gone. So both runs really stop on both.
- The refreshed run really stands: the test asserts that D's tip has main's tip.
- The mutation shows that a shared record prints the wrong line on this fixture.
- For iteration 5's tests, the fixtures are unchanged. Their (c) evidence is in `iteration-v5/build-notes.md`, "Refute-your-own-test".

## 5. Gates

All runs used the project's gate scripts from the instance root, with `PDCA_WORKTREE` and `PDCA_BUNDLE` set and each under `timeout`, on the final `patch.diff`.

- **C4 `run-verify.sh`: PASS.** Green leg: 34, 10 and 136 OK. The red leg is as in §4(a).
- **T2 `run-docs-check.sh`:** docs lint clean; site render and link audit clean.
- **`run-host-ci.sh`**, run from the worktree: clean.
- **The target CI's own docs checks:**
  - `.github/docs-check/docs_links.py`: 666 relative links in 82 files, 0 broken;
  - `adr_index.py`: 16 ADRs, 0 problems.
- **C5 `run-prod-path.py`:** the added test imports `pdca_harness`.
- **T3 `run-suite.sh`,** re-run on the final tree (`.scratch/T3-final.log`):
  - **root suite:** 52 run, 1 failure (`test_render_then_slice`);
  - **driver suite:** 3613 run, 1 failure, skipped=4.
  - The single driver-suite failure is the one below, and the root suite's failure is that same test inside the project the root suite renders.
  - Every other test passes, including all 180 in the three patched modules.
  - Why I re-ran it: my earlier T3 run started about a minute before my last edit to `test_stack_squash_merge.py`. Its result is the same.

### A T3 failure that main already has: this patch does not cause it

The driver suite has one failure:

`test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, in the `(family='claude', interactive=True)` subtest, at `template/tests/test_leaf_workspace_admission.py:1462`. The assertion is "keys git --version was asked with under another value: ['PATH']".

The root suite's `test_render_then_slice` fails only because the driver suite of the project it renders has this same single failure.

**Evidence that it comes from main:**
- It fails the same way on main's unpatched source (`git archive HEAD template/src` into `.scratch/base`, the same tests).
- It fails in a minimal environment (`env -i HOME=… PATH=/usr/local/bin:/usr/bin:/bin`) on both trees.
- No file of the patch touches leaf admission or publishing.

**Cause: this host has the leaf sandbox installed.** I printed the two values the failing assertion compares (`.scratch/leaf_path_probe.py`, run on main's source in that minimal environment):
- probe PATH: `[<tmp>/git-says-1, /usr/local/bin, /usr/bin, /bin]`;
- leaf PATH: `[/usr/local/lib/pdca-harness/sandbox-bin, <tmp>/git-says-1, /usr/local/bin, /usr/bin, /bin]`.

The leaf's PATH starts with an extra directory:
- `leaves.SANDBOX_BIN_DIR` (`template/src/pdca_harness/leaves.py:607`) is root-owned and present on this host (created Dec 3).
- `leaves._invoke` puts it first on a claude leaf's PATH (`test_leaf_sandbox_install.py:16`).
- The publisher's git probe is asked without it.

So the test fails on any host with the sandbox installed and passes on one without it, as a CI runner would be. The file's last change on main is `303f653` ("give the publisher leaf a no-remote copy of the target").

I did not fix it: it is outside this brief. I also did not raise it as an external dependency: nothing is missing, and the sandbox is meant to be on this host.

**For the human:**
- T3's red here is this host plus main.
- It is worth an issue on main. Either the probe should be asked with the leaf's final PATH, or the test should allow the sandbox directory. `sandbox-bin` holds only `bwrap` (`test_leaf_sandbox_install.py:187-189`), so the probe finds the same git either way.

## 6. Commit-readiness

**What main's commit hooks are.** Main now has `.pre-commit-config.yaml`, a secret guard with two parts:
- a `forbid-machine-local-files` pattern;
- gitleaks, both on the diff and on the staged blobs.

It has no formatter or linter hook. There is no ruff, black, flake8 or mypy config, and CI has no Python lint job.

**Why I did not run `pre-commit` itself.** The guard is activated by `.secret-guard/activate.sh`, which writes into the repository's git directory. That directory is outside the roots I may write to, so I ran the guard's checks directly:
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow`, the staged-blob hook's command, over each of the 7 changed files and over `patch.diff`: no leaks. I used the local gitleaks 8.21.2; the hook pins 8.30.1.
- No path in the patch matches the machine-local pattern.

**Other checks.**
- `git diff HEAD --check` is clean.
- No added line is over 100 columns.
- `AGENTS.md` asks for a DCO sign-off and a conventional subject; publish handles both.

## 7. Size

`patch.diff` is 153,390 bytes, against iteration 5's 148,488 (+4,902).

| File | This round | Iteration 5 | Where the difference comes from |
|---|---|---|---|
| `integrate.py` | +495/−97 | +465/−86 | §2 (about 15 lines); main's #653 block moved into `passes` (about 11 lines, counted on both sides); the docstring sentences on `rerun` and `moved` (3) |
| `test_stack_squash_merge.py` | +78/−44 | +54/−44 | the new 24-line test |
| `flow.py` | +51/−18 | +53/−19 | main's #912 rewrites absorbed some of iteration 5's edits |
| docs | +94/−22 | +97/−25 | same as `flow.py` |

The other three files are byte-for-byte iteration 5's.

## 8. A conflict with the brief, carried over from iteration 5

The brief's Test-file field says not to pin the over-refusal cases it lists as known limits. Iteration 4's carry-forward asked for exactly such a test: main adds a file, then deletes it, and re-run 2 drops the refresh.

`test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` pins it. When #894 moves the cut point past a kept refresh, #894's patch must update that test. See `iteration-v5/build-notes.md` §3.

## 9. Housekeeping

**Scratch files.** All are inside the worktree, in `.scratch/`, untracked and not in `patch.diff`:
- main's copies of the touched files (`integrate.base.py`, `flow.base.py`, `docs.base.md`, `docs.head.md`, `tests_base/`, and `base/template/src` from `git archive`), with the `templates` symlink;
- the patched copies used for citations (`*.patched.*`);
- the mutated source (`mut/`);
- the leaf PATH probe (`leaf_path_probe.py`, `leaf-probe.log`), for §5;
- the temporary indexes (`idx-check`, `idx-v5`);
- the logs: `T3.log`, `T3-final.log`, `C4.log`, `T2.log`, `C5.log`, `host-ci.log`, `moved-*.log`, `mut-rerun.log`, the docs-check logs, `red-fails.txt` and `all-new.txt`.

**Applying the patch.** `patch.diff` (`git diff HEAD`), applied to a clean `cce6652` index, gives each of the 7 files byte for byte.

**Not done.** I deleted nothing. Nothing is committed or pushed, no PR is opened, and none is marked ready.

**Dependencies.** No external dependency was needed beyond the brief's "none": git and python3 (plus the gitleaks already installed, for §6).
