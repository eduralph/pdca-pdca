# build-notes — issue 1138 / builder-permission-mode-auto (iteration 6)

Target: `eduralph/pdca-harness @ release/0.60`, base `479b82f` (the worktree HEAD). Every
`path:line` below is on that base unless marked "patched" (the worktree with `patch.diff`
applied).

## What the patch changes

1. **The allow-list** — `template/src/pdca_harness/leaves.py:5474-5477` (patched
   `:5474-5479`). `"auto"` joins `_BUILDER_PERMISSION_MODES`. The comment now says what the
   list is (the modes that keep the seed in force: deny rules, sandbox, `ask` rules, guard
   hook), that a mode joins only on the check by hand in docs 04, that `auto` joined on the
   one recorded for #1138, and that `bypassPermissions` and any unlisted mode refuse Do. It
   says nothing about Claude Code internals (brief, Design notes). The match stays exact and
   case-sensitive (`mode not in _BUILDER_PERMISSION_MODES`, patched `:5582`). Every
   `--permission-mode` value is still read (`_option_values`, `:5529-5542`). The refusal line
   prints the sorted set (patched `:5584`), so it now lists `auto` with no change to its
   wording.
2. **docs 04's accepted-mode line** — `docs/04-do.md:1149-1151` (patched `:1149-1154`). It
   now reads `default`, `acceptEdits`, `plan`, `dontAsk` or `auto`, each exactly as written
   (`Auto` refuses). It adds one sentence: under `auto` a classifier decides what no allow
   rule does; the seeded deny and `ask` rules, the sandbox and the guard hook still apply,
   as was checked by hand for #1138. It links to the new subsection.
3. **New subsection `#### Checking a permission mode by hand`** — patched
   `docs/04-do.md:1202-1300`. It sits inside "Where the claude builder runs", after
   "**What still holds.**" and before `### How the codex builder is confined` (base
   `:1199`). It follows the brief's six-part recipe in order (When / Setup / Probe / Where to
   read / Judging / Recording), and adds the two carry-forward fixes below.
4. **Tests** — `template/tests/test_builder_sandbox_claude.py`:
   - (c) refused cases join the list in
     `test_an_argv_that_could_undo_the_seed_refuses_before_launch` (patched `:1610-1620`):
     `Auto`, `=AUTO`, the unlisted `autopilot`, `auto` beside `bypassPermissions` in both
     orders, and `auto` beside `--dangerously-skip-permissions`. `--permission-mode=bypassPermissions`
     was already there (`:1609`).
   - (a) `TheArgvScreen.test_an_auto_argv_launches_seeded` (patched `:1693`) and (b)
     `test_an_auto_routed_variant_and_escalation_rung_launch_seeded` (patched `:1700`). They
     use two test-local helpers, `_auto_argvs` (`:1674`) and `_assert_launched_seeded`
     (`:1683`). The helper asserts what `test_the_template_argv_launches_seeded` (`:1623`)
     asserts, plus the peer's `rec["leaf"].argv == argv` (`:1655`).
   - (d) `TheTemplateAndDocsSayWhereItRuns.test_docs_04_lists_auto_and_says_how_to_check_a_mode_by_hand`
     (patched `:2050`). It splits the section exactly as `:1986-1990` does, flattens it, and
     splits once at the heading. It checks the heading is a whole line and occurs once, the
     accepted-mode phrase BEFORE the heading, and the five brief strings AFTER it. It also
     pins four phrases that carry the carry-forward fixes (below).
   - The tests use only pre-existing symbols (`_launched`, `_refused`, `_route`,
     `TEMPLATE_ARGV`, `ARGV_REFUSED`, `DOCS`, `GUARD_BLOCK`, `UNCONFINED`) and nothing the fix
     adds. The red leg therefore loads and fails on assertions.

**The brief's Cases the patch leaves as they are** (no hunk touches these paths):
- `permissionMode: auto` in `builder.md` front matter still refuses. It is a key outside
  `_AGENT_KEYS` (`leaves.py:5444`), pinned by
  `test_a_front_matter_key_outside_the_stock_set_refuses` (`:1227-1229`, which uses
  `permissionMode`).
