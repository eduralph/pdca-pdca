# Result — issue 1196 / leaves-leaf-confine-module

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: the sandbox policy for the review, advisory and plan-advisory leaves lives
  inside the 11.8k-line `leaves.py` (`leaves.py:8066-9435` on `origin/main`): credential
  read-denies, operator deny carry-over, Claude CLI argv/env confinement and settings
  seeding. A change to a credential deny lands in the same file as a prompt change and
  can't be reviewed or tested as a unit.
- Success criterion: `pdca_harness.leaf_confine` exists and DEFINES
  `_seed_sandbox_agents`, `_seed_sandbox_gate_logs`, `_deny_credentials`,
  `_operator_denies`, `_carry_operator_denies`, `_check_leaf_confinement`,
  `_unconfinable_argv`, `_unconfinable_env`, `_sandbox_argv`, `_seed_sandbox_settings`,
  `_seed_plan_sandbox_settings`, `_entries` and `_operator_denies`. In general it defines
  every top-level name in `leaves.py:8066-9402`: 68 names on `origin/main`, which is all 69
  in 8066-9435 except `_confine_and_seed`. `leaves.py`'s AST has no top-level definition of any
  of them, and `_confine_and_seed` (9403-9432) is still DEFINED in `leaves`. A fresh interpreter importing `pdca_harness.leaf_confine` does
  not load `pdca_harness.leaves`, and the module source names `leaves` in no import.
  Every `leaves.<name>` the existing tests read still resolves. Both target suites pass.
  The only change allowed in an existing test file is retargeting a `mock.patch` whose
  symbol moved together with ALL its callers. That set is exactly
  `test_driver_slice.py:1842` and `:2143` (`_entries`), `:2145` (`_operator_denies`) and
  `test_plan_advisory.py:427` (`_entries`). Every caller of `_entries` (8532, 8543, 8562)
  and of `_operator_denies` (`_carry_operator_denies` 8865) moves, so a patch left on
  `leaves` would intercept nothing.
  - Retargets use the string form `mock.patch("pdca_harness.leaf_confine.<name>", …)` and
    never a module-top import of the new module.
  - They DROP `create=True`, so a typo in the new path raises instead of creating a dead
    attribute. The flag existed only for a red leg that predates the deny builder.
  - Assertions and inputs stay unchanged.
  - Each retarget must be shown to be load-bearing: build-notes lists every retargeted
    line together with that test's result when the patch is pointed back at `leaves`, and
    that result must be a failure (the injected fault no longer reaches the code).
  - `test_plan_advisory.py:142` (`mock.patch.object(leaves, "_seed_sandbox_settings")`) is
    NOT retargeted. Both callers of `_seed_sandbox_settings` (`_seed_builder_settings` 6206,
    `_confine_and_seed` 9414) stay in `leaves` and call it through `leaves`' namespace, so
    the patch keeps intercepting every call it intercepted before.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: move the review/advisory/plan-advisory confinement cluster
  (`leaves.py:8066-9402`) into `template/src/pdca_harness/leaf_confine.py`. `leaves` imports
  back what it still uses. No helper moves INTO the new module from elsewhere in `leaves`:
  the cluster's only external references are `_FAIL_STARTUP`, `_memory_log_for` and
  `_replace_record`, and all three are used only by `_confine_and_seed` (9422, 9427,
  9432). So `_confine_and_seed` (9403-9432), the runner-side glue that files a startup
  failure, STAYS in `leaves` with them. `merge.py` (`leaves._replace_record` at 723 and
  869) is untouched. No behaviour or message change / out of scope:
  - `_confine_and_seed` (9403) and the helpers it uses (`_FAIL_STARTUP` 9529,
    `_memory_log_for` 438, `_replace_record` 1554);
  - `run_review`, `_run_review_sandboxed` (9436), `_run_advisory_sandboxed` and
    `_run_plan_advisory_sandboxed` (leaf runners; tests patch them on `leaves`, so they stay);
  - the builder launch block (5528-6729);
  - `sandbox_bin_dir`/`sandbox_path` (693-757, invocation core, #711/#1079);
  - any change to what is denied.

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

Review of extracting the review, advisory, and plan-advisory leaf confinement policy from `leaves.py` into an independently testable `pdca_harness.leaf_confine` module.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the Plan-reviewed carve-out governs #1196 — the public issue still includes `_confine_and_seed` in the extraction, so the two specifications put responsibility for filing runner startup failures in different modules. `brief.md:51`, `template/src/pdca_harness/leaves.py:8074`, [#1196](https://github.com/eduralph/pdca-harness/issues/1196) |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and tests retained, all seven boundary cases failed by assertion. The pre-fix tree lacked `leaf_confine` and still defined the policy in `leaves`. `template/tests/test_leaf_confine_boundary.py:98`, `gate-logs/C4-verify.log:433` |
| C3 Change | PASS | The patch meets the reviewed brief's production scope. The remaining `leaves` AST differs only by the import, and the four existing test edits preserve their inputs and assertions. `template/src/pdca_harness/leaves.py:80`, `template/src/pdca_harness/leaves.py:8074`, `template/tests/test_driver_slice.py:1842`, `template/tests/test_plan_advisory.py:427` |
| C4 Verification (red→green) | PASS | I stashed the production change with all three test files retained. All three suites exited 1, then passed all 160 tests after the stash was restored. The frozen gate shows the same red and green legs. `template/tests/test_leaf_confine_boundary.py:108`, `gate-logs/C4-verify.log:468` |
| C5 Causal adequacy | PASS | The moved policy is byte-for-byte identical, and a fresh import leaves the runner unloaded. Reverting each mock target individually on the fixed code produced assertion failures, preserving coverage of both fault paths. `template/src/pdca_harness/leaf_confine.py:43`, `template/tests/test_leaf_confine_boundary.py:125`, `gate-logs/C5-prod-path.log:10` |
| T1 Structure | PASS | All 68 compatibility names alias the moved definitions. The isolated import and source checks establish a one-way dependency, and both settings callers still use the mockable binding in `leaves`. `template/tests/test_leaf_confine_boundary.py:120`, `template/tests/test_leaf_confine_boundary.py:134`, `template/src/pdca_harness/leaves.py:6240`, `template/src/pdca_harness/leaves.py:8085` |
| T2 Shape | PASS | Local docs lint and the 76-page render and link audit passed, as did the workflow's permission-mode test, relative-link scanner and ADR-index scanner. Both frozen docs runs show clean lint and link audits. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | PASS | The frozen run passed all 61 root tests, including real prior-release Copier updates, and the 4,093-case offline suite with five skips. Local reruns hit the same installed-`bwrap` ownership failure on the base and fixed code. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3890` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate recorded the expected absence, and the substantive audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | PASS | History by affected path and all 14 closed-unmerged PR file lists show that this policy extraction is distinct work. `brief.md:76`, `template/src/pdca_harness/leaf_confine.py:43` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the module boundary makes confinement independently reviewable and approve the four mock-target-only edits under #505's unchanged-tests requirement — both decisions determine whether the extraction meets the parent issue's structural-cleanup criteria. `brief.md:99`, `template/tests/test_leaf_confine_boundary.py:156`, [#505](https://github.com/eduralph/pdca-harness/issues/505) |

**Prior art and review base.** I checked commit history and closed-unmerged PR file lists for all five changed paths. Seven of the 14 closed-unmerged PRs touched `leaves.py` (#1088, #983, #975, #967, #600, #599, #598). The two new paths had no merged history. Public `main` and the supplied base still had identical pre-fix confinement ASTs. The supplied base contains the two prerequisite commits from #1195, and the patch was applied and exercised on that base. [Affected source history](https://github.com/eduralph/pdca-harness/commits/main/template/src/pdca_harness/leaves.py), [Closed-unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged), [Base comparison](https://github.com/eduralph/pdca-harness/compare/3192c4459d3a029aed0393794237799299714af1...35ee7508157d5f21b3bb0adfd753b37dedd09bbe).

**Local runtime caveat.** The offline rerun executed 4,093 cases with 19 skips and one failure. The root rerun hit the same failure when it ran the rendered instance suite. The reviewer sandbox reports UID 65534 for the installed `bwrap` and its directory. The trust check requires UID 0, and the real-install test failed at the same assertion when I loaded `leaves.py` from the pre-fix Git blob. The disposable checkout also lacks release tags, so the prior-release update cases are covered by the frozen T3 run. `template/src/pdca_harness/leaves.py:714`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:245`, `gate-logs/T3-suite.log:77`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: #1196 `leaves-leaf-confine-module`

Verdict: **could not refute.** I tried to break the evidence, the move and the retargets.
Every attempt failed. The only findings are a P3 comment nit and a hazard that no test or
code path hits today. Neither is a NEEDS-HUMAN item.

## Attacks on the evidence (could not refute)

- **The red leg is real and fails the way the brief says** (`gate-logs/C4-verify.log:141-467`).
  All 7 tests in `template/tests/test_leaf_confine_boundary.py:108-169` fail with an
  assertion, not an import error. That includes `:116`, which lists the 68 names `leaves.py`
  still defines. The 4 retargeted patches fail at runtime, inside `mock._patch.__enter__`
  (`AttributeError: module 'pdca_harness' has no attribute 'leaf_confine'`), not when the
  file loads, so C4 does not become 77.
- **I reproduced the green leg myself.** I ran `test_leaf_confine_boundary`,
  `test_driver_slice`, `test_plan_advisory`, `test_publisher_confine_boundary` and
  `test_doctor` (doctor reads `leaves._check_leaf_confinement` and `leaves._unconfinable_env`
  at `template/src/pdca_harness/doctor.py:258,350`) on a scratch copy of the patched tree:
  264 tests, OK. T3 ran the full suites: `gate-logs/T3-suite.log:93,3890-3892`, 61 root tests
  and 4093 driver tests, OK.
- **The retargets are load-bearing, shown empirically.** I pointed
  `template/tests/test_driver_slice.py:1842`, `:2143`, `:2145` and
  `template/tests/test_plan_advisory.py:427` back at `pdca_harness.leaves.<name>`. `leaves`
  still holds the imported binding, so no `create=True` is needed. Result: the 4
  `table='refused'` subtests of `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned`,
  `test_a_seed_that_fails_while_building_the_deny_is_a_failed_seed_too` and
  `test_a_plan_seed_that_fails_while_building_the_deny_takes_the_same_fallback` all FAIL:
  the injected fault never reaches the code. Each retarget is therefore needed, and the
  retargeted tests can fail. None of them is a tautology.
- **The tests run the production code, not a copy.** `test_leaf_confine_boundary.py:100-106`
  finds the module with `importlib.util.find_spec` and imports it from `src/`. `:162-169`
  drives the real `leaves._confine_and_seed`. `:147-149` drives the real
  `leaf_confine._carry_operator_denies`. C5's claim holds.

## Attacks on the fix (could not refute)

- **The move changes no code.** The removed block, HEAD `template/src/pdca_harness/leaves.py:8049-9385`,
  is identical line for line to `template/src/pdca_harness/leaf_confine.py:43-1377`. The only
  difference is the trailing blank lines. Messages, `except` breadth and the deny contents
  are unchanged.
- **No moved name is left unresolved.** An AST pass over `leaf_confine.py` finds no
  undefined free name. Its only imports are stdlib, `families`, `state` and `config`
  (`leaf_confine.py:29-40`). The cluster really had no leaves-internal dependency except
  through `_confine_and_seed`, which stays (`leaves.py:8074`).
- **The name sets match.** The 68 top-level names in the HEAD range equal the 68 that
  `leaf_confine.py` defines. They also equal the 68 that `leaves.py:80-100` imports and the
  test's `MOVED` list. `leaves.py` defines none of them, and nothing rebinds one through a
  `global`.
- **The two import blocks don't collide.** `leaf_confine` and `publisher_confine` share no
  top-level name, and no name in `leaves.py` is bound by more than one import. The new block
  at `:80` therefore cannot shadow, or be shadowed by, the one at `:104`.
- **No other patch seam was silently orphaned.** I searched the whole repo for
  `patch.object(leaves, "<moved>")`, `"pdca_harness.leaves.<moved>"`, `leaves.<moved> =`,
  `setattr(leaves`, `patch.multiple(leaves` and patches on `leaves.{os,sys,shutil,Path,state,families}`.
  The only hit is `template/tests/test_plan_advisory.py:142` (`_seed_sandbox_settings`).
  Both of that function's callers stay in `leaves` (`leaves.py:6240`, `:8085`), so the
  patch still intercepts them, as the brief says. Variable-name patches at
  `test_leaf_workspace_admission.py:1533`, `test_evidence_provenance.py:222` and
  `test_do_input_hold.py:320` target names that did not move.
- **No source-scanning test lost coverage.** No test reads the text of `leaves.py` to assert
  an absence (for example with `inspect.getsource(leaves)`), so no such guard quietly lost
  the 1335 moved lines.

## Residual observations (P3, not NEEDS-HUMAN)

- **The new comment's patching rule is incomplete for names called from both modules**
  (`template/src/pdca_harness/leaves.py:76-79`). The comment says "A name a function there
  calls is patched there (`pdca_harness.leaf_confine.<name>`), not on this module". That is
  incomplete for the 7 moved names that still have callers on both sides. Example:
  `_unconfinable_argv` is called from `leaf_confine.py:1010` (`_check_leaf_confinement`)
  and from `leaves.py:5607` (builder admission) and `:8537` (complement pick). Before the
  move, one patch on `leaves` reached all three callers. Now a patch on either module
  reaches only that module's callers. The same holds for `_unconfinable_env`
  (`leaf_confine.py:1023` and `leaves.py:5715`) and for `_quoted`, `_value`, `_rule_path`,
  `_names_claude_code` and `_LEAF_VALUE_KEYS`. No current test patches any of these, so
  nothing is broken. The comment should say that a name with callers on both sides needs a
  patch on both modules. Per the rubric this P3 gets a follow-up issue, not a rebuild.
- **The negative assertion at `template/tests/test_plan_advisory.py:142`** (`seed.assert_not_called()`
  on `leaves._seed_sandbox_settings`) can no longer see a regression introduced inside the
  moved `_seed_plan_sandbox_settings` (`leaf_confine.py:1320`). Before the move it could.
  This is unlikely, because that function has no `cfg` to pass to `_seed_sandbox_settings`.
  The more likely regression, a call added in the runner at `leaves.py:9382`, is still
  caught. The brief deliberately leaves this line untouched, so there is nothing to fix
  here. It is recorded only so the seam is known.

## On the verdict

- **I found no unwarranted claim in `check-gates.json`.** C4 pass, C5 pass and T3 pass are
  each backed by the frozen logs and by my own runs. T4 is `deferred`, which is honest. The
  brief's own NEEDS-HUMAN item, whether #1059's relaxation of #505's "green unmodified"
  still stands, is already open for sign-off. I add no second tag for it. My evidence for
  that decision: the 4 changed lines are the minimum, because each one, left on `leaves`,
  turns its test red.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — #1196 `leaves-leaf-confine-module`

Lenses: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every line reference is to the patched target at `$PDCA_TARGET`.

**Result: no findings on either lens.** Nothing for a human to decide. What I checked:

- **The move is verbatim.** The 1 336 lines added to `template/src/pdca_harness/leaf_confine.py` (from its first `def` at `leaf_confine.py:42` to the end of the file) match the lines removed from `template/src/pdca_harness/leaves.py` exactly. The only new text is the module docstring and its import header (`leaf_confine.py:1-40`). Behaviour, messages and the `leaves:` stderr prefix are all unchanged, as the brief requires.
- **No name is missing from the new module.** Every name the moved code loads is either imported at `leaf_confine.py:29-40`, a builtin, or defined locally. The one apparent gap is `pwd`, which the moved code imports lazily inside its function (`leaf_confine.py:447`), the same as before the move. So nothing in the moved code can raise a `NameError` that it would not have raised before.
- **The name sets agree.** On the base commit, `leaves.py` has 68 top-level definitions from `_seed_sandbox_agents` up to (not including) `_confine_and_seed`. The new module defines those same 68 and nothing else. The import-back at `leaves.py:80-100` imports exactly that set, and the test's `MOVED` tuple (`template/tests/test_leaf_confine_boundary.py:36-55`) lists the same names. `leaves.py` has no unused imports left behind: `contextlib`, `re`, `json`, `NamedTuple`, `families` and `LeafConfig` are all still used there.
- **No test patch is silently dead.** I searched `template/tests/` for patches of a moved name through `leaves`, in all three forms: `patch.object(leaves, …)`, `"pdca_harness.leaves.<name>"` and `setattr`. Moved constants were included. The only remaining hit is `test_plan_advisory.py:142` (`_seed_sandbox_settings`), and its callers, including `_confine_and_seed`, are still in `leaves`, so it still takes effect. Every patch on a module object (`leaves.shutil.copytree`, `leaves.os.*`, and so on) patches the shared stdlib module, so the move does not affect it. The retargeted `_entries` and `_operator_denies` patches have no caller left in `leaves`, so retargeting them is correct. The retargets are at `test_driver_slice.py:1842`, `:2143` and `:2145`, and `test_plan_advisory.py:427`.
- **Outside callers still work.** `doctor.py:258` and `doctor.py:350` call `leaves._check_leaf_confinement` and `leaves._unconfinable_env`. Both still resolve through the re-export, and they are the same objects (checked by `test_leaf_confine_boundary.py:136-140`).
- **The new tests can fail.** The C4 log shows the red leg failing at runtime: the string-form retargets fail with `AttributeError: module 'pdca_harness' has no attribute 'leaf_confine'` when the test runs, not when the file loads. The new boundary file finds the module with `importlib` and does not import it at load. In `test_every_leaves_name_still_resolves_to_the_moved_object`, the two sides of the comparison use different `getattr` fallbacks (`None` and `leaves`), so a name missing on both sides is still reported as stale. T3 passed: 4 093 tests, OK.
- **Reuse and simplification:** nothing to suggest. This is a pure move. It duplicates no logic and adds no work on any hot path.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm the Plan-reviewed carve-out governs #1196 — the public issue still includes `_confine_and_seed` in the extraction, so the two specifications put responsibility for filing runner startup failures in different modules. `brief.md:51`, `template/src/pdca_harness/leaves.py:8074`, [#1196](https://github.com/eduralph/pdca-harness/issues/1196)
- [x] Validation — fitness-to-purpose — Confirm the module boundary makes confinement independently reviewable and approve the four mock-target-only edits under #505's unchanged-tests requirement — both decisions determine whether the extraction meets the parent issue's structural-cleanup criteria. `brief.md:99`, `template/tests/test_leaf_confine_boundary.py:156`, [#505](https://github.com/eduralph/pdca-harness/issues/505)
- [x] **The helper carve-out is a hidden second change, and moves core helpers into the wrong module.** Scope says to move "`_FAIL_STARTUP`, `_memory_log_for`, `_replace_record`; `leaves` keeps them reachable". Only one moved function needs these: `_confine_and_seed` (`leaves.py:9403-9432`, using them at 9422, 9427 and 9432). They are not confinement code:
- [x] **The `test_plan_advisory.py:142` retarget is conditional ("if that seam moves"), but the seam always moves.** `_seed_sandbox_settings` is in the mandatory move list. The test at `test_plan_advisory.py:142-145` does `mock.patch.object(leaves, "_seed_sandbox_settings")` and then `seed.assert_not_called()`. After the move, that patch only catches calls made through `leaves`' namespace. A call from inside `leaf_confine` (e.g. `_confine_and_seed` → `_seed_sandbox_settings`, `leaves.py:9414`) would not be caught. The guard stays green but is vacuous: a negative assertion can't go red on a patch that intercepts nothing. Make the retarget unconditional, or require Do to show that the call graph from `run_plan_advisory` reaches `_seed_sandbox_settings` only through `leaves`. Note that this also contradicts the invariant "a patch on a moved symbol intercepts the call it intercepted before".
- [x] **The listed retargets use `create=True`, so a missed retarget fails silently.** `test_driver_slice.py:1842` and `2143` and `test_plan_advisory.py:427` are `mock.patch.object(leaves, "_entries", create=True, side_effect=RecursionError(...))`. `_entries` (`leaves.py:8520`) is inside the moved range. If `leaves` stops re-exporting it, or re-exports it while the callers (`8538`, `8549`, `8608`) now live in `leaf_confine`, an un-retargeted patch silently creates or patches a dead attribute. The fail-closed tests would then lose their injected fault. The criterion "Every `leaves.<name>` the existing tests read still resolves" does not catch this. Add an observable check: e.g. every retargeted fault-injection test must still see its injected error, as it does on main. Also state whether `create=True` is kept or dropped in the string-form retarget. With the string form, `create=True` hides a typo in the new path.
- [x] **Test-file ownership collides with a sibling, and no dependency is declared.** The test file `template/tests/test_leaves_module_boundaries.py` does not exist on the target. The brief says "create the file if child-1 has not landed". Child-1, if it lands, creates the same file. There is no `Depends on` / `Stacks on`, and no `dependency-state.json` or `notes.json` / `sources/` was provided, so I could not check whether 1195/1197 exist or what state they are in. Whichever child lands second hits an add/add conflict on that file. That is broader than "shares `leaves.py` (import block)". Either declare the ordering, or give each child its own test file.
- [x] **I could not check the thread.** The bundle has only `brief.md`: no `notes.json`, no `sources/`. The problem framing ("can't be reviewed or tested as a unit") and the cited "#505 §1" could not be checked against the tracker record. I also could not rule out a maintainer constraint or a prior failed extraction. The human should confirm that #505 §1 asks for this exact cut, including `_confine_and_seed`, and not a narrower one (credential/operator-deny policy only).
- [x] size backstop — this slice is behaving oversized: patch is 180 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- P3 follow-up: the patching-rule comment at `leaves.py:76-79` should say that the 7 moved names still called from both `leaves` and `leaf_confine` (`_unconfinable_argv`, `_unconfinable_env`, `_quoted`, `_value`, `_rule_path`, `_names_claude_code`, `_LEAF_VALUE_KEYS`) need a patch on both modules (adversary residual).
- Size backstop false positive: a verbatim move (1,336 lines out of `leaves.py`, the same lines into `leaf_confine.py`) tripped the 125 KB threshold at 180 KB and recommended `iterate-plan`; the size signal should discount moved lines.
