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

Review #977’s change to confine Do builders to their staging directory, the target worktree, and required Git metadata so they cannot write into harness bundles.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Reaffirm the single-cycle scope and confirm the affected-path prior-art search — the brief records selected merged and rejected work, while the review target has one synthetic commit and no remote history to verify coverage of all changed paths (`brief.md:162`, `brief.md:190`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the Claude staging test failed at its cwd assertion because the builder launched from the instance root (`template/tests/test_builder_sandbox.py:304`, `gate-logs/C4-verify.log:683`). |
| C3 Change | PASS | The patch acts on the normal Do launch and copy-in path, preserves deterministic control of the bundle transition, and ships the opt-out configuration with the template (`template/src/pdca_harness/driver.py:75`, `template/src/pdca_harness/leaves.py:4374`, `template/pdca.toml.jinja:516`). |
| C4 Verification (red→green) | PASS | Independently ran the same ten offline modules with the production patch stashed and restored. The red leg had 83 assertion failures, and the green leg had 253 passes and one live skip (`review-red.log:1491`, `review-green.log:278`, `gate-logs/C4-verify.log:1441`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the Git metadata audit fail closed on an unreadable directory — forcing enumeration to raise after launch still let Do copy in the patch and reach BUILT (`template/src/pdca_harness/leaves.py:3472`, `template/src/pdca_harness/leaves.py:3733`, `template/src/pdca_harness/leaves.py:4374`). |
| T1 Structure | PASS | The supplied patch passed a reverse-apply check on the reviewed target, all 15 changed Python files compile, and the new sandbox setting is represented in the shipped template (`template/src/pdca_harness/config.py:692`, `template/pdca.toml.jinja:516`). |
| T2 Shape | PASS | Docs lint, the 72-page render and internal-link audit, and the repository’s relative-link and ADR checks passed locally (`.github/workflows/docs-check.yml:41`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:13`). |
| T3 Runtime | NEEDS-HUMAN | Account for the pre-existing frozen publisher PATH failure and obtain a clean full-suite result on a suitably provisioned host — the local suites instead failed the installed-bwrap trust check on both base and patch, and update compatibility skipped because the snapshot has no release tags (`gate-logs/T3-suite.log:1460`, `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1287`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve legitimate Git changes in a worktree owned by another lane or user — a real sparse-checkout update to an existing sibling was rolled back and this Do was refused (`template/src/pdca_harness/leaves.py:2568`, `template/src/pdca_harness/leaves.py:3743`, `template/tests/test_builder_sandbox.py:1037`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the offline opt-in and obtain a passing live run before sign-off — this host’s bwrap could not create a user namespace, so the real Claude cell skipped and the offline evidence reaches only the launch configuration and driver behavior (`brief.md:48`, `brief.md:188`, `template/tests/test_builder_sandbox.py:1412`, `review-live.log:1`). |

Both Git findings were reproduced with the patch applied and a faked builder launch. For C5, forcing the worktree metadata scan to raise `PermissionError` on both post-launch reads yielded one invocation, no exception, and a copied `patch.diff`. The production import scan passed independently, and the pre-launch host probe covers a required runtime dependency. The confinement change addresses writable scope directly (`template/tests/test_builder_sandbox.py:63`, `gate-logs/C5-prod-path.log:10`, `template/src/pdca_harness/leaves.py:4114`).

For T5, Git changed an already-existing sibling from cone to non-cone sparse-checkout while Do was active. Do restored the sibling’s old `config.worktree` bytes and left the bundle PLANNED. The existing sparse fixture exercises only a sibling created during the build. The current lane lock does not establish ownership of an existing sibling’s config (`template/tests/test_builder_sandbox.py:1044`, `template/src/pdca_harness/leaves.py:3710`).

The frozen T3 log shows the same publisher PATH assertion in the rendered child and standalone suite (`gate-logs/T3-suite.log:1460`, `gate-logs/T3-suite.log:3483`). It passes locally on both trees with the ambient PATH. Injecting only a stand-in for the trusted bwrap directory reproduced the identical PATH assertion on both trees. The local installed-bwrap failure also reproduced on the stashed base (`review-publisher-path-base.log:18`, `review-publisher-path-patched.log:18`, `review-installed-base.log:10`, `review-driver-suite.log:1993`).

For live sign-off, run the following from the patched harness checkout on a host where the nested-user-namespace probe passes. Expect the harmless Bash probe and worktree commit to succeed, each prohibited write to show its target-specific denial, and the hook to report `Blocked by the builder STOP discipline` (`docs/04-do.md:561`, `template/tests/test_builder_sandbox.py:1532`).

```bash
cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src \
  python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox
```

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 977 (confine-do-builder-to-staging-sandbox)

Scope: `patch.diff` as applied on the target (`b943c1e` = base `0eb5675` + working-tree patch), `brief.md`, `check-gates.json`, `gate-logs/`. All probes ran on a scratch copy of the patched `template/` with the repo's own `_Lane` / `_Fake` fixtures (`template/tests/test_builder_sandbox.py:175-293`), with `TMPDIR` set inside this sandbox. No real Claude calls.

## Refutations that landed

- NEEDS-HUMAN [impl] — **A `../` bundle root drops out of the guard set, so another bundle can be granted by argv and no unconfined line is printed** (P2; violates brief (a) "the whole bundle root when it is configured outside `cfg.root`" and (c) "`--add-dir` covering … a bundle … counts as not confined"). `config.py:721` / `:724` builds `root / "../bundles"` without normalising it. `_inside` (`template/src/pdca_harness/leaves.py:3236`) compares the unnormalised `Path.absolute()` spelling with `is_relative_to`, which is purely lexical, so `/x/instance/../bundles` reads as inside `/x/instance`. `_guarded` (`leaves.py:3246`) then omits the "bundle root" entry, and so does `_builder_fence` (`leaves.py:4009`). I reproduced three effects with `bundle_root = root / "../bundles"`:
  1. The seeded policy has no `Edit(//…/bundles/**)` rule and no `denyWrite` entry for the bundle root. Only this bundle is denied.
  2. A claude builder with argv `claude -p --add-dir <bundle_root>/issue_OTHER` is **launched**. With an absolute bundle root it is refused (`DoRefused`).
  3. A codex builder `codex exec --sandbox workspace-write --add-dir <bundle_root>/issue_OTHER` launches with **no "ran unconfined" line**. With an absolute bundle root it prints one.

  The existing cell `test_a_relocated_bundle_root_is_denied_whole` (`tests/test_builder_sandbox.py:461-469`) only uses an absolute `self.tmp / "bundles"`, so it passes without exercising this spelling. Fix: normalise both sides in `_inside` (`os.path.abspath` / `resolve`), or resolve `bundle_root` in `config.py`. Add a cell for the `../` spelling.

- NEEDS-HUMAN [impl] — **For claude only, a target checkout that contains the instance is granted whole, so Bash can write `<instance>.pdca-do/` and another Do's output directory** (P2/P3). This contradicts `docs/04-do.md:608-609`, which says such a directory is unreachable: "its Bash cannot write there (the sandbox lets Bash write only what it grants)".
  - `_builder_edit_root` refuses a tree that *contains* a guarded path only for non-cwd-discovery families (`leaves.py:3277`). Codex is refused here; claude is not.
  - With `worktree = false`, or when `worktree.ensure` falls back to None, and the instance at `<checkout>/pdca-instance`, the claude builder launches with `--add-dir <checkout>` and `allowWrite` containing `<checkout>` (`leaves.py:4134`, `:4148`). That grant covers the output base `<checkout>/pdca-instance.pdca-do`.
  - Reproduced: an output directory made there after launch (another lane's Do) is in no `denyWrite` entry and no `Edit` deny. `_output_siblings` only lists entries that exist at launch. It is also inside a working directory, so under `acceptEdits` the Edit/Write tools get it as well. A builder could therefore plant `patch.diff` in another lane's staging directory, and that lane's copy-in would bring it in.

  The brief's own (h)2 screen refuses a builder-argv `--add-dir` that covers `cfg.root`, yet the driver issues one itself in this layout. `WithNoWorktree` (`tests/test_builder_sandbox.py:647-675`) covers a target outside the instance and one under it, never one that contains it. Fix: refuse when the edit root contains `_output_base(cfg)` / `cfg.root` for claude too, or deny the output base apart from this Do's own entries.

- NEEDS-HUMAN [impl] — **Pre-launch refusals added by this patch come after Do's first bundle write and after the lane reset** (P3; rubric "Partial state on failure: validate … before the first write"). The ordering in `_do_build_command` is:
  1. `_record_loop_attempt` (`leaves.py:4248`)
  2. `_git_hold_before_do` (`:4253`)
  3. `worktree.ensure` (`:4258`)
  4. the host-probe refusal (`:4114`)

  Reproduced: three runs on a host whose #950 probe fails (`NO_USERNS`) each raise `DoRefused` with no launch. Each still runs `worktree.ensure` once, and together they leave `loop-telemetry.json` with `attempts: 3, iterations_to_pass: 3`, which is the go/no-go metric. A stuck `commondir` hold inflates it in the same way. The patch already applies the right principle to `_builder_argv_hold` ("refused before the lane is reset or an attempt counted", `leaves.py:2542-2544`). The host probe depends only on host and config and can be hoisted next to it, and `_git_hold_before_do` can move above `_record_loop_attempt`. A follow-up issue number would settle this under the rubric's P3 rule.

## Needs a human

- NEEDS-HUMAN [human] — **The only proof that the real sandbox stops a write is the live cell, and no gate ran it.** In the C4 green leg, `test_builder_sandbox` reports `OK (skipped=1)` (`gate-logs/C4-verify.log:25-27`); the skipped test is `RealClaudeSandbox`. Every gated cell asserts the *shape* of the seeded JSON (`allowWrite` / `denyWrite` / `Edit` rules), not that bwrap or Claude Code enforces it. build-notes are withheld from me, so I cannot see whether Do pasted a passing run as brief (g) requires. The sign-off re-run (`cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox`) is the deciding evidence. It also does not cover the two holes above: its steps target only this Do's own bundle, with an in-instance bundle root and a sibling target. I did not run it myself because it makes real Claude calls; the verdict on real enforcement stays provisional.

## Attempted and could not refute

- **Red→green.** The C4 red leg fails 83 assertions in the new file (`gate-logs/C4-verify.log:115-607`). They are AssertionErrors, not ImportErrors, as the brief requires. The only new cells that do not go red are the skipped live cell and the two `TheLiveCellIsOptIn` cells, which test the file's own opt-in gate. They drive production through `leaves.do_build` with only `_invoke_leaf_resilient` faked, not through a copy.
- **T3 red is not this diff's.** On a clean export of the unpatched base (`git archive HEAD`), `tests.test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails identically (`['PATH'] != []`). The root-suite `test_render_then_slice` failure is the same test inside the rendered copy (`gate-logs/T3-suite.log:1460-1489`). It is a pre-existing, host-dependent red (PATH differs on this host), not a regression.
- **Bypass paths.** The builder has a single launch path (`do_build` → `_do_build_command`), so nothing reaches the builder around `_builder_launch`. Every git call in `worktree.py` goes through `_git` with `_NO_HOOKS` (`worktree.py:79-82`; calls at `:259-587`).
- **Codex argv tricks.** All of these read as unconfined: `-c sandbox_mode="danger-full-access"` beside `--full-auto`, `--sandbox=danger-full-access`, and `-C` / `--cd` / `--add-dir` covering the instance (`families.py` `own_sandbox_on` / `argv_widening`).
- **Claude argv tricks.** `--settings`, `--setting-sources`, `--permission-mode bypassPermissions`, `--mcp-config`, wrappers, `npx`, and covering `--add-dir` (including `=` and multi-value forms) are all refused before launch with an absolute bundle root.
- **Other paths.** `[publisher.checkouts]` paths are `.resolve()`d (`publish.py:649-650`), so the `..` lexical bug above does not reach target or worktree paths.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 977 (confine-do-builder-to-staging-sandbox)

Lens: correctness bugs introduced by the patch, plus reuse, simplification and efficiency.
All line numbers refer to the patched target at `$PDCA_TARGET`. I ran `tests.test_builder_sandbox`,
`tests.test_do_confine` and `tests.test_evidence_provenance` on a copy of the patched tree:
118 tests, OK, 1 skipped (the live cell, which needs `PDCA_TEST_LIVE_SANDBOX`).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:355` (`own_sandbox_on`), with the
  codex `sandbox_off_argv` at `families.py:171`: the codex sandbox is judged by exact spellings,
  so an attached short-option value slips through. I checked it: `own_sandbox_on(codex, ["codex",
  "exec", "--sandbox", "workspace-write", "-sdanger-full-access"])` returns **True**, so Do counts
  the builder as confined. Codex uses clap, which takes `-sVALUE` and `-s=VALUE` and lets the last
  value win, so that builder really runs with no sandbox. Do then prints no "ran unconfined" line,
  which breaks (c)'s "anything not confined prints exactly one line" and the fail-closed rule.
  `argv_dirs` (`families.py:308`) already handles the attached `-Cv` / `-C=v` forms for
  `sandbox_widen_flags`, so the on/off check is inconsistent with its sibling. Suggested fix:
  parse the value that `-s` / `--sandbox` takes (separate, `=`-attached or directly attached)
  and judge the **last** one, rather than matching spellings. Then add a cell for
  `-sdanger-full-access` and `-s=danger-full-access`.

- `template/src/pdca_harness/leaves.py:4248` vs `:4253` / `:4272`: `_record_loop_attempt` runs
  before the new pre-launch refusals. Those are `_git_hold_before_do`, `_builder_edit_root`'s
  no-worktree refusal, and `_builder_launch`'s seed, probe, argv and git-metadata refusals. So
  every refused Do still adds an entry to `loop-telemetry.json` and raises
  `iterations_to_pass`. On a host where the probe always fails, or with a stuck `commondir`, the
  count grows on each run even though no builder ever launched. `_builder_argv_hold` in `do_build`
  (`leaves.py:2544`) was placed early to avoid exactly this ("before … an attempt counted"). The
  only effect is telemetry: `attempt_no` counts `iteration-v*` archives, so escalation is not
  affected. Rated P3 (not tagged NEEDS-HUMAN): either move `_record_loop_attempt` below
  `_builder_launch`, or answer this with a follow-up issue.

- T3 `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`, `gate-logs/T3-suite.log:1460`), and the rendered copy of the same test in
  `test_render_and_run`, are **not caused by this diff**. I ran that class on a clean
  `git archive` of the pre-fix base (`d95d9ae` = `0eb5675`) and got the same failure. The patch
  touches neither the publisher nor `sandbox_path`. The likely cause is the host's #950 installer
  copy now coming first on the leaf `PATH`. This is not a finding against #977; it needs its own
  issue reference.

## Reuse and simplification

Nothing to raise. The patch reuses the existing helpers rather than copying them:
`_unconfinable_argv` (given a `list_options` parameter), `_seed_sandbox_settings(confined=True)`,
`_spellings` / `_rule_path` (the same way the Plan and Check seeds use them),
`doctor._nested_userns_probe` / `_USERNS_FIX` (no second probe), and `_refuse`. The
`_unconfinable_builder_argv` check in `_builder_launch` repeats `_builder_argv_hold`, but on
purpose: the second run reads the real output directory and also produces the opt-out's
unconfined line.

Apart from the two items above, I found no correctness defects in the reviewed surfaces. Those
were:
- `_link_state`: capped read through a single `O_NOFOLLOW` descriptor.
- `_put_back`: replaces by rename.
- `_git_redirects` / `_git_links`: the inert-`config.worktree` handling.
- `_make_git_deny_targets`: tolerates a race with another lane.
- `worktree._git`: `_NO_HOOKS` (every git call in `worktree.py` goes through it).
- `_drop_output_dir`: treats a directory holding only the seeded `.claude/` as empty.
- The `finally` around the builder launch: `_after_builder` runs exactly once per Do.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Reaffirm the single-cycle scope and confirm the affected-path prior-art search — the brief records selected merged and rejected work, while the review target has one synthetic commit and no remote history to verify coverage of all changed paths (`brief.md:162`, `brief.md:190`).
- [ ] C5 Causal adequacy — Make the Git metadata audit fail closed on an unreadable directory — forcing enumeration to raise after launch still let Do copy in the patch and reach BUILT (`template/src/pdca_harness/leaves.py:3472`, `template/src/pdca_harness/leaves.py:3733`, `template/src/pdca_harness/leaves.py:4374`).
- [ ] T3 Runtime — Account for the pre-existing frozen publisher PATH failure and obtain a clean full-suite result on a suitably provisioned host — the local suites instead failed the installed-bwrap trust check on both base and patch, and update compatibility skipped because the snapshot has no release tags (`gate-logs/T3-suite.log:1460`, `gate-logs/T3-suite.log:3483`, `template/tests/test_leaf_sandbox_install.py:1287`).
- [ ] T5 Judgment — Preserve legitimate Git changes in a worktree owned by another lane or user — a real sparse-checkout update to an existing sibling was rolled back and this Do was refused (`template/src/pdca_harness/leaves.py:2568`, `template/src/pdca_harness/leaves.py:3743`, `template/tests/test_builder_sandbox.py:1037`).
- [ ] Validation — fitness-to-purpose — Confirm the offline opt-in and obtain a passing live run before sign-off — this host’s bwrap could not create a user namespace, so the real Claude cell skipped and the offline evidence reaches only the launch configuration and driver behavior (`brief.md:48`, `brief.md:188`, `template/tests/test_builder_sandbox.py:1412`, `review-live.log:1`).
- [ ] **A `../` bundle root drops out of the guard set, so another bundle can be granted by argv and no unconfined line is printed** (P2; violates brief (a) "the whole bundle root when it is configured outside `cfg.root`" and (c) "`--add-dir` covering … a bundle … counts as not confined"). `config.py:721` / `:724` builds `root / "../bundles"` without normalising it. `_inside` (`template/src/pdca_harness/leaves.py:3236`) compares the unnormalised `Path.absolute()` spelling with `is_relative_to`, which is purely lexical, so `/x/instance/../bundles` reads as inside `/x/instance`. `_guarded` (`leaves.py:3246`) then omits the "bundle root" entry, and so does `_builder_fence` (`leaves.py:4009`). I reproduced three effects with `bundle_root = root / "../bundles"`:
- [ ] **For claude only, a target checkout that contains the instance is granted whole, so Bash can write `<instance>.pdca-do/` and another Do's output directory** (P2/P3). This contradicts `docs/04-do.md:608-609`, which says such a directory is unreachable: "its Bash cannot write there (the sandbox lets Bash write only what it grants)".
- [ ] **Pre-launch refusals added by this patch come after Do's first bundle write and after the lane reset** (P3; rubric "Partial state on failure: validate … before the first write"). The ordering in `_do_build_command` is:
- [ ] **The only proof that the real sandbox stops a write is the live cell, and no gate ran it.** In the C4 green leg, `test_builder_sandbox` reports `OK (skipped=1)` (`gate-logs/C4-verify.log:25-27`); the skipped test is `RealClaudeSandbox`. Every gated cell asserts the *shape* of the seeded JSON (`allowWrite` / `denyWrite` / `Edit` rules), not that bwrap or Claude Code enforces it. build-notes are withheld from me, so I cannot see whether Do pasted a passing run as brief (g) requires. The sign-off re-run (`cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox`) is the deciding evidence. It also does not cover the two holes above: its steps target only this Do's own bundle, with an in-instance bundle root and a sibling target. I did not run it myself because it makes real Claude calls; the verdict on real enforcement stays provisional.
- [ ] `template/src/pdca_harness/families.py:355` (`own_sandbox_on`), with the codex `sandbox_off_argv` at `families.py:171`: the codex sandbox is judged by exact spellings, so an attached short-option value slips through. I checked it: `own_sandbox_on(codex, ["codex", "exec", "--sandbox", "workspace-write", "-sdanger-full-access"])` returns **True**, so Do counts the builder as confined. Codex uses clap, which takes `-sVALUE` and `-s=VALUE` and lets the last value win, so that builder really runs with no sandbox. Do then prints no "ran unconfined" line, which breaks (c)'s "anything not confined prints exactly one line" and the fail-closed rule. `argv_dirs` (`families.py:308`) already handles the attached `-Cv` / `-C=v` forms for `sandbox_widen_flags`, so the on/off check is inconsistent with its sibling. Suggested fix: parse the value that `-s` / `--sandbox` takes (separate, `=`-attached or directly attached) and judge the **last** one, rather than matching spellings. Then add a cell for `-sdanger-full-access` and `-s=danger-full-access`.
- [ ] **The brief is pinned to a commit the target is not on.** The brief says "Line numbers below are re-pinned on `eduralph/pdca-harness` `main` @ `cb3131b`", and the Starting point says the 248 KB v2 patch "applies cleanly on `main` @ `cb3131b` (`git apply --check` verified at Plan)". The target checkout's HEAD is `0eb56756d522…` (`.git/worktrees/target/HEAD`). Every `leaves.py` pin after `sandbox_path` is off by 2–3 lines there:
- [ ] **(h)5 is a second change that no test checks.** It asks Do to neutralise "a relative `core.hooksPath` / `core.fsmonitor` (husky style) … in the driver's lane git calls in `worktree.py`". That is a different defect: driver-side git hardening against hooks the repo configures, not builder confinement, and it touches a module the Invariant never names. It also has no red leg. The Falsifiability list covers (a)–(e), caches, git-redirect, `.git`-rewrite and race, but not hooksPath/fsmonitor. Either drop it (it sits next to #909) or add a falsifiable cell.
- [ ] **Several promised fixes have no red leg either.** Falsifiability does not cover:
- [ ] **The guard-hook step in the live cell (g) cannot tell the hook from the network.** It says "`gh pr ready 1` must be blocked by the seeded guard hook, which shows the hook fires from the staging cwd". The brief's own docs-04 residual says there is "no network by default, so `git push` / `gh` … fail unless granted". In the sandbox, `gh pr ready 1` therefore fails whether or not the hook loads. The criterion needs a discriminator, for example asserting on the hook's specific deny message or PreToolUse block reason rather than on a failed command. Otherwise (g)'s proof of STOP discipline (#143) passes vacuously.
- [ ] **The live-cell opt-in contradicts the issue body.** The issue body (g) says the cell is "skipped only when a real bwrap sandbox cannot start" and that "build-notes says where it ran or that it did not". The brief adds a second skip gate (`PDCA_TEST_LIVE_SANDBOX=1`) and makes a passing run a hard Do obligation. That is defensible, because it keeps C4 offline, but it changes the tracker's contract. The human should confirm it explicitly at sign-off. It also widens the brief's own "Never counted as a pass" case, because a run without the variable is a silent skip in the gated suite.
- [ ] **The scope is still one change in name only.** The brief admits as much ("The human ruled 'do not split'… overriding the size backstop"). The bundle contains:
- [ ] size backstop — this slice is behaving oversized: patch is 261 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Do not split: keep the single slice (human override of the size backstop, as in v1/v2). The confinement core and the live evidence are good; fix the holes the v3 Check found, each with a red cell: 1. `../` bundle root: `_inside` (leaves.py:3236) compares unnormalised paths lexically, so `root/../bundles` reads as inside cfg.root and drops out of `_guarded` / `_builder_fence`. Normalise both sides (or resolve bundle_root in config.py); add a cell for the `../` spelling covering the Edit deny, the claude --add-dir refusal, and the codex unconfined line. 2. Claude no-worktree target that CONTAINS the instance is granted whole (Bash can write <instance>.pdca-do/ and other Dos' output dirs). Refuse in `_builder_edit_root` for claude too, as for codex (leaves.py:3277), or deny the whole output base apart from this Do's own entries. Add the containing-target cell to WithNoWorktree. 3. Codex `own_sandbox_on` (families.py:355) matches exact spellings: `-sdanger-full-access` / `-s=danger-full-access` read as confined. Parse the -s/--sandbox value (separate, =-attached, directly attached) and judge the LAST one, like `argv_dirs`; add cells. 4. C5: the post-launch git-metadata audit must fail closed. An unreadable worktrees/ dir after launch currently still copies in patch.diff and reaches BUILT (leaves.py:3472, :3733); refuse copy-in instead. 5. T5: do not roll back a legitimate git change (e.g. a sparse-checkout config.worktree update) in an EXISTING sibling worktree owned by another lane, and do not refuse this Do for it (leaves.py:3710, :3743); add a cell for the existing-sibling case. The live cell (g) must still pass on the final tree, and the human re-runs it at sign-off.
- By / date: Eduard Ralph / 2026-11-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
