# Build notes — issue 843 (`wave_mode = "none"`), iteration 2

Target: eduralph/pdca-harness, built in the worktree `$PDCA_WORKTREE` on the stack base
`pdca-integration/main-r779a4b382b38` (69ebb8d = main 43b112c + the folds of 671, 782, 865;
842 is on main as fe88b34 / #860). Every `path:line` below is on that tree with the patch
applied. The brief's own line numbers were taken on an older `origin/main`; 782 and 865
moved most of them, so the citations here are re-taken.

This round starts from the iteration-1 patch (applied unchanged, then edited) and fixes the
four findings of the carry-forward. Everything iteration 1 built is kept; it is summarised at
the end so this file stands on its own.

## What changed this round, and why

### 1. The (f) lookup now takes only a PR into the same base, and prints gh's own error

Finding: the lookup took any open PR whose head was `owner:branch`, whatever its base, and
the record then said `"base": pr_base`. With an iterate that moved the brief's target from
`main` to `develop` and a transient `gh pr create` failure, the record named the old
`fix/A → main` PR as the bundle's PR into `develop`, rc 0, no hold.

- `publish.py:615-624` `_pr_list_cmd(repo_spec, branch, *, base=False)`: with `base=True` the
  `--json` list also asks for `baseRefName`. The `Onto branch` path still calls it without
  `base` (`publish.py:521`), so its `gh pr list` command is byte-identical to before.
- `publish.py:642-665` `_existing_pr(..., *, base="")`: with a `base`, a PR matches only if
  `baseRefName == base` (`:663`). Without one (the `Onto branch` caller, `publish.py:553`),
  nothing changes.
- `publish.py:627-639` `_open_pr_holding(repo_spec, branch, owner, base)` asks with
  `base=True` and passes the base; the call site passes `pr_base` (`publish.py:449`), the
  same value `gh pr create --base` got and the record writes.
- `publish.py:435-436`: for any non-zero `gh pr create`, gh's stderr is printed first. In
  stack and merge modes the output is the same as before (stderr, then the `!!!` block);
  under "none" the found-PR case now shows gh's words too.
- `publish.py:453-455`: the found-PR line now reads "`gh pr create` failed, but <branch> has
  the open PR <url> into <base>, which now holds the pushed work; recorded as this bundle's
  PR." The old "opened no new PR" was wrong when the create went through on the host and
  then reported an error.
- The comment at `publish.py:437-448` now says why the lookup may run on any failure: GitHub
  keeps at most one open PR per head and base, so an open PR from this head into this base
  is the PR this `gh pr create` asked for, whatever the error was, and its head is the branch
  just pushed.
- Docs: `docs/07-crosscutting.md:1202-1212`, `docs/11-troubleshooting.md:112-113`,
  `template/pdca.toml.jinja:150-152`, and the `publish()` docstring
  (`publish.py:155-160`).

Ruled out: running the lookup only when gh's stderr says "already exists". It would parse
free text that gh does not promise to keep stable, and the brief's third (f) case needs the
lookup to run when `gh pr create` raises (no text at all) so that the exception-safety is
real. With the base check, the reviewer's 502 case is closed without parsing anything: the
only PR that can match is the one into `pr_base`.

Ruled out: adding `baseRefName` to the shared field list for every caller. That is a
one-line edit of the `--json` string, against 3 added lines here (the `fields =` line and two
docstring lines in `_pr_list_cmd`, plus `base=True` at its one new caller). But it would
change the `Onto branch` path's `gh pr list` argv in every mode, which leg (i) does not
allow.

### 2. Test for the digest on an `Onto branch` record, and what it changes in every mode

Finding: removing `merged.PATCH_DIGEST: digest` from `_publish_stacked` (`publish.py:597`)
left the whole suite green.

- New `test_an_onto_branch_commit_records_its_digest_and_an_iterate_of_it_is_held`
  (`template/tests/test_flow_wave_mode_none.py:430`): under "none", a real `Onto branch`
  publish (commit on `feature/x`, no `gh pr create`) writes `mode: "stacked"` with
  `patch_digest` = sha256 of `patch.diff`; then the bundle is sent back before Do with its
  record kept, rebuilt, and its texts fail, so the run and the same command re-run both
  hold it `"no-pr"` with `pdca publish P` and no `rm -rf`.
- New class `OntoBranchDigestInStackMode` (`test_flow_wave_mode_none.py:603-628`), under
  `"stack"`: `pdca publish P` of an `Onto branch` bundle, its PR merged, then
  `merged.merged_into(cfg, "P", "", "")` is True for the patch it carried and False, with
  "an older attempt" on stderr, once `patch.diff` is rebuilt.

What the reviewer said leg (i) undersells, stated plainly for sign-off: in stack and merge
modes there is one behaviour change beyond the record key. A dependent with no usable target
of its own, whose prerequisite is an `Onto branch` bundle published after this change and
later rebuilt without re-publishing, is now held as "an older attempt" instead of released
with a note (`merged.py:144-151` reading the new key through `for_this_patch`,
`merged.py:284-295`). For a dependent with a target nothing changes: `counts_into` already
refuses a `"stacked"` record (`merged.py:138-143`). `flow._note_no_digest` no longer fires for
new `Onto branch` records, since they carry a digest. This is the direction #865 chose for
new-PR records, and the brief makes the digest binding for both writers.

Stale text this made false, fixed: `docs/07-crosscutting.md:1026-1029` ("publish records no
digest for an `Onto branch` commit"), and two comments in
`template/tests/test_flow_out_of_batch_prereq_hold.py` (`:16-18`, `:598-601`). That file's
assertions are untouched and still pass.

### 3. Test for the `same_wave` guard

Finding: putting `cfg.wave_mode == "stack"` back to `not merge_mode` at `flow.py:4113` left
all tests green, because the `_drive_wave` stub dropped `same_wave`.

- The stub now records the `same_wave` it is handed (`test_flow_wave_mode_none.py:206-210`),
  and the `Conflicts with` case asserts `[None, None]` for its two waves (`:327`). Under the
  mutation, wave 0 gets a `_SameWave` and the case fails (see the mutation runs below).

### 4. Test for the no-digest branch of `_no_pr_why`

Finding: turning `flow.py:2731-2735` into a hold left all tests green.

- New `test_a_record_with_no_digest_is_trusted_with_one_note`
  (`test_flow_wave_mode_none.py:452`): a COMPLETE bundle whose record has a `pr_url` and no
  digest, run as `pdca flow A` and as `pdca flow A B` (B new). Each run exits 0, prints
  exactly one `flow: note — issue_A …` line that names the PR and says it "cannot be
  confirmed", prints no hold line, and keeps the COMPLETE hint.

### Test stub made closer to gh

The `gh` stub now answers `gh pr list` and `gh pr view` with only the `--json` fields it is
asked for (`_only`, `test_flow_wave_mode_none.py:82-84`; stub `:171-204`), the way gh does.
Without that, a lookup that forgot to ask for `baseRefName` would still see it in the stub's
answer and pass. Its PR owner is `publish._fork_owner(primary)` (`:107`), what publish puts
in `--head`. A failed `gh pr create` now returns realistic gh text: "already exists:" with
the URL on the next line, or a GraphQL / HTTP 502 error.

New (f) case `test_an_open_pr_into_another_base_is_not_taken` (`:530`): the reviewer's exact
scenario on real git. `fix/A → main` stays open, the brief now targets `develop` (a real
branch on origin), `gh pr create --base develop` fails with HTTP 502. Result: lookup ran,
found nothing, `pr_url == ""`, `base == "develop"`, gh's 502 text printed, "no draft PR was
opened", exit 3 `"no-pr"`, and `fix/A`'s parent is `develop`'s tip. Then, once a PR into
`develop` is open, `pdca publish A` records that one and exits 0.

## Evidence

All runs go through the project's own runners (`engine/scripts/run-verify.sh`,
`run-suite.sh`, `run-docs-check.sh`) from the instance root, with `PDCA_BUNDLE` and
`PDCA_WORKTREE` set.

### Red → green (C4, `run-verify.sh`)

Final run, on the final `patch.diff` (the script reverts the production hunks in place, keeps
the tests, and restores; afterwards `git diff` in the worktree is byte-identical to
`patch.diff`):

- green leg: `test_config_wave_mode` 3 OK; `test_flow_out_of_batch_prereq_hold` 43 OK;
  `test_flow_wave_mode_none` 24 OK.
- red leg: `test_config_wave_mode` errors on `wave_mode = "none"` (842's `ValueError`);
  `test_flow_out_of_batch_prereq_hold` 43 OK (only its comments changed, so it is green on
  both legs, as it should be); `test_flow_wave_mode_none` `FAILED (failures=21, errors=3)`.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0.

Red reasons for the new cases on the reverted tree (all assertions or the missing key, no
import error): other-base case exit 0 instead of 3; `same_wave` handed a `_SameWave` on
wave 0; `Onto branch` cases `KeyError: 'patch_digest'`; no-digest case 0 notes instead of 1.
The iteration-1 cases are red as before (the line pushed, the carry ran, exit 0/1 instead of
2 for a declared edge, the leftover marker used, exit 0 instead of 3, `pr_url` empty instead
of the open PR, 842's message without `none`).

### Each new test catches the fix it was written for

Six mutations, each applied to the worktree by hand, run through `run-verify.sh` (its green
leg runs the tests on the tree as it is), then reverted. Afterwards `git diff` in the
worktree was byte-identical to `patch.diff`.

| Mutation | Tests that went red |
|---|---|
| `_existing_pr` ignores `baseRefName` | `test_an_open_pr_into_another_base_is_not_taken` (exit 0, not 3) |
| `_open_pr_holding` does not ask for `baseRefName` | that one, and `test_the_branch_s_open_pr_is_recorded_when_pr_create_is_refused` (exit 3, not 0) |
| gh's stderr not printed | the found-PR, other-base and no-open-PR cases (gh's text missing) |
| `same_wave` guard back to `not merge_mode` | `test_a_conflicts_with_pair_…` (`[_SameWave(…), None] != [None, None]`) |
| no digest in `_publish_stacked` | both `Onto branch` tests (`KeyError: 'patch_digest'`) |
| no-digest branch of `_no_pr_why` returns a hold | `test_a_record_with_no_digest_…`, both sub-cases (exit 3, not 0) |

The full revert (C4 red leg) also covers "no note printed at all": both sub-cases show
`0 != 1` notes.

### Whole suites (`run-suite.sh`) and docs (`run-docs-check.sh`)

`run-suite.sh` on the final tree: `PDCA-EVIDENCE: root suite OK, driver suite OK`. Root
(render + update-compat, copier present, needed because `template/pdca.toml.jinja` changed):
52 tests OK. Driver suite: 3051 tests OK (skipped=2; no test this patch adds or edits has a
skip, so both come from untouched files).
So stack and merge modes stay green (leg (i)).

`run-docs-check.sh`: `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.

### Commit-readiness

The target has no formatter config and no pre-commit hook (no `.pre-commit-config.yaml`; no
ruff/black/isort settings in any `pyproject.toml`). Its checks are the GitHub workflows
(`dco`, `docs-check`, `docs-immutability`, `require-linked-issue`, `render-check`, …). The
docs checks are what `run-docs-check.sh` runs (clean). `docs/design/**` is not touched.
`git diff --check` is clean, and no added Python line is over 100 columns.

## Self-refutation (the three questions)

- **(a) Genuine red?** Yes. `run-verify.sh` reverted every production hunk and re-ran both
  test files: 20 of the 24 methods of `test_flow_wave_mode_none` went red (21 failures and
  3 errors counting sub-tests), each on an assertion or a `KeyError` on the missing digest,
  never on an import. 842's config test went red on `"none"`. The 4 that stay green are the
  guards the brief names: (e2) close / no target, (e3) the CSV sweep re-run, (h) the dry
  run, and the stack-mode (f) guard. The six mutation runs above show that each new test
  is red without its own fix, not only without the whole patch.
- **(b) Production path?** Yes. The flow cases run `cli.main` → `flow.flow_ids` /
  `flow.flow_batch` → the real `publish.publish` (command mode) with real git against a bare
  origin. Only Do/Check/sign-off (`flow._drive_wave`), text drafting (`publish.draft_texts`)
  and `gh` are stubbed, plus `Config.load` returning the fixture's real `Config`. The new
  cases drive the real `_publish_stacked`, the real `_open_pr_holding` / `_existing_pr`, the
  real `merged.merged_into`, and the real terminal-path re-check in `flow_ids`.
- **(c) Fixture includes the fault?** Yes. The other-base case has a real `develop` branch,
  a real earlier-attempt branch on origin, an open PR into `main` that the stub lists, and a
  `gh pr create` that really fails. The `Onto branch` cases push a real commit onto a real
  `feature/x`, and the rebuild really changes `patch.diff`. The no-digest case has a real
  legacy record. The `same_wave` case has two real waves, so wave 0 is non-final, which is
  the only place a `_SameWave` would be handed out.

## Iteration-1 work kept (summary)

- (b) `config.py:734-744`: `"none"` joins 842's allowed set, message `stack | merge | none`;
  842's test moves `"none"` to the accepted case and adds `"None"` to the refused one
  (`template/tests/test_config_wave_mode.py:48`, `:62`).
- Wave-boundary checks made mode-explicit in `flow.py`: carry `:3949` (`== "stack"`),
  `hold_unmerged` `:3967` (off under "none"), `own_bases` `:3972` (`== "stack"`), same-wave
  accept check `:4113` (`== "stack"`; #782 was folded in after the brief was written), fold
  `:4182` (`elif == "stack"`; "none" does nothing).
- (c)/(c2)/(c3) `waves.py`: strict refusal `:102-107`, shared reason and ways out
  `:187-194`, `none_mode_edges` `:202-217`, tolerant hold `:435-440`. `cli.py:675-681` (exit 2)
  unchanged.
- (d) `publish._wave_marker` `publish.py:832-842` gates the marker under "none" for
  `publish()` `:244`, `_stack_base_branch` `:815-829` (Do worktree and drift read through it),
  and `cut_base` `:870`; `gates.py:568-570` for `$PDCA_VERIFY_BASE`. The one-argument
  accessors, `integrate.py:956` and the `Stacks on` fallback are unchanged.
- Digest in the new-PR writer came with 865 (`publish.py:401`, `:471`); this patch adds it to
  `_publish_stacked` (`publish.py:576`, `:597`), with 865's docstrings and note reworded
  (`flow.py:1447-1468`, `merged.py:55`, `:107-110`, `:291`).
- (e) `flow.py:2694-2752` (`NO_PR_HOLD`, `_checks_prs`, `_no_pr_why`, `_held_no_pr`), end of
  run `:4265-4269` and `:4279`, terminal path `:4580-4591` (hold line instead of the
  `rm -rf` hint). `cli._results_rc` needed no logic change; its docstring and the help text
  now name `"no-pr"` (`cli.py:172-178`, `:639-643`, `:694-697`, `:728-735`).
- (g) `cli.py:1106-1111`.
- Docs: `template/pdca.toml.jinja:111-153`, `docs/07-crosscutting.md` (intro, exit-3
  paragraph, the `"none"` bullet `:1169-1212`), `docs/08-command-reference.md:88-94`,
  `docs/09-configuration-reference.md:54`, `docs/11-troubleshooting.md:76-82`, `:108-117`,
  `template/PCDA/quality-cycle/08-glossary.md:290-300`, `09-parallel-lanes.md:65`, `:71`.

## Residual risks for sign-off

- The lookup still runs on any failed `gh pr create`, by design (see 1). A PR it records is
  one from this head into this base, so it is the PR this create asked for. If GitHub ever
  allowed two open PRs with the same head and base, the first listed would be taken.
- The `"no-pr"` check reads files only and runs after Act, with the other end-of-run
  reports; Act could change its answer only by editing `publish.json`.
- 842's test: besides moving `"none"` to the accepted case, iteration 1 added `"None"` to the
  refused list. Small; drop it if you want the move only.
- I wrote one log file outside the harness roots by mistake, `/tmp/claude-verify-843.log`
  (the first `run-verify.sh` attempt, which failed on a relative `PDCA_BUNDLE`). It holds
  only that run's output; nothing reads it.
