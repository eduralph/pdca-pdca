# Build notes — issue 843 (`wave_mode = "none"`), iteration 3

Target: eduralph/pdca-harness, built in the worktree `$PDCA_WORKTREE` on the stack base
`pdca-integration/main-r779a4b382b38` (69ebb8d = main 43b112c + the folds of 671, 782, 865;
842 is on main as #860). Every `path:line` below is on that tree with the patch applied. The
brief's own line numbers were taken on an older `origin/main`; 782 and 865 moved most of
them, so the citations here are re-taken.

This round starts from the iteration-2 patch (applied unchanged: `git diff` was byte-identical
to `iteration-v2/patch.diff` before any edit) and fixes the one finding of the iteration-2
carry-forward. Everything earlier rounds built is kept and summarised at the end, so this
file stands on its own.

## What changed this round, and why

### The run's own no-PR check goes by what the run did, before it reads the record

Finding: in the run, the "no-pr" check read only `publish.json`. Take a bundle whose earlier
record has a `pr_url` but no `patch_digest` (written before #865). It is rebuilt and accepted,
and this run's publish of it fails before the push (texts not ready, or `git apply` fails).
The old record is still on disk, has no digest to compare, so it was trusted ("counts as
published") and the run exited 0 while the accepted rebuild was on no PR.

Fix, 3 places in `template/src/pdca_harness/flow.py`:

- `_no_pr_why(d, *, pushed=None)` (`flow.py:2707-2749`). After the two exemptions the brief
  defines (no patch, `:2725-2726`; no usable target, `:2727-2729`), a bundle not in `pushed`
  is held before its record is read (`:2730-2732`), with the reason "its publish pushed no
  branch this run; any PR on its record holds an earlier attempt". The docstring says what
  `pushed` is and that `None` means a re-run, which has only the record (`:2720-2724`).
- `_held_no_pr(d, *, pushed=None)` passes it through (`flow.py:2752-2762`).
- The end-of-run check passes the run's own set: `_held_no_pr(d, pushed=pushed)`
  (`flow.py:4275-4283`, with a comment saying why).

The terminal path that re-checks a finished bundle on a re-run (`flow.py:4594-4605`) still
calls `_held_no_pr(d)` with no `pushed`. It only has the record, and the brief binds that a
record with no digest is trusted there, with one note.

Why `pushed` is the right set. It is filled at `flow.py:4169` only when `_publish_bundle`
returns True, and `_publish_bundle` (`flow.py:1065-1088`) returns True only if this call
wrote `publish.json` and did not raise. Every way `publish()` returns 0 without writing a
record is either one of the two exemptions (no patch, `publish.py:181-186`; no target with
`skip_if_no_target`, `publish.py:189-195`) or a dry run (`publish.py:342-361`,
`publish.py:533-546`), and `_checks_prs` (`flow.py:2699-2704`) is False in a dry run. Under
`_checks_prs` (which requires `do_publish`), every bundle the run accepts goes through
`to_publish` (`flow.py:4139`) and is either published or reported "texts not ready"
(`flow.py:4171`). So "owes a PR and is not in `pushed`" means exactly "this run's publish of
it wrote no record": texts not ready, or `publish()` stopped before its record write (apply,
commit, push, `_check_repo`, the host-CI gate, an `Onto branch` with no open PR), or it raised.
A failed `gh pr create` after the push still writes the record (`publish.py:467-481`), so it
is in `pushed` and the record check holds it on its empty `pr_url`, as before.

What this changes, stated plainly: in the run, a bundle that pushed is judged by the record
this run just wrote, which carries the current digest. So the digest comparison and the
no-digest note now matter only when a finished bundle is checked again on a re-run. The run's
verdict can differ from a re-run's only in the case the finding names (a pre-#865 record plus
a publish that failed before its push): the run holds the bundle, a re-run trusts the old
record with the note. That is the brief's ruling for records with no digest; docs 07 and 11
now say it.

Stack mode already has this rule: `integrate.unpublished(accepted, pushed=pushed)`
(`integrate.py:278-288`, used at `flow.py:4201`) holds a bundle not pushed this run because
"an earlier attempt's publish.json may still name the old, rejected branch".

Ruled out:

- Reusing `integrate.unpublished` for the "none" check. Not on cost: its `_has_patch`
  (`integrate.py:208-211`) raises on a `patch.diff` that does not decode, where
  `merged.has_patch` (`merged.py:253-263`), which `_no_pr_why` uses, returns None and goes on.
  The end-of-run code is not inside `_isolate`, so a raise there would end the run with a
  traceback. And it would split the brief's definition of "owes a PR" across two functions.
- Passing `published` as well and holding only bundles in `published` but not in `pushed`.
  Under `_checks_prs` every accepted bundle is in `published` (`flow.py:4139-4174`), so the
  second set would change no outcome and add a parameter to two signatures.
- Making the re-run hold too (for example by comparing the record's mtime with
  `patch.diff`'s). The brief's Definitions bind "a record with no digest ... is trusted", and
  mtimes are not reliable across copies and checkouts.
- Having the flow clear `pr_url` in the old record when a publish fails. `merged.py` and
  `integrate._published_ref` read that record in every mode, so this would change stack and
  merge behaviour, which the brief rules out.

### Test

New `test_a_rebuild_whose_publish_pushed_nothing_is_held_whatever_its_old_record_says`
(`template/tests/test_flow_wave_mode_none.py:472-498`), placed after the no-digest re-run case
it pairs with. Two bundles, each with a real earlier attempt: branch `fix/<id>` on origin and
a record with a `pr_url` and no digest (`_earlier_attempt(..., digest=False)`). The run
rebuilds both, and each publish then stops before its push in a different way:

- A: its texts fail (the flow's "publish texts not ready" path, `flow.py:4171`, where
  `_publish_bundle` is never called);
- B: a commit on `main` already adds `B.txt`, so `git apply` of the rebuild fails inside the
  real `publish()` (rc 1, no record, `flow.py:1084-1086` prints "publish did not complete").

It asserts, for each: exit 3 and the `"no-pr"` hold line with `pdca publish <id>` and no
`rm -rf` (the shared `_held_no_pr` helper); the hold reason says "pushed no branch this run";
the old record is unchanged (its URL, no `patch_digest`); and the old PR's branch still holds
"earlier attempt", not the rebuild. Also: no "counts as published" note in the run, and no
`gh pr create` call. It also checks that each publish failed where the test meant it to
(texts message for A; "patch may not apply" and "publish did not complete" for B).

The test module docstring now says the no-digest trust applies to a re-run, and that the run
that accepted the bundle holds it when its own publish pushed nothing
(`test_flow_wave_mode_none.py:11-18`).

### Docs

- `docs/07-crosscutting.md:1191-1205`: the reasons for the hold now read "its publish
  stopped before the push (its texts failed, or its patch no longer applies)", and after the
  no-digest sentence: "Only a re-run has to trust it: the run that accepts a bundle knows
  whether its own publish pushed, and holds the bundle when it did not, whatever an earlier
  attempt's record says." The paragraph is re-wrapped.
- `docs/11-troubleshooting.md:108-118`: same reason list, plus what a user sees on a re-run
  of such a bundle (the note) and what to do (publish it anyway).

- Two short summaries said a re-run "holds it again until that is done", which is not true for
  a record from before the digest (a re-run trusts it). Both now say so:
  the `cli._results_rc` docstring (`cli.py:730-738`) and the `"none"` comment in
  `template/pdca.toml.jinja:147-153` (whose reason list also now reads "its publish failed"
  rather than only "`gh pr create` failed"). The template change is why the root suite was
  run again on the final tree (below).

`docs/08-command-reference.md:88-94` and `docs/09-configuration-reference.md:54` describe the
hold in general terms that stay true, and are unchanged this round.

## Evidence

All runs go through the project's own runners (`engine/scripts/run-verify.sh`,
`run-suite.sh`, `run-docs-check.sh`) from the instance root, with absolute `PDCA_BUNDLE` and
`PDCA_WORKTREE`.

### Red → green (C4, `run-verify.sh`) on the final `patch.diff`

- green leg: `test_config_wave_mode` 3 OK; `test_flow_out_of_batch_prereq_hold` 43 OK;
  `test_flow_wave_mode_none` 25 OK.
- red leg (every production hunk reverted, tests kept): `test_config_wave_mode` errors on
  `wave_mode = "none"` (842's `ValueError: ... is not one of stack | merge`);
  `test_flow_out_of_batch_prereq_hold` 43 OK (only its comments change, so it is green on both
  legs); `test_flow_wave_mode_none` `FAILED (failures=22, errors=3)`, all on assertions or a
  `KeyError: 'patch_digest'`, none on import. The new case fails there with `0 != 3`.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0. Afterwards `git diff`
  in the worktree was byte-identical to `patch.diff`.

### The new test is red on the previous attempt's code, and only it

That C4 run reverts the whole patch, so it does not by itself show the new test catches this
round's fix. Two hand mutations, each run through `run-verify.sh` (its green leg runs the
tests on the tree as it is), then undone:

| Mutation | Result |
|---|---|
| End-of-run call back to `_held_no_pr(d)` (no `pushed`): the iteration-2 behaviour | only the new test red: `0 != 3`. Its stderr shows both publishes failing ("publish texts not ready" for A; "step failed: … apply … patch may not apply" and "publish did not complete (rc 1)" for B), then `flow: note — issue_A's publish record carries no patch digest … it counts as published.` and the same for B: the finding's bug, reproduced |
| The `pushed` check moved above the two exemptions | only the (e2) guard red: `test_a_close_and_a_bundle_with_no_target_are_no_pr_holds`, `3 != 0` (the close bundle X held) |

Each run: the other 24 cases of the file and the two other files stayed green. After both,
`git diff` in the worktree was byte-identical to `patch.diff` again.

### Whole suites (`run-suite.sh`) and docs (`run-docs-check.sh`)

Final tree (after the `cli.py` docstring and `pdca.toml.jinja` comment edits; C4, docs and
suites all re-run on it in one go, and `git diff` was byte-identical to `patch.diff` after):

- `run-suite.sh`: root suite (render + update-compat, copier present, needed because
  `template/pdca.toml.jinja` changes) `Ran 52 tests … OK`; driver suite
  `Ran 3052 tests … OK (skipped=2)`; `PDCA-EVIDENCE: root suite OK, driver suite OK`. 3052 is
  last round's 3051 plus the new case. No test this patch adds or edits has a skip, so both
  skips come from untouched files. Stack and merge modes stay green (leg (i)).
- `run-docs-check.sh`: `render_site: link audit OK`,
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.
- `run-verify.sh`: same result as above, `PDCA-EVIDENCE: C4 PASS`.

The same three were also green on the tree before the two summary edits (driver suite 3052
OK, root 52 OK).

### Commit-readiness

The target has no formatter config and no pre-commit hook (no `.pre-commit-config.yaml`; no
`[tool.ruff]`/`black`/`isort`/`flake8` section in any tracked `pyproject.toml`, `setup.cfg` or
`tox.ini`), and no workflow under `.github/workflows/` lints Python. The docs checks the
`docs-check` workflow runs are what `run-docs-check.sh` runs (clean). `docs/design/**` is not
touched (`docs-immutability`). `git diff --check` is clean, and no added Python line is over
100 columns. DCO sign-off belongs to the publish commit (`git commit -s`, `publish.py:318`).

## Self-refutation (the three questions)

- **(a) Genuine red?** Yes. With every production hunk reverted, 22 failures and 3 errors in
  the new file, each on an assertion or the missing digest key, never on an import; 842's
  config test errors on `"none"`. For this round's fix alone: with only the end-of-run call
  put back to the iteration-2 form, the new test is red (`0 != 3`) and nothing else is. The
  cases that stay green on the full revert are the guards the brief names: (e2) close / no
  target, (e3) the CSV sweep re-run, (h) the dry run, and the stack-mode (f) guard.
- **(b) Production path?** Yes. The case runs `cli.main` → `flow.flow_ids` →
  `_drive_and_act` → the real `_publish_bundle` → the real `publish.publish` (command mode)
  with real git against a bare origin, then the real end-of-run `_held_no_pr`/`_no_pr_why`.
  Only Do/Check/sign-off (`flow._drive_wave`), text drafting (`publish.draft_texts`, which is
  how A's texts fail) and `gh` are stubbed, plus `Config.load` returning the fixture's real
  `Config`. B's failure is a real `git apply` failure inside `publish()`.
- **(c) Fixture includes the fault?** Yes. Both bundles have a real earlier attempt: a branch
  on origin and a record with a `pr_url` and no `patch_digest` (the stale, pre-#865 record the
  finding is about). Both are really rebuilt with a different patch. Both publishes really
  fail before the push, by the two routes the finding names, and the test asserts each one
  failed where intended and that the old branch still holds the earlier attempt.

## Work kept from iterations 1 and 2 (summary, line numbers re-taken)

- (b) `config.py:734-744`: `"none"` joins 842's allowed set, message `stack | merge | none`;
  842's test moves `"none"` to the accepted case and adds `"None"` to the refused one
  (`template/tests/test_config_wave_mode.py:48`, `:62`).
- Wave-boundary checks made mode-explicit in `flow.py`: carry `:3959` (`== "stack"`),
  `hold_unmerged` `:3977` (off under "none"), `own_bases` `:3982` (`== "stack"`), same-wave
  accept check `:4123` (`== "stack"`; #782 was folded in after the brief was written), fold
  `:4192` (`elif == "stack"`; "none" does nothing).
- (c)/(c2)/(c3) `waves.py`: strict refusal `:102-107`, shared reason and ways out `:187-194`,
  `none_mode_edges` `:202-217`, tolerant hold `:435-440`. `cli.py:675-681` (exit 2) unchanged.
- (d) `publish._wave_marker` `publish.py:832-842` gates the marker under "none" for
  `publish()` `:244`, `_stack_base_branch` `:815-829` (the Do worktree and drift read through
  it) and `cut_base` `:870`; `gates.py:568-570` for `$PDCA_VERIFY_BASE`. The one-argument
  accessors, `integrate.py:956` and the `Stacks on` fallback are unchanged.
- Digest: the new-PR writer got it with 865 (`publish.py:401`, `:471`); this patch adds it to
  `_publish_stacked` (`publish.py:576`, `:597`), with 865's docstrings and note reworded
  (`flow.py:1447-1468`, `merged.py:55`, `:107-110`, `:291`). Tested under "none" (an iterated
  `Onto branch` bundle held) and under "stack" (`merged.merged_into` counts a merged `Onto
  branch` commit only for the patch it carries).
- (e) `flow.py:2694-2762` (`NO_PR_HOLD`, `_checks_prs`, `_no_pr_why`, `_held_no_pr`), end of
  run `:4275-4283` and `:4293`, terminal path `:4594-4605` (hold line instead of the `rm -rf`
  hint). `cli._results_rc` needed no logic change; its docstring and help text name `"no-pr"`
  (`cli.py:172-178`, `:639-643`, `:694-697`, `:730-738`).
- (f) under "none" only, `publish.py:435-462`: gh's stderr printed first; the lookup
  `_open_pr_holding` (`publish.py:627-639`, exception-safe) asks `gh pr list` for
  `baseRefName` too (`_pr_list_cmd(..., base=True)`, `:615-624`) and `_existing_pr` takes a PR
  only into `pr_base` (`:642-665`). The `Onto branch` path's `gh pr list` argv is unchanged.
- (g) `cli.py:1106-1111`.
- Docs: `template/pdca.toml.jinja:111-153`, `docs/07-crosscutting.md` (intro, exit-3
  paragraph, the `"none"` bullet `:1170-1216`), `docs/08-command-reference.md:88-94`,
  `docs/09-configuration-reference.md:54`, `docs/11-troubleshooting.md:76-82`, `:108-118`,
  `template/PCDA/quality-cycle/08-glossary.md:290-300`, `09-parallel-lanes.md:65`, `:71`.

## Residual risks for sign-off

- The one case where the run and a re-run disagree: a bundle whose record predates #865 (no
  digest), rebuilt, whose publish then fails before the push. The run holds it (exit 3); the
  same command re-run trusts the old record and exits 0 with the note "whether its PR … holds
  the accepted patch.diff cannot be confirmed; it counts as published". This follows the
  brief's ruling for records with no digest, and docs 11 tells the user to publish such a
  bundle anyway. Only bundles last published before #865 can reach it.
- The lookup in (f) still runs on any failed `gh pr create`, by design. A PR it records is one
  from this head into this base, so it is the PR this create asked for. If GitHub ever
  allowed two open PRs with the same head and base, the first listed would be taken.
- The `"no-pr"` check reads files only and runs after Act, with the other end-of-run reports.
  Act could change its answer only by editing `publish.json`; for a bundle that pushed no
  branch this run, not even that, since that verdict comes from the run's own `pushed` set.
- 842's test: besides moving `"none"` to the accepted case, iteration 1 added `"None"` to the
  refused list. Small; drop it if you want the move only.
