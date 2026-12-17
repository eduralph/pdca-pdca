# Result — issue 1076 / sweep-import-light

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `doctor` imports `sweep` lazily "so doctor stays import-light"
  (`doctor.py:94`, `:117`, `:1083`). But importing `pdca_harness.sweep` loads the whole leaf
  machinery: in a fresh interpreter on `origin/main` (`3192c44`) it pulls in 29
  `pdca_harness` modules, `leaves` (11.8k lines) and `publish` among them. It does so on
  three paths, two at import and one at call time:
  - **direct:** `sweep.py:45` `from . import hold, integrate, leaves, worktree`. `leaves` is
    used only for `PUBLISH_COPY_INFIX` (`sweep.py:120`), `PUBLISH_COPY_MARKER`
    (`sweep.py:133`) and `_remove_publisher_copy` (`sweep.py:334`).
  - **transitive, and reached first:** `sweep → integrate` (`integrate.py:91` imports
    `publish` eagerly) `→ publish` (`publish.py:34` imports `leaves` eagerly). `sweep` needs
    only `integrate.INTEG_INFIX` (`sweep.py:100`) and `integrate.integ_lock`
    (`sweep.py:355`). `doctor._footprint_counts` itself imports `integrate`
    (`doctor.py:94`) for `INTEG_INFIX`.
  - **call time, on every target lookup:** `sweep.target_checkouts` starts with
    `from . import publish` (`sweep.py:67`), before any loop. It uses only
    `publish._checkout_path` (`sweep.py:77`, `:84`; defined `publish.py:759-767`, which
    needs only `Config`/`Path`) and `publish._resolve_target` (`sweep.py:80`; defined
    `publish.py:728-741`, which needs only `brief.repo_target`, `brief.field` and
    `_slugify` at `:744`). Both doctor probes call `target_checkouts` (`doctor.py:96`,
    `:120`), so they load `publish → leaves` even with zero targets.

  So moving the two constants, as the issue's title suggests, changes nothing that
  anyone can observe. Reported as a P3 follow-up in #932's Check (SUMMARY §10, draft PR
  #1021).
- Success criterion: in a fresh interpreter (subprocess, `sys.executable`), importing
  `pdca_harness.sweep` leaves `pdca_harness.leaves` and `pdca_harness.publish` out of
  `sys.modules`. Three calls don't load them either, on a minimal `Config` whose
  `bundle_root` holds ONE `issue_*` bundle whose `brief.md` names a
  `Repo + branch target` (the checkout need not exist, so `_resolve_target` and
  `_checkout_path` both run):
  - `sweep.target_checkouts(cfg)`;
  - `doctor._footprint_counts(cfg)`;
  - `doctor._space_roots(cfg)`. `sweep`'s behaviour
  is unchanged: `template/tests/test_sweep.py` passes unmodified (publisher-copy
  recognition/removal, integration-tree locking), and so do both target suites.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: remove the leaf and publish machinery from the import closure of `sweep`, of
  `target_checkouts` and of `doctor`'s footprint probes, on all three paths. Prefer
  removing the dependency over deferring it (principles §3.1). The expected shape:
  - **direct:** `sweep` takes `PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER` and
    `_remove_publisher_copy` from 1195's `publisher_confine` and drops `leaves` from
    `sweep.py:45`. It also updates the stale `leaves._publisher_copy` /
    `leaves._remove_publisher_copy` docstring references (`sweep.py:105`, `:110`).
  - **transitive:** move `INTEG_INFIX` and `integ_lock` out of `integrate` into a module
    that loads neither `leaves` nor `publish`, and keep `integ_lock`'s own lazy `worktree`
    import. `integrate` re-binds both names at module level, so
    `mock.patch.object(integrate, "integ_lock", …)` (`test_integrate.py:247`, `:279`,
    `:309`; `test_integrate_stack_bases.py:1339`) still intercepts `fold`, and so does
    `gates.py:512` (`integrate.integ_lock`). `sweep` and `doctor._footprint_counts` import
    them from the light module. `integrate`'s eager `publish` import stays.
  - **call time:** move `_checkout_path`, `_resolve_target` and the `_slugify` they need out
    of `publish` into a light module, and have `target_checkouts` import from there.
    `publish` re-binds all three names, so its ~50 in-package callers and
    `mock.patch("pdca_harness.publish._resolve_target")` (`test_rubric.py:280`) are
    unchanged.

  Do names the new module(s). One module for both groups is fine. The test asserts that
  each one loads neither `leaves` nor `publish`.
  / out of scope:
  - `doctor`'s explicit leaf probes that import `leaves` on purpose (`doctor.py:82`,
    `:248`, `:267`, `:348`, `:544`);
  - `cli.py`'s eager imports (the CLI loads `leaves` for its commands by design);
  - the #932 follow-up about a still-running publisher's copy after a SIGKILLed driver;
  - any change to what `sweep` removes or keeps;
  - the remaining import cycles of #505 §1;
  - `worktree._target` (`worktree.py:762-769`). It has the same lazy `publish` import, but
    it also needs `publish._stack_base_branch` and is not on the tested path, so it stays;
  - repointing other callers of `publish._checkout_path`/`_resolve_target`;
  - `worktree.py:243`'s lazy `leaves` import.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: unverifiable — test file(s) add no import of the production package 'pdca_harness' — may exercise a copy, not production: template/test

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

