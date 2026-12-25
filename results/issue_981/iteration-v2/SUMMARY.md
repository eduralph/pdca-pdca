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
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review of #981, which confines credential reads for Codex Check reviewers and advisories and reports whether they can start under that policy.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art for the launch and doctor changes before sign-off. The brief records path-based merged and closed-unmerged searches for `leaf_confine.py` and `families.py`. The supplied one-commit target and gate logs cannot establish coverage for `leaves.py` and `doctor.py` (`brief.md:55`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed and the new test retained, both real Codex entry points exposed the decoy and the offline assertions also failed (`template/tests/test_codex_check_leaf_confine.py:846`, `gate-logs/C4-verify.log:1265`). |
| C3 Change | PASS | The patch covers the two Check launch sites, their posture reporting, and the shipped configuration guidance, as scoped in the brief (`template/src/pdca_harness/leaves.py:6392`, `template/src/pdca_harness/leaves.py:7092`, `template/pdca.toml.jinja:690`). |
| C4 Verification (red→green) | PASS | The independent stash/pop run went from 135 failed assertions to all 25 tests passing on Codex CLI 0.179.0. All three live tests ran for both roles, matching the gate’s green run (`template/tests/test_codex_check_leaf_confine.py:807`, `gate-logs/C4-verify.log:185`). |
| C5 Causal adequacy | PASS | The named permission profile replaces the legacy mode that allowed the reads. The required pre-spawn proof runs before untrusted work, and the live regressions exercise both production launch sites against the real CLI (`template/src/pdca_harness/families.py:476`, `template/src/pdca_harness/leaves.py:973`, `template/tests/test_codex_check_leaf_confine.py:846`). |
| T1 Structure | PASS | The same deterministic preflight and startup-error path serve both Check roles, and the confinement module’s import boundary tests passed (`template/src/pdca_harness/leaves.py:6301`, `template/src/pdca_harness/leaves.py:1425`, `template/tests/test_leaf_confine_boundary.py:157`). |
| T2 Shape | PASS | Independent docs lint, the 80-page render and internal-link audit, and the workflow’s Markdown link and ADR checks passed. Both frozen docs runs reported clean renders (`.github/workflows/docs-check.yml:44`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | PASS | The other eight changed test modules ran 362 tests with one local skip for missing `bashwalker`. The frozen full suite ran 62 root and 4,323 driver tests with zero failures and five driver skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate deferred its substantive audit to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the limits of doctor’s posture result explicit or evaluate the target-specific check. With real Codex, doctor returned exit 0 and `OK` for both roles. Check settled both as never started when handed a target inside a denied directory. Doctor’s temporary proof lacks the target that Check validates (`template/src/pdca_harness/doctor.py:265`, `template/src/pdca_harness/leaf_confine.py:1043`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the instance can migrate its bypass-configured reviewer to the confined profile and whether doctor reporting belongs in this issue. Check work that requires escalation will need a different route at upgrade (`brief.md:21`, `brief.md:56`, `docs/05-check.md:1247`). |

Additional live checks on the patched tree confirmed that both Check roles denied a cwd write in `read-only` mode and blocked loopback connections by default. Both connected to a local test endpoint with `network_access = true`. The production import scan and patch whitespace check passed.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 981, codex Check leaf credential deny

**Result:** the core fix held up, but one bypass of the pre-spawn proof is open: a second set of remote-executor variables. Two smaller findings follow it.

How I tested: codex-cli 0.179.0, a scratch `CODEX_HOME`, decoy values and a loopback stand-in for the model. codex's sandbox cannot start inside mine (no nested user namespace). So where a bullet talks about sandbox mounts, I read the `bwrap` options codex composed, using a stand-in `bwrap` that logs them and isolates nothing. I did not see the kernel enforce them.

## Findings

- NEEDS-HUMAN [impl] — **`CODEX_EXEC_SERVER_NOISE_*` sends the leaf's commands to a remote executor, and the harness does not refuse it.** `_codex_elsewhere` checks only `CODEX_EXEC_SERVER_URL` and `environments.toml` (`template/src/pdca_harness/leaf_confine.py:1227-1241`, `families.py:448-449`).
  - Failing case: set `CODEX_EXEC_SERVER_NOISE_REGISTRY_URL`, `CODEX_EXEC_SERVER_NOISE_ENVIRONMENT_ID` and `CODEX_EXEC_SERVER_NOISE_AUTH_TOKEN` in the flow.
  - codex: `codex exec` did not run the command locally. It sent `POST /cloud/environment/env1/connect` to the registry I named, and the model was told "Selected environment `remote` is unavailable", the same answer as with `CODEX_EXEC_SERVER_URL`. `codex sandbox` in the same environment still ran locally with exit 0, so the proof says nothing about where the commands go.
  - Harness: with those three set, both the reviewer and the advisory reached `codex exec` (fake codex), and `pdca doctor` printed `OK … confined (codex profile)` for both.
  - This breaks the brief's fail-closed rule and its reason for refusing `CODEX_EXEC_SERVER_URL`. `docs/05-check.md:1272-1276` and `docs/11-troubleshooting.md:292` list only the two known routes.
  - Fix: refuse these variables too, or any set `CODEX_EXEC_SERVER_*` name, naming the variable and never its value. Add a row to `test_a_flow_that_runs_the_commands_elsewhere_is_refused`, plus a doctor row.

- NEEDS-HUMAN [human] — **codex's own login variables stay readable to the re-run code.** `_DENIED_ENV_VARS` (`leaf_confine.py:226-235`) has `OPENAI_API_KEY` but not `CODEX_API_KEY` or `CODEX_ACCESS_TOKEN`.
  - Failing case: under the composed policy, a command the model asked for printed `api=DECOY-codex-key access=DECOY-access openai=unset`. An operator who logs `codex exec` in through `CODEX_API_KEY` hands that key to the patch's tests, while doctor says "credential variables unset" (`doctor.py:291`).
  - The leak is older than this patch, and the brief excludes "new credential locations". But the brief's invariant is that the operator's credentials are not readable, and this is the login of the vendor being confined.
  - Decide: add the two names here (the list is shared with the claude seed), or file a follow-up and name the gap in docs 05.

- NEEDS-HUMAN [impl] — **An argv the docs call allowed gives a leaf that always dies, while doctor says OK.** `--json` is on the allow-list and kept (`families.py:433`, `:500`), and the profile then appends its own `--json` (`families.py:138`).
  - Failing case: `["codex","exec","--sandbox","workspace-write","--json"]`. The real codex exits 2 on the composed argv: "the argument '--json' cannot be used multiple times". `--model a` in the argv plus a `model` key fails the same way, because the dedup looks only for `-m` (`leaves.py:257`).
  - The double flag predates the patch. What is new is that the "What its `argv` may hold" list in docs 05 allows `--json`, doctor reports OK, and a test pins the shape as good (`template/tests/test_codex_check_leaf_confine.py:372`). That test passes only because the fake codex accepts repeated flags.
  - Fix: drop `--json` from the kept words, and compare model options by their long name. Low severity: it fails closed.

## Tried and could not refute

- **Red to green.** The frozen C4 log shows the new file at 25 tests, `OK`, with no skips (`gate-logs/C4-verify.log:185-187`), so the three `LiveCodex` cells ran on the gate host. With the production change reverted they fail for the right reason: the decoy login appears in the output and the escalated command ran (`:1265-1346`). Here the 22 offline cells pass, and the 3 live ones skip for the namespace reason above, so I did not reproduce the live green myself.
- **Production path.** The tests drive `_run_review_sandboxed`, `_run_advisory_sandboxed` and `doctor.run`, not a copy.
- **Operator allow rules.** A `prefix_rule(…, decision="allow")` in `$CODEX_HOME/rules` does run a command with no sandbox when the profile has no deny. With the harness's deny in it, codex composed the same full sandbox as without the rule.
- **Sub-agents.** codex offers `spawn_agent` by default. Custom agent files that set `sandbox_mode = "danger-full-access"`, `default_permissions`, `approvals_reviewer` or `shell_environment_policy.set` did not change the child's profile: the deny stayed and `GH_TOKEN` stayed unset.
- **Argv screen.** I read the option and `-c` key handling for spellings that slip past it, and found none.
- **Carry-forward items 1 to 5.** Collapsed missing parents, `allow_login_shell=false` with its refusal, the reworded message and the unskipped live run are all present.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 981 (codex Check leaf confinement)

**Lenses:** bugs the patch introduces, plus reuse, simplification and efficiency. **Grounding:** the patched tree at `$PDCA_TARGET`.

**Verdict:** I found no correctness bug that needs a human. The bugs from iteration 1 are fixed and tested:
- Two missing denies under one missing parent are now merged into one deny.
- `allow_login_shell=false` is in the policy, and an operator who tries to override it is refused.
- The refusal message no longer tells the operator to update codex for every failure.

The live leg ran. In C4's green leg (`gate-logs/C4-verify.log:185-187`), `test_codex_check_leaf_confine.py` reports `Ran 25 tests in 25.915s / OK`, with no `skipped=`. So `LiveCodex` ran on the gate host for both sites and passed. That settles carry-forward item 5.

## Findings (advisory, none gating)

- **Doctor proves each leaf on its own (efficiency)** — `template/src/pdca_harness/doctor.py:264-267`. Doctor runs one `codex sandbox` proof for each codex leaf, one after another, and each can take up to `_CODEX_PROOF_SECONDS = 60` (`template/src/pdca_harness/leaf_confine.py:945`). The reviewer and its advisories usually share one argv, so they share one `_CodexPolicy`. With N leaves and a codex that hangs, doctor waits N×60 s to report the same failure N times. `_CodexPolicy` is a NamedTuple made only of tuples, so it can be hashed. A small cache keyed on the policy, local to `_check_leaf_readings`, would run the proof once per distinct policy and give every row the same result. No behaviour change, no new state.

- **Hand-written prefix test (reuse)** — `template/src/pdca_harness/leaf_confine.py:989-991`. The filter that drops a deny lying inside another plain deny builds `held + "/"` and calls `startswith` itself. That is the job of the existing `_at_or_under` (`leaf_confine.py:364-366`). Something like `not any(path != held and _at_or_under(path, [held]) for held in plain_roots)` would reuse it, and the next reader would not have to work out the trailing-slash logic. Cosmetic only; the current code is correct, including for `/`.

- **Deny list fixed at confinement, re-proved on retry (note, no action)** — `template/src/pdca_harness/leaf_confine.py:1258`. `_cut_where_closed` reads the filesystem once, when `_codex_confinement` runs. A transient retry runs the proof again with the same `denied` tuple and does not rebuild it. This only fails in the safe direction: if a missing part such as `~/.cargo` is created between attempts, the whole directory stays denied, so nothing leaks. I mention it so nobody reads "proved again on retry" (`test_a_retry_is_proved_again`) as "recomputed on retry".

- **Proof's process group not killed on success (note)** — `template/src/pdca_harness/leaf_confine.py:1108-1122`. `_run` kills the proof's session only on timeout, cancellation or error. After a normal return it does not reap any grandchild that is still running. The proof script is fixed and starts nothing in the background, so this cannot happen today. A `killpg` in a `finally` would make the guarantee unconditional at no cost. Optional.

Nothing here rises to NEEDS-HUMAN. I checked these and they hold:
- **Refusal filing:** a preflight `_LeafNotSpawned` is not transient, so the retry loop stops and settles the record. `_LeafHarvest.run` files it as `_FAIL_STARTUP`, using the same `_not_spawned_reason` / `_not_spawned_record` text as #936's path.
- **Override note:** changing `_note_ignored_overrides` from `== "claude"` to `!= "generic"` changes no message for claude or generic.
- **Argv screen:** `codex_check_argv` fails closed on every unlisted word and never prints a value.
- **Doctor environment:** `CODEX_EXEC_SERVER_URL` is read from `os.environ`. The leaf's environment differs from it only by the harness's own overlay, so the check is equivalent.
- **Config key:** codex 0.179.0 has no `exec_server_url` config key; `codex sandbox -c` rejects it as unknown. So the environment variable and `environments.toml` are the only ways to redirect the leaf's commands, and both are covered.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art for the launch and doctor changes before sign-off. The brief records path-based merged and closed-unmerged searches for `leaf_confine.py` and `families.py`. The supplied one-commit target and gate logs cannot establish coverage for `leaves.py` and `doctor.py` (`brief.md:55`).
- [ ] T5 Judgment — Make the limits of doctor’s posture result explicit or evaluate the target-specific check. With real Codex, doctor returned exit 0 and `OK` for both roles. Check settled both as never started when handed a target inside a denied directory. Doctor’s temporary proof lacks the target that Check validates (`template/src/pdca_harness/doctor.py:265`, `template/src/pdca_harness/leaf_confine.py:1043`).
- [ ] Validation — fitness-to-purpose — Decide whether the instance can migrate its bypass-configured reviewer to the confined profile and whether doctor reporting belongs in this issue. Check work that requires escalation will need a different route at upgrade (`brief.md:21`, `brief.md:56`, `docs/05-check.md:1247`).
- [ ] **`CODEX_EXEC_SERVER_NOISE_*` sends the leaf's commands to a remote executor, and the harness does not refuse it.** `_codex_elsewhere` checks only `CODEX_EXEC_SERVER_URL` and `environments.toml` (`template/src/pdca_harness/leaf_confine.py:1227-1241`, `families.py:448-449`).
- [ ] **codex's own login variables stay readable to the re-run code.** `_DENIED_ENV_VARS` (`leaf_confine.py:226-235`) has `OPENAI_API_KEY` but not `CODEX_API_KEY` or `CODEX_ACCESS_TOKEN`.
- [ ] **An argv the docs call allowed gives a leaf that always dies, while doctor says OK.** `--json` is on the allow-list and kept (`families.py:433`, `:500`), and the profile then appends its own `--json` (`families.py:138`).
- [ ] external dependency: codex-sandbox — criterion (a): the live cells with the real codex and its real sandbox, for the reviewer and the advisory, could not run in this session
- [ ] builder-declared external dependency `codex-sandbox` was REFUTED deterministically — its detect cmd (`codex sandbox -- /bin/sh -c :`) exited 0, so the dependency is present and full Check ran (#341); weigh the builder's claim against the review before accept
- [ ] **The operator's own denies are left out of the policy dimension.** Criterion (b) pins the argv to "every location `_deny_credentials` puts in `denyRead`", and the bullet on deny locations follows `_deny_credentials` ("denied where `_deny_credentials` denies it for claude"). A confined claude leaf also gets the operator's own `denyRead` paths, `envVars` denies and checked `allowRead` carve-outs from each Claude Code config dir's `settings.json` (`leaf_confine.py:760-790` `_operator_denies`, applied at `:842-855` and `:1275-1276` "theirs, which the scope flag would drop (#936)"). The brief does not say whether a codex leaf carries them as extra `"deny"` entries or `shell_environment_policy.exclude` names, or deliberately does not. If it does not, then a claude leaf and a codex leaf under the same `pdca.toml` deny different sets, and the same doctor text (`_NAMED_MINIMUM`, `doctor.py:280`) describes both. "New credential locations" is out of scope, but these locations are not new. The default rule cannot decide this because it is not a refusal case. Name it in scope (with an allowRead rule, since codex profiles have no allow-inside-deny equivalent stated in Facts) or out of scope.
- [ ] **The flow-environment dimension has no codex row.** For claude the harness refuses a confined leaf when the flow sets a variable that defeats the seed (`leaf_confine.py:881-885` `_REFUSED_ENV`: `CLAUDE_CODE_RESTRICTED`, `NODE_OPTIONS`; checked at `:1020-1021`). The brief's *Cases* cover the operator's `config.toml` (a `sandbox_mode` there does not win, and a same-named profile merges). They do not cover the environment that decides which `config.toml` codex reads, or what codex does: `CODEX_HOME` pointing at a directory with a merged same-name profile, `NODE_OPTIONS` reaching the npm `codex` shim, or any codex environment switch for the sandbox. The default rule says "not spawned" only for cells Do recognises. As written, Do may never list this cell, and (a) runs with a scratch `CODEX_HOME` that hides it. Say whether `_unconfinable_env` applies to codex, and give the codex list or state that there is none.
- [ ] **The "no home found" outcome of building the deny conflicts with the default rule.** `_deny_credentials` does not fail when `$HOME` is empty or relative and the system records no home. It prints a note and denies only the locations named by a variable or under `/run` (`leaf_confine.py:654-657`), and a confined claude leaf still runs. For codex the brief says nothing. The default rule ("not spawned") and the bullet "denied where `_deny_credentials` denies it for claude" lead to opposite outcomes here. (A build that *raises* is covered: `:1286-1294` refuses a confined leaf, which matches (c).) Pick one outcome.
- [ ] **Doctor (d) does not cover the version and sandbox-start states, and the claim that codex never counts.** The *Cases* make "codex too old for permission profiles, or its sandbox cannot start" a refusal. Criterion (d) wants doctor's row to be "a required failure for one the harness refuses". But doctor's posture comes from `_check_leaf_readings`, the argv-only reading of the spawn (`doctor.py:1135-1137`, `_check_leaf_posture` `:300-337`). The brief does not say whether doctor probes `codex --version` and sandbox start, so that a too-old or unstartable codex shows MISSING, or reports OK for a leaf that will then be refused at spawn. Separately, `_sandbox_expected` says "codex and gemini have none, so they never count" (`doctor.py:372-373`, and `:382-385`). Once codex is confined by its own sandbox, the brief does not say whether the "leaf sandbox" dependency rows should count a confined codex leaf (for example bwrap/landlock on Linux) or stay silent.
- [ ] **"Confined" is wired as "claude" today, and the Cases don't say how a confined codex leaf avoids that.**
- [ ] **A `read-only` reviewer gets *widened*.**
- [ ] **The scope goes beyond what the issue scoped.**
- [ ] **The approval-policy claim isn't backed by any criterion.**
- [ ] **(b) and the "too old" case can't be checked as written.**
- [ ] size backstop — this slice is behaving oversized: patch is 175 KB (threshold 125 KB); patch touches 26 files (threshold 25). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep the approach, the slice and everything else in the patch as it is: the core fix holds, C4 is green, and the LiveCodex cells ran and passed on the gate host for the reviewer and the advisory. Start from the previous patch.diff and change two things only. 1. A second way to send the leaf's commands to a remote executor is not refused. `_codex_elsewhere` (leaf_confine.py:1227) checks only `CODEX_EXEC_SERVER_URL` and `environments.toml`. With `CODEX_EXEC_SERVER_NOISE_REGISTRY_URL`, `CODEX_EXEC_SERVER_NOISE_ENVIRONMENT_ID` and `CODEX_EXEC_SERVER_NOISE_AUTH_TOKEN` set, `codex exec` goes to that registry while `codex sandbox` still runs locally, so the proof passes and doctor says OK. Refuse the leaf when these are set (refusing any set `CODEX_EXEC_SERVER_*` name is fine), naming the variable and never its value. Add them to `test_a_flow_that_runs_the_commands_elsewhere_is_refused`, for both the reviewer and the advisory, and add a doctor case. Update the two places that list the known routes: docs/05-check.md "What else refuses the leaf" and docs/11-troubleshooting.md. 2. Codex's own login variables stay readable to the re-run code. Add `CODEX_API_KEY` and `CODEX_ACCESS_TOKEN` to `_DENIED_ENV_VARS` (leaf_confine.py), beside `OPENAI_API_KEY`. The list is shared with the claude seed, and that is intended. This is in scope by sign-off decision, although the brief excludes "new credential locations". They must be unset for the COMMANDS only: codex itself must still receive them and be able to log in with them, so do not drop them from the leaf's own environment, and test both halves. Update the variable list in docs/05-check.md and the pinned list in test_driver_slice.py. The LiveCodex cells must again be seen to run and pass on the gate host, not skip.
- By / date: Eduard Ralph / 2026-12-24

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
