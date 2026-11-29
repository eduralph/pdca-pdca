# Build notes — issue 843 (`wave_mode = "none"`)

Target: eduralph/pdca-harness, built in the worktree on the stack base
`pdca-integration/main-r779a4b382b38` (69ebb8d: main 43b112c + the folds of 671, 782, 865;
842 is already on main as fe88b34). All `path:line` below are on that tree with the patch
applied. The brief's line numbers were taken on an older `origin/main`; the folded 782 and
865 moved most of them, so every citation here is re-taken.

## What changed, and why

### (b) The value — `template/src/pdca_harness/config.py:735-744`
`"none"` joins 842's allowed set; the message is now `… is not one of stack | merge | none`
(842's `stack | merge` substring still holds). The field comment (`config.py:357-364`) and
the loader comment say what `"none"` does. 842's test moves `"none"` to the accepted case;
I put `"None"` in its place in the refused list, to pin that the new value is exact-match
like the others (`template/tests/test_config_wave_mode.py:48`, `:62`).

### Wave-boundary checks made mode-explicit — `flow.py`
- Carry of finished ids (#646): `flow.py:3949` `!= "merge"` → `== "stack"`.
- `hold_unmerged`: `flow.py:3967` adds `and cfg.wave_mode != "none"`; `own_bases`:
  `flow.py:3972` `not merge_mode` → `cfg.wave_mode == "stack"`. Both False under "none",
  so `_base_plans` / `_bundle_bases` never run and the `else` branch
  (`_point_at_integration` with an empty `integ`) clears any leftover marker.
- Same-wave accept check (#782, folded into this base after the brief was written):
  `flow.py:4113` `not merge_mode` → `cfg.wave_mode == "stack"`. Not named in the brief's
  line list, but it is the same `!= "merge"`-means-stack pattern: its own comment says it
  exists for "the fold below", which "none" never runs. Left as it was, a "none" run would
  refuse accepts over a fold that does not exist.
- Fold or merge: `flow.py:4182` `else:` → `elif cfg.wave_mode == "stack":`; "none" does
  nothing.

### (c) Up-front refusal — `waves.py`
- Strict: `waves.check_dep_graph` raises `DependencyGraphError` first thing under "none"
  (`waves.py:102-107`) when any bundle declares any `Depends on` / `Depends on (merged)` /
  `Stacks on` (`none_mode_edges`, `waves.py:202-218`), naming each bundle and edge. The
  *message* itself ends with `run a batch with dependencies under wave_mode = "stack" or
  "merge"` (`_NONE_WHY`, `waves.py:189-191`) because `pdca waves` prints only `str(exc)`
  (`cli.py:1102-1105`), and (c3) needs the way out there too. `remedy` (`_NONE_WAYS_OUT`,
  `waves.py:192-194`) gives both modes and "drop the edge". `cli.py:675-681` (unchanged)
  turns it into exit 2.
- Tolerant: `partition_schedulable` holds each such bundle with the same reason
  (`waves.py:435-440`), before propagation; `flow_batch` and `_reschedule` (split
  adoption) both go through it, so (c2) needed no flow change. Exit codes unchanged.
- No carve-out for a satisfied prerequisite, per the brief.

### (d) Stack-base marker ignored under "none" — gated at the callers
- `publish._wave_marker(cfg, d)` (`publish.py:818-828`): `("", "")` under "none", else
  `(_read_stack_base(d), read_stack_base_tip(d))`. Used by `publish()` (`publish.py:244`),
  `_stack_base_branch` (`publish.py:815`, through which `worktree._target`
  `worktree.py:96` and `drift._resolve_base` `drift.py:67` read) and `cut_base`
  (`publish.py:856`; only reached by the #782 same-wave check, which no longer runs under
  "none", but it shares `_checkout_base` with `publish()` and must not disagree with it).
- `gates.py:570`: `$PDCA_VERIFY_BASE` read only when `cfg.wave_mode != "none"`.
- The one-argument accessors `read_stack_base` / `_read_stack_base` are unchanged; so is
  `integrate.py:956` and the `or _stacks_on_branch(cfg, d)` fallback.

### Digest in both record writers
865 (folded into this base) already writes `patch_digest` in the new-PR writer
(`publish.py:401`, `:465`). This bundle adds it to `_publish_stacked` (`publish.py:570`,
`:591`). Side effect on 865's code: its docstrings and its stacked-record note said
"publish writes none for an `Onto branch` record". Reworded (`flow.py:1450-1453`,
`flow.py:1465-1468`, `merged.py:53-56`, `:106-109`, `:289-290`) to "written before publish
recorded one". The pinned substrings of
`test_flow_out_of_batch_prereq_hold.py:597-617` (prefix, "is not checked", "counts as
merged only for…", none of "predates"/"pdca publish") still hold. That test's *comment*
("Publish writes no digest for that commit") is now stale; I left the other test file
alone.

### (e) The "no-pr" hold — `flow.py`
- `_checks_prs` (`flow.py:2699-2704`): "none" + publishing on + publisher not stub.
- `_no_pr_why` (`flow.py:2707-2740`): reads files only. Clean when no patch
  (`merged.has_patch` False), or no usable target; held when no record, empty `pr_url`,
  or `patch_digest` ≠ `merged.patch_hash(d)` (or the patch can't be read). A record with
  no digest is trusted with one `flow: note —` line.
- `_held_no_pr` (`flow.py:2743-2752`) prints the hold line with `` `pdca publish <id>` ``.
- End of run: `flow.py:4268-4269` over `accepted`, written into `holds` as `"no-pr"`
  (`flow.py:4279`). `cli._results_rc` needed no logic change: any hold → 3.
- Re-run: the terminal path in `flow_ids` (`flow.py:4576-4592`) re-checks a COMPLETE,
  non-split-parent id and, if held, prints the hold line INSTEAD of `_terminal_hint`
  (no `rm -rf`), and sets `holds[iid]`.
- Docs strings: `cli.py:172-178` (the `pdca flow` help epilog — it defined 3 only by a
  fold), `cli.py:695-697`, `cli.py:728-735` (`_results_rc`), `cli.py:639-643`.

### (f) Refused `gh pr create` under "none" — `publish.py:435-456`
After the push, if `gh pr create` fails and the mode is "none", `_open_pr_holding`
(`publish.py:618-628`) runs the same `gh pr list` the `Onto branch` path builds (now
`_pr_list_cmd`, `publish.py:609-615`, used by both) through `_existing_pr`, inside a
`try/except Exception`, so a missing `gh` still reaches the record write. Found → one
stderr line naming the PR, `pr_url` recorded with the digest, rc 0. Not found / raised →
the old text and rc 1. `owner` is now computed once (`publish.py:331`) and used for both
`--head` and the lookup. Stack and merge never reach the lookup (the reason,
`merge._merge_one` reading `pr_url` as the go-ahead, is in the code comment).

### (g) `pdca waves` — `cli.py:1106-1111`
Under "none": `(none mode; each bundle builds on its own base and gets its own draft PR;
nothing is folded or merged)`.

### Docs
`template/pdca.toml.jinja:111-153` (the `"none"` entry `:140-151`, the refusal line
`:152`), `docs/07-crosscutting.md` (intro `:688-691`, end of the exit-3 paragraph
`:860-862`, new `"none"` bullet `:1169-1208`), `docs/08-command-reference.md:88-94`,
`docs/09-configuration-reference.md:54`, `docs/11-troubleshooting.md:78-82`, `:108-116`,
`template/PCDA/quality-cycle/08-glossary.md:290-301`, `09-parallel-lanes.md:65`, `:71`.
`docs/publishing/tools/lint_docs.py`: OK. `render_site.py --check`: link audit OK.

## Alternatives ruled out

- **Add a `cfg` parameter to `read_stack_base` / `_read_stack_base`.** The brief forbids it;
  it would also touch `integrate.py:956` and ~30 test call sites
  (`grep -c read_stack_base template/tests/*.py`). The gate at the four callers is 1 helper
  (`_wave_marker`, 11 lines) plus 1 conditional in `gates.py`.
- **Guard inside `_existing_pr` itself** instead of a wrapper. That would change the
  `Onto branch` path in every mode (today a missing `gh` there raises; it would become
  "no open PR — refusing"), which (i) rules out. The wrapper is "none"-only.
- **Run the "no-pr" check in every mode.** (i) says stack/merge see only the digest key;
  a stack run whose `gh pr create` failed is today rc 0 (the fold carries the pushed
  branch), and `WaveModeStackKeepsARefusedPrCreate` pins that.
- **Compare digests with `merged.for_this_patch`.** It also judges `merge_eligible_patch`,
  which the brief's definition of the patch digest does not include; the check reads
  `patch_digest` directly.

## Test — `template/tests/test_flow_wave_mode_none.py` (20 cases)

Drives the real CLI (`cli.main`, which runs `flow.flow_ids` / `flow.flow_batch`) on
`StackFoldGit` (loaded by path), `Config` built directly by the fixture with
`wave_mode = "none"` and `Config.load` patched to return it. Real git against the bare
origin; real `publish.publish` with the publisher in `command` mode; `gh` stubbed in front
of `subprocess.run`; `flow._drive_wave` stubbed to write the patch + the two texts and
accept; `publish.draft_texts` stubbed. Imports only modules.

RED legs: (a) ×2, (c) (4 edge shapes as subtests), (c2) (sweep + `flow._reschedule`),
(c3), (d) ×3 (publish, worktree/verify/drift, Stacks-on fallback with a leftover marker),
(e) ×2 (failed create with three re-run shapes; iterated bundle whose texts fail), (f) ×3,
(g), (b) ×2. GUARD legs: (e2), (e3), (h), stack-mode (f) guard.

On the brief's (b) caveat: 842's accepted message is `… is not one of stack | merge`, the
form the brief forecast, so (b) asserts the full `stack | merge | none` string.

## Evidence

### Red → green, through the project's verifier
`PDCA_BUNDLE=results/issue_843 PDCA_WORKTREE=<wt> engine/scripts/run-verify.sh` (it
reverts the production hunks of `patch.diff` in place, keeps the tests, and restores):

- green leg: `test_config_wave_mode` 3 tests OK; `test_flow_wave_mode_none` 20 tests OK.
- red leg: `test_config_wave_mode` errors on `wave_mode = "none"` (842's `ValueError`);
  `test_flow_wave_mode_none` `FAILED (failures=18, errors=1)` — 16 test methods red, the
  (c) method red in all 4 edge subtests.
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, rc 0. Afterwards
  `git diff` in the worktree is byte-identical to `patch.diff`.

The red reasons, read from the red-leg log (all assertions, no crash, no import error):
(a) `_carry_finished ran under wave_mode = none`; the Conflicts-with run pushed
`pdca-integration/main-r…` and `…-bC` to origin. (b) `ValueError: … 'none' is not one of
stack | merge`; `'stack | merge | none' not found`. (c) rc 0 / 1 instead of 2 (the run
built and published; for `Depends on (merged): R` the #647 hold fired instead). (c2)
`_reschedule` returned `[[A, Q], [B]]` instead of `[[A]]`. (c3)/(g) the old `pdca waves`
output. (d) `origin/pdca-integration/main-rold` instead of `origin/main` / `origin/fix/P`;
publish cut `fix/A` from the old line's tip. (e) rc 0 instead of 3. (f) `pr_url` `''`
instead of the open PR's URL; rc 0 instead of 3.

Guards stay green on the red leg, as the brief asks (not made artificially red): (e2)
`test_a_close_and_a_bundle_with_no_target_are_no_pr_holds`, (e3)
`test_a_csv_sweep_re_run_does_not_see_a_complete_bundle`, (h)
`test_a_dry_run_asks_no_host_and_reports_no_missing_pr`, and the stack-mode (f) guard
`WaveModeStackKeepsARefusedPrCreate`. My first draft of (e3) asserted the new hold in its
setup and so went red; I removed that assertion so it is a plain guard.

### (i) Whole suites, through `engine/scripts/run-suite.sh`
`PDCA-EVIDENCE: root suite OK, driver suite OK` — root (render + update-compat, copier
present, nothing skipped) 52 tests OK; driver suite 3047 tests OK (skipped=2, both
pre-existing). That run was before the (e3) guard edit above, which only changes that one
test's setup; the C4 green leg ran the final file.

### Commit-readiness
The target has no Python formatter or pre-commit hook. Its required checks are
`require-linked-issue`, `docs-check` (lint + render + checker tests), `dco` (publish
commits with `-s`) and `docs-immutability` (only `docs/design/**`, untouched here). Ran
`lint_docs.py` (OK) and `render_site.py --check` (link audit OK); `git diff --check` clean;
no added Python line over 100 columns.

## Self-refutation (the three questions)

- **(a) Genuine red?** Yes. `run-verify.sh` reverted every production hunk and re-ran both
  test files: 16 of 20 methods (19 failures/errors counting subtests) and 842's accepted
  case went red, each on its assertion (reasons listed above). The 4 that stay green are
  the guards the brief names as no-regression tests.
- **(b) Production path?** Yes. The flow cases go through `cli.main` → `cli._flow` →
  `flow.flow_ids` / `flow.flow_batch` → `_drive_and_act` → the real `publish.publish`
  (command mode), with real `git` against a bare origin. Only Do/Check/sign-off
  (`flow._drive_wave`), the text drafting (`publish.draft_texts`) and `gh` are stubbed;
  `Config.load` is patched to hand back the fixture's real `Config`. The (d) cases call
  the production readers (`worktree._target`, `drift._resolve_base`, `gates._run_one`
  running a real shell gate, `cli.main(["publish", …])`). (b) uses the real
  `Config.load` on a real `pdca.toml`.
- **(c) Fixture includes the fault?** Yes. A real stale integration line is pushed to
  origin and recorded in the bundle's `stack-base` + tip (the leftover marker), a real
  earlier attempt's branch and record exist for the iterated cases, `gh pr create`
  really fails / raises, and `gh pr list` really raises in the gh-missing case. The
  Conflicts-with run has two real waves, so the pre-fix fold really pushes a line.

## Residual risks for sign-off

- (f) records the branch's open PR without checking its base (`gh pr list` is asked for
  the same fields `_existing_pr` already uses, per the brief). An open PR on `fix/<id>`
  aimed at some other base would be recorded as the bundle's PR. Under "none" the branch
  name is the bundle's own, and stack mode since #593 opens every PR against the real
  base, so the case needs a legacy own-repo `Stacks on` PR on the same branch.
- The "no-pr" check runs after Act (it sits with the other end-of-run reports); it reads
  only files, so Act cannot change its answer except by editing `publish.json`.
- `test_flow_out_of_batch_prereq_hold.py:598-600`'s comment ("Publish writes no digest for
  that commit") is now stale; its assertions still hold. Left untouched to keep this
  patch off other bundles' tests.
- 842's test: besides moving `"none"` to the accepted case, I added `"None"` to the refused
  list (exact match for the new value). Small and in the same spirit; drop it if you want
  the move only.
