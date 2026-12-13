# Build notes — issue 1148, attempt 4 (template-integration-release-candidate-rule)

Target: `eduralph/pdca-harness @ release/0.60`. The worktree HEAD is `832a5cc`, which equals
`origin/release/0.60`. Every `path:line` below is on that commit unless it is marked "patched" or
`origin/main`. Final `patch.diff`: 5 files, sha256 `9a995cfd…10b7`.

## What this attempt changes, and why

**The prose is unchanged from attempt 3.** The two doc hunks are byte-identical to attempt 3's
(`cmp` against a clone with `iteration-v3/patch.diff` applied). Attempt 3's review passed them: C1 and
T1 PASS, and its code review said "The template prose fits the brief"
(`iteration-v3/check-advisory-code-review.md:17`).

All the work in this attempt is in the regression test, against the two [impl] findings in the
round-3 carry-forward. Both begin "If retaining the regression". I retained it; see **Scope**.

| Round-3 finding | Why attempt 3's test passed it | What changed |
|---|---|---|
| **C5**: swapping the release-step update for a "may go stale" warning stayed green | It checked each item for a list of words (`_fold` + substring). An ask that keeps those words but changes what they say still passes: a hedge, a negation, a modal. Every word list leaves such a rewording; rounds 2 and 3 each found one. | Each new item is compared to its **whole text**: words and case exact, line wrapping and runs of whitespace ignored (`tests/test_render_and_run.py:38-80` patched). A deliberate rewording now edits the test as well; the comment at `:38-45` says so. |
| **T5**: the prompts under a separate "Historical examples" heading stayed green | `_items` collected every `- **label**` line under §2 whatever stood between them, and `_section` stops only at a heading of the same or a higher level, so a deeper sub-heading changed nothing. | `_lists` (patched `:154-181`) splits §2 into real lists: a blank line, unindented text, any heading at column 0, or a line that does not render ends a list. `_run` (`:184-193`) returns the items from master-vs-maintenance on, **within that item's own list**. The case requires exactly [master-vs-maintenance, release-candidate, live lines] there. |

**A hole I found in my own first version, and closed.** With only the two new items pinned, a
heading, a ` - x` item or a `---` rule indented one to three spaces between master-vs-maintenance and
the new items was read as more text of the master-vs-maintenance item. That item was never compared,
so the case stayed green. In CommonMark such a line either ends the list, starts a sibling item, or,
indented two or three spaces, sits inside the master-vs-maintenance bullet. In every case it renders
between that item and the new ones. This is the T5 class again, just indented. The fix pins the master-vs-maintenance item's text too
(`:54`, `:66-67`), although it is not #1148's. Every line the parser reads into an item of the run is
now compared text, and every other line ends the list. So wherever this parser and CommonMark
disagree, the case can only go red, never green. The `_lists` docstring says this, and the sweep below
has the indented cases.

**§Maintenance is now held whole** (`:81-91`, compared at `:277-280`). Attempt 3 checked two phrases.
Two edits keep both phrases and still break the agreement criterion (b) asks for: "A1 … **does not**
apply" and "act-log entries (A6 append-only) **or in-place edits**". Attempt 3's check passed both.
The guidance's live-lines item cites the section by name ("Per §Maintenance below …"). So an edit to
§Maintenance now fails here and has to re-read the two together. #1148 itself leaves §Maintenance
untouched: `05:179-185` on base, `:181-187` patched, same bytes.

## Scope: deferred to you, not decided here

The brief says `Test file: none` and lists "a new render test" as out of scope (brief: *Scope*, *Test
file*). The sizer's note to you (`sizing.json`) suggests telling Do to drop the test. Whether to keep
it is the deferred C3 finding in `deferred-findings.json`. I kept it because:

1. The round-3 findings say "If retaining the regression, make it …". That is build work on the test,
   not a request to remove it.
2. Attempt 1 shipped without a test, and auto-iterate sent that back. Dropping the test would resubmit
   attempt 1 unchanged, which the carry-forward rules out.
