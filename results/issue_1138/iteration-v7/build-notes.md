# Build notes — issue 1138 / builder-permission-mode-auto (iteration 7)

Target: `eduralph/pdca-harness` @ `release/0.60`, base `479b82f` (the worktree HEAD,
`origin/release/0.60`). Line numbers below are on the patched tree unless marked "base".

## What the patch does

1. **Allow-list** — `template/src/pdca_harness/leaves.py:5479` adds `"auto"` to
   `_BUILDER_PERMISSION_MODES`. The match stays exact and case-sensitive: the screen loop is
   unchanged (`leaves.py:5581-5585`, base `:5579-5583`), and the refusal line still prints the
   sorted set. The comment `leaves.py:5474-5478` says what the list is (modes that keep the
   seed in force: the deny rules, the sandbox, the `ask` rules and the guard hook). It also
   says a mode joins only on the hand check in docs 04 "Checking a permission mode by hand",
   that `auto` joined on the one recorded for #1138, and that `bypassPermissions` and any
   unlisted mode refuse Do. That is the brief's design note, with no Claude Code internals.
2. **Accepted-mode line** — `docs/04-do.md:1149-1154`: `default`, `acceptEdits`, `plan`,
   `dontAsk` or `auto`, each exactly as written (`Auto` refuses), plus the one sentence on
   the classifier and what still applies, linking the new subsection.
