# Build notes — issue 1060 / gates-overall-unverifiable-rollup

Target: `eduralph/pdca-harness @ main` (`7bd3061`), worktree
`pdca-harness.pdca-wt-l0`. All line numbers below are **post-patch** on that tree unless
marked "main".

## What the change does

**Invariant restored:** a gate verdict the gate never reached is never reported as green.
That holds for the rollup and for every reader of it. `overall` is now the conjunction over
the gating rows of a three-valued verdict, `fail` > `unverifiable` > `pass`. Every reader
that acts on a verdict treats `unverifiable` as not green.

### Rollup: `template/src/pdca_harness/gates.py`

- `_finalize` (`gates.py:933-946`): replaces
  `"fail" if any gating fail else "pass"` (main `:932-933`) with a set of the gating rows'
  results. The rule is `fail` if `"fail"` is in it, else `unverifiable` if
  `"unverifiable"` is in it, else `pass` (`:941-944`). `deferred`, `none`, advisory rows and
  an empty set never change it, as before. The comment above (`:934-940`) states the new
  rule and replaces "neither counts toward `overall`".
- `render_md` (`:1015`, header at `:1021`) is unchanged. It already prints
  `result['overall']`, so `check-gates.md` now opens with
  `**Overall (gating): unverifiable**`.
- Superseded records reworded. The module docstring (`:49-54`) replaces "does **not** count
  toward `overall`". The `deferred` paragraph (`:61-65`) now says "unlike `unverifiable`, it
  does not count toward `overall`" where it said "like". The `UNVERIFIABLE_RC` comment
  (`:85-89`): the code is still not a failure for the ROW, but it rolls `overall` up, and
  `pdca gates` exits with that same code.
- Not touched: the `_classify` docstring's #329 narrative (`:876-881`). It is in the past
  tense ("so `_finalize` reported `overall = "pass"`"), so it is still accurate as history.
  The brief also cites it as the source of the invariant.

### Consumer 1: `cli._gates` (`template/src/pdca_harness/cli.py:1187-1215`)

- `pass` → 0, `unverifiable` → `gates.UNVERIFIABLE_RC` (77, `gates.py:90`), anything else →
  1 (`:1212-1215`). This follows the brief's fail-closed rule: a missing or garbled `overall`
  is not green. On main, `result["overall"]` was compared with `== "fail"` only (main
  `:1207`).
- The docstring (`:1188-1193`) replaces "exit nonzero iff a gating row failed".
- `template/.github/workflows/check-gates.yml.jinja:32` needs no edit: a step fails on any
  non-zero exit. That is the intended behaviour change, and the upgrade note documents it.

### Consumer 2: `flow._fold_lines` and its two consumers (`template/src/pdca_harness/flow.py`)

- `_fold_lines` (`:2188`). `red` is now `(target, overall)` for the first folded target
  whose re-gate is not `"pass"` (`:2256-2267`), and stays None when none is. The 3-tuple
  arity is kept. The `next(...)` generator (main `:2252-2255`) became an explicit loop with
  the same short-circuit: the first non-green target ends the scan, as the first `fail` did.
  Conditions are unchanged (`regate_between_waves`, `not dry`, `wt is not None`). The
  return annotation (`:2203-2205`) and the `Returns` paragraph (`:2238-2245`) are updated.
- The carry (`_carry_finished`), unpacked at `:2905` (`:2911` is the IntegrationError path,
  still `None`). With `if red:` (`:2934`), `verdict` (`:2941`) selects
  `the re-gate of <line> carrying it reached no verdict{said}` for `unverifiable`, and keeps
  `… carrying it is red{said}` otherwise.
- The wave loop (`_drive_and_act`), unpacked at `:4923`. With `if red:`, the
  `UNVERIFIABLE … reached no verdict; STOPPING (later waves not run).` line goes out for
  `unverifiable` (`:4952-4955`). Today's `FAILED` line is kept for anything else
  (`:4956-4959`). `line_stopped = True; break` covers both, as before.