3. The decision is yours at handover, and it is cheap either way.

**If you decide on docs-only**, apply only the doc hunks:
`git apply --include='template/*' patch.diff`. The three test files then stay at base and are
consistent with each other. `tests/copier_support.py` and `tests/test_update_compat.py` change only to
describe the restructured `tests/test_render_and_run.py`.

## The change, with citations (base `release/0.60` = `832a5cc`)

- **`template/docs/INTEGRATION.md.jinja`**. §2 is `:22-26` on base. Two prompts go after `:26`
  (`- **Master-vs-maintenance rule:** TODO (cite the project's own statement)`), in its shape:
  - `- **Release-candidate rule:** TODO / none (…)` at patched `:27-29`: where a fix for a candidate
    goes while the candidate is tested, where everything else goes meanwhile, how fixes travel between
    the lines, and cite the project's own statement.
  - `- **Live lines:** TODO (…)` at patched `:30-33`: the branches the map names that are live now,
    and the release steps that change them (a release or candidate branch is created, a release ships,
    a maintenance branch is retired). It is updated through Act, as an act-log entry recorded with that
    release step.

  The wrapping uses the file's two-space hanging indent (as at `:55-59`). The prompts add no
  `pdca.toml` key and no ADR link. They are informational and leave ADR-0020's [OPEN] supported-release
  list alone (`docs/design/adr/0020-bug-track.md:382-383`).
