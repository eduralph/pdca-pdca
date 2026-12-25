# Result — issue 981 / codex-check-leaf-denied-credential-reads

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A codex Check reviewer or advisory re-runs the bundle's untrusted tests under `codex exec --sandbox workspace-write`, which confines writes, not reads. The harness's credential deny (`_deny_credentials`, `template/src/pdca_harness/leaf_confine.py:626`) goes into a claude settings file codex never reads, and `_check_leaf_confinement` takes a codex leaf "at its word" (`:863-865`, `:1009-1018`). So a test in the patch can read `~/.config/gh`, `~/.ssh`, `~/.codex` and the rest. codex is the template's default reviewer (`copier.yml:189-196`), so this is the common case.
- Success criterion: In the new test file, for a codex reviewer AND a codex advisory:
  - (a) **Live:** with the real `codex` binary, spawned with the argv and environment the harness composes for the template's default reviewer argv, and pointed at a local stand-in model server that asks for one shell command, a command that reads a decoy at a harness-denied location (`~/.config/gh/hosts.yml` under a fake home) fails, and the decoy's text is nowhere in the output. In the same run the command can still write its cwd and a temp directory. A variable from `_DENIED_ENV_VARS` set in the flow is unset for the command. A command the model asks to run with escalated permissions does not run, also when the scratch `config.toml` sets `approval_policy = "on-request"` and `approvals_reviewer = "auto_review"`.
  - (b) **Offline:** the composed argv carries every location `_deny_credentials` puts in `denyRead` for the same environment, it carries `approval_policy="never"`, and it holds no `--sandbox`, no bypass flag and no claude flag (`--setting-sources`). Whether the policy is really in force is not read off the argv: the check in (c) shows it.
  - (c) **Not spawned:** when the harness cannot put the policy in force, the leaf does not run. Before each spawn it shows that the policy holds, by running `codex sandbox` with the same policy keys, codex command, environment and cwd as the leaf: a file in a temp directory of the harness's own, added to the policy's denied paths for this, must not be readable, and one in the cwd must be. Tested with a fake `codex` whose `sandbox` (i) prints the denied file, as a codex that ignores the keys would, (ii) exits with an error, as one that rejects them or whose sandbox cannot start would, (iii) never returns. In all three `codex exec` is never called. It is filed exactly as #936's refusal is (`leaves._confine_and_seed`, `leaves.py:6256-6286`): a settled error log naming the reason, `_FAIL_STARTUP`, "leaf did not run" in §6.
  - (d) `pdca doctor`'s "reviewer sandbox posture" row for the default codex reviewer is OK with no `posture_reason`, and a required failure for one the harness refuses, as for claude. That includes a codex that fails the check in (c): doctor runs the same check, so it never reports OK for a leaf that will be refused at spawn.

  (a)–(d) fail on the unpatched tree.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: How a codex Check reviewer or advisory is launched, refused, and reported by doctor. What is specific to codex stays data in its `families.py` profile and that module's argv reader, and `leaves._invoke` stays the one place that builds an argv (architecture §4.2, ADR-0005); the confinement decision stays in `leaf_confine.py`, which never imports `leaves` (`template/tests/test_leaf_confine_boundary.py`). Also in scope: docs 05 ("The leaf sandbox" and the `network_access` text), docs 08/09 where they describe a codex leaf's posture, the comments in `pdca.toml.jinja`, and the living architecture pages: `docs/design/architecture/08-crosscutting-concepts.md` §8.10 (table row and known gaps) and `10-quality-risks-glossary.md` Q11 and R10. / out of scope: claude leaves (#936); gemini, antigravity and other families (#982); the codex builder (#973, #1031), whose argv screen `families.codex_argv_unconfined` must keep its verdicts; the operator's OWN extra denies, from Claude Code's `settings.json` (which #936 carries into a claude leaf only because that leaf's scope flag drops them) or from a permission profile in their codex `config.toml` (which the harness's profile replaces), a gap that docs 05 must name; plan-advisory codex leaves; MCP servers and hooks of the operator's own codex config, which run as they do today; masking credentials; new credential locations.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: fail — C4 FAIL — bundle test red WITH the fix applied
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: fail — root suite OK, driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #981 adds credential-read confinement to Codex Check reviewers and advisories, including refusal before spawn and matching Doctor reporting.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both Check roles have observable success and refusal criteria, including a real confined command that can still write where intended and a required Doctor failure when confinement fails (`brief.md:10`, `template/tests/test_codex_check_leaf_confine.py:740`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the 19 offline cases were red, including policy composition, refusal, and both default Doctor posture rows (`template/tests/test_codex_check_leaf_confine.py:302`, `template/tests/test_codex_check_leaf_confine.py:447`, `template/tests/test_codex_check_leaf_confine.py:611`). |
| C3 Change | NEEDS-HUMAN | Confirm Doctor remains in this slice and approve the companion edits to the introduction, setup guide, and troubleshooting outside the brief's listed docs — the new refusal changes the setup and recovery instructions operators follow (`brief.md:24`, `brief.md:56`, `docs/00-introduction.md:85`, `docs/01-render-and-integrate.md:245`, `docs/11-troubleshooting.md:268`). |
| C4 Verification (red→green) | FAIL | The 19 offline cases turned green, but both gate attempts and the independent Codex 0.179.0 run hit six live failures before either leaf spawned. The writable policy fails when both Cargo deny entries name absent files under the same missing parent (`template/src/pdca_harness/families.py:550`, `gate-logs/C4-verify.log:30`, `gate-logs/C4-verify.log:329`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the default writable policy usable on a fresh home while retaining the credential denies — the Cargo entries make a working sandbox refuse both Check roles in the live test layout (`template/src/pdca_harness/leaf_confine.py:161`, `template/src/pdca_harness/leaf_confine.py:989`, `template/tests/test_codex_check_leaf_confine.py:179`). |
| T1 Structure | PASS | Both Check roles use the shared invocation path and Doctor uses the same policy decision. A Copier render included the default reviewer argv and shipped regression module (`template/src/pdca_harness/leaves.py:973`, `template/src/pdca_harness/doctor.py:264`, `template/pdca.toml.jinja:698`). |
| T2 Shape | PASS | Docs lint and the 80-page render with internal-link audit passed independently and in both frozen docs checks (`.github/workflows/docs-check.yml:41`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | FAIL | The frozen root suite passed. The independent 4,319-test driver run reproduced exactly the six live startup failures in the frozen driver suite (`template/tests/test_codex_check_leaf_confine.py:736`, `gate-logs/T3-suite.log:3901`, `gate-logs/T3-suite.log:4004`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit reruns at publish, as recorded by the deferred gate (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed or rejected work for the remaining affected paths — the Plan records both checks for `leaf_confine.py` and `families.py`, while the single-commit review checkout and frozen logs give no independent history for `leaves.py` or `doctor.py` (`brief.md:55`, `docs/05-check.md:1306`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm both live Check roles enforce the policy and the upgrade can retire the instance's bypass flag — the real `codex-cli` failed before the read, write, environment, and escalation assertions, and the current instance argv will be refused (`brief.md:17`, `brief.md:21`, `brief.md:52`, `template/tests/test_codex_check_leaf_confine.py:740`). |

The independent mount control used the same Codex binary, fake home, working directory, and a no-op command. The default sandbox and the generated writable profile with either Cargo rule alone exited 0. Both rules together exited 1 with Bubblewrap's missing-parent error. With the parent directory present, the same two rules exited 0. The full generated policy failed in the same way. This isolates a policy compatibility failure on the named runtime. The pre-spawn guard behaved as specified, and the production-path scanner confirmed the regression module imports the shipped package (`gate-logs/C5-prod-path.log:10`, `template/tests/test_codex_check_leaf_confine.py:49`).

The root render smoke passed locally. The full local root rerun was stopped because its generated-suite subprocess discards the scratch `TMPDIR` (`tests/test_render_and_run.py:79`). The frozen root suite ran 62 tests successfully (`gate-logs/T3-suite.log:95`). The independent full driver suite had 35 skips. The frozen driver suite had five skips and the same six failures.

For live sign-off, from `template/` in a patched checkout run `PYTHONPATH=src python3 -m unittest -v tests.test_codex_check_leaf_confine.LiveCodex` with the real Codex CLI. Require both tests to pass without skips. The suite uses a loopback stand-in and covers the reviewer and advisory, the denied read, permitted writes, environment filtering, and refusal of escalated commands including with auto-review configured (`template/tests/test_codex_check_leaf_confine.py:701`, `template/tests/test_codex_check_leaf_confine.py:757`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 981, codex Check leaf denied credential reads

**Verdict: refuted as it stands.** The live half of the proof, success criterion (a), ran on the gate host and failed on both C4 attempts and in T3. The cause is in the patch's deny list, not in the host.

**What I could run.** My sandbox allows no nested user namespace, so codex's sandbox cannot start here and `LiveCodex` skips. I took the live result from `gate-logs/`. I got codex's own `bwrap` command lines with `strace` (codex-cli 0.179.0). For the `codex exec` checks I used a loopback stand-in model and a pass-through `bwrap` stub. The stub shows whether codex sends a command through the sandbox, but it isolates nothing. codex ignores a `bwrap` in a writable root, so those runs used the harness's policy without `:slash_tmp`.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaf_confine.py:953` (`_codex_denies`): **two denied locations that share a missing parent under a writable root stop codex's sandbox from starting, so the leaf is refused.**
  - **Evidence:** all 12 C4 failures (6 per attempt) and all 6 in T3 are `LiveCodex` subtests. Each reports `bwrap: Can't bind mount /bindfile… on /newroot/tmp/pdca-981-…/home/.cargo: … No such file or directory`.
  - **Cause:** for a missing denied path under a writable root, codex mounts over the first missing component. `.cargo/credentials.toml` and `.cargo/credentials` therefore both become `--ro-bind-data N <home>/.cargo`. In my trace that is the only destination mounted twice, and it is the one the gate names. The second mount probably fails because `bwrap` has already unlinked the first one's source file; I infer that and did not observe it.
  - **Production reach:** `$HOME` under `/tmp` with no `~/.cargo`, or `KUBECONFIG=/tmp/x/a:/tmp/x/b` with `/tmp/x` missing. I traced the double mount for both shapes. A home outside every writable root is not affected: codex emits no mount there for missing paths.
  - **Fix:** make `_codex_denies` emit one entry per missing parent. Creating `.cargo` in the test's fake home would only hide the defect. Add an offline cell for it, because the fake `codex` does not model mounts and (b) to (d) stay green with this bug.
  - **Error text:** `leaf_confine.py:1044-1047` tells the operator to update codex or fix the host. Neither helps in this case.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:558` and `template/src/pdca_harness/leaf_confine.py:949`: **a denied variable can come back through a login shell, and the pre-spawn proof cannot see it.**
  - **Failing case:** `~/.bash_profile` holds `export GH_TOKEN=…` and codex's `shell_snapshot` feature is off. Real `codex exec` under the harness's policy then ran the command as `/bin/bash -lc …`, and it printed `token=FROM-LOGIN-PROFILE`.
  - **How it gets past the harness:** the proof runs `/bin/sh -c`, which reads no login profile, so it finds nothing set. The operator can turn the feature off in `config.toml`, or in the leaf's `argv`: `codex_check_argv` accepts `--disable shell_snapshot`, `-c features.shell_snapshot=false` and `-c allow_login_shell=true`.
  - **Limits:** with the feature on, which is the default, the variable stayed unset. The profile file itself is readable under the policy either way.
  - **Why it matters:** criterion (a) says a denied variable set in the flow is unset for the command, and `docs/05-check.md:1488` says "unset for every command".
  - **Fix:** add `-c allow_login_shell=false` to `codex_policy_argv` and refuse that key in the argv screen. With that key set in `config.toml`, the same run printed `token=unset`.

## Claims in the evidence that are not supported

- `check-gates.json` row C4 is titled "red pre-fix, green post-fix", but `gate-logs/C4-verify.log` contains only the green leg. The gate recorded no pre-fix red. I ran the new file on the pre-fix tree: all 19 offline tests fail on assertions and the 2 live ones skip. On the patched tree the same 19 pass. So (b), (c) and (d) have a real red→green, and (a) has never been shown green in the evidence here.
- The brief says Check must confirm that (a) ran and was not skipped. It ran, and it failed. The offline cells do not stand in for it: their `codex sandbox` is a Python script that applies the denies itself (`template/tests/test_codex_check_leaf_confine.py`, `_FAKE`).

## Attempted to refute; could not

- **Operator execpolicy rules.** `prefix_rule(…, decision="allow")` in `$CODEX_HOME/rules` lets a command out of the sandbox under the old argv; my control run confirmed that. Under the harness's policy the same command still went through the sandbox.
- **Escalation.** `require_escalated` was rejected and the command did not run, also with `approval_policy = "on-request"` and `approvals_reviewer = "auto_review"` in `config.toml`, and also with an `allow` rule.
- **Proof and spawn using different policies.** The `bwrap` call made by `codex exec` carries the deny entries, `~/.config/gh` included.
- **Argv screen.** An escaped key (`"sand\u0062ox_mode"`) and whole-table overrides (`permissions={}`, `shell_environment_policy={}`) are all refused.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 981 (codex Check leaf confinement)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Every `path:line` is on the patched target tree.

## Findings

- NEEDS-HUMAN [impl] — **The live leg (a) fails, so C4 is red. The cause is a deny path that does not exist inside a root the policy makes writable.** `template/src/pdca_harness/leaf_confine.py:953-971` (`_codex_denies`) passes every `denyRead` entry to the profile, including entries that do not exist. With `write`, `template/src/pdca_harness/families.py:552` grants `":slash_tmp"="write"`. The live test's fake HOME is a `mkdtemp` under `/tmp` (`template/tests/test_codex_check_leaf_confine.py:180`). In that setup codex 0.179.0 asks bubblewrap to mount over the missing `~/.cargo`, and bubblewrap aborts. Quoted from `gate-logs/C4-verify.log`: `bwrap: Can't bind mount /bindfilexFrV7n on /newroot/tmp/pdca-981-…/home/.cargo: Unable to mount source on destination: No such file or directory`. The proof then refuses every live subtest, 6/6 in both C4 attempts and in T3. The brief's Fact "a denied path that does not exist is accepted" therefore does not hold under a writable root.
  - **Not only a test artefact.** An operator whose HOME, `XDG_CONFIG_HOME`, `GH_CONFIG_DIR` and so on sit under `/tmp`, `$TMPDIR` or the leaf's cwd, and who lacks any one of the many credential directories, gets every codex Check leaf refused, and doctor reports a required failure.
  - **Suggested fix.** In `_codex_denies` (or where `_CodexPolicy.argv` composes the list), leave out entries that do not `os.path.lexists` and that lie under a root the profile grants write. Such a path can only ever hold what the leaf itself writes there. Keep the entries that do exist.
  - **Test.** Add an offline case for a deny path under `/tmp` that does not exist. Then re-run C4 and confirm that (a) runs and is not skipped, as the brief requires.
  - **Fallback.** If this needs more than a filter, it becomes a question for a human: the brief's Fact was wrong.

- `template/src/pdca_harness/doctor.py:266-268`: doctor runs the proof with `_spawn_env(None, (), profile)`. At Check the leaf gets `env={"PDCA_TARGET": …}` (`leaves.py:6363`, `_run_review_sandboxed`). So doctor never runs the "denied location holds the target" refusal in `_CodexPolicy.prove`. That is acceptable, because the target is per bundle and doctor has none. Apart from that the environments match, so (d)'s "doctor never reports OK for a leaf that will be refused" holds for everything that does not depend on the bundle. Informational, no action needed.

- Reuse: the refusal text and record that `_confine_and_seed` used to build inline now live in `_not_spawned_reason` and `_not_spawned_record` (`template/src/pdca_harness/leaves.py:6272-6283`). The preflight route (`_LeafHarvest.run`, `_format_leaf_attempt`, `_failure_class`) uses them too, so the #936 refusal and the #981 refusal file the same words, settled, as `_FAIL_STARTUP`. I found no duplicated logic left to fold in.

## Checked, no finding

- **`families.codex_check_argv` (`families.py:468-530`)** fails closed:
  - It refuses positionals, short-flag runs and valued options with no value (or a value that starts with `-`), as well as a second `--sandbox`.
  - `--config`/`--enable`/`--disable` keys are screened for sandbox/permission/approval/`shell_environment_policy`/profile words.
  - It never echoes a value.
- **`_CodexPolicy._run` (`leaf_confine.py`)** puts the child in its own session. On timeout or cancel it kills the process group and reaps the child, and the cancel check runs every 0.5 s. No pipe or zombie leaks.
- **`prove`'s temporary files** (a `TemporaryDirectory` for the denied file, a `NamedTemporaryFile` in the cwd for the readable one) are removed before the leaf spawns, so the readable decoy does not reach the leaf's sandbox.
- **Preflight placement** (`leaves.py:973-974`): the preflight runs after the env is composed and before the spawn, on every attempt. A `_LeafNotSpawned` is not transient, so the retry loop does not back off and retry it.
- **The `_note_ignored_overrides` wording change** (`leaf_confine.py`, `pinned.name != "generic"`) keeps the claude case unchanged. It now gives codex the same note claude gets, and still gives the generic profile its "set `family = "claude"`" hint.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Confirm Doctor remains in this slice and approve the companion edits to the introduction, setup guide, and troubleshooting outside the brief's listed docs — the new refusal changes the setup and recovery instructions operators follow (`brief.md:24`, `brief.md:56`, `docs/00-introduction.md:85`, `docs/01-render-and-integrate.md:245`, `docs/11-troubleshooting.md:268`).
- [ ] C5 Causal adequacy — Make the default writable policy usable on a fresh home while retaining the credential denies — the Cargo entries make a working sandbox refuse both Check roles in the live test layout (`template/src/pdca_harness/leaf_confine.py:161`, `template/src/pdca_harness/leaf_confine.py:989`, `template/tests/test_codex_check_leaf_confine.py:179`).
- [ ] T5 Judgment — Confirm merged and closed or rejected work for the remaining affected paths — the Plan records both checks for `leaf_confine.py` and `families.py`, while the single-commit review checkout and frozen logs give no independent history for `leaves.py` or `doctor.py` (`brief.md:55`, `docs/05-check.md:1306`).
- [ ] Validation — fitness-to-purpose — Confirm both live Check roles enforce the policy and the upgrade can retire the instance's bypass flag — the real `codex-cli` failed before the read, write, environment, and escalation assertions, and the current instance argv will be refused (`brief.md:17`, `brief.md:21`, `brief.md:52`, `template/tests/test_codex_check_leaf_confine.py:740`).
- [ ] `template/src/pdca_harness/leaf_confine.py:953` (`_codex_denies`): **two denied locations that share a missing parent under a writable root stop codex's sandbox from starting, so the leaf is refused.**
- [ ] `template/src/pdca_harness/families.py:558` and `template/src/pdca_harness/leaf_confine.py:949`: **a denied variable can come back through a login shell, and the pre-spawn proof cannot see it.**
- [ ] **The live leg (a) fails, so C4 is red. The cause is a deny path that does not exist inside a root the policy makes writable.** `template/src/pdca_harness/leaf_confine.py:953-971` (`_codex_denies`) passes every `denyRead` entry to the profile, including entries that do not exist. With `write`, `template/src/pdca_harness/families.py:552` grants `":slash_tmp"="write"`. The live test's fake HOME is a `mkdtemp` under `/tmp` (`template/tests/test_codex_check_leaf_confine.py:180`). In that setup codex 0.179.0 asks bubblewrap to mount over the missing `~/.cargo`, and bubblewrap aborts. Quoted from `gate-logs/C4-verify.log`: `bwrap: Can't bind mount /bindfilexFrV7n on /newroot/tmp/pdca-981-…/home/.cargo: Unable to mount source on destination: No such file or directory`. The proof then refuses every live subtest, 6/6 in both C4 attempts and in T3. The brief's Fact "a denied path that does not exist is accepted" therefore does not hold under a writable root.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix FAILED (gating) — C4 FAIL — bundle test red WITH the fix applied
- [ ] external dependency: a host where codex's own sandbox can start (unprivileged user namespaces for bubblewrap) — blocks criterion (a), the live proof that a real codex denies the decoy credential to the leaf's commands; `LiveCodex` skipped in the Do session
- [ ] **The operator's own denies are left out of the policy dimension.** Criterion (b) pins the argv to "every location `_deny_credentials` puts in `denyRead`", and the bullet on deny locations follows `_deny_credentials` ("denied where `_deny_credentials` denies it for claude"). A confined claude leaf also gets the operator's own `denyRead` paths, `envVars` denies and checked `allowRead` carve-outs from each Claude Code config dir's `settings.json` (`leaf_confine.py:760-790` `_operator_denies`, applied at `:842-855` and `:1275-1276` "theirs, which the scope flag would drop (#936)"). The brief does not say whether a codex leaf carries them as extra `"deny"` entries or `shell_environment_policy.exclude` names, or deliberately does not. If it does not, then a claude leaf and a codex leaf under the same `pdca.toml` deny different sets, and the same doctor text (`_NAMED_MINIMUM`, `doctor.py:280`) describes both. "New credential locations" is out of scope, but these locations are not new. The default rule cannot decide this because it is not a refusal case. Name it in scope (with an allowRead rule, since codex profiles have no allow-inside-deny equivalent stated in Facts) or out of scope.
- [ ] **The flow-environment dimension has no codex row.** For claude the harness refuses a confined leaf when the flow sets a variable that defeats the seed (`leaf_confine.py:881-885` `_REFUSED_ENV`: `CLAUDE_CODE_RESTRICTED`, `NODE_OPTIONS`; checked at `:1020-1021`). The brief's *Cases* cover the operator's `config.toml` (a `sandbox_mode` there does not win, and a same-named profile merges). They do not cover the environment that decides which `config.toml` codex reads, or what codex does: `CODEX_HOME` pointing at a directory with a merged same-name profile, `NODE_OPTIONS` reaching the npm `codex` shim, or any codex environment switch for the sandbox. The default rule says "not spawned" only for cells Do recognises. As written, Do may never list this cell, and (a) runs with a scratch `CODEX_HOME` that hides it. Say whether `_unconfinable_env` applies to codex, and give the codex list or state that there is none.
- [ ] **The "no home found" outcome of building the deny conflicts with the default rule.** `_deny_credentials` does not fail when `$HOME` is empty or relative and the system records no home. It prints a note and denies only the locations named by a variable or under `/run` (`leaf_confine.py:654-657`), and a confined claude leaf still runs. For codex the brief says nothing. The default rule ("not spawned") and the bullet "denied where `_deny_credentials` denies it for claude" lead to opposite outcomes here. (A build that *raises* is covered: `:1286-1294` refuses a confined leaf, which matches (c).) Pick one outcome.
- [ ] **Doctor (d) does not cover the version and sandbox-start states, and the claim that codex never counts.** The *Cases* make "codex too old for permission profiles, or its sandbox cannot start" a refusal. Criterion (d) wants doctor's row to be "a required failure for one the harness refuses". But doctor's posture comes from `_check_leaf_readings`, the argv-only reading of the spawn (`doctor.py:1135-1137`, `_check_leaf_posture` `:300-337`). The brief does not say whether doctor probes `codex --version` and sandbox start, so that a too-old or unstartable codex shows MISSING, or reports OK for a leaf that will then be refused at spawn. Separately, `_sandbox_expected` says "codex and gemini have none, so they never count" (`doctor.py:372-373`, and `:382-385`). Once codex is confined by its own sandbox, the brief does not say whether the "leaf sandbox" dependency rows should count a confined codex leaf (for example bwrap/landlock on Linux) or stay silent.
- [ ] **"Confined" is wired as "claude" today, and the Cases don't say how a confined codex leaf avoids that.**
- [ ] **A `read-only` reviewer gets *widened*.**
- [ ] **The scope goes beyond what the issue scoped.**
- [ ] **The approval-policy claim isn't backed by any criterion.**
- [ ] **(b) and the "too old" case can't be checked as written.**
- [ ] size backstop — this slice is behaving oversized: patch is 156 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = fail (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Keep the approach (permission profile on the argv, proof before each spawn) and the slice whole. C4 is red because of a real bug in the patch, not the host: LiveCodex failed 6/6 on both attempts. Change: 1. `_codex_denies` (leaf_confine.py:953): two denied paths that share a missing parent under a writable root (`~/.cargo/credentials.toml` and `~/.cargo/credentials`, with HOME under /tmp and no `~/.cargo`) make codex mount over that parent twice, and bwrap aborts, so every leaf is refused. Collapse such paths into ONE deny on the first missing component. Do not drop the denies, and do not create `.cargo` in the test's fake home: that only hides the bug. Add an offline test for it; the fake codex does not model mounts, so (b)-(d) stay green with this bug. 2. The brief's Fact "a denied path that does not exist is accepted" is FALSE under a writable root when several share a missing parent. Do not rely on it. 3. Login shell (families.py:558, `codex_policy_argv`): with codex's `shell_snapshot` feature off, commands run as `bash -lc` and a login profile can set a denied variable (GH_TOKEN) again; the proof runs `/bin/sh -c` and cannot see it. Add `-c allow_login_shell=false` to the policy, refuse an operator override of that key in `codex_check_argv`, and test both. 4. The refusal message (leaf_confine.py:1044-1047) tells the operator to update codex or fix the host, which is wrong for a failure like (1). Reword it so it does not misdirect. 5. Criterion (a) must be seen to run and PASS on the gate host for both the reviewer and the advisory, not skip. The read, write, environment and escalation assertions have never been reached with the real sandbox, so expect that further problems may surface there.
- By / date: Eduard Ralph / 2026-12-24

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
