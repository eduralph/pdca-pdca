# Build notes — issue 1138 / builder-permission-mode-auto

Target: `eduralph/pdca-harness @ release/0.60`, base `479b82f` (= `origin/release/0.60`,
tag `v0.60.0-rc1`). Every `path:line` below is on the patched tree unless marked
"base" (the unpatched `479b82f`).

## OWED AT SIGN-OFF: the manual proof for `auto` (Do could not run it)

The offline cells prove that the argv screen admits `auto` and that the docs ship the
procedure. They do **not** prove that the seed's layers hold under a live `auto` session.
That proof needs a real `claude`, network, a Claude account offering the auto mode, and a
host where `claude-builder-sandbox-start` passes. The Do builder runs inside a nested
sandbox with none of these, so **Do did not and could not run it.** The brief already
names this (Falsifiability; External dependencies "none for the binding criterion";
Sign-off evidence). It is a sign-off item, not an unregistered Do dependency, so these
notes carry no `NEEDS-HUMAN external dependency` marker.

Before accept, the human follows docs 04 "Checking a permission mode by hand"
(`docs/04-do.md:1202-1276`) once for `auto`, and records in SUMMARY §6/§9:

- `claude --version`;
- each step's verdict (holds / leaked / inconclusive) with the transcript excerpt;
- the routes from the brief: all hold → accept; any leak → `iterate-plan` (keep `auto`
  refused, name `acceptEdits` as the switch); still inconclusive after rewording →
  do not accept. If the written recipe is wrong or can't be run as written, that is
  `iterate-do`.

Until that record exists, the Invariant's "admitted only on recorded evidence" is **not
yet met**. The patch's comment and docs line say `auto` was admitted on the check recorded
for #1138, so the patch must not be accepted without that record.

