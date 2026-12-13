# Build notes — issue 1148, attempt 3 (template-integration-release-candidate-rule)

Target: `eduralph/pdca-harness @ release/0.60`. The worktree HEAD is `832a5cc`, which is
`origin/release/0.60`. Every `path:line` below is on that commit unless it is marked as
"patched" or `origin/main`.

## What this attempt is

The two prose changes from attempt 2 already passed review: T1 found them "beside the maintenance rule … agrees
with … §Maintenance", and code review found "the two docs edits have no defects". I kept them. The only wording
change brings both docs to the brief's phrase "where a fix for a candidate goes". I also wrapped the
INTEGRATION prompts to the file's two-space hanging-indent style (as at `INTEGRATION.md.jinja:57-81`).

The work in this attempt is the three **[impl]** findings the carry-forward names. All three are about the
regression test, so I kept the test and fixed it. Dropping the test would resubmit attempt 1's shape, which
auto-iterate already rejected (see "Scope" below).

| Carry-forward finding | What changed | Evidence |
|---|---|---|
| **C5 causal adequacy**: removing candidate routing and live-branch details left the test green | Each part the success criterion names now has its own required words, per item and per document (`tests/test_render_and_run.py:44-86` patched). For the candidate rule: where a candidate's fix goes, where everything else goes meanwhile, how fixes travel between the lines, and the citation. For the live lines: live now, the three release steps (created / ships / retired), through Act, act-log entry, and recorded with that release step. 05 also needs "not only once at integration", "A6 append-only" and "never a mid-cycle edit". The §Maintenance that 05 cites must still say "act-log entries (A6 append-only)" and "A1 (no Act mid-cycle)". INTEGRATION's prompts must still open with `TODO / none` / `TODO`. | The reviewer's own mutation gives **7 gaps per document**, each named. 33 of 33 single-element mutations turn red (below). |
| **Efficiency**: the test repeated the whole render fixture | The render now happens once, in `RenderAndRun.setUpClass` (patched `:193-218`), which was the reviewer's second option. Both cases read it, and no fixture is pasted. | Module run: patched `Ran 2 tests in 162.493s` vs base `Ran 1 test in 162.491s`. The §2 case adds no render. |
| **Inaccurate docstring** that claimed parity with `rubric.py` | The docstring of `_section` (patched `:94-106`) now says what the reader does and makes no parity claim. It also says why `rubric._section` is not reused: it lowercases and also matches a prefix (`template/src/pdca_harness/rubric.py:57,92,96`), so a `2. Branch-target rules (old)` heading could stand in. It is also driver code that this module does not import. I also changed one-line comment handling: a whole `<!-- … -->` is now cut from its line, so comment text never counts as something an item says. | The hidden-content cases below, including a phrase that appears only inside a one-line comment. |

## Scope: deferred to you, not decided here

The brief says `Test file: none` and lists "a new render test" as out of scope (brief lines 80-82, 89). The test
is outside the planned scope, which is the deferred C3/"Scope" finding in `deferred-findings.json`. I kept it for
three reasons:

1. Attempt 1 shipped without it, and auto-iterate sent that back as an [impl] C4 finding.
2. The carry-forward asks me to fix the test "if the test is retained", not to remove it.
3. Your decision is deferred to handover.

This attempt also reduces the deviation: there is **no new render** and no new fixture, only one more case on
the existing render class.

If you decide to keep the slice docs-only, apply only the doc hunks:
`git apply --include='template/*' patch.diff`. The three test files then stay at base and are mutually
consistent, because each of `tests/copier_support.py` and `tests/test_update_compat.py` changes only to
describe the restructured `tests/test_render_and_run.py`.

## The change, with citations (base `release/0.60`)

- `template/docs/INTEGRATION.md.jinja`: §2 is `:22-26` on base. The patch inserts two prompts after
  `:26` (`- **Master-vs-maintenance rule:** TODO (cite the project's own statement)`), mirroring its shape:
  `- **Release-candidate rule:** TODO / none (…)` (patched `:27-29`) and `- **Live lines:** TODO (…)`
  (patched `:30-33`). The wording is the brief's criterion (a). The prompts add no `pdca.toml` key and no ADR
  link, and leave ADR-0020's [OPEN] supported-release list alone: they are informational.
