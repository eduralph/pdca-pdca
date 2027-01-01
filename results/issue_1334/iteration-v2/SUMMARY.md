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

Review the fail-closed Claude publisher sandbox that protects operator credentials and existing publish inputs while preserving CLI login and contribution drafting.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm merged-history coverage for `config.py` and `doctor.py` — the Plan defines the boundary and records prior art by path, but names merged results only for confinement modules. The one-commit target cannot settle the remaining coverage (`brief.md:11`, `brief.md:58`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the normal publisher spawn recorded no settings file. The focused run executed 211 tests and failed at the expected policy assertions (`template/tests/test_publisher_leaf_sandbox.py:249`, `gate-logs/C4-verify.log:77`). |
| C3 Change | PASS | The patch delivers the scoped Claude launch policy, refusal and opt-out through the publisher entry point, with the bundle comparison still assigned to #1335 (`template/src/pdca_harness/leaves.py:8309`, `brief.md:31`). |
| C4 Verification (red→green) | PASS | After restoring the production patch, the same 211-test run reported 210 passes and the opt-in live skip. The frozen gate also ran both legs and reached the same verdict for policy delivery (`template/src/pdca_harness/leaves.py:8400`, `gate-logs/C4-verify.log:3454`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the whole-folder Read deny for a shared project directory — the recorder confirmed that when `CLAUDE_CODE_PROJECT_DIR_NAME` equals the default folder name, the policy denies only existing entries and leaves later shared outputs potentially readable (`template/src/pdca_harness/leaf_confine.py:644`, `template/src/pdca_harness/leaf_confine.py:707`, `template/tests/test_publisher_leaf_sandbox.py:476`). |
| T1 Structure | PASS | The confinement module retains its import boundary, and the publisher opt-out is declared in the shipped template. The boundary tests passed (`template/tests/test_publisher_confine_boundary.py:219`, `template/pdca.toml.jinja:805`). |
| T2 Shape | PASS | Local lint, the 82-page render and link audit, both docs-check suites, and the base link and ADR scanners passed. Both frozen docs logs independently show the lint and render audit passing (`.github/workflows/docs-check.yml:44`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen run completed 62 root and 4,863 driver tests with six driver skips. The local 216-test peer run passed with six skips, and the keyring and installed-bwrap cases each passed locally (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3903`, `template/tests/test_leaf_workspace_admission.py:1251`, `template/tests/test_leaf_sandbox_install.py:1301`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The deferred audit runs again at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Limit both live probe legs to emitting a dummy marker result — the current opt-out control reads the full parent environment from a process that inherits the operator's login environment, which can expose real credentials to the model and transcript (`template/tests/test_publisher_leaf_sandbox.py:1174`, `template/tests/test_publisher_leaf_sandbox.py:1203`, `template/tests/test_publisher_leaf_sandbox.py:1225`, `template/tests/test_publisher_leaf_sandbox.py:1267`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to ship after the corrected live headless probe and interactive publish — Claude Code 2.1.358 and the host sandbox preflight passed, while the recorder and frozen gates establish policy delivery only. The logged-in model call and real instance exercise remain outstanding (`brief.md:25`, `template/tests/test_publisher_leaf_sandbox.py:1149`). |

The production-path scanner found the new test importing `pdca_harness`. The focused run independently exercised `leaves.run_publish` through the recording executable. Review of the diff found no capability probe masking an eager or load-time cause. The shared-directory finding comes from inspecting the emitted policy for a dummy fixture. In that run the existing entry had a Read deny and the shared folder had none (`gate-logs/C5-prod-path.log:10`, `template/tests/test_publisher_leaf_sandbox.py:197`).

The Plan records merged confinement changes and closed or rejected work by path, including the withdrawn name-based approach. The supplied Git history contains only the synthetic base and has no remote, so the recorded search is the evidence available for that history (`brief.md:58`, `template/docs/INTEGRATION.md.jinja:106`).

For sign-off, run `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_publisher_leaf_sandbox.RealClaudePublisher` from `template/` once the live probe emits only the dummy result. Use a logged-in test profile on a host with a working sandbox, and require a completed test. From the configured instance with an accepted bundle and both contribution texts absent, run `pdca publish --dry-run 1334` with the publisher configured as interactive. Confirm login, creation of both texts, Read access to a saved oversized output, successful `/handoff`, and a native STOP refusal of `gh pr ready` before any forge action. Use a non-existent draft identifier for the guard check (`template/src/pdca_harness/publish.py:89`, `docs/08-command-reference.md:179`, `brief.md:25`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue_1334

I could not refute the approach or the five carry-forward points. I found one fail-open input,
three tested-by-nothing refusals, and one thing that stays unproven here.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:881` (`_globbed`), used at
  `:874`, with the path written at `:1023-1024`: **a name that is not valid UTF-8 is listed as
  denied but is not denied, and the leaf starts.** Criterion (h) wants every entry denied by name,
  and a path that can't be denied should refuse the leaf (f). `_globbed` only looks for glob
  characters.
  - Failing case: put a file named `caf\xe9.sh` (Latin-1) in the instance root, in `results/` or
    in the bundle. `run_publish` starts the leaf with no refusal line. The policy holds
    `…/caf\udce9.sh`, a lone surrogate. Python finds all three files under those strings.
    `node` reading the same JSON finds none, because it encodes the surrogate as `EF BF BD`.
  - The `Edit(...)` rule carries the same string, so the file-tool deny misses too.
  - Limit: shown with `node`, not with Claude Code itself, which could not run here.
  - Severity: low, since such names are rare. Fix: refuse in `_globbed` when a path holds a
    surrogate, on every platform, and add a cell.

- NEEDS-HUMAN [impl] — `template/tests/test_publisher_leaf_sandbox.py`: **three refusals have no
  cell**, the same class as sign-off point 4. I removed each in a copy. The whole file stayed
  green, and a publish that was refused before then started:
  - `publisher_confine.py:954` (`_as_applied`): an operator deny `Read(~/lnk/**)`, where `~/lnk`
    links to the instance root.
  - `leaf_confine.py:1408` (the `path.replace("\\", "")` spelling): a tracked allow rule
    `Edit(\~/bin/**)`.
  - `leaf_confine.py:1052` (the `i` flag of `_EDIT_RULE`): a tracked allow rule `edit(~/bin/**)`.
  - Also untested, in the other direction: `publisher_confine.py:960` (`given_back`). Without it, an
    operator `denyRead` above the instance with an `allowRead` for the instance is refused wrongly.
  - The shipped code handles all four correctly. Low severity: add the cells if there is another round.

- NEEDS-HUMAN [human] — `template/tests/test_publisher_leaf_sandbox.py:1149`
  (`RealClaudePublisher`): **that Claude Code enforces this policy is still unproven.** The green
  leg of C4 reports `OK (skipped=1)` (`gate-logs/C4-verify.log:76`), and a skip is no evidence.
  I could not run it: nested user namespaces are blocked in my sandbox and I have no login. So
  my verdict covers only the harness's half. The brief lists two things as owed at this sign-off:
  the live run (`PDCA_TEST_LIVE_SANDBOX=1`) and one interactive publish on this instance.

## Attempted, could not refute

- **Red→green.** I re-ran the new file on two copies of the target. Without the fix: 81 tests, 258
  failures, no errors. With it: 81 pass, 1 skipped. That matches the C4 log. The cells drive the real
  `leaves.run_publish` and read what a spawned script recorded.
- **Weak tests.** I made 29 mutations of the new code and 21 were caught. Four of the eight
  survivors are listed above. The other four are `leaf_confine.py` path-normalising or no-home
  details and an equivalent guard in `open_up`.
- **Sign-off point 1, `Edit(...)` rules** (`leaf_confine.py:1398`). I tried about 30 spellings:
  escapes, `..` after a glob, unclosed parentheses, `${HOME}`, comma and blank lists. The CLI's own
  schema text (2.1.358) says only `Edit(...)` allow rules merge into the write paths.
  `Edit(file_path:~/bin/**)` passes the screen, but the CLI's text describes that
  `Tool(param:value)` form for deny and ask rules only.
- **Sign-off points 2 to 5.** The `WebFetch(domain:…)` text is in docs 03. Removing the
  linked-text refusal, `CLAUDE_CONFIG_DIR`, `KUBECONFIG` or the credential-path names now breaks
  tests. The live `/proc` step needs an observed denial or a control that finds the value.
- **Hosts with no sandbox tools, such as a plain CI runner.** The gates ran on a host that has them. I ran
  the 65 affected test files with no `bwrap` or `socat` on `PATH`, before and after the fix. Both
  legs fail the same two cells, which the brief already names as sandbox artefacts. No regression.
- **Scale.** With about 390 bundles the policy has 401 write denies, is 63 KB, and publish takes 0.1 s.
  Whether the CLI accepts that many is part of the live check.
- **Headless and memory-capped launches.** Every variable the script received was either withheld
  or on the keep-list.
- **Moved code.** Every function, class and constant `leaves.py` defined before still resolves there.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: correctness and simplification

One defect worth fixing and one small false refusal. Paths are on `$PDCA_TARGET`. I read the full patch, ran the new test file there (81 tests, OK, 1 skipped: the live `RealClaudePublisher` cell), and probed the new screens with cases of my own.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:1001` (via `template/src/pdca_harness/leaf_confine.py:889-892`): **the publisher starts without the operator's own denies when their settings file cannot be read.** `_operator_denies` catches the parse or read error, prints "the leaf runs under the harness's alone", and continues. This patch makes that path serve the publisher, and extends it to `.claude/settings.local.json`.
  - Reproduced: with `{"permissions":{"deny":["Read(~/private/**)"]},}` (a trailing comma) in either `settings.local.json` or `~/.claude/settings.json`, `run_publish` started the leaf, with no deny for `~/private`.
  - Why it matters: the brief's (d) promises these denies and its last Cases rule is fail-closed. The same fault in the tracked `settings.json` does refuse the leaf. `docs/03-plan.md:614` states the carried denies without this exception, and no cell covers it.
  - Suggested fix: for the publisher only, raise `ValueError` when one of the `_operator_settings` files is there but unreadable, so it takes the existing "not started" path. Leave the Check leaves' best-effort behaviour alone. Add a cell per file.

- `template/src/pdca_harness/leaf_confine.py:1386`: minor, fails closed. The test for `..` after a wildcard is a substring test on the joined path, not a test for a `..` component. A rule that stays inside the instance, such as `Edit(docs/*..md)`, therefore refuses the leaf with a message saying it may write outside (reproduced). `if ".." in parts[cut:]` is both simpler and exact.

## Checked, no finding

- **Edit-rule screen:** `~`, `//`, `../`, symlinked, escaped, unclosed and variable paths are refused from both the argv and the tracked settings; bare `Edit` / `Write` and inside paths pass.
- **Write denies:** nested, linked and external bundle roots, and texts that are links, behave as the brief's (h) says.
- **Launch order:** refusals come before the target copy is built, and a policy failure after that still discards the copy through `finally`.
- **Code moved from `leaves.py` to `leaf_confine.py`:** behaviour is unchanged for the builder, apart from the wording "leaf's sandbox" in one message.
- **Reuse:** the argv screen, settings reader and `Edit` rule writer are shared with the builder instead of copied.

Not verified here: that Claude Code enforces the policy. The live cell was skipped in my run, so it is no evidence for that half.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm merged-history coverage for `config.py` and `doctor.py` — the Plan defines the boundary and records prior art by path, but names merged results only for confinement modules. The one-commit target cannot settle the remaining coverage (`brief.md:11`, `brief.md:58`).
- [ ] C5 Causal adequacy — Preserve the whole-folder Read deny for a shared project directory — the recorder confirmed that when `CLAUDE_CODE_PROJECT_DIR_NAME` equals the default folder name, the policy denies only existing entries and leaves later shared outputs potentially readable (`template/src/pdca_harness/leaf_confine.py:644`, `template/src/pdca_harness/leaf_confine.py:707`, `template/tests/test_publisher_leaf_sandbox.py:476`).
- [ ] T5 Judgment — Limit both live probe legs to emitting a dummy marker result — the current opt-out control reads the full parent environment from a process that inherits the operator's login environment, which can expose real credentials to the model and transcript (`template/tests/test_publisher_leaf_sandbox.py:1174`, `template/tests/test_publisher_leaf_sandbox.py:1203`, `template/tests/test_publisher_leaf_sandbox.py:1225`, `template/tests/test_publisher_leaf_sandbox.py:1267`).
- [ ] Validation — fitness-to-purpose — Decide whether to ship after the corrected live headless probe and interactive publish — Claude Code 2.1.358 and the host sandbox preflight passed, while the recorder and frozen gates establish policy delivery only. The logged-in model call and real instance exercise remain outstanding (`brief.md:25`, `template/tests/test_publisher_leaf_sandbox.py:1149`).
- [ ] `template/src/pdca_harness/publisher_confine.py:881` (`_globbed`), used at `:874`, with the path written at `:1023-1024`: **a name that is not valid UTF-8 is listed as denied but is not denied, and the leaf starts.** Criterion (h) wants every entry denied by name, and a path that can't be denied should refuse the leaf (f). `_globbed` only looks for glob characters.
- [ ] `template/tests/test_publisher_leaf_sandbox.py`: **three refusals have no cell**, the same class as sign-off point 4. I removed each in a copy. The whole file stayed green, and a publish that was refused before then started:
- [ ] `template/tests/test_publisher_leaf_sandbox.py:1149` (`RealClaudePublisher`): **that Claude Code enforces this policy is still unproven.** The green leg of C4 reports `OK (skipped=1)` (`gate-logs/C4-verify.log:76`), and a skip is no evidence. I could not run it: nested user namespaces are blocked in my sandbox and I have no login. So my verdict covers only the harness's half. The brief lists two things as owed at this sign-off: the live run (`PDCA_TEST_LIVE_SANDBOX=1`) and one interactive publish on this instance.
- [ ] `template/src/pdca_harness/publisher_confine.py:1001` (via `template/src/pdca_harness/leaf_confine.py:889-892`): **the publisher starts without the operator's own denies when their settings file cannot be read.** `_operator_denies` catches the parse or read error, prints "the leaf runs under the harness's alone", and continues. This patch makes that path serve the publisher, and extends it to `.claude/settings.local.json`.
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
- [ ] size backstop — this slice is behaving oversized: patch is 228 KB (threshold 125 KB); patch touches 33 files (threshold 25). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): The approach stands: keep this patch and the slice whole (the size backstop was weighed; no split), and fix these five points on top of it. Do not reopen anything else. 1. Operator denies fail open (main reason). When `~/.claude/settings.json` or `.claude/settings.local.json` is there but cannot be read or parsed, `_operator_denies` (`leaf_confine.py:889-892`) prints a warning and continues, so the publisher starts without the operator's own denies (`publisher_confine.py:1001`). That breaks (d) and the fail-closed rule. For the publisher only, refuse the leaf (f), naming the file. Leave the Check leaves' best-effort behaviour as it is. Add a cell per file, and the reason to the "When it is not started" list in docs 03; it is found at publish only, as the operator's other denies are. 2. The live probe exposes real credentials. In `RealClaudePublisher` the opt-out control runs `tr ... < /proc/$PPID/environ` (`test_publisher_leaf_sandbox.py:1225`, `:1267`), which puts the operator's whole environment into the model session and the printed transcript. In both legs, make the probe give only the dummy marker's result, never other variables. Keep the rule from last round: an observed denial, or the control has to find the value there. 3. Names that are not valid UTF-8. A path holding a lone surrogate (a file named `caf\xe9.sh` in Latin-1) is written to the policy but matches nothing there. Refuse the leaf in `_globbed` (`publisher_confine.py:881`), on every platform, with a cell; add it to the docs 03 reasons. 4. Refusals without a cell. The code handles these correctly, but removing each breaks no test: `_as_applied` (`publisher_confine.py:954`, operator deny `Read(~/lnk/**)` with `~/lnk` linked to the instance root); the backslash spelling (`leaf_confine.py:1408`, tracked allow `Edit(\~/bin/**)`); the `i` flag of `_EDIT_RULE` (`leaf_confine.py:1052`, tracked allow `edit(~/bin/**)`). Add a cell for each, and one the other way for `given_back` (`publisher_confine.py:960`): an operator `denyRead` above the instance with an `allowRead` for the instance must still start. 5. Shared project folder. When `CLAUDE_CODE_PROJECT_DIR_NAME` equals the folder name the CLI would give this leaf's cwd, only the entries there at launch are denied, not the folder (`leaf_confine.py:644`, `:707`). With that variable set, keep the deny of the whole shared folder, as (d) says, with a cell for the equal name. Still owed at the next sign-off, not done in this one: the live test (`PDCA_TEST_LIVE_SANDBOX=1`, class `RealClaudePublisher`), which has never been run, and one interactive publish on this instance with the patched harness (its publisher is configured headless today).
- By / date: Eduard Ralph / 2026-12-30

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 15 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