- Both consumers still test `red` for truthiness. A pair is always truthy, so the existing
  mocks need no change. That checks out: `test_flow_conflict_partner_hold.py:154-155`
  returns `red=None`, `test_stack_squash_merge.py:2051-2068` wraps the real function, and
  `test_flow_wave_mode_none.py:127` only spies on it.

### Consumer 3: `revalidate.revalidate` (`template/src/pdca_harness/revalidate.py`)

- New key `lost_verification` (`:75-79`): any gating row whose result went from `pass` to
  `unverifiable`. `regression` keeps its PASS→FAIL meaning (`:73-74`), which `act.py:336,416`
  and `render_md` rely on. `changed` and the `pdca revalidate` exit code (`cli.py:1371`,
  unchanged) are left alone.
- `render_md` precedence (`:98-102`): `regression`, then `lost_verification`
  (`LOST VERIFICATION — a frozen gating PASS is now UNVERIFIABLE`, rendered as `**….**`),
  then "deltas found", then "no change". `render_md` reads the key with `.get`, so a result
  dict without it still renders.
- The module docstring (`:13-17`) names the new signal.

### Docs (the Supersedes list, plus two records the brief did not list)

- `docs/08-command-reference.md:23-27`: the exit-code contract gains "`pdca gates` adds
  **77**".
- `docs/08-command-reference.md:278-282`: `pdca gates` now exits 0/1/77, and a CI
  `--working-tree` step goes red on 77.
- `docs/08-command-reference.md:320-323`: `pdca revalidate` names `lost_verification`.
- `docs/05-check.md:537-543`: "`Overall (gating)` is the AND of every gating row" is now the
  three-valued rule. The `:76` example is unchanged (its `unverifiable` row is non-gating, as
  the brief notes).
