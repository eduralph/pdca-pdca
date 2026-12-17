# Result — issue 1197 / leaves-do-input-safety-module

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: the Do-side input safety lives inside the 11.8k-line `leaves.py`
  (`leaves.py:3379-5413` on `origin/main`). That is the bundle input hold, copy-in of the
  builder's output, the bundle audit and planted-file scrub, and the git-link safety around
  the builder's checkout (`_scan_git`, `_git_redirects`, `_put_back`). It is the check that
  a builder could not redirect git or plant files, and it can't be reviewed or tested apart
  from the leaf logic.
- Success criterion: `pdca_harness.do_safety` exists and DEFINES `_take_hold`,
  `_copy_in`, `_bring_in`, `_audit_bundle`, `_scrub_planted`, `_bundle_listing`,
  `_new_output_dir`, `_scan_git`, `_git_links`, `_git_redirects` and `_put_back`. More
  exactly, it defines every name in the Move list under Scope (106 names on `origin/main`),
  and `leaves.py`'s AST has no top-level definition of any of them. The Stay list's 7 names
  are still DEFINED in `leaves`. The test asserts both lists by name. A fresh interpreter importing `pdca_harness.do_safety` does not load
  `pdca_harness.leaves`, and the module source names `leaves` in no import. Every
  `leaves.<name>` the existing tests read still resolves, `DoRefused` included as the same
  class object. Both target suites pass. The only change allowed in an existing test file
  is retargeting a `mock.patch` whose seam moved, using the string form
  `mock.patch("pdca_harness.do_safety.<name>", …)`: `test_evidence_provenance.py:480`
  (`_copy_in`, called from `_bring_in`) is the known one. Assertions and inputs stay
  unchanged, and every retarget is listed in build-notes. Patches whose caller stays in
  `leaves` (`_take_hold`, `_new_output_dir`, `_git_links`, `_bundle_listing`, called from
  `_do_build_launch` 7363 and `_sizer_hold` 2634) keep working unmodified.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: move the Do input hold / copy-in / audit block (`leaves.py:3379-4518`) and the
  git-link safety block (`leaves.py:4519-5413`; it ENDS before the 5414 "Where a
  cwd-discovery builder runs…" banner) into `template/src/pdca_harness/do_safety.py`.
  `leaves` imports back everything it still uses. No behaviour or message change.
  - **Move list:** every top-level name defined in `leaves.py:3379-5413` except the Stay
    list (93 names), plus these 13 from earlier in `leaves`, which the cluster needs and
    which would otherwise force an import of `leaves`:
    - `DO_OUTPUT_ENV`, `DO_OUTPUT_SUFFIX`, `_COPY_IN_PREFIX`, `_REMOVING_PREFIX`,
      `_PUT_BACK_PREFIX`, `_HOLD_FILE_MAX`, `_HOLD_TOTAL_MAX`, `_WRAPPER_WRITES`,
      `_PAST_PLAN`, `DoRefused`, `_refuse` (3310-3361);
    - `BUILD_ERROR_LOG` and `BUILD_MEMORY_LOG` (89, 95), because `_WRAPPER_WRITES` is
      built from them.

    An AST pass on `origin/main` confirms this set is closed: no moved name references a
    `leaves` name outside it.
  - **Stay list (leaf / launch logic, stays in `leaves`):** `_seed_record` (3464),
    `_seed_changed` (3506), `_drop_output_dir` (3525), `_report_failed_do` (4407),
    `_target_checkout` (4567), `_builder_edit_root` (4600) and `_unconfined_why` (4626).
    Their only callers are `do_build`, `_do_build_launch`, `_builder_launch` and
    `_seed_claude_builder`, which stay. `_Seed`, `_output_entries` and `_builder_left`
    MOVE, because `_bring_in` uses them.
  - Also stay: `_RetryHalt` (3339) and `_hold_before_do` (3363). The cluster does not
    reference them.
  - Keep reachable through `leaves`: `worktree.py:244-245` reads `leaves._settings` and
    `leaves._CONFIG_READ_MAX` (lazy import at 243). Both move, so `leaves` must import
    them back. Repointing `worktree.py` is out of scope.

  / out of scope:
  - `do_build`, `_do_build_launch`, `_sizer_hold` (leaf logic, they stay);
  - the builder-sandbox section and launch block (5414-6729);
  - the sibling put-back (6730-7319);
  - any change to what is held, refused or put back.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Extract Do’s bundle input checks and Git-link safeguards from `leaves.py` into `pdca_harness.do_safety` while preserving behavior and existing callers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that #1059’s one-mock exception to #505’s unmodified-suite rule still applies — the provenance regression needs the retarget to keep checking Do’s refusal (`template/tests/test_evidence_provenance.py:480`, brief’s Plan-review response). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, all eight boundary tests failed assertions, including the missing module and the 106 definitions still in `leaves` (`template/tests/test_do_safety_boundary.py:128`, `template/tests/test_do_safety_boundary.py:144`). |
| C3 Change | PASS | The 106 moved definitions and the retained definitions matched the base AST, preserving the copy-in and recovery logic and leaving launch responsibility with `leaves` (`template/src/pdca_harness/do_safety.py:961`, `template/src/pdca_harness/leaves.py:5498`). |
| C4 Verification (red→green) | PASS | All 56 focused tests passed after stash pop. The frozen run corroborates the result and shows the retargeted provenance test’s expected missing-module error in the production-reverted leg (`template/tests/test_evidence_provenance.py:480`, [C4 gate log](gate-logs/C4-verify.log)). |
| C5 Causal adequacy | PASS | The production tests cover the moved and retained call sites. Restoring the old mock against patched production failed with `DoRefused not raised`, proving the retarget matters. The moved capability checks match the base (`template/tests/test_do_safety_boundary.py:180`, `template/tests/test_do_safety_boundary.py:196`, [production-path gate log](gate-logs/C5-prod-path.log)). |
| T1 Structure | PASS | A fresh interpreter loaded `do_safety` without `leaves`. All 106 compatibility bindings resolved to the moved objects, including `DoRefused` and the settings used by the worktree reader (`template/tests/test_do_safety_boundary.py:155`, `template/tests/test_do_safety_boundary.py:164`, `template/src/pdca_harness/worktree.py:244`). |
| T2 Shape | PASS | Local lint, the 76-page render, link and ADR audits, and docs checker tests passed. Both frozen runs also show clean lint and render link audits (`.github/workflows/docs-check.yml:40`, [docs gate log](gate-logs/T2-docs.log), [host CI parity log](gate-logs/host-ci-docs.log)). |
| T3 Runtime | PASS | The gate host passed 61 root cases including render and update compatibility, and the 4,101-case offline run reported five skips. The local host caveat is recorded below (`.github/workflows/render-check.yml:49`, [T3 suite log](gate-logs/T3-suite.log)). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit reruns at publish ([deferred T4 gate log](gate-logs/T4-contribution.log)). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art for the existing provenance-test path — the brief records the `leaves.py` search and the one-commit snapshot cannot establish whether the retarget revisits declined work (`template/tests/test_evidence_provenance.py:480`, brief’s Prior-art check). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this module boundary makes Do’s bundle and Git safeguards sufficiently reviewable on their own while keeping launch concerns in `leaves` (`template/src/pdca_harness/do_safety.py:4`, `template/src/pdca_harness/leaves.py:5498`). |

The independent red leg held the two patched test files in memory while reverting production. The 48 original provenance tests also passed against the pre-fix tree with their original mock binding. [C4 gate log](gate-logs/C4-verify.log)

The local root render and direct offline runs failed only the installed-`bwrap` trust assertion. An isolated rerun reproduced the same failure against both base and patched code (`template/tests/test_leaf_sandbox_install.py:1295`). The local root run skipped update compatibility because the snapshot lacks release tags. The frozen log shows all five update cases executed and passed. [T3 suite log](gate-logs/T3-suite.log)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1197 (`leaves-do-input-safety-module`)

**Verdict: I could not refute the move.** I re-ran the evidence and attacked the patch seams, the closure and identity of the moved code, and the one-way dependency. The only things I found are two P3 gaps in what the new test guards. Neither is a defect in the moved code.

## Findings

- NEEDS-HUMAN [impl] — P3, the "never imports `leaves`" test is weaker than the repo's own audit. `template/tests/test_do_safety_boundary.py:104-111` (`_names_leaves`), used at `:150-153`, only sees `import` / `from … import` statements, and the fresh-interpreter test at `:155-162` only sees what runs at load time. I appended a function body holding each lazy form to `do_safety.py`'s source and ran it through `_names_leaves`. It caught `from . import leaves` and missed all 6 of the others:
  - `importlib.import_module('pdca_harness.leaves')`
  - `importlib.import_module('.leaves', __package__)`
  - `__import__('pdca_harness.leaves', …)`
  - `sys.modules['pdca_harness.leaves']`
  - `pkgutil.resolve_name('pdca_harness.leaves:do_build')`
  - `exec('from pdca_harness import leaves')`

  With any of them inside a function, both tests stay green, even though the brief's criterion is "the module source names `leaves` in no import". The repo already has the stronger audit, with a self-test that proves it catches every form: `_REACHES_LEAVES` / `_reaches` in `template/tests/test_publisher_confine_boundary.py:70-87,113`. The new test copies the weaker #1196 form instead (`template/tests/test_leaf_confine_boundary.py:88`). The code as it stands is clean: `do_safety.py` names `leaves` only in docstrings and in the `leaves:` message prefix. Fix: reuse `_reaches` plus the probe list here. Under the rubric's P3 rule, a follow-up issue number also settles it.
- NEEDS-HUMAN [human] — P3, "never depends on `leaves`" holds at load time only. `template/src/pdca_harness/do_safety.py:1158-1161` (`_lane_expected`) calls `worktree._target`. That function imports `publish` lazily (`template/src/pdca_harness/worktree.py:762`), and `publish` imports `leaves` at module level (`template/src/pdca_harness/publish.py:34`). I reproduced it:
  - After `import pdca_harness.do_safety` in a fresh `-I` interpreter, `'pdca_harness.leaves' in sys.modules` is `False`.
  - After calling `do_safety._lane_expected(d, SimpleNamespace(worktree=True))`, it is `True`.

  The reverse seam also remains: `worktree.py:243-245` still imports `leaves` lazily to read `_settings` / `_CONFIG_READ_MAX`, which now live in `do_safety`. The brief puts repointing it out of scope. A `mock.patch("pdca_harness.do_safety._settings")` will therefore not reach worktree's `_lane_settings_ok`, and a patch on `leaves._settings` will not reach the callers inside `do_safety`. The diff did not create any of this: it is the existing worktree↔publish↔leaves cycle. The criterion as written (a fresh-interpreter import) is met, and the #1195 precedent is also load-time-only. A human should decide whether the #505 §1 invariant ("can be tested apart from the leaf logic") is satisfied by load-time independence, or whether this needs a follow-up issue.

## Refutation attempts that failed (evidence holds)

- **Red→green, re-run myself.** I took the pre-fix source with `git archive HEAD template/src` and ran the new test file against it: 8 of 8 fail on assertions (`F`, no `E`), which matches `gate-logs/C4-verify.log`. On the patched tree, `tests.test_do_safety_boundary` plus `tests.test_evidence_provenance` gives 56 OK.
- **The retarget carries the load.** I pointed `template/tests/test_evidence_provenance.py:480` back at `mock.patch.object(leaves, "_copy_in", …)` (no `create=True`) in a scratch copy. It FAILS with `DoRefused not raised`, so the string-form retarget is required. That one-line change is the only edit to an existing test in the diff.
- **No behaviour change.** All 106 moved top-level definitions in `do_safety.py` are AST-identical (`ast.dump`) to their originals in base `leaves.py`. Every definition left in `leaves.py` is unchanged. `do_safety.py` defines no other names.
  - The Move list equals the 93 top-level names in base `leaves.py:3379-5413` minus the 7 Stay names, plus the 13 named earlier ones. Nothing in that range was missed.
  - The `leaves:` message prefix is kept (`do_safety.py:110`, `:397`, `:1012`, …).
- **The moved set is closed.** A `symtable` pass over `do_safety.py` finds no unresolved global name, so no moved function still reaches a name that stayed in `leaves`.
- **No patch went silently dead.** I did an AST scan of every `mock.patch.object` / `patch.multiple` / `setattr` / string `mock.patch` / `leaves.<x> =` in `template/tests` and `tests`. It finds 11 static patches on moved names (`_take_hold`, `_new_output_dir`, `_bundle_listing`, `_git_links`). Every caller of those names is still in `leaves` (`leaves.py:2683`, `:5519`, `:5569`, `:5578`, `:5611`, `:5615`), so each patch still intercepts. The dynamic `patch=` helpers only pass `_invoke` / `_invoke_leaf_resilient`, which did not move. There is no `global` rebinding of a moved name in either module.
- **Module identity.** `DoRefused.__module__` is now `pdca_harness.do_safety`. Nothing in `src` reads `__module__` / `__qualname__` or pickles the moved classes. `leaves.DoRefused is do_safety.DoRefused`, which the test asserts.
- **Gate rows.** C4, T3 (4101 tests OK, 5 skipped) and host-ci-docs are consistent with their logs. C5 is true: the new test imports `pdca_harness`. I found no `check-gates.json` claim that is unwarranted.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1197 (`do_safety` extraction)

Two lenses: (1) correctness bugs the patch introduces; (2) reuse, simplification and efficiency.
I checked everything against the patched tree at `$PDCA_TARGET`.

## Result: no correctness findings on this diff

What I checked:

- **The move changes no code.** I compared the lines removed from `leaves.py` with the lines added in `do_safety.py`. They match exactly. The only additions are the module docstring, the import block (`template/src/pdca_harness/do_safety.py:33-53`) and two `# ---` banner lines. No behaviour or message changed, as the brief requires.
- **Imports are sound.** `do_safety.py:35-53` has no unused imports, and it does not import `subprocess`, `time` or `leaves`. So the existing tests that replace module bindings on `leaves` (`mock.patch.object(leaves, "subprocess", …)`, `leaves.time`) did not intercept moved code before and don't now. Patches on shared module objects (`leaves.os.replace`, `leaves.shutil.copytree`, `leaves.worktree.ensure`, `leaves.rubric_mod.for_builder`) still reach the moved code, because both modules hold the same module object.
- **Patch seams still work.** Every remaining `mock.patch.object(leaves, "<moved name>")` in `template/tests` targets one of `_take_hold`, `_new_output_dir`, `_git_links` or `_bundle_listing`:
  - `test_builder_sandbox_claude.py:1422`
  - `test_builder_sandbox_gemini_include_dirs.py:229`
  - `test_do_input_hold.py:1242`
  - `test_gate_input_integrity.py:489, 535, 916, 926, 954, 1222, 1240`

  All of their callers stayed in `leaves`, so the patches still take effect. The one seam whose caller moved (`_copy_in`, called from `_bring_in`) was retargeted at `template/tests/test_evidence_provenance.py:480`, without `create=True`. The C4 red leg in `gate-logs/C4-verify.log` shows that test erroring with `AttributeError: module 'pdca_harness' has no attribute 'do_safety'` before the fix, so the retarget is checked by the test.
- **Old names still resolve.** `leaves.py:82-102` re-imports all 106 names. `worktree.py`'s lazy reads of `leaves._settings` / `leaves._CONFIG_READ_MAX` still work. `autoiterate.py:71` imports only `SIGNOFF_DECISION`, which did not move.
- **Gates.** T3 ran 4101 tests, all passing (5 skipped). C4 is green with the fix and red without it.
- **Rubric classes.** Partial state, persistence order, locks, Markdown parsing and workflow paths are not touched: the diff only moves code.

## Minor notes (advisory, not NEEDS-HUMAN)

- `template/tests/test_do_safety_boundary.py:104-111`: the static check `_names_leaves` sees only `import` / `from … import` statements. An `importlib.import_module("pdca_harness.leaves")` written in a function body would pass both it and the fresh-interpreter probe at `:155-162`, which only covers import time. Nothing does this today. It's a possible hardening, not a defect in this patch.
- `template/tests/test_do_safety_boundary.py:136`: `assertEqual((len(MOVED), len(set(MOVED))), (106, 106))` checks only the test's own constant. It does catch a duplicate or a dropped entry in the tuple, which is useful. It does not check the brief's claim that the move set is closed. That claim rests on the planner's AST pass, plus the checks that the module never imports `leaves` and that importing it in a fresh interpreter doesn't load `leaves`. Those two checks are enough.
- `docs/design/architecture/05-building-block-view.md:24` lists the Effects modules with line counts as of `ff0cedb`, and `do_safety.py` is not among them. The document is a dated snapshot and nothing generates it from the code, so leaving it unchanged breaks no template-sync rule. Add the module next time the view is refreshed.

## Reuse / simplification / efficiency

Nothing to report. The patch adds no logic, so there is no duplication, no simpler equivalent and no hot-path cost. The 106-name re-import at `leaves.py:82-102` is long, but the brief requires it so that every `leaves.<name>` still resolves.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm that #1059’s one-mock exception to #505’s unmodified-suite rule still applies — the provenance regression needs the retarget to keep checking Do’s refusal (`template/tests/test_evidence_provenance.py:480`, brief’s Plan-review response).
- [x] T5 Judgment — Confirm merged and closed/rejected prior art for the existing provenance-test path — the brief records the `leaves.py` search and the one-commit snapshot cannot establish whether the retarget revisits declined work (`template/tests/test_evidence_provenance.py:480`, brief’s Prior-art check).
- [x] Validation — fitness-to-purpose — Decide whether this module boundary makes Do’s bundle and Git safeguards sufficiently reviewable on their own while keeping launch concerns in `leaves` (`template/src/pdca_harness/do_safety.py:4`, `template/src/pdca_harness/leaves.py:5498`).
- [x] P3, the "never imports `leaves`" test is weaker than the repo's own audit. `template/tests/test_do_safety_boundary.py:104-111` (`_names_leaves`), used at `:150-153`, only sees `import` / `from … import` statements, and the fresh-interpreter test at `:155-162` only sees what runs at load time. I appended a function body holding each lazy form to `do_safety.py`'s source and ran it through `_names_leaves`. It caught `from . import leaves` and missed all 6 of the others:
- [x] P3, "never depends on `leaves`" holds at load time only. `template/src/pdca_harness/do_safety.py:1158-1161` (`_lane_expected`) calls `worktree._target`. That function imports `publish` lazily (`template/src/pdca_harness/worktree.py:762`), and `publish` imports `leaves` at module level (`template/src/pdca_harness/publish.py:34`). I reproduced it:
- [x] **The tracker thread can't be checked.** The bundle has no `notes.json`, no `sources/` and no `dependency-state.json`. Without them I can't test the brief's problem statement ("Source: #505 §1") against what the thread says. I also can't confirm that `Conflicts with: 1195, 1196` and the "child-1 / child-2" in the Ordering note point to real bundles. The code facts the brief cites do hold: the cluster is in `leaves.py`, `do_safety.py` is absent, and `test_leaves_module_boundaries.py` is absent. Someone at sign-off has to vouch for the thread framing and the sibling ids.
- [x] **The move range takes in the claude-builder sandbox constants.** These are a second, unrelated thing. The brief says "the git-link safety block (`leaves.py:4519-5527`)", but that range crosses a section break at `leaves.py:5414-5428`. That header reads "Where a cwd-discovery builder runs, and the claude builder's seeded sandbox (#1054…)", so it opens the **builder launch** section. Lines 5431-5525 are that section's constants: `_BUILDER_GUARD`, `_BUILDER_SETTINGS`, `_BUILDER_AGENTS`, `_BUILDER_AGENT`, `_BUILDER_SCOPE_ARGV`, `_INSTANCE_SETTINGS`, `_PATH_RULE_TOOLS`, `_PERMISSION_RULE`, `_GUARD_COMMAND`, `_STOCK_HOOK*`, `_AGENT_*`, `_READ_TOOLS`, `_GIT_DENIED*`, `_GIT_SHARED`, `_UNHOOKED_ENV`, `_BUILDER_PERMISSION_MODES`, `_MCP_TOOL`, `_PRINT_FLAGS`, `_TOOL_CACHE`, `_PORTABLE` and `_INSTANCE_INSTRUCTIONS`. An AST pass found that every reader of these sits outside the range, in the launch block that stays (lines 5577, 5634, 5683, 5763, 5805, 5834, 5848, 5914, 5976-6334, 7677). Nothing in the cluster reads them. The brief's own Ordering note says the launch block "read[s] this cluster's `_GIT_*` constants", which builds in the mis-cut. **Fix:** end the move at `leaves.py:5413`. The "rest of the 3379-5527 cluster" wording should also stop counting 5414-5527.
- [x] **"With the rest of the 3379-5527 cluster they need" can't be checked.** There's no list of what moves and what stays, so a reviewer can't tell an allowed extra move from scope creep. The range also holds helpers that are arguably leaf or launch logic rather than input safety. Examples are `_target_checkout` (4567, called from `do_build` 3226), `_builder_edit_root` (4600), `_unconfined_why` (4626), `_report_failed_do` (4407), and `_Seed`/`_seed_record`/`_seed_changed`/`_drop_output_dir` (3437-3541, called only from the launch block at 5528, 6255 and 7363). The brief should list what moves, or name what stays.
- [x] **One leaves-only dependency is missing from the "small pieces" list.** `_WRAPPER_WRITES` (`leaves.py:3324`, inside the region being moved) is built from `BUILD_ERROR_LOG` and `BUILD_MEMORY_LOG`, which are defined at `leaves.py:89` and `leaves.py:95`. The AST pass found these are the **only** names the 3310-5527 region takes from the rest of `leaves`. The criterion "the module source names `leaves` in no import" makes Do move or re-home them, which is one more re-export from `leaves`. The brief's list ("`DoRefused`, `_refuse`, `_output_base`, `DO_OUTPUT_*`, the hold limits") leaves them out, and it also leaves out `_RetryHalt` (3339) and `_hold_before_do` (3363). They should be named so the change isn't a surprise to Do or Check.
- [x] **I tried to fault the patch-seam claim and couldn't.** Of the moved names the tests patch, `_copy_in` is the only one whose caller (`_bring_in`) moves with it. The tests are `test_evidence_provenance.py:480`, and it uses `create=True`. If that line isn't retargeted, it passes without intercepting anything, so Check should look at it directly. `_take_hold`, `_new_output_dir`, `_git_links` and `_bundle_listing` are called only from `_do_build_launch` (7363) and `_sizer_hold` (2634), so their patches keep working. The module-attribute patches (`leaves.os.replace` and `.rename`/`.listdir`/`.open`, `leaves.shutil.copyfileobj`/`.rmtree`, `leaves.Path.rename`) change the shared module objects, so they still reach code in `do_safety`. No test reads the text of `leaves.py`. `state`, `families`, `worktree`, `guard` and `progress` load without pulling in `pdca_harness.leaves`, so the "fresh interpreter" criterion can be met. On this point the criterion is sound and testable.
- [x] size backstop — this slice is behaving oversized: patch is 230 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- issue_1197: Harden the do_safety and leaf_confine boundary tests to use `_reaches` (the stronger import check), so lazy imports of leaves are caught too
- issue_1197: Decide whether `leaves` independence should hold at runtime as well as at import, given the worktree → publish → leaves chain reached from `_lane_expected`
