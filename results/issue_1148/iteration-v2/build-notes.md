# Build notes — issue 1148 / template-integration-release-candidate-rule (iteration 2)

Target: `eduralph/pdca-harness` @ `release/0.60` (worktree HEAD `832a5cc` = `origin/release/0.60`).
Base citations are `release/0.60` lines; "patched" lines are in `$PDCA_WORKTREE` with `patch.diff` applied.

## What this attempt changes, and why

The brief's slice is a docs-only change to two files, plus a test. The test is new in this attempt.

1. `template/docs/INTEGRATION.md.jinja` §2 (base `:22-26`). After the master-vs-maintenance prompt (base `:26`) I added
   two prompts, patched `:27-28`, in that line's `- **Label:** TODO (…)` style:
   - `Release-candidate rule:` `TODO / none (…; cite the project's own statement)`.
   - `Live lines:` `TODO (…; updated through Act, as an act-log entry recorded with that release step)`.

   The wording is the success criterion's (a) text. Neither line contains Jinja syntax.
2. `template/PCDA/quality-cycle/05-repository-integration.md` §"2. Branch-target rules" (base `:49-56`). After the
   master-vs-maintenance bullet (base `:56`) I added two bullets, patched `:57-58`:
   - `The release-candidate rule`, a conditional bullet ("if the project tests release candidates") that ends with
     `(cite the project's own statement of it)`, the same ending as `:56`.
   - `The live lines`, which says the lines change at release steps, so the map is updated at each such step, not
     only once at integration. That update goes "through Act: an act-log entry (A6 append-only) recorded with the
     release step, never a mid-cycle edit."

   §Maintenance (base `:179-185`, patched `:181-187`) is untouched; the patch's only hunk in this file is
   `@@ -54,6 +54,8 @@`. The new text names the same route §Maintenance gives every integration update ("Updates
   land as act-log entries (A6 append-only). A1 (no Act mid-cycle) applies"). The guidance stays neutral on *when* a
   release branch is created: it says "a release or candidate branch is created" and takes no position between
   ADR-0020 §4 and `origin/main:README.md:237-241` (see the brief's Invariant).
3. `tests/test_render_and_run.py`, a new case `RenderedBranchTargetRules` (patched `:96-244`), plus `import re`
   (`:16`) and two docstring lines (`:10-11`). It does a fresh `copier.run_copy` of the working tree with the same
   harness as `test_render_then_slice` (base `:40-56`). Then:
   - In rendered `docs/INTEGRATION.md` §2 it asserts that the items right after `Master-vs-maintenance rule` are
     `Release-candidate rule` and `Live lines`. The first starts with `TODO / none` and cites the project's own
     statement; the second starts with `TODO` and mentions "release step" and "act-log".
   - In rendered `PCDA/quality-cycle/05-repository-integration.md` §2 it asserts that the items right after `The
     master-vs-maintenance rule` are `The release-candidate rule` and `The live lines`. The latter carries "release
     step", "act-log" and "mid-cycle", and §Maintenance still names "act-log", so the two cannot drift apart.

   Each doc is its own `subTest`, so both are reported.

Two small wording changes against the v1 text, both in the 05 live-lines bullet. It says "Per §Maintenance **below**"
(the section is in the same file), and it names "(A6 append-only)", which is criterion (b)'s "(an act-log entry, A6)"
in §Maintenance's own words. Everything else in the docs is the v1 text the reviewer passed on C1, C3, T1 and T2.

## Carry-forward (iteration 1): what was rejected and how this addresses it

v1 shipped the two doc edits and **no test**. C4 exited 77 with `PDCA-UNVERIFIABLE: patch ships no test`
(`iteration-v1/gate-logs/C4-verify.log:10`). The reviewer's C4 row asked the human to "decide whether the
rendered-text red→green suffices", and auto-iterate classed that as an implementation finding.

This attempt replaces the reviewer's hand-made stash/pop render with a **test the patch ships**. It drives the real
render and goes red with the doc hunks reverted, green with them applied. It runs in CI: render-check's first step runs
this module (`.github/workflows/render-check.yml:44`).

**What C4 will still say, and why I did not try to change that.** `engine/scripts/run-verify.sh` sorts changed paths:
`*.md` and `*.md.jinja` are non-behavioural (`:137`), and a patch with no other production path exits 77 before
anything runs (`:145-147`). I ran the real gate on this `patch.diff`:

```
$ cd pdca-pdca && PDCA_BUNDLE=$PDCA_DO_OUTPUT ./engine/scripts/run-verify.sh
PDCA-UNVERIFIABLE: no behavioral production change to revert (test-only or docs-only patch)
EXIT=77
```

So C4 stays 77, now with a different reason. That is the instance's own rule: a C4 that is `PDCA-UNVERIFIABLE` on a
docs-only bundle is a human item, "you judge them by reading" (pdca-pdca `docs/INTEGRATION.md:191-196`). The only ways
to make C4 pass here would be:

- adding a fake "production" change to get past the classifier, which would be fabricated evidence; or
- editing `run-verify.sh`, which belongs to the instance, is read-only to Do, and is an Act-level process change (see
  the Act candidate below).

I did neither. The red→green the human needs is the test's own run, recorded below with the exact commands. Anyone can
repeat it.

## Verification evidence (the project's own runner, with a timeout)

The runner is the target's root-suite entry point, `python -m tests.run_root_suite <selection>`. render-check uses it
(`render-check.yml:44`) and so does CONTRIBUTING.md (`:27`). It ran under the instance venv (copier 9.17.0, the
interpreter the gates use), bounded by `timeout 600`.

**Why I did not run in the worktree itself.** This Do session's sandbox puts unreadable placeholder entries at the
worktree root (`.mcp.json`, `.claude/*`). The harness's `shutil.copytree(REPO, …)` then fails with `Permission
denied` before any assertion. This affects `test_render_then_slice` exactly the same way, because it uses the same
copy (base `tests/test_render_and_run.py:43`). So I ran on `git archive HEAD` of the worktree, extracted into
`$TMPDIR` with `patch.diff` applied, and checked the three files `cmp`-identical to the worktree. The gate environment
has no such placeholders: v1's T3 passed both render cases (`iteration-v1/gate-logs/T3-suite.log:39-42`).

The final run is on a fresh export of `832a5cc` plus the final `patch.diff` (sha256 `b9b72331…94c2`), selecting
`tests.test_render_and_run.RenderedBranchTargetRules`:

| Leg | Tree | Result |
|---|---|---|
| green | base + full patch | `Ran 1 test … OK` · `root suite OK: 1 executed, 0 skipped` · rc 0 |
| red | the reverse of `git apply --exclude='tests/*' --exclude='template/tests/*' patch.diff`, as `run-verify.sh:217-220` does; the test stays | `Ran 1 test` · `FAILED (failures=2)` · rc 1 |
| green | doc hunks re-applied | `Ran 1 test … OK` · rc 0 |

In the red leg both subtests fail on the assertion itself, not on import:

- `docs/INTEGRATION.md`: `[] != ['Release-candidate rule', 'Live lines']`. The §2 items are `['Per-area branch map',
  'Override convention', 'Cross-version cherry-pick rules', 'Master-vs-maintenance rule']`.
- `05-repository-integration.md`: `[] != ['The release-candidate rule', 'The live lines']`.

Mutation checks show the assertions bind more than the labels. Both were re-run against the final test file, and in
each case the other doc's subtest stayed green.

- **M1**: the 05 live-lines bullet keeps its label and order, but "…goes through Act: an act-log entry…" is replaced
  by "The maintainer edits the map in place." Result: `FAIL (doc='PCDA/…/05-…md')` with `'act-log' not found in …`.
- **M2**: the INTEGRATION prompt loses `/ none`, and the live-lines prompt loses "updated through Act, as an act-log
  entry…". Result: `FAIL (doc='docs/INTEGRATION.md')` because `startswith("TODO / none")` is false.

The suites that import the changed module, and the rest of what CI runs:

- `tests.test_copier_availability`: 17 tests OK. It re-imports `test_render_and_run` with copier unimportable
  (`:49`, `:86-99`) and checks three things: every case skips with the truthful reason, no temp dir leaks, and no
  module-level copier probe. The new case calls `import_copier()` before `mkdtemp()` (patched `:200-201`) and binds
  nothing at module level named `copier`, `run_copy`, `run_update` or `HAVE_COPIER`.
- `tests.test_render_cli_name`: OK. It renders every `.jinja` file and scans for bare `pdca <subcommand>`.
- `tests.test_workflows` and `tests.test_secret_guard_sync`: 12 OK.
- Whole module `tests.test_render_and_run`, which is render-check step 1: the new case passes. `test_render_then_slice`
  fails **in this sandbox, identically on the unpatched base**: the same 3 inner cases, out of 3928 run, 31 skipped:
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either` raised
    `PermissionError`.
  - `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback` failed `0 != 2`.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests` hit the bwrap trust rule, the same failure the v1
    reviewer saw locally.

  The failure belongs to the environment, not the patch; the gate environment passed it in v1.
- `tests.test_update_compat`: not run locally. It needs the real `vX.Y.Z` tags, a `git archive` export has none, and
  the worktree copy is blocked by the placeholders. It asserts only on `pdca.toml` (`:176-195`, `:324-336`), and v1's
  T3 passed all five prior-release cases with the identical INTEGRATION lines. T3 reruns it.
- Host-CI docs parity (`engine/scripts/run-host-ci.sh`, the target's `lint_docs.py` plus `render_site.py --check`):
  `lint_docs: OK`, `render_site: wrote 76 page(s)`, `link audit OK`. The first run failed only because the sandbox
  proxy denied `cdn.jsdelivr.net` (the mermaid fetch, `docs/publishing/tools/render_site.py:509-516`). The rerun used
  `MERMAID_JS` pointed, read-only, at the cached copy the v1 gate run left in this lane
  (`$PDCA_WORKTREE/.cache/mermaid-11.4.1.min.js`).
- Rendered output of a fresh `copier copy` of the patched tree. §2 of `docs/INTEGRATION.md` reads: Per-area branch
  map / Override convention / Cross-version cherry-pick rules / Master-vs-maintenance rule / **Release-candidate
  rule** / **Live lines**. §2 of the 05 guidance reads: … / The master-vs-maintenance rule / **The release-candidate
  rule** / **The live lines**.
- Commit hooks (`.pre-commit-config.yaml`):
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` over each changed file: "no leaks found" for all 3.
  - The forbid-machine-local-files pattern matches none of the 3 paths.
  - `git diff --check` is clean.

  The target configures no Python formatter (no `pyproject`/`ruff` config at the root, no lint workflow). The longest
  line in the test file is 92 characters, the same as before the patch. I did not stage or commit anything.

## Refute-your-own-test (forced)

- **(a) Genuine red?** Yes. With the doc hunks reverted and the test kept, `Ran 1 test`, `FAILED (failures=2)`, rc 1.
  Both subtests fail on the order assertion, quoted above; there is no import error, because the test imports nothing
  the patch adds. M1 and M2 show the content assertions bind as well.
- **(b) Production path?** Yes. The test renders the real working tree with the real `copier.run_copy`, the same
  harness and answers as `test_render_then_slice`. It reads the two files an instance receives, `docs/INTEGRATION.md`
  (rendered from the `.jinja`) and `PCDA/quality-cycle/05-repository-integration.md` (copied by `_subdirectory:
  template`, `copier.yml:13`). No copy, mock or stand-in of either doc is involved.
- **(c) Fixture includes the fault?** Yes. The fixture is the full render of the tree under test, so the faulty §2
  (base `INTEGRATION.md.jinja:22-26` and `05:49-56`) is exactly what the red leg renders and fails on. Nothing is
  curated out; the only data answers are the two `test_render_then_slice` uses.

## Alternatives ruled out (with costs)

- **Ship no test, as v1 did.** That is the approach the carry-forward rejected; I did not resubmit it.
- **A new module, e.g. `tests/test_render_integration_doc.py`.** Same assertions, but render-check runs named
  modules, not discovery (`render-check.yml:44,47,51,55`), so CI would never run it, the way
  `test_render_cli_name.py` is skipped today. The copier meta-tests also list their suites by name
  (`test_copier_availability.py:49`: "Named, not discovered"). Parity would cost 2 more touched files: one line in
  `SUITE_MODULES` and a new render-check step. A workflow edit is outside this slice. The in-module class costs 0
  extra files and is CI-run.
- **Asserting inside `test_render_then_slice`.** That saves one render, about 0.7 s, the measured duration of the
  whole new case. But the red→green could not be isolated: selecting it runs the rendered instance's 3928-case suite
  (159 s), and in a sandboxed host it fails on 3 unrelated cases (above). Both legs would be red for the wrong
  reason.
- **A shared `_render(copier, tmp)` helper refactored out of `test_render_then_slice`.** About −16/+20 lines inside
  the existing required CI test, for removing a 15-line duplicate (patched `:204-218`). I kept the existing test
  byte-identical; the same harness is already duplicated across modules on purpose (`test_render_cli_name.py:60-80`,
  "the same harness as test_render_and_run"). A reviewer who prefers the helper can ask for it; it changes no
  behaviour.
- **Reusing `pdca_harness.rubric._section`** (`template/src/pdca_harness/rubric.py:50-102`). The root suites never
  import the driver package, and doing so needs a `sys.path` insert of `template/src`. The function is private, and it
  matches by prefix (`:96`), while the rubric asks for exact matching. The local `_section` (patched `:108-151`, 44
  lines) follows the same structural rules: a fence closes only on the same character at least as long with no info
  string, and headings inside fences or HTML comments are not structure. It goes three steps further:
  - It matches the title exactly.
  - It handles a line that closes one comment and opens another (`:133-141`), which `rubric._section` does not.
  - It returns only lines outside fences and comments (`:149`). So a prompt that survives only inside a fenced example
    or commented out cannot satisfy the item check; that would be a false green.

  I checked it on constructed cases: fenced and commented decoy headings and items, `~~~` inside a backtick fence, a
  closer with an info string, a prefix title, same-line close/reopen, and a §2 whose two new prompts exist only
  inside a comment, where only `Master-vs-maintenance rule` is found.
- **A test in `template/tests/`.** Wrong home: that suite ships **into** instances and may assert only what holds in
  every sanctioned posture (`template/tests/test_remote_control_docs.py:12-16`, #386). An instance fills §2 in, so a
  §2 assertion there would go red in every filled instance. The root `tests/` is not shipped.

## Scope tension the human should know about

The brief lists "a new render test" under out of scope. Its reason is that the issue's item 3 is conditional on an
existing §2 test, and there is none. The carry-forward then rejected the attempt without a per-fix test, so this
attempt adds one. CONTRIBUTING.md:24-25 also asks for "a test, or a stated reason why a test is impractical", and a
test is practical here (precedent: `test_render_cli_name.py`).

The docs change stands alone. If the human prefers the brief's original shape, drop the `tests/test_render_and_run.py`
hunks (`@@ -8,0 +9,3`, `@@ -12,0 +16`, `@@ -91,0 +96,151`); the two doc hunks are unaffected. C4 is 77 either way.

## Notes for the human (none blocks; none is an external dependency)

- **The brief's repro instruction is slightly off.** `git grep -n -i candidate origin/release/0.60 -- <both files>`
  does not return nothing; it returns `05-repository-integration.md:185` ("…a §10 Act candidate…", in §Maintenance).
  That is a different sense of the word. No *release*-candidate text exists on the base, so the defect stands, but
  it is why the test anchors every check to §2 and never searches a whole file.
- **05 is a vendored snapshot.** `05-repository-integration.md:8`: "The authoritative living source is the project
  wiki; re-vendor when it changes." The canonical wiki copy needs the same two bullets, or a later re-vendor will
  drop them. Instance INTEGRATION §4 already lists `template/PCDA/quality-cycle/` edits as human-only.
- **`copier update` on existing instances.** `docs/INTEGRATION.md` is not in `_skip_if_exists` (`copier.yml` has
  none), so updates three-way-merge the two new lines. An instance that filled in its `Master-vs-maintenance rule`
  line will most likely get a conflict marker at §2, because the insertion sits next to an edited line. That is a
  Markdown conflict to resolve by hand; nothing loads it as config. `test_update_compat` checks conflict markers only
  in `pdca.toml`.
- **Forward merge to `main` is clean.** The blob SHAs of all three touched files are identical on `release/0.60` and
  `main`: INTEGRATION `c59b415`, 05 `d045f03`, test `6992814`. The PR to `release/0.60` uses `Refs #1148` (brief).
- **Act candidate (process, not this slice).** The C4 classifier (`run-verify.sh:137`) treats every `*.md` and
  `*.md.jinja` as non-behavioural, even when a shipped root render test reads them. So a template-docs slice that
  does ship a binding render test can never reach C4 PASS, and auto-iterate keeps reading the resulting 77 as an
  implementation defect. An Act review could let C4 treat `template/**` docs that a changed `tests/test_render_*.py`
  reads as revertable. Alternatively, it could teach auto-iterate that a 77 on a bundle listed as human-only in
  INTEGRATION §4 is not build work.