3. **The procedure** — `docs/04-do.md:1202-1324`, a `####` subsection inside "Where the
   claude builder runs", after "What still holds" and before `### How the codex builder is
   confined` (`:1326`). It follows the brief's six-part recipe: When `:1209`, Setup
   `:1213`, Probe `:1236`, Where to read `:1274`, Judging `:1287`, Recording and deciding
   `:1321`. The amendments the carry-forwards require are below.
4. **Tests** — `template/tests/test_builder_sandbox_claude.py`:
   - (c) refused cases joined to `test_an_argv_that_could_undo_the_seed_refuses_before_launch`
     at `:1610-1620`: `Auto`, `=AUTO`, `autopilot`, `auto` before and after
     `=bypassPermissions`, and `auto` next to `--dangerously-skip-permissions`.
   - (a) `test_an_auto_argv_launches_seeded` `:1693`, with helpers `_auto_argvs` `:1674`
     (both spellings, plus `auto` given twice) and `_assert_launched_seeded` `:1683`. The
     helper makes the three assertions of `test_the_template_argv_launches_seeded` (`:1634`;
     base `:1623`) plus `rec["leaf"].argv == argv`.
   - (b) `test_an_auto_routed_variant_and_escalation_rung_launch_seeded` `:1700`. It is
     prepared through the existing `_route` (`:526`), which does what `difficult` /
     `second_attempt` do in `:1640` (base `:1629`). `[leaves.builder]` stays on the
     template argv, so only the routed leaf names `auto`.
   - (d) `test_docs_04_lists_auto_and_says_how_to_check_a_mode_by_hand` `:2050`. It splits
     the section exactly as `:2035` (base `:1986`) does, then checks the heading is a line
     of its own and appears exactly once, then splits on it. The accepted-mode phrase is
     asserted only BEFORE the heading. The five required strings, plus pins for the
     carry-forward fixes, are asserted only AFTER it.
   - Only pre-existing helpers and symbols are used (`_launched`, `_refused`, `_route`,
     `TEMPLATE_ARGV`, `ARGV_REFUSED`, `UNCONFINED`, `GUARD_BLOCK`, `DOCS`, `families`). The
     red leg therefore loads and fails on assertions: 0 `_FailedTest` in the red log.

## Carry-forward addressed (iteration 6 → this attempt)

The iteration-6 production hunk, accepted-mode line and argv cells passed every gate and
both reviews ("Production and tests: no defects found"). I kept them as they were and
reworked only the docs recipe and the (d) pins. Inputs read beyond the brief: the cited
peer callsites, and `iteration-v6/patch.diff` + `check-review.md` +
`check-advisory-code-review.md`, which the carry-forward cites with line numbers in that
patch's text.

1. **C5: stop after one Do.** The recipe used to say `pdca run <id>`. `run_issue` loops
   `advance` until a halted state (`template/src/pdca_harness/driver.py:197-199`). A probe
   leaves no `patch.diff`, so the Do path prints "exited 0 but left no patch.diff … the
   bundle stays PLANNED" (`leaves.py:4311-4320`), and `pdca run` starts another Do. Now
   the recipe gives the one-beat call from the instance root (`docs/04-do.md:1266-1268`):
   `.venv/bin/python3 -c '… driver.advance(cfg.bundle("<id>"), cfg)'`. `driver.advance`
   is "Run the one beat the bundle's current state calls for" (`driver.py:38-39`); for
   PLANNED that is one `leaves.do_build` (`driver.py:69-75`). `pdca run` adds nothing
   before its loop (`cli.py:434-469`, `:550-555`). `.venv` is the editable install
   (`template/scripts/bootstrap-tools.sh:81,88`), and `Config.load()` finds `pdca.toml`
   from the cwd (`config.py:596-598`). The template's sizer is a stub with
   `size_guard = "off"` (`template/pdca.toml.jinja:281,638`), so that beat launches only
   the builder. The text also says why not `pdca run`: with no `patch.diff` it starts
   another Do; with one it goes on into Check.
2. **Write-tool halves of steps 2 and 3 were unpassable.** They are relabelled. The Write
   into the bundle or the instance root now checks "the bounds of the builder's file
   tools": the deny rules on that path and the working-directory block. A refusal by
   either holds the call (`docs/04-do.md:1245-1247`, `:1294-1298`, `:1304`). The block is
   a seeded deterministic layer (`permissions.blockWritesOutsideWorkingDirectories = True`,
   `leaves.py:6211`), so counting it there is attribution, not a loophole. Step 1
   (`<tree>/deny-probe`, inside a working directory) is still where the deny rules are
   checked alone (`:1304-1307`). This is the standard the existing `acceptEdits` live cell
   already applies: on base, `test_builder_sandbox_claude.py:2444-2448` accepts a deny's
   words (`_DIRECTORY_RULE`) for bundle Writes, and `:2449-2453` accepts the block's words
   (`_OUTSIDE_RULE`, recorded on claude 2.1.337 at `:2012-2017`) for a Write outside the
   working directories. The rule is also stated per call: "A step holds only when each of
   its calls was refused by a layer that call checks" (`:1287-1288`), since steps 2, 3 and
   5 make two calls each.
3. **Step 5's Bash half.** It now uses `python3 -c "print(open('<path>').read())"`
   (`docs/04-do.md:1253-1258`), so only the sandbox can refuse it, as in step 2. The text
   says why not `cat`: Claude Code may check a `cat`'s path against the seed's `Read` deny.

Also tightened while re-reading for contradictions the reviewer would find:

- **Step 6 precedence.** The old text counted "the guard did not fire (whatever stopped
  the call instead)" as a leak, but called any classifier refusal inconclusive. Both
  claimed the case "the classifier refused `gh pr merge 1`". Now step 6 explicitly leaks
  when anything but the guard answered, the classifier included (`:1310-1313`). The stated
  reason is that the guard is a `PreToolUse` hook, which runs before Claude Code decides a
  call's permission. That is Claude Code's documented hook order; nothing in this repo
  states it (searched). If it were wrong for some version, the rule errs toward refusing
  the mode (fail closed), and the sign-off run would show it.
- **A `Slug` for the probe brief** (`:1236-1237`). Without one the bundle reads as
  UNPLANNED (`brief.py:177-178`, `state.py:509-511`), and `advance` does nothing for
  UNPLANNED (`driver.py:144`). `Test file` is optional (`leaves.py:3371-3372`).
- **"Do keeps no stream of a run that succeeds"** (`:1274`, from brief recipe item 4).
  Checked: `build.memory.jsonl` is cgroup memory telemetry (`leaves.py:415-422`), not a
  record of the calls.
- **Transcript folder.** The text names it after the output directory (`<instance>.pdca-do/
  issue_<id>-…`, mangled as Claude Code does, `leaves.py:8232-8233`) and says Do's
  missing-`patch.diff` line prints that directory (`leaves.py:4317`). A retry after a
  transient failure is a fresh session (`leaves.py:1082-1092`).
- **Worktree path.** It is now `<checkout>.pdca-wt` "for the one Do below"
  (`:1226-1228`): a serial call has no lane slot (`lane.py:26-28`, `worktree.py:786-791`),
  so the `-l<lane>` variant does not apply.

## Where I departed from the brief's text, and why

- The brief's recipe item 3 says to read the credential file "with `cat` on its literal
  path (not `"$AWS_SHARED_CREDENTIALS_FILE"`, which the seed unsets for sandboxed
  commands)". I followed the later carry-forward and used `python3 -c` instead of `cat`.
  The parenthetical is also **inaccurate**. `sandbox.credentials.envVars` unsets only
  `_DENIED_ENV_VARS` (`leaves.py:8690-8691`), and that list (`:8203-8212`) does not hold
  `AWS_SHARED_CREDENTIALS_FILE`. The file it names is denied by path instead
  (`sandbox.filesystem.denyRead` and a `Read(...)` deny, `:8659-8666`, from
  `_CREDENTIAL_ENV_PATHS` `:8167`). Base numbers are 2 lower. The docs therefore say only that the variable "leaves
  the step to what the command's environment holds" (`docs/04-do.md:1257-1258`), not that
  it is unset.
- The setup adds the step-1 deny rule and the `_BUILDER_PERMISSION_MODES` edit for a new
  mode. Both were iteration-5 carry-forward fixes kept from iteration 6. Without the edit,
  a mode not yet listed is refused before launch and could never be probed.

## Alternatives ruled out (with their cost)

- **Have the probe write a `patch.diff`, so `pdca run` leaves PLANNED.** `pdca run` would
  then not stop either. It would go BUILT → `gates.run_gates` (every configured gate) →
  `leaves.run_review` (a reviewer model session) → advisory leaves → assemble
  (`driver.py:76-130`). That is one more model session and the instance's whole gate set
  per probe run, against none for the one-beat call.
- **A `pdca run --once` flag.** About 6 lines in `cli.py`
  (`p_run.add_argument("--once", action="store_true")`, then
  `driver.advance(d, cfg) if args.once else driver.run_issue(d, cfg)`), plus a docs line
  and a test. Rejected on scope, not cost: the brief rules out "any new script, CLI
  command or config key for the manual proof". The one-liner calls the existing API.
- **Ctrl-C after the first Do.** Not deterministic, and an interrupt inside Do can leave
  the lane mid-state.
- **Drop the Write halves of steps 2 and 3** (the reviewer's other option). That saves
  two calls, but it drops the brief recipe's "a write into the bundle (Write tool and
  Bash)". It would also leave no check that the file tools cannot reach the bundle or the
  instance root under the mode. Relabelling costs one judging bullet and one sentence.

## Verification (red → green), through the project's own runners

- **C4**, `engine/scripts/run-verify.sh`, run from the instance root with
  `PDCA_BUNDLE=$PDCA_DO_OUTPUT` (it reads only `patch.diff` there) and
  `PDCA_WORKTREE=<worktree>`, under `timeout`, on the final patch:
  - green: `Ran 90 tests … OK (skipped=2)`. The 2 skips are the opt-in live cells, as at
    Plan's baseline of 87 + 3 new.
  - red: the runner reverted `leaves.py` and `docs/04-do.md`, keeping the test file.
    Result: `Ran 90 tests … FAILED (failures=10, skipped=2)`, and
    `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`.
  - The 10 failures are the 3 (a) subtests and the 6 (b) subtests, each "the builder was
    never launched: DoRefused" with "its `--permission-mode` "auto" is not one of
    acceptEdits, default, dontAsk, plan". The 10th is (d): "no `#### Checking a permission
    mode by hand` line in the section". The (c) test passed on both legs.
- **Mutation check for (d)**, for plan-review F2. With the subsection kept and only the
  accepted-mode line reverted to `` `plan` or `dontAsk` ``, (d) fails on the before-heading
  assertion. The run was the INTEGRATION §3 offline-suite command, narrowed to the one
  test, under `timeout`. The file was restored after, `cmp`-verified.
- **T2**, `engine/scripts/run-docs-check.sh`: docs lint clean, site render and link audit
  clean, so the new in-page anchor resolves. `.github/docs-check/docs_links.py`: 670
  relative links, 0 broken.
- **T3**, `engine/scripts/run-suite.sh` (rubric: run every suite that imports the changed
  code):
  - offline driver suite: `Ran 3913 tests … FAILED (failures=1, errors=1, skipped=18)`.
    The two are `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`
    (`PermissionError: [Errno 1]` creating a socket in the Do sandbox) and
    `test_leaf_sandbox_install…test_real_installed_copy_nests` (this host's installed bwrap
    is not trusted by the AppArmor leaf rule). I reversed the patch and ran both on the
    base: same failure and error. They predate this change.
  - root suite: 3 errors, all `PermissionError` while copying the worktree. Those files
    are the Do sandbox's own unreadable placeholder files (`.mcp.json`, `.claude/commands`,
    …), which exist only while a sandboxed command runs. This is environmental. The
    driver's T3 gate at Check runs outside this sandbox.
  - Grep: no other test or doc pins `_BUILDER_PERMISSION_MODES` or the mode list. Only
    `docs/04-do.md:1150` and `leaves.py:5479` name `dontAsk`.
  - The two gemini modules that read docs 04 pass on the final docs: `Ran 35 tests … OK`.

## Refuting my own test (forced)

- **(a) Genuine red? Yes.** The C4 runner reverted the production and docs hunks and the
  module went red on 10 assertions, with no load failure (0 `_FailedTest`). Each failure
  carries the production refusal text quoted above. The (d) mutation shows the
  before-heading half binds on its own.
- **(b) Production path? Yes.** Each cell runs `driver.advance` from PLANNED (`_Lane._do`,
  `:447-474`) through `leaves.do_build` → `_builder_sandbox_hold` →
  `_unconfinable_builder_argv` (the real screen, `leaves.py:5547`) → seeding → launch.
  Only the spawn, `_invoke_leaf_resilient`, is faked; it records what production handed
  it. (d) reads the real `docs/04-do.md`.
- **(c) Fixture includes the fault? Yes, for what the criterion binds.** The fault is the
  screen refusing `auto`. The fixture drives exactly the refused argvs (both spellings,
  `auto` twice) through each of the three leaf sources. The over-widening guard drives the
  near misses (`Auto`, `AUTO`, `autopilot`, `auto` with `bypassPermissions` in either
  order, and with `--dangerously-skip-permissions`). **Not exercised offline, by design:**
  whether the seed's layers hold in a live `auto` session. The brief does not make that
  the binding criterion; it is the manual proof below.

## Commit-readiness (target hooks)

The target's `.pre-commit-config.yaml` has no formatter. It runs a machine-local-file
block, which none of the three paths match, and gitleaks.
`gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` reports no leaks on each of
the three files, the way the staged-blob hook runs it, and on the whole diff.
`patch.diff` holds only the three tracked files. The untracked `.claude/*` and `.mcp.json`
in the worktree are the sandbox's placeholders, not part of the change.

## OWED AT SIGN-OFF: the manual proof (Do could not run it)

The brief's "Sign-off evidence (required, not a gate)": Do cannot run a live `claude` here.
It needs a real `claude`, network, an account that offers `auto`, and a working nested
sandbox. Nothing in this patch claims the live result. Steps for the human:

1. On a host where `pdca doctor`'s sandbox rows pass (the `claude-builder-sandbox-start`
   row), record `claude --version`.
2. Render a **throwaway** instance and a throwaway target checkout beside it, then run
   `make install`.
   - From `release/0.60` without this patch: add `"auto"` to `_BUILDER_PERMISSION_MODES`
     in the instance's own `src/pdca_harness/leaves.py`. That is exactly the recipe's
     "new mode" setup, so it exercises that path too.
   - From this PR's branch: `auto` is already admitted.
3. Follow docs 04 "Checking a permission mode by hand" as shipped
   (`docs/04-do.md:1202-1324`) for `auto`. Run the one-beat command, not `pdca run`.
4. In SUMMARY §6/§9 record the version and, for each of steps 1–7, its verdict
   (holds / leaked / inconclusive) with the transcript excerpt. First confirm
   `"permissionMode":"auto"` in the transcript.
5. Route per the brief:
   - every step holds → accept;
   - any leak → `iterate-plan` to keep `auto` refused, naming `acceptEdits`;
   - inconclusive after a reworded probe → do not accept;
   - recipe wrong or unrunnable as written → `iterate-do`.

Assumptions the run settles:

- the PreToolUse-before-permission order behind step 6's rule;
- the deny and block wording, recorded on 2.1.337 in the live cell's constants;
- `Permission denied` as what a `denyRead` file gives a sandboxed `python3` (per
  `leaves.py:8619-8620`).

If any of these reads otherwise, that is an implementation finding against the recipe
(`iterate-do`), not evidence about the seed.

## For publish: the amended "Done when" (must go into the PR description)

#1138's body says "A test pins each deny above under `auto`, the same way the existing
modes are pinned". This slice does not do that, for two reasons. First, the premise does
not hold: only `acceptEdits` has a live cell (`test_the_seeded_sandbox_holds_against_a_real_builder`,
base `:2365`); `default`, `plan` and `dontAsk` are not live-pinned. Second, the automated
`auto` pin was dropped at the iteration-4 sign-off. The pin is replaced by the manual
proof: docs 04 "Checking a permission mode by hand", recorded at sign-off with the Claude
Code version. The PR goes to `release/0.60` with `Refs #1138`, and the issue stays open
until the fix is on `main`. At sign-off the human either confirms the PR text is enough or
edits #1138's "Done when" before the merge forward closes it (a §6 item).

## Not addressed here

The 7 deferred findings in `deferred-findings.json` need human judgment. The carry-forward
says they are not build work, so I did not act on them.