- **`template/PCDA/quality-cycle/05-repository-integration.md`**. §"2. Branch-target rules" is
  `:49-56` on base. Two bullets go after `:56`, beside the master-vs-maintenance bullet:
  - **The release-candidate rule** at patched `:57`, in the shape of `:55-56`.
  - **The live lines** at patched `:58`. The lines change at release steps, so the branch map is
    updated at each such step, not only once at integration. Per §Maintenance, that update goes through
    Act as an act-log entry (A6 append-only) recorded with that release step, never as a mid-cycle edit.
    That matches §Maintenance as it stands (`:179-185` on base: "Updates land as act-log entries (A6
    append-only). A1 (no Act mid-cycle) applies …").

  The bullets stay neutral on *when* a release branch is created ("a release or candidate branch is
  created"). So they contradict neither ADR-0020 §4 (`docs/design/adr/0020-bug-track.md:130-131`,
  "created when that release ships") nor the candidate model at `origin/main:README.md:237-241` ("The
  first candidate cuts `release/X.Y` from `main`; … fixes for a candidate land there …"). That model
  exists only on `main`, since `release/0.60`'s README is 226 lines.
- **`tests/test_render_and_run.py`**:
  - The render fixture of `test_render_then_slice` (base `:37-56`) moves into `RenderAndRun.setUpClass`
    (patched `:201-226`), so both cases read one render and the §2 case adds none. That was the
    round-2 efficiency finding, resolved the same way in attempt 3.
  - The slice's assertions (base `:58-87`) move unchanged, one indent level out (patched `:228-259`).
  - `import_copier()` stays the first statement, before `mkdtemp` (`:205`).
  - The temp dir is removed by `addClassCleanup` (`:209`). It runs even when `setUpClass` raises,
    which the base `try/finally` (`:39`, `:88-89`) also guaranteed.
  - New: `BRANCH_RULE_ITEMS`/`MAINTENANCE` (`:46-91`), `_words`/`_section`/`_lists`/`_run`
    (`:93-193`), `maxDiff = None` (`:199`, so a drifted text prints whole), and
    `test_branch_rules_ask_for_the_candidate_line_and_the_live_lines` (`:261-280`).
  - `git diff -w --numstat`: +197/-6, against attempt 3's +182/-6.
- **`tests/copier_support.py:12-13`**. The docstring said `RenderAndRun` reaches copier "at the top of
  their test body". It now says `setUpClass`, which is true after the move.
- **`tests/test_update_compat.py:252`**. The comment cited `test_render_and_run.py:37` for the
  `import_copier()` line. It now cites `:205`.

## Verification

**Where it ran.** This sandbox leaves `nobody`-owned placeholder char devices at the worktree root
(`.mcp.json`, `.claude/{agents,hooks,…}`). The test's own `shutil.copytree(REPO, …)` cannot copy those
(attempts 2 and 3 hit this). So every run used a `git clone --shared` of the worktree at `832a5cc`,
with the 59 release tags. The clones are under `$PDCA_DO_OUTPUT/scratch/`, not in the worktree (the
gates copy the worktree) and not in `/tmp`. Python ran there with `env -C`. The patched clone's five
files are `cmp`-identical to the worktree. The interpreter is the instance venv's
(`pdca-pdca/.venv/bin/python3`, Python 3.14.4, copier 9.17.0), the same one the gates use. Every run
had a `timeout`. `scratch/` is working space, not an artifact; the harness reclaims it.

### Red → green (the target's `python -m tests.run_root_suite <case>`, as render-check runs it)

| Leg | Tree | Result |
|---|---|---|
| red | test hunks only, both doc hunks absent (`git apply --include='tests/*'`), the state `run-verify.sh`'s red leg produces | `Ran 1 test` · `FAILED (failures=2)` · `root suite FAILED: 2 failure(s), 0 error(s)` · rc 1 |
| green | full patch | `Ran 1 test in 0.670s` · `OK` · `root suite OK: 1 executed, 0 skipped` · rc 0 |

On the red leg, both §2 subtests fail on the assertion itself, not on import. Each says "Second list
contains 2 additional elements": the list ends at the master-vs-maintenance item. The §Maintenance
subtest passes on both legs, as it should, because base leaves it as it is.

### Mutation sweep: this test vs attempt 3's, on the same mutations

Method: edit the **template source** in the clone, run the one case through
`python -m tests.run_root_suite <case>`, then restore the file. Each mutation asserts that its target
text occurs exactly once and that the file changed, so a mutation that silently does not apply cannot
read as green. Attempt 3's prose is byte-identical to mine, so the same 45 mutations ran against
`iteration-v3/patch.diff` in a third clone.

**This test: 45 of 45 as intended. Attempt 3's test: 16 that should be red were green.**

| Mutation (INT = `docs/INTEGRATION.md.jinja`, 05 = guidance) | attempt 4 | attempt 3 |
|---|---|---|
| 05: "is updated at each such step" → "may go stale at each such step" (keeps every word attempt 3 checked: the round-3 C5 shape) | red | **green** |
| INT: "updated through Act" → "may go stale unless updated through Act" (same, for the prompt) | red | **green** |
| 05: "…updated at each such step, not only once at integration" → "may go stale between releases" | red | red |
| 05 / INT: new items under `#### Historical examples` / `### Historical examples` (round-3 T5) | red / red | **green / green** |
| INT: "never updated through Act" (negation) | red | **green** |
| INT: "through act" (case) | red | **green** |
| INT ` ### Historical examples` (1-space indent); 05 `  #### …` (2-space) | red / red | **green / green** |
| INT: unindented "Historical examples:" line between | red | **green** |
| INT: ` - **Extra:** x` (1-space sibling) between; `- - -` rule between; `<!-- note -->` line between | red ×3 | **green ×3** |
| 05 §Maintenance: "A1 … does not apply"; "act-log entries (A6 append-only) or in-place edits" | red / red | **green / green** |
| INT: blank line between two of the items (loose list) ×2 | red ×2 | green ×2 (\*) |
| 17 more: drop "TODO / none"; "a release may ship"; "never" → "or a mid-cycle edit"; drop the Act sentence; "goes" → "may go"; drop "a maintenance branch is retired"; remove / swap each item (×6); `## Historical examples`; nested under master-vs-maintenance (×2); `* ` bullets; items in a comment (×2), a ``` fence, an unclosed `~~~` fence; moved to §3; only under a decoy `### 2. Branch-target rules (old)`; §Maintenance heading renamed | red ×24 | red ×24 |
| Controls that must stay **green**: both items re-wrapped differently; 05 live-lines item wrapped over three lines; a comment added inside §Maintenance (it does not render); an extra item after live lines (not constrained) | green ×4 | green ×4 |

(\*) The loose-list rows are where **my parser is stricter than CommonMark**: there, a blank line
between two items ends no list. Attempt 3's green is the CommonMark reading. Mine goes red, and the
`_lists` docstring states it. §2 in both docs is a tight list. So attempt 3's real misses are 14,
including both round-3 shapes.

### T3: the project's wrapper `engine/scripts/run-suite.sh`, patched vs base

Both legs ran in parallel on separate clones, each under a `timeout 3300`.

| | base `832a5cc` | patched |
|---|---|---|
| root suite (`discover -s tests -v`) | 61 cases, `FAILED (failures=1)` | 62 cases, `FAILED (failures=1)` |
| the one root failure | `test_render_then_slice` | `test_render_then_slice` (the same) |
| rendered instance's own suite, inside that case | 3,928 · failures=2, errors=1, skipped=31 | identical |
| offline driver suite (`template/tests`) | 3,928 · failures=1, errors=1, skipped=19 | identical |
| wrapper verdict | `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)` | identical |

- **The failing-case sets of all three runs are identical on base and patched** (`diff` of the
  sorted `FAIL:`/`ERROR:` lines is empty).
- **Only one verdict differs: the new case, `ok`.** The patched leg executed every suite that imports
  or mocks the changed code (rubric, "Tests CI does not run"):
  - `test_copier_availability`: all `ok`. It re-imports `test_render_and_run` with copier
    unimportable, checks that every case skips with the truthful reason, and checks that no temp dir
    survives a skip. With the render in `setUpClass`, that skip is raised before `mkdtemp`.
  - `test_update_compat`: 5/5 `ok` with real tags. It renders the prior release and runs
    `copier update` onto the patched template.
  - `test_render_cli_name`, `test_prior_release_ref`, `test_workflows`, `test_secret_guard_sync` and
    `test_stack_mode_live_tool`: all `ok`.

  render-check CI runs only `test_render_and_run`, `test_update_compat`, `test_workflows` and
  `test_secret_guard_sync`, so the rest are covered by this run and by the T3 gate.
- **The three failures inside the rendered suite are bound to this sandbox and the same on both
  trees**:
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (ERROR, `PermissionError`);
  - `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback`;
  - `test_leaf_sandbox_install…test_real_installed_copy_nests` (bwrap user-namespace nesting).

  The direct driver-suite run has the first and the last of these, on both trees. Attempts 2 and 3
  saw the same cases, and they pass in the gate environment. The patch touches nothing under
  `template/src` or `template/tests`.
- **Efficiency.** The §2 case costs about 0.7 s and adds no render. `test_render_then_slice` still
  spends about 160 s running the rendered suite, as on base.

### T2 and docs CI parity (each `docs-check.yml` step, on the worktree)

- `engine/scripts/run-docs-check.sh`: `lint_docs: OK`; `render_site` wrote 76 pages, `link audit OK`.
  Mermaid came from the gitignored `.cache/` a previous attempt left in the worktree; no network.
- `.github/docs-check` unittests: 6 OK. `test_docs_permission_mode.py`: 6 OK.
- `docs_links.py` from the base commit: 670 links, 0 broken. `adr_index.py` from the base commit:
  16 ADRs, 0 problems.

### Commit-ready (`.pre-commit-config.yaml`)

- `forbid-machine-local-files`: none of the 5 paths match its pattern.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` on each file: no leaks. The local
  version is 8.21.2; the hook pins 8.30.1.
- `git diff --check` is clean.
- The target configures no Python formatter. Every line of the three test files keeps to the width of
  their base files: `tests/test_render_and_run.py` max 92 characters, as on base.

Nothing is staged or committed; the worktree index is clean.

### Forward merge to `main` (the brief's release-first route)

All five touched paths have the same blob on `origin/release/0.60` and `origin/main` (24f0f38, the
local remote-tracking ref; I did not fetch). `git apply --cached --check` of `patch.diff` against
`main`'s tree, in a temp index, is clean.

## Refute-your-own-test (forced)

- **(a) Genuine red?** Yes. With both doc hunks absent and the test present: `Ran 1 test`,
  `FAILED (failures=2)`, rc 1. Each §2 subtest fails on its assertion, because the list ends at
  master-vs-maintenance. There is no import error: the test imports nothing the patch adds. The sweep
  shows that the whole-text and same-list assertions bind, not only the labels: 41 of 41 red mutations
  go red.
- **(b) Production path?** Yes. The case reads a real `copier.run_copy` render of the working tree. It
  is the same render, with the same answers, that `test_render_then_slice` asserts on. It reads the two
  files an instance receives: `docs/INTEGRATION.md`, rendered from the `.jinja`, and
  `PCDA/quality-cycle/05-repository-integration.md`, copied through `_subdirectory: template`
  (`copier.yml:13`). No copy, mock or stand-in of either document is involved. The sweep mutated the
  template **source** and re-rendered each time.
- **(c) Fixture includes the fault?** Yes. The fixture is the full render of the tree under test, so
  the base §2 lists (`INTEGRATION.md.jinja:22-26`, `05:49-56`) are exactly what the red leg renders and
  fails on. Nothing is curated out.

## Alternatives ruled out (with costs)

- **Ship no test (attempt 1's shape).** That drops the three test-file hunks (+245/−54 raw,
  +200/−9 with `-w`). The doc hunks are the same either way. The carry-forward rules out resubmitting it unchanged, so I did not. Your deferred
  C3 decision can still go there with the one-line `git apply --include='template/*'`.
- **Keep attempt 3's word lists and add the missing phrase**, e.g. "is updated at each such step".
  That is about 5 lines. Of the text rows that attempt 3 passed, it closes only `G-cf3-c5b`: the
  negation, the "may go stale unless updated through Act" prompt hedge (that phrase is in 05 only), the
  two §Maintenance weakenings and the case change all keep every listed word. Each round would add
  phrases until the list was the whole text. Whole text costs 15 more lines than attempt 3's lists
  (+197 vs +182 with `-w`), and it is the only version with no rewording left to find.
- **Fix only the sub-heading case** (stop `_section` at any heading, which also catches the indented
  ones). That is about 1 line. It still misses the unindented paragraph line, the 1-space sibling item,
  the `- - -` rule and the comment line (4 rows above). It would also cut §2 short if §2 ever had a
  sub-heading of its own.
- **Parse with markdown-it-py** (the T2 deps). Render-check installs only `copier`
  (`.github/workflows/render-check.yml`, "Install copier"), and the root suite has no markdown
  dependency. That would be a workflow change, out of scope here. The pin-the-run design makes the
  hand-written reader safe as it is: where it disagrees with CommonMark it can only fail.
- **A CommonMark-exact loose-list rule** (a blank line followed by another item keeps the list). That
  is about 5 more lines. It would also need comment-only lines told apart from blank ones, or
  `<!-- note -->` between two items would stop going red. Neither §2 list is loose, so I kept the
  stricter rule and documented it.

## For Check / sign-off

- **C4 exits 77 `PDCA-UNVERIFIABLE` by design.** `run-verify.sh` classifies `*.md` and `*.md.jinja` as
  non-behavioural, so no production hunk can be reverted, and the brief's Falsifiability section
  predicts this. The red → green above is the test's own run, repeatable with the commands quoted.
- **External dependencies:** none beyond the brief's. copier is a required doctor row and was present.
- **Act candidate (repeated from attempt 3, now with numbers).** Three auto-iterate rounds went into a
  test that the brief scopes out. Round 1 sent a docs-only C4 row back as [impl]: "does a rendered
  red→green suffice?". That row is `PDCA-UNVERIFIABLE` by classification on a brief that predicts it,
  so it looks like a [human] item. Rounds 2 and 3 then hardened a word-list test against one mutation
  at a time. A carry-forward that says "if retaining X", where the brief excludes X, looks like a scope
  question for the human, not build work.
