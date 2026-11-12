# Build notes — issue #926 (no-pr-hold), iteration 2

Base: the worktree at `665fae3` (`pdca-integrate: issue_911`): main 43b112c + #782 + #865 +
#911, the fold the brief names as `$PDCA_VERIFY_BASE`. Every `path:line` below is on that
base with `patch.diff` applied, unless it says "base". Paths are under
`template/src/pdca_harness/` unless they start with `docs/` or `template/tests/`.

This attempt starts from iteration 1's patch (`iteration-v1/patch.diff`) and changes what
the carry-forward's four findings point at. The rest of iteration 1 (where the check runs,
the hold kind, the terminal-filter hold, the `_publish_stacked` digest, the docs) stands;
the review found no defect in it.

## The four carry-forward findings, and what changed

Each fix has a test that FAILS against iteration 1's production code and passes now. I
checked that directly: I put this attempt's tests on top of iteration 1's `flow.py` /
`publish.py` / `cli.py` and ran `engine/scripts/run-verify.sh`. Its green leg failed
exactly these five, each on the finding's own symptom:

| Finding | Test (`template/tests/test_flow_no_pr_hold.py`) | Against iteration 1 |
|---|---|---|
| 1. archived `Stacks on` parent: false, permanent hold | `test_a_stacks_on_pr_stays_clean_once_its_parent_is_archived` (`:461`) | `3 != 0` |
| 1b. no parent branch found: never fall back to `main` | `test_a_stacks_on_pr_whose_parent_has_no_branch_on_record_is_held_for_that` (`:470`) | line said "…but its brief now targets org/repo @ main" |
| 2. `wave_mode` switched stack → merge: false hold | `test_a_wave_stacked_pr_stays_clean_after_a_switch_to_merge_mode` (`:484`) | `3 != 0` |
| 3. legacy record proven stale by its merge marker: trusted | `test_a_legacy_record_whose_merge_marker_is_for_another_patch_is_held` (`:497`) | `0 != 3` |
| 4. named child + split parent: note printed twice | `test_a_finished_child_named_beside_its_split_parent_is_read_once` (`:356`) | `2 != 1` (note lines) |

Then I put the worktree back (temporary commit `83a446d`, reset to `665fae3`; HEAD is at
the base again and the working tree holds this patch).

### 1. The target is read from the brief and the marker, the parent found anywhere

`publish.pr_target` (`publish.py:816-847`) now follows the brief's binding definition
word for word, and no longer reuses publish's `--base` expression:

- `Onto branch` brief → `("stacked", repo, "<remote>/<branch>")` (`publish.py:839-841`).
- own-repo brief (`cfg.base_remote == "origin"`), hand-declared `Stacks on:`, no
  `stack-base` marker → `("stacked-pr", repo, <parent's published branch>)`
  (`publish.py:842-846`). The parent's record is read through `cfg.find_bundle`
  (`publish.py:844`), which also looks in `results/completed/` (the #171 archive), as
  `merged.py:66` and `:117` do (base). When no record of the parent names a branch, the base is `None`.
- anything else → `("new-pr", repo, <brief's base>)` (`publish.py:847`).

So a parent archived to `completed/` still gives its branch (finding 1). `_no_pr` holds a
bundle whose parent branch is `None` with a cause that is true and a step that works
(`flow.py:2751-2756`): "its brief stacks it on P (`Stacks on`), but no publish record of P
names a branch, so the base its PR (…) belongs on is not known. Publish P (or restore its
publish.json), or drop that `Stacks on` from the brief, then re-run." It never compares the
PR with the brief's own base (finding 1, second half). `on_pr_target`
(`publish.py:850-859`) never matches a `None` base.

Why hold rather than trust the recorded `"stacked-pr"` base when the parent's branch is
gone: the brief's invariant allows exactly one exception (a record with no digest, on a
re-run), and its fail-closed rule holds what cannot be checked. A second trust exception
would contradict the invariant as written. The adversary offered either; I took the one
the brief already rules on. The hold line does not say `pdca publish S`: publish refuses S
until P's branch is on record (`publish.py:239-242`), and re-publishing S over an open PR
would replace its good record with one whose `pr_url` is empty (`publish.py:427-453`).