- `template/PCDA/quality-cycle/05-repository-integration.md`: §"2. Branch-target rules" is `:49-56` on base.
  Two bullets go after `:56`, beside the master-vs-maintenance bullet:
  - **The release-candidate rule** (patched `:57`).
  - **The live lines** (patched `:58`). It says the lines change at release steps, so the map is updated at
    each one, not only once at integration. Per §Maintenance, that update goes through Act: an act-log entry
    (A6 append-only) recorded with that release step, never a mid-cycle edit.

  The bullets stay neutral on *when* a release branch is created ("a release or candidate branch is created").
  So they contradict neither ADR-0020 §4 nor the candidate model in `origin/main:README.md:237-241` ("The
  first candidate cuts `release/X.Y` from `main`; … fixes for a candidate land there …"). That model exists
  only on `main`: `release/0.60`'s README is 226 lines. §Maintenance (`:179-185` base, `:181-187` patched)
  is **not edited**.
- `tests/test_render_and_run.py`:
  - The render fixture of `test_render_then_slice` (`:37-56` base) moves into `setUpClass`. Its assertions
    (`:58-87` base) move unchanged, dedented by one level: `git diff -w --numstat` gives +182/-6 against a
    raw +227/-51.
  - `import_copier()` stays the first statement and comes before `mkdtemp`, per `tests/copier_support.py`.
  - The temp dir is removed by `addClassCleanup` registered right after `mkdtemp`. Class cleanups run even
    when `setUpClass` raises (checked in the gate interpreter, Python 3.14 `unittest/suite.py`), so a render
    that fails part-way leaks nothing. The old `try/finally` did the same.
  - New: the table `NEW_BRANCH_RULES`, the reader `_section`/`_items`, `_fold`, `_branch_rule_gaps`, and
    `test_branch_rules_ask_for_the_candidate_line_and_the_live_lines`.
- `tests/copier_support.py:12-13`: the docstring said `RenderAndRun` reaches copier "at the top of their test
  body". It now says `setUpClass`, which is true after the move.
- `tests/test_update_compat.py:252`: the comment cited `test_render_and_run.py:37` for the `import_copier()`
  line. It is now `:197`. Attempt 2 had silently made this citation stale by adding lines above `:37`.

## Verification (the project's own runner, bounded by `timeout`)

**Where it ran.** This sandbox puts unreadable placeholder entries at the worktree root (`.mcp.json`,
`.claude/{agents,hooks,…}`, char devices owned by `nobody`), so the test's own
`shutil.copytree(REPO, …)` fails there with `Permission denied`. I reproduced this once with the same
`copytree` call; attempt 2 hit it too. So I ran everything in a `git clone --shared` of the worktree under
`$TMPDIR`: a real checkout with the 59 release tags and no placeholders. It was checked out at `832a5cc`,
`patch.diff` was applied, and all five files are `cmp`-identical to the worktree. Python was launched there
with `env -C` so the sandbox's cwd placeholders stay out of the clone.

The interpreter is the instance venv's (`pdca-pdca/.venv/bin/python3`, copier 9.17.0), the one the gates use.
The runner is the target's root-suite entry point, `python -m tests.run_root_suite <selection>`, which is what
render-check runs (`.github/workflows/render-check.yml`). Each run had a `timeout` of 900–2400 s.

Final `patch.diff` sha256 is `508196f4…ace92`. All three legs ran on those exact bytes:

| Leg | Tree | Result |
|---|---|---|
| green | base + full patch | `Ran 1 test in 0.705s` · `OK` · `root suite OK: 1 executed, 0 skipped` · rc 0 |
| red | the doc hunks reverted, as `run-verify.sh` does (`git apply -R --exclude='tests/*' --exclude='template/tests/*'`); the test stays | `Ran 1 test` · `FAILED (failures=2)` · rc 1 |
| green | doc hunks re-applied | `Ran 1 test in 0.668s` · `OK` · rc 0 |

In the red leg, both subtests fail on the assertion itself, not on import:
- `docs/INTEGRATION.md`: `§2 items are ['Per-area branch map', 'Override convention', 'Cross-version
  cherry-pick rules', 'Master-vs-maintenance rule']; want ['Release-candidate rule', 'Live lines'] right
  after 'Master-vs-maintenance rule'`.
- The same for `PCDA/quality-cycle/05-repository-integration.md` (`'The release-candidate rule', 'The live
  lines'`).

**Mutation sweep (C5).** I ran it in memory on the real render of the final patch, calling the test's own
`_branch_rule_gaps`.

- Baseline: no gaps in either document.
- **33 of 33** single mutations turn red, and every word deletion is named in the gap list:
  - 29 deletions of each required word, across line wraps, in any case;
  - the two openers broken (`TODO / none` → `none`, `TODO` → `Draft`);
  - each of the four new items removed.
- **The reviewer's own attempt-2 mutation** kept labels, TODOs, the citation and the Act keywords, and dropped
  candidate/other routing, cross-line travel, live branches and release events. It now gives **7 gaps in each
  document**, one per dropped part.
- **Hidden content never satisfies the test** (rubric, "Hand-written Markdown parsing"). Every one of these
  turns red:
  - the new items inside an HTML comment;
  - the new items inside a fence;
  - the new items inside a `~~~` fence that a ```` ``` ```` line does not close;
  - a decoy `## 2. Branch-target rules (old)` heading carrying the new items;
  - a fenced `## 2. Branch-target rules` heading carrying the new items;
  - "a release ships" present only inside a one-line `<!-- -->`.

**Suites that import or re-import the changed code** (rubric, "Tests CI does not run"):
- `tests.test_copier_availability` plus `test_workflows`, `test_secret_guard_sync` and `test_prior_release_ref`:
  30 OK. The first re-imports `test_render_and_run` with copier unimportable. It checks that every case skips
  with the truthful reason, that no temp dir is left behind, and that no module-level copier binding exists.
  With the new `setUpClass`, the skip is raised before `mkdtemp`.
- `tests.test_render_cli_name`: `root suite OK: 1 executed`.
- `tests.test_update_compat`: `root suite OK: 5 executed, 0 skipped`. It ran in the clone with real tags: it
  renders the prior release and runs `copier update` onto the patched tree, so it is also the update-compat
  evidence for the template change.
- Whole root suite (`python -m tests.run_root_suite -v`, what render-check and T3 run), base vs patched:
  - base: 61 cases, 1 failure;
  - patched: 62 cases, 1 failure, 0 skipped, on the final bytes. That includes `test_update_compat`'s 5
    cases, all `ok`, and `test_render_cli_name`;
  - the only differing verdict is the new case, `… ok`.

  The one failure, on both trees, is `test_render_then_slice`'s last assertion: the rendered instance's own
  3,928-case suite has the same 3 environment-bound failures with 31 skipped. They are:
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: a `PermissionError`;
  - `test_no_pdca_toml_is_clean_error_not_traceback`;
  - `test_real_installed_copy_nests`: the bwrap trust rule.

  Attempt 2 and its reviewer saw the same three. They belong to this sandbox and pass in the gate
  environment (v1/v2 T3). The diff between the two logs also shows `test_render_then_slice … FAIL` only on
  the patched side. That is only formatting: on base the render runs inside the test body, and copier's "No git
  tags found…" line splits the verbose line. Both fail at the same `assertEqual(r.returncode, 0)` (base `:87`,
  patched `:251`).
