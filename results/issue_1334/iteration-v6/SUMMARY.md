# Result — issue 1334 / publisher-commands-hold-no-operator-secret

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: During its session, nothing the claude publisher's model runs or reads gives it a variable of the operator's environment that is not on a short keep-list, or one of the credential files the harness names; and it cannot rewrite what is there at launch and later runs with that environment. The model CLI itself still logs in. Not promised: a credential file the named list misses, and a new file that something later runs (both in Cases). #931 took the forge and git credentials out of this leaf's environment and left everything else in on purpose (`src/pdca_harness/publisher_confine.py:27-42`). So `AWS_SECRET_ACCESS_KEY`, `OPENAI_API_KEY`, a database password, or `HOMEBREW_GITHUB_API_TOKEN` is one `printenv` away from a session whose whole input is downstream of tracker text, and whose output is published as a PR body.
- Success criterion: On a REAL spawn through `leaves.run_publish`, with a `claude`-family command-mode publisher whose executable is a recording script NAMED `claude` (it dumps its argv, its environment and a copy of the file `--settings` names), each in its own test cell:
  (a) **Sandbox on, fail-closed.** The settings handed over have `sandbox.enabled: true`, `allowUnsandboxedCommands: false`, `failIfUnavailable: true`, and carry no `excludedCommands` and no network grant of their own, even when `[leaves.sandbox] unsandboxed_commands` / `network_access` are set. The argv holds `--setting-sources project`, `--strict-mcp-config` and `--settings <file>`.
  (b) **Every inherited variable is withheld from commands unless (c) keeps it.** The parent exports `AWS_SECRET_ACCESS_KEY`, `OPENAI_API_KEY`, `AZURE_OPENAI_API_KEY`, `HOMEBREW_GITHUB_API_TOKEN`, `PGPASSWORD` and `ZZ_UNKNOWN_NAME_1`; each is in `sandbox.credentials.envVars` with `mode: "deny"`. Denied names = the names in the environment the leaf is started with, minus (c), plus `_DENIED_ENV_VARS`, plus the names in the `env` block of the instance's tracked `.claude/settings.json`. A name that is no identifier (`[A-Za-z_][A-Za-z0-9_]*`), such as `BASH_FUNC_x%%` or `npm_config_//registry…:_authToken`, makes Claude Code 2.1.358 reject the whole file. So it is removed from the leaf's process and never written to the policy.
  (c) **The keep-list is never denied:** `PATH`, `HOME`, `USER`, `LOGNAME`, `SHELL`, `PWD`, `TERM`, `COLORTERM`, `LANG`, `LANGUAGE`, `LC_*`, `TZ`, `TMPDIR`, `TMP`, `TEMP`, `VIRTUAL_ENV`, `PDCA_HANDOFF_ROLE`, `PDCA_HANDOFF_STATE`, `PDCA_TARGET`, `PDCA_BUNDLE_ROOT` (`/handoff` finds the bundle by it, `src/pdca_harness/config.py:791`), and the keys `_publisher_scrub_env` sets. New against v2, which kept every `PDCA_*`: any other `PDCA_` name is withheld like the rest (cell: `PDCA_ZZ_TOKEN`). **A tracked `env` block that sets any of these refuses the leaf (f)**, naming the variable and the file, never the value. New against v2, which put such a name on the denied list. Either way out would undo the git scrub: denying `GIT_CONFIG_GLOBAL` sends git back to `~/.gitconfig`, and not denying it lets the tracked value replace the driver's. Cell: a tracked `env` with, in turn, `PATH`, `GIT_CONFIG_GLOBAL`, `GIT_ALLOW_PROTOCOL`, `DBUS_SESSION_BUS_ADDRESS`, `LC_ALL` and `PDCA_TARGET`; the script never runs. The set comes from the keep-list and the scrub's own keys, not from a second list. **The same for a `sandbox.credentials.envVars` deny in the operator's own settings** (the two files (d) carries denies from) that names a kept variable: it refuses the leaf, naming the variable and the files it may stand in. New against v2, where `_carry_operator_denies` put such a name on the denied list. Cell: `GIT_CONFIG_GLOBAL` and `PATH` there. A name there that is no identifier is not written to the policy, as in (b).
  (d) **Credential files are denied** to commands and to the Read tool, and `Read(//proc/**)` with them: what `_deny_credentials` writes, plus the operator's own denies (`_carry_operator_denies`). One exception, for the Read tool only: the folder under `~/.claude/projects` that the CLI names after this leaf's cwd is not denied by name, because the CLI saves the leaf's own oversized tool outputs there. The entries it holds at launch are denied by name instead, and the transcript patterns still apply. For an instance path over 200 characters the CLI shortens that folder's name; each folder that starts with the first 200 is then read as the leaf's own. It holds for each config dir `_claude_config_dirs` finds, so for an exported `$CLAUDE_CONFIG_DIR` too. With `CLAUDE_CODE_PROJECT_DIR_NAME` set, today's deny of the one shared folder stands and the leaf cannot open its saved outputs, as docs 05 says of the Check leaves; docs 03 says it in one clause. The Check, Plan and builder seeds do not change.
  (e) **The CLI's login is untouched.** In the script's own environment every model-provider and cloud key arrives byte for byte, and `HOME` with it (the existing cell `test_publisher_keeps_every_model_provider_key_and_home_byte_for_byte`, `tests/test_leaf_workspace_admission.py:1175`, stays green).
  (f) **No policy, no leaf.** The driver reads the policy file back before launch and compares it with what it wrote. If the policy cannot be built, written or read back as written, or the host's sandbox cannot start (`leaves._sandbox_host_problem`), or the configured argv, the flow's environment or the tracked settings could undo it, the script never runs. One stderr line gives the reason and the ways out, and publish stops with the two texts missing, as it does on an old git.
  (g) **Opt-out.** `[leaves.publisher] sandbox = false` starts the leaf as today, with one stderr line per publish saying it ran unconfined. Only the boolean `false` does this.
  (h) **The leaf cannot write what is there at launch and later runs, or is read, outside its sandbox.** Part of this boundary because the guard hook, the driver and the gates run those files with the operator's environment: a leaf that rewrites one has the secrets one step later. A directory is denied whole, new names in it included (`Edit(//dir/**)` and the directory in `denyWrite`). The policy denies Edit and sandboxed writes on: the policy file; every entry the instance root holds at launch, by name, except the bundle root and this session's `/handoff` state file; `.venv`, `.claude` and `pdca.toml` even where they are absent; every entry of the bundle root except this bundle; every entry of this bundle except `commit-msg.txt` and `pr-description.md` (`patch.diff` above all: publish runs the `host_ci` rows on it with the operator's environment); and each `permissions.additionalDirectories` entry of the tracked settings. `denyWrite` holds LITERAL paths, the `Edit` rules go through `_rule_path`. A directory that holds one of the files the leaf writes is opened up instead, level by level: with `bundle_root = "work/results"` the other entries of `work/` are denied by name, and a bundle root that is the instance root is opened up the same way. A link that leads to such a file, or to a directory above one, gets no rule of its own (its target has its own); where a deny would still cover one, the leaf is refused (f). v2's `_publisher_write_denies` does all this. On Linux, a denied path with a glob character refuses the leaf (f), naming the path. On macOS it does not: the path goes in literally, with the pattern in its `Edit` rule. File tools write nowhere outside the working directories (`permissions.blockWritesOutsideWorkingDirectories`). Cells: `.venv/`, `src/`, `.git/`, another bundle (as a directory) and this bundle's `patch.diff` are denied; a nested bundle root, and a link in the instance root to this bundle; the two texts, the state file and every directory above them are not; a bracketed name refuses.
  (i) **Other families are unchanged but named.** codex, gemini and generic publishers start as today (their existing cells stay green), each with one stderr line saying the harness does not confine this publisher. When the argv names Claude Code (`_names_claude_code`), the line adds: set `family = "claude"`. With `sandbox = false` on such a family it is still this one line and not (g)'s.
  (j) **Doctor says it before publish does.** With a claude publisher and no opt-out, `pdca doctor` requires the sandbox's host tools (`_sandbox_expected`), even when no other leaf needs them, and a required row fails with (f)'s reason when the configured argv, the flow's environment or the tracked settings would stop the leaf. With the opt-out, or an unconfined family, it is a WARN row that names it. Native Windows fails there already: doctor keeps the `bwrap` / `socat` rows as required on every platform but macOS (`src/pdca_harness/doctor.py:1231-1241`). On macOS the row says that the sandbox is unproven there. Found at publish only, and docs 03 says so: the operator's own denies (read or `envVars`), a glob character in a name, a policy that cannot be built, written or read back.
  (k) **An ignored override is ignored whole.** `[families.claude]` keys do not reach a confined launch, and one line says so. New against v2: with `native_guard = false` there, no `gh` shim directory is on the script's `PATH`, because the line says the override is ignored and the built-in profile's own guard hook is in force. In v2 the shim is decided from the overridden profile, before the built-in one is chosen (`leaves.py:8402-8403` on the base).
  Demonstrable by C4-verify on the patch alone, except native Windows (Cases) and what Verification posture lists.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Run the claude-family publisher under a seeded, fail-closed Claude Code sandbox policy that withholds the operator's secrets from its commands and file tools, leaving the CLI process's environment alone. With the write denies by name, the refusals, the opt-out, the stderr lines, the doctor rows and the docs. / out of scope: **comparing the bundle before and after the session** (#1335: `bundle_watch.py`, the `publish` window in `unfinished.py`, every hunk in `publish.py`, `hold.py` and `.gitignore.jinja`, a `run_publish` that returns a bool); confining a codex, gemini or generic publisher (a follow-up issue, filed by the human before #929 closes); every other leaf (#551); dropping any further key from the publisher's process, but for names that are no identifier (b); the forge/git scrub and the no-remote copy (#931, #932); the planted-config check (#933); scanning the two texts for secrets; moving the leaf's cwd off the instance root; widening `_CREDENTIAL_HOME_PATHS` / `_CREDENTIAL_ENV_PATHS`; a `release/0.60` backport.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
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

Review #1334, which confines Claude Code publisher commands and file tools while preserving CLI login and contribution drafting.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable launch contract, the approved boundary, and the separate live evidence owed for vendor enforcement (`brief.md:11`, `brief.md:25`, `brief.md:31`). |
| C2 Reproduction (red pre-fix) | PASS | On the stashed pre-fix tree the recording process started without its required settings file. The three test modules produced 552 assertion failures across 246 tests (`template/tests/test_publisher_leaf_sandbox.py:294`, `gate-logs/C4-verify.log:7373`). |
| C3 Change | PASS | The patch delivers the approved publisher boundary at launch, with a refusal before spawn when policy setup fails, a matching doctor check, and the shipped opt-out (`template/src/pdca_harness/leaves.py:8400`, `template/src/pdca_harness/doctor.py:499`, `template/pdca.toml.jinja:809`). |
| C4 Verification (red→green) | PASS | After restoring the patch, the same three modules plus the confinement boundary suite reported OK across 253 tests with three skips. The frozen gate also ran both legs and recorded the live publisher skip (`gate-logs/C4-verify.log:74`, `gate-logs/C4-verify.log:7374`). |
| C5 Causal adequacy | PASS | The production spawn tests cover both loaded deny sources, both linked path resolutions, and the linked-worktree case against real Git. They exercise the launch boundary identified in the brief, including fail-closed refusal (`template/tests/test_publisher_leaf_sandbox.py:243`, `template/tests/test_publisher_leaf_sandbox.py:769`, `template/tests/test_publisher_leaf_sandbox.py:1013`, `template/tests/test_publisher_leaf_sandbox.py:1529`). |
| T1 Structure | PASS | The confinement module still passes the import-boundary suite, and the driver makes the launch decision before the model runs (`template/tests/test_publisher_confine_boundary.py:9`, `template/src/pdca_harness/leaves.py:8363`). |
| T2 Shape | PASS | Local lint, the 82-page render and internal-link audit, the docs checker tests, and the permission-mode tests passed. The two frozen docs logs agree, and the shared-folder deadline is documented (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `docs/03-plan.md:617`). |
| T3 Runtime | PASS | The frozen root and offline driver suites reported OK across 62 and 4,898 tests respectively. Targeted reruns passed, including the real nested sandbox and publisher keyring cells (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`, `template/tests/test_leaf_sandbox_install.py:1301`, `template/tests/test_leaf_workspace_admission.py:1251`). |
| T4 Contribution | N/A | The contribution texts are drafted after Check. The gate recorded the expected absence and reruns the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art pass is sufficient for sign-off — the brief identifies affected source paths and merged and rejected work, while the review copy has one synthetic commit and no remote for independent corroboration (`brief.md:58`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm authenticated Claude Code enforces the policy and the interactive publisher remains usable — Linux sandbox preflight passed, and the offline recorder establishes the driver's handoff to the CLI. Vendor enforcement, login, saved outputs, `/handoff`, and the STOP hook still need live evidence (`template/tests/test_publisher_leaf_sandbox.py:1761`, `brief.md:25`). |

For sign-off, run the headless cell from `template/` on a sandbox-capable host with a logged-in Claude Code and dummy test credentials. Confirm the confined run blocks the protected reads and writes and produces both texts, and the opt-out control establishes that the dummy values are reachable where expected. A skipped cell leaves the decision open.

```sh
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_publisher_leaf_sandbox.RealClaudePublisher
```

For the interactive leg, use a fresh accepted test bundle with both contribution texts absent in the patched instance, with its normal bundle inventory. Set `[leaves.publisher]` to the Claude publisher agent with `interactive = true` and run `pdca publish --dry-run <test-issue-id>`. Confirm login, creation of both texts, Read access to a saved oversized output from a harmless command, and successful `/handoff`. Exercise the STOP hook with a recording `gh` stand-in and no real PR, and confirm the hook blocks `gh pr ready` before the stand-in runs. The launch configuration and dry-run entry point are in `template/pdca.toml.jinja:797` and `docs/08-command-reference.md:179`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: publisher sandbox (issue #1334, round 6)

The main claim stands: I could not refute the four round-5 fixes or the red→green evidence. Three
points are left. One is a missed deny shape, one is a docs sentence that is not true, and one is
the live evidence that is still owed.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:946`: an operator deny of the
  form `Read(<name>/**)` that covers the bundle does not stop the leaf. `_read_patterns` adds the
  any-depth `**/` only when the rule has no slash. Claude Code's permissions page ("How deep a
  pattern matches") says a deny with one directory before `/**` also matches at any depth under the
  cwd.
  **Failing cases**, run through `leaves.run_publish` with the test file's own fixtures:
  `Read(issue_1/**)` in `~/.claude/settings.json` or in `.claude/settings.local.json` starts the
  leaf, while `Read(issue_1)` and `Read(**/issue_1/**)` are refused. With
  `bundle_root = "work/results"`, `Read(results/**)` starts it too, while `Read(results)` is refused.
  The rule is carried into the policy, so by that documentation the Read tool cannot open the
  bundle. The brief's Cases line wants (f) here, naming the path and the rule. The effect is a
  wasted session with no reason given, not a leak. Treat `<one name>/**` like a bare name, and add
  both rows to the cell at `template/tests/test_publisher_leaf_sandbox.py:1107`.

- NEEDS-HUMAN [impl] — `docs/03-plan.md:874`: "Three things do that" is not a complete list of how
  the leaf's commands can reach a domain. `--permission-mode auto` is a fourth. The driver accepts
  it for this leaf (`template/src/pdca_harness/leaf_confine.py:1389`), and I confirmed the leaf
  starts with it and with no `network` key in its policy. Claude Code's permission-modes page says
  that under `auto` Claude can name hosts on a sandboxed command, and that a list the classifier
  approves opens those hosts for that command. So with no domain allowed anywhere, a command could
  still send out a file the named list misses, such as `~/.vault-token`, if the classifier agrees.
  Name `auto` in that item. The same pages say `sandbox.network.strictAllowlist: true`, given by
  `--settings`, refuses such a host list. Setting it would be a policy choice outside this brief;
  the defect here is the sentence.

- NEEDS-HUMAN [human] — `template/tests/test_publisher_leaf_sandbox.py:1761`: nothing in this round
  shows that Claude Code enforces the policy. `RealClaudePublisher` is the one skipped cell in
  `gate-logs/C4-verify.log` (116 run, 1 skipped), and I did not run it: it needs a login and makes
  model calls. The C4 pass shows only that the policy is written and handed over. The live run
  (`PDCA_TEST_LIVE_SANDBOX=1`) and one interactive publish on this instance are still owed at
  sign-off, as the brief says.

## Minor, no action asked

- `template/src/pdca_harness/leaf_confine.py:912`: replacing the `os.X_OK` test with "exists" breaks
  no cell. A `NESTED` row (`template/tests/test_publisher_leaf_sandbox.py:734`) where `objects` is a
  plain file would catch it. The code itself is right.
- `template/src/pdca_harness/leaf_confine.py:1806`: dropping `if root is not None`, which keeps the
  new exception screen off the Do builder, breaks no cell in the publisher or the builder test file.

## Tried, and could not refute

- **Red→green.** On a scratch copy of the base, 112 of the 116 new tests do not pass: 111 fail on
  assertions with no import error, and the live one is skipped. The 4 that pass are green before the
  fix for a stated or evident reason (the CLI keeps its keys, the Check-leaf policy, the old-git
  refusal, the stub). On the target, 115 pass and 1 is skipped. The tests drive the production
  `leaves.run_publish`, not a copy, and the target tree matches `patch.diff`.
- **Exception rules** (round 5, point 1). Both option spellings, `--opt=V`, comma and blank lists,
  odd blanks, `./!` and tool-name patterns are all refused, and doctor gives the same reason.
  `Read(.//!x)` passes, but it does not open with `!` once the `./` is gone. The docs' account of
  Claude Code's own `!` rule matches the vendor page.
- **Git directory discovery** (round 5, point 2). In 1,500 generated `.git` layouts inside a linked
  worktree (`HEAD`, `HEAD` links, `commondir`, `.git` files), compared with real git 2.53.0, git
  never used a directory that the harness missed.
- **Guards without a cell** (round 5, point 3). Removing either half of the check in `_leads_inside`
  now fails a cell. So does undoing the `HEAD` link fix, or removing the tracked-settings exception
  check.
- **Scale and odd names.** About 400 bundles, 3,000 project folders and 500 root files build a
  policy in 0.24 s. Looping and dangling links, a FIFO, a directory without permissions, and
  parentheses or a line break in a name caused no crash and no refusal.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: correctness and simplification

One finding, for the builder.

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaf_confine.py:1158`: an operator's own exception written `Read(./!x)` is copied into the publisher's policy instead of being left out.
  - **Cause:** `_own_settings` detects an exception with `path.lstrip().startswith("!")`. The patch's other detector, `_EXCEPTION_RULE` (`leaf_confine.py:1402`), also counts a `!` after `./`. It refuses the leaf for that spelling in the tracked settings and in `--disallowedTools`.
  - **Effect:** the rule lands in the same `permissions.deny` list as the harness's own denies and those from the operator's other file. By the patch's own reasoning it could take paths out of them there. Nothing is printed, although `docs/03-plan.md:635` says an exception is left out and named on stderr. Whether Claude Code honours the exception was not tested.
  - **Evidence:** in a scratch copy, I changed `Read(!sample.env)` to `Read(./!sample.env)` in `template/tests/test_publisher_leaf_sandbox.py:554`. That cell then failed, with `"Read(./!sample.env)"` in the policy handed to the leaf.
  - **Same class:** `Grep(!x)` and `Glob(./!x)` are carried as written by the `tools.append(rule)` branch (`leaf_confine.py:1152`), before any exception check. `_EXCEPTION_RULE` refuses both in the tracked file.
  - **Fix:** test each operator deny rule of a reading tool with `_EXCEPTION_RULE` before that branch, so there is one definition of an exception. Add cells for the `./!` spelling and for a `Grep` rule, in both settings files.

## Checked, no finding

- **Git directory discovery** (`leaf_confine.py:867`, `:897`): compared with `git rev-parse --absolute-git-dir` on 15 nested layouts, including a linked `HEAD`, a linked `.git`, missing `objects`, reftable and a dangling link. Every directory git chose was in the list, allowing for links and `..` in the spelling.
- **Tests:** `tests.test_publisher_leaf_sandbox` and `tests.test_publisher_confine_boundary` pass on the patched tree (123 run, 1 skipped). The skip is the live Claude Code class, so enforcement by the real CLI is still unproven, as the brief says.
- **Reuse and efficiency:** the builder's argv screen and settings reader were moved and shared, not copied. Apart from the two exception detectors above, I found no cleanup worth a round.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm the recorded prior-art pass is sufficient for sign-off — the brief identifies affected source paths and merged and rejected work, while the review copy has one synthetic commit and no remote for independent corroboration (`brief.md:58`).
- [ ] Validation — fitness-to-purpose — Confirm authenticated Claude Code enforces the policy and the interactive publisher remains usable — Linux sandbox preflight passed, and the offline recorder establishes the driver's handoff to the CLI. Vendor enforcement, login, saved outputs, `/handoff`, and the STOP hook still need live evidence (`template/tests/test_publisher_leaf_sandbox.py:1761`, `brief.md:25`).
- [ ] `template/src/pdca_harness/publisher_confine.py:946`: an operator deny of the form `Read(<name>/**)` that covers the bundle does not stop the leaf. `_read_patterns` adds the any-depth `**/` only when the rule has no slash. Claude Code's permissions page ("How deep a pattern matches") says a deny with one directory before `/**` also matches at any depth under the cwd. **Failing cases**, run through `leaves.run_publish` with the test file's own fixtures: `Read(issue_1/**)` in `~/.claude/settings.json` or in `.claude/settings.local.json` starts the leaf, while `Read(issue_1)` and `Read(**/issue_1/**)` are refused. With `bundle_root = "work/results"`, `Read(results/**)` starts it too, while `Read(results)` is refused. The rule is carried into the policy, so by that documentation the Read tool cannot open the bundle. The brief's Cases line wants (f) here, naming the path and the rule. The effect is a wasted session with no reason given, not a leak. Treat `<one name>/**` like a bare name, and add both rows to the cell at `template/tests/test_publisher_leaf_sandbox.py:1107`.
- [ ] `docs/03-plan.md:874`: "Three things do that" is not a complete list of how the leaf's commands can reach a domain. `--permission-mode auto` is a fourth. The driver accepts it for this leaf (`template/src/pdca_harness/leaf_confine.py:1389`), and I confirmed the leaf starts with it and with no `network` key in its policy. Claude Code's permission-modes page says that under `auto` Claude can name hosts on a sandboxed command, and that a list the classifier approves opens those hosts for that command. So with no domain allowed anywhere, a command could still send out a file the named list misses, such as `~/.vault-token`, if the classifier agrees. Name `auto` in that item. The same pages say `sandbox.network.strictAllowlist: true`, given by `--settings`, refuses such a host list. Setting it would be a policy choice outside this brief; the defect here is the sentence.
- [ ] `template/tests/test_publisher_leaf_sandbox.py:1761`: nothing in this round shows that Claude Code enforces the policy. `RealClaudePublisher` is the one skipped cell in `gate-logs/C4-verify.log` (116 run, 1 skipped), and I did not run it: it needs a login and makes model calls. The C4 pass shows only that the policy is written and handed over. The live run (`PDCA_TEST_LIVE_SANDBOX=1`) and one interactive publish on this instance are still owed at sign-off, as the brief says.
- [ ] `template/src/pdca_harness/leaf_confine.py:1158`: an operator's own exception written `Read(./!x)` is copied into the publisher's policy instead of being left out.
- [ ] **An operator's own env deny that names a keep-list variable, or a non-identifier.** (d) carries "the operator's own denies (`_carry_operator_denies`)". That function also appends every name in the operator's `sandbox.credentials.envVars`, checking only that it is a non-empty string (`leaf_confine.py:891`, with the names collected in `_operator_denies`).
- [ ] **Enterprise managed settings are never mentioned.** `docs/05-check.md:1726-1734` says Claude Code always loads `managed-settings.json` whatever `--setting-sources` says, and that its `sandbox.excludedCommands` widens the leaf. That gets round (a)'s "no `excludedCommands`".
- [ ] **The saved-outputs exception in (d) covers only the default config dir.** It names "the folder under `~/.claude/projects` that the CLI names after this leaf's cwd". The target distinguishes two more states:
- [ ] **(h) assumes the bundle root is a direct child of the instance root, and that no other entry links to it.** The rule is "every entry the instance root holds at launch, by name, except the bundle root".
- [ ] **(j) covers fewer refusals than (f).** (j) is headed "Doctor says it before publish does", but its required row fails only for the configured argv, the flow's environment or the tracked settings, plus the missing host tools. These refusals are unsaid for doctor:
- [ ] **Two smaller cells have no stated outcome.**
- [ ] **The Goal and Invariant promise more than the chosen route delivers, and the gap is known.** The Goal says "Nothing the claude publisher's model can run or read gives it the operator's … secrets". The Invariant says it is "Stated over what the leaf can reach, not over names, so no list of vendors can satisfy it". But for files, criterion (d) is exactly such a list ("what `_deny_credentials` writes"), and Scope puts widening `_CREDENTIAL_HOME_PATHS` out. The target calls that list "A NAMED MINIMUM, not the invariant" (`src/pdca_harness/leaf_confine.py:130`). It leaves readable, on purpose, `~/.vault-token`, `~/.cache/huggingface/token`, `~/.m2/settings.xml`, `gradle.properties` and Composer's `auth.json` (`leaf_confine.py:134-143`; `docs/05-check.md:1191-1208`). A shell profile that exports a key (`~/.bashrc`) and `~/.pgpass` are not on the list either. The reason given for leaving those files out is that a Check re-run builds with those tools, and the brief never asks whether it holds for a publisher that only writes prose. The one mention in Cases ("a credential file the named list misses") names none of them. Revise: either narrow the Goal and Invariant to "no inherited environment variable, and none of the named credential files", or decide on a stricter file rule for this leaf. Name the known readable files in the brief and in docs 03.
- [ ] **The accepted "NEW name" gap is also a route to the secrets, and the brief describes it only as a publish-integrity problem.** (h) denies the instance root's existing entries by name, so a new file at the root stays writable. The Cases row says a planted name can "change what publish pushes". But the shipped Makefile runs `$(PYTHON) -m pdca_harness.cli` from that root (`Makefile:23-25`), and `-m` puts the current directory first on `sys.path` (confirmed with `python3 -m site`), ahead of `PYTHONPATH=src` and the standard library. So a planted `json.py` at the root should be imported by the next `make` target that uses `$(PDCA)`, outside the sandbox and with the operator's full environment. (I confirmed the path order; I did not run a planted file.) `docs/08-command-reference.md:18` documents the same form for a source checkout. That defeats the Goal one step later. Revise: deny new root-level names, or start the driver without the current directory on the path, or state in the brief and docs 03 that this gap can expose the secrets.
- [ ] **(c) keeps all of `PDCA_*`, which breaks the brief's own deny-by-default rule.** The fail-closed Case says "a variable not on the keep-list is withheld", but the wildcard means any operator or instance variable with that prefix, such as a `PDCA_TRACKER_TOKEN`, is never denied, whatever it holds. The brief's own reason for keeping the prefix is that `/handoff` "needs only `PDCA_*`". The handoff contract's own variables are `PDCA_HANDOFF_ROLE` and `PDCA_HANDOFF_STATE` (`src/pdca_harness/handoff.py:57-59`), beside `PDCA_TARGET`, which the driver sets. Revise: list the names the leaf needs, withhold the rest, and add a cell with an unknown `PDCA_ZZ_TOKEN`.
- [ ] **(f) turns a setup the docs treat as normal into a failed publish.** A non-empty `sandbox.excludedCommands` in the tracked `.claude/settings.json` means the publisher is not started. `docs/05-check.md:1769-1773` calls that same key in that same file "*your* gate workaround", which leaves simply do not inherit. Its remedy, moving the key to `.claude/settings.local.json`, takes the operator's shared setting out of the tracked file. `permissions.defaultMode` refuses as well. Supersedes does not list docs 05, and no Case covers an existing instance that upgrades and finds publish stopped. Revise: add that upgrade Case, list docs 05 among the text to change, and say why a refusal is needed here.
- [ ] **(h) is a second change with its own threat model.** The Goal, the slug and #929 as the brief describes it are about secrets the publisher can read. (h) is about protecting files: the instance's entries, sibling bundles, this bundle's `patch.diff`, `additionalDirectories`, the glob refusal and the `--add-dir` handling for a linked bundle root. The Ordering note defends keeping "the policy, its flags, the refusals and the opt-out" whole, and does not mention the write denies. If the reason is that a file changed now and run later, outside the sandbox, leaks the secrets, the brief should say so, and then the "NEW name" finding above weighs more. Otherwise (h) belongs with #1335 or in its own issue. This matters because the brief already expects the sizer to say `oversized` "again".
- [ ] **No repeatable check covers the outcome itself, only the handover.** The criterion is "Demonstrable by C4-verify on the patch alone", but C4 only shows that a recording script received a JSON file. Whether a denied variable is really absent rests on an unscripted hands-on check. The repo already has a pattern for this: `RealClaudeSandbox` (`tests/test_builder_sandbox_claude.py:2309-2322`) drives the real CLI and is marked "Required evidence for sign-off; not a gate". Revise: ask for an opt-in live cell of that kind for the headless publisher, with listed probes (a denied variable, a denied file by Read and by `cat`, `/proc/$PPID/environ`, a write to `patch.diff`). Keep the manual step for the interactive run.
- [ ] **macOS contradicts the fail-closed rule.** Cases says a claude-family publisher "the driver cannot show it confined is not started", but also "macOS → no host check", and Verification posture says macOS was "Not shown anywhere". `_sandbox_host_problem` returns `""` for every platform that is not Linux (`src/pdca_harness/leaves.py:3942-3943`), so a Mac starts the leaf with no evidence about its sandbox beyond `failIfUnavailable`. Revise: say that macOS relies on the vendor's `failIfUnavailable` alone, and have docs 03 and the doctor row say it is unproven there.
- [ ] **The tracker record was not available, so the brief's claims about it are unchecked.** This run's input directory held only `brief.md`: no `notes.json`, no `sources/`, no `dependency-state.json`. I could not check that the defect matches the thread, that no comment was ignored, that "Confirmed by the human at #929's Plan" is on record, or the states of #1335, #551, #1251 and #1293. This matters most for Supersedes, where the brief narrows #929's first "Done when" item from "does not reach the publisher leaf" to "does not reach anything the leaf's model runs or reads", and leaves the tracker comment recording that to a later human step. Compare that narrowing with the thread before Do starts.
- [ ] **Do is told to start from a patch this review could not see, and its red/green evidence is for a different change.** The brief says v2 "applies clean" and that v2's test file ran red then green. v2 is not in these inputs. This plan also differs from v2: it takes out #1335's part and adds behaviour marked "New against v2" in (c) and (k). So the cited `gate-logs/C4-verify.log` says nothing about the trimmed patch or those two criteria. Revise: confirm Do can read `results/issue_929/iteration-v2/patch.diff`, and require a fresh red and green run that names the (c) and (k) cells.
- [ ] size backstop — this slice is behaving oversized: patch is 297 KB (threshold 125 KB); patch touches 33 files (threshold 25); 5 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): The approach stands: keep this patch and the slice whole (the size backstop was weighed; no split), and fix only these small points on top of it. Do not reopen anything else. 1. Operator deny of the form `Read(<name>/**)` (main reason). Claude Code matches it at any depth under the cwd (its permissions page, "How deep a pattern matches"), but `_read_patterns` (`publisher_confine.py:946`) adds the any-depth `**/` only when the rule has no slash. So `Read(issue_1/**)` in `~/.claude/settings.json` or `.claude/settings.local.json` starts the leaf though it covers the bundle; the brief's Cases want (f). Treat `<one name>/**` like a bare name and refuse, naming the path and the rule. Add cells at `test_publisher_leaf_sandbox.py:1107`: `Read(issue_1/**)` in both settings files, and `Read(results/**)` with `bundle_root = "work/results"`. 2. Two definitions of an exception. `_own_settings` (`leaf_confine.py:1158`) looks only for a path that opens with `!`, so an operator's `Read(./!x)` is copied into the policy without a word, while `Read(!x)` is left out and named. Use `_EXCEPTION_RULE` (`leaf_confine.py:1402`) there as the one definition, before the `tools.append(rule)` branch (`:1152`), so that `Grep(!x)` / `Glob(./!x)` are left out and named too. Add cells for `Read(./!x)` and `Grep(!x)` in both settings files. 3. Docs only. `docs/03-plan.md:874` ("Three things do that") leaves out `--permission-mode auto`: under it Claude can name hosts on a sandboxed command, and a list the classifier approves opens them for that command. Name it. Do not set `sandbox.network.strictAllowlist`; that is a policy choice outside this brief. 4. Tests only; the code is right. Two guards whose removal breaks no test: the `os.X_OK` check (`leaf_confine.py:912`; a `NESTED` row where `objects` is a plain file), and `if root is not None` (`leaf_confine.py:1806`), which keeps the exception screen off the Do builder. Still owed at the next sign-off, not done in this one: the live test (`PDCA_TEST_LIVE_SANDBOX=1`, class `RealClaudePublisher`), which has never been run, and one interactive publish on this instance with the patched harness (its publisher is configured headless today).
- By / date: Eduard Ralph / 2026-12-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 15 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