### 2. `wave_mode` is no longer read

The marker alone decides: a bundle with a `stack-base` marker is judged against the
brief's own base, in either mode (`publish.py:843`, `:847`). Iteration 1 called
`_pr_base`, which reads `cfg.wave_mode`; under merge mode the leftover marker's
integration branch became the "target" (probe P4). That is gone. It is also correct for
publish's own behaviour: with a marker, stack mode records the brief's base
(`publish.py:251`, `:280`), and merge mode refuses the marker's branch as a base before
anything is written (`publish.py:293-297`; `_merge_base_refusal` refuses any `pr_base` other than the
brief's base, `publish.py:895-898`), so
no record can carry it.

Because the target rule no longer mirrors publish's `--base` expression, I dropped
iteration 1's `_pr_base` extraction and its "one rule, so the two cannot drift" comment
(the adversary showed it was not true). `publish()` is back to the base's own lines
(`publish.py:251`, `:280`); the only `publish.py` change outside the two new functions is
the `_publish_stacked` digest (`publish.py:549-552`, `:573`).

### 3. Every digest the record carries is checked

`_no_pr` uses `merged.for_this_patch` (`flow.py:2762`): `True` → on its PR; `False` → held
(another patch, or a patch that cannot be read, `flow.py:2763-2776`); `None` (no digest at
all) → the one legacy exception, trusted, with the note on a re-run (`flow.py:2777-2780`).
`for_this_patch` (`merged.py:282-293`, base) checks `patch_digest` and the merge marker's
`merge_eligible_patch` (written by merge mode on pre-#865 records too, `merge.py:825-827`).
A legacy record whose marker matches the accepted patch is now confirmed by it: clean and
no note (second half of the finding-3 test).

### 4. One map per run

`flow_ids` hands its `no_pr` map to `_drive_and_act` as the new keyword `no_pr_checked`
(`flow.py:4701`; parameter `flow.py:3836`, used at `:3989-3990`). Every reader shares it
through `_check_no_pr` (`flow.py:2784-2796`): the terminal filter (`flow.py:4657`),
`_adoptable` (`flow.py:3230`), the end-of-run check (`flow.py:4327`). So a COMPLETE child
named beside its split parent is read once: one hold line, one note. Iteration 1's
rebuild-from-`holds` seeding (which dropped ids checked clean) is gone. A `flow_batch`
run passes nothing and gets its own map, which its readers share the same way.

### Smaller items from the iteration-1 reviews, also changed

- R1's reason said "published nothing for it", which undersold a publish that raised
  after its push (code review, bullet 3). Now "this run accepted it, but no publish of it
  completed this run" (`flow.py:2741`).
- A digest mismatch on a new PR now also gives the merged case, without asking `gh`
  (adversary, bullet 4): "Close that PR if it is still open (`gh pr create` fails while it
  is), then publish it with `pdca publish X` and re-run. If that PR has merged and publish
  refuses the accepted patch (…), rebuild X on its base first (`pdca signoff X
  --iterate-do`), then accept and publish the rebuild." (`flow.py:2771-2776`, the same
  advice `_older_attempt` gives for a state it cannot read, `flow.py:1537-1538`). An
  `Onto branch` record gets "Publish it with `pdca publish X` while that PR is open"
  (`flow.py:2767-2770`): publish only adds a commit to an open PR (`publish.py:528-534`).
- The off-target line says where the base comes from for the two special kinds:
  "(its `Onto branch`)" or "(the branch its `Stacks on` parent published)"
  (`flow.py:2758-2761`).
- `_no_pr` now returns the cause and the step together, and `_check_no_pr` prints it
  (`flow.py:2794-2795`), because the unknown-parent case needs a different step.

Not changed, on purpose (code review, bullet 2): a bundle the fold held `"conflict"` whose
`gh pr create` also failed still gets both lines. Both facts are true and need different
steps (rebuild on the other bundle; open the PR). Leg (g) rules one line only for
`"unpushed"`, where both lines say the same thing. The holds map keeps `"conflict"` for it
(written after `"no-pr"`, `flow.py:4347-4348`); the exit code is 3 either way.