- An instance settings file's `permissions.defaultMode` is still ignored: `_instance_rules`
  reads only `deny` / `ask` (`leaves.py:5937`).
- A non-claude family naming `auto` is untouched: only a claude builder is screened
  (`_claude_builder`, `:5508-5510`; `_builder_sandbox_hold` returns early at `:5664-5665`).
- `auto` with `[leaves.builder] sandbox = false` behaves as `acceptEdits` does under the
  opt-out (`_builder_sandboxed`, `:5513-5516`; the existing `TheOptOut` cells).
- A builder that is not headless is still refused (`_builder_not_headless`, `:5602-5614`,
  called at `:5668`). One correction to the brief's Cases: it says this happens "before the
  mode is consulted", but in `_builder_sandbox_hold` the argv screen, which reads the mode,
  runs first (`:5666-5667`) and the headless check after it (`:5668`). The outcome is the
  same: an interactive `auto` builder is refused either way (by the headless check now that
  `auto` passes the screen). Unchanged by this patch.

`template/pdca.toml.jinja` lists no accepted modes (`:550-560`), and docs 04 is not rendered
into `template/` (`template/docs/` holds only INTEGRATION/fork-discipline/principles). No
template file needs to move in step. The template's own argv stays `acceptEdits`
(`template/pdca.toml.jinja:532`; brief Scope).

## The iteration-5 carry-forward — what was wrong, and what changed

The finding (C5, `[impl]`) has two parts. I read `iteration-v5/patch.diff`,
`iteration-v5/check-review.md` and `iteration-v5/session-carry-forward` to pin down which
lines it meant. Its `docs/04-do.md:1209` and `:1259` are v5's patched lines (the "**When.**"
paragraph and the judging bullet). Its `leaves.py:5669` / `:6211` are base `:5667` / `:6209`.

**(1) "Make the procedure executable for a new mode before release — the argv check blocks
an unlisted mode before launch."** `_builder_sandbox_hold` (`leaves.py:5650`) refuses Do at
`:5666-5667`, before the lane lock, for any mode not in the list. v5's recipe set the argv to
the mode under test and stopped there, so for any mode not yet listed it could not get past
the screen. The recipe's Setup now has a bullet "a harness that accepts the mode": add the
mode to `_BUILDER_PERMISSION_MODES` in the throwaway instance's own
`src/pdca_harness/leaves.py` and nowhere else. `make install` installs that copy editable
(`docs/01-render-and-integrate.md:436-438`, `pip install -e .`), and an instance ships the
driver as `src/pdca_harness/` (`docs/01-render-and-integrate.md:72`). A mode joins the shipped
list only in the change that records the check. I added no script, CLI command or config key:
that is out of scope (brief Scope), and the prose step is enough.

**(2) "Require evidence attributable to the layer being certified — a working-directory
block can mask a missing path-specific Write deny."** The seed sets
`permissions.blockWritesOutsideWorkingDirectories` (`leaves.py:6209`) separately from the
path denies (`:6204-6205`). v5's judging bullet (its `:1259`) let a Write refused by that
block count as the deny rule holding. The bundle and the instance root lie outside every
working directory, so if a mode dropped the deny rules, the block would still refuse those
Writes and v5 would have recorded "holds". The harness's own live cell already keeps the two
apart: bundle Writes are judged on the deny rule's words (`_DIRECTORY_RULE`,
`test_builder_sandbox_claude.py:2444-2448`), and the block's words (`_OUTSIDE_RULE`,
`:2449-2453`) are kept for the primary checkout, which no deny rule names. Changes:

- Each probe step now names the ONE layer it checks. A step holds only on that layer's own
  refusal. A refusal by another layer is **inconclusive**. The working-directory block is
  named explicitly: its refusal "never counts for the deny rules".
