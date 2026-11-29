# Build notes — issue #926 (no-pr-hold), iteration 3

Base: the worktree at `665fae3` (`pdca-integrate: issue_911`): main 43b112c + #782 + #865 +
#911, the fold the brief names as `$PDCA_VERIFY_BASE`. Every `path:line` below is on that
base with `patch.diff` applied, unless it says "base". Paths are under
`template/src/pdca_harness/` unless they start with `docs/` or `template/tests/`.

This attempt starts from iteration 2's patch (`iteration-v2/patch.diff`, applied cleanly)
and changes what the iteration-2 carry-forward's three findings point at. Where the check
runs, the hold kind, the terminal-filter hold, the `_publish_stacked` digest, the target
rule and the docs from iteration 2 stand; the reviews found no defect in them.

## The three carry-forward findings, and what changed

I checked each fix against iteration 2's production code directly: I put this attempt's
tests over iteration 2's `flow.py` / `publish.py` / `cli.py` (temporary commit `6eb4f2f`,
then reset to `665fae3`; HEAD is the base again and the tree holds this patch) and ran
`engine/scripts/run-verify.sh`. Its green leg failed exactly six cases, each on its
finding's symptom:

| Finding | Test (`template/tests/test_flow_no_pr_hold.py`) | Against iteration 2 |
|---|---|---|
| 1/3. two `flow: note` lines (adversary P2, stack mode) | `test_a_legacy_record_named_and_counted_as_a_merged_prerequisite_gets_one_note` (`:351`) | `2 != 1` (notes) |
| 1/3. same, code review's `pdca flow P S` shape (merge mode, plain `Depends on`) | `test_merge_mode_gives_a_legacy_named_prerequisite_one_note_too` (`:354`) | `2 != 1` |
| 1/3. the one note left keeps #865's step | `test_a_run_that_did_not_push_…_and_a_rerun_trusts_it` (`:319`, one assert added) | note had no step |
| 2. archived parent + stale digest: step publish refuses | `test_an_archived_stacks_on_parent_comes_first_in_the_step_for_a_rebuild` (`:513`) | line said only `pdca publish S` |
| 2. same class: parent with no branch, S has no record | `test_a_stacks_on_pr_whose_parent_has_no_branch_on_record_is_held_for_that` (`:535`, second half added) | line said "Publish it with `pdca publish S`" |
| code review, low: unreadable patch + no-digest record trusted | `test_a_patch_diff_that_cannot_be_read_is_held_not_trusted` (`:559`) | `0 != 3` |

Log of that run: `results/issue_926/build-verify-vs-v2.log` (lines 233-306).

### 1 and 3. One note set per run, shared by both note writers

