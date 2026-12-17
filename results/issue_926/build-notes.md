# Build notes — issue #926 (no-pr-hold), iteration 6

## What this round had to do

The iteration-5 carry-forward has one item: "Rebuild on a base that holds 912: both change
template/src/pdca_harness/flow.py, and 926's branch did not merge onto the line after 912 (wave 3
fold stopped). Conflicts with: 912 is now declared." Round 4's production fix was judged sound,
and round 5's three items passed review with no patch defect established. So this round changes
no behaviour. It puts the same fix onto 912, and the test file is byte-identical to
`iteration-v5/test_flow_no_pr_hold.py`.

## The two bases, and why the patch has to apply to both

- **`665fae3`** (`pdca-integrate: issue_911`: main 43b112c + #671 + #782 + #865 + #911). This is
  the commit the driver detached this Do's lane at. It is the bundle's `stack-base` marker
  (`pdca-integration/main-r779a4b382b38`, unchanged since Nov 30) and its `stack-base-tip`. The
  Check gate rebuilds the lane from that same ref (no fetch on the warm path), then applies
  `patch.diff` with a plain `git apply` from an empty object store, so there is no 3-way fallback.
  If it does not apply, the gate fails closed. See instance `src/pdca_harness/worktree.py:775`
  (`_target` reads the marker), `:943-1054` (`rebuild_for_gate`, the refusal at `:1044-1052`)
  and `:501-510` (`_apply`). In stack mode, publish cuts the PR branch from the recorded tip
  (instance `src/pdca_harness/publish.py:966-976`, `return wave_tip, True` at `:975`).
- **`b7a71ce`**: issue_912's commit, "Name the re-run's line in every squash-merge recovery step",
  whose parent is `665fae3`. Its diff equals `results/issue_912/patch.diff` (1273 changed lines,
  identical). It is what the wave-3 fold put on the line, so the line after 912 has
  `b7a71ce`'s tree.

The worktree I was given does not hold 912. If I built only on `b7a71ce` (a plain rebase), this
run's C4 would fail closed when the patch does not apply onto `665fae3` (shown below). If I built
only on `665fae3` the way v5 did, the fold would stop again. The rebuilt branch is the same
`665fae3` + patch, but now it folds. A later `pdca flow` that re-plans waves with the new
`Conflicts with: 912` rewrites 926's marker to a line tip that holds 912
(`_point_at_integration`, instance `src/pdca_harness/flow.py:1908-1928`, write at `:1926`).
Publish and the host-CI parity row then apply `patch.diff` there. So the one `patch.diff` must
apply, with plain `git apply`, to both `665fae3` and `665fae3` + 912, and it does.

Paths in this file: **T1** is `665fae3` + `patch.diff`, the tree this run's gates rebuild (tree
`bf69465`). **T2** is `b7a71ce` + `patch.diff`, the base that holds 912 (tree `63d125e`). Bare
`path:line` cites are T1.

## The failure, reproduced

`git merge-tree --write-tree` of the line after 912 (a commit `665fae3` + `b7a71ce` with
`b7a71ce`'s tree) against v5's branch (`665fae3` + `iteration-v5/patch.diff`) exits 1 with a
conflict in `template/src/pdca_harness/flow.py`. `git apply --3way` of v5's patch onto
`b7a71ce` shows the two conflict regions. Both are one keyword:

1. `_carry_finished`'s signature. 912 added `rerun: integrate.Rerun | None = None` after
   `finished_heads` (T2 `flow.py:2470`). v5 added `no_pr: Collection[str] = frozenset()` in the
   same place.
2. Its one call, in `_drive_and_act`. 912 appended `rerun=rerun` to the call's last line (T2
   `flow.py:4291`). v5 appended `no_pr=(…)` to the same line.

`docs/07-crosscutting.md` merged cleanly: v5's paragraphs and 912's do not touch.

## What changed against iteration 5

