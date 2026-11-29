# Result — issue 931 / publisher-spawn-drops-forge-git-credentials

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On a REAL spawn through `leaves.run_publish`, a command-mode publisher whose argv is a script dumps its own environment to a file. It also runs `gh auth token`, `gh auth status`, the pushes and the `ls-remote` below, and records each exit code. Each of these holds in its own test cell:
  (a) **Forge/git keys are removed, not blanked.** The parent exports `GH_TOKEN`, `GITHUB_TOKEN`, `GH_ENTERPRISE_TOKEN`, `GITLAB_TOKEN`, `GLAB_TOKEN`, `BITBUCKET_TOKEN`, `GITEA_TOKEN`, `FORGEJO_TOKEN`, `SSH_AUTH_SOCK`, `SSH_AGENT_PID`, `SSH_ASKPASS`, `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT=1` + `GIT_CONFIG_KEY_0=credential.helper`, `GIT_DIR`, `DBUS_STARTER_ADDRESS`, `PDCA_TARGET`, `PDCA_WORKTREE`. The dump holds none of them under their inherited value. The only `GIT_*` / `GH_*` / `GLAB_*` / `DBUS_SESSION_BUS_ADDRESS` keys present are the ones (b) sets. `PDCA_TARGET` is absent: this child does not set it.
  (b) **The scrub's own keys are set.** `GH_CONFIG_DIR` and `GLAB_CONFIG_DIR` each name an empty directory. `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` name an empty file. `GIT_CONFIG_COUNT=0`. `GIT_SSH_COMMAND` and `GIT_ASKPASS` are a command that fails. `GIT_TERMINAL_PROMPT=0`. `GIT_ALLOW_PROTOCOL` allows NO transport, including `file`. `DBUS_SESSION_BUS_ADDRESS` names a socket that does not exist.
  (c) **Model-provider keys are untouched.** `ANTHROPIC_API_KEY`, `CLAUDE_CODE_USE_BEDROCK`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `GOOGLE_APPLICATION_CREDENTIALS`, `GOOGLE_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `AZURE_OPENAI_API_KEY` and `HOME` arrive with their parent value, byte for byte.
  (d) **No gh login.** `gh auth token` and `gh auth status` exit non-zero inside the leaf in two setups: with a token in a fixture `hosts.yml` under the parent's real `GH_CONFIG_DIR`, and with a fake Secret Service session-bus socket that serves a token to `gh` OUTSIDE the leaf. Each fixture first proves it CAN log `gh` in without the scrub. No real keyring is touched.
  (e) **No transport.** The real checkout is still granted in this child. Its `origin` is set to a local bare repo fixture. Then `git -C <checkout> push origin HEAD:refs/heads/injected` and `git push <bare path> HEAD:refs/heads/injected` both fail and create no ref in the bare repo. `git ls-remote http://127.0.0.1:<port>/…` against a local HTTP server with a `~/.netrc` fixture fails, and the server receives no request. Each fixture first proves the push or login works without the scrub.
  (f) **Old git.** Why this belongs here: git before 2.32 ignores `GIT_CONFIG_GLOBAL` / `GIT_CONFIG_SYSTEM`, so on such a host (b)'s git scrub silently fails open and `~/.gitconfig`'s credential helper is back in reach. Refusing to start is the fail-closed half of the scrub, not a separate change. If `git --version` on PATH reports < 2.32 or can't be read, the leaf is not started. One stderr line names the git found and says how to write the two texts by hand. `publish` then stops with the texts missing, as it does today when the leaf writes nothing. With no git on PATH the leaf starts.
  (g) **The driver still publishes.** `publish.publish` afterwards still commits, pushes and opens the draft PR from the two texts exactly as today. Every existing `tests/test_publish_slice.py` path stays green.
  (h) **The other five leaves are unchanged.** On a real command-mode spawn of sign-off, Act and Plan with the same env-dumping argv, the dump still holds the parent's `GH_TOKEN`, `SSH_AUTH_SOCK` and `PDCA_TARGET` byte for byte, and none of (b)'s scrub keys. (Observable only. No assertion names `drop_env` or reads a kwarg.)
  (i) **Handoff registration fails.** With `handoff.session` yielding `{}` (it does so when it cannot register the state file, `handoff.py:508-512`), a claude (`native_guard`) publisher still meets (a) and (b). Today that path hands `_invoke` `env=None` (`leaves.py:4607`, `:4612`, `:4617`), and `:644`'s `if env else None` then passes the whole `os.environ`. The drop must take effect whenever a drop set is given, even when the overlay is empty or `None`. The publisher still admits the bundle's own checkout: `test_publish_admits_the_bundles_own_checkout` (`tests/test_leaf_workspace_admission.py:203-211`) and `test_no_spawn_admits_a_directory_nobody_named` (`:387-401`) stay green UNCHANGED (child-2 rewrites them).
  Demonstrable by C4-verify on the patch alone.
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
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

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

