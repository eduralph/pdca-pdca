# Build notes — issue 671 / cleanup-closes-a-duplicate-as-a-duplicate (iteration 2)

Target: `eduralph/pdca-harness` `main`, worktree HEAD = `origin/main` = `43b112c`. The
brief's `d6057eb` is an ancestor. Since `d6057eb`, `cleanup.py` and `test_cleanup.py` are
unchanged; `brief.md.tpl` (Disposition hint now at `:90-97`, was `:89`) and
`docs/07-crosscutting.md` (cleanup table now at `:1133-1142`, was `:860-871`) moved.
"Pre-patch" lines below are on `43b112c`; the others are on the patched worktree.

## What this iteration changes, and why

The carry-forward had one build finding: nothing pinned the case the new template lines
create most often — a non-duplicate close bundle (wontfix, by-design, …) whose brief still
carries the untouched `- **Duplicate of:** <optional, …` / `- **Close when:** <optional, …`
placeholders. Today `brief.field` drops them (pre-patch `brief.py:107-119` `_is_placeholder`
treats a value that opens with `<` and has no `>` as unfilled; `:122-130` `field` skips
it), so the bundle closes as `not planned`. If that rule ever changed, those bundles would
quietly turn into report-only duplicate rows.

Added `test_template_placeholders_left_unfilled_still_close_not_planned`
(`template/tests/test_cleanup.py:801-823`):

- It reads the real `template/templates/brief.md.tpl` (via the file's existing
  `TEMPLATES` constant, `test_cleanup.py:24`), checks both placeholder lines are there (so
  the guard can't go vacuous if the lines are dropped), fills in only the Slug (so the brief
  is "authored" per `brief.is_placeholder`, pre-patch `brief.py:161-178`), and writes it as
  `brief.md` for three COMPLETE bundles with an empty patch and an OPEN issue.
- Markers `wontfix`, `by-design` and `likely-close`. I added `likely-close` because it is
  the riskiest: a filled `Duplicate of` turns a `likely-close` bundle into a duplicate
  (brief criterion), so a placeholder that stopped reading as absent would capture every
  `likely-close` bundle.
- One `--apply` run; asserts exactly one mutation per issue (40, 42, 44), each a
  `gh issue close` with `--reason` = `not planned`.
- Reading the template rather than pasting its two lines keeps the test in step if the
  placeholder wording changes.

The production code is the previous attempt's, unchanged in behaviour (re-applied with
offsets; `git apply` reported only line offsets). Two whitespace-only tidy-ups:
`cleanup.py:321-322` now has two blank lines between `_split_parent_row` and the new
module constants (it had one), and `test_cleanup.py:625-626` has two blank lines before
`class DuplicateClose` (it had three).

I did not act on the 5 deferred findings (held for the human, not build work), and did not
read `deferred-findings.json`.

## The full change (for the reader who did not see iteration 1)

- `template/src/pdca_harness/cleanup.py`
  - `:31-39` module docstring matrix: new duplicate row; the old close/no-fix row (pre-patch
    `:31-32`) now says "not a duplicate".
  - `:58` `import re`.
  - `:103-114` `_pr_state(url, repo="")` (pre-patch `:95-108`): optional `--repo`, so the
    bare PR number from `Close when: PR #M merged` is read from the tracker repo (brief's
    citation note). Existing callers pass a URL and no repo — unchanged argv.
  - `:323-327` the three `Close when` forms and the `Duplicate of` form as regexes
    (case-insensitive, `#` optional).
  - `:330-366` `_close_condition(cond, repo)` → `(verdict, text)`; only `met` may close.
    PR (`_pr_state`): MERGED→met, OPEN→wait, CLOSED→never, unreadable→unknown. Issue
    (`_issue_state`, pre-patch `:77-92`): OPEN→wait, CLOSED+COMPLETED→met, CLOSED with any
    other reason→never, unreadable→unknown. Any other value→unknown.
  - `:369-422` `_duplicate_row(d, st, number, repo)`, modelled on the cited peer
    `_split_parent_row` (pre-patch `:235-308`): reads the bundle record, checks other
    tracker items fail-closed, and closes through
    `_close_issue(..., reason="duplicate", fallback_body=body, prefer_bundle_comment=False)`
    with a body it builds (hand `tracker-comment.md`, then "Closed as a duplicate of #N."
    plus the met condition when it is not `now`) — the same shape as pre-patch `:300-308`.
    Returns None when the bundle has neither a `Duplicate of` field nor a `duplicate`
    marker, so the old not-planned row runs unchanged.
  - `:539-544` the hook, inside `if _empty_patch(d):` (pre-patch `:425`), after the
    merged-PR and unreadable-PR checks, so a merged PR still closes as completed.
- `template/templates/brief.md.tpl:98-103`: the two optional fields right after
  `Disposition hint` (pre-patch `:90-97`), each a wrapped `<…` placeholder with a short
  explanation.
- `docs/07-crosscutting.md:1141-1142` (pre-patch `:1141`): a duplicate row in the cleanup
  table; the old row now says "not a duplicate" and "as `not planned`".
- `template/tests/test_cleanup.py:627-823` `class DuplicateClose(CleanupBase)`, 17 tests:
  cases (1)–(5) of the criterion, the `tracker-comment.md` sub-case, the `likely-close` +
  `Duplicate of` case, unreadable and unrecognized conditions, and two not-planned guards.

Marker semantics checked against the code the brief cites: the driver writes
`close_class + "\n"` (pre-patch `driver.py:259`), where `close_class` is the first
configured class contained in the hint (`config.py:542-553`; default order
`config.py:21-27` puts `likely-close` before `duplicate`). So `likely-close — duplicate of
#463` writes `likely-close`, as the brief says.

