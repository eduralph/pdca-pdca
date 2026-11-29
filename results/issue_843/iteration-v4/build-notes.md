# Build notes — issue 843 (`wave_mode = "none"`), iteration 4

Target: eduralph/pdca-harness, built in the worktree `$PDCA_WORKTREE`
(`/home/eddie/pdca/pdca-harness.pdca-wt-l0`) on the stack base
`pdca-integration/main-r779a4b382b38` (69ebb8d = main 43b112c + the folds of 671, 782, 865;
842 is on main as #860). Every `path:line` below is on that tree with this patch applied.

This round starts from the iteration-3 patch, applied unchanged (`git diff` was byte-identical
to `iteration-v3/patch.diff` before any edit). It fixes the one implementation finding of the
iteration-3 carry-forward and the two doc errors the same review listed. Earlier rounds' work
is kept and summarised at the end, so this file stands on its own.

## What changed this round, and why

### The re-run check now compares the record's target with the brief's

Finding (adversary, round 3): `_no_pr_why` trusted any record with a `pr_url` and a matching
`patch_digest`, and never compared the record's `repo`/`base` with the brief's current target.
Reproduction: run 1 publishes A `@ main`; A is iterated, retargeted to `@ develop`, rebuilt to
a byte-identical `patch.diff`, and its texts fail (run 2 holds it, correctly); run 3, the same
`pdca flow A`, exits 0 with the `rm -rf` hint, because the record (PR into `main`) still has
the matching digest. That breaks the goal: no PR against the target holds the work, and the
re-run calls it clean.

Fix, in `template/src/pdca_harness/flow.py`:

- `_no_pr_why` (`flow.py:2707-2755`) now calls `_off_target` right after the `pr_url` check
  and before the digest check (`flow.py:2742-2745`). An off-target record is held with the
  reason `its PR <url> was published to <record's target>, but its brief now targets <target>`.
  The docstring says so (`flow.py:2713-2720`).
- New `_off_target(d, rec, repo_spec, base)` (`flow.py:2758-2786`). It returns `""` when the
  record has the shape and target a publish of `d` would write now, else the wanted target.
  This mirrors `publish()`'s own dispatch (`publish.py:232-235`):
  - `Onto branch` brief: the record must be `mode "stacked"` with the brief's repo and
    `<remote>/<branch>` as `base`, which is what `_publish_stacked` writes
    (`publish.py:515-516`, `:594-595`).
  - `Stacks on` brief: the base is not compared (see below).
  - Any other brief: `merged.counts_into(rec, repo_spec, base)` (`merged.py:155-162`), the
    existing single definition of "a record into repo @ base, not an `Onto branch` commit".
- New `_recorded_target(rec)` (`flow.py:2789-2793`) words the record's target the same way
  for the hold line.

Order: the target is checked before the "no digest, trusted with a note" shortcut. A legacy
record for another base is not a PR against the target, whatever it holds. `merged.merged_into`
uses the same order: `counts_into` at `merged.py:138` before `for_this_patch` at `:144`.

In the run itself the check never fires for a bundle in `pushed`. That record was just written
from the same brief: under `"none"`, `pr_base` is `base` for any bundle without `Stacks on`
(`publish.py:244-245`, `:287`), and a `Stacks on` bundle is refused before it is built. So in
practice the new check acts on a re-run, which is where the finding is. Both paths call it, so
there is one rule.

### Why `Stacks on` is left out of the base compare

The reviewer suggested: "for a non-`stacked` record, also require `merged.counts_into(...)`".
Taken literally, that holds every finished `Stacks on` bundle whose PR targets its parent's
branch, and that hold could never end. Under `"none"`, `pdca publish` of such a bundle reads the
parent's branch (`_stacks_on_branch`, `publish.py:879-885`). On own-repo it then opens the PR
into that branch again (`pr_base`, `publish.py:287`, since `wave_stacked` is False with the
marker ignored). The hold line would name `pdca publish <id>` as the way out, and doing that
writes the same record again. The new guard test shows this with a real publish (`gh pr create
--base fix/P`, record `base: fix/P`). Mutation 2 below shows the literal suggestion holding S
right after that publish.

A finished `Stacks on` bundle does reach this check. `pdca flow S` on a COMPLETE S goes down
the terminal path (`flow.py:4635-4649`), and `waves.check_dep_graph` only sees the bundles the
run drives. The guard test and mutation 2 both confirm it. The brief hands `Stacks on` under
`"none"` to #844 ("844 redefines `Stacks on` under `"none"`"), so its base stays unjudged here,
and its digest is still checked (the guard's second half).

### Doc fixes from the same review

- `docs/07-crosscutting.md:1188-1191`: the doc said that under `"none"` the Do worktree,
  `$PDCA_VERIFY_BASE`, drift and publish use the target base. In fact `gates.py:570-575` leaves
  `$PDCA_VERIFY_BASE` unset and exports `$PDCA_BRIEF_BASE` (the test pins `UNSET, UNSET,
  origin/main`). It now reads: "the per-fix verifier gets it as `$PDCA_BRIEF_BASE`, with
  `$PDCA_VERIFY_BASE` left unset".
- `docs/07-crosscutting.md:1184-1187`: the doc said a `--from-csv` sweep exits "0 when every
  bundle it drove finished". A sweep whose driven bundle is held `"no-pr"` exits 3
  (`cli.py:756`). It now says the dependency-held bundles don't count toward the exit code: an
  all-held sweep exits 0, otherwise the sweep exits as the bundles it drove do (3 for a
  `"no-pr"` hold).

### Docs for the new check

- `docs/07-crosscutting.md:1193-1215`: the hold reasons now name a PR for another target (the
  record's `repo`/`base` differ, or for an `Onto branch` brief it is not a commit on that
  branch) beside a PR from another patch. They also say that a finished `Stacks on` bundle's
  base is not compared and why, that the no-digest trust covers only a record for the brief's
  target, and what is left after a change of target: `pdca publish` publishes to the new
  target and leaves the earlier PR open (or the earlier commit on another PR's branch in
  place), to close or revert by hand.
- `docs/11-troubleshooting.md:108-124`: the same reasons, the "close or revert by hand" step,
  and "trusts one for the brief's target".
- `template/pdca.toml.jinja:147-154` (the `"none"` comment): reason list and trust wording. The
  template changed, so the root suite was run (below).
- `cli._results_rc` docstring (`cli.py:731-739`): names the other-target case, and that the
  no-digest trust applies to a record for the brief's target.

Docs 08 and 09 and the glossary describe the hold in general terms ("no PR of its accepted
work") that stay true. They are unchanged this round.

### Tests (`template/tests/test_flow_wave_mode_none.py`)

- `test_a_retargeted_bundle_is_held_on_every_re_run_until_published_to_its_new_base`
  (`:502-542`). This is the reviewer's reproduction, end to end on `StackFoldGit`: run 1
  publishes A into `main`; iterate, retarget to `develop`, same patch, texts fail; run 2 is
  held (nothing pushed). The test asserts the record is untouched and its digest equals the
  patch now, so only the target can hold it. The re-run is done alone and with a new id (D):
  each exits 3, with the hold line naming both targets, `pdca publish A`, no `rm -rf` and no
  "counts as published" note. Then `pdca publish A` opens a PR with `--base develop`, the
  branch is cut from `develop`'s tip, the record says `develop`, and the next `pdca flow A`
  exits 0. So the remedy really ends the hold.
- `test_a_re_run_counts_a_record_only_for_the_target_its_brief_names_now` (`:544-595`). Nine
  re-run cases, one bundle each, all through `cli.main`:
  - six held: base changed (with a digest; with none, so no note), repo changed, an `Onto
    branch` record for a brief without one, a PR record for an `Onto branch` brief, and
    another `Onto branch`;
  - three not held: same target with a digest; same target with no digest (exactly the
    note); `Onto branch` matching.
- `test_a_finished_stacks_on_bundle_is_not_held_for_its_parent_s_base` (`:597-619`), a guard.
  It runs a real `pdca publish S` under `"none"` (asserting `--base fix/P` and the record);
  the re-run then exits 0. A rebuilt `patch.diff` is still held (the digest is still checked).
- Module docstring (`:11-15`) states the target rule.

## Evidence

All runs went through the project's own runners, from the instance root with absolute
`PDCA_BUNDLE` and `PDCA_WORKTREE`: `engine/scripts/run-verify.sh`, `run-suite.sh` and
`run-docs-check.sh`.

### Red → green (C4, `run-verify.sh`) on the final `patch.diff`

- Green leg: `test_config_wave_mode` 3 OK; `test_flow_out_of_batch_prereq_hold` 43 OK;
  `test_flow_wave_mode_none` 28 OK.
- Red leg (every production hunk reverted, tests kept):
  - `test_config_wave_mode` errors on `"none"` (842's `ValueError: [driver].wave_mode 'none'
    is not one of stack | merge`).
  - `test_flow_out_of_batch_prereq_hold` 43 OK. Only its comments change, so it is green on
    both legs.
  - `test_flow_wave_mode_none` `FAILED (failures=31, errors=3)`. Every one is an assertion, a
    `KeyError: 'patch_digest'`, or 842's `ValueError`; none is an import failure.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0. Afterwards `git diff`
  in the worktree was byte-identical to `patch.diff`.

### This round's change, shown by mutations

The full revert removes the whole feature, so by itself it doesn't show the new tests catch
this round's change. Three mutations of `flow.py`, each run through `run-verify.sh` (its green
leg runs the tests on the tree as it is) and then undone. After all three, `git diff` was
byte-identical to `patch.diff` and no marker was left.

| Mutation | What goes red (green leg, everything else stays green) |
|---|---|
| 1. `_off_target` call removed (the iteration-3 code) | only the new tests: table cases T0–T5 and both re-runs of the end-to-end test, e.g. `0 != 3` with `already complete — nothing to run. To redo it: rm -rf …/issue_A` (the finding's bug). T6–T8 and the `Stacks on` guard stay green. 8 failures. |
| 2. The reviewer's literal suggestion (`mode == "stacked" or counts_into(...)`) | the `Stacks on` guard: `3 != 0`, "its PR …/pull/S was published to org/repo @ fix/P, but its brief now targets org/repo @ main — held; publish it: `pdca publish S`", right after that very publish wrote `base: fix/P`. Also T3, T4, T5 (the `Onto branch` shape changes). 4 failures. |
| 3. Target check moved after the no-digest shortcut | only T1 (no digest, other base). 1 failure. |

### Whole suites (`run-suite.sh`) and docs (`run-docs-check.sh`)

- `run-suite.sh`: root suite (render + update-compat, with copier, needed because
  `template/pdca.toml.jinja` changed) `Ran 52 tests … OK`; driver suite
  `Ran 3055 tests … OK (skipped=2)`; `PDCA-EVIDENCE: root suite OK, driver suite OK`. 3055 is
  last round's 3052 plus the 3 new tests. No test this patch adds or edits skips, so both skips
  are in untouched files. Stack and merge modes stay green (leg (i)).
  - This ran before the last two wording edits to `docs/07` and `docs/11` (the "close or revert
    it by hand" sentence and a re-wrap). No test reads either page (`grep` over `tests/` and
    `template/tests/` finds no reference), and C4 and the docs check were re-run on the final
    tree.
- `run-docs-check.sh` on the final tree: `lint_docs: OK`, `render_site: link audit OK`,
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.

### Commit-readiness

- The target has no formatter or linter config: no `.pre-commit-config.yaml`, and no tracked
  `pyproject.toml` / `setup.cfg` / `tox.ini` / `.flake8` / `ruff.toml` with a formatter
  section.
- There is no active git hook (only `*.sample` in the shared `.git/hooks`, no
  `core.hooksPath`), and no workflow under `.github/workflows/` lints Python.
- The `docs-check` workflow runs what `run-docs-check.sh` runs (clean).
- `docs/design/**` is not touched (`docs-immutability`).
- `git diff --check` is clean, and no added Python line is over 100 columns.
- DCO sign-off belongs to the publish commit (`git commit -s`, `publish.py:318`).

## Self-refutation (the three questions)

- **(a) Genuine red?** Yes.
  - With every production hunk reverted: 31 failures and 3 errors in the new file, all on
    assertions, the missing digest key or 842's `ValueError`, never on an import.
  - For this round's change alone: with only the `_off_target` call removed (the iteration-3
    code), exactly the new off-target cases are red (8 failures), and the end-to-end case fails
    with the finding's exact symptom (exit 0 plus the `rm -rf` hint).
  - Mutations 2 and 3 show that the `Stacks on` and `Onto branch` handling, and the check's
    position before the no-digest trust, are each pinned by a test.
- **(b) Production path?** Yes.
  - Every case runs `cli.main` → `flow.flow_ids`: the terminal path's `_held_no_pr` →
    `_no_pr_why` → `_off_target` for re-runs, and `_drive_and_act`'s end-of-run check in the
    run. Publishes are the real `publish.publish` in command mode, with real git against a bare
    origin (the `--base develop` PR and the `fix/P` PR are real publishes).
  - Stubbed: Do/Check/sign-off (`flow._drive_wave`), text drafting (`publish.draft_texts`,
    which is how texts fail), `gh` (as the brief's success criterion says), and `Config.load`,
    which returns the fixture's real `Config`.
- **(c) Fixture includes the fault?** Yes.
  - The end-to-end case builds the fault for real: a real publish into `main`, a real iterate,
    a real brief retarget, and a byte-identical rebuild. The test asserts the digest matches,
    so the fault is the target and not the patch.
  - The table writes each wrong-target record shape the check must catch. The guard's record
    is written by a real publish, not by hand.

## Ruled out

- **The reviewer's literal fix** (`counts_into` for every non-`"stacked"` record). About 3
  lines, but wrong twice over (mutation 2). It holds a finished `Stacks on` bundle with a hold
  its own remedy re-creates. And it trusts any `"stacked"` record whatever the brief says now,
  so it misses an `Onto branch` brief that was added, dropped or moved (T3–T5).
- **Comparing a `Stacks on` bundle against the exact base `publish()` would pick now**
  (`_stacks_on_branch` plus `own_repo`). This needs `cfg` passed through `_no_pr_why` and
  `_held_no_pr` (2 signatures, 2 callers), plus the `pr_base` rule pulled out of `publish()`
  into a shared helper (about 10 lines moved). The bigger problem is that it would decide what
  `Stacks on` means under `"none"`, which the brief gives to #844. Rejected on scope, not cost.
- **Building `waves.declared_deps` from `_DEP_FIELDS`** (code review, marked "advisory, no
  action required"). `_DEP_FIELDS` holds the reader functions themselves, bound at import. A
  `declared_deps` built from it would stop seeing a `mock.patch.object(brief, "depends_on",
  …)`, which it sees today because it looks the attribute up per call. A late-binding version
  needs `getattr(brief, name)` indirection. Either way it changes a function every mode uses,
  to guard against a drift that only a fourth prerequisite field would cause. Left as is. The
  unused `cfg` of `none_mode_edges` is also left; it matches `merge_groups(cfg, …)`.

## Not addressed: deferred for the human (not build work)

These are listed in `deferred-findings.json`.

- When (f) records an existing open PR, that PR keeps the earlier attempt's title and body; no
  `gh pr edit` runs (`publish.py:449-455`). Editing the PR's text is a new write to the host
  and a scope call.
- The `"none"` failure text still says "Open the draft PR by hand, or re-run `pdca publish`"
  (`publish.py:458-462`), and the brief says that text stands.
- The no-digest trust on a re-run (a pre-#865 record for the brief's target whose rebuild's
  publish failed): the run holds the bundle, a re-run trusts it with the note. This follows the
  brief's 2026-10-30 ruling. This round narrows the trust to a record for the brief's target.

## Work kept from iterations 1–3 (summary, line numbers re-taken)

- **(b)** `config.py:734-745`: `"none"` joins 842's allowed set, and the message lists
  `stack | merge | none`. 842's test moves `"none"` to the accepted case and adds `"None"` to
  the refused one.
- **Wave-boundary checks made mode-explicit in `flow.py`**: carry (`== "stack"`),
  `hold_unmerged` (off under `"none"`), `own_bases` (`== "stack"`), the same-wave accept check
  (`== "stack"`; #782, folded in after the brief was written), and the fold (`elif == "stack"`;
  `"none"` does nothing).
- **(c)/(c2)/(c3)** in `waves.py`: strict refusal `:102-107`, the shared reason and ways out
  `:187-194`, `none_mode_edges` `:202-217`, and the tolerant hold. `cli.py`'s exit 2 is
  unchanged.
- **(d)** `publish._wave_marker` (`publish.py:832-842`) gates the marker under `"none"` for
  `publish()` and `_stack_base_branch`, which the Do worktree and drift read through, and for
  `cut_base`. `gates.py:568-570` gates it for `$PDCA_VERIFY_BASE`. The one-argument accessors,
  `integrate.py:956` and the `Stacks on` fallback are unchanged.
- **Digest**: `_publish_stacked` writes `patch_digest` (`publish.py:576`, `:597`), with 865's
  docstrings reworded. It is tested under `"none"` (an iterated `Onto branch` bundle is held)
  and under `"stack"` (`merged.merged_into`).
- **(e)** `flow.py:2694-2806`: `NO_PR_HOLD`, `_checks_prs`, `_no_pr_why` (with the run's
  `pushed` set from iteration 3), `_off_target`, `_recorded_target` and `_held_no_pr`. Also the
  end-of-run check (`flow.py:4325-4327`) and the terminal path, which prints the hold line
  instead of the `rm -rf` hint (`flow.py:4635-4649`).
- **(f)**, under `"none"` only: gh's stderr is printed first. The lookup `_open_pr_holding` is
  exception-safe and matches the PR's `baseRefName` against `pr_base` (`publish.py:615-665`).
- **(g)** The `pdca waves` summary line in `cli.py`.
- **Docs**: `template/pdca.toml.jinja:111-154`, `docs/07-crosscutting.md`, `docs/08`,
  `docs/09`, `docs/11`, and the template's glossary and parallel-lanes page.

## Residual risks for sign-off

- **GitHub behaviour is stubbed.** The remedy after a retarget relies on GitHub accepting a
  second PR from the same head into a different base. That is the host's documented behaviour,
  but here `gh` is stubbed, as the brief's success criterion specifies. The earlier PR is left
  open on the host, and the docs tell the user to close or revert it by hand. The flow does not
  close it, since that would be a new write to the host.
- **A finished `Stacks on` bundle is judged by its digest only**, not its base, until #844
  defines `Stacks on` under `"none"`.
- **Scratch files I created**:
  - `/tmp/pdca843_check.diff`, written by mistake early on, outside the harness roots. It is a
    copy of the iteration-3 diff and is not used by anything.
  - `results/issue_843/.verify-run.log`, the last runner log, overwritten on each run.
  - I removed neither, per the harness rules.