**Code.** Both keywords are kept. `no_pr` moved to the first keyword-only slot of
`_carry_finished` (`flow.py:2381`; T2 `:2466`) and to the first keyword of its one call
(`flow.py:4151-4152`; T2 `:4288-4289`). That call is the only caller (grep of `template/src` and
`template/tests`), and it passes keywords. So the order changes nothing at run time. I chose the
position so the added lines are one unchanged line away from 912's edited ones (`batch: …` in
the signature, `batch=run_batch, …` in the call). That is what lets git's merge and a plain
`git apply` treat the two changes as separate. Apart from these two places, T1 equals v5's
tree. `git diff <665fae3 + v5 patch> T1` is those two hunks, 4 lines moved.

**How 926 sits in 912's `_carry_finished`** (T2, read after the merge, not just diffed). 912 split
the carry into four steps: judge, record re-issue-withouts, fold, print. v5's guard landed in
step 1, the judge loop (T2 `flow.py:2579-2581`): `if d.name in no_pr: why[d.name] =
(_NO_PR_CARRY, "no_pr"); continue`, the same place it sat in the old single loop
(`flow.py:2476`). The rest follows from 912's own steps:
- `_cascade_not_clean` (T2 `:2593`) sees the id in `why`, so a finished id built on it is not
  clean either.
- Step 2 records only `squashed` / `squashed_drop` hints (T2 `:2608`), so a no-PR id does not
  change the re-run that 912's `Rerun` prescribes. Its step is "take the step that line gives,
  then re-issue" with the same batch.
- Step 3 folds only `clean` ids (T2 `:2617`).
- Step 4 prints its line through `_CARRY_HINTS["no_pr"]` (T2 `:2679`, hint at `:2122`). The hint
  has no `{…}` fields, so 912's new `next_line=` argument does not touch it.

In `_drive_and_act` the carry gets both `rerun=rerun` (912, T2 `:4284`) and `no_pr`. Nothing
else in the two patches touches the same function. 912's other `flow.py` edits are in
`_runnable`, `_bundle_bases` and `_fold_lines`, plus two new helpers (`_rerun_puts_on_line`,
`_rerun_how`). Its other files (`integrate.py`, `test_stack_squash_merge.py`) are not in this
patch. `_drive_and_act`'s other 912 edits only pass `rerun=` on to `_runnable`, `_bundle_bases`
and the in-run `_fold_lines`, none of which this patch edits.

**`patch.diff` format: three hunks with trimmed trailing context.** `git diff 665fae3 T1` with
the default 3 lines of context gives three hunks whose last context line is a line 912 rewrites.
Plain `git apply` on `b7a71ce` then fails ("patch failed: template/src/pdca_harness/flow.py:2371").
For each of the three, I cut the trailing context down to the lines both bases share. Leading
context stays at 3 lines, and every other hunk is `git diff`'s own.

| Hunk (old → new) | Kept trailing context | Dropped line (912 changes it) |
|---|---|---|
| `@@ -2371,5 +2378,6 @@` signature | `batch: …`, `folded_tips: …` | `finished_heads: … = None) -> None:` → 912 makes it `… = None,` + `rerun: …` |
| `@@ -2430,5 +2438,12 @@` docstring `no_pr` paragraph | 2 lines of the `finished_heads` paragraph | `… check it for a rewrite."""`: 912 moves the `"""` below its `rerun` paragraph |
| `@@ -3888,4 +4148,6 @@` the call | `batch=run_batch, …` | `held=held_finished, finished_heads=finished_heads)` (912 appends `, rerun=rerun`) and the comment after it |

`git apply` takes a hunk with fewer trailing than leading context lines. Only a hunk with no
trailing context has to match at the end of the file. Each trimmed preimage is unique in
`flow.py`, being the `def` line or the only call. Checked:

- Plain `git apply --cached` gives tree `bf69465`, exactly T1, on `665fae3`. On `b7a71ce` it
  gives tree `63d125e`, exactly T2.
- The fold: `git merge-tree --write-tree` of the line after 912 against the rebuilt branch
  (`665fae3` + `patch.diff`) exits 0. The merged tree is `63d125e`, exactly T2. Against v5's
  branch it exits 1. So every T2 result below is a result for the tree the fold produces.