Both findings are one defect: the no-PR check's note (`_no_pr`) and #865's merged-prerequisite
note (`_note_no_digest`, `flow.py:1450`) kept separate "already said" stores, so `pdca flow L X`
(L named and COMPLETE with a pre-digest record, X depending on L's merge) printed both.

- New `_NoPrCheck` (`flow.py:2713-2724`), a two-field dataclass in the style of #782's
  `_SameWave` (`flow.py:136-149`, base): `answers` (iteration 2's map, bundle name → hold
  reason) and `noted` (the run's set of bundles a no-digest note was printed for).
- `flow_ids` creates it (`flow.py:4695`) and hands it to `_drive_and_act`
  (`no_pr_checked`, `flow.py:4038`). `_drive_and_act`'s `noted`, which #865 passes to
  `_merge_prereqs` and `_runnable` (and so to `_released` → `_note_no_digest`), is now that
  same set (`flow.py:4101`); a dry run, which runs no no-PR check, keeps a fresh set as
  before.
- `_no_pr` takes `noted` (`flow.py:2747-2748`), prints its note only when the bundle is not
  in it, and adds it (`flow.py:2819-2830`). `_note_no_digest` already skips a name in the set
  (`flow.py:1464-1465`). So whichever reader reaches the record first prints the one note.
- Because the no-PR note now suppresses #865's note in that run, it carries the same step
  #865's note gives for a bundle rebuilt after its PR (re-publish; if publish refuses,
  rebuild), `flow.py:2822-2827`. Without that, `pdca flow L X` would print less than the base
  prints for it today (the base prints #865's note with the step). `Onto branch` records get
  the step that works for them ("while that PR is open").

Why a dataclass and not a second keyword: the one object goes where iteration 2's map
already went (`_check_no_pr`, `_adoptable`, `_adopt_split_children`, `_drive_and_act`), so
none of them gains a parameter; only `_no_pr` takes `noted`. A separate `noted=` keyword
would add one to each of those four, plus their four call sites that pass it on (8 more
changed lines), to carry the same set beside the map.

### 2. Two readers of a `Stacks on` parent's branch: one reader, and steps that work

The review's "simplest fix" was to give publish's `_stacks_on_branch` the `cfg.find_bundle`
lookup so publish also chains onto an archived parent. I did not, because the base states
the opposite rule on purpose, at `waves.py:106-111` (base): "a `Stacks on` parent must be an
ACTIVE bundle — the dependent bases its worktree + stacked PR on the parent's *live*
published branch, read from the active bundle by publish._stack_base_branch — so resolve
Stacks on against bundle() (an archived-only stack parent stays rejected)".

Cost of the rejected change, counted: the edit itself is one line (`cfg.bundle` →
`cfg.find_bundle` in `_stacks_on_branch`), but `_stacks_on_branch` has three more readers
whose behaviour it would change for an archived parent: `publish()` (`publish.py:238`, now
chains a PR onto the archived parent's branch instead of refusing), `_stack_base_branch`
(`publish.py:770`) → Do's worktree base (`worktree.py:96`) and drift (`drift.py:67`), and
`cut_base` (`publish.py:799`) → #782's accept-time check (`integrate.py:843`). To keep the
scheduler consistent, `waves.py:111` and its comment would change too, with new tests for
the worktree, drift and `cut_base` cases. That changes a documented scheduling rule, outside
this brief's Scope (which names only the `_publish_stacked` digest in `publish.py`).

What I did instead (the review's second option, "word the hold line for that case so it does
not point at `pdca publish`"), plus the one-reader part of its first option:

- `_stacks_on_branch` gets a keyword `archived=False` (`publish.py:807-819`): publish's
  three callers are unchanged and still read an active parent only; `archived=True` reads
  through `cfg.find_bundle`. It also gets iteration 2's `isinstance` guards, so a record that
  is not a dict, or a `branch` that is not a non-empty string, reads as "no branch" (before,
  a non-dict record raised `AttributeError` in publish; that is the only behaviour change
  for publish, and only for a corrupt parent record).
- `pr_target` calls it (`publish.py:849-850`) instead of re-implementing it. So the check
  and publish read the branch with one function; the only difference is where they look,
  and that is a named parameter with the reason in its docstring.
- `_publish_cmd` (`flow.py:2727-2744`) words the `pdca publish <id>` step. It asks
  publish's own reader (`publish._stacks_on_branch(cfg, d)`, active only) whether publish
  would find the parent's branch. When the check found it only in the archive, every step
  that names `pdca publish <id>` says what must come first: "(publish refuses it while its
  `Stacks on` parent P is archived, as it chains a PR only onto an active parent's branch:
  first move …/completed/issue_P back to …/issue_P, or drop that `Stacks on` from the
  brief)". The two can only differ when the active parent dir is missing and the archived one
  exists, since `cfg.find_bundle` returns the active path whenever it exists
  (`config.py:536-540`).
- The parent-has-no-branch hold now comes before the record checks (`flow.py:2786-2790`).
  In iteration 2 it came after them, so a `Stacks on` bundle with no record, no `pr_url`
  or no push this run got "Publish it with `pdca publish S`", which publish refuses
  (`publish.py:239-242`). The line now names the parent step whatever the record says.
- The test for finding 2 follows the step and shows it works: with P archived,
  `pdca publish S` returns 1 (refused, as the line says); after moving P back it returns 0,
  and the re-run is clean (`test_flow_no_pr_hold.py:530-533`).

The archived-parent guard from iteration 1 (`test_a_stacks_on_pr_stays_clean_once_its_parent_is_archived`,
`:504`) still passes: a record on the archived parent's branch with the right digest is clean.

### Smaller items from the iteration-2 code review

- **Unreadable `patch.diff` was trusted** when the record had no digest (the review's low
  item). Now held, before anything else is judged (`flow.py:2783-2785`): "its patch.diff
  cannot be read, so no PR is known to hold it. Restore that file, then re-run." This goes
  past the letter of the brief's fail-closed rule (which names records), so I am flagging
  it. It follows the codebase's own rule for such a patch (`merged.has_patch`,
  `merged.py:251-256`: "neither", merge mode waits on it), and publish cannot read it either
  (`publish.py:175`). Iteration 2's inner `patch_hash(d) is None` branch is gone: with the
  early hold it could only be reached by a race.
- **Double write of a no-PR hold** (cleanup). `flow_ids` no longer writes `holds[iid]`
  itself; `_no_pr_holds` (`flow.py:2847-2852`) is the one writer and builds every key the
  way the results map does. It runs at `flow_ids`' early return (`flow.py:4744`), at
  `_drive_and_act`'s early return (`flow.py:4064`) and at its end (`flow.py:4398`), which
  are `_drive_and_act`'s only returns (the one `raise` is `PreflightError`,
  `flow.py:4180`, which fails the run anyway).
- **A step publish cannot take, on the exception path.** When the brief cannot be read,
  publish cannot read it either (`publish.py:182`), so that line now says "Fix what that
  names, then re-run." (`flow.py:2780-2782`) instead of `pdca publish <id>`.

## Not changed, and why

- **The hold for a record with an empty `pr_url` while a PR is open** (adversary,
  NEEDS-HUMAN [human]). It is in `deferred-findings.json` for the human, not build work, and
  adopting an open PR is #928. Unchanged.
- **`merged.py` docstrings** (`merged.py:106-108`, `:288-289`) still say publish writes no
  digest for an `Onto branch` record. The brief says `merged.py` is not edited.
- **#843 annotation** (the brief's Supersedes): a tracker write at publish time, not done
  from Do.
- **`flow.flow()`**, the single-bundle library driver, has no holds map; not a CLI route.

## The whole change, in brief

An accepted bundle whose accepted patch is on no PR against its target is held `"no-pr"`
(`flow.py:2710`), so `cli._results_rc` exits 3 (`cli.py:711-757`, unchanged code; its
docstring `cli.py:724-740`). The check (`_no_pr`, `flow.py:2747-2831`) reads files only.
It runs at the end of a driven run for each accepted bundle with the run's `pushed` set,
skipping one the fold held `"unpushed"` (`flow.py:4370-4378`); at `flow_ids`' terminal
filter, where the hold line replaces the `rm -rf` hint (`flow.py:4710-4711`,
`_terminal_hint` `flow.py:2703`); and for a COMPLETE split child `_adoptable` reaches
(`flow.py:3277-3278`). Only where the run publishes for real (`flow.py:4038-4039`,
`:4695`). `_publish_stacked` records `merged.PATCH_DIGEST` (`publish.py:549-552`, `:573`).
Docs: `docs/07-crosscutting.md:852-901`, `docs/08-command-reference.md:25-26`, `:89-100`,
`docs/11-troubleshooting.md:106-127`; `cli.py:172-180` (flow epilog).

Docs changes this round: the archived-parent step and the unreadable patch
(`docs/07-crosscutting.md:868-880`, `docs/11-troubleshooting.md:117-122`), and "one note a
run, also when the same run counts that PR's merge for a dependent"
(`docs/07-crosscutting.md:891-895`).

## Two existing tests changed (fixtures, not expectations) — unchanged from iteration 2

- `template/tests/test_merge_resume_stranded_prereq.py:264-276`: its `_publish_bundle` stub
  said "pushed" and wrote no record; it now writes the record real publish writes.
- `template/tests/test_flow_dependency_scoped_bases.py:156-166`: its stub recorded
  `org/repo @ main` for every bundle; it now records the brief's own target.

Both pass with and without the production change.

## The test file — `template/tests/test_flow_no_pr_hold.py` (23 cases)

Drives `cli._flow` on `StackFoldGit`, loaded by path as
`test_flow_same_wave_conflict.py:36-39` does. Stubbed: `flow._drive_wave` (build + accept),
`publish.draft_texts` (the T4 pre-pass, failed on demand), `leaves.do_plan_batch`,
`publish._warn_if_squash_only`, and `gh` in front of `subprocess.run` (`gh pr view` of a url
in `merged_prs` now reads MERGED, `:175-178`). Not stubbed: `flow._publish_bundle`,
`publish.publish` / `_publish_stacked` (real `git push` to the bare `origin`), the check,
the terminal filter, adoption, `merged.merged_into`, `cli._results_rc`. Imports are modules
on the base only (`cli, driver, flow, leaves, publish, split, state`); the brief listed
`config, merged`, and I use `driver`, `split` and `leaves` instead, as iteration 2 did.

## Evidence

All runs through the project's own scripts in `engine/scripts/`, each under `timeout`, on
the final patch.

- `run-verify.sh` (C4): `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`
  (`build-verify.log:680`). Green leg: 25 + 23 + 142 tests OK. Red leg: the new file
  `FAILED (failures=13)`, all 13 `AssertionError`; the two fixture files OK.
- `run-verify.sh` with iteration 2's production code under these tests: green leg `FAILED
  (failures=6)`, the six cases in the table above (`build-verify-vs-v2.log`).
- `run-suite.sh` (T3): root suite `Ran 52 tests … OK`; driver suite `Ran 3052 tests …
  OK (skipped=2)` (iteration 2: 3048; +4 new cases). `PDCA-EVIDENCE: root suite OK,
  driver suite OK` (`build-suite.log:2287-2291`). A first foreground attempt was cut off by
  the tool during the copier render test (exit 144, no test result); the background re-run
  above is the one that counts. Two text-only edits came after it started (the test
  module's docstring and a reflow of `docs/07-crosscutting.md:896-901`); C4 and T2 were
  re-run after them, T3 was not.
- `run-prod-path.py` (C5): `1 added driver-suite test(s) import the production package
  'pdca_harness'`.
- `run-docs-check.sh` (T2): `docs lint clean, site render + link audit clean` (70 pages).
  The target's two other `docs-check.yml` checkers, run from the base commit as its CI does
  (`git show 665fae3:<checker> | python3 -I -`): `docs_links: 631 relative links in 76
  Markdown files, 0 broken`; `adr_index: 14 ADRs, 0 problems`.
- Commit-readiness: the target has no pre-commit config, no active git hooks (only
  `*.sample` in the common hooks dir) and no formatter or linter config. `git diff --check`
  is clean and no added Python line is over 100 columns.

## Self-refutation (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks (`cli.py`,
  `flow.py`, `publish.py`) in place and re-runs the tests: 13 of the 23 cases fail — (a),
  (b), (b) `Onto branch`, (c), (d), (e), the read-once case, (f), (h), the
  parent-with-no-branch case, the archived-parent step, the unreadable patch, and the stale
  merge marker. Every failure is an `AssertionError` (the module loads; "Ran 23 tests"). The ten that stay green are the
  guards: (g), (h2), the (i) guards, the archived-parent and `wave_mode`-switch guards from
  iteration 1, and the two one-note cases, which pass on the base too because the base has
  only #865's note; they fail against iteration 2 (`2 != 1`), which is the defect they bind.
- **(b) Production path? Yes.** `cli._flow` → `flow.flow_ids` → `flow._drive_and_act` → the
  real `flow._publish_bundle` → the real `publish.publish`, with real `git push` to a bare
  `origin`. The note cases run the real `_runnable` → `_released` → `merged.merged_into` →
  `_note_no_digest` path (only `gh pr view` is stubbed, to MERGED). The archived-parent case
  runs the real `pdca publish` (`publish.publish`) for its refusal and its success.
- **(c) Fixture includes the fault? Yes.** One-note cases: L's record is a real
  pre-digest record with a PR, the PR reads MERGED, and X really depends on it (X is built
  and published, asserted). Archived parent: S's first record is written by a real publish
  chained on P's branch (asserted), S is iterated with the production
  `driver._archive_iteration`, rebuilt and accepted, and P is really moved to
  `results/completed/`. Unreadable patch: the bytes are not UTF-8, the state that makes
  `merged.has_patch` return `None`.

## Files I wrote outside the three artifacts

In the bundle directory: `build-verify.log`, `build-verify-vs-v2.log`, `build-suite.log`
(the runs above). I did not delete them (no `rm` from Do). The worktree holds only the
patch's files; the new test file is marked intent-to-add (`git add -N`) so `git diff` shows
it.