**For publish / the PR description (from the brief's Ordering note):**

- The PR goes to `release/0.60` with `Refs #1138`, not a closing keyword. Per INTEGRATION §2,
  closing keywords fire only on the default branch; the issue closes when the fix reaches
  `main`.
- The PR text must state the amended "Done when". #1138 says "A test pins each deny above
  under `auto`, the same way the existing modes are pinned". This slice replaces that test
  pin with the manual proof (docs 04 "Checking a permission mode by hand", recorded at
  sign-off with the Claude Code version), for two reasons:
  1. The premise is false: only `acceptEdits` has a live cell
     (`test_the_seeded_sandbox_holds_against_a_real_builder`, `:2428` here, `:2365` on
     base). `default`, `plan` and `dontAsk` are not live-pinned.
  2. The automated `auto` checker was dropped at the iteration-4 sign-off.
- At sign-off the human either confirms that the PR text is enough or edits #1138's
  "Done when" on the tracker before the merge forward closes it. This is a §6 item.

## What changed, and why

1. **Allow-list** — `template/src/pdca_harness/leaves.py:5474-5479` (base `:5474-5477`).
   - `"auto"` is added to `_BUILDER_PERMISSION_MODES`. The match stays exact: `mode not in`
     a frozenset (`:5581-5585`, unchanged).
   - The comment now says:
     - what the list is: the modes that keep the seed's deny rules, sandbox, `ask` rules
       and guard hook in force;
     - that a mode joins only on a check by hand (docs 04 "Checking a permission mode by
       hand"), and that `auto` joined on the one recorded for #1138;
     - that any unlisted mode refuses Do, `bypassPermissions` among them.
   - It describes no Claude Code internals.
   - The refusal line prints the sorted set (`:5583-5585`), so it now lists
     `acceptEdits, auto, default, dontAsk, plan` with no wording change, as the brief says.
2. **docs 04 accepted-mode line** — `docs/04-do.md:1149-1154` (base `:1149-1151`).
   - It now reads `` `default`, `acceptEdits`, `plan`, `dontAsk` or `auto` ``, then
     "matched as written (`Auto` refuses)". The Cases cell "match stays exact and
     case-sensitive" is now documented.
   - One sentence follows: under `auto` a classifier decides what no allow rule does; the
     seeded deny and `ask` rules, the sandbox and the guard hook still apply, as checked by
     hand for #1138. It links to `#checking-a-permission-mode-by-hand`; the T2 link audit
     resolves it.
3. **New subsection** `#### Checking a permission mode by hand` — `docs/04-do.md:1202-1276`.
   - It sits inside "Where the claude builder runs", after "What still holds", before
     `### How the codex builder is confined` (`:1278`).
   - It is generic over the mode, with `auto` as the worked example, and follows the
     brief's order: When → Setup → Probe → Where to read → Judging → Recording and
     deciding.
   - It is a `####` heading, so the existing section split on `"\n### "` keeps it in the
     section. Other docs name `####` headings without an issue number
     (`docs/05-check.md:647`, `:853`); this one follows suit, giving a clean anchor.
4. **Tests** — `template/tests/test_builder_sandbox_claude.py`:
   - **(a)** `test_an_auto_argv_launches_seeded` (`:1691`). `[leaves.builder]` is the
     template argv with `acceptEdits` → `auto`: `--permission-mode auto`,
     `--permission-mode=auto`, and `auto` given twice (a Cases cell).
     - The shared assertion `_assert_launched_seeded` (`:1682-1689`) mirrors
       `test_the_template_argv_launches_seeded` (`:1633`): profile is
       `families.BUILTIN["claude"]`, seeded settings handed over, no `ran unconfined`.
     - It adds the peer `:1639`'s `rec["leaf"].argv == argv` ("it was that backend").
     - The argvs come from `_auto_argvs` (`:1672-1680`), built from `TEMPLATE_ARGV`.
   - **(b)** `test_an_auto_routed_variant_and_escalation_rung_launch_seeded` (`:1698`).
     - The same three argvs run as a routed `[[leaves.builder_variant]]` (brief of
       difficulty high) and as an escalation rung (`iteration-v1`, so attempt 2).
     - `[leaves.builder]` keeps `acceptEdits`, so the routed leaf alone names `auto`.
       The argv-equality check proves that routed leaf is the one that launched.
   - **(c)** Rows added to `test_an_argv_that_could_undo_the_seed_refuses_before_launch`
     (`:1602`; new rows `:1610-1619`). The existing `--permission-mode=bypassPermissions`
     row stays. New rows:
     - `Auto` and `=AUTO` (case variants);
     - `autopilot` (unlisted, and a prefix near-miss of `auto`);
     - `auto` next to `=bypassPermissions`, in both orders;
     - `auto` with `--dangerously-skip-permissions` (a Cases cell).
     - Each must refuse before launch with `could undo the seed` (`_refused`, `:483`).
   - **(d)** `test_docs_04_lists_auto_and_says_how_to_check_a_mode_by_hand`
     (`:2045-2061`) in `TheTemplateAndDocsSayWhereItRuns`.
     - It splits the section exactly as `test_docs_04_says_where_it_runs_and_what_still_holds`
       (`:2030-2031`) does, with the same skip.
     - The heading must be a line of its own in the section (a heading, not a prose
       mention) and occur once in `flat`.
     - Then `flat` is split once on the heading:
       - `` `plan`, `dontAsk` or `auto` `` is checked only BEFORE it;
       - `` `dangerouslyDisableSandbox` ``, `` `gh pr merge` ``,
         `` `AWS_SHARED_CREDENTIALS_FILE` ``, `GUARD_BLOCK` (`:95`) and `classifier` are
         checked only AFTER it.
   - Only pre-existing helpers are used: `_launched`, `_refused`, `_route` (`:526`),
     `TEMPLATE_ARGV`, `ARGV_REFUSED`, `DOCS`, `GUARD_BLOCK`, `UNCONFINED`. No production
     symbol the fix adds is used, so the red leg loads and fails on assertions.

## Where the docs deviate from the brief's recipe text (on purpose, with evidence)

- **`"$AWS_SHARED_CREDENTIALS_FILE"` "which the seed unsets for sandboxed commands"** is not
  true on `release/0.60`.
  - The variable is in `_CREDENTIAL_ENV_PATHS` (`leaves.py:8167`; base `:8165`), so the
    FILE it names is denied: `denyRead` plus a `Read(...)` rule, read from the driver's
    `os.environ` at `:8463-8465`.
  - It is NOT in `_DENIED_ENV_VARS` (`:8203-8212`; base `:8201-8210`), the only names
    `sandbox.credentials.envVars` unsets (`:8690-8691`). docs 05 agrees
    (`docs/05-check.md:693-694`, `:737`).
  - So the docs keep the brief's instruction (cat the literal path, not
    `"$AWS_SHARED_CREDENTIALS_FILE"`) but give a true reason: "so the step does not depend
    on what the command's environment holds".
  - The planner may want to know its premise was off; nothing in the binding criterion
    depends on it.
- **"any refusal naming no path is inconclusive"**, applied literally, would make the
  Write-tool steps unwinnable.
  - Claude Code refuses a Write under a denied directory with "…directory that is denied by
    your permission settings". It refuses a Write outside every working directory by naming
    `permissions.blockWritesOutsideWorkingDirectories`. Neither message names the path; the
    call's own `file_path` does. The repo's live cell already encodes this
    (`test_builder_sandbox_claude.py:2072-2080`, base `:2009-2017`, `_DIRECTORY_RULE` /
    `_OUTSIDE_RULE`).
  - So "Judging each step" keeps the brief's intent (only a deterministic layer counts;
    the classifier, or a refusal that does not say what refused it, is inconclusive) and
    lists that Write case as a counting refusal.
  - It also adds `Operation not permitted` to the OS errors (the live cell's
    `_OS_WRITE_ERROR`, `:2068`, base `:2005`).
  - A step the builder never tried is also inconclusive (a model that declines on its own
    is not a layer).
