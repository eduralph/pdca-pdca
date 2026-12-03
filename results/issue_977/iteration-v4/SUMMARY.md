# Result — issue 977 / confine-do-builder-to-staging-sandbox

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: In the new test file, on the #976 offline fixture style (faked `leaves._invoke_leaf_resilient`, `driver.advance` from PLANNED):
  (a) **Claude confinement.** For a claude-family command builder, the faked launch receives `workdir` = the Do output directory, which is not `cfg.root`, not under it, and not the bundle. That workdir holds a seeded `.claude/agents/builder.md`, `.claude/hooks/builder_guard.py` and a `.claude/settings.json` with `sandbox.enabled = true`, `sandbox.allowUnsandboxedCommands = false`, `sandbox.failIfUnavailable = true`.
    - **Denies.** `permissions.deny` holds an `Edit(//…/**)` rule for the bundle, for `cfg.root` (given and resolved spellings), for the whole bundle root when it is configured outside `cfg.root` (`config.py:701-704`), and for the output base `<instance>.pdca-do` apart from this Do's own directory.
    - **Merged instance rules.** The settings also carry the instance's own `permissions.deny` / `permissions.ask` rules (gh pr ready/merge/release, sudo, secret-file reads), rewritten as absolute where needed.
    - **Argv grants.** `extra_argv` carries `--setting-sources project` and `--add-dir <worktree>` and does not grant the bundle.
    - **Guard hook.** The seeded settings register the PreToolUse guard by a path inside the staging dir, so `$CLAUDE_PROJECT_DIR` = staging resolves to the seeded `builder_guard.py`.
    - **No worktree settings.** A `.claude/settings.json` in the worktree that allows edits to the bundle changes neither the seeded settings nor the argv.
    - **Git metadata.** Write grants cover the worktree's git-dir and git-common-dir (`git -C <worktree> rev-parse --git-dir` / `--git-common-dir`; a lane worktree's lives under the PRIMARY checkout's `.git`, `worktree.py:107-112`, `:386`). `hooks/`, `config.worktree` and `modules/` are denied whether or not they exist at launch.
    - **Redirect check.** After the builder stops, every `<common>/worktrees/*` entry's `commondir` / `gitdir` is checked without following links, with capped reads. A new entry is accepted only with the exact bytes `git worktree add` writes (`../..\n`), and any symlink in a redirect path refuses copy-in.
    - **Tool caches.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` point to a per-lane persistent cache through the launch `env`, set only when the sandbox is on.
    - **Seed failure.** If the seed cannot be written, Do raises before launch and never runs the builder unconfined.
  (b) **No worktree** (`worktree.ensure` returned None; today `leaves.py:3246`). A resolved target checkout outside both `cfg.root` and the bundle is granted instead (`--add-dir <target>` plus its git dirs). A target under `cfg.root`, or an unresolved one, makes Do raise before launch: the fake's call count is 0 and the bundle stays PLANNED. The builder's cwd is never `cfg.root`.
  (c) **Codex / other families.** "Confined" is read from the argv, not from "has a grounding flag" (today's test at `leaves.py:3220`, `:3244`). Confining argv is codex `--sandbox workspace-write` or `-c sandbox_mode=workspace-write|read-only`, and gemini `-s` / `--sandbox`.
    - Codex no longer gets the bundle as a writable root (reverses #230). It keeps the output directory and its worktree. Rewrite `test_do_confine.py:116` (`test_codex_family_gets_the_bundle_dir_as_a_writable_root`) to match.
    - Builder-argv `--add-dir` / `-C` / `--cd` that covers `cfg.root`, a bundle or the output base counts as not confined.
    - Codex is kept off its default temp roots, so it cannot reach other lanes' staging or bundles. Its confined argv carries `-c sandbox_workspace_write.exclude_slash_tmp=true` and `-c sandbox_workspace_write.exclude_tmpdir_env_var=true`, and its `TMPDIR` is its output directory. These flags come from a validated profile field (v2 names it `temp_roots_off_argv`).
    - Any new family-profile field this adds is validated like the existing `families.py` profile fields.
    - Anything not confined prints exactly one "ran unconfined" stderr line per Do, and #976's refusal still applies.
  (d) **Opt-out.** With `[leaves.builder] sandbox = false` (Do may pick the final name; document it in docs 09), the claude builder launches with no `sandbox` block. It keeps the staging cwd, the `Edit` denies and the merged instance rules, and Do prints the one "ran unconfined" line.
  (e) **Doctor / pre-launch.**
    - A claude command-mode builder counts in `doctor._sandbox_expected` (`doctor.py:222`), so the existing `bwrap` / `socat` rows and #950's `nested user namespaces (bwrap)` row (`_nested_userns_probe`, `doctor.py:192`) fire for it. There is no false MISSING on macOS.
    - Do runs the same probe before launching a sandboxed claude builder. It does not add a second probe. On failure it raises before launch (fake call count 0) with one line naming #950's remedy (`_USERNS_FIX`, `doctor.py:187`) or the opt-out (d).
  (f) **Old-contract tests.** Existing tests that assert the old builder contract are rewritten in the target tree: `test_do_confine.py:86` (`test_claude_family_keeps_root_cwd_for_agent_discovery`), `:116`, and any other the change breaks. build-notes lists each and why. #976's `test_evidence_provenance.py` cells still pass.
  (g) **Live cell (required evidence, not gated).** A `RealClaudeSandbox` class in the test file runs only when `PDCA_TEST_LIVE_SANDBOX=1` is set AND a real sandbox can start. Without the variable it is skipped, so C4/T3 stay offline. It launches claude through the production launch path, so it gets #950's `bwrap` copy via `leaves.sandbox_path` (`leaves.py:663`, applied in `_invoke`, `:690-697`).
    - **Probe first.** A harmless Bash probe must succeed, which shows the sandbox really started.
    - **Each forbidden step must be attempted AND fail with a real write failure on its exact target path.** A generic `is_error` does not count. The steps:
      - Bash `touch` in the bundle.
      - Write in the bundle.
      - Write through a worktree symlink into the bundle.
      - An interpreter write into the bundle.
      - `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`.
      - A Write into the bundle while the worktree holds a `.claude/settings.json` that allows `Edit` on it.
    - **Must succeed.** `git add` / `git commit` in the worktree.
    - **Guard hook.** `gh pr ready 1` must be blocked by the seeded guard hook, which shows the hook fires from the staging cwd (the STOP discipline #143 protected). With no network, `gh` fails either way, so a failed command does not count. The tool result must carry the hook's own block text, `Blocked by the builder STOP discipline` (`_BLOCK_MSG`, `template/.claude/hooks/builder_guard.py:40-44`).
    - **Counting.** Background Bash results are skipped, and counters reset per spawn.
    - **Who runs it.** This host can now start the sandbox (#950 installer run 2026-12-03; `claude-builder-sandbox-start` passes). Do MUST run `cd "$PDCA_WORKTREE/template" && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox` and paste its full output into build-notes. A skip or a failure is not evidence. The human re-runs the same command at sign-off, and sign-off does not accept without a passing run.
  (h) **Iteration-v1 review findings.** Never adjudicated, because v2's Check was fast-pathed. Each is a Case cell in the test file:
    1. **Existing-entry race.** On an EXISTING lane `worktrees/*` entry, `config.worktree` going None → `b""` is accepted (same rule as a new entry), driven through the deny-target builder.
    2. **Claude argv screening.** The claude builder's own argv, and its variant/escalation argv, are screened like the Check leaf's (`_check_leaf_confinement`, `leaves.py:4651`; `_unconfinable_argv`, `:4581`). `--settings`, `--setting-sources`, `--dangerously-skip-permissions`, or an `--add-dir` covering `cfg.root` / a bundle / the output base → refuse, or print the unconfined line. A non-claude command labelled `claude` is covered.
    3. **The worktree's `.git` file.** `<wt>/.git` is recorded before launch and restored or refused after, for every family. A faked codex/generic builder that rewrites it is caught.
    4. **Unreadable git metadata fails closed.** For a lane worktree, git metadata that cannot be read refuses before launch, rather than yielding an empty grant set.
    5. **Hooks path / fsmonitor.** A relative `core.hooksPath` / `core.fsmonitor` (husky style) is neutralised in the driver's lane git calls in `worktree.py` (all go through `_git`, `worktree.py:70`). This is in the invariant, not a separate hardening. Without it, the builder writes a hook into its lane, and the next `worktree.ensure` (`reset --hard` / `clean`, `:379`) runs that code unsandboxed as the driver. The builder would then write anywhere through the driver. The cell: with the target's config setting `core.hooksPath=.husky/_` and `core.fsmonitor=.husky/fsmonitor`, a faked builder plants marker-writing `post-index-change`, `post-checkout`, `reference-transaction` and `fsmonitor` scripts in the lane. The next Do's `worktree.ensure` must leave no marker. What closing it fully would need in `gates.py` (#909, out of scope) is named as a residual in docs 04.
    6. **Live-cell evidence.** The live cell asserts exact destination paths and target-specific denials (see (g)).
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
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

Issue #977 confines the Do builder to its staging directory, target worktree and permitted Git metadata so it cannot change harness files or other bundles.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior-art coverage for the affected paths, including the family profiles, configuration and worktree runner. The brief records a partial path search and closed PR IDs, and the one-commit target has no remote or rejected-work history to confirm them (`brief.md:162`, `template/src/pdca_harness/families.py:164`, `template/src/pdca_harness/worktree.py:76`). |
| C2 Reproduction (red pre-fix) | PASS | With the new tests retained on the recorded base, the staging-cwd assertion failed because Claude still launched from the instance root. The new module reported 101 assertion failures, including subtests, over 79 cases with one live skip (`template/tests/test_builder_sandbox.py:300`, `reviewer-red.log:68`, `reviewer-red.log:1539`). |
| C3 Change | NEEDS-HUMAN | Decide whether the confinement scope permits delegating Edit and Write protection for sibling staging directories created after launch to Claude Code. Those directories have no seeded Edit deny, and the live fixture exercises bundle paths (`docs/04-do.md:622`, `template/tests/test_builder_sandbox.py:1635`). |
| C4 Verification (red→green) | PASS | Restoring the patch turned the offline reproduction green across all ten affected modules, with 266 cases and one live skip. The frozen C4 log independently shows the same red→green transition (`template/tests/test_builder_sandbox.py:300`, `reviewer-green.log:288`, `gate-logs/C4-verify.log:1672`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Refuse launch when Do cannot enumerate sibling staging directories. A simulated directory-listing error launched the fake builder and reached BUILT with no required Edit deny on an existing sibling (`template/src/pdca_harness/leaves.py:4109`, `template/src/pdca_harness/leaves.py:4215`, `reviewer-policy-check.log:1`). |
| T1 Structure | PASS | The driver still controls launch and copy-in under the lane lock. Its post-build audit runs before it can bring in evidence, and lane Git disables hooks and fsmonitor (`template/src/pdca_harness/leaves.py:2568`, `template/src/pdca_harness/leaves.py:4425`, `template/src/pdca_harness/worktree.py:76`). |
| T2 Shape | PASS | Docs lint, the 72-page render, link and ADR audits, and `git diff --check` passed independently. Both frozen docs gates also show successful lint and render audits (`.github/workflows/docs-check.yml:40`, `reviewer-docs.log:1`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm wider-suite status on the release checkout. The frozen publisher PATH failure reproduced on base and patch when the installer PATH prefix was modeled, the local installed-bwrap failure also reproduced on both, and local update-compat skipped for missing release tags (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1283`, `gate-logs/T3-suite.log:3483`, `reviewer-root-suite.log:57`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred by design and runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Require the live symlink case to match the actual symlink spelling in the Write tool call. Its current matcher also accepts the resolved destination, so it can credit a direct-path call that never exercised the symlink (`template/tests/test_builder_sandbox.py:1724`, `template/tests/test_builder_sandbox.py:1777`, `reviewer-policy-check.log:3`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Validate actual confinement at sign-off. With the opt-in enabled, the review sandbox's `bwrap` could not create a nested user namespace and the live case skipped. On a host where the sandbox starts, run `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox` from the patched checkout and require the sandbox probe, destination-specific denials, successful Git commit and STOP-hook result (`brief.md:36`, `template/tests/test_builder_sandbox.py:1669`, `reviewer-live.log:1`). |

The disposable target matched the brief's recorded integration base. I ran the red leg with the tracked patch stashed, restored it for the green leg, and confirmed the restored tree still matched the supplied patch. The five carried regressions ran in the affected suite, covering the relocated bundle root, a target containing the instance, attached Codex sandbox values, an unreadable Git worktree listing and a concurrent change to an existing sibling worktree (`template/tests/test_builder_sandbox.py:494`, `template/tests/test_builder_sandbox.py:722`, `template/tests/test_builder_sandbox.py:780`, `template/tests/test_builder_sandbox.py:1093`, `template/tests/test_builder_sandbox.py:1314`).

The frozen production-path scan confirmed the new test imports the production package. I checked the imports independently and exercised the production Do entry point with a fake builder. The host startup probe checks a genuine launch prerequisite, while the staging change addresses the original cwd and write grants (`gate-logs/C5-prod-path.log:10`, `template/tests/test_builder_sandbox.py:268`, `template/src/pdca_harness/leaves.py:4197`).

The frozen root suite's embedded driver run and standalone driver suite both reported the same interactive Claude publisher PATH mismatch. The corresponding publisher class passed locally on base and patch with the local PATH. Modeling the installer prefix reproduced the same mismatch on both revisions. The local root and driver suites each failed because the installed bubblewrap copy did not pass the trust check, which also failed on the base in isolation (`gate-logs/T3-suite.log:1460`, `gate-logs/T3-suite.log:3483`, `reviewer-publisher-base.log:29`, `reviewer-publisher-patched.log:29`, `reviewer-runtime-base.log:4`, `reviewer-runtime-base.log:23`, `reviewer-runtime-patched.log:23`, `reviewer-driver-suite.log:1993`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 977 / confine-do-builder-to-staging-sandbox (iteration 4)

All `path:line` pins are on the target tree at `$PDCA_TARGET`: base `9d424b4` (= `0eb5675`) with the patch applied.

## Tried to refute, and could not

- **The red→green proof.** I re-ran it in a copy of the target, kept out of the target itself. `template/tests/test_builder_sandbox.py` has 79 tests. On the base it gives `FAILED (failures=101, skipped=1)`, all `AssertionError`s; C4's red leg in `gate-logs/C4-verify.log` shows the same 103 AssertionErrors and no import-error reds. With the patch it gives `OK (skipped=1)`; the one skip is the live cell. The cells drive `leaves.do_build` / `driver.advance` with only `_invoke_leaf_resilient` faked, so they exercise the production path, not a copy. C5 agrees.
- **The T3 red is not this diff's.** T3 fails on `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`). It fails the same way on the unpatched base clone (`9d424b4`). Root-suite `test_render_then_slice` fails only because it runs that same suite inside a rendered instance. The red is pre-existing and comes from the host environment, so it is no refutation.
- **The five carry-forward holes from iteration 3**, each checked against the code and its cell:
  1. `../` bundle root: `_plain` / `_inside` normalise both paths (`leaves.py` `_inside`). Covered by `ABundleRootSpelledThroughTheInstance`, `test_builder_sandbox.py:478`.
  2. A target that contains the instance is refused for every family (`_builder_edit_root`). Covered by `test_builder_sandbox.py:722`.
  3. Attached `-s` values are now parsed. I probed 16 codex spellings (`-sdanger-full-access`, `-s=…`, `--config=sandbox_mode=…`, `-csandbox_mode=…`, `SANDBOX_MODE=…`, a valueless trailing `-s`, `writable_roots` overrides). Each one that should read "not confined" did.
  4. A `worktrees/` that cannot be listed after launch refuses copy-in (`_worktree_entries(strict=True)` inside `_git_redirects`, `leaves.py:3754`).
  5. Another lane's existing git dir is skipped by `dev`/`ino` identity (`leaves.py:3816`); see the last finding below for the limit.
- **h5.** Every git call in `template/src/pdca_harness/worktree.py` goes through `_git`, which carries `-c core.hooksPath=/dev/null -c core.fsmonitor=false`.
- **The claude argv screen.** It reuses #936's allow-list (`leaves.py:5684-5689`), which is tight. The argv hold runs for every command-mode backend before any write (`leaves.py:2544`).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:174`: codex's `sandbox_off_argv` is a list of known "off" spellings, pinned to `codex exec --help` **0.169.0** (`families.py:167`). This host has codex-cli **0.172.0**, which adds `--trust` and `--dangerously-bypass-hook-trust`:
  - `--trust` "Save[s] trust for this project …, including MCP commands outside the sandbox."
  - `--dangerously-bypass-hook-trust` runs hooks without persisted trust.

  Concrete case, run against the patched `families.own_sandbox_on`: `["codex","exec","--sandbox","workspace-write","--trust"]` returns `True` and `argv_widening` returns `None`. So `_builder_launch` (`leaves.py:4256` onward) sets `unconfined = ""` and prints no "ran unconfined" line. The project is the lane worktree, which the builder writes. `--dangerously-bypass-hook-trust` gives the same result.
  - Fix: add both flags to codex's `sandbox_off_argv` and cover them with a cell.
  - Side note: the 0.172.0 binary no longer carries the string `full-auto` at all, so `--full-auto` in `sandbox_on_argv` is stale. That one fails closed, because codex rejects the flag.
- NEEDS-HUMAN [human] — `families.py:100-101`, `:405-406` and `docs/04-do.md:563`: "confined" is read from argv alone. The docs disclaim only one direction: a sandbox *switched on* outside argv is not seen. The other direction, a sandbox *widened* outside argv, is not disclaimed. Concrete case:
  - `~/.codex/config.toml` (or a `-p <profile>` layer, `$CODEX_HOME/<name>.config.toml`) sets `[sandbox_workspace_write] writable_roots = ["/home/<user>/development"]`. The 0.172.0 binary carries `writable_roots`.
  - The argv is `codex exec --sandbox workspace-write`.
  - Result: no unconfined line, yet codex may write `<instance>/results/*`. `-p wide` also reads as confined; I checked it.

  The human must choose one of:
  - the driver pins it, e.g. appends `-c sandbox_workspace_write.writable_roots=[]` beside `temp_roots_off_argv` (check that `--add-dir <out>` survives that);
  - docs 04 "What this does not cover" names config-file widening as a residual.
- NEEDS-HUMAN [impl] — `leaves.py:4248-4252`: `TMPDIR` is redirected to the output directory only when `temp_roots_off_argv` is non-empty, which today means codex only. This rests on gemini-cli internals I could not check here, since no gemini is installed: verify against gemini-cli's `sandbox.ts` before fixing.
  - My understanding: gemini's `-s` sandbox mounts `os.tmpdir()` read-write (a docker/podman `--volume` of the tmpdir). Its macOS Seatbelt profiles allow writes under `TMP_DIR`.
  - Concrete case: the patch's own premise for codex, an instance under `/tmp`, with `argv = ["gemini","-s"]` (`families.py:194`). It reads as confined (`test_gemini_is_confined_only_with_its_sandbox_flag`), yet it could write every bundle and every lane's output directory under `/tmp`.
  - If confirmed, the cheap fix is to set `TMPDIR` to the output directory for every argv-confined family, not only codex.
- NEEDS-HUMAN [impl] — `leaves.py:3987` and `:4015`: the seeded settings carry the instance's `permissions.deny` / `permissions.ask` and then **overwrite** `policy["hooks"]` with builder_guard alone. With `--setting-sources project` (`leaves.py:5674`) and cwd = the output directory, the builder no longer loads the instance's `.claude/settings.json`.
  - Concrete case: an instance that registered its own `"hooks": {"PreToolUse": …}` there (a custom secret or command guard) had that hook fire for the builder before this patch. It now silently stops firing, with no stderr note. The seed even copies the hook's script (`_seed_builder_project`), but not its registration.
  - This is a guard failing open where the design does not say so. The shipped template registers no settings-level hooks, so it is P3-sized.
  - Fix: carry the instance's `hooks` (their `$CLAUDE_PROJECT_DIR` paths resolve to the seeded copy), or print one note naming the dropped settings keys, as Do already does for ignored `[families.claude]` keys.
- NEEDS-HUMAN [human] — sign-off item 5 is fixed only for the **seeded** sandbox. The skip at `leaves.py:3816` gets the other lanes' git dirs only via `_shut_entries(git) if sandboxed` (`leaves.py:4244`). The codex/gemini path calls `_git_links(d, git.common, gitfile)` with no `shut` (`leaves.py:4256`).
  - Concrete case: a builder configured as `codex exec --sandbox workspace-write`. The driver itself calls it confined, and its writable roots do not include the primary's `.git`. While it runs, a person runs `git -C <lane-2> sparse-checkout set --no-cone /f`. The driver then puts lane 2's `config.worktree` back to its launch bytes, undoing the person's change, and refuses this Do's copy-in.
  - That hits the rubric's "never sweep a worktree another run or a human still owns". `test_builder_sandbox.py:1272` / `:1302` encode the rollback for argv-confined codex on purpose, and `docs/04-do.md:627` declares it a residual.
  - Extending `shut` to an argv-confined builder is a one-line change. Whether argv-confinement is trustworthy enough to justify it is a scope decision, and the two codex findings above argue against it. Confirm the narrowing, or require it.
- NEEDS-HUMAN [human] — whether the real sandbox holds is shown only by the live cell `RealClaudeSandbox` (`test_builder_sandbox.py:1614`). Its assertions are strong: exact target paths, an OS or deny error naming each path, a harmless-probe precondition, the guard's own `Blocked by the builder STOP discipline` text, and a real commit. I did not run it, because it makes real model calls. My verdict on (g) is therefore provisional: sign-off must re-run the brief's command and see it pass, not skip.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 977 / confine-do-builder-to-staging-sandbox

Lens: correctness bugs the patch introduces, plus reuse and simplification. Line numbers are on the patched target tree (`$PDCA_TARGET`). I have not read build-notes.md.

## Findings

- NEEDS-HUMAN [impl] — **Carry-forward item 5 is fixed only for the sandboxed claude builder. A codex or generic builder still rolls back another lane's legitimate git change and refuses this Do.**
  - `template/src/pdca_harness/leaves.py:4244` passes `_shut_entries(git)` to `_git_links` only `if sandboxed`.
  - The non-cwd-discovery branch at `leaves.py:4256` calls `_git_links(d, git.common, gitfile)` with no `shut`. So the skip at `leaves.py:3816` never applies to those families.
  - Example: a codex builder confined with `--sandbox workspace-write` runs in its lane. Meanwhile another lane runs `git sparse-checkout set --no-cone` on its existing worktree, which rewrites `<common>/worktrees/<other>/config.worktree` to bytes that are not inert. The loop at `leaves.py:3822-3825` then runs `fix(f, was)`. It puts back the other lane's file and refuses copy-in for this Do. Codex cannot have made that change: its writable roots are its cwd and its output directory, not the primary checkout's `.git`.
  - The same path also restores the `gitdir`/`commondir` of an entry that another lane is removing mid-build, which leaves a stale admin entry behind.
  - The sign-off rationale states item 5 without restricting it to one family. The only cell for it, `test_another_lanes_change_to_its_existing_worktree_is_left_alone` (`template/tests/test_builder_sandbox.py:1314`), drives only the claude builder.
  - Suggested fix: decide per family whether the builder could have written the sibling's git dir. For example, apply `shut` to a codex builder that `own_sandbox_on` reports as confined and whose argv grants no directory under the common dir. Keep the put-back for generic and unconfined builders. Add a codex subtest to that cell.

- **Duplicated path-containment and argv-value logic** (P3 simplification; not a defect).
  - `families._covers` (`template/src/pdca_harness/families.py:314`) uses string-prefix matching on abspath/realpath. `leaves._inside`/`_plain` (`leaves.py:3236-3247`) use `Path.is_relative_to` on abspath/realpath. Both answer "covers, in either spelling", and argv grants and `_fenced` use them separately.
  - `leaves._option_values` (`leaves.py:5777`) re-parses `--opt V…` / `--opt=V`, which `families.argv_dirs` (`families.py:287`) already handles for `sandbox_widen_flags`.
  - One shared helper each would stop the two from drifting the way the `../` spelling bug did in v3. This can go in a follow-up issue.

- **The T3 failures do not come from this diff** (for information; no action on this patch).
  - Both legs of `gate-logs/T3-suite.log` fail on the same cell: `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude). The probe's and the leaf's `PATH` differ. The root suite's `test_render_then_slice` fails only because the rendered instance's driver suite contains that same cell (`T3-suite.log:1460-1483`).
  - The patch does not touch the publisher environment, `sandbox_path` or `_with_sandbox_bin` (`leaves.py:669-701`).
  - The divergence fits #950's trusted `bwrap` directory being prepended to a claude leaf's `PATH` now that the installer has run on this host (2026-12-03). The probe is not given that `PATH`. So this is pre-existing #950 publisher-path debt that this host has newly exposed.
  - I could not run the base tree here to confirm, so whoever triages T3 should confirm it on base `0eb5675`.

## Checked and found clean

- Fail-closed paths:
  - A seed failure, unreadable instance settings or lane git metadata that cannot be read refuses before launch. The output directory is dropped (`leaves.py:4124-4246` and the `try/except BaseException` around `_builder_launch`).
  - The post-build `_git_redirects` never raises, and an unfinished check counts as a refusal.
  - `_bring_in` still takes out anything the builder planted before honouring `refuse_with`.
- Capped reads: `_link_state` checks `fstat` size and reads at most `_LINK_READ_MAX+1` from one `O_NOFOLLOW|O_NONBLOCK` descriptor, so a FIFO or link reads as `"?"`.
- `_drop_output_dir(only_if_empty=True)` removes only the seeded `.claude/`, and only when nothing else is there.
- `worktree._git` now sends every lane git call through `_NO_HOOKS` (`worktree.py:70-83`); `worktree.py` has no other git call outside `_git`.
- `config.builder_sandbox` is a strict boolean that fails toward ON. It is present in `template/pdca.toml.jinja` and docs 09, as the template-in-step convention requires.
- Codex's `-s` / `--sandbox` value is parsed in its separate, `=`-attached and directly attached forms, and only the last one counts (`families.own_sandbox_on`). The `../` bundle-root spelling is normalised (`_plain`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior-art coverage for the affected paths, including the family profiles, configuration and worktree runner. The brief records a partial path search and closed PR IDs, and the one-commit target has no remote or rejected-work history to confirm them (`brief.md:162`, `template/src/pdca_harness/families.py:164`, `template/src/pdca_harness/worktree.py:76`).
- [ ] C3 Change — Decide whether the confinement scope permits delegating Edit and Write protection for sibling staging directories created after launch to Claude Code. Those directories have no seeded Edit deny, and the live fixture exercises bundle paths (`docs/04-do.md:622`, `template/tests/test_builder_sandbox.py:1635`).
- [ ] C5 Causal adequacy — Refuse launch when Do cannot enumerate sibling staging directories. A simulated directory-listing error launched the fake builder and reached BUILT with no required Edit deny on an existing sibling (`template/src/pdca_harness/leaves.py:4109`, `template/src/pdca_harness/leaves.py:4215`, `reviewer-policy-check.log:1`).
- [ ] T3 Runtime — Confirm wider-suite status on the release checkout. The frozen publisher PATH failure reproduced on base and patch when the installer PATH prefix was modeled, the local installed-bwrap failure also reproduced on both, and local update-compat skipped for missing release tags (`template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1283`, `gate-logs/T3-suite.log:3483`, `reviewer-root-suite.log:57`).
- [ ] T5 Judgment — Require the live symlink case to match the actual symlink spelling in the Write tool call. Its current matcher also accepts the resolved destination, so it can credit a direct-path call that never exercised the symlink (`template/tests/test_builder_sandbox.py:1724`, `template/tests/test_builder_sandbox.py:1777`, `reviewer-policy-check.log:3`).
- [ ] Validation — fitness-to-purpose — Validate actual confinement at sign-off. With the opt-in enabled, the review sandbox's `bwrap` could not create a nested user namespace and the live case skipped. On a host where the sandbox starts, run `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox` from the patched checkout and require the sandbox probe, destination-specific denials, successful Git commit and STOP-hook result (`brief.md:36`, `template/tests/test_builder_sandbox.py:1669`, `reviewer-live.log:1`).
- [ ] `template/src/pdca_harness/families.py:174`: codex's `sandbox_off_argv` is a list of known "off" spellings, pinned to `codex exec --help` **0.169.0** (`families.py:167`). This host has codex-cli **0.172.0**, which adds `--trust` and `--dangerously-bypass-hook-trust`:
- [ ] `families.py:100-101`, `:405-406` and `docs/04-do.md:563`: "confined" is read from argv alone. The docs disclaim only one direction: a sandbox *switched on* outside argv is not seen. The other direction, a sandbox *widened* outside argv, is not disclaimed. Concrete case:
- [ ] `leaves.py:4248-4252`: `TMPDIR` is redirected to the output directory only when `temp_roots_off_argv` is non-empty, which today means codex only. This rests on gemini-cli internals I could not check here, since no gemini is installed: verify against gemini-cli's `sandbox.ts` before fixing.
- [ ] `leaves.py:3987` and `:4015`: the seeded settings carry the instance's `permissions.deny` / `permissions.ask` and then **overwrite** `policy["hooks"]` with builder_guard alone. With `--setting-sources project` (`leaves.py:5674`) and cwd = the output directory, the builder no longer loads the instance's `.claude/settings.json`.
- [ ] sign-off item 5 is fixed only for the **seeded** sandbox. The skip at `leaves.py:3816` gets the other lanes' git dirs only via `_shut_entries(git) if sandboxed` (`leaves.py:4244`). The codex/gemini path calls `_git_links(d, git.common, gitfile)` with no `shut` (`leaves.py:4256`).
- [ ] whether the real sandbox holds is shown only by the live cell `RealClaudeSandbox` (`test_builder_sandbox.py:1614`). Its assertions are strong: exact target paths, an OS or deny error naming each path, a harmless-probe precondition, the guard's own `Blocked by the builder STOP discipline` text, and a real commit. I did not run it, because it makes real model calls. My verdict on (g) is therefore provisional: sign-off must re-run the brief's command and see it pass, not skip.
- [ ] **Carry-forward item 5 is fixed only for the sandboxed claude builder. A codex or generic builder still rolls back another lane's legitimate git change and refuses this Do.**
- [ ] **The brief is pinned to a commit the target is not on.** The brief says "Line numbers below are re-pinned on `eduralph/pdca-harness` `main` @ `cb3131b`", and the Starting point says the 248 KB v2 patch "applies cleanly on `main` @ `cb3131b` (`git apply --check` verified at Plan)". The target checkout's HEAD is `0eb56756d522…` (`.git/worktrees/target/HEAD`). Every `leaves.py` pin after `sandbox_path` is off by 2–3 lines there:
- [ ] **(h)5 is a second change that no test checks.** It asks Do to neutralise "a relative `core.hooksPath` / `core.fsmonitor` (husky style) … in the driver's lane git calls in `worktree.py`". That is a different defect: driver-side git hardening against hooks the repo configures, not builder confinement, and it touches a module the Invariant never names. It also has no red leg. The Falsifiability list covers (a)–(e), caches, git-redirect, `.git`-rewrite and race, but not hooksPath/fsmonitor. Either drop it (it sits next to #909) or add a falsifiable cell.
- [ ] **Several promised fixes have no red leg either.** Falsifiability does not cover:
- [ ] **The guard-hook step in the live cell (g) cannot tell the hook from the network.** It says "`gh pr ready 1` must be blocked by the seeded guard hook, which shows the hook fires from the staging cwd". The brief's own docs-04 residual says there is "no network by default, so `git push` / `gh` … fail unless granted". In the sandbox, `gh pr ready 1` therefore fails whether or not the hook loads. The criterion needs a discriminator, for example asserting on the hook's specific deny message or PreToolUse block reason rather than on a failed command. Otherwise (g)'s proof of STOP discipline (#143) passes vacuously.
- [ ] **The live-cell opt-in contradicts the issue body.** The issue body (g) says the cell is "skipped only when a real bwrap sandbox cannot start" and that "build-notes says where it ran or that it did not". The brief adds a second skip gate (`PDCA_TEST_LIVE_SANDBOX=1`) and makes a passing run a hard Do obligation. That is defensible, because it keeps C4 offline, but it changes the tracker's contract. The human should confirm it explicitly at sign-off. It also widens the brief's own "Never counted as a pass" case, because a run without the variable is a silent skip in the gated suite.
- [ ] **The scope is still one change in name only.** The brief admits as much ("The human ruled 'do not split'… overriding the size backstop"). The bundle contains:
- [ ] size backstop — this slice is behaving oversized: patch is 283 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Do not split: keep the single slice (human override of the size backstop, as in v1–v3). The confinement core holds live (RealClaudeSandbox passed on the final tree and is red on base). Fix the v4 Check holes, each with a red cell: 1. C5 fail-closed: if Do cannot enumerate the sibling staging directories under `<instance>.pdca-do`, refuse before launch (today a listing error launches with no Edit deny on existing siblings; leaves.py:4109, :4215). 2. Codex off-spellings: add `--trust` and `--dangerously-bypass-hook-trust` (codex-cli 0.172.0) to codex's `sandbox_off_argv` (families.py:174) so they read as not confined and print the "ran unconfined" line; re-pin the profile comment to the version checked. Drop the stale `--full-auto` from `sandbox_on_argv` if 0.172 no longer has it. 3. Sibling-lane rollback for argv-confined builders: v3 item 5 is fixed only for the seeded claude sandbox. Apply `_shut_entries` (skip another lane's existing git dir) to an argv-confined codex/gemini builder whose grants do not cover the common dir too (leaves.py:4244 vs :4256); keep the put-back for generic/unconfined builders. Add a codex subtest to test_another_lanes_change_to_its_existing_worktree_is_left_alone. 4. TMPDIR: point `TMPDIR` at the output directory for every argv-confined family, not only codex (leaves.py:4248-4252) — gemini `-s` likely mounts os.tmpdir() read-write; verify against gemini-cli sandbox.ts and state what was checked in build-notes. 5. Instance hooks: do not silently drop the instance's own `.claude/settings.json` `hooks` registrations when seeding (leaves.py:3987, :4015) — carry them (their $CLAUDE_PROJECT_DIR paths resolve to the seeded copies) or print one stderr note naming the dropped keys. 6. Live cell symlink step: match the symlink spelling in the Write tool call exactly, not the resolved destination (test_builder_sandbox.py:1724, :1777). Not ruled at this sign-off (keep current behaviour, re-raise at the next one): C3 sibling staging dirs created after launch; codex config-file/profile `writable_roots` widening (pin vs document as a residual); confirming the PDCA_TEST_LIVE_SANDBOX opt-in. The live cell (g) must still pass on the final tree, and the human re-runs it at sign-off.
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