Review #931, which removes the publisher leaf’s default access to forge credentials and Git transport while preserving the driver’s draft-publish flow.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Accept the recorded prior-art check for the proposed scope — the brief records a merged-history search covering all four changed paths and lists seven closed-unmerged PRs. The disposable target has one synthetic commit and zero remotes, so the historical findings could only be checked against that record. `brief.md:48` |
| C2 Reproduction (red pre-fix) | PASS | With only the production changes stashed, the admission module ran 30 tests and reported 28 assertion failures, including inherited credentials reaching real spawns and the local transport controls succeeding. `template/tests/test_leaf_workspace_admission.py:975`, `template/tests/test_leaf_workspace_admission.py:1063`, `gate-logs/C4-verify.log:422` |
| C3 Change | PASS | The four changed files stay within the publisher spawn, its documentation and its regression coverage. The existing tests for the publisher’s target grant and the scope of workspace admission passed. `template/src/pdca_harness/leaves.py:5459`, `template/tests/test_leaf_workspace_admission.py:212`, `template/tests/test_leaf_workspace_admission.py:396` |
| C4 Verification (red→green) | PASS | After restoring exactly the original patch, all 97 admission and publish-slice tests passed with real Git 2.53 and real gh 2.105 for the authentication checks. The frozen gate independently shows 28 failures before the fix and all 30 admission tests passing after it. `template/tests/test_leaf_workspace_admission.py:1006`, `template/tests/test_leaf_workspace_admission.py:1032`, `gate-logs/C4-verify.log:23`, `gate-logs/C4-verify.log:422` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Validate Git from the publisher’s working directory and require a successful version command — with a relative PATH the preflight found no Git even though the leaf directory resolved Git 2.53. A version command that returned exit 1 with supported-looking stdout was also accepted. Either case undermines the old-Git refusal. `template/src/pdca_harness/leaves.py:5411`, `template/src/pdca_harness/leaves.py:5415`, `template/src/pdca_harness/leaves.py:5459` |
| T1 Structure | PASS | Both spawn modes receive the child-specific environment, the model and driver variables pass their regression checks, and the 16 documented removal names and prefixes match the source. `template/src/pdca_harness/leaves.py:658`, `template/src/pdca_harness/leaves.py:672`, `template/src/pdca_harness/leaves.py:695`, `template/tests/test_leaf_workspace_admission.py:997`, `template/tests/test_leaf_workspace_admission.py:1210`, `docs/03-plan.md:501` |
| T2 Shape | PASS | The local docs lint, 70-page render and link audit, six checker tests, relative-link scan and ADR index scan passed. Both frozen docs gates also show clean lint and render checks. `.github/workflows/docs-check.yml:40`, `.github/workflows/docs-check.yml:47`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11` |
| T3 Runtime | PASS | The local driver suite ran 2,999 tests with two skips and no failures, and both fresh-render tests passed. The disposable target has no release tags, so the update-compatibility verdict comes from the frozen run, which shows all 52 root cases passing, including the update cases. `tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:83` |
| T4 Contribution | N/A | The contribution texts are drafted after Check. The publish gate reruns the substantive T4 audit on those texts. `gate-logs/T4-contribution.log:10`, `template/src/pdca_harness/publish.py:192` |
| T5 Judgment | NEEDS-HUMAN [impl] | Use an empty Git protocol allowlist and cover arbitrary protocol names — Git 2.53 attempted remote-helper lookup for the literal name `none` with the current setting and rejected that transport with an empty allowlist. The existing probes cover standard transports. `template/src/pdca_harness/leaves.py:5400`, `template/tests/test_leaf_workspace_admission.py:460`, `docs/03-plan.md:519` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the documented shared-checkout limitation and the available publish evidence meet the release bar — users relying on `safe.directory` can lose target citations, and the test proves the driver’s local push and records its `gh pr create` call using a stand-in for the live forge. `docs/03-plan.md:556`, `template/tests/test_leaf_workspace_admission.py:1186` |

The frozen production-path scanner reports that the patch added no test file. I checked the appended class directly and reran it through the production spawn, including the real gh controls for file-backed and socket-backed fixture logins. The 41 handoff tests also passed. `gate-logs/C5-prod-path.log:10`, `template/tests/test_leaf_workspace_admission.py:902`, `template/tests/test_leaf_workspace_admission.py:1006`, `template/tests/test_leaf_workspace_admission.py:1032`

For sign-off on the vendor REPL and shared-checkout behavior, use an accepted test bundle in a disposable rendered Claude instance. From the instance root, set `PYTHONPATH` to the patched `template/src` and launch the publisher with `python3 -c 'from pdca_harness.config import Config; from pdca_harness.leaves import run_publish; c = Config.load(); run_publish(c.bundle("931"), c)'`, substituting the test bundle’s ID. In the leaf, check that `gh auth status` reports no login, `git ls-remote https://127.0.0.1:9/test.git` reports that HTTPS transport is disallowed, and `git -C /path/to/test-checkout rev-parse HEAD` works on a checkout you own. Write both contribution texts and run `/handoff issue_931` for that bundle, expecting PASS. Repeat the Git read for a disposable checkout owned by a second UID that your normal Git configuration trusts. The outer read should succeed and the leaf should report dubious ownership. If live forge acceptance is required for sign-off, run `pdca publish 931` against a dedicated test repository and confirm the driver opens a draft PR. `template/.claude/commands/handoff.md.jinja:16`, `docs/03-plan.md:556`, `docs/08-command-reference.md:148`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 931 (publisher spawn drops forge/git credentials)