## What the change does (whole patch)

An accepted (COMPLETE) bundle whose accepted patch is on no PR against its target is a
hold, `"no-pr"` (`flow.py:2709`), so the run exits 3 instead of 0 (`cli._results_rc`,
`cli.py:711-757`, unchanged code; docstring `cli.py:724-740`). The check reads files only,
never `gh`.

- `flow._no_pr` (`flow.py:2712-2781`), in order: not COMPLETE / no patch / no usable target
  → clean (`:2733-2739`, the exits publish has, `publish.py:174-190`); this run accepted it
  and did not push it (R1, `:2740-2741`); no record, unreadable record, no `pr_url`
  (`:2742-2749`); parent branch unknown (`:2751-2756`); off target (`:2757-2761`); digest
  check (`:2762-2780`). Fail-closed: a brief or record that cannot be read is held
  (`:2736-2737`, `:2745-2746`).
- Where it runs: end of a driven run, for every accepted bundle with the run's `pushed`
  set, in either wave mode and any wave, skipping one the fold held `"unpushed"`
  (`flow.py:4319-4327`); the terminal filter of `flow_ids`, which writes `holds[iid]` and
  drops the `rm -rf` hint (`flow.py:4654-4662`, `_terminal_hint` `flow.py:2703`);
  `_adoptable`'s terminal-child branch (`flow.py:3229-3230`), plumbed through
  `_adopt_split_children` (`flow.py:3303-3307`, `:3423-3424`) and both calls in `_drive_and_act`
  (`flow.py:3997-3999`, `:4190-4192`). The early `return {}` of a recovery run that adopted nothing
  writes the holds first (`flow.py:4015`). Only where the run publishes for real
  (`flow.py:3989-3990`, `:4642`).
- Holds map order (`flow.py:4345-4350`): `"unpushed"`, `"no-pr"`, `"conflict"`, `"base"`,
  then the late rewrites, which still outrank (exit 1).
- `_publish_stacked` records `merged.PATCH_DIGEST` (`publish.py:549-552`, `:573`).
- Text: `cli.py:172-180` (flow epilog), `:641-644`, `:695-697`, `:724-740`; `flow.py` stale
  `Onto branch` wording in `_note_no_digest` (`flow.py:1459-1462`, `:1473-1479`, the
  substrings `test_flow_out_of_batch_prereq_hold.py:609-616` pins are unchanged). Docs:
  `docs/07-crosscutting.md:852-894` (exit-status paragraph, the no-PR paragraph with the
  target rule, the re-run paragraph), `docs/08-command-reference.md:25-26` and `:89-100`,
  `docs/11-troubleshooting.md:104-122`.

## The test file — `template/tests/test_flow_no_pr_hold.py` (19 cases)