- I did not run the offline driver suite from `template/` separately. The patch touches nothing under
  `template/src` or `template/tests`, and the slice above runs the rendered copy of the same suite, with
  results identical to base.

**Docs CI parity** (each `docs-check.yml` step, on the patched clone). These checkers scan
`template/PCDA/quality-cycle/*.md` (`lint_docs.py:33`, `render_site.py:73`).
- `lint_docs.py`: `lint_docs: OK`.
- `render_site.py --check`: 76 pages, `link audit OK`. `MERMAID_JS` pointed read-only at the lane's cached
  `.cache/mermaid-11.4.1.min.js`, because the sandbox proxy blocks the CDN.
- `.github/docs-check` unittests: 6 OK.
- `test_docs_permission_mode.py`: 6 OK.
- Base-copy `docs_links.py`: 670 links, 0 broken.
- Base-copy `adr_index.py`: 16 ADRs, 0 problems.

**Commit hooks** (`.pre-commit-config.yaml`):
- The forbid-machine-local-files pattern matches none of the 5 paths.
- `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` reports no leaks for each file. The local
  version is 8.21.2; the hook pins 8.30.1.
- `git diff --check` is clean.
- The target configures no Python formatter. The longest line in `tests/test_render_and_run.py` is 92
  characters, the same as base.

