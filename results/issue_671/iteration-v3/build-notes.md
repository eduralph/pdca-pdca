# Build notes — issue 671 / cleanup-closes-a-duplicate-as-a-duplicate (iteration 3)

Target: `eduralph/pdca-harness` `main`. Worktree HEAD = `origin/main` = `43b112c`; the brief's
`d6057eb` is an ancestor. Since `d6057eb`, `cleanup.py` and `test_cleanup.py` are unchanged;
`brief.md.tpl` (Disposition hint now at `:90-97`) and `docs/07-crosscutting.md` (cleanup
table now at `:1133-1142`) have moved. "Pre-patch" lines below are on `43b112c`; all other
lines are on the patched worktree.

I started from the iteration-2 patch (`iteration-v2/patch.diff`, applied cleanly to
`43b112c`) and changed only what the two carry-forward findings ask for.

## Finding 1 — a bundle that names itself (fixed)

The reviewer was right. With iteration 2, bundle 40 with `Duplicate of: #40` and
`Close when: now` ran `gh issue close 40 … --reason duplicate --comment "Closed as a
duplicate of #40."`. A bundle with `Close when: #40 closed` waited forever with "waiting on
#40 to close (still open)", and `Close when: PR #42 merged` on bundle 42 asked gh for a PR
that cannot exist and reported "could not be read; a later run retries" on every run.

Changes, all in `template/src/pdca_harness/cleanup.py`:

- `:400-406` (`_duplicate_row`): the target is parsed as a number
  (`target = int(m.group(1))`, so `#041` is 41) and compared with the bundle's own issue
  number. If they match, the row is report-only: "duplicate — `Duplicate of: #40` names
  this issue itself — no action; record the issue it duplicates as
  `- **Duplicate of:** #N`, then re-run". This runs before the condition is read.
- `:330-371` (`_close_condition`): it now takes `number`. After the value is matched
  against `PR #M merged` / `#M closed`, `M` is compared with `number` before any gh call.
  If they match, the verdict is `never` with the text "`Close when: …` names this issue
  itself, so it can never be met". `_duplicate_row` turns `never` into the existing
  "needs a human decision" row (`:418-421`). I restructured the function a little so the
  number is parsed once for both forms (`pr_m` / `issue_m`, `:340-346`); the behaviour of
  every other branch is unchanged (same verdicts, same texts, with the number rendered from
  `int`).
- `:413` the call passes `number`.
- Docstrings: module matrix `:35-37` and `_duplicate_row` `:382-384` now list "names the
  issue itself" among the report-only cases. Same in the docs table,
  `docs/07-crosscutting.md:1141`.

Why `never` and not `unknown` or `wait`: this row only runs while the bundle's issue is
open, so `#40 closed` cannot hold while cleanup could act on it. And GitHub numbers
issues and PRs in one sequence per repo, so `PR #40` cannot exist in the tracker repo when
issue #40 does (the brief defines `PR #M` as the tracker repo's PR). A `wait` or `unknown`
row would tell the human to wait for something that cannot happen. `never` already means
"needs a human decision", which is what the slip needs.

gh does the same check for its own flag: `--duplicate-of` refuses the current issue
("`--duplicate-of` cannot reference the current issue", gh v2.103.3
`pkg/cmd/issue/close/close.go`). We don't pass `--duplicate-of` (the brief pins
`--reason duplicate --comment`), so nothing in gh catches it for us; this check does.

Tests added to `class DuplicateClose` in `template/tests/test_cleanup.py`:

- `:794-805` `test_target_naming_the_issue_itself_is_report_only`: bundle 40 with
  `Duplicate of: #40`, bundle 42 with `Duplicate of: 042` (pins the number comparison),
  both `Close when: now`, one `--apply` run. Asserts no `gh issue comment`/`close`, and each
  row says "names this issue itself" and how to record the target.
- `:807-822` `test_condition_naming_the_issue_itself_needs_a_human`: bundle 40 with
  `Close when: #40 closed`, bundle 42 with `Close when: PR #42 merged`. Asserts no
  mutation, no `gh pr view` call at all, and each row says "names this issue itself",
  "can never be met" and "human decision".