Drives `cli._flow` (what `cli.main` dispatches `flow` to) on `StackFoldGit`, loaded by path
as `test_flow_same_wave_conflict.py:36-39` does. Stubbed: `flow._drive_wave` (build +
accept), `publish.draft_texts` (the T4 pre-pass, failed on demand), `leaves.do_plan_batch`,
`publish._warn_if_squash_only`, and `gh` in front of `subprocess.run`. NOT stubbed:
`flow._publish_bundle`, `publish.publish` / `_publish_stacked` (real `git push` to the bare
`origin`, then the stubbed `gh pr create`), the check, the terminal filter, adoption
(`split.accept` + `_adoptable`), `cli._results_rc`. Imports are modules only (`cli, driver,
flow, leaves, publish, split, state`); the brief listed `config, merged`, I use `driver`
(`_archive_iteration`, the real iterate archive), `split` (`split.accept`) and `leaves`
(the Plan stub) instead. Only names on the base are used (`publish.STACK_BASE_FILE`
`publish.py:45` is the base's).

| Leg | Case (line) | Red pre-fix |
|---|---|---|
| (a) | `test_a_pushed_bundle_whose_pr_was_not_opened_holds_the_run_and_each_rerun` (`:237`) | yes |
| (b) | `test_an_iterated_bundle_whose_rebuild_was_never_published_is_held_on_rerun` (`:279`) | yes |
| (b) Onto | `test_an_iterated_onto_branch_bundle_whose_rebuild_was_never_published_is_held` (`:287`) | yes |
| (c) | `test_a_run_that_did_not_push_is_held_over_an_old_record_and_a_rerun_trusts_it` (`:298`) | yes |
| (d) | `test_a_record_for_another_target_is_held_on_rerun` (`:317`) | yes |
| (e) | `test_rerunning_a_split_parent_holds_an_adopted_child_with_no_pr` (`:344`) | yes |
| (e)+(c), finding 4 | `test_a_finished_child_named_beside_its_split_parent_is_read_once` (`:356`) | yes |
| (f) | `test_an_onto_branch_publish_records_its_patch_digest` (`:382`) | yes |
| (g) guard | `test_a_bundle_the_fold_held_unpushed_keeps_that_one_hold` (`:394`) | no (guard) |
| (h) | `test_merge_mode_holds_a_bundle_of_its_final_wave_whose_pr_was_not_opened` (`:410`) | yes |
| (h2) guard | `test_merge_mode_stops_on_a_non_final_wave_bundle_with_no_pr` (`:420`) | no (guard) |
| (i) guards | `…close_or_no_fix…no_target…` (`:432`), `…hand_declared_stacks_on…` (`:456`), `test_a_dry_run_reports_no_missing_pr` (`:528`), `test_a_csv_sweep_rerun_does_not_see_a_complete_bundle` (`:544`) | no (guards) |
| finding 1 guard | `test_a_stacks_on_pr_stays_clean_once_its_parent_is_archived` (`:461`) | no (guard; red on iteration 1) |
| finding 1b | `test_a_stacks_on_pr_whose_parent_has_no_branch_on_record_is_held_for_that` (`:470`) | yes |
| finding 2 guard | `test_a_wave_stacked_pr_stays_clean_after_a_switch_to_merge_mode` (`:484`) | no (guard; red on iteration 1) |
| finding 3 | `test_a_legacy_record_whose_merge_marker_is_for_another_patch_is_held` (`:497`) | yes |

## Two existing tests changed (fixtures, not expectations) — unchanged from iteration 1

- `template/tests/test_merge_resume_stranded_prereq.py:264-276`: its `_publish_bundle` stub
  returned True ("pushed") and wrote no `publish.json`. Real `_publish_bundle` returns True
  only when a record was written (`flow.py:1072-1088`). The stub now writes the record
  publish writes when there is none. Rejected alternative: changing the seven
  `assertEqual(self._cli([...]), 0)` to 3 (7 lines), which would assert "D has no PR" as the
  expected state of a bundle the stub says it published.
- `template/tests/test_flow_dependency_scoped_bases.py:156-166`: the stub recorded
  `org/repo @ main` for every bundle, including ones whose briefs target `org/zrepo @ zbase`;
  it now records the brief's own target via `brief.repo_target` (3 lines).

Both pass with and without the production change.

## Evidence

All runs through the project's own wrappers in `engine/scripts/`, on the final patch.

- `run-verify.sh` (the C4 gate): `PDCA-EVIDENCE: C4 PASS — red without the fix, green with
  it`. Green leg: 25 + 19 + 142 tests OK. Red leg: the new file `FAILED (failures=11)`, all
  `AssertionError`; the two fixture files OK.
- `run-verify.sh` with iteration 1's production code under this attempt's tests (the
  experiment above): green leg `FAILED (failures=5)`, exactly the five finding tests.
- `run-suite.sh` (T3): root suite `Ran 52 tests … OK`; driver suite `Ran 3048 tests … OK
  (skipped=2)` (iteration 1: 3043; +5 new cases). `PDCA-EVIDENCE: root suite OK, driver
  suite OK`.
- `run-docs-check.sh` (T2): `docs lint clean, site render + link audit clean` (70 pages).
  `run-host-ci.sh` runs the same two checkers. The other two checkers the target's
  `docs-check.yml` runs, from the base commit as CI does (`git show 665fae3:<checker> |
  python3 -I -`): `docs_links: 631 relative links in 76 Markdown files, 0 broken`;
  `adr_index: 14 ADRs, 0 problems`.
- Commit-readiness: the target has no pre-commit config, no git hooks and no formatter or
  linter config (no ruff / black / flake8 / isort in any `pyproject.toml`, no `setup.cfg`,
  `.flake8` or `tox.ini`). Its CI adds DCO (publish commits with `-s`) and
  docs-immutability, which governs only `docs/design/` (none touched). `git diff --check`
  is clean and no added Python line is over 100 columns.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverted the production hunks (`cli.py`,
  `flow.py`, `publish.py`) in place: 11 of the 19 cases failed, every one an
  `AssertionError` (no load error): (a), (b), (b Onto), (c), (d), (e), finding 4, (f), (h),
  finding 1b, finding 3. The eight guards stayed green, as the brief asks for (g), (h2),
  (i) and as no-regression guards should. Separately, the five finding tests fail against
  iteration 1's production code (table above), so they bind the findings, not just the
  base.
- **(b) Production path? Yes.** `cli._flow` → `flow.flow_ids` → `flow._drive_and_act` → the
  real `flow._publish_bundle` → the real `publish.publish` / `_publish_stacked`, with real
  `git push` to a bare `origin`. The no-PR check, `publish.pr_target`,
  `merged.for_this_patch`, the terminal filter, adoption and `cli._results_rc` are all
  production. The stubs are Do/sign-off, the T4 pre-pass, Plan, one advisory warning and
  `gh`.
- **(c) Fixture includes the fault? Yes.** (a)/(h): the branch is really pushed (asserted
  with `fx._has`), then `gh pr create` returns rc 1. (b): published for real, iterated with
  the production `driver._archive_iteration`, rebuilt, accepted, texts failed, the old
  record kept (asserted). Finding 1: S's record is written by the real `publish.publish`
  chained on P's branch (asserted), then P is really moved to `results/completed/`, or its
  record removed. Finding 2: D's record and marker come from a real stack-mode run
  (asserted), then `cfg.wave_mode` is set to `"merge"`. Finding 3: the only hand-written
  record is the legacy one the case is about, with a merge marker for another patch.
  Finding 4: K1's record is the real one with its `patch_digest` key removed, which is what
  a record from before #865 looks like.

## Not done / for the human

- **#843 annotation.** The brief's Supersedes says to annotate #843 before publish. That
  is a tracker write at publish time; I did not comment on GitHub from Do.
- **`merged.py` docstrings are stale.** `merged.py:106-108` and the `for_this_patch`
  docstring (`merged.py:288-289`) say publish writes no digest for an `Onto branch`
  record. The brief says `merged.py` is not edited, so I left them. Behaviour is not
  affected for a targeted dependent (`counts_into`, `merged.py:136`).
- **Publish itself still looks only at the active parent** (`publish._stacks_on_branch`,
  `publish.py:807-813`, `cfg.bundle`). I did not change it: that is publish behaviour, out
  of this brief's scope, and with an archived parent it would chain a re-publish onto a
  branch that may be deleted. So for an archived parent the check says "on target" while
  a re-publish of that bundle would be refused — the safe direction (no false hold).
- **Unknown-parent hold has no `pdca publish <id>` step,** on purpose (see finding 1). A
  reviewer may prefer trusting the recorded base there; that is the one design choice in
  this attempt the brief does not settle directly.
- **`flow.flow()`** (the single-bundle library driver, `flow.py:848`, not a CLI route) is
  not covered; it has no holds map.
- **Open old PR after an iterate.** The digest-mismatch line says to close it first;
  adopting it instead is #928.
- **A stray log file.** Early in this attempt I wrote one gate log to
  `/tmp/claude-verify-926.log`, outside the roots I may write. I did not delete it (no
  `rm` from Do); it holds only that run's test output.