- T2 − T1 is 912's diff, exactly (1273 changed lines, identical).

**What I ruled out, with the cost.**
- **(A) `patch.diff` against `b7a71ce`, the plain rebase:** the natural resolution, with the same
  size and code as the shipped patch. `git apply --check` on `665fae3` fails at the signature
  hunk. The lane and marker are `665fae3`, so this run's C4 would raise "patch.diff did not apply
  onto 'origin/pdca-integration/main-r779a4b382b38' … Failing closed" (instance
  `worktree.py:1044-1052`). That is an iteration lost to the base, not the code.
- **(B) The standard `git diff` against `665fae3`, keyword moved, no trimming:** applies on
  `665fae3` and 3-way merges onto 912, so the fold is fine. Plain `git apply` on a base holding
  912 still fails at the same three hunks, which breaks the re-planned publish described above.
  The fix is the three trimmed hunks: 3 context lines dropped, no code changed.
- **(C) Pass the set through `held` instead of a keyword:** pre-seed `held_finished` with the
  no-PR ids where it is declared, and have the carry treat an id already in `held` as not clean.
  No signature or call edit, standard context, applies to both. Sketch against T1:

  ```
  -                    no_pr: Collection[str] = frozenset(),            (flow.py:2381, gone)
  -                if d.name in no_pr:                                  (flow.py:2476)
  +                if d.name in held:
  -    held_finished: set[str] = set()                                  (flow.py:4144)
  +    held_finished: set[str] = ({n for n, why in no_pr.answers.items() if why}
  +                               if no_pr is not None and cfg.wave_mode != "merge" else set())
  -                        no_pr=({n for n, why in no_pr.answers.items() if why}
  -                               if no_pr is not None else frozenset()),   (flow.py:4151-4152, gone)
  ```

  It is 2 lines shorter, plus the docstring reworded. I did not take it because it changes the
  item-1 plumbing round 5 passed. `held` would become in/out. And by `flow.py:4144`, the no-PR
  check already holds what the k=-1 adoption wrote. `_adopt_split_children(…, k=-1, …,
  no_pr=no_pr)` runs at `flow.py:4120-4122`, and `_adoptable` calls `_check_no_pr` for a COMPLETE
  child at `flow.py:3351`. So a COMPLETE adopted child held no-PR would land in `held_finished`
  and hold its plain `Depends on` dependents through `_runnable`, which v5 does not do (v5's
  carry only adds ids it judged). No test covers that, and this round asked for a base change
  only. It is a new behaviour for the human to rule on, not a rebase.

## Evidence

Every gate-equivalent run used the project's runners in `engine/scripts/`, each under `timeout`,
run from the instance root. `$PDCA_WORKTREE` is the lane (or a clone, below). `$PDCA_BUNDLE` is a
scratch directory holding only `patch.diff`, since the bundle directory is read-only to me.
`run-verify.sh` reads the test list from `patch.diff`, not `brief.md`. Three things did not go
through those runners:
- the mutant probe: three named cases with `python3 -m unittest` under `timeout 600`, a
  selection the runners cannot express;
- the target CI's extra docs steps, run the way its workflow runs them;
- the `git merge-tree` / `git apply --check` checks.

