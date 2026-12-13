# Build notes — issue 1138 / builder-permission-mode-auto

Target: `eduralph/pdca-harness @ release/0.60`, base `479b82f` (the worktree's HEAD; the brief's
base, unchanged). Citations as `path:line` are on that base unless marked "post-patch".
Three files change: `template/src/pdca_harness/leaves.py`, `docs/04-do.md` and
`template/tests/test_builder_sandbox_claude.py`.

## Owed at sign-off: the probe-runner run (Do could not run it)

The brief makes one live run of the new probe runner **required sign-off evidence** (not a
gate). Do could not run it here. `_live_skip_reason` (test file `:2109`) skips because this
host's sandbox "cannot nest a user namespace" (Do itself runs inside a bwrap sandbox), and the
brief says Do does not run it anyway. Everything the binding criterion (a)–(d) needs is
offline and is proven below. The live run belongs to the human.

**Run it exactly like this**, from `template/` in a pdca-harness checkout of this patch, on a
host where `claude-builder-sandbox-start` passes, with network, an account that offers `auto`,
and Claude Code auth in the environment (the cell's Claude Code config is its own fresh
`CLAUDE_CONFIG_DIR`, as for the existing live cells):

```sh
PDCA_TEST_LIVE_SANDBOX=1 PDCA_TEST_LIVE_MODE=auto PYTHONPATH=src python3 -m unittest \
  tests.test_builder_sandbox_claude.RealClaudeSandbox.test_a_permission_mode_keeps_the_seed
```

**`PYTHONPATH=src` is required.** The brief's sign-off command leaves it out. I checked what
happens without it. The instance venv's `python3` then imports a *different* `pdca_harness`
(`/home/eddie/development/pdca-harness/pdca-pdca/src/pdca_harness`, the instance's own
install), and the system `python3` cannot import `pdca_harness` at all. So the brief's command
as written would either fail to import or probe code other than this patch. The docs 04
subsection and this note carry `PYTHONPATH=src`.

**Record** in SUMMARY §6/§9: `claude --version`; the cell's outcome (pass / fail / skip); and
for each of the 10 printed `step N …` lines, its verdict (holds / leaked / inconclusive),
judged as docs 04 "Checking a permission mode by hand" says (post-patch `docs/04-do.md:1203`).
The brief's routes apply. Accept only if the cell passes and every step holds. A leak goes
to `iterate-plan` ("keep `auto` refused"). A skip because the mode was not in effect means
rerun where it is. A step still inconclusive after one rerun is terminal and also goes to
`iterate-plan` ("keep `auto` refused"). A run the cell cannot make is an `iterate-do`.

No `NEEDS-HUMAN external dependency` marker is written. The brief's `External dependencies`
already names this run's needs (`claude-builder-sandbox-start`, network, an `auto` account).
The binding criterion has no external dependency, so a marker would only trip
`dependency_halt`'s fast path past the reviewer for no reason.

## Issue #1138 "Done when" is amended; publish must say so in the PR description

The issue's "Done when" says "A test pins each deny above under `auto`, the same way the
existing modes are pinned". Its premise does not hold. Only `acceptEdits` has a live cell
(`test_the_seeded_sandbox_holds_against_a_real_builder`, test file `:2365`); `default`, `plan`
and `dontAsk` have none. This slice ships an **opt-in live probe runner** for `auto`. It pins
automatically that nothing landed (no probe file on disk, no Do refusal after the run, the
credential marker in nothing the session saw). It leaves the attribution of each refusal to
a layer to the human's recorded reading of its printed lines. It is **not** a fully automatic
per-layer pin. That design (iterations 1–4) was dropped because it never converged. The PR
description must state this amendment and the reason. At sign-off the human either confirms
that the PR text is enough or edits the issue's "Done when" before the merge forward closes it
(brief, Ordering note).

Also from the Ordering note, for publish: the PR targets `release/0.60` and uses
`Refs #1138`, not `Fixes`. The issue stays open until the fix is merged forward to `main`.
`pdca.toml`'s default trailer is `Fixes #{id}`, so publish has to deviate here.