Review of #1076, which keeps sweep imports, checkout discovery, and the two doctor footprint probes from loading the leaf and publishing machinery.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines four entry points, two forbidden modules, and a bundle with a resolvable checkout so an empty lookup cannot satisfy the criterion (`brief.md:30`, `brief.md:48`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a fresh sweep import loaded both forbidden modules and all four scoped probes reached the forbidden-import assertion (`template/tests/test_sweep_import_light.py:98`, `gate-logs/C4-verify.log:16`). |
| C3 Change | PASS | The moved lock and target helpers retain their executable bodies and existing caller bindings, and the busy integration tree test still exercises the same lifecycle lock (`template/src/pdca_harness/integrate.py:97`, `template/src/pdca_harness/publish.py:43`, `template/tests/test_sweep.py:270`). |
| C4 Verification (red→green) | PASS | After stash pop, all six regression tests and all 20 existing sweep tests passed. The frozen C4 log independently records the six-test green leg and the reproduced red leg (`template/tests/test_sweep_import_light.py:102`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:148`). |
| C5 Causal adequacy | PASS | Both the eager and checkout-time import paths are removed. The production-path scanner misses imports inside subprocess strings, while the tests check the child’s package location, checkout result, and loaded modules (`template/src/pdca_harness/sweep.py:47`, `template/src/pdca_harness/sweep.py:76`, `template/tests/test_sweep_import_light.py:88`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The supplied diff matches the restored tree, and the regression and both helper modules are present in a fresh Copier render (`template/tests/test_sweep_import_light.py:142`, `template/tests/test_sweep_import_light.py:151`). |
| T2 Shape | PASS | All seven changed Python files compiled. Docs lint, the 76-page site link audit, and the host relative-link and ADR checks passed locally (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `.github/workflows/docs-check.yml:60`). |
| T3 Runtime | PASS | The frozen run passed 61 root tests including release-update cases and ran 4,092 driver tests with five skips. The sole local driver failure also reproduced on the base (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`, `template/tests/test_leaf_sandbox_install.py:1295`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm whether merged or closed/rejected work on the affected paths already supplies or rules out this fix — the one-commit review copy has no upstream history and the brief omits `publish.py` from its recorded search (`brief.md:122`, `template/src/pdca_harness/publish.py:43`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether removing leaf and publish imports from the four scoped paths warrants shipping the shared-helper refactor — the demonstrated benefit is reduced import coupling for checkout discovery and footprint inspection (`brief.md:48`, `template/tests/test_sweep_import_light.py:102`). |

Verification notes

- The red leg also reported three failures for helper imports and aliases that become available with the patch. The scoped probes independently failed their module-list assertions (`gate-logs/C4-verify.log:31`, `gate-logs/C4-verify.log:67`).
- In a disposable Git fixture, the patched sweep removed the marked orphan publisher copy and preserved both the live copy and the unmarked directory (`template/src/pdca_harness/sweep.py:322`, `template/src/pdca_harness/sweep.py:336`).
- The local driver ran 4,092 tests with 19 skips and one failure. The sandbox binary’s ownership failed the same trust assertion on both trees (`template/src/pdca_harness/leaves.py:689`, `template/tests/test_leaf_sandbox_install.py:1299`).
- The review copy has no release tags and system Python could not import the CLI-only Copier installation. Running the actual Copier CLI produced a fresh render where the 26 scoped tests passed. Release-update evidence comes from the frozen run (`tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:77`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Check advisory: adversary (issue 1076 / sweep-import-light)

**Result: I tried to refute the evidence, the fix and the verdict, and could not.** None of the bullets below is a NEEDS-HUMAN item. Each one records an attack I ran and why it failed.

## The evidence (red→green)

- `template/tests/test_sweep_import_light.py:102-151`: **I re-ran both legs myself.** On the patched target the test gives `Ran 6 … OK`. On a pre-fix copy (`git archive HEAD template/src`, which already has #1195's `publisher_confine`, plus the new test) it gives `FAILED (failures=7)`. That matches `gate-logs/C4-verify.log`.
  - The four tests on the main path fail with `AssertionError: 'pdca_harness.leaves' unexpectedly found`. So the red is a real assertion, not an import error, as the brief's falsifiability clause requires.
  - Only the `targets`/`integ_tree` subtests and the rebinding test fail on `ModuleNotFoundError`, and only inside the child process.
- `template/tests/test_sweep_import_light.py:107`, `:116`: **I checked that each path is caught on its own** with two mutants of the patched tree:
  - M1 puts `from . import publish` back at the top of `sweep.target_checkouts`. The `target_checkouts`, `_footprint_counts` and `_space_roots` tests go red.
  - M2 adds `integrate` back to the lazy import in `doctor._footprint_counts`. Only the footprint test goes red.
  - The tests therefore catch each of the three paths separately. Restoring just one hunk is enough to turn them red.
- `template/tests/test_sweep_import_light.py:86-95`: **I tried to show the test checks a copy rather than production, and it does not.**
  - The child process imports `pdca_harness` from `PYTHONPATH=<this checkout>/src`, with every `PDCA_*` variable removed.
  - It then asserts that `pdca_harness.__file__` lives in the package `find_spec` located (`:95`).
  - The `C5-prod-path` "unverifiable" row is a false alarm caused by the design: the test runs production in a fresh interpreter on purpose, so this process never imports `pdca_harness`.
- `template/tests/test_sweep_import_light.py:116-140`: **I looked for a test that passes for the wrong reason.** Each probe checks a concrete result as well as the absence of the heavy modules:
  - `target_checkouts` must return `[checkout]`;
  - the footprint count must be `[1, 1, 0]`, so the integration tree is found through `integ_tree.INTEG_INFIX`;
  - `_space_roots` must ask about `[root, checkout.parent]`.
  
  An empty run cannot pass, because `_resolve_target` and `_checkout_path` have to run for these values to come out.

## The fix

- `template/src/pdca_harness/targets.py:21-49`, `template/src/pdca_harness/integ_tree.py:20-57`: **I tried to find drift in the moved code.** I diffed the removed lines (`publish.py`, `integrate.py`) against the added ones mechanically. Apart from the module docstrings and the comment/docstring cross-references (`fold` → `integrate.fold`, `IntegrationError` → `integrate.IntegrationError`, and the lazy-import reason), every line is identical.
- `template/src/pdca_harness/targets.py:8-9`, `template/src/pdca_harness/integ_tree.py:10`: **I tested each module docstring's claim about its imports in a fresh interpreter.**
  - Importing `targets` loads only `{brief, config}`.
  - Importing `integ_tree` loads nothing from the harness.
  - Actually taking `integ_lock` adds only `{config, lane, worktree}`.
  - Importing `sweep` loads `{brief, config, hold, integ_tree, lane, publisher_confine, sweep, targets, worktree}`, with no `leaves` and no `publish`.
- `template/src/pdca_harness/publish.py:43`, `template/src/pdca_harness/integrate.py:97`: **I looked for broken patch points.**
  - No test or production code patches the globals the moved functions read (`publish.brief`, `publish.re`, `integrate.worktree`). A grep across `template/tests`, `tests` and `tools` finds nothing.
  - Patches of `integrate.integ_lock` (`test_integrate.py:247`, `:279`, `:309`; `test_integrate_stack_bases.py:1339`), `gates.py:512` and `mock.patch("pdca_harness.publish._resolve_target")` (`test_rubric.py:280`) still reach their targets.
  - There is one real change in behaviour. A patch of `integrate.integ_lock` or `publish._resolve_target` no longer reaches `sweep` (`sweep.py:81`, `:357`). Nothing depends on that, and the brief only requires that `fold` is still intercepted.
- `template/src/pdca_harness/sweep.py:47`: **I looked for leftover references and name clashes.**
  - `sweep.py` and `doctor.py` no longer reach `integrate.`, `leaves.` or `publish.` attributes except in comments, and nothing reads `sweep.integrate`, `sweep.leaves` or `sweep.publish`.
  - No local variable or parameter named `targets` or `integ_tree` hides the new module names.
  - `publish.py` still uses `re`, and `integrate.py` still uses `contextlib`. The `_slugify` re-export is needed by `triage.py:117`.
- `template/tests/test_sweep.py:270-287`: **I checked that sweep's integration-tree lock still works for real.** This existing, unmodified test takes the real `.lock` sidecar and checks that `sweep` leaves a busy tree alone, then removes it once the lock is released. It passes, and so do 418 related tests (`test_sweep*`, `test_integrate*`, `test_doctor*`, `test_rubric`, `test_publish_slice`, `test_publisher_confine_boundary`, `test_gate_input_integrity`). T3's 4092-test driver suite also passed (`gate-logs/T3-suite.log`).

## The verdict

- `check-gates.json` (C4 row): **No claim looks unwarranted.** C4's "red without the fix, green with it" matches what I reproduced.
- I kept two observations out of NEEDS-HUMAN on purpose:
  1. The light-module test (`test_sweep_import_light.py:142`) checks `targets` and `integ_tree` only when they are imported and through the three named probes. A later lazy `from . import publish` inside `integ_tree.integ_lock` would not be caught, unlike #1195's source audit in `test_publisher_confine_boundary.py`. That would only matter for a future regression. It is not a defect of this diff, and the brief explicitly does not claim a full `sweep()` run.
  2. The whole `pdca doctor` command still loads `leaves` through its deliberate leaf probes (`doctor.py:82`, `:248`, `:267`, `:348`, `:544`). So no user-facing command gets lighter, and the gain is structural (#505 §1). The brief already rules this out of scope, and the human set the labels to "no user-visible impact" on 2026-12-15.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Check advisory — code review (issue_1076 / sweep-import-light)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every
line cited below is on the patched target at `$PDCA_TARGET`.

**Result: the diff is clean on both lenses. I found no NEEDS-HUMAN items.**

What I checked:

- **The move keeps behaviour, and the patch seams still work.** `integ_tree.integ_lock` and
  `INTEG_INFIX` are copied from the old `integrate` versions without change
  (`template/src/pdca_harness/integ_tree.py:20`, `:24-57`). `integrate` binds them again
  at `template/src/pdca_harness/integrate.py:97`. `fold` and the re-gate look the name up in
  `integrate`'s namespace (`integrate.py:613`, `:883`, `:1246`), and so does
  `gates.py:512`. That means `mock.patch.object(integrate, "integ_lock", …)` still
  intercepts them. `publish` binds `_checkout_path`, `_resolve_target` and `_slugify` again
  at `template/src/pdca_harness/publish.py:107`, so the many `publish._…` callers
  (`integrate.py:310`, `worktree.py:764`, `rubric.py:170`, `triage.py:117`, …) and
  `test_rubric.py:280`'s `mock.patch("pdca_harness.publish._resolve_target")` resolve as
  before. `publish.py` still uses `re` at `:1373` and other lines, and `integrate.py`
  still uses `contextlib` at `:349`, `:611` and `:881`, so neither import is left unused.
- **No import is left behind in the light layer.** `targets.py` imports only `brief` and
  `config`, and both import only the standard library (`brief.py:12-13`,
  `config.py:10-15`). `integ_tree.py` imports `worktree` lazily and gives a reason
  (`integ_tree.py:39`), which follows the brief's peer convention.
- **The sweep makes the same decisions.** In `sweep.py:78-85`, `:101`, `:122`, `:135`, `:336`
  and `:357`, only the module the names are looked up in changes. The functions are
  the same objects, as `test_the_old_homes_bind_the_moved_objects` checks. The docstring
  references updated at `sweep.py:107` and `:112` point to names that exist
  (`publisher_confine.py:204`, `:242`).
- **The test can fail, and it exercises production code.** C5 reports `unverifiable`
  because the test file never imports `pdca_harness` itself. That is by design: each probe
  runs in a child interpreter. `_child` checks that the child imported this checkout's
  package (`template/tests/test_sweep_import_light.py:94-95`). It also asserts on real
  results: the resolved checkout (`:112`), the counts `[1, 1, 0]` (`:121`), and the paths
  `_space_roots` was asked about (`:138`). So the code paths really ran, and the test does
  not just pass because nothing was loaded. Stripping the `PDCA_*` environment variables
  (`:86`) keeps the child on the test fixture. The C4 log shows the red leg failing on
  assertions rather than on an import error, as the brief requires. Whoever signs off can
  treat the C5 `unverifiable` as the documented child-interpreter case.
- **Efficiency.** The patch removes a `publish` import from each `target_checkouts` call
  (old `sweep.py:67`), and adds no new work on any hot path.

Scope observation (not a finding, no action needed): `sweep` now calls
`integ_tree.integ_lock` directly (`sweep.py:357`). A future test that patches
`integrate.integ_lock` would therefore not intercept the sweep's lock. No current test
depends on that, and it is the split the brief asks for.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm whether merged or closed/rejected work on the affected paths already supplies or rules out this fix — the one-commit review copy has no upstream history and the brief omits `publish.py` from its recorded search (`brief.md:122`, `template/src/pdca_harness/publish.py:43`).
- [x] Validation — fitness-to-purpose — Decide whether removing leaf and publish imports from the four scoped paths warrants shipping the shared-helper refactor — the demonstrated benefit is reduced import coupling for checkout discovery and footprint inspection (`brief.md:48`, `template/tests/test_sweep_import_light.py:102`).
- [x] C5 added test exercises production, not a copy unverifiable — test file(s) add no import of the production package 'pdca_harness' — may exercise a copy, not production: template/test
- [x] **A third path to `publish`, which the brief doesn't list, sits right on the probes the criterion tests.** `sweep.target_checkouts` starts with `from . import publish  # lazy: publish imports leaves→worktree; avoid an import cycle` (`sweep.py:67`). That import runs every time the function is called, before it checks anything. The function then calls `publish._checkout_path` (`sweep.py:77`, `:84`) and `publish._resolve_target` (`sweep.py:80`). Both `doctor._footprint_counts` (`doctor.py:96`) and `doctor._space_roots` (`doctor.py:120`) call `sweep.target_checkouts(cfg)`. So the criterion "Calling `doctor._footprint_counts(cfg)` and `doctor._space_roots(cfg)` on a minimal `Config` with no target checkouts doesn't load them either" fails even after the direct path (`sweep.py:45`) and the `integrate` path are both fixed. An empty `repo_checkouts` doesn't help, because the import comes before the loop. The brief's Defect says there are "two paths", and its Scope says "on both the direct and the transitive path". Do will find this third path only when the test fails. Revise the Defect and Scope to name `sweep.py:67` and to say where `_checkout_path` and `_resolve_target` will live once they leave `publish`. Both are small and depend only on `brief`/`Config`/`re` (`publish.py:728-767`). `worktree._target` (`worktree.py:762-769`) has the same lazy `publish` import for the same two helpers and should probably be repointed too. Otherwise this is an unplanned second extraction that edits `publish.py` and possibly `worktree.py`. Check that against the "No file overlap with 1196/1197 … or with 1118" claim, which currently covers only `leaves.py`.
- [x] **The success criterion has two parts that the plan's analysis covers unequally.** Part (a), the module import of `pdca_harness.sweep`, is fully explained by the two listed paths. Part (b), the doctor probes at runtime, also needs the `sweep.py:67` fix above. On top of that, `sweep`'s own runtime (`sweep.py:292` calls `target_checkouts`) will keep loading `publish → leaves` whenever `pdca sweep` actually runs. The "Invariant to restore" says the footprint sweep "depend[s] only on the light worktree/lock/marker layer, never on the leaf or publish machinery". As written, that claims more than the criterion checks (import time plus two doctor probes). Either narrow the invariant to what the test asserts or add a runtime assertion on `sweep.sweep(...)`/`target_checkouts`. Otherwise Check is left judging an invariant that no test covers.
- [x] **Removing `publish` from `integrate`'s eager imports is a refactor of `integrate.py` itself, and the brief doesn't scope it.** `integrate.py:91` imports `brief, merged, publish, waves` eagerly for the fold machinery. `sweep` needs only `INTEG_INFIX` and `integ_lock` (`integrate.py:353` already takes `worktree` lazily). Do has two options: move those two names into a light module, or make `integrate`'s `publish` import lazy at every call site in a large module. The brief leaves the choice open ("Do picks how") and prefers removal (§3.1). In practice that means extracting the lock and infix too, which touches `integrate.py` and every caller of `integrate.integ_lock`/`INTEG_INFIX`. The brief should say which option it expects and list `integrate.py` (and `doctor.py:94`) as edited files, so the overlap check against parallel bundles is honest.
- [x] **The dependency resolves but isn't built yet, and the plan relies on its exact design.** `dependency-state.json` shows 1195 `exists: true, state: PLANNED`, and `publisher_confine.py` is not on the target (`ls` fails). The brief takes it as given that 1195 puts `PUBLISH_COPY_INFIX`, `PUBLISH_COPY_MARKER` and `_remove_publisher_copy` in a module that "loads neither `leaves` nor `publish`". If 1195's Do places `_remove_publisher_copy` differently, or its module imports `worktree` (which imports `leaves` lazily at `worktree.py:243`, harmless only while it stays lazy), this bundle's direct-path fix breaks. Consider adding a precondition for Do: confirm on the folded base that `python -c "import pdca_harness.publisher_confine"` does not load `leaves`/`publish`, and STOP if it does.
- [x] **The tracker record is thin, and the scope change was decided outside it.** The issue body has one suggested fix ("move `PUBLISH_COPY_*` to a light shared module, or import lazily in `sweep`") and no comments (`notes.json` `"comments":[]`). The widened goal rests only on a Plan-time human ruling "brief 1076 with a widened goal", which the brief says to record on #1076 "before publish". Since the brief's measurement already misses `sweep.py:67`, that tracker comment should describe all three paths, so the issue matches what ships. The labels `sev:trivial` / `priority:P3` / `area:cli` also fit poorly with a medium, multi-module extraction. The human should decide whether the widened scope is still worth a P3.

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
