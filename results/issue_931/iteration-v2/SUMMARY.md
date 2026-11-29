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

Review #931’s publisher-spawn fix, which removes inherited forge credentials and blocks ordinary Git transports while keeping publication in the driver.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the affected-path prior-art result against current merged and closed work before accepting the scope — the brief records both searches for all four changed paths, but the disposable target has one synthetic commit and no remote (`brief.md:48`). |
| C2 Reproduction (red pre-fix) | PASS | With the production hunks stashed and the tests retained, 31 tests ran and 38 assertions failed, including inherited credentials, access to both `gh` login fixtures, local pushes, and an HTTP request (`template/tests/test_leaf_workspace_admission.py:993`, `gate-logs/C4-verify.log:16`). |
| C3 Change | PASS | The patch stays within the publisher spawn, its prompt and docs, and appended coverage. The existing checkout grant and deterministic publish path remain intact (`template/src/pdca_harness/leaves.py:5479`, `template/tests/test_leaf_workspace_admission.py:212`). |
| C4 Verification (red→green) | PASS | Restoring the patch made all 98 admission and publish tests pass without skips. The rerun used real Git 2.53.0 and `gh` 2.105.0, with positive controls for the login, disk, and HTTP fixtures (`template/tests/test_leaf_workspace_admission.py:1024`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the Git preflight use the publisher’s final environment and reject malformed version output — I observed the probe omit the Git scrub variables present in the spawn and accept `git version 2.53garbage`, leaving the fail-closed check unreliable for environment-sensitive launchers or unreadable versions (`template/src/pdca_harness/leaves.py:5433`, `template/src/pdca_harness/leaves.py:5459`, `template/src/pdca_harness/leaves.py:5475`). |
| T1 Structure | PASS | The shared spawn still inherits normally for callers that supply no drop list, and the production-path tests exercise the real spawn without replacing it, including failed handoff registration (`template/src/pdca_harness/leaves.py:658`, `template/tests/test_leaf_workspace_admission.py:787`, `template/tests/test_leaf_workspace_admission.py:1344`). |
| T2 Shape | PASS | The independent docs lint, 70-page render and link audit, relative-link checker, and ADR index checker passed. Both frozen docs gates also report clean lint and render audits (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The frozen runtime log records 52 root tests passing and 3,000 offline driver tests with two skips. The focused local rerun also passed the publish slice and verified a driver commit and push to a local bare repository (`gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068`, `template/tests/test_leaf_workspace_admission.py:1306`). |
| T4 Contribution | N/A | Check ran the gate before the contribution artifacts were drafted. Publish reruns it for the substantive audit (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Accept the loss of `safe.directory` on shared or container-mounted checkouts — where access depends on the operator’s global exception, the publisher loses Git grounding unless it runs as the checkout owner (`docs/03-plan.md:563`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this reduction in default credential reach is enough for #931 — the local evidence exercises real CLI binaries against fixtures, while the native publisher REPL and hosted draft creation remain unexercised, and the granted checkout still permits local writes (`template/tests/test_leaf_workspace_admission.py:1263`, `docs/03-plan.md:558`). |

The frozen C5 scanner reports that the patch adds no test file (`gate-logs/C5-prod-path.log:10`). I verified the appended tests through the real `run_publish` entry point. The old-Git cells emulate version responses, and the driver draft-PR check records a fixture `gh` call. The disposable target has no release refs for a faithful full root-suite rerun, so the T3 verdict also uses the frozen runtime log.

For the native REPL check, use an accepted test bundle in a rendered instance with the intended publisher family and a file-backed model login. From the instance root, run `PYTHONPATH=src python3 -c 'import sys; from pdca_harness import leaves; from pdca_harness.config import Config; cfg = Config.load(); leaves.run_publish(cfg.bundle(sys.argv[1]), cfg)' <issue-id>`. This starts the publisher directly. In its session, confirm `gh auth token >/dev/null` and `gh auth status` both fail, `git ls-remote https://127.0.0.1:9/review.git` reports that HTTPS transport is forbidden, and `/handoff issue_<id>` reports clean after both texts are written. On a checkout that relies on `safe.directory`, compare `git -C <checkout> log -1` in the operator shell and the publisher session and check for the expected ownership refusal.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #931 (publisher spawn drops forge/git credentials)

No correctness bug found that needs a human or another Do round. Both lenses checked against `$PDCA_TARGET` (the patched tree). Notes below are low-severity and advisory only.

## Correctness

- Clean: `template/src/pdca_harness/leaves.py:658` builds `run_env` from `_inherited_env(drop_env)` plus the overlay whenever either is given, and both spawn paths use it (`leaves.py:672` interactive, `leaves.py:697` headless). The handoff-`{}` path (criterion i) is covered because `run_publish` always passes a non-empty `merged` (the scrub keys) and `drop_env` on its own (`leaves.py:5475-5480`).
- Clean: the drop lists in code (`leaves.py:5331-5342`) match the docs 03 paragraph (`docs/03-plan.md` publisher block) name for name and prefix for prefix. Residual 6 now says plainly that "no transport" does not protect the checkout, as the brief asked.
- Clean: the old-git check (`leaves.py:5410-5442`) now resolves git on the leaf's own PATH, reading relative and empty entries against the leaf's cwd, and runs `--version` there. It also rejects a non-zero exit even when stdout looks fine. That fixes both iteration-1 findings. `GIT_ALLOW_PROTOCOL` is now `""` (`leaves.py:5406`), and the test covers made-up helper names and `none` (`template/tests/test_leaf_workspace_admission.py:467-483`).
- Checked, not a bug: when a memory bound is set, the publisher's spawn is wrapped in `systemd-run --user --scope` (`leaves.py:260`, `leaves.py:654-655`), and that wrapper gets the scrubbed env with a dead `DBUS_SESSION_BUS_ADDRESS`. On this host (systemd 259), `systemd-run --user --scope -- true` still exits 0 with a dead bus address, because it falls back to the private socket under `XDG_RUNTIME_DIR`, which the scrub keeps. It fails (rc 1) only if `XDG_RUNTIME_DIR` is also missing. So a memory-capped publisher still starts. This depends on the scrub never dropping `XDG_RUNTIME_DIR`, and no test pins that. Worth a code comment near `_PUBLISHER_DROP_NAMES` if that list ever grows.
- Low, test fragility: `test_publisher_is_scrubbed_when_handoff_registration_fails` (`template/tests/test_leaf_workspace_admission.py:1352`) uses `chmod 0o555` to make handoff registration fail. Under root (for example a container CI runner) the chmod does not block the write, so the fixture check at `:1358` fails the test instead of exercising the path. The gate host is non-root and T3 passed, so this does not affect this round. A `mock.patch` on `tempfile.NamedTemporaryFile` raising `OSError` would make it independent of uid, but that is optional.

## Reuse / simplification

- Optional: `run_publish` builds the leaf's base environment twice, once for the git check (`leaves.py:5459`, `{**_inherited_env(drop), **(env or {})}`) and once inside `_invoke` (`leaves.py:658`). Each pass is one dict copy of `os.environ` per publish, so the cost is nothing. Only PATH matters to the check. Keep as is unless the two ever need to diverge.
- Optional: `_publisher_drop_keys()` (`leaves.py:5350`) scans `os.environ` to list names, and `_inherited_env` then scans it again to filter them out. A predicate passed to `_inherited_env` would do it in one pass. The current shape keeps `drop_env` a plain set of names, which is easier to read and to test, so this is a matter of taste.

Nothing here is tagged NEEDS-HUMAN.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the affected-path prior-art result against current merged and closed work before accepting the scope — the brief records both searches for all four changed paths, but the disposable target has one synthetic commit and no remote (`brief.md:48`).
- [ ] C5 Causal adequacy — Make the Git preflight use the publisher’s final environment and reject malformed version output — I observed the probe omit the Git scrub variables present in the spawn and accept `git version 2.53garbage`, leaving the fail-closed check unreliable for environment-sensitive launchers or unreadable versions (`template/src/pdca_harness/leaves.py:5433`, `template/src/pdca_harness/leaves.py:5459`, `template/src/pdca_harness/leaves.py:5475`).
- [ ] T5 Judgment — Accept the loss of `safe.directory` on shared or container-mounted checkouts — where access depends on the operator’s global exception, the publisher loses Git grounding unless it runs as the checkout owner (`docs/03-plan.md:563`).
- [ ] Validation — fitness-to-purpose — Decide whether this reduction in default credential reach is enough for #931 — the local evidence exercises real CLI binaries against fixtures, while the native publisher REPL and hosted draft creation remain unexercised, and the granted checkout still permits local writes (`template/tests/test_leaf_workspace_admission.py:1263`, `docs/03-plan.md:558`).
- [ ] **The tracker record cannot be checked.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; the only input is `brief.md`. So several load-bearing claims cannot be verified here:
- [ ] **The scrub can be skipped on an untested path.** `handoff.session` yields `{}` when it cannot register the state file (`template/src/pdca_harness/handoff.py:508-512`). For a `native_guard` (claude) publisher, `run_publish` then passes `env=merged or None`, which is `None` (`leaves.py:4607`, `:4612`, `:4617`). At `:644` the `if env else None` short-circuit then hands the child the full `os.environ`. If the new `drop_env` path is gated the same way (drop only when `env` is truthy), or the scrub keys are merged in after a step that can come out empty, the publisher spawns unscrubbed exactly when handoff fails.
- [ ] **Cell (h) contradicts the brief's own test rule.** Cell (h) says the other five leaves "get no `drop_env`". The Test-file line says "Assert on the dump, the filesystem and exit codes, never on a new symbol by name." `drop_env` is a new keyword, and the module's existing `fake_invoke` (`tests/test_leaf_workspace_admission.py:89-91`) captures only `extra_argv`, `env` and `prompt`. So (h) cannot be checked as written without naming the new kwarg. Under C4 (production hunks reverted) a kwarg-based check is also not falsifiable.
- [ ] **The new "real spawn" cells cannot go into the existing test class.** The brief appends them to `test_leaf_workspace_admission.py`. That module's `setUp` replaces `leaves._invoke` with a fake for every test (`:86-96`). A cell in that class never reaches the real `_invoke` or the `:644` env build, so it passes trivially or tests nothing. The brief should require a separate `TestCase` that does not patch `_invoke`. Otherwise Do may build cells that are green on `main` and lose the RED the Falsifiability line promises.
- [ ] **"Zero skips" depends on unchecked host tools.** The brief requires the module's skip count to stay at zero on the gate host. Cells (d) and (e) need the real `gh` binary and a working fake Secret Service bus. External dependencies list `gh` but give it no "no-check: base toolchain" status the way git gets one. The RED evidence names one host only: "Linux, git 2.53, gh 2.103.3".
- [ ] **One side effect of the scrub is not in the residual list.** The brief points `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at an empty file, which drops the operator's `safe.directory` (and `core.sshCommand`, `includeIf`, …). The leaf is told to cite the checkout only via `git -C <checkout>` (`leaves.py:4659-4660`, `agents/publisher.md.jinja:65-66`). Where the operator relies on a global `safe.directory` (a checkout owned by another uid, a container mount), every `git -C` read in the leaf fails with "dubious ownership". The Publish leaf then loses its only sanctioned way to cite the target.
- [ ] **A second behaviour change is folded into the fix (scope, minor).** `_PUBLISHER_MIN_GIT` / `_publisher_git_refusal` (cell f) is more than a scrub: on git < 2.32 the publisher session does not start at all. It is coupled to the fix, because `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` are ignored by older git and the scrub would then fail open, but the brief never states that reason. The human should knowingly accept that `publish` stops with missing texts on old-git hosts, and the brief should say why the refusal belongs to this fix rather than a follow-up.
- [ ] C1 Spec — Accept the recorded prior-art check for the proposed scope — the brief records a merged-history search covering all four changed paths and lists seven closed-unmerged PRs. The disposable target has one synthetic commit and zero remotes, so the historical findings could only be checked against that record. `brief.md:48`
- [ ] `template/src/pdca_harness/leaves.py:5331-5342` against `leaves.py:3119-3127`: the codebase already names forge tokens that the new drop lists miss. `_DENIED_ENV_VARS` (reviewer sandbox) lists `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN`. None of these match `_PUBLISHER_DROP_PREFIXES` or `_PUBLISHER_DROP_NAMES`, so a publisher started from a GitLab CI job or a GitHub Actions runner still gets a token that can push or mint credentials. The brief fixes the lists exactly ("the lists in code and docs 03 match exactly"), and residual 4 already admits that removal goes by name. So this is a scope call, not a builder fix: either add these names (in code and in `docs/03-plan.md:14-20` together), or leave them under residual 4 and name them there.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the Git preflight use the publisher’s final environment and reject malformed version output — I observed the probe omit the Git scrub variables present in the spawn and accept `git version 2.53garbage`, leaving the fail-closed check unreliable for environment-sensitive launchers or unreadable versions (`template/src/pdca_harness/leaves.py:5433`, `template/src/pdca_harness/leaves.py:5459`, `template/src/pdca_harness/leaves.py:5475`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
