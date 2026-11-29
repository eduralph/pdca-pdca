# Build notes — issue #926 (no-pr-hold)

Base: the worktree at `665fae3` (`pdca-integrate: issue_911`), i.e. main 43b112c + #782 +
#865 + #911, the fold the brief names as `$PDCA_VERIFY_BASE`. Every `path:line` below is on
that base with `patch.diff` applied, unless it says "base".

## What the change does

An accepted (COMPLETE) bundle whose accepted patch is on no PR against its target is now a
hold, `"no-pr"`, so the run exits 3 instead of 0. The check reads files only, never `gh`.

- **The check.** `flow._no_pr` (`template/src/pdca_harness/flow.py:2712`) answers "why is
  this bundle's accepted patch on no PR", or "" when it is, or when there is nothing to put
  on one (not COMPLETE, empty/no patch, no usable target: the same exits publish has,
  `publish.py:174-190`). In order: R1 (this run accepted it and it is not in `pushed`), no
  `publish.json`, unreadable record, empty `pr_url`, record off target, digest differs. A
  record with no `patch_digest` is trusted; on a re-run (`pushed is None`) it prints one
  `flow: note` line. Fail-closed: a brief or record that cannot be read is held.
  `flow._check_no_pr` (`flow.py:2765`) runs it once per bundle per run and prints the hold
  line; `flow._no_pr_holds` (`flow.py:2778`) writes the holds into the caller's map.
- **Where it runs.**
  - End of a driven run, for every bundle in `accepted` with the run's `pushed` set
    (`flow.py:4294-4302`), in either wave mode and any wave. A bundle the fold already held
    `"unpushed"` is skipped, so it keeps that one hold and one line (leg g).
  - The terminal filter of `flow_ids` (`flow.py:4626-4636`): a COMPLETE named id is checked;
    if held, `holds[iid] = "no-pr"` and `_terminal_hint` returns "" instead of the `rm -rf`
    text (`flow.py:2663`, `:2703`). The split-parent hint is untouched.
  - `_adoptable`'s terminal-child branch (`flow.py:3205-3209`), plumbed through
    `_adopt_split_children` (`flow.py:3282`, `:3403`) and both calls in `_drive_and_act`
    (`flow.py:3974`, `:4167`). The early `return {}` for a recovery run that adopted nothing
    now writes the holds first (`flow.py:3990`), or leg (e) would never reach `_results_rc`.
  - Only where the run publishes for real: `do_publish and publisher.mode != "stub"`
    (`flow.py:3964-3965`, `:4616`). The `_drive_and_act` map is seeded from the holds
    `flow_ids` already wrote, so a bundle named and also reached by adoption is held once.
  - The holds map order (`flow.py:4321-4326`): `"unpushed"`, then `"no-pr"`, then
    `"conflict"`, `"base"`, and the late rewrites last (they still outrank, exit 1).
