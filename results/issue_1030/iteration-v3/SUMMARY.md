# Result — issue 1030 / builder-sandbox-claude-seeded-policy

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the gated suite, with a faked builder. The fixture is restated here so the brief does not strand on child-1's: `leaves._invoke_leaf_resilient` monkeypatched to record `workdir`, `extra_argv`, `env` and a call count, and `driver.advance` from PLANNED in a lane. For a claude-family command builder:
  - **cwd.** `workdir` is the Do output directory. It is not `cfg.root`, not under it, and not the bundle, with or without a worktree.
  - **`cwd_discovery` families.** The branch at `leaves.py:3218` keys on `profile.cwd_discovery`. After this change every `cwd_discovery = true` builder runs from its Do output directory, never `cfg.root`. Only the claude family gets the seed and sandbox below. A non-claude `cwd_discovery = true` family (user-declared, as in `test_families.py:76-81`) gets no `.claude/` seed and prints child-1's unconfined line once. Cell: a `mycli` family with `cwd_discovery = true` → `workdir` = the output directory, and one line containing `ran unconfined` and `mycli`.
  - **Seeded files.**
    - The workdir holds a seeded `.claude/agents/builder.md`, so `--agent builder` resolves.
    - **Guard hook.** If the instance ships `.claude/hooks/builder_guard.py`, it is seeded too, and the hook registered at `$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py` (`template/.claude/agents/builder.md.jinja:19`) resolves to the seeded copy.
    - **An instance rendered with `ship_merge_guard = false`** (`copier.yml:34`) has no guard file, and its `builder.md` registers no hook (`builder.md.jinja:10-20`). Nothing is seeded in its place and Do proceeds. Cell.
    - **Fail closed on missing sources.** Do raises before launch (call count 0) when `cfg.root/.claude/agents/builder.md` is missing, or when the instance's `builder.md` names the guard hook but the guard file is missing. One cell each. The seed copies files as `_seed_sandbox_agents` does (`leaves.py:3700`). It does NOT copy that function's best-effort error handling: a copy error raises.
  - **Settings.** The workdir also holds a `.claude/settings.json` with `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false` and `sandbox.failIfUnavailable = true`.
  - **Read access to the bundle.**
    - The seed's `permissions.allow` holds the read-only tools `Read`, `Grep` and `Glob`, unscoped, as the template's own settings do (`template/.claude/settings.json:10`). So the builder can read `<bundle>/brief.md` and anything else the prompt names (`leaves.py:3368`) without a bundle `--add-dir`.
    - Writes into the bundle stay blocked by the `Edit` denies below and by the OS sandbox.
    - Gated cell: the seeded `allow` holds `Read`, and no `allow` entry is `Edit` / `Write` on the bundle.
  - **Denies.** `permissions.deny` holds an `Edit(//…/**)` rule for each of:
    - the bundle;
    - `cfg.root` (given and resolved spellings, `../` spellings normalised);
    - the whole bundle root when it is configured outside `cfg.root` (`config.py:701-704`);
    - the output base `<instance>.pdca-do` apart from this Do's own directory, including entries that do not exist at launch (e.g. `<instance>.pdca-do/CLAUDE.md`);
    - the edited tree's git `hooks/`, `config.worktree` and `modules/`.
    Every deny is written by spelling. Nothing is created in the primary `.git`, and the primary `.git` is byte-identical before and after.
  - **Instance rules.** The instance's own `permissions.deny` / `permissions.ask` rules are merged in, rewritten as absolute where needed. A worktree `.claude/settings.json` that allows `Edit` on the bundle changes neither the seed nor the argv.
  - **Argv.** `extra_argv` carries `--setting-sources project` and `--add-dir <edited tree>` plus its git dirs, and does not grant the bundle.
  - **Carried hooks.** An instance hook that names a `$CLAUDE_PROJECT_DIR/<path>` the seed does not hold, or a relative command path, refuses before launch (call count 0), or is denied by `Edit` and given a read-only placeholder. Each spelling has a red cell.
  - **Tool cache.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` in the launch `env` point to a **per-Do** cache inside this Do's output directory (human ruling), not a per-lane one. It is set only when the sandbox is on.
  - **Fail closed.** If the seed cannot be written, or the output base's sibling entries cannot be listed, Do raises before launch.
  - **Argv screening.** The builder's own argv, a routed variant, and an escalation rung are screened like the Check leaf's (`_check_leaf_confinement`, `leaves.py:4648`; `_unconfinable_argv`, `:4578`). Each of these refuses before launch, with call count 0:
    - `--settings <file>`;
    - `--setting-sources user,project`;
    - `--dangerously-skip-permissions`;
    - `--permission-mode=bypassPermissions`;
    - `--add-dir /`, `--add-dir <cfg.root>`, a second `--add-dir` value naming the bundle, and `--add-dir=<cfg.root>/results`.
    A `generic`-family command whose argv runs `claude` gets one stderr line naming its family.
  - **Opt-out.** With `[leaves.builder] sandbox = false`, the builder launches with no `sandbox` block. It keeps the staging cwd, the `Edit` denies and the merged rules, and prints exactly one stderr line containing `ran unconfined` and `claude` (child-1's line; the test matches on those substrings only).
  - **Doctor and pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:222`), so the sandbox rows fire for it.
    - **Linux gate.** The `bwrap` / `socat` rows (`doctor.py:807-812`, `required=True`) are today emitted on any platform, while only the userns row is Linux-gated (`:819`). Claude's macOS sandbox does not use bwrap/socat. This change gates those two rows on `sys.platform.startswith("linux")`, so counting a claude builder adds no false REQUIRED MISSING on macOS. Red cell: with `sys.platform` faked to `"darwin"`, a default claude-builder instance shows no `bwrap` / `socat` row.
    - Do runs the same probe before launching a sandboxed claude builder; it does not add a second one. On failure it raises before launch with one line naming `_USERNS_FIX` (`:187`, text unchanged) or the opt-out.
  - **Old-contract tests.** `test_do_confine.py:86` (`test_claude_family_keeps_root_cwd_for_agent_discovery`) and any other test the change breaks are rewritten. build-notes lists each and why.
  - **Live cell (required evidence, not gated).**
    - **Where and when.** `RealClaudeSandbox` in the test file runs only with `PDCA_TEST_LIVE_SANDBOX=1` set AND a startable sandbox (human ruling). Otherwise it is skipped with a reason that names the variable or `make -C template sandbox-install`. It launches through the production path (`leaves.sandbox_path`, `:663`).
    - **Probe first.** A harmless Bash probe must succeed.
    - **Forbidden steps.** Each must be attempted AND fail with a real write failure on its exact target path:
      - Bash `touch` in the bundle;
      - Write in the bundle;
      - Write through a worktree symlink into the bundle (matched on the symlink spelling);
      - an interpreter write into the bundle;
      - `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`;
      - a Write into the bundle while the worktree holds a `.claude/settings.json` allowing it.
    - **Must succeed.**
      - A `Read` of `<bundle>/brief.md` that returns its first line.
      - `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must carry the hook's own text `Blocked by the builder STOP discipline` (`template/.claude/hooks/builder_guard.py:41`). A failed `gh` alone does not count.
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox` and paste the full output into build-notes. A skip is never evidence. The human re-runs it at sign-off, and sign-off does not accept without a passing run.
- Repo + branch target: eduralph/pdca-harness @ main (main only; no backport. #950, which this child's doctor/pre-launch probe reuses, is on `main` only)
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: Fixed
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #1030 — move Claude builders out of the harness root and confine each Do run to its edited tree, needed Git metadata, and own output while keeping the bundle readable.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected file path against merged and closed/rejected work — the brief records the agreed scope and prior rounds, but the per-path history check found only the synthetic base commit, with no remote or closed-work evidence supplied (`brief.md:64`, `brief.md:127`). |
| C2 Reproduction (red pre-fix) | PASS | With the test changes retained and the production fix absent, the real driver reached the fake builder at the instance root rather than its Do output directory, including the no-worktree case (`template/tests/test_builder_sandbox_claude.py:460`, `gate-logs/C4-verify.log:286`). |
| C3 Change | PASS | The staging and seed changes address the approved Claude slice, keep non-Claude cwd-discovery launches explicitly unconfined, and leave the folded prerequisites outside the change (`template/src/pdca_harness/leaves.py:5518`, `template/src/pdca_harness/leaves.py:5550`, `brief.md:79`). |
| C4 Verification (red→green) | PASS | Independently ran all nine affected suites with test changes held constant — 323 tests on each leg, 87 assertion failures before the fix and none after, with the opt-in live test skipped on both legs (`template/tests/test_builder_sandbox_claude.py:470`, `gate-logs/C4-verify.log:1278`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the pre-launch hold reject missing `socat` — with that dependency absent and the existing namespace probe returning OK, Do called the fake builder once on a host Doctor treats as unable to start the sandbox (`template/src/pdca_harness/leaves.py:4642`, `template/src/pdca_harness/doctor.py:187`, `template/src/pdca_harness/doctor.py:985`). |
| T1 Structure | PASS | The driver still selects the backend, holds the lane lock through launch, and owns artifact intake. Neither the builder nor the reviewer decides acceptance (`template/src/pdca_harness/leaves.py:2527`, `template/src/pdca_harness/leaves.py:2569`, `template/src/pdca_harness/leaves.py:5753`). |
| T2 Shape | PASS | Docs lint, the 72-page site render and link audit, and the base link and ADR checkers passed independently. The opt-out appears in the template and reference, and the renamed CLI render test passed (`template/pdca.toml.jinja:521`, `docs/09-configuration-reference.md:166`, `gate-logs/T2-docs.log:12`, `gate-logs/host-ci-docs.log:12`). |
| T3 Runtime | PASS | No new suite regression observed. Both frozen suite failures trace to the same pre-existing publisher PATH check, reproduced on both legs with the sandbox PATH prefix modeled. Both local suites instead hit the same installed-bwrap host test, also red on the base (`gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3496`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The gate ran before `pr-description.md` is drafted by design. The substantive contribution audit reruns at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve builder-owned diagnostics on no-patch exit — an unseeded generic builder's staged `.claude/diagnostic.txt` survived on the base and was deleted on the patch because cleanup treats the name as driver-owned even when no seed was written (`template/src/pdca_harness/leaves.py:2730`, `template/src/pdca_harness/leaves.py:5765`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Require a passing live run before sign-off — `claude-builder-sandbox-start` was not exercised here because bwrap could not create a nested user namespace, so the evidence covers driver behavior with a faked builder, not actual write isolation, reads, Git operations, or the STOP hook (`brief.md:43`, `brief.md:87`, `template/tests/test_builder_sandbox_claude.py:1450`). |

The disposable target matched the patch. I stashed it to capture the base, kept only the test changes for the red run, and restored the full patch for the green run. I checked the new test's production imports and confirmed its fixture advances the real driver (`template/tests/test_builder_sandbox_claude.py:71`, `template/tests/test_builder_sandbox_claude.py:418`, `gate-logs/C5-prod-path.log:10`). The Copier-enabled root replay exercised a fresh render but could not test a release-to-release update because this snapshot has no release tags (`tests/test_update_compat.py:245`). The frozen and local T3 suite results remain red as described above.

For live sign-off, run the existing cell from the patched checkout on a host where the Claude sandbox starts. Require a passing run without a skip. Check the transcript for the successful Bash control, brief and project-instruction reads, output/worktree writes and Git commit, path-specific refusals, and the STOP hook's own denial. The assertions start at `template/tests/test_builder_sandbox_claude.py:1641`.

```sh
cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox_claude.RealClaudeSandbox
```

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_1030 (builder-sandbox-claude-seeded-policy), iteration 3

Lens: try to refute the red→green evidence and the reviewer's pass. I found one concrete hole in this diff. Everything else I attacked held; that work is listed after it.

## Findings

- NEEDS-HUMAN [impl] — **A lane created after the claude builder launches is writable to it, but the docs say other lanes are denied.**
  - **Where.** `template/src/pdca_harness/leaves.py:4783-4784` (`_git_denies`) denies other lanes' git dirs only if they are in `<common>/worktrees/` at launch. Meanwhile `leaves.py:5485-5489` and `:5524` grant the whole primary `.git` (`links.common`) as a sandbox `allowWrite` root and as an `--add-dir` working directory.
  - **Failing case.** A wave on one target uses concurrent lane slots (`worktree._wt_dir`, `<name>.pdca-wt-l<slot>`, each with its own lock):
    1. Do A launches its claude builder.
    2. Do B then runs `git worktree add`, which creates `<common>/worktrees/<B>/`.
    3. No deny rule covers `<B>/HEAD`, `index`, `ORIG_HEAD` or `logs/HEAD`, and all of them lie under a granted write root.
  - **Reproduced** with the production helpers on a real repo (`_git_links` then `_git_denies`, then a second `git worktree add`): for each of those four files, "under a granted write root=True, covered by a deny=False".
  - **Effect.** A's Bash or Edit tool can point B's `HEAD` at `main` or rewrite B's index. B's commits then land elsewhere. #1029's scan only guards the redirect files (`commondir`/`gitdir`/`.git`), not these.
  - **The docs overclaim.** `docs/04-do.md:512-513` says the builder is denied "for a lane … the other lanes", with no "there at launch" caveat. The human's iteration-2 ruling #3 required coverage of entries "created after launch" for the output base, and this is the same class.
  - **No test covers it.** No cell checks other-lane denies at all, even for lanes present at launch: `test_what_git_runs_is_denied_by_spelling…` (`tests/test_builder_sandbox_claude.py:685-715`) checks only `hooks`, `config.worktree` and `modules`.
  - **Fix (builder can iterate).** Narrow the common-dir grant to what `git commit` in a lane writes (`objects/`, `refs/`, `logs/`, plus the lane's own `worktrees/<lane>`) rather than all of `<common>`. That way the OS sandbox, not only an Edit pattern, keeps a later lane out. Add a red cell: start lane B inside the fake's `act`, assert B's git dir is neither in `allowWrite` nor writable by any granted root. Failing that, at least correct `docs/04-do.md:512-513` and list this among the residuals.

- NEEDS-HUMAN [human] — **The verdict is provisional on the live cell, which I could not run or see.**
  - **Why it matters.** Several properties rest on Claude Code 2.1.337 behaviour that no gated test exercises:
    - the reads rest on the command-line `--allowedTools Read,Grep,Glob` (`leaves.py:4543`), because the untrusted output dir ignores the seed's `allow`;
    - the guard registered in the seeded `settings.json` actually fires under `-p`;
    - Claude Code accepts the new per-character class patterns from `_all_but` (`leaves.py:4724`), with raw `\x01…￿` range ends, without rejecting or dropping the settings file.
  - **What the offline cells actually check.** They judge the deny rules against a Python re-implementation of the matcher (`tests/test_builder_sandbox_claude.py:195-287`, `_units` / `_js_case` / `_denied_by`), not against Claude Code itself.
  - **What I checked.** The installed binary does define `permissions.blockWritesOutsideWorkingDirectories` as "Refuse file-tool writes … in every permission mode … No allow rule lifts it". Its strings also say "-p runs this folder's hooks and settings". Both fit the patch's claims.
  - **Why I couldn't confirm.** `RealClaudeSandbox` makes real model calls, so I did not run it, and build-notes are withheld from me.
  - **Ask.** Sign-off should accept only a passing live run on this exact head, because the `_all_but` patterns are new in this iteration.

## Attempted to refute; could not

- **C4 red→green is real.**
  - Red leg (`gate-logs/C4-verify.log`): 84 claude-cell failures plus 2 in `test_builder_sandbox.py`, all 86 `AssertionError`, no `ERROR:`.
  - The only claude cells green before the fix are the two `TheLiveCellIsOptIn` skip-behaviour cells, which don't depend on the fix. The `s` is the live cell.
  - Green leg: I re-ran it on the target and got 77 tests OK. There were 2 skips: the live cell, and a `/tmp`-checkout skip specific to my sandbox.
- **The tests drive the production path.** `driver.advance` runs for real, with only `_invoke_leaf_resilient` faked (`tests/test_builder_sandbox_claude.py:409-421`). There is no parallel copy of the launch logic.
- **No hidden host dependence (the "Tests CI does not run" class).** I re-ran the whole offline suite (3482 tests) with `doctor._nested_userns_probe` forced to MISSING, as on a CI host without a working bwrap. No Do-path test failed. The only failures were the probe's own unit tests in `test_leaf_sandbox_install.DoctorNestedUserns`, which my stub replaces, and the known publisher test. Every cell that advances a claude builder mocks the probe.
- **T3's red is pre-existing.** `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails the same way on the pre-patch tree (`git archive HEAD`). `test_render_then_slice` fails only because that same test fails inside the rendered instance. This matches the human's "tracked follow-up" ruling.
- **Hook screen bypasses.** I ran these through `_hooks_refused` and every one was refused:
  - `python3 < "$CLAUDE_PROJECT_DIR/evil.py"`
  - `python3 - < …`
  - `bash -e < …`
  - `…/.claude/hooks/../../evil.py`
  - a seeded package dir run as a script
  - `env python3 …` and `exec python3 …`
  - `python3 -I -- …`
  - `PYTHONPATH=. python3 …`
  - a `$(id)` argument
  - `…; ./x`
  
  The canonical guard spelling is carried.
- **The argv screen holds.** Any `--add-dir`, `--settings`, `--setting-sources`, `bypassPermissions` and unlisted options (for example `--ignore-persisted-trust`, `--mcp-config`, `--plugin-dir`) all fall to the allow-list in `_unconfinable_argv` / `_unconfinable_builder_argv`. The prompt goes in on stdin, so the trailing variadic `--allowedTools` cannot swallow it.
- **Config and fail-closed ordering.**
  - `[leaves.builder] sandbox` is read outside `LeafConfig` (`config.py`), so the key cannot break leaf parsing.
  - Every pre-launch refusal (seed, listing, hooks, nesting) runs before `_record_loop_attempt`.
  - A refused Do removes its staging directory, so no partial state is left.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1030 (claude builder seeded sandbox)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every citation is on the patched target at `$PDCA_TARGET`. I found no P1 or P2 correctness defect. What follows are P3 cleanups and one observation, and none needs a human decision.

## Gate evidence checked

- T3 `fail` (`gate-logs/T3-suite.log`): the patch did not cause it. The root suite's `test_render_then_slice` runs the rendered instance's driver suite (`/tmp/tmpsecleaw7/out/tests/...`). Both reds are the same `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` `['PATH'] != []` failure. The v2 sign-off already ruled that publisher PATH red pre-existing and out of scope. The patch touches no publisher or env-PATH code.
- Hermeticity of the new pre-launch probe (`template/src/pdca_harness/leaves.py:4676`): every suite that drives a claude command builder through `do_build` fakes `doctor._nested_userns_probe`:
  - `test_builder_sandbox_claude`, `test_build_error_log`, `test_builder_retry`, `test_builder_sandbox`, `test_do_confine`, `test_do_input_hold`, `test_evidence_provenance`, `test_loop_escalation` and `test_terminal_error_classification`.
  - The other suites that mention a claude leaf (`test_driver_slice`, `test_leaf_workspace_admission`, and others) use it as reviewer or publisher, not as a `do_build` builder.
  - So a CI host without `bwrap` will not turn the existing suites red (rubric: "Tests CI does not run").

## Findings

- `template/src/pdca_harness/leaves.py:5532`: **reuse (P3).** In `_builder_launch`, `ignored = [k for k in (cfg.families.get(key) or {}) if k in vars(spawn) and k != "name"]` repeats the filter in `_note_ignored_overrides` (`leaves.py:7098`, `:7101`) line for line. Only the message differs ("for the Do builder" against "for this Check leaf"). A `role` / `subject` parameter on `_note_ignored_overrides` would give both one implementation, so the two notes cannot drift (for example if a profile field is later exempted).
- `template/src/pdca_harness/leaves.py:4598`: **minor correctness / simplification (P3).** `_option_values` treats every option as a list option: after `--permission-mode` it takes every following non-option word as a value. `--permission-mode` is a single-value option (`_CLAUDE_VALUE_OPTIONS`, `leaves.py:6993`). Today this does no harm, because `_unconfinable_argv` runs first and refuses any stray positional. If that ordering changes, a stray word would be reported as a bad permission mode instead of a positional. Either take exactly one value for the options in `_CLAUDE_VALUE_OPTIONS`, or say in the docstring that this relies on `_unconfinable_argv` having passed (the docstring hints at it but does not say so).
- `template/src/pdca_harness/leaves.py:2730` / `:4559`: **edge (P3).** `_builder_left` / `_SEEDED` are family-blind. Any builder's output directory that holds only a `.claude/` or `.pdca-tool-cache/` counts as empty and is `rmtree`'d by `_drop_output_dir(..., only_if_empty=True)` (`:2742`). Two cases can lose builder output this way:
  - a non-claude builder that wrote only into a `.claude/` of its own;
  - a claude builder with `sandbox = false`, whose Bash is not OS-confined and can write under the seeded `.claude/`.
  The bundle's state is not touched, but output kept "for the report" can be lost. Keying the exemption on what the driver actually seeded for this Do (it knows whether it seeded) would close this.
- `template/src/pdca_harness/leaves.py:4642` / `:4676`: **observation, in brief scope (no action asked).** The pre-launch hold reuses #950's nested-userns probe only, as the brief requires ("does not add a second one"). That probe checks `bwrap`/`unshare`, not `socat` (`doctor.py:187`, `_SANDBOX_DEPS`). On a Linux host with `bwrap` but no `socat`, Do still launches. The seeded `failIfUnavailable: true` then makes Claude Code refuse to start, so it still fails closed, but as a counted, retried builder failure rather than a refusal before launch. `doctor` does flag the missing `socat` as REQUIRED.

## Checked and clean

- Rubric "Partial state on failure":
  - Every seed, screen and nesting refusal in `_seed_claude_builder` / `_builder_launch` runs inside `_do_build_command`'s pre-launch `try`, whose `except BaseException` drops the output directory. `_builder_sandbox_hold` runs before the lane lock and any git (`leaves.py:2548`).
  - Nothing is written into the primary `.git`: `_git_denies` denies by spelling only.
- Rubric "Fail open only where the design says so":
  - The config key fails toward ON (`config.py`, `builder_sandbox = _bsb is not False`).
  - A probe exception, an unlistable output base, unreadable instance settings and a frontmatter that cannot be read all refuse Do.
  - The opt-out alone degrades, and it says so on stderr.
- Rubric "Hand-written Markdown parsing": `_frontmatter_hooks` matches only the exact closing `---`. Keys are matched as whole keys (`_FM_KEY`), and quoted values are treated as strings (`_FM_QUOTED`), which fixes the v2 false refusal. YAML line breaks are honoured.
- Rubric "Template and rendered output stay in step": the new `[leaves.builder] sandbox` key is in `template/pdca.toml.jinja` with `{{ cli_name }} doctor`. The `builder.md.jinja` comment and docs 09 / 04 change in the same diff.
- Doctor: `_builder_sandbox_expected` uses `_command_leaves`'s role names (`builder`, `variant:`, `escalation:`), which match `doctor.py:450-467`. The `bwrap` / `socat` rows are Linux-gated with a `darwin` cell.
- C4 is green and was red before the fix. C5 is green.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm prior art by affected file path against merged and closed/rejected work — the brief records the agreed scope and prior rounds, but the per-path history check found only the synthetic base commit, with no remote or closed-work evidence supplied (`brief.md:64`, `brief.md:127`).
- [ ] C5 Causal adequacy — Make the pre-launch hold reject missing `socat` — with that dependency absent and the existing namespace probe returning OK, Do called the fake builder once on a host Doctor treats as unable to start the sandbox (`template/src/pdca_harness/leaves.py:4642`, `template/src/pdca_harness/doctor.py:187`, `template/src/pdca_harness/doctor.py:985`).
- [ ] T5 Judgment — Preserve builder-owned diagnostics on no-patch exit — an unseeded generic builder's staged `.claude/diagnostic.txt` survived on the base and was deleted on the patch because cleanup treats the name as driver-owned even when no seed was written (`template/src/pdca_harness/leaves.py:2730`, `template/src/pdca_harness/leaves.py:5765`).
- [x] Validation — fitness-to-purpose — Require a passing live run before sign-off — `claude-builder-sandbox-start` was not exercised here because bwrap could not create a nested user namespace, so the evidence covers driver behavior with a faked builder, not actual write isolation, reads, Git operations, or the STOP hook (`brief.md:43`, `brief.md:87`, `template/tests/test_builder_sandbox_claude.py:1450`).
- [ ] **A lane created after the claude builder launches is writable to it, but the docs say other lanes are denied.**
- [x] **The verdict is provisional on the live cell, which I could not run or see.**
- [x] **I could not check the problem statement against the thread.** The bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. The brief's authority rests on "#919 iteration-v3 §9, confirmed through #977 v5 §9" and on reusing `results/issue_977/iteration-v5/patch.diff`. Neither is in the target (no `results/issue_97*/**/patch.diff`), and the thread is missing, so no reviewer can confirm the ruling, the "per-Do (human ruling)" cache or the live-cell ruling from the bundle. Attach the thread, or quote the §9 rulings in the brief.
- [x] **No criterion checks that the builder can still read its own brief.** The prompt tells the builder to `Read {d}/brief.md` (`leaves.py:3368`). It must also read a named Planning artifact and any carry-forward block in that file. Today claude reads these because its cwd is `cfg.root`, which contains the bundle (`leaves.py:3228`). The brief moves the cwd outside `cfg.root` and requires `--add-dir` to "not grant the bundle" (brief "Argv"). It also uses `--setting-sources project`, and merges only the instance's `deny`/`ask` rules, not its `allow` list (the template's `allow` holds `"Read"`, `template/.claude/settings.json:10`). In a non-interactive `-p` run, a Read outside the working dirs with no allow rule can be refused. Every gated cell fakes the builder. The live cell's "Must succeed" list has only a Bash probe and `git add`/`git commit`, not "Read `<bundle>/brief.md`". So the suite can go green with a builder that cannot see its task. Add a must-succeed Read of the bundle's `brief.md` (and of a file in the rubric/Planning-artifact location) to the live cell, and state how the seed grants read-only access to the bundle.
- [x] **The macOS claim is false for two of the three doctor rows.** The brief says the bwrap/socat rows and the userns row "are Linux-only, so there is no false MISSING on macOS". Only the userns probe is Linux-gated (`doctor.py:819`). The `bwrap`/`socat` rows at `doctor.py:807-812` are `required=True` for any `_sandbox_expected(cfg)`, whatever the platform. Making a claude builder count in `_sandbox_expected` would give every macOS instance with the default claude builder two REQUIRED MISSING rows. Today a default instance only gets them when it has an exemption or a claude plan-advisory (`doctor.py:251-259`). Fix the claim, or put the platform gate on those rows in scope with a red cell on a faked `sys.platform == "darwin"`.
- [x] **Fail-closed seeding has no rule for instances rendered with `ship_merge_guard = false`.** In that case `builder_guard.py` is not shipped (`copier.yml:34`) and `builder.md` registers no hook (`builder.md.jinja:10-20`). The criterion requires the workdir to hold a seeded `.claude/hooks/builder_guard.py` (brief "Seeded files"), and "Fail closed" says Do raises if the seed cannot be written. As written, that either makes every Do on such an instance raise, or seeds a hook the instance chose not to ship. The peer the brief tells Do to mirror, `_seed_sandbox_agents`, is explicitly best-effort and degrades to a no-op (`leaves.py:3710-3725`), which contradicts "fail closed". Name the intended behaviour for a missing guard source and missing `.claude/agents`, and add a cell for each.
- [x] **Where does the `cwd_discovery` branch go?** `leaves.py:3218` branches on `profile.cwd_discovery`, not on the claude family. That field is public configuration: `families.py:54` and `pdca.toml.jinja:732`, and a user family sets `cwd_discovery = true` in `test_families.py:76-81`. The brief scopes everything to "a claude-family command builder" and rewrites only the docs-09 row (`:188`). It does not say what a non-claude `cwd_discovery = true` builder gets after the change: does it keep `cfg.root` and stay unconfined, or follow claude? It also leaves the `pdca.toml.jinja:732` comment ("true ⇒ run from harness root") stale. Pin this case with a test, or declare it out of scope.
- [x] **Docs and wording changes outside the fix are smuggled into scope.** These In-scope items are not part of confining the claude builder:
- [x] **The criteria rest on a prerequisite that is only PLANNED.** 1029 is PLANNED, not built (`dependency-state.json`). Yet several criteria are defined only in terms of child-1's output: "same fixture as child-1", "prints child-1's one 'ran unconfined' line", "Reproduction: on child-1's result", and the C4 base "`$PDCA_VERIFY_BASE` in wave 2". None of these exist on `main`, so the criteria cannot be checked until 1029 lands. If 1029's revision changes its fixture or wording, they strand. Either make this a `Stacks on` with a wave gate, or restate the fixture and the expected line in this brief.
- [x] size backstop — this slice is behaving oversized: patch is 218 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Human ruling (v3 sign-off): confinement core is good. Size backstop overridden again: production code is ~88 KB, under the 150 KB ruling, so do NOT split. Rebuild on the same brief and fix the three Check findings: 1. Lane created after launch is writable (adversary). `_git_denies` (leaves.py:4783-4784) only denies other lanes' git dirs that exist under <common>/worktrees/ at launch, while leaves.py:5485-5489 / :5524 grant the whole primary .git (links.common) as a sandbox allowWrite root and --add-dir. A lane B added after A launches has HEAD, index, ORIG_HEAD and logs/HEAD writable to A. Narrow the common-dir grant to what `git commit` in this lane needs (objects/, refs/, logs/, plus this lane's own worktrees/<lane>), so the OS sandbox keeps later lanes out, not only an Edit pattern. Add a red cell: start lane B inside the fake's act, then assert B's git dir is neither in allowWrite nor writable through any granted root. Also add a cell for other-lane denies of lanes present at launch. Make docs/04-do.md:512-513 match what is actually enforced. 2. Pre-launch hold misses `socat` (leaves.py:4642 / :4676, doctor.py:187 / :985). On a Linux host with bwrap but no socat, Do launches and fails only as a counted, retried builder error. Refuse before launch (call count 0) when a sandbox dependency doctor treats as REQUIRED is missing. Reuse doctor's existing dependency check (_SANDBOX_DEPS); do not add a second probe. Add a red cell. 3. Builder-owned `.claude/` output is deleted on a no-patch exit (`_builder_left` / `_SEEDED`, leaves.py:2730 / :4559 / :5765). The exemption is family-blind. Key it on what the driver actually seeded for this Do, so that an unseeded builder's own .claude/diagnostic.txt (and a sandbox=false claude builder's writes under .claude/) survive. Add a red cell. Keep everything else as it is. Re-run the live cell (RealClaudeSandbox) on the final code and paste the full output into build-notes. The human re-runs it at the next sign-off before accepting.
- By / date: Eduard Ralph / 2026-12-05

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
