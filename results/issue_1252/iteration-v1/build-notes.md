# Build notes — #1252 (dependency marker needs a dependency)

Target: eduralph/pdca-harness @ main (`3047b92`). The line numbers below are in the patched worktree.

## Change

- `template/src/pdca_harness/assemble.py:1070-1124`: the four forms from the brief are now
  module-level regexes (`_DEP_SEPARATOR_RE`, `_DEP_PAREN_RE`, `_DEP_CODE_SPAN_RE`,
  `_DEP_BARE_WORD_RE`). Three new helpers use them:
  - `_dep_name_given` (`:1086`) treats a name as empty when it is `none` or `n/a`. Emphasis
    and a final period are ignored.
  - `_is_needs_human_line` (`:1094`) recognises a following marker, bulleted or bold.
  - `_names_external_dep` (`:1098`) runs the rule over every occurrence of the words. If an
    occurrence has a separator and nothing else, it looks at the next non-blank line.
- `template/src/pdca_harness/assemble.py:1127-1158` (`_declared_external_deps`): the old
  check (the line starts with `NEEDS-HUMAN` and holds the words) still has to pass. The line
  must now also pass `_names_external_dep` (`:1153`). The item text is built exactly as
  before, so `declared_dependencies` still cuts names out the same way and stray `**`
  survives (out of scope). I extended the docstring to describe the new match.
- `dependency_halt.py` is unchanged. `declared_dependencies` still delegates to this one
  parser (`dependency_halt.py:87`), so the invariant "one parser" holds.
- `docs/04-do.md:295-297`: added one sentence saying that a line which names no dependency,
  or says `none` / `n/a`, declares nothing.
- The test is new: `template/tests/test_dependency_marker_prose.py`.

## Interpretation choices

- **Emphasis next to the words.** I strip a run of `*_`` ` immediately after the words before
  trying the forms. With the run stripped, `:** qemu` becomes a separator and `** here.` is
  prose. A space before a backtick stops the strip, so `` `protoc` `` still counts as a code
  span (form 3).
- **The `none` test under form 1.** The value is cut at its first spaced dash
  (`_DEP_SPACED_DASH_RE`), so `none — every tool…` is "none", while
  `none of the runners has KVM — …` is a real name.
- **Bare `-` separator with no spaces.** `external dependency-free build` counts as an item,
  because the brief lists `-` as a separator with no spacing rule. Under **Precedence**, an
  ambiguous line stays an item. This is the same accepted cost as the "false row stays"
  cases.
- **Matching the words.** I matched the literal `external dependency`, as the code did
  before. I did not use `\s+` because it would widen the match to lines it ignores today.

## Alternatives ruled out

- **Requiring ` — <what it blocks>` after a dash separator.** This was attempt 4 on #642.
  It was rejected at sign-off and the brief forbids it.
- **Changing `declared_dependencies` to decide the item.** That would split the decision
  across two parsers and break the brief's invariant.

## Verification

- Project C4 gate: I ran `engine/scripts/run-verify.sh` from the instance root, with
  `PDCA_BUNDLE` set to this output dir and `PDCA_WORKTREE` set to the worktree. Output:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The red leg showed
  `FAILED (failures=30)`. The `_declared_external_deps` half of (a) and (c) failed (18 §6
  rows instead of 1), and (b) passed both before and after the fix, as the brief expects.
- The three suites the brief requires to stay green and unchanged all pass with the new test
  (94 tests): `test_external_dependency_section6`, `test_builder_dependency_halt` and
  `test_evidence_provenance`.
- Full `template/tests` run: 4189 tests, with 1 failure and 1 error. They are
  `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests` (the bwrap
  copy is not trusted in this sandbox) and
  `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`.
  Both are environment-bound, and neither module imports `assemble` or `dependency_halt`.
- `docs/publishing/tools/lint_docs.py` printed `lint_docs: OK`. The repo has no formatter or
  linter hook. Its pre-commit config is a secret guard (gitleaks plus machine-local files),
  and nothing in this patch would trip it. Every added line is ≤100 columns.

## Refuting my own test

- **(a) Genuine red?** Yes. The C4 gate reverted the production hunks of `assemble.py` and
  re-ran the test. It went red with 30 failing subtests across `NotAnItem` (the assemble
  half) and `Section6`, which got 18 rows where 1 was expected. With the patch re-applied it
  went green.
- **(b) Production path?** Yes. The test calls the real `assemble._declared_external_deps`
  and the real `dependency_halt.declared_dependencies`. For (c) it runs the real
  `gates.run_gates`, `assemble.assemble_summary` and `signoff.open_needs_human` over a
  bundle on disk. It mocks nothing.
- **(c) Fixture includes the fault?** Yes. The build-notes text holds every "not an item"
  line from the brief verbatim. They sit after a wrapped sentence ("… No"), and each
  empty-separator marker comes before another marker. The empty-separator cases are also
  tested as the last line and before a heading. The real declaration is in the same file
  and must survive.

No external dependency was missing for this build.