- **On-target rule, one source with publish.** `publish._pr_base` (`publish.py:816`) is
  the `--base` rule publish used inline (base `publish.py:280`); `publish()` now calls it
  (`publish.py:280`). `publish.pr_target` (`publish.py:827`) gives `(kind, repo, base)`:
  `"stacked"` + `<remote>/<branch>` for `Onto branch`; `"stacked-pr"` + the parent's branch
  for an own-repo hand-declared `Stacks on` with no `stack-base`; else `"new-pr"` + the
  brief's base (wave-stacked records land here, as the brief's Cases require).
  `publish.on_pr_target` (`publish.py:850`) uses `merged.counts_into` for `"new-pr"` (the
  brief's "same shape test") and an exact mode/repo/base match for the other two.
- **Digest on the `Onto branch` record.** `_publish_stacked` hashes `patch.diff` before the
  apply (`publish.py:549-552`) and records `merged.PATCH_DIGEST` (`publish.py:573`), as the
  new-PR path does (`publish.py:393`, `:443`, from #865).
- **Text.** `_results_rc` docstring 3 bullet (`cli.py:724-742`), `_RC_HELD` comment
  (`cli.py:695-698`), the `holds` comment in `_flow_claimed` (`cli.py:641-644`), the `flow`
  help epilog (`cli.py:172-180`, which docs 08 quotes "from the tool's own help"). Docs:
  `docs/07-crosscutting.md` (the exit-status paragraph and two new ones after it),
  `docs/08-command-reference.md` (line 25 and the Exit status paragraph),
  `docs/11-troubleshooting.md` (new entry for the hold line). The 07 sentence "An accepted
  bundle of the last wave that pushed no branch is not covered" is removed: it is now.
- **Stale wording fixed.** `_note_no_digest` (`flow.py:1450-1478`) said publish writes no
  digest for an `Onto branch` record; after this change that is true only of old records.
  Message reworded; the substrings `test_flow_out_of_batch_prereq_hold.py:609-616` pins are
  unchanged and it passes.

## Hold line and note (actual stderr from the fixture)

```
flow: issue_A held — its accepted patch is on no PR against its target: its publish record names no PR. Publish it with `pdca publish A`, then re-run.
flow: issue_I held — its accepted patch is on no PR against its target: this run accepted it but published nothing for it. Publish it with `pdca publish I`, then re-run.
flow: issue_I held — its accepted patch is on no PR against its target: its PR (https://example.test/org/repo/pull/100) was published from another patch.diff than the accepted one (an earlier attempt); if that PR is still open, close it first: `gh pr create` fails while it is. Publish it with `pdca publish I`, then re-run.
flow: note — issue_L's publish record (https://example.test/pr/9) has no patch digest (it was written before publish recorded one), so whether that PR holds the accepted patch.diff cannot be confirmed; it is trusted.
```

"names no PR" is neutral, so it is right for a `--no-pr` record too (R3). The "close it
first" advice mirrors `_older_attempt` (`flow.py:1489-1537`); it is left off a `"stacked"`
record, where closing the PR would be wrong.

## The test — `template/tests/test_flow_no_pr_hold.py` (14 cases)

Drives `cli._flow` (what `cli.main` dispatches `flow` to; the same route
`test_flow_hold_exit_code.py` uses) on `StackFoldGit`, loaded by path as
`test_flow_same_wave_conflict.py:36-39` does. Stubbed: `flow._drive_wave` (build + accept),
`publish.draft_texts` (the T4 pre-pass, to fail texts on demand), `leaves.do_plan_batch`,
`publish._warn_if_squash_only` (an advisory `gh api` call), and `gh` in front of
`subprocess.run`. NOT stubbed: `flow._publish_bundle` and `publish.publish` — the real push
to the bare `origin`, then the stubbed `gh pr create`. Holds are read from the map
`cli._flow` passes to `flow.flow_ids` / `flow.flow_batch` (spies that call the real ones).
Only modules are imported (`cli, driver, flow, leaves, publish, split, state`); the brief's
list had `config, merged` instead of `driver, leaves, split` — `driver` is for the real
iterate archive (`driver._archive_iteration`), `split` for the real `split.accept`,
`leaves` for the Plan stub. No symbol the change adds is used; the hold phrase is a string.

| Leg | Case |
|---|---|
| (a) | `test_a_pushed_bundle_whose_pr_was_not_opened_holds_the_run_and_each_rerun` — first run, `pdca flow A` re-run, and `pdca flow A B`; no `rm -rf`; re-run makes no `gh` call |
| (b) | `test_an_iterated_bundle_whose_rebuild_was_never_published_is_held_on_rerun` |
| (b) Onto | `test_an_iterated_onto_branch_bundle_whose_rebuild_was_never_published_is_held` |
| (c) | `test_a_run_that_did_not_push_is_held_over_an_old_record_and_a_rerun_trusts_it` — exactly one note line on the re-run, exit 0 |
| (d) | `test_a_record_for_another_target_is_held_on_rerun` |
| (e) | `test_rerunning_a_split_parent_holds_an_adopted_child_with_no_pr` |
| (f) | `test_an_onto_branch_publish_records_its_patch_digest` (real `publish.publish`) |
| (g) guard | `test_a_bundle_the_fold_held_unpushed_keeps_that_one_hold` |
| (h) | `test_merge_mode_holds_a_bundle_of_its_final_wave_whose_pr_was_not_opened` |
| (h2) guard | `test_merge_mode_stops_on_a_non_final_wave_bundle_with_no_pr` — exit 1, later wave PLANNED |
| (i) guards | `test_a_close_or_no_fix_bundle_and_a_no_target_bundle_are_clean`, `test_a_hand_declared_stacks_on_pr_on_its_parents_branch_is_clean_on_rerun`, `test_a_dry_run_reports_no_missing_pr` (`--no-publish` and stub publisher, no `gh` calls), `test_a_csv_sweep_rerun_does_not_see_a_complete_bundle` |

The guard cases are plain no-regression tests. My first draft of the dry-run and CSV
guards asserted the new hold in their setup step, which made them red before the fix;
I changed that setup to assert only fixture facts (record has empty `pr_url`), per the
brief's "not made artificially red".

## Two existing tests changed (fixtures, not expectations)

The first full suite run with the fix had 8 failures, all fixture records that real
publish never writes:

- `test_merge_resume_stranded_prereq.py` (7 cases): the `_publish_bundle` stub returned
  True ("pushed") and wrote no `publish.json`. Real `_publish_bundle` returns True only when
  the record was written (`flow.py:1072-1088`). With no record the accepted D is on no PR,
  so the run now exits 3 — this is leg (h) applied to that fixture (merge mode, D in the
  final wave). Fix: the stub writes the record publish writes, only when the bundle has
  none (`finish` bundles keep `fx._publish`'s). Alternative ruled out: changing the seven
  `assertEqual(self._cli([...]), 0)` to 3 — a 7-line change, but each case would then
  assert "D has no PR" as the expected state of a bundle the stub says it published, and
  stop testing the claim logic it was written for. The fixture change is 11 lines in one
  stub plus `brief` in the import list.
- `test_flow_dependency_scoped_bases.py` (1 case): the stub recorded `org/repo @ main` for
  every bundle, including X and Z whose briefs target `org/zrepo @ zbase`, so X read as
  off-target. Fix: record the brief's own target via `brief.repo_target` (3 lines).

Both files pass on the red leg too (the records are valid for the pre-fix code).

## Evidence

- Baseline before any change (`./engine/scripts/run-suite.sh`): root 52 OK, driver 3029 OK.
- With the fix, after the fixture fixes: root 52 OK, driver 3043 OK (skipped=2).
- `./engine/scripts/run-verify.sh` (the C4 gate): `PDCA-EVIDENCE: C4 PASS — red without the
  fix, green with it`. Green leg: 25 + 14 + 142 tests OK. Red leg: the new file 8 failures,
  the two fixture files OK.
- `./engine/scripts/run-docs-check.sh`: docs lint clean, site render + link audit clean.
  `.github/docs-check/docs_links.py`: 0 broken; `adr_index.py`: 0 problems.
- `git diff --check` clean; no added line over 100 columns. The target has no
  pre-commit config, formatter or linter config (no ruff/flake8/black), so these checks plus
  the docs CI checkers are what its commit/CI path runs.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverted the production hunks (flow.py,
  publish.py, cli.py) in place and the new file went red with 8 assertion failures — the
  eight non-guard legs: (a), (b), (b Onto), (c), (d), (e), (f), (h). Every one is an
  `AssertionError` (`0 != 3`, or `None != '<sha256>'` for (f)); no load error. The six
  guard legs stayed green, as the brief requires.
- **(b) Production path? Yes.** The test runs `cli._flow` → `flow.flow_ids` →
  `flow._drive_and_act` → the real `flow._publish_bundle` → the real `publish.publish` /
  `publish._publish_stacked`, with real `git push` to a bare `origin`. The no-PR check,
  the terminal filter, adoption (`split.accept` + `_adoptable`) and `cli._results_rc` are
  all production. The stubs are Do/sign-off, the T4 pre-pass, Plan, one advisory warning,
  and `gh`.
- **(c) Fixture includes the fault? Yes.** (a)/(h): the branch is really pushed to origin
  (asserted with `fx._has`) and then `gh pr create` returns rc 1. (b): the bundle is
  really published (PR opened, digest recorded by real publish), then iterated with the
  production `driver._archive_iteration`, rebuilt with a different patch, accepted, and its
  texts fail so nothing is pushed — the record still names the old PR (asserted). (b Onto)
  and (f): the record is written by the real `_publish_stacked`. (e): the child is adopted
  and driven by the real recovery path, its create fails, then the parent is re-run.
  (c): the only hand-written record is the legacy one the leg is about (a record from
  before digests existed).

## Not done / for the human

- **#843 annotation.** The brief's Supersedes says "Annotate #843 with a comment naming
  both before publish". That is a tracker write at publish time; I did not comment on
  GitHub from Do.
- **`merged.py` docstrings are now stale.** `merged.py:107` (and the `for_this_patch`
  docstring) say publish writes no digest for an `Onto branch` record. The brief says
  `merged.py` is not edited, so I left it. A one-line wording fix there is worth a
  follow-up; behaviour is unaffected (a `"stacked"` record never counts for a targeted
  dependent, `merged.py:153-160`).
- **Behaviour change for untargeted dependents of a rebuilt `Onto branch` prereq.**
  `merged.merged_into` now finds a digest on new `"stacked"` records, so for a dependent
  with no target, a merge of an older `Onto branch` attempt is no longer counted. The brief
  (f) says that is #865's read, not pinned here; no existing test covers it either way.
- **Edge left as is.** With `holds=None` (a library call, not the CLI), a COMPLETE bundle
  that is both a named id and an adopted terminal child is checked twice; with a legacy
  record its note could print twice. The CLI always passes `holds`, so it dedupes there.
- **`flow.flow()`** (the single-bundle library driver, `flow.py:848`, "not a CLI route")
  is not covered; it returns a state string and has no holds map.
- **Open old PR after an iterate.** For a `"new-pr"` bundle whose old PR is still open,
  `pdca publish` force-pushes the same branch and then `gh pr create` fails; the hold line
  says to close the old PR first. Adopting that open PR instead is #928.