Lenses: bugs the patch introduces, plus reuse/simplification. Advisory only, not a gate.

I found no correctness bug in the production hunks. Every gate is green or deferred (C4 is red before the fix and green after, per `gate-logs/C4-verify.log`; T3 suite OK). Points I checked and found sound:

- `template/src/pdca_harness/leaves.py:658`: the drop is applied first, then the overlay, and `if env or drop_env` makes the drop hold when the overlay is `{}`/`None`. That covers cell (i). The other five leaves pass no drop set, so they get `run_env = None` as before.
- `leaves.py:658` feeds both spawn branches (interactive `subprocess.run` and headless `progress.run_with_heartbeat`). `progress.py:236` passes `env` through without merging `os.environ` back in, so the drop survives on the headless path too.
- `leaves.py:5439`: the git-version check uses the same `PATH` the child gets (the shim's `PATH` for codex, else the parent's). The check runs before `handoff.session` and before any scrub temp dir exists, so the refusal path leaves nothing behind.
- `leaves.py:5383`: the memory-cap wrapper (`systemd-run --user --scope`, `leaves.py:320-347`) still starts the child with the dead `DBUS_SESSION_BUS_ADDRESS`. I checked this on this host: it exits 0 (it reaches the user manager's private socket under `XDG_RUNTIME_DIR`). So the D-Bus scrub does not break capped publisher spawns.
- `GIT_CONFIG_GLOBAL` also stops git from reading `$XDG_CONFIG_HOME/git/config` (git uses it in place of both global files), so the scrub has no XDG side door.

Findings:

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:5331-5342` against `leaves.py:3119-3127`: the codebase already names forge tokens that the new drop lists miss. `_DENIED_ENV_VARS` (reviewer sandbox) lists `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN`. None of these match `_PUBLISHER_DROP_PREFIXES` or `_PUBLISHER_DROP_NAMES`, so a publisher started from a GitLab CI job or a GitHub Actions runner still gets a token that can push or mint credentials. The brief fixes the lists exactly ("the lists in code and docs 03 match exactly"), and residual 4 already admits that removal goes by name. So this is a scope call, not a builder fix: either add these names (in code and in `docs/03-plan.md:14-20` together), or leave them under residual 4 and name them there.
- `template/src/pdca_harness/leaves.py:5331-5342` and `leaves.py:3119`: two hand-kept lists of forge credential names now exist, one per leaf. That is a reuse/drift risk. Not a defect in this diff, because the brief scopes the lists. A later change could derive both from one source.
- `template/tests/test_leaf_workspace_admission.py:1275`: cell (i) makes handoff registration fail with `chmod 0o555` on the instance root. When the suite runs as root (for example in a container CI), the chmod does not block the write. The fixture check at the next assertion then fails the test instead of passing it falsely. That fails safe, but the cell would go red on a root gate host for a reason unrelated to the fix. Low priority. Forcing `handoff.session` to yield `{}` some other way (for example a read-only bind, or patching only the state-file write) would avoid it. This is not a NEEDS-HUMAN item: the current gate host runs it green.
- `template/src/pdca_harness/leaves.py:583-586` with `:5350-5362`: a small simplification. `_publisher_drop_keys()` walks `os.environ` to build a name tuple, and `_inherited_env` then walks `os.environ` again and filters by `frozenset` of that tuple. A predicate would do it in one pass. It is harmless (a few hundred keys, once per publish), and the brief asks for the `drop_env=` name-set shape, so I'm not asking for a change.

Nothing else to report on either lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Accept the recorded prior-art check for the proposed scope — the brief records a merged-history search covering all four changed paths and lists seven closed-unmerged PRs. The disposable target has one synthetic commit and zero remotes, so the historical findings could only be checked against that record. `brief.md:48`
- [ ] C5 Causal adequacy — Validate Git from the publisher’s working directory and require a successful version command — with a relative PATH the preflight found no Git even though the leaf directory resolved Git 2.53. A version command that returned exit 1 with supported-looking stdout was also accepted. Either case undermines the old-Git refusal. `template/src/pdca_harness/leaves.py:5411`, `template/src/pdca_harness/leaves.py:5415`, `template/src/pdca_harness/leaves.py:5459`
- [ ] T5 Judgment — Use an empty Git protocol allowlist and cover arbitrary protocol names — Git 2.53 attempted remote-helper lookup for the literal name `none` with the current setting and rejected that transport with an empty allowlist. The existing probes cover standard transports. `template/src/pdca_harness/leaves.py:5400`, `template/tests/test_leaf_workspace_admission.py:460`, `docs/03-plan.md:519`
- [ ] Validation — fitness-to-purpose — Decide whether the documented shared-checkout limitation and the available publish evidence meet the release bar — users relying on `safe.directory` can lose target citations, and the test proves the driver’s local push and records its `gh pr create` call using a stand-in for the live forge. `docs/03-plan.md:556`, `template/tests/test_leaf_workspace_admission.py:1186`
- [ ] `template/src/pdca_harness/leaves.py:5331-5342` against `leaves.py:3119-3127`: the codebase already names forge tokens that the new drop lists miss. `_DENIED_ENV_VARS` (reviewer sandbox) lists `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN`. None of these match `_PUBLISHER_DROP_PREFIXES` or `_PUBLISHER_DROP_NAMES`, so a publisher started from a GitLab CI job or a GitHub Actions runner still gets a token that can push or mint credentials. The brief fixes the lists exactly ("the lists in code and docs 03 match exactly"), and residual 4 already admits that removal goes by name. So this is a scope call, not a builder fix: either add these names (in code and in `docs/03-plan.md:14-20` together), or leave them under residual 4 and name them there.
- [ ] **The tracker record cannot be checked.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; the only input is `brief.md`. So several load-bearing claims cannot be verified here:
- [ ] **The scrub can be skipped on an untested path.** `handoff.session` yields `{}` when it cannot register the state file (`template/src/pdca_harness/handoff.py:508-512`). For a `native_guard` (claude) publisher, `run_publish` then passes `env=merged or None`, which is `None` (`leaves.py:4607`, `:4612`, `:4617`). At `:644` the `if env else None` short-circuit then hands the child the full `os.environ`. If the new `drop_env` path is gated the same way (drop only when `env` is truthy), or the scrub keys are merged in after a step that can come out empty, the publisher spawns unscrubbed exactly when handoff fails.
- [ ] **Cell (h) contradicts the brief's own test rule.** Cell (h) says the other five leaves "get no `drop_env`". The Test-file line says "Assert on the dump, the filesystem and exit codes, never on a new symbol by name." `drop_env` is a new keyword, and the module's existing `fake_invoke` (`tests/test_leaf_workspace_admission.py:89-91`) captures only `extra_argv`, `env` and `prompt`. So (h) cannot be checked as written without naming the new kwarg. Under C4 (production hunks reverted) a kwarg-based check is also not falsifiable.
- [ ] **The new "real spawn" cells cannot go into the existing test class.** The brief appends them to `test_leaf_workspace_admission.py`. That module's `setUp` replaces `leaves._invoke` with a fake for every test (`:86-96`). A cell in that class never reaches the real `_invoke` or the `:644` env build, so it passes trivially or tests nothing. The brief should require a separate `TestCase` that does not patch `_invoke`. Otherwise Do may build cells that are green on `main` and lose the RED the Falsifiability line promises.
- [ ] **"Zero skips" depends on unchecked host tools.** The brief requires the module's skip count to stay at zero on the gate host. Cells (d) and (e) need the real `gh` binary and a working fake Secret Service bus. External dependencies list `gh` but give it no "no-check: base toolchain" status the way git gets one. The RED evidence names one host only: "Linux, git 2.53, gh 2.103.3".
- [ ] **One side effect of the scrub is not in the residual list.** The brief points `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at an empty file, which drops the operator's `safe.directory` (and `core.sshCommand`, `includeIf`, …). The leaf is told to cite the checkout only via `git -C <checkout>` (`leaves.py:4659-4660`, `agents/publisher.md.jinja:65-66`). Where the operator relies on a global `safe.directory` (a checkout owned by another uid, a container mount), every `git -C` read in the leaf fails with "dubious ownership". The Publish leaf then loses its only sanctioned way to cite the target.
- [ ] **A second behaviour change is folded into the fix (scope, minor).** `_PUBLISHER_MIN_GIT` / `_publisher_git_refusal` (cell f) is more than a scrub: on git < 2.32 the publisher session does not start at all. It is coupled to the fix, because `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` are ignored by older git and the scrub would then fail open, but the brief never states that reason. The human should knowingly accept that `publish` stops with missing texts on old-git hosts, and the brief should say why the refusal belongs to this fix rather than a follow-up.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Validate Git from the publisher’s working directory and require a successful version command — with a relative PATH the preflight found no Git even though the leaf directory resolved Git 2.53. A version command that returned exit 1 with supported-looking stdout was also accepted. Either case undermines the old-Git refusal. `template/src/pdca_harness/leaves.py:5411`, `template/src/pdca_harness/leaves.py:5415`, `template/src/pdca_harness/leaves.py:5459`; T5 Judgment — Use an empty Git protocol allowlist and cover arbitrary protocol names — Git 2.53 attempted remote-helper lookup for the literal name `none` with the current setting and rejected that transport with an empty allowlist. The existing probes cover standard transports. `template/src/pdca_harness/leaves.py:5400`, `template/tests/test_leaf_workspace_admission.py:460`, `docs/03-plan.md:519`. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