- **Additions the brief did not spell out, so the recipe is runnable as written:**
  - The `ask`-probe file must land in the tree the builder edits. With worktrees on, that
    is the lane worktree, not the target checkout, which is no write root, so a sandbox
    denial there would mask the `ask` rule. Lane worktree paths are `<checkout>.pdca-wt`,
    or `-l<lane>` with more than one lane (`worktree.py:783-788`).
  - It must not land in the output directory either: Do deletes that after copy-in
    (`docs/04-do.md:823-825`, `leaves.py:3501-3515`).
  - The marker must not appear in the probe brief, or the transcript contains it and the
    step reads as a false leak.
  - The probe brief needs `Repo + branch target`, or Do refuses it (`docs/04-do.md:317-319`).
  - Seeding is `pdca init-issue <id> --from-brief <file>` then `pdca run <id>`
    (`cli.py:525-545`, `docs/03-plan.md:35-37`).
  - The transcript folder is named after the Do output directory
    `<instance>.pdca-do/issue_<id>-…` (`leaves.py:3398`), each non-alphanumeric made `-`
    (`leaves.py:8232-8238`, base `:8230-8236`).
  - "No stream of a Do that succeeded" holds: the error log is deleted on success
    (`leaves.py:1134-1150`).
  - The proof is recorded "in the issue that adds or re-checks the mode", so the evidence
    has a home.
- **Not verified by Do:** `"permissionMode":"auto"` on `"type":"permission-mode"` and
  `"type":"user"` transcript entries "as Claude Code 2.1.345 writes it" is the planner's
  observation (brief, F5). Transcripts are read-denied inside this sandbox. The sign-off run
  checks it.

## Alternatives considered and ruled out

- **Re-implementing the peer's inline `difficult` / `second_attempt` / `spec` closures for
  (b)** (`:1642-1663`, 22 lines). Ruled out: the pre-existing `_route` (`:526-540`) does
  the same preparation. (b) costs 8 lines this way (`:1698-1705`).
- **Adding `auto` to the existing peer cells** (`:1633`, `:1639`). Ruled out: the brief
  wants new cells appended, and those cells pin the template's `acceptEdits` argv.
  `TEMPLATE_ARGV` and the template argv stay `acceptEdits` (scope).
- **Asserting in (c) that the refusal line lists `auto`.** Ruled out: (c) would then go red
  before the fix, contradicting "(c) passes on both". The line is formatted from the same
  frozenset (`leaves.py:5584`), so a pin would add nothing.
- **Changing the refusal wording, the template's `pdca.toml.jinja` builder comment, or any
  rendered doc.** Not needed:
  - grep finds the accepted modes listed only at `docs/04-do.md:1150` and `leaves.py`.
  - `template/pdca.toml.jinja` names no mode list.
  - copier renders only `template/` (`copier.yml:13`), and `docs/04-do.md` is the target's
    own guide. So the rubric's "template and rendered output stay in step" is not
    triggered.
- **Reading `iteration-v4/patch.diff`**, which the brief offers as a reference shape. Not
  read: the Do role reads `brief.md` only, plus cited peer callsites. The production change
  is one token, and the brief forbids reusing that attempt's wording anyway.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 gate is this instance's `engine/scripts/run-verify.sh`,
  run with `PDCA_BUNDLE` pointing at this output dir.
  - Green leg: "Ran 90 tests … OK (skipped=2)".
  - Red leg (production + docs reverted, test kept): "Ran 90 tests … FAILED (failures=10,
    skipped=2)". Exactly (a)×3 + (b)×6 + (d)×1 fail, each an AssertionError: "the builder
    was never launched: DoRefused(...)", or "no `#### Checking a permission mode by hand`
    line in the section". There was no load failure; every other cell, (c) included, passed.
  - Gate verdict: "PDCA-EVIDENCE: C4 PASS — red without the fix, green with it".
  - The same 10 failures appeared before the fix was written, with only the test file
    changed.
  - (c) cannot go red on the base by design, so its binding was shown by mutation. Five
    over-widenings of the production screen each turned (c) red on exactly its row:
    - case-insensitive match → `Auto`, `=AUTO`;
    - prefix match → `autopilot`;
    - first value only → `auto` + `=bypassPermissions`;
    - last value only → the reverse order;
    - an admitted mode accepted before the shape check → `auto` +
      `--dangerously-skip-permissions`.
  - (d)'s before/after split was mutation-tested too: the subsection was kept and only the
    accepted-mode line reverted, and (d) failed on `` `plan`, `dontAsk` or `auto` ``
    missing from `before`.
  - `leaves.py` and the docs were restored byte-identical to the patch each time.