## Finding 2 — the live GitHub call (evidence gathered; one live write left to a human)

The tests fake gh, so nothing in the suite shows that github.com accepts the exact call
the duplicate row makes: `gh issue close N --repo R --reason duplicate --comment BODY`, with
no `--duplicate-of` (built by the unchanged `_close_issue`, `cleanup.py:218-221`). I chose
not to make that call: proving it needs a write on GitHub (a scratch repo plus two issues on
the user's account), a visible change outside the worktree and bundle, of the same kind as
the pushes and PRs this beat must not make. Instead I collected read-only evidence (every
call below is a read; none changes anything on GitHub):

1. **What gh sends.** Installed gh is 2.103.3. Its source at tag `v2.103.3`,
   `pkg/cmd/issue/close/close.go` (read with `gh api repos/cli/cli/contents/…?ref=v2.103.3`):
   `--reason` is an enum flag `{completed|not planned|duplicate}`. With `--comment`, gh
   first posts the comment (`prShared.CommentableRun`), then calls the GraphQL mutation
   `closeIssue(input: {issueId, stateReason: "DUPLICATE"})`. `duplicateIssueId` is only set
   when `--duplicate-of` is given; otherwise it is dropped (`json:"duplicateIssueId,omitempty"`).
   gh's own unit test for this path, "close issue with duplicate reason" in `close_test.go`,
   asserts the mutation input has exactly 2 fields: `issueId` and `stateReason: DUPLICATE`.
2. **What GitHub's schema allows.** Live GraphQL introspection of github.com (2026-11-09):
   `IssueClosedStateReason` = `COMPLETED`, `NOT_PLANNED`, `DUPLICATE`;
   `CloseIssueInput.duplicateIssueId` is a nullable `ID` (optional); only `issueId` is
   required.
3. **What github.com accepts today.** A GraphQL search for issues closed as duplicate
   (`is:issue is:closed reason:duplicate sort:updated-desc`, first 100): all 100 have a
   last `ClosedEvent` with `stateReason: DUPLICATE`, and **84 of them have
   `duplicateOf: null`**, so github.com closed them as duplicates with no linked target.
   Example, kimai/kimai#6201: a comment by `Kimai-Support` at 2026-11-09T11:52:25Z, then a
   `ClosedEvent` with `stateReason: DUPLICATE`, `duplicateOf: null` at 11:52:27Z. That is the
   same comment-then-close-as-duplicate-with-no-target sequence our call makes; the
   account closed issues about every 7 seconds, so it was a script using the API. (cli/cli's
   own 10 latest duplicates all had a linked target, so they don't show this either way.)
4. **gh version.** `--reason duplicate` arrived in gh commit `01c83acfe` (2026-03-01);
   the first release with it is v2.88.0 (2026-03-10; `compare/01c83acfe...v2.88.0` is
   "ahead", `...v2.87.3` is "behind"). An older gh rejects `--reason duplicate` while
   parsing flags, before any API call, so no comment is posted and `_close_issue` reports a
   failed row (`cleanup.py:222-224`).

What is still unproven: a run of our own exact call against github.com. Point 3 shows the
service accepts a duplicate close with no target, but I can't tell whether that script used
GraphQL `closeIssue` (gh's path) or the REST `state_reason` field. If github.com did reject
it, the failure would be: gh has already posted the comment, the close fails, cleanup
reports the row as failed and exits 1, and a retry finds its own comment, does not post it
again (`_close_issue`'s probe), and fails the same way. The issue is never closed for the
wrong reason, but it would carry a "Closed as a duplicate of #N." comment while still open.
That is the same partial state the existing not-planned path can already reach on a
transient failure (`_close_issue` docstring, `cleanup.py:193-201`).

I added a 3-line comment at the call (`cleanup.py:430-432`) saying what gh sends and that
the comment is what names the target, so a reader of the code sees why no
`--duplicate-of` is passed and that the schema allows it.

NEEDS-HUMAN external dependency: live github.com close as duplicate (`gh issue close N --repo R --reason duplicate --comment BODY`, no `--duplicate-of`) — the tests fake gh and the build made no GitHub writes, so this exact call was never run against github.com; read-only evidence (gh v2.103.3 source and tests, the live GraphQL schema, 84 of 100 recent github.com duplicate closes with no linked target) says it works. Run the scratch-repo check below, or accept on that evidence.

```toml
[[doctor.checks]]
id    = "gh-duplicate-close"
cmd   = "gh issue close --help | grep -q 'not planned|duplicate' && gh api graphql -f query='{ __type(name: \"IssueClosedStateReason\") { enumValues { name } } }' --jq '.data.__type.enumValues[].name' | grep -qx DUPLICATE"
hint  = "pdca cleanup closes a duplicate bundle with `gh issue close --reason duplicate`: needs gh >= 2.88.0 (gh upgrade path for your OS), and a GitHub whose close reasons include DUPLICATE (github.com does)"
level = "WARN"
```

That row is read-only, so `pdca doctor` can run it every time. It checks the client flag
and the server schema, not the write itself. I ran its `cmd` here: exit 0; with
`duplicate` changed to `duplicateX` in the first grep, exit 1. The snippet parses with
`tomllib` and decodes to exactly the command I ran.

**Scratch-repo check (about a minute; creates and deletes a private repo you own):**

```sh
R=<your-user>/pdca-dup-check
gh repo create "$R" --private
gh issue create -R "$R" -t target -b x          # becomes #1
gh issue create -R "$R" -t duplicate -b x       # becomes #2
# the exact argv _close_issue builds (cleanup.py:218-221):
gh issue close 2 --repo "$R" --reason duplicate --comment "Closed as a duplicate of #1."
gh issue view 2 --repo "$R" --json state,stateReason,comments \
  --jq '{state, stateReason, last: .comments[-1].body}'
# expect: {"last":"Closed as a duplicate of #1.","state":"CLOSED","stateReason":"DUPLICATE"}
gh repo delete "$R" --yes      # needs the delete_repo scope: gh auth refresh -s delete_repo
```

If it prints that, clear the §6 item. If the close fails, the row needs `--duplicate-of`
after all, which the brief ruled out; that would go back to Plan.

## The full change (for a reader who did not see iterations 1 and 2)

- `template/src/pdca_harness/cleanup.py`
  - `:31-37` module docstring matrix: a duplicate row; the old close/no-fix row (pre-patch
    `:31-32`) now says "not a duplicate" (`:38-39`).
  - `:58` `import re`.
  - `:103-114` `_pr_state(url, repo="")` (pre-patch `:95-108`): optional `--repo`, so the
    bare PR number of `Close when: PR #M merged` is read from the tracker repo (brief's
    citation note). Existing callers pass a URL and no repo, so their argv is unchanged.
  - `:323-327` the `Close when` forms and the `Duplicate of` form as regexes
    (case-insensitive, `#` optional).
  - `:330-371` `_close_condition(cond, number, repo)` → `(verdict, text)`; only `met` may
    close. Self-reference → `never` (no gh call). PR (`_pr_state`): MERGED→met,
    OPEN→wait, CLOSED→never, unreadable→unknown. Issue (`_issue_state`, pre-patch
    `:77-92`): OPEN→wait, CLOSED+COMPLETED→met, CLOSED with any other reason→never,
    unreadable→unknown. Any other value→unknown.
  - `:374-437` `_duplicate_row(d, st, number, repo)`, modelled on the cited peer
    `_split_parent_row` (pre-patch `:235-308`): reads the bundle record, checks other
    tracker items fail-closed, and closes through
    `_close_issue(..., reason="duplicate", fallback_body=body, prefer_bundle_comment=False)`
    with a body it builds (hand `tracker-comment.md`, then "Closed as a duplicate of #N."
    plus the met condition when it is not `now`), the same shape as pre-patch `:300-308`.
    Returns None when the bundle has neither a `Duplicate of` field nor a `duplicate`
    marker, so the old not-planned row runs unchanged.
  - `:554-559` the hook, inside `if _empty_patch(d):` (pre-patch `:425`), after the
    merged-PR and unreadable-PR checks, so a merged PR still closes as completed.
- `template/templates/brief.md.tpl:98-103`: the two optional fields right after
  `Disposition hint` (pre-patch `:90-97`), each a wrapped `<…` placeholder with a short
  explanation. Unchanged from iteration 2.
- `docs/07-crosscutting.md:1141-1142` (pre-patch `:1141`): a duplicate row in the cleanup
  table; the old row now says "not a duplicate" and "as `not planned`".
- `template/tests/test_cleanup.py:627-854` `class DuplicateClose(CleanupBase)`, 19 tests:
  cases (1)–(5) of the criterion, the `tracker-comment.md` sub-case, the `likely-close` +
  `Duplicate of` case, unreadable and unrecognized conditions, the two self-reference
  tests (new here), and two not-planned guards (one reads the real template placeholders,
  from iteration 2).

Marker semantics, re-checked on `43b112c`: the driver writes `close_class + "\n"`
(`driver.py:259`), where `close_class` is the first configured class contained in the
hint (`driver.py:222-249` → `config.py:542-553`; the default order `config.py:21-27` puts
`likely-close` before `duplicate`). So `likely-close — duplicate of #463` writes
`likely-close`, as the brief says.

## Choices and what I ruled out

- **No live write, by choice.** Creating a repo and issues on the user's GitHub account is
  a visible change outside the worktree and bundle, the same kind of action as the pushes
  and PRs this beat must not make. Left to the human, with the commands above.
- **Self-check on both condition forms, not only `#M closed`.** The finding names
  "the condition's `#M`". For `PR #M merged` the old code was already report-only (gh
  fails, "could not be read"), but it told the human to wait for a retry that can never
  help. Both forms share the one check (`:345-347`), run before any gh call, so covering
  the PR form adds no code.
- **Numbers compared as integers.** `int(…)` on the regex group, so `#041`/`041` match
  issue 41 and render as `#41`. `int(number)` cannot fail here in practice: the bundle's
  number has passed `number.isdigit()` (pre-patch `:316`) and gh has returned an OPEN state
  for it. Any exception would still be caught by `run`'s per-bundle `except`
  (`cleanup.py:646`) and become a report-only "planning failed" row.
- **`Duplicate of` equal to the `Close when` issue is allowed** (`Duplicate of: #41`,
  `Close when: #41 closed`): "close as a duplicate of #41 once #41 is fixed" is a normal
  case, not a slip.
- **Strict parsing kept from iteration 2.** A backticked `` `now` `` or `#463 — same root
  cause` is reported as unrecognized, never acted on ("unknown never acts", pre-patch
  `cleanup.py:36-41`, `:80-81`).
- **`docs/08-command-reference.md`** (new on `main` since the brief) summarises cleanup in
  one line and links to the docs 07 table this patch updates. Not edited: outside the
  brief's named scope, and it already leaves out the other report-only cases.
- I did not act on the 6 deferred findings (held for the human, not build work) and did
  not read `deferred-findings.json`.

## Test runs (project runners, from the instance root, `PDCA_BUNDLE`/`PDCA_WORKTREE` set, each under `timeout`)

- **New tests against iteration 2's code** (the red for this iteration's change): with
  only the two new tests added, C4's green leg reported `Ran 56 tests … FAILED
  (failures=2)`: `test_target_naming_the_issue_itself_is_report_only` saw
  `['gh', 'issue', 'close', '40', '--repo', …]` (it closed #40 as a duplicate of itself),
  and `test_condition_naming_the_issue_itself_needs_a_human` saw
  `['gh', 'pr', 'view', '42', '--json', 'state', '--repo', …]`.
- **C4 `engine/scripts/run-verify.sh`** on the final patch: green leg `Ran 56 tests … OK`;
  red leg (production hunks reverted, test kept) `Ran 56 tests … FAILED (failures=18)`;
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The one
  `DuplicateClose` test that passes on the red leg is
  `test_wontfix_marker_without_a_target_still_closes_not_planned`, a guard that today's
  behaviour is kept, so it should pass on main.
- **T2 `engine/scripts/run-docs-check.sh`** on the final patch: `lint_docs: OK`,
  `render_site: wrote 70 page(s)`, `link audit OK`; `PDCA-EVIDENCE: docs lint clean, site
  render + link audit clean`.
- **T3 `engine/scripts/run-suite.sh`** on the final patch: root suite `Ran 52 tests …
  OK`, driver suite `Ran 2965 tests … OK (skipped=2)` (iteration 2: 2963; +2 new tests);
  `PDCA-EVIDENCE: root suite OK, driver suite OK`. An earlier T3 run, started before a
  one-cell docs rewording and a test-comment edit, gave the same counts.
- The C4 red leg's 18 failures are all `FAIL:` (assertions); the log has no `ERROR:` and
  no `unittest.loader._FailedTest`, so the module imported and ran on the reverted code.
- The worktree diff is byte-identical to `patch.diff` after every gate run (`cmp`), so the
  C4 red leg's revert was restored. `git apply --cached --check` of the final `patch.diff`
  on a clean index at `43b112c` succeeds; `git diff --check` reports no whitespace errors.
- **Formatter / commit hooks:** the target configures none. No `.pre-commit-config.yaml`,
  ruff/flake8/black config or root `pyproject.toml` (`template/pyproject.toml.jinja` is
  rendered output); `core.hooksPath` unset and the hooks dir holds only `.sample` files;
  CONTRIBUTING.md names no linter; CI (`.github/workflows/`) has no lint job. The commit
  rule that does apply is DCO (`dco.yml`), which is the publisher's commit, not the patch.
  Added Python lines are all ≤ 100 characters, like the file; both files compile.

## Self-refutation

- **(a) Genuine red? Yes.** C4 reverted only the production hunks (`cleanup.py`,
  `brief.md.tpl`, the docs table; the test file kept) and the module went `FAILED
  (failures=18)` on assertions, not import errors: main closes every one of these bundles
  as `not planned` at once. For this iteration's change specifically, the two new tests
  failed against iteration 2's production code (above), which is that code minus the two
  self-checks.
- **(b) Production path? Yes.** Every test drives the real `cleanup.run` → `_plan_bundle`
  → `_duplicate_row` → `brief.field` / `_close_condition` → `_close_issue`. Only
  `subprocess.run` and `shutil.which` are patched, through the existing `CleanupBase`
  fake `gh` (`test_cleanup.py:49-116`); assertions read the exact gh argv production
  builds and the row text it prints.
- **(c) Fixture includes the fault? Yes.** Real COMPLETE bundles (accepted §9,
  whitespace-only `patch.diff`, a `close-disposition` marker) with an OPEN tracker issue.
  The new tests' bundles carry the exact slips the reviewer described: `Duplicate of: #40`
  on bundle 40 (and `042` on 42), `Close when: #40 closed` on 40, `PR #42 merged` on 42.
  The live GitHub write is the one element no fixture here includes; that is the
  NEEDS-HUMAN item above.

## Housekeeping notes for the human

- `results/issue_671/.c4-run.log` is the log of my C4 run on the final code (written into
  the bundle dir, one of my allowed roots). Not part of the deliverable.
- `results/issue_671/.red-leg-prod.patch` is a leftover scratch file from iteration 1.
- `results/issue_671/test_cleanup.py` is this iteration's copy of
  `template/tests/test_cleanup.py` (byte-identical to the worktree file).
- Network calls I made, all reads: `gh api` for the gh source/tests/commits/releases in
  `cli/cli`, GraphQL schema introspection, one GraphQL search plus timeline reads on public
  issues (`cli/cli`, `kimai/kimai`). No writes to any GitHub repo.
