# Advisory code review — issue 1148 (template-integration-release-candidate-rule)

Lens: bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` with the patch applied.

## Findings

- NEEDS-HUMAN [human] — **The added render test goes against the brief's scope.** The brief lists "a new render test" as out of scope, because no existing test checks §2's fields. The patch still adds one: `tests/test_render_and_run.py:253`. It also adds about 150 lines of support code, mostly a hand-written Markdown parser (`_section` `:94`, `_items` `:142`, `_branch_rule_gaps` `:167`, phrase tables `:44-85`). To support it, the patch moves the class into a shared `setUpClass` render (`:190-218`) and changes two other files: `tests/copier_support.py:12-13` and `tests/test_update_compat.py:252`. Rounds 1 and 2 pushed in this direction ("if the test is retained"), but nobody has decided whether to keep it. Keeping it means future 05 and INTEGRATION prose is held to fixed phrases, and the parser is one more surface covered by the rubric's "Hand-written Markdown parsing" class. Dropping it reverts to the brief's accepted docs-only path: C4 exits 77 and the change goes to §6. This is a scope and maintenance call, not a code defect.
- **The test pins wording the patch does not change** (advisory, no tag). `tests/test_render_and_run.py:84` requires 05 §Maintenance to keep `"act-log entries (A6 append-only)"` and `"A1 (no Act mid-cycle)"`. The `LIVE_LINES`/`CANDIDATE_RULE` tables (`:45-59`) pin seven and four exact phrases. A later edit to 05 §Maintenance that changes only wording and keeps the meaning will turn this case red. This is deliberate, per the comment at `:60-64`. If the test is kept, the phrase lists could be cut to one or two key words per required part. That would still catch a missing part with less churn.
- If the test is kept, the parser is correct for the shipped docs and fails closed. Fence open and close match opener character and length (`:114-121`). Comment handling covers comments that open and close on one line and comments that span lines (`:122-129`). The title matches exactly. A missing anchor item gives `at = len(labels)`, so the check reports a gap rather than passing by mistake (`:174-177`). A heading with a closing `#` sequence (`## … ##`) would not match, but that shows up as a red "no list item" failure, never a false green. No defect.

## Correctness checks that came up clean

- Skip and cleanup order: `import_copier()` runs before `mkdtemp` (`tests/test_render_and_run.py:197-201`). `addClassCleanup` also runs when `setUpClass` raises, so a failed render does not leave temp files behind. `tests/run_root_suite.py:61-67` already counts a skip raised in `setUpClass` as not executed, so a copier-less run is still reported as UNVERIFIABLE and never counted as evidence.
- Shared-fixture coupling: `test_branch_rules_…` only reads the render. `test_render_then_slice` runs the generated suite in `out`, which does not touch either doc. Test order does not matter.
- Changed cross-references: `tests/test_update_compat.py:252` cites `test_render_and_run.py:197`, which is the `import_copier()` line. `tests/copier_support.py:12-13` now gives the correct skip location for each suite. No other doc still describes the old skip placement.
- CI runs the new case: `.github/workflows/render-check.yml:44` runs `tests.test_render_and_run`, and `gate-logs/T3-suite.log` shows both cases `ok`.
- The template prose fits the brief. `template/docs/INTEGRATION.md.jinja:27-33` uses the `- **Label:** TODO …` style and puts both items after Master-vs-maintenance. `template/PCDA/quality-cycle/05-repository-integration.md:57-58` sends the live-lines update through Act with an A6 act-log entry. That agrees with §Maintenance, which the patch leaves untouched, and the prose stays neutral on when a release branch is created. The change adds no `pdca.toml` key, so no template config needs to change in step.
- Iteration-2 findings are resolved: the duplicated fixture became one `setUpClass` render. The inaccurate docstring about `rubric.py` was corrected (`:103-105`).

Apart from the scope decision above, the diff is clean on both lenses.

<!-- pdca:leaf-complete -->