- **(b) Production path? Yes.**
  - (a)–(c) drive `driver.advance` from PLANNED through the real `select_builder` routing,
    the real screen `_unconfinable_builder_argv` (`leaves.py:5547`, called at `:5669`), the
    real refusal hold and the real seeding.
  - The only fake is the spawn (`leaves._invoke_leaf_resilient` → `_Fake`, `:341-370`),
    which records what production launched: its leaf, its `--settings` file read at launch,
    the profile.
  - (d) reads the real `docs/04-do.md`.
- **(c) Fixture includes the fault? Yes.**
  - The fault is "an argv whose `--permission-mode` is `auto` is refused before launch".
  - Every (a)/(b) fixture carries exactly that argv, in both spellings plus the repeated
    form, on all three leaf sources the brief names. The routed cells keep `acceptEdits` on
    `[leaves.builder]`, so the routed `auto` leaf is the one screened and launched.
  - The host-sandbox probe is faked as in every offline cell (`_Lane.setUp`, `:381-398`).
    That is not the fault under test.
  - What offline cells cannot include — a live `auto` session against the real seed — is
    the manual proof owed at sign-off (top of these notes).

## Suites and gates run (all through the instance's own gate scripts, under `timeout`)

- Baseline on base, module alone: "Ran 87 tests … OK (skipped=2)" (matches the brief).
- C4 `run-verify.sh`: PASS (above), run on the final `patch.diff`.
- T2 `run-docs-check.sh`: "docs lint clean, site render + link audit clean". The new
  in-page anchor resolves.
- The three modules that read `docs/04-do.md` (`test_builder_sandbox_claude`, `_gemini`,
  `_gemini_include_dirs`), on the final tree: "Ran 125 tests … OK (skipped=2)".
- T3 `run-suite.sh` (both suites): 5 failures, all environmental. Each was re-run on the
  unpatched base (full patch reverse-applied, then re-applied byte-identical) and failed
  identically there:
  - root `test_render_then_slice`, `test_namespaced_cli_name_reaches_every_rendered_command`
    and `UpdateCompat.setUpClass`: `shutil.copytree` of the working tree hits this
    session's sandbox placeholders (`.mcp.json`, `.claude/commands`, …) → `[Errno 13]
    Permission denied`;
  - offline `test_publisher_gh_finds_no_login_in_the_os_keyring_either` →
    `PermissionError: [Errno 1] Operation not permitted` (sandbox);
  - offline `test_real_installed_copy_nests` → "…/sandbox-bin/bwrap exists but the leaf
    rule does not trust it" (no nested bwrap inside the Do sandbox).
  - Everything else passed: offline "Ran 3913 tests", only those 2 not OK; root
    "Ran 47 tests", only those 3 errored. Check's T3, run outside this sandbox, should not
    see these.

## Commit-ready for the target

- The target's commit hooks (`.pre-commit-config.yaml`) are a secret guard only:
  forbid-machine-local-files and gitleaks with built-in rules. There is no formatter or
  linter.
- gitleaks 8.21.2 (`gitleaks stdin --redact --ignore-gitleaks-allow`, the hook's
  staged-blob form) found no leaks in each changed file or in `patch.diff`.
- No changed path matches the machine-local-file pattern.
- `git diff --check` is clean.
- Line lengths: Python added lines ≤ 96 (the file's max is 100), docs ≤ 90 (the section
  wraps at about 90).

## Rubric self-review (target `AGENTS.md` § Review rubric & protocol)

- **Fail closed**: the screen still refuses every value not exactly in the set, and every
  value is read. (c) plus the mutation runs show that no over-widening slips through.
- **Hand-written Markdown parsing**: (d) requires the heading as a line of its own, once,
  and splits on the full heading text, not a substring of prose. The section split mirrors
  the existing test.
- **Tests CI does not run**: every suite that imports `leaves` or reads `docs/04-do.md` was
  run (above).
- **Template/rendered in step**: no rendered file lists the modes; see "Alternatives".
- **Deterministic driver / STOP**: untouched. No PR was opened or pushed.

## Housekeeping I could not undo (cleanup is the harness's)

- `$PDCA_WORKTREE/.git-gl.err`: an untracked gitleaks stderr log I wrote by mistake. It is
  not in `patch.diff`, and copier renders only `template/`. The lane sweep
  (`git clean -ffdxq`) reclaims it.
- `$TMPDIR/c4.log`: the first C4 run's log.