- `template/PCDA/quality-cycle/04-validation-tooling.md:67`: the closing sentence is
  rewritten. The historical clause earlier on the line ("which does not count toward
  `overall`, so a red gate read green") stays, as the brief directs.
- `template/PCDA/quality-cycle/04-validation-tooling.md:87-96`: a new "Upgrading an existing
  instance — `unverifiable` in `overall`" blockquote, next to the existing one (`:73-85`). It
  says that after `copier update` a gating row declaring `unverifiable` makes `pdca gates`
  exit 77, so `check-gates.yml` goes red until the tool is on the runner or the row is made
  advisory.
- **Beyond the brief's list:**
  - `04-validation-tooling.md:69`, the `deferred` paragraph's "Like `unverifiable` it does
    **not** count toward `overall`". After this patch that sentence would contradict line 67
    two lines above it, so it now reads "unlike a gating `unverifiable` row, it leaves
    `overall` at `pass`".
  - `template/PCDA/quality-cycle/02-cycle-artifacts.md:108`: "`unverifiable` … does not fail
    `overall`" plus "`deferred`: *also* outside `overall`". The "also" became false, so it
    now says that a gating `unverifiable` row makes `overall` `unverifiable`.

  The brief's grep target was `template/src`. I found these two with a wider grep for
  "toward overall / does not fail overall" over `*.md`. Both are the same Supersedes rule,
  and editing them keeps the patch from contradicting a shipped doc.

### Test pins (only the five the brief allows, plus the `GateTimeoutRow` docstring)

- `template/tests/test_gates_unverifiable.py:90` (`test_exit_77_is_unverifiable_not_fail`),
  `:97` (`test_marker_line_wins_over_exit_zero`) and `:158`
  (`test_a_declaration_after_relayed_text_is_still_honoured`): `"pass"` → `"unverifiable"`.
- `template/tests/test_host_ci.py:318` (`test_rows_are_unverifiable_without_a_patched_tree`):
  `"pass"` → `"unverifiable"`.
- `template/tests/test_progress.py:414`
  (`test_timeout_secs_row_records_unverifiable_with_the_bound_named`): `"pass"` →
  `"unverifiable"`. The `GateTimeoutRow` docstring (`:384-388`) was reworded.
- No other existing assertion was touched. The `test_gates_unverifiable.py` module
  docstring ("it does NOT fail `overall`") and its section comment ("never fails overall")
  are still literally true: the result is `unverifiable`, not `fail`. They were left alone.

## The test: `template/tests/test_gates_overall_unverifiable.py`

One module, one class per leg family. It uses only symbols that exist on main, and the new
key is read with `.get`, so on main every case loads and the red is an assertion failure.

- `Rollup`, legs (a)–(e): `gates._finalize` over hand-built rows. (a) a gating unverifiable
  row, with or without a passing one, gives `unverifiable`. (b) fail outranks it, in either
  order. (c) a non-gating unverifiable row gives `pass`. (d) a `deferred` row never changes
  the outcome of `pass` / `fail` / `unverifiable`, in either order. Also covered: none rows
  and an empty set give `pass`. (e) `_finalize(write_to=tmp)` writes `check-gates.md`, and
  its first three lines are `# Check gates — …`, ``, `**Overall (gating): unverifiable**`.
  `check-gates.json` has the same overall.
- `GatesExitCode`, leg (f): `cli._gates` with `gates.run_gates` / `gates.run_working_tree`
  mocked returns 77 for unverifiable (both modes), 1 for fail, 0 for pass, and 1 for a
  garbled value (fail closed). It also has one **unmocked** end-to-end leg: a real
  repo-scoped gating row `echo …; exit 77` through `cli._gates --working-tree` gives rc 77
  and the unverifiable header. That is the instance CI step's path with nothing stubbed.
- `FoldLinesRed`, leg (g), pair: `flow._fold_lines` with `integrate.fold` /
  `integrate.pushed_tip` / `gates.run_integration` mocked. It asserts the 3-tuple arity,
  `red == (target, "unverifiable")` and `(target, "fail")`, None on pass, and that the first
  non-green target is named and ends the scan. With the re-gate off, or on a dry run, it does
  not re-gate.
- `FlowRegateStops`, leg (g), consumers: `flow._drive_and_act` against the real-git
  `StackFoldGit` fixture, loaded by path, as `test_flow_resume_stack_prereqs.py` does. Only
  the build (`_drive_wave`), `_publish_bundle`, `publish.draft_texts`, `gh` and the re-gate's
  verdict are stubbed. The real `integrate.fold` pushes the real line, and the real
  `_fold_lines`, carry and wave loop run.
  - Wave loop: U then W (W `Depends on: U`). Unverifiable gives the exact `UNVERIFIABLE …
    STOPPING` line, no `re-gate FAILED`, and W never built (PLANNED). Fail gives the exact
    `FAILED` line, with no `UNVERIFIABLE`. Pass lets W build (a control, so the stop is not
    unconditional).
  - Carry: P finished earlier, D `Depends on: P`. Unverifiable gives one stderr line naming
    P and D with `the re-gate of <line> carrying it reached no verdict`, and D held. The fail
    twin keeps `carrying it is red`.
- `RevalidateLostVerification`, leg (h): `revalidate.revalidate` with `gates.run_gates_dry`
  mocked. The frozen record is written by the real `_finalize(write_to=d)`.
  - pass → unverifiable: `lost_verification` is True, `regression` False, `changed` True, and
    the verdict line is present.
  - unverifiable → unverifiable: `lost_verification` False, "no change".
  - pass → fail: `regression` True, `lost_verification` False.
  - Both kinds in one bundle: both flags set, and REGRESSION wins the verdict line.
  - Non-gating pass → unverifiable: "deltas found".
  - Each case also asserts that revalidate writes only `revalidation-<date>.json`, that the
    frozen `check-gates.json` / `.md` are byte-identical, and that the stamp equals the
    result.

## Red → green: the project's own runner

`PDCA_BUNDLE=… PDCA_WORKTREE=… ./engine/scripts/run-verify.sh` (the configured C4 gate, which
reverts only the production hunks and runs every touched test module) gave:

```
== C4 green leg: test_gates_overall_unverifiable (24 OK), test_gates_unverifiable (12 OK),
   test_host_ci (22 OK), test_progress (31 OK)
== C4 red leg (production hunks reverted):
   test_gates_overall_unverifiable FAILED (failures=15)
   test_gates_unverifiable FAILED (failures=3)    # the three pins
   test_host_ci FAILED (failures=1)               # the pin
   test_progress FAILED (failures=1)              # the pin
PDCA-EVIDENCE: C4 PASS — red without the fix, green with it      (rc 0)
```

The 15 red legs in the new module are:
- (a), (e) and the two (f) unverifiable legs (both modes, plus the unmocked `exit 77` leg);
- fail-closed;
- the (g) pair legs (unverifiable, fail, first-not-green);
- the (g) wave-loop UNVERIFIABLE line and the (g) carry "reached no verdict";
- the four (h) legs.

The ones green on main are controls whose behaviour is unchanged: (b), (c), (d), none/empty,
fail→1 / pass→0, pass→None, re-gate off or dry, the wave loop's FAILED twin, the green twin,
and the carry's "is red" twin. That matches the brief: "(a), (e), (f), (g) and (h) fail" on
main.

## Refuting my own test

- **(a) Genuine red?** Yes. `run-verify.sh` reverts the patch's non-test hunks in place
  (`git apply -R --exclude=tests/* --exclude=template/tests/*`) and reruns the four touched
  modules. Every leg the brief requires to fail on main failed on an assertion, not on
  import. The real-git legs failed for the defect itself:
  - The wave loop never printed a stop line: stderr held only the end-of-run sweep, so W
    went on to build on the unverified line.
  - The carry built D: `'issue_D' unexpectedly found in ['issue_D']`. The unverifiable
    re-gate did not hold the dependent.
  - `cli._gates` returned 0, `_finalize` returned `pass`, and `revalidate` had no flag.
  - The five pins went red too, as the brief predicted.
- **(b) Production path?** Yes. Every leg calls the production function the fix changes:
  - `gates._finalize` / `render_md` for the rollup and its record.
  - `cli._gates` for the exit code. One leg mocks nothing, so the real `run_working_tree`
    runs a real `exit 77` command.
  - The real `flow._fold_lines`.
  - The real `flow._drive_and_act`, with its real carry and wave loop, over real git.
  - The real `revalidate.revalidate` / `render_md`.

  The mocks sit only at boundaries the brief names: the gate runner's verdict, the fold in
  the `_fold_lines` unit, `gh`, and the build and publish leaves. None is a copy of the
  changed code.
- **(c) Fixture includes the fault?** Yes. The failing element is a gating row, or a
  re-gate, that reached no verdict, and every leg injects exactly that:
  - hand-built gating `unverifiable` rows;
  - a re-gate answering `{"overall": "unverifiable"}` over a really folded and pushed line;
  - a frozen gating `pass` re-gated to `unverifiable`;
  - a real gating `exit 77` command.

  The existing pins also produce real unverifiable rows through `run_gates`: exit 77, the
  marker, and a real `timeout_secs` expiry. Controls (`pass` / `fail` twins) show each
  assertion is not vacuous.

## Broader suites and commit-readiness

- **Full suites:** `engine/scripts/run-suite.sh` (the T3 runner: root render/update-compat
  plus the whole offline driver suite, run against the patched worktree).
  - Driver suite: 3802 tests, 1 failure.
  - Root suite: 52 tests, 1 failure. That failure is `test_render_then_slice`, which runs the
    rendered instance's driver suite and hits the same test.
  - The one failing test in both is
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`:
    `['PATH'] != []`. It is a host-environment `PATH` comparison for the publisher leaf's git
    probe, and touches nothing this patch changes. It fails the same way in **every** sibling
    bundle's T3 log on this host since 2026-12-07: `issue_1099`, `1098`, `1031`, `894`, `893`,
    `1054`, `1052`, `1053` (`results/issue_*/gate-logs/T3-suite.log`). So it predates this
    patch and comes from the environment, not from a regression.
  - Every suite that imports or mocks the changed code is green. That includes
    `test_stack_squash_merge`, `test_flow_continued_line_refresh`,
    `test_flow_resume_stack_prereqs` (all three mock `run_integration` → `fail`),
    `test_flow_conflict_partner_hold`, `test_flow_wave_mode_none`, `test_regate`,
    `test_integrate_clean_tree`, `test_revalidate`, `test_gate_logs`, `test_gate_confirm`,
    `test_driver_slice` and `test_size_signal`.
- **Docs checks** (the target's `docs-check.yml` steps, run with the instance venv):
  `lint_docs.py` OK; `render_site.py --check` rc 0, no dangling links; `docs_links.py`:
  669 relative links in 82 files, 0 broken.
- **Commit hooks** (the target's `.pre-commit-config.yaml` is the secret guard only):
  `gitleaks stdin` over `patch.diff` found no leaks, and no machine-local file is in the
  patch. The repo configures no formatter or linter. I held added lines to the files'
  existing width (≤ 99 chars), and `git diff --check` is clean.
- **Patch integrity:** `patch.diff` is byte-identical to the worktree diff against `7bd3061`
  and reverse-applies cleanly. The new test is a `new file mode 100644` hunk. A copy of the
  test sits at `results/issue_1060/template/tests/test_gates_overall_unverifiable.py`.
- **Workflows:** `template/.github/workflows/check-gates.yml.jinja` is unchanged (no pin,
  no config key). A step fails on exit 77 as on any non-zero exit, which is the intended
  change, and the new upgrade blockquote documents it. No new `pdca.toml` key, so
  `template/pdca.toml.jinja` needs nothing.

## Alternatives considered and ruled out

- **Fix `_finalize` only.** Ruled out by the brief's self-test. `flow` (`== "fail"`) would
  read `unverifiable` as green, and so would `cli` (`== "fail"` → 0). `revalidate` derives its
  signal per row, so the new rollup would never reach it. The invariant is over every
  consumer.
- **Fold `pass → unverifiable` into `regression`.** Ruled out by the brief: `act.py:336,416`
  and `render_md` read `regression` as PASS→FAIL. Merging the two would re-mean an Act signal.
  A separate key costs 2 lines (`revalidate.py:78-79`) plus a 2-line verdict branch
  (`:99-100`).
- **Map `unverifiable` to `fail` at the consumers** (cli exit 1; flow's existing FAILED
  message). This is the smaller diff (about 4 lines fewer), but it erases the distinction the
  gate channel exists for (#46/#329: "we don't know" ≠ "we checked and it's wrong"). The brief
  specifies 77 and its own message, so I did not take it.
- **Normalise an unknown `overall` to `"fail"` inside `_fold_lines`.** I kept the raw value in
  the pair instead. Both consumers branch `== "unverifiable"`, else the fail wording, so an
  unknown value already gets the fail-closed (FAILED / "is red") treatment. Normalising would
  hide what the re-gate actually returned.
- **A `next(...)` with a walrus instead of the loop.** Same semantics, harder to read. The loop
  is 8 lines against the old 4.

## Not done / out of scope (per the brief)

The classification of rows (`_classify`), §6 routing (`assemble._unverifiable_items`), frozen
`check-gates.json` files (read as written), `publish.py:1540`'s own T4 record, `run-verify.sh`
exit codes, and which rows are gating. There is no backport to `release/0.59` (the human's
ruling of 2026-12-10).