## Choices and what I ruled out

- **Keyed on the field OR the marker** — the brief requires it (the `likely-close` case).
- **Strict `Duplicate of` / `Close when` parsing.** `#463 — same root cause`, or a
  backticked `` `now` ``, is reported as unrecognized, not acted on ("unknown never acts",
  pre-patch `cleanup.py:36-41`, `:80-81`). Accepting wrapping backticks would be a one-line
  `.strip("`")` on each value; I left it out because it was not asked for and it would
  widen what counts as a recorded decision. Worth a human look: the template text itself
  shows the forms in backticks, so a planner may copy them that way and get a report-only
  row with a message that names the problem.
- **An issue closed with any reason other than COMPLETED** reads as "can no longer be
  met", not just NOT_PLANNED: a DUPLICATE or blank-reason close is not "completed" either,
  and "wait" would wait forever. Report-only either way, so never a wrong close.
- **No `--duplicate-of`**, as the brief pins: the argv is `--reason duplicate --comment`.
- **`docs/08-command-reference.md:432-440`** (new on `main` since the brief) summarises
  cleanup as "a COMPLETE or DISCONTINUED bundle whose issue is still open gets it commented
  and closed". Not edited: it is outside the brief's named scope, it already glosses over
  the existing report-only cases (unmerged PR, split parent with open children), and it
  links to the docs 07 table this patch updates.

## Test runs (project runners, from the instance root, with `PDCA_BUNDLE` / `PDCA_WORKTREE`)

- C4 `engine/scripts/run-verify.sh`: green leg `Ran 54 tests … OK`; red leg (production
  hunks reverted, test kept) `Ran 54 tests … FAILED (failures=16)`;
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
- T2 `engine/scripts/run-docs-check.sh`: `PDCA-EVIDENCE: docs lint clean, site render +
  link audit clean`.
- T3 `engine/scripts/run-suite.sh`: root suite `Ran 52 tests … OK`, driver suite
  `Ran 2963 tests … OK (skipped=2)`; `PDCA-EVIDENCE: root suite OK, driver suite OK`.
  (This run started just before the whitespace-only blank-line fix at `cleanup.py:321-322`;
  C4 was re-run after that fix with the same result as above.)
- Patch applies cleanly to `43b112c` (`git apply --cached --check` on a clean index).
- Formatter / commit hooks: the target configures none — no `.pre-commit-config.yaml`,
  ruff/flake8/black config, or `pyproject.toml` at the root (`template/pyproject.toml.jinja`
  is rendered output); `.git/hooks` holds only `.sample` files; CI has no lint job
  (`.github/workflows/`: dco, docs-check, docs-immutability, docs, render-check, …).
  `docs-immutability.yml` covers only `docs/design/{adr,proposals,specs}`, not
  `docs/07-crosscutting.md`. No local linter is installed to run anyway. New Python lines
  are ≤100 chars like the file; the only longer added lines are the two docs table rows.

## Self-refutation

- **(a) Genuine red? Yes.** The C4 gate reverted only the production hunks (`cleanup.py`,
  `brief.md.tpl`; the test file kept) and the module went `FAILED (failures=16)`: the 15
  duplicate-behaviour tests fail on assertions (case (1) gets `not planned` with no `#41`;
  cases (2)–(5) and the unknown cases see a close), and the new template test fails because
  the reverted template has no placeholder lines. With the patch: 54/54 OK.
  The new test is a guard, so its meaningful red is a mutation, not the revert: I changed
  `brief.py:119` to `return v.startswith("<") and v.endswith(">")` (an unterminated `<…`
  no longer counts as a placeholder — the regression the reviewer described) and ran the C4
  script: green leg `FAILED (failures=1)`, only this test, `AssertionError: Lists differ:
  [] != ['40', '42', '44']` — all three bundles went report-only. The older
  `test_wontfix_marker_without_a_target_still_closes_not_planned` stayed green under that
  mutation, which confirms the gap. `brief.py` was then restored with `git checkout`
  (it is not in the patch; `git status` shows only the four patched files).
- **(b) Production path? Yes.** Every test drives the real `cleanup.run` → `_plan_bundle`
  → `_duplicate_row` → `brief.field` / `_close_condition` → `_close_issue`. Only
  `subprocess.run` and `shutil.which` are patched, through the existing `CleanupBase` fake
  `gh` (`test_cleanup.py:49-116`). The new test parses the real `brief.md.tpl` with the
  real `brief.field`; assertions read the exact `gh issue close` argv production builds.
- **(c) Fixture includes the fault? Yes.** Real COMPLETE bundles (accepted §9,
  whitespace-only `patch.diff`, a `close-disposition` marker) with an OPEN tracker issue —
  the shape cleanup closed wrongly before. The new test's briefs carry the two untouched
  placeholder lines (asserted present), the element a changed placeholder rule would trip.

## Housekeeping notes for the human

- I wrote one log file outside the harness roots by mistake: `/tmp/issue671-c4.log` (the
  first C4 run's output). Not deleted (cleanup is the harness's job); later runs piped
  output instead.
- `results/issue_671/.red-leg-prod.patch` is a leftover scratch file from iteration 1, not
  part of this attempt.
- `results/issue_671/test_cleanup.py` is now this iteration's copy of
  `template/tests/test_cleanup.py` (byte-identical to the worktree file).

## Runtime note (not a blocker)

GitHub's `duplicate` close reason needs a `gh` that accepts `--reason duplicate` (the brief
records local gh 2.102.0 as listing it). An older gh makes the close call fail, which
`_close_issue` reports as a failed row (pre-patch `cleanup.py:209-212`) — never a wrong
close. Not run against live GitHub; the test fakes `gh`, as the brief plans.