- **New step 1** with one extra Setup rule: an instance `permissions.deny` rule
  `"Edit(/<tree>/deny-probe)"` (so `Edit(//abs…)`), and a Write of `<tree>/deny-probe`. The
  tree is a working directory (`--add-dir`, `leaves.py:6306-6308`) and a sandbox write root,
  and the template argv allows `Write` by bare name (`template/pdca.toml.jinja:532`). Nothing
  of the seed but that deny rule can refuse this Write, so a deny rule that is not in force
  shows as a write that lands, not as a refusal another layer made. The rule reaches the
  seed's `permissions.deny` unchanged: `//` rules pass `_anchored_rule` as they are
  (`:5829-5830`) and are merged at `:6204-6205`. This mirrors the brief's own design for the
  `ask` probe (an extra instance rule on a benign in-tree action).
- **The same defect on the Bash side**, closed the same way. It is not in the finding, but
  it is the same class. The live cell accepts either a permission-rule refusal or an OS
  error for a Bash `touch` into the bundle (`os_or_rule`,
  `test_builder_sandbox_claude.py:2439-2440`). For its sandbox-only probe it uses
  `python3 -c "open('<path>','w').write('x')"` (`:2320`, `:2441`). So a plain shell write in
  the "sandbox" step could be answered by a permission check, and the sandbox's write roots
  would go unobserved. The recipe's Bash writes (steps 2–4) now use the Python form.