**T2, the base holding 912 (the fold's result):**
- C4 `run-verify.sh`: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green:
  25 + 32 + 142 tests OK. Red, with production hunks reverted (`b7a71ce` + tests): the new file
  fails 22 of 32, each a `FAIL` (assertion), no `ERROR`. The other two touched test files are
  OK on both legs.
- T3 `run-suite.sh`, driver suite: `Ran 3077 tests … OK (skipped=2)`. That is v5's 3061 plus
  912's 16 new `test_stack_squash_merge` cases, all green with 926 on top.
- A mutant of T2 with only the step-1 guard (T2 `flow.py:2579-2581`) removed fails both item-1
  cases on the real symptom. P2: "flow: carried issue_A (finished in an earlier run) onto …
  before wave 0", then `'COMPLETE' != 'PLANNED'` at `test_flow_no_pr_hold.py:402`. Cascade:
  "carried issue_A, issue_C …", `'COMPLETE' != 'PLANNED'` at `:437`. The no-`repo` case passes,
  as it should. So on the 912 base the tests depend on the guard running inside 912's carry.
  Lane restored afterwards and checked against T2's tree id.

**T1, what this run's Check rebuilds:**
- C4 `run-verify.sh`: PASS, same counts (green 25 + 32 + 142; red 22 `FAIL` of 32, 0 `ERROR`).
- T3 `run-suite.sh`, driver suite: `Ran 3061 tests … OK (skipped=2)`, the same as v5.

**Root suite (render + update-compat).** In the lane, its 3 copier tests `ERROR` with
`PermissionError` on the sandbox's placeholder files (`.mcp.json`, `.claude/*`). The tests
`copytree` the whole worktree, so the patch has nothing to do with this. I ran `run-suite.sh`
again with `$PDCA_WORKTREE` set to two `git clone --shared` clones of the target, each with HEAD
at its base (so `prior_release_ref` finds `v0.59.0`) and `patch.diff` applied with
`git apply --index`. Their trees were checked against T1's and T2's ids:

| Tree | Root suite | Driver suite |
|---|---|---|
| T1 clone | `Ran 52 tests`, `FAILED (failures=1)`: `test_render_then_slice` | `Ran 3061 tests … OK (skipped=2)` |
| T2 clone | `Ran 52 tests`, `FAILED (failures=1)`: `test_render_then_slice` | `Ran 3077 tests … OK (skipped=2)` |
| **control**: `665fae3`, no patch | `Ran 52 tests`, `FAILED (failures=1)`: `test_render_then_slice` | `Ran 3029 tests … OK (skipped=2)` |

In all three, the 51 other root tests pass, `test_update_compat` included. The one failure is the
same in all three. `test_render_then_slice` runs the rendered instance's own suite: 3061, 3077 and
3029 tests respectively, the new file included in the first two. In each, that suite has one
failure, `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback`
(`0 != 2`), and the patch's cases pass there. The cause is the sandbox. The root test runs that
suite with `env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}` and `cwd=out`
(`tests/test_render_and_run.py:79-82`), so `TMPDIR` is not set. This sandbox does not let it
write `/tmp` (`os.access('/tmp', os.W_OK)` is False). So `tempfile.gettempdir()` falls back to
the working directory (checked under that same env: it returns the cwd), which is the rendered
instance root. That root has a `pdca.toml`, so the case's premise ("no pdca.toml above",
`template/tests/test_flow_slice.py:640`) is false, and `cli.main(["status"])` returns 0. It
reproduces with no patch at all. The gate runs outside this sandbox, and round 5's gate run had
the root suite at 52 OK.

**Docs**, on both clones: `run-docs-check.sh` and `run-host-ci.sh` both say "docs lint clean, site
render + link audit clean". The render fetches mermaid from `cdn.jsdelivr.net`, which I allowed
for that one command. The target CI's other docs steps, run the way its `docs-check.yml` runs
them (checker taken from the base commit, `python3 -I -`): `docs_links: 631 relative links in 76
Markdown files, 0 broken`, `adr_index: 14 ADRs, 0 problems`, and the checkers' own unittest OK.

**C5** `run-prod-path.py`: `1 added driver-suite test(s) import the production package
'pdca_harness'`.

**Commit-readiness.** The target has no formatter or linter config (no `pyproject.toml`,
`setup.cfg`, `ruff.toml` or `.pre-commit-config.yaml` at `665fae3`) and no `core.hooksPath`. The
one active hook is the secret guard's `pre-commit` (in the main checkout's `.git/hooks`), which
runs `forbid-machine-local-files` and gitleaks v8.30.1 on the staged blobs. The patch touches
none of the forbidden names. I ran gitleaks over the 9 touched files' blobs as committed, with
the guard's own config (`.git/secret-guard-gitleaks.toml`, `--ignore-gitleaks-allow`). I used
both of pre-commit's cached builds at the pinned rev `83d9cd6`, plus the 8.21.2 on PATH: no
leaks. `git diff --check` is clean. The longest added line is 98 characters.