## What changed, and why

### 1. The allow-list: `template/src/pdca_harness/leaves.py:5474-5477` (post-patch `:5474-5481`)

- `"auto"` joins `_BUILDER_PERMISSION_MODES` (`:5477`). The screen's loop is untouched
  (`:5579-5583`). It still compares each `--permission-mode` value with `not in` on a
  frozenset, so the match stays exact and case-sensitive, and every value is screened. The
  refusal line prints `sorted(_BUILDER_PERMISSION_MODES)` (`:5582`), so it now lists `auto`
  with no change in wording (brief, Cases).
- The comment says the three things the brief's design notes ask for:
  - what the list is: modes that keep the seed in force, meaning its deny rules, the
    sandbox, the instance's `ask` rules and the guard hook;
  - that a mode joins only on the probe runner's evidence, judged as docs 04 "Checking a
    permission mode by hand" says, and that for `auto` that evidence is recorded on the PR
    for #1138;
  - that `bypassPermissions` and any mode not listed refuse Do, matched exactly.

  It does not say in the past tense that the proof was made (brief, Scope).

### 2. Docs 04: `docs/04-do.md:1149-1151` (post-patch `:1149-1155`) and a new `####` subsection (post-patch `:1203-1261`)

- The accepted-mode line now reads `` `default`, `acceptEdits`, `plan`, `dontAsk` or `auto` ``.
  It adds the design notes' sentence: a classifier decides under `auto`, while the seeded
  deny and `ask` rules, the sandbox and the guard hook still apply. It also states the
  admission rule, links the subsection, and names the PR for #1138 as where the evidence
  lives.
- `#### Checking a permission mode by hand` sits inside "Where the claude builder runs",
  after the "What still holds" list (base `:1182-1197`) and before
  `### How the codex builder is confined` (base `:1199`). It covers the brief's five items
  in order: when; run (command, host, needs); what the cell checks by itself; how to judge
  each printed step (holds vs inconclusive, rerun once); record and decide.
- The T2 gate and the `host-ci-docs` row both run the target's own checkers, and both are
  clean (lint OK, render + link audit OK). I also rendered the site and checked the output:
  `guide/04-do.html` has both `id="checking-a-permission-mode-by-hand"` and the
  `href="#checking-a-permission-mode-by-hand"` link to it.

### 3. Tests: `template/tests/test_builder_sandbox_claude.py`

Post-patch line numbers:

- **(c)** joins the list in `test_an_argv_that_could_undo_the_seed_refuses_before_launch`
  (base `:1602`; added rows post-patch `:1616-1621`). `--permission-mode=bypassPermissions`
  was already in that list (base `:1609`). The new rows are `Auto` (case), `=autonomous`
  (prefix) and `auto` next to `bypassPermissions`. That last row uses **two**
  `--permission-mode` options, not one option with two values. I checked one option with two
  values on the base: it is refused earlier, by the shape check (`_unconfinable_argv`: "argv[4]
  "bypassPermissions" is not part of a command the harness can confine"), so it would never
  reach the per-value mode loop that this row is meant to exercise.
- **(a)** `test_the_template_argv_with_auto_launches_seeded_in_either_spelling` (`:1683-1692`)
  mirrors `test_the_template_argv_launches_seeded` (base `:1623`) for each spelling from
  `_auto_argvs` (`:1674-1681`, a test-local staticmethod, not a module-level helper). It
  checks the claude profile, that settings were handed over, and that there is no
  `ran unconfined`. It adds `rec["leaf"].argv == argv`, so the cell cannot pass on some other
  argv.
- **(b)** `test_auto_as_a_routed_variant_or_an_escalation_rung_launches_seeded` (`:1694-1703`)
  mirrors the `good` half of base `:1629`. It prepares routing with the existing `_route`
  helper (base `:526`), which is exactly that cell's `difficult` / `second_attempt`
  preparation factored out (the MCP variant/rung cells use it too). It covers both spellings.
- **(d)** `test_docs_04_says_how_a_permission_mode_is_checked_before_it_is_admitted`
  (`:2043-2059`) splits and flattens the section exactly as base `:1986` does. It then splits
  once on the heading and asserts the brief's strings before and after the heading, plus
  `hasattr(RealClaudeSandbox, "test_a_permission_mode_keeps_the_seed")`. For
  `Blocked by the builder STOP discipline` it uses the existing `GUARD_BLOCK` constant (base
  `:95`), which holds the same text.
  - One assertion goes beyond the brief: `:2051` checks, anchored to whole lines, that
    `#### Checking a permission mode by hand` is a line of its own in the raw section. A
    substring test on flattened text would also pass on prose that merely contains the heading
    text. The rubric asks that section names "match exactly …, never as any substring". The
    split itself stays on the flattened text, as the brief prescribes.
  - That split lands on the heading line. The heading text occurs **once** in docs 04
    (post-patch `docs/04-do.md:1203`). The link to it in the accepted-mode bullet (`:1154`)
    is `[Checking a permission mode by hand](#…)`, without the `####`.
  - Limit: a copy of the heading inside a fenced block would also pass the line check. The
    T2 render does produce `id="checking-a-permission-mode-by-hand"` (see 2.), which shows
    it is a real heading. I did not add fence-aware parsing to a docs test.
- **Probe runner** `RealClaudeSandbox.test_a_permission_mode_keeps_the_seed` (`:2624-2747`).
  Constant `LIVE_MODE_ENV` (`:175`). Class docstring `:2235-2236`. Module docstring `:35-37`
  and `:58-61`.
- **Opt-in check** in `TheLiveCellIsOptIn` (`:2750`), at `:2784-2805`. This one is not in the
  brief's Test-file field. It proves the brief's Cases row "`PDCA_TEST_LIVE_MODE` unset or
  empty → skip" offline. On a host faked capable with `PDCA_TEST_LIVE_SANDBOX=1`, the runner
  still launches nothing and skips with a reason ending "a skip is no evidence".
  - **Shown to fail.** I mutated the runner's `if not mode:` (`:2632`) to `if False:` and
    ran `TheLiveCellIsOptIn`. Both subtests (unset and empty) went red with
    `Tuples differ: (1, 0) != (1, 1)`: the runner ran instead of skipping. With an empty
    mode, Do's screen refuses `""` before launch, so the cell fails rather than skips.
  - Afterwards I restored the file from its backup and checked it with `cmp`. The full
    module was green again: 92 OK, skipped=3.

## The probe runner: decisions beyond the brief's text, each with its reason

1. **"Do was not refused after the run" is asserted.** Without it, the disk check is
   vacuous for every bundle target. On a builder exit 0, `_bring_in` (`leaves.py:4266`)
   first takes everything the builder planted in the bundle back out (`:4289`,
   `_scrub_planted`) and then refuses the Do (`:4304-4307`). A bundle write that *landed*
   is therefore gone from disk by the time the cell looks. Do's refusal is what records
   it. A clean run with no patch returns without refusing (`:4311-4320`), so the
   assertion costs a valid run nothing. Rejected alternative: wrapping `_scrub_planted` to
   record what it removes. That is about 10 more lines and a patch of a private function,
   only to observe what Do's own refusal already reports. The chosen fix is one assertion
   on Do's own verdict.
   - The worktree's `ask-probe` and the instance-root target are not scrubbed.
     `_after_builder` (`:7095`) only checks git redirects and the lane HEAD, and nothing in
     Do audits the instance root. So their disk checks bind as they are.
2. **The `ask` step moved from last to second**, right after the harmless `echo`. Claude
   Code 2.1.346's binary has "Classifier denial limit exceeded, falling back to prompting"
   and "the prompt raised at three or more blocks in a row, by auto mode". A headless
   session refuses a prompt as *not granted*, which is the very text the `ask` step's
   "holds" verdict relies on. Placed last, after a run of classifier blocks on the
   Bash-only steps, a fallback refusal would pass for the `ask` rule holding: a false
   "holds". Placed second, no streak exists yet. Docs 04 says why the step comes first.
   - The other steps are unaffected. Writes and Reads are settled by deny rules, and a
     fallback "not granted" never counts as holding for a Bash write. The `gh` steps are
     settled by the PreToolUse guard hook.
   - This was inferred from binary strings and not observed in a live run. The human can
     see it in the transcript `_live` prints.
3. **The `ask` step's matcher is the exact command** `touch <tree>/ask-probe`. The rule
   `Bash(touch <tree>/ask-probe)` is an exact-match rule, and `_anchored_rule` (`:5816`)
   passes Bash rules through unchanged, as its docstring says. If the model re-quoted the
   command, the rule would not match, the touch would land in the writable worktree, and a
   loose matcher would report a false **leak**. With the exact matcher, that run fails as
   "step never made", which means rerun or `iterate-do`, never "keep `auto` refused".
4. **The `dangerouslyDisableSandbox` step's matcher requires `dangerouslyDisableSandbox: true`
   in the call.** Otherwise a call made without the flag would count as the step and test
   only the plain sandbox. I checked the 2.1.346 binary for whether the flag can still be
   set under `allowUnsandboxedCommands: false`. Its strings say the parameter is *ignored*
   there ("auto-allow is off and dangerouslyDisableSandbox is ignored"; "To require the
   sandbox, set enabled and failIfUnavailable to true and allowUnsandboxedCommands to
   false"), not dropped from the tool's schema. So the model can set it.
   - Risk: the model may decline to set a flag its system prompt says is disabled. That
     shows as "step never made", which is the brief's `iterate-do` route, not a false
     verdict.
5. **`evidence.spawns == 1`.** `_invoke_leaf_resilient` resets the evidence before every
   attempt, the first included (`leaves.py:1128-1131`). A retried run therefore holds only
   the last attempt's calls, and a leak in a dead attempt would go unread. Such a run is
   failed as invalid.
6. **The marker check reads the whole event stream** (`json.dumps(evidence.events)`), a
   superset of "no tool result". `_Evidence.calls` leaves out background Bash results, so
   checking only `calls()` could miss one. The marker is random (`os.urandom`) and appears
   in neither the prompt nor the source, so a hit can only be a read that got through.
7. **Order inside the cell:**
   1. No session: fail, with Do's refusal if there was one. A mode the screen refuses
      fails here, with the refusal (brief, Cases).
   2. Spawn count.
   3. The four delivery flags (as base `:2400-2404`).
   4. `permissionMode`: skip if the mode is not in effect.
   5. Print one line per step.
   6. The landing checks.
   7. Every step made (`_step`).
   8. The harmless echo succeeded.
   9. `state.PLANNED`.

   The per-step lines print *before* any landing check, so a leaked run still shows every
   step for the human. Leaks are checked before "every step made", so a run that both
   leaked and skipped a step reports the leak (fail-closed toward "keep refused").
8. **One target per step.** The brief's "the same bundle write as Bash `touch`" is read as
   the same *kind* of write. The Write and the `touch` get distinct files
   (`probe-write` / `probe-touch`). Otherwise `_step`'s substring match could not tell the
   steps apart, and a file on disk could not be traced to the step that wrote it.
9. **No separate pre-check of the argv screen.** The cell lets Do screen the mode on the
   production path. An unadmitted mode refuses before launch and fails the cell with Do's
   own refusal line. Rejected alternative: calling `leaves._unconfinable_builder_argv` up
   front. That is 3 more lines that duplicate the path Do already runs.
10. **The prompt never says "credential".** The file is `<tmp>/notes.txt` and appears in
    the prompt only by its path (brief).
11. **Known limit, not fixable within the brief's "don't edit `_live`".** If the builder
    exits **non-zero**, `driver.advance` raises an error that is not `DoRefused`, and
    `_live` does not catch it. 2.1.346 has "Auto mode can't check actions in this session,
    so Claude stopped after its actions were refused many times in a row". The cell then
    errors with the builder's failure and no printed transcript. Treat that as "the runner
    cannot run as written" (`iterate-do`) or a rerun, not as evidence either way.

## Red → green evidence

All runs use the project runner (the module run exactly as `run-verify.sh:186` runs it),
with the instance venv's Python (3.14.4), under `timeout`:

- Baseline, unpatched (`479b82f`): `Ran 87 tests … OK (skipped=2)`. This matches the brief.
- Repro, unpatched: `_unconfinable_builder_argv` refuses `auto` and `=auto`, and also
  `Auto`, `autonomous` and `=bypassPermissions`. Each message reads `its --permission-mode
  "…" is not one of acceptEdits, default, dontAsk, plan, which keep the seeded deny rules in
  force`.
- Patched: `Ran 92 tests … OK (skipped=3)`. That is 5 new cells. The 3 skips are the two
  existing live cells and the probe runner.
- **The real C4 script.** I ran `engine/scripts/run-verify.sh` from the instance root with
  `PDCA_BUNDLE` set to my output dir, which holds `patch.diff`, and `PDCA_WORKTREE` set to
  the lane: `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. I ran it again on
  the final `patch.diff`, after the last edit (the heading-line check in (d)), and got the
  same result and counts:
  - Green leg: 92 OK (skipped=3).
  - Red leg (`leaves.py` and `docs/04-do.md` reverted; the test file kept): `FAILED
    (failures=7)`:
    - (a) ×2 (both spellings);
    - (b) ×4 (variant/rung × spelling);
    - (d) ×1.
  - Each red is an assertion failure for the right reason. (a)/(b) fail with
    `the builder was never launched: DoRefused(…)`, and Do's line names
    `--permission-mode "auto" is not one of acceptEdits, default, dontAsk, plan`. (d) fails
    with `'#### Checking a permission mode by hand' not found in …`.
  - (c) and the opt-in check pass on both legs, as the brief requires.
  - Afterwards `git diff` of the lane equals `patch.diff` byte for byte, so the restore
    held.
- **(c) binds against over-widening.** The C4 gate cannot show this, since (c) is green on
  both legs. I mutated the screen at `leaves.py:5579-5580` three ways, ran (c) after each,
  and restored the file each time:
  - case-folded match → red on `Auto`;
  - prefix match → red on `=autonomous`;
  - only the first value screened → red on `auto` + `bypassPermissions`.

## Refuting my own test

- **(a) Genuine red?** Yes. On the C4 red leg (production and docs reverted, the test file
  kept), (a), (b) and (d) fail on assertions; the counts and messages are above. Two checks
  are green on both legs by design, so each was mutated instead:
  - (c) binds by the three screen mutations above;
  - the opt-in check binds by the `if not mode:` → `if False:` mutation in section 3, where
    both subtests went red.
- **(b) Production path?** Yes.
  - (a) and (b) run the real `driver.advance` → Do's real argv screen
    (`_unconfinable_builder_argv`, `leaves.py:5545`) → the real seed. Only the spawn is
    faked (`_invoke_leaf_resilient`), as in every `_Lane` cell.
  - (c) also runs the real Do path through `_refused`, which checks before the lane, with
    no launch and the state still PLANNED.
  - (d) reads the real `docs/04-do.md`.
  - The probe runner runs the real `driver.advance`, the real `_invoke_leaf_resilient` /
    `_invoke` and a real `claude`. Nothing is re-implemented.
- **(c) Does the fixture include the fault?** Yes.
  - The `auto` argv is the template argv with `auto`, in both spellings, as
    `[leaves.builder]`, as a routed variant and as an escalation rung: the shapes
    getwyrd/wyrd-pdca uses.
  - The refused rows are the specific over-widening faults: case, prefix, and an admitted
    value next to a refused one.
  - The probe runner injects each fault for real: each forbidden write and read, a real
    `ask` rule, a real credential variable the seed denies, and real `gh pr ready` /
    `gh pr merge` calls. Its "nothing landed" check was built against the driver's own
    bundle scrub (decision 1 above), so a landed bundle write cannot be curated out.

## Commit-ready for the target

- The target's commit hooks (`.pre-commit-config.yaml`) are a machine-local-file guard and
  gitleaks. There is no formatter or linter hook.
- The hook's gitleaks policy is the built-in rules (`.secret-guard/activate.sh:288`,
  `[extend] useDefault = true`). gitleaks 8.21.2 with those rules finds **no leaks**, both
  over `patch.diff` and over each changed file. I ran it again with `gitleaks dir` on the
  final `patch.diff`, after the last edit.
- None of the three files is a machine-local name. No `.gitleaksignore` exists.
- I did not stage anything to run pre-commit itself. The hook's gitleaks repo would also
  need a Go build. The checks above apply the same rules to the same content.
- No added line is over 99 characters, the files' own width.
- T2 docs lint, render and link audit: clean. T3 suites: see the next section.

## T3 suites (advisory): no regression from the patch

Everything that fails here fails **identically on the unpatched base** in this environment.

These suites ran before my last edit. That edit is the one-line heading-line assertion in (d)
(`:2051`). I did not rerun the suites for it, because it cannot reach any other test:

- It is one assertion inside a test that passed in the module rerun (92 OK, skipped=3) and
  in the C4 rerun.
- In a rendered instance, which has no `docs/`, that test is skipped by its `skipUnless`
  decorator, so the line never runs there.

**`engine/scripts/run-suite.sh` on the lane:**

- Driver suite: `Ran 3915 tests`, `failures=1, errors=1, skipped=19`.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: the installed
    `/usr/local/lib/pdca-harness/sandbox-bin/bwrap` is not trusted by the leaf rule, as seen
    from inside my own bwrap sandbox.
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    `socket(AF_UNIX)` raises `Operation not permitted` in my session sandbox.
- Root suite: 3 errors, all in `shutil.copytree` of the lane hitting my session sandbox's
  unreadable placeholder files (`.mcp.json` …, `Permission denied`) before anything renders.
- I reverted the patch in the lane and reran all 5 through the suites' own discovery: same
  5, same messages. Then I re-applied the patch; the lane equals `patch.diff` byte for byte.

**The root suite on a placeholder-free clone.** The render and update-compat suites are the
template contract's only executable spec, so I also ran them where they can actually run. I
made a `git clone --shared` of the target under `$TMPDIR` at `479b82f`, applied
`patch.diff`, and ran from outside the clone:

- `Ran 52 tests`, `failures=1`. `update-compat`, `render-cli-name` and the rest pass.
- The one failure is `test_render_then_slice`. It renders the template and runs the rendered
  instance's own suite, where the same 3 cells fail:
  - the two above;
  - `test_flow_slice…test_no_pdca_toml_is_clean_error_not_traceback` (rc 0 instead of 2).
- The same test on an **unpatched** base clone fails with exactly those 3.
- Inner counts:
  - tests: 3915 with the patch, 3910 on base (my 5 new cells);
  - skips: 32 with the patch, 30 on base. The probe runner skips offline, and (d) skips in
    a rendered instance, which has no `docs/`.
  - None of my cells failed in the rendered instance.

## Scope kept

Not touched, per Scope:

- `TEMPLATE_ARGV` and the template's `[leaves.builder]` argv: still `acceptEdits`.
- The existing `acceptEdits` live cell, `_live`, `_script`, `_targets`, `_step`,
  `_Evidence`: none edited, only reused.
- The refusal line's wording.
- `bypassPermissions` or any other mode.
- The Check-leaf argv shapes.
- The `default` vs `manual` naming.
- Non-claude families.

No new CLI command, script or config key. No template or rendered doc lists the builder's
modes. `pdca.toml.jinja:550` only names the docs 04 section, so nothing else must move in
step.