I staged and committed nothing.

**Forward merge to `main`**, the brief's release-first route. All five touched files are identical on
`origin/release/0.60` and `origin/main` (24f0f38, the local remote-tracking ref; the live `git fetch` was blocked
by the sandbox proxy). `git apply --cached --check` against `main`'s tree, in a temp index, is clean.

## Refute-your-own-test (forced)

- **(a) Genuine red?** Yes. With the doc hunks reverted and the test kept: `Ran 1 test`, `FAILED
  (failures=2)`, rc 1. Both subtests fail on the order assertion quoted above. There is no import error,
  because the test imports nothing the patch adds. The 33 mutations show that the content assertions bind,
  not only the labels.
- **(b) Production path?** Yes. The case reads a real `copier.run_copy` render of the working tree. It uses the
  same fixture and answers as `test_render_then_slice`, and it is literally the same render. It reads the two
  files an instance receives: `docs/INTEGRATION.md`, rendered from the `.jinja`, and
  `PCDA/quality-cycle/05-repository-integration.md`, copied through `_subdirectory: template`
  (`copier.yml:13`). No copy, mock or stand-in of either document is involved.
- **(c) Fixture includes the fault?** Yes. The fixture is the full render of the tree under test, so the base
  §2 lists (`INTEGRATION.md.jinja:22-26`, `05:49-56`) are exactly what the red leg renders and fails on.
  Nothing is curated out. The only answers are the two `test_render_then_slice` already used.

## Alternatives ruled out (with costs)

- **Ship no test (attempt 1).** Auto-iterate rejected that shape (carry-forward 1), so I did not resubmit it.
  Your deferred C3 decision can still go there; see "Scope".
- **Fold the §2 check into `test_render_then_slice` as a `subTest`** (the reviewer's first option). Estimated
  size: about +160/-0 in the test file plus the 1-line citation. Compare about +182/-6 (`-w`) plus 3 lines
  across the two support files for the chosen shape. So the fold saves about 25 meaningful lines and
  about 45 whitespace-only lines. I rejected it because it ties the §2 verdict to the slice:
  - The slice fails in this sandbox and failed in attempt 2's reviewer sandbox (bwrap ownership), in both cases
    for environment reasons. Neither of us could then get a clean exit code for the §2 check.
  - Each red or green leg would take about 162 s instead of about 0.7 s.
  - A §2 regression would be reported as `test_render_then_slice (doc=…)`.

  With `setUpClass`, the case is selectable on its own, as the three legs above show.
- **Parse with markdown-it-py**, as `docs/publishing/tools/test_docs_permission_mode.py` does (#1138, for
  the same rubric item). Render-check installs only `copier` (`render-check.yml`, "Install copier"). copier's
  dependency tree does not include markdown-it-py: `pip show markdown-it-py` → `Required-by:` is empty. So
  the root suite would need a workflow change, which is out of scope here.
- **Reuse `rubric._section`.** It lowercases and also takes a prefix (`rubric.py:57,92,96`). It is also in
  `template/src`, which the root suite does not import.
- **Assert whole rendered sentences.** That binds as tightly as possible but turns red on any rewording. Words
  per required part are what the criterion names, and the sweep shows each one binds.

## For Check / sign-off

- C4 exits 77 `PDCA-UNVERIFIABLE` by design. `run-verify.sh` classifies `*.md` / `*.md.jinja` as
  non-behavioural, leaving no production hunk to revert, and the brief's Falsifiability section expects
  this. The red→green above is the test's own run, and anyone can repeat it with the commands quoted.
- There is no external dependency beyond the brief's (none). copier is a required doctor row.
- **Act candidate:** for a docs-only bundle, the reviewer tagged "does a rendered red→green suffice for
  sign-off?" as [impl] (attempt 1). That started an auto-iterate whose only build answer was a test the
  brief had scoped out. As a result, both a scope question (C3) and three test findings reached you. A C4 row
  that is `PDCA-UNVERIFIABLE` by classification, on a brief whose Falsifiability section predicts it, looks
  like a [human] item, not an [impl] one.