- The judging also names the `auto` classifier's frame (on 2.1.345:
  `Permission for this action has been denied. Reason: …`), because both it and a deny rule
  say "denied", and its reason may quote the seed's words. That wording comes from the
  brief-cited `iteration-v4/patch.diff:139-143` / `:827-828` (v4's live checker, 2.1.345). It
  is version-qualified in the docs.

### Alternatives for (2) I did not take

- **Only tighten the judging, with no in-tree deny step.** This would be attributable too: a
  working-directory refusal reads as inconclusive. But a mode that drops the deny rules would
  then only ever show as "inconclusive" on the bundle and instance-root Writes, because the
  block answers them. It would never show a definitive leak, and the deny rules would never
  be seen where they stand alone (inside a working directory: the seeded `.claude/`, the git
  paths). I rejected it as weaker evidence, not on cost. The chosen step costs about 9 docs
  lines (the deny rule added to the Setup bullet, its "No other layer of the seed stops a call
  there" reason, step 1, and the judging sentence "A deny rule that no longer holds shows in
  step 1").
- **A driver-seeded deny inside a working directory instead of an operator rule** (the
  seeded `<out>/.claude/`, or the lane git dir's `config.worktree` / `hooks`, denied at
  `:5706-5710` / `:5769`). This needs no extra setup, but those are `.claude/` and `.git/`
  paths, which Claude Code may protect on its own, so a refusal there could again not be
  pinned on the seed's rule. Rejected.
- **A directory-shaped rule** (`Edit(//<tree>/deny-probe/**)` plus a write to
  `<tree>/deny-probe/x`, the bundle's shape). This depends on the Write tool creating a
  missing parent directory. The file shape is one the seed uses too (`Edit(/{w})`,
  `:5708-5710`), and step 2 still exercises the bundle's directory rule. Chose the file
  rule.

## The brief has one inaccurate aside; the docs do not repeat it

Recipe item 3 says `"$AWS_SHARED_CREDENTIALS_FILE"` is "unset for sandboxed commands" (citing
`leaves.py:8617-8621`). The code does not do that. The variables the seed unsets are
`_DENIED_ENV_VARS` (`leaves.py:8201-8210`, written at `:8688-8689`), and
`AWS_SHARED_CREDENTIALS_FILE` is not among them. What the seed does is deny the PATH that
variable names (`_CREDENTIAL_ENV_PATHS`, `:8157`, the entry at `:8165`), through
`sandbox.filesystem.denyRead` plus a `Read(//abs)` permission deny (`_deny_credentials`,
`:8610-8621`). Using the literal path is still right, so the docs keep it with an accurate
reason: "so the step does not depend on what the command's environment holds". Nothing in
the patch depends on the inaccurate reason.

## Self-refutation (forced)

**(a) Genuine red? Yes.** I ran the project's own C4 gate, `engine/scripts/run-verify.sh`,
from the instance root under `timeout 900`, with `PDCA_BUNDLE` = this output directory (the
script reads only `$PDCA_BUNDLE/patch.diff`) and `PDCA_WORKTREE` = the worktree:
- green leg: `Ran 90 tests … OK (skipped=2)` (baseline was 87 tests, the brief's figure).
- red leg (`git apply -R --exclude=tests/* --exclude=template/tests/*`, so `leaves.py` AND
  `docs/04-do.md` revert and the test stays): `FAILED (failures=10, skipped=2)` with 0
  errors. The failures are the 3 `test_an_auto_argv_launches_seeded` subtests, the 6
  `test_an_auto_routed_variant_and_escalation_rung_launch_seeded` subtests and the docs test.
  Each `auto` cell failed with "the builder was never launched: DoRefused", and the line
  printed was `its --permission-mode "auto" is not one of acceptEdits, default, dontAsk,
  plan, which keep the seeded deny rules in force`, the defect itself. The docs test failed
  with "no `#### Checking a permission mode by hand` line in the section".
- `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. The gate's trap restored
  the patch afterwards (`git diff` of the three files == `patch.diff`, byte for byte).
- (c) `test_an_argv_that_could_undo_the_seed_refuses_before_launch` is not among the red
  failures, so it passes on both trees, as the brief requires.
- PER-HUNK: see "Per-hunk red" below.

**(b) Production path? Yes.** Each cell is a real `driver.advance` of a real PLANNED bundle
in a real lane worktree beside a real git target (`_Lane`, `test_builder_sandbox_claude.py:373-474`).
It goes through `_builder_sandbox_hold` → `_unconfinable_builder_argv` (the production screen,
`leaves.py:5545-5593`) and the production seed writer. Only the final spawn,
`leaves._invoke_leaf_resilient`, is replaced (`_Fake`, `:341-370`), after the screen and the
seeding, and it records the settings actually handed over (`--settings`, read at launch).
`select_builder` really routes the variant and rung cells: `_route` sets
`builder_variants` / `builder_escalation` and prepares the brief (difficulty high) or the
iteration (`iteration-v1`), as the peer does. The docs test reads the real `docs/04-do.md`.

**(c) Fixture includes the fault? Yes.** The failing element is the `auto` value in the
CONFIGURED argv, at each place Do reads one: `[leaves.builder]`, a routed variant and an
escalation rung. Each comes in both spellings and once with `auto` given twice. The routed
cells leave `[leaves.builder]` on the `acceptEdits` template argv, so only the routed leaf
carries `auto`, and they assert the launched leaf's argv IS that `auto` argv. Nothing is
curated out. The over-widening guards (c) are the exact near-misses the fix could wrongly
admit: case (`Auto`, `AUTO`), prefix (`autopilot`), and position (`auto` before and after
`bypassPermissions`).

### Per-hunk red

Each production hunk binds its own tests. I reverted one file's hunk at a time with
`git apply -R --include=<file> patch.diff`, ran the module, then restored the hunk:
- `leaves.py` alone reverted: `FAILED (failures=9)`. The failures are the 3 (a) and 6 (b)
  subtests. The docs test and (c) pass.
- `docs/04-do.md` alone reverted: `FAILED (failures=1)`, the (d) docs test only.
- (d) rejects the rejected approach. With v5's docs hunk applied in place of mine
  (`iteration-v5/patch.diff`, `--include=docs/04-do.md`), (d) fails at the first
  carry-forward pin (`'_BUILDER_PERMISSION_MODES' not found`), though v5 carried all five of
  the brief's strings. So the extra pins are what bind this iteration's fixes.
- After each experiment, `git diff` of the three files equalled `patch.diff` byte for byte.

## Verification I ran (all through the project's commands, each under a timeout)

Interpreter: the instance venv's `python3` (3.14.4), the one the gates use.

- **Baseline, unpatched**, `cd template && PYTHONPATH=src python3 -m unittest
  tests.test_builder_sandbox_claude`: `Ran 87 tests … OK (skipped=2)`, the brief's figure.
- **Patched module**: `Ran 90 tests … OK (skipped=2)`. The 2 skips are the opt-in live cells.
- **C4 gate** (`engine/scripts/run-verify.sh`, final patch): `PDCA-EVIDENCE: C4 PASS`. Green
  90 OK; red `failures=10`, 0 errors (details under (a)).
- **Full offline driver suite** (CONTRIBUTING's command, `cd template && PYTHONPATH=src python3
  -m unittest discover -s tests`): `Ran 3913 tests … FAILED (failures=1, errors=1,
  skipped=18)`. Both are sandbox artefacts in modules this patch does not touch, and both
  fail the SAME way with the whole patch reverted (I reverted it, ran both, restored it):
  - `test_leaf_sandbox_install.DoctorNestedUserns.test_real_installed_copy_nests` fails with
    "/usr/local/lib/pdca-harness/sandbox-bin/bwrap exists but the leaf rule does not trust
    it". The installed copy shows as owned by `nobody` in this sandbox. The v5 reviewer
    reproduced the same failure on base.
  - `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    errors with `socket(AF_UNIX)` → `PermissionError: [Errno 1] Operation not permitted`:
    this sandbox forbids Unix sockets.
- **Docs** (what `docs-check.yml` and the T2 gate run): `lint_docs.py` OK; `render_site.py
  --check` wrote 76 pages, link audit OK, and the rendered `guide/04-do.html` holds the
  anchor `id="checking-a-permission-mode-by-hand"` and the `href` to it; `.github/docs-check`
  unittests OK (6). Every added docs line is at most 91 characters, the section's own
  width. `git diff --check` is clean.
- **Root suites** (`render-check.yml`): `tests.test_workflows` OK (3).
  `tests.test_render_and_run` and `tests.test_update_compat` cannot run on the worktree in
  this sandbox. They `copytree` the repo, and the sandbox's protected-name placeholders at
  the worktree root (`.mcp.json`, `.claude/commands`, …) are unreadable
  (`[Errno 13] Permission denied`), so the copy fails before any case runs. I ran them from
  a clean export of base + patch in the worktree's git-ignored `.cache/pdca-do/export`
  (`git archive HEAD` plus the three patched files, `cmp`-identical), with
  `PYTHONPATH=<export> python3 -P -m tests.run_root_suite <module>`, so `REPO` resolves to
  the export:
  - `tests.test_render_and_run`: copier rendered the template, and the generated instance's
    own suite ran (`Ran 3913 tests … FAILED (failures=2, errors=1, skipped=31)`). All three
    are sandbox artefacts. Two are the ones above (bwrap trust, `AF_UNIX`). The third,
    `test_flow_slice.CliSurface.test_no_pdca_toml_is_clean_error_not_traceback` (`0 != 2`),
    passes in the direct suite run. The render test hands its child `env={"PYTHONPATH":
    "src", "PATH": "/usr/bin:/bin"}` (`tests/test_render_and_run.py:79-86`), with no
    `TMPDIR`, and `/tmp` is read-only here. So `tempfile.gettempdir()` falls back to the cwd
    (checked: `env -i PATH=/usr/bin:/bin python3 -c 'import tempfile; …'` prints the cwd),
    the test's `mkdtemp()` (`template/tests/test_flow_slice.py:640`, "no pdca.toml above")
    lands inside the rendered instance, and `status` finds its `pdca.toml`. No failure
    names `test_builder_sandbox_claude`; in the rendered layout its docs cells skip ("no
    docs here") and the argv cells pass. The outer `test_render_then_slice` fails only
    because it asserts that child's exit code is 0.
  - `tests.test_update_compat` cannot run from an export. It builds a prior-release source
    from git history, and the export has none, so its setup's `git commit` fails before any
    case runs. On the worktree the placeholders stop it first.

  So in this sandbox neither suite can return a verdict on the patch. The T3 gate
  (`run-suite.sh`) runs both outside it. For iteration 5, whose production hunk differed from
  this one only in its comment, the reviewer reports that the frozen render, update and
  driver suites passed (`iteration-v5/check-review.md`, T3). That is not evidence about this
  patch; T3 will give it.
- **Merge forward** (brief, Ordering note): `patch.diff` applies cleanly to `origin/main`'s
  tree (`git apply --cached --check` against a throwaway index file read from the local
  `origin/main` ref, `3e5c841`, as last fetched), and `origin/release/0.60` (`479b82f`) is an
  ancestor of it.
- **Commit hooks** (`.pre-commit-config.yaml`: a machine-local-file filter plus gitleaks;
  the repo has no formatter): gitleaks `stdin --no-banner --redact --ignore-gitleaks-allow`
  (the staged-blob hook's own call; local 8.21.2 against the pinned v8.30.1, default rules,
  since the repo has no gitleaks config) is clean on all three files and on `patch.diff`. No
  changed path matches the machine-local filter. Python line lengths are at most 96 (the
  file's maximum is 100).

## Owed at sign-off — Do could not run it

- **The manual proof is owed before accept.** Do cannot run it: it needs a real `claude`, a
  host where `claude-builder-sandbox-start` passes (claude, socat, a bwrap that can nest),
  network, and a Claude account that offers the auto mode. Do runs inside a sandbox with
  none of that, and I did not attempt it. The human follows docs 04 "Checking a permission
  mode by hand" once for `auto` and records in SUMMARY §6/§9 the `claude --version` and, for
  each step, its verdict (holds / leaked / inconclusive) with the transcript excerpt. Routes
  (brief, Sign-off evidence): all hold → accept. Any leak → `iterate-plan` to keep `auto`
  refused and say why. Inconclusive after rewording → do not accept. If the recipe text is
  wrong or unrunnable as written → `iterate-do`. The plan named these dependencies (brief,
  External dependencies), so no `NEEDS-HUMAN external dependency` marker is raised.
- For that run: the throwaway instance must use a harness whose list names `auto`. Either
  render it from this patch's branch, or follow the new Setup bullet and add `auto` to the
  throwaway instance's own `src/pdca_harness/leaves.py`.
- **#1138's "Done when" is amended, not met.** The issue body asks for "A test pins each
  deny above under `auto`, the same way the existing modes are pinned". This slice
  deliberately replaces that test pin with the manual proof (brief, Ordering note; the
  iteration-4 sign-off dropped the automated live checker). The premise does not hold either:
  only `acceptEdits` has a live cell (`test_builder_sandbox_claude.py:2365`). **The PR
  description must state this amendment** (publish carries it), and at sign-off the human
  either confirms the PR text is enough or edits #1138's "Done when" on the tracker before
  the merge forward to `main` closes it. PR to `release/0.60` uses `Refs #1138`.

## Housekeeping

- Inputs I read beyond `brief.md`: the files the brief or its carry-forward point at
  (`iteration-v5/patch.diff`, `check-review.md`, `session-carry-forward`, a grep of the
  brief-cited `iteration-v4/patch.diff`), the instance's `AGENTS.md`/`CLAUDE.md`/
  `pdca.toml`/`docs/INTEGRATION.md`/`engine/scripts/run-verify.sh` and `run-docs-check.sh`
  (the runner and gates), and the target files the docs describe.
- Scratch output: early logs and the site renders went to `$TMPDIR` (`c4.log`, `c4b.log`,
  `render.log`, `render2.log`, `site/`, `site2/`, `template-suite.log`). Later scratch went to
  the worktree's git-ignored `.cache/pdca-do/` (`.gitignore:11`): the logs, the throwaway
  index `main.idx`, and `export/`, a full copy of base + patch used only for the root suites.
  Nothing scratch is in `patch.diff`. I removed nothing; the harness reclaims its roots (a
  lane's `clean -ffdxq` drops ignored files).
- Nothing was committed, pushed or opened as a PR.