## Self-refutation (forced)

- **(a) Genuine red? Yes, on both bases.** With the production hunks reverted, 22 of 32 cases
  fail on assertions, on T1 and on T2. The module imports only base modules, so it loads in the
  red leg. For what this round changed, the binding red is the fold: v5's branch does not merge
  onto the line after 912 (merge-tree rc 1, conflict in `flow.py`), and the rebuilt one does
  (rc 0, tree = T2). On T2, removing only the carry's no-PR guard turns both item-1 cases red on
  the stale-carry symptom.
- **(b) Production path? Yes.** Same route as v5: `cli._flow` → `flow.flow_ids` (the real terminal
  filter and `_check_no_pr`) → `_drive_and_act` → the real `_carry_finished` → the real
  `_runnable` → `_publish_bundle` / `publish.publish`. On T2 the carry is 912's four-step one, and
  the mutant shows the cases go through its step 1 and step 3. Only the build and accept, the
  texts pre-pass and `gh` are stubbed.
- **(c) Fixture includes the fault? Yes.** The fixture is unchanged from v5: real pushes to a
  bare `origin`, a really accepted and never-pushed rebuild, the stub reporting origin's real tip
  as the PR head. For this round, the 912 in every T2 run is 912's actual commit (`b7a71ce`,
  equal to `results/issue_912/patch.diff`), not a stand-in. The fold check uses the line's real
  tree.

## Not changed, and why

- Everything the earlier carry-forwards settled, including the three round-5 items.
- The two `[human]` findings from round 5's adversary (a `Stacks on` dependent of a no-PR id, and
  a no-`repo` record against `merged.counts_into`) and the deferred findings: scope calls left for
  the human, not part of this round's ask.
- `merged.py`: not edited, as the brief says.
- The #843 annotation: a tracker write at publish, not something Do does.

## Observed, not acted on (for the human at sign-off)

- **The lane the driver made for this Do does not hold 912.** The bundle's `stack-base` (still
  `pdca-integration/main-r779a4b382b38`) and `stack-base-tip` (still `665fae3`) date from Nov 30.
  Only the wave driver rewrites them (`_point_at_integration` / `_bundle_bases`), and this Do ran
  without re-planning waves. The local `origin/pdca-integration/main-r779a4b382b38` is also at
  `665fae3`. That is why the patch is built to apply to both bases. A `pdca flow` naming 912 and
  926 should now place 926 after 912 (`Conflicts with: 912`).
- **The target already holds a version of this fix.** `origin/main` is at `9fdec42`. Its
  history has #912 (PR #937, merge `237379a`) and #926 itself: PR #938, the PR this bundle's
  `publish.json` names (`"pr_url": "…/pull/938"`, branch `fix/926-no-pr-hold`), merged as
  `8baea08` on 2026-12-08. I did not read that landed commit, to keep this build to the brief and
  the preserved iteration. What to do with this rebuild, given a merged PR of the same id, is a
  sign-off call.

## Files outside the three artifacts

Scratch lives in the lane's git directory
(`…/.git/worktrees/pdca-harness.pdca-wt/pdca-scratch/`):
- logs: `verify-t1.log`, `verify-t2.log`, `suite-t1.log`, `suite-t2.log`, `suite-clone-t1.log`,
  `suite-clone-t2.log`, `suite-clone-base.log`, `mutant-t2.log`;
- temporary index files;
- the three `--shared` clones (`clone-t1`, `clone-t2`, `clone-base`).

The harness reclaims it. I deleted nothing. The lane is left detached at `665fae3` (where it was
launched) with the output `patch.diff` applied to the index and worktree, tree T1. The probe
commits for the merge check are unreferenced objects. No ref of the target repository was
created or moved. Some lane checkouts printed that the main checkout's `.git/packed-refs.lock`
could not be created, because that directory is read-only to me, so nothing was written there.
Each checkout still moved the lane's own HEAD as asked; I checked HEAD and the tree id after
every switch.
