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
