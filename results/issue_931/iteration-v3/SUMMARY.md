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

Review #931’s publisher-only forge and Git credential scrub, Git transport restrictions, and preservation of driver publishing.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the affected-path prior-art disposition before sign-off — the brief records merged-history and closed-PR searches, and the supplied one-commit target has no upstream history or remote to corroborate them (`brief.md:48`). |
| C2 Reproduction (red pre-fix) | PASS | With the test update retained and the production changes stashed, 32 tests ran and produced 57 assertion failures, including inherited credentials, working Git transport, and the empty-handoff path (`template/tests/test_leaf_workspace_admission.py:996`, `template/tests/test_leaf_workspace_admission.py:1422`, `gate-logs/C4-verify.log:784`). |
| C3 Change | PASS | The four changed files stay within the publisher’s spawn, prompts, documentation, and regression coverage. Existing target admission and the driver’s publishing contract were exercised (`template/src/pdca_harness/leaves.py:5515`, `template/tests/test_leaf_workspace_admission.py:1368`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether the offline evidence is sufficient for legacy Git and draft creation — all 99 focused tests passed after restoring the patch, with a real local push, a version shim for old Git, and a recording `gh` in place of a live forge (`template/tests/test_leaf_workspace_admission.py:1203`, `template/tests/test_leaf_workspace_admission.py:1341`, `gate-logs/C4-verify.log:13`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the Git preflight resolve the executable the publisher can run on Windows — a Linux fixture with only an old `git.exe` on PATH returned no refusal, and the identical fixture named `git` was refused. This leaves the old-Git config path open on a supported platform (`template/src/pdca_harness/leaves.py:199`, `template/src/pdca_harness/leaves.py:5445`). |
| T1 Structure | PASS | The regression belongs alongside the existing workspace-admission tests and exercises a real command-mode spawn. No new test registration is required (`template/tests/test_leaf_workspace_admission.py:786`, `template/tests/test_leaf_workspace_admission.py:923`). |
| T2 Shape | PASS | The independent docs lint, site link audit, and base-ref link and ADR checks passed. Both frozen docs gates also show clean render and link audits (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The independent driver run matched the frozen 3,001 tests with two skips. The local Copier run passed 47 tests and skipped the prior-release class for lack of tags. The frozen gate passed all 52 root tests, including that class (`tests/test_update_compat.py:245`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2068`). |
| T4 Contribution | N/A | The draft text artifacts are intentionally absent during Check. The required audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Accept the loss of Git-based checkout citations for publishers on shared or mounted repositories that depend on `safe.directory` — real Git accepted the simulated foreign-owned fixture with the operator config and refused it with the publisher config (`docs/03-plan.md:567`, `template/src/pdca_harness/leaves.py:5402`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether reducing default credential reach is enough for the STOP discipline in the intended deployments — the publisher still runs as the operator, retains its checkout and model access, and can encounter platform keyrings outside the Linux session-bus path (`docs/03-plan.md:539`, `docs/03-plan.md:546`, `docs/03-plan.md:562`). |

The production-path scanner only looks at newly added test files. Its frozen log says the patch added none. I ran the reference scanner and inspected the real `run_publish` call in the appended test class. Git 2.53.0 and `gh` 2.105.0 exercised the local transport controls, the `hosts.yml` login and the Unix-socket Secret Service fixture. Real `gh` obtained a fixture token before the scrub and the publisher subprocess had no login afterward. (`gate-logs/C5-prod-path.log:10`, `template/scripts/checks/test_exercises_production.py:61`, `template/tests/test_leaf_workspace_admission.py:1039`, `template/tests/test_leaf_workspace_admission.py:1066`)

### Live sign-off checks

- In a disposable Linux instance with a private test remote, a file-backed model login, and an accepted bundle with both draft texts still absent, run `pdca publish <id>`. In the publisher REPL, run `gh auth status` and `git -C <checkout> log -1`. Expect unauthenticated `gh` and a successful local Git read on an owned checkout. Draft the two texts, complete `/handoff issue_<id>` in Claude, and check that the driver opens a draft PR after the session returns. (`docs/05-check.md:346`, `docs/01-render-and-integrate.md:250`)
- To check the legacy-Git refusal with the actual binary, use a disposable instance with Git older than 2.32 first on PATH. Confirm with `git --version`, then run `pdca publish <id>` on an accepted bundle with missing draft texts. Expect an upgrade or manual-drafting message, no publisher prompt, and no new draft texts. (`docs/03-plan.md:526`)
- On an instance whose shared checkout is owned by another user and already trusted through the operator’s `safe.directory`, run `git -C <checkout> log -1` as the operator before launching the same publisher flow. Repeat it in the publisher REPL and expect Git’s dubious-ownership refusal. A distinct UID could not be created in the review runner, so the local check used Git’s ownership test switch. (`docs/03-plan.md:567`)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #931 (publisher spawn drops forge/git credentials)

Lens: bugs this patch adds, plus reuse/simplification/efficiency. I found no correctness defect that needs a human or another build round. The notes below are minor, and none of them is NEEDS-HUMAN.

## Correctness

- No bug found in the main path. `_leaf_env` (`template/src/pdca_harness/leaves.py:589-596`) applies the drop even when the overlay is empty or None, which covers cell (i). `_invoke` uses it unchanged for every leaf (`leaves.py:667`). Only `run_publish` passes `drop_env` (`leaves.py:5515-5517`). The scrub overlay is applied last (`leaves.py:5498`), so neither the gh shim's `PATH` (`guard.py:57-58`, which adds only `PATH`) nor the handoff keys (`handoff.py:507`) can bring a dropped key back. C4 shows 57 failures before the fix and 32/32 passing after it, with no skips in the module (`gate-logs/C4-verify.log:784-786`, `:13-15`).
- Minor, no action needed: when the leaf is refused on an old git, `run_publish` returns inside `with handoff.session(...)` (`leaves.py:5507-5511`). On exit, the handoff reap may also report the two texts as missing (`handoff.py:513-530`). So the human can get two stderr notes for one cause. Both are accurate.
- Minor, no action needed: `_publisher_drop_keys()` takes a snapshot of key names at `leaves.py:5486`, but the environment is read again later in `_leaf_env` / `_invoke`. Nothing in between writes to `os.environ` (cell (g) checks this at `test_leaf_workspace_admission.py:1383`), so this is safe today. Passing the name/prefix rule itself, instead of a snapshot, would remove the gap, but it isn't worth another round.
- Checked and fine: with a memory bound set, the publisher runs under `systemd-run --user --scope` (`leaves.py:260`). That command now gets a session bus address that points nowhere. On this host (systemd 259), `DBUS_SESSION_BUS_ADDRESS=unix:path=/nonexistent systemd-run --user --scope --quiet -- true` exits 0, because systemd-run without `--wait` uses systemd's private socket. No test covers a memory bound combined with the publisher. Older systemd versions were not tried.
- Checked and fine: the version pattern at `leaves.py:5362-5363` rejects an untagged source build's `git version 2.45.GIT` and a CRLF-terminated line. Both are refused, which is the safe direction (fail closed).

## Tests

- Minor test portability: cell (i) (`test_leaf_workspace_admission.py:1430`) depends on `chmod 0o555` blocking writes. When the suite runs as root (some container CI does), the write goes through, and the fixture check at `:1436` FAILS rather than skips. The brief's gate host is not root and T3 is green, so this is a note only.
- The tests do exercise the fix. The new `PublisherLeafEnvironment` class keeps the real `leaves._invoke` (`test_leaf_workspace_admission.py:786-787`). Every fixture first shows the leak happens without the scrub (`:1039-1041`, `:1065-1067`, `:1088-1095`, `:1132-1137`). Cell (d) fails rather than skips when `gh` is missing (`:991-993`).

## Reuse / simplification / efficiency

- `_inherited_env` (`leaves.py:583-586`) has one caller, `_leaf_env`, and could be folded into it. This is cosmetic.
- `_leaf_env` runs twice per publish, once for the git check (`leaves.py:5506`) and once inside `_invoke`. That costs one extra copy of the environment dict per publish, which is negligible. It also keeps the checked environment and the spawned one tied to the same function, so leave it.
- The hand-written PATH search in `_publisher_git_refusal` (`leaves.py:5444-5448`) is justified. `shutil.which` reads relative PATH entries from the driver's own working directory, not the leaf's, which is the bug iteration 1 fixed.

Overall: clean on both lenses. Nothing to route back to Do, and nothing for the human beyond what the brief already lists as residuals.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the affected-path prior-art disposition before sign-off — the brief records merged-history and closed-PR searches, and the supplied one-commit target has no upstream history or remote to corroborate them (`brief.md:48`).
- [ ] C4 Verification (red→green) — Decide whether the offline evidence is sufficient for legacy Git and draft creation — all 99 focused tests passed after restoring the patch, with a real local push, a version shim for old Git, and a recording `gh` in place of a live forge (`template/tests/test_leaf_workspace_admission.py:1203`, `template/tests/test_leaf_workspace_admission.py:1341`, `gate-logs/C4-verify.log:13`).
- [ ] C5 Causal adequacy — Make the Git preflight resolve the executable the publisher can run on Windows — a Linux fixture with only an old `git.exe` on PATH returned no refusal, and the identical fixture named `git` was refused. This leaves the old-Git config path open on a supported platform (`template/src/pdca_harness/leaves.py:199`, `template/src/pdca_harness/leaves.py:5445`).
- [ ] T5 Judgment — Accept the loss of Git-based checkout citations for publishers on shared or mounted repositories that depend on `safe.directory` — real Git accepted the simulated foreign-owned fixture with the operator config and refused it with the publisher config (`docs/03-plan.md:567`, `template/src/pdca_harness/leaves.py:5402`).
- [ ] Validation — fitness-to-purpose — Decide whether reducing default credential reach is enough for the STOP discipline in the intended deployments — the publisher still runs as the operator, retains its checkout and model access, and can encounter platform keyrings outside the Linux session-bus path (`docs/03-plan.md:539`, `docs/03-plan.md:546`, `docs/03-plan.md:562`).
- [ ] **The tracker record cannot be checked.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; the only input is `brief.md`. So several load-bearing claims cannot be verified here:
- [ ] **The scrub can be skipped on an untested path.** `handoff.session` yields `{}` when it cannot register the state file (`template/src/pdca_harness/handoff.py:508-512`). For a `native_guard` (claude) publisher, `run_publish` then passes `env=merged or None`, which is `None` (`leaves.py:4607`, `:4612`, `:4617`). At `:644` the `if env else None` short-circuit then hands the child the full `os.environ`. If the new `drop_env` path is gated the same way (drop only when `env` is truthy), or the scrub keys are merged in after a step that can come out empty, the publisher spawns unscrubbed exactly when handoff fails.
- [ ] **Cell (h) contradicts the brief's own test rule.** Cell (h) says the other five leaves "get no `drop_env`". The Test-file line says "Assert on the dump, the filesystem and exit codes, never on a new symbol by name." `drop_env` is a new keyword, and the module's existing `fake_invoke` (`tests/test_leaf_workspace_admission.py:89-91`) captures only `extra_argv`, `env` and `prompt`. So (h) cannot be checked as written without naming the new kwarg. Under C4 (production hunks reverted) a kwarg-based check is also not falsifiable.
- [ ] **The new "real spawn" cells cannot go into the existing test class.** The brief appends them to `test_leaf_workspace_admission.py`. That module's `setUp` replaces `leaves._invoke` with a fake for every test (`:86-96`). A cell in that class never reaches the real `_invoke` or the `:644` env build, so it passes trivially or tests nothing. The brief should require a separate `TestCase` that does not patch `_invoke`. Otherwise Do may build cells that are green on `main` and lose the RED the Falsifiability line promises.
- [ ] **"Zero skips" depends on unchecked host tools.** The brief requires the module's skip count to stay at zero on the gate host. Cells (d) and (e) need the real `gh` binary and a working fake Secret Service bus. External dependencies list `gh` but give it no "no-check: base toolchain" status the way git gets one. The RED evidence names one host only: "Linux, git 2.53, gh 2.103.3".
- [ ] **One side effect of the scrub is not in the residual list.** The brief points `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at an empty file, which drops the operator's `safe.directory` (and `core.sshCommand`, `includeIf`, …). The leaf is told to cite the checkout only via `git -C <checkout>` (`leaves.py:4659-4660`, `agents/publisher.md.jinja:65-66`). Where the operator relies on a global `safe.directory` (a checkout owned by another uid, a container mount), every `git -C` read in the leaf fails with "dubious ownership". The Publish leaf then loses its only sanctioned way to cite the target.
- [ ] **A second behaviour change is folded into the fix (scope, minor).** `_PUBLISHER_MIN_GIT` / `_publisher_git_refusal` (cell f) is more than a scrub: on git < 2.32 the publisher session does not start at all. It is coupled to the fix, because `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` are ignored by older git and the scrub would then fail open, but the brief never states that reason. The human should knowingly accept that `publish` stops with missing texts on old-git hosts, and the brief should say why the refusal belongs to this fix rather than a follow-up.
- [ ] C1 Spec — Accept the recorded prior-art check for the proposed scope — the brief records a merged-history search covering all four changed paths and lists seven closed-unmerged PRs. The disposable target has one synthetic commit and zero remotes, so the historical findings could only be checked against that record. `brief.md:48`
- [ ] `template/src/pdca_harness/leaves.py:5331-5342` against `leaves.py:3119-3127`: the codebase already names forge tokens that the new drop lists miss. `_DENIED_ENV_VARS` (reviewer sandbox) lists `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN`. None of these match `_PUBLISHER_DROP_PREFIXES` or `_PUBLISHER_DROP_NAMES`, so a publisher started from a GitLab CI job or a GitHub Actions runner still gets a token that can push or mint credentials. The brief fixes the lists exactly ("the lists in code and docs 03 match exactly"), and residual 4 already admits that removal goes by name. So this is a scope call, not a builder fix: either add these names (in code and in `docs/03-plan.md:14-20` together), or leave them under residual 4 and name them there.
- [ ] C1 Spec — Confirm the affected-path prior-art result against current merged and closed work before accepting the scope — the brief records both searches for all four changed paths, but the disposable target has one synthetic commit and no remote (`brief.md:48`).
- [ ] T5 Judgment — Accept the loss of `safe.directory` on shared or container-mounted checkouts — where access depends on the operator’s global exception, the publisher loses Git grounding unless it runs as the checkout owner (`docs/03-plan.md:563`).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether the offline evidence is sufficient for legacy Git and draft creation — all 99 focused tests passed after restoring the patch, with a real local push, a version shim for old Git, and a recording `gh` in place of a live forge (`template/tests/test_leaf_workspace_admission.py:1203`, `template/tests/test_leaf_workspace_admission.py:1341`, `gate-logs/C4-verify.log:13`).; C5 Causal adequacy — Make the Git preflight resolve the executable the publisher can run on Windows — a Linux fixture with only an old `git.exe` on PATH returned no refusal, and the identical fixture named `git` was refused. This leaves the old-Git config path open on a supported platform (`template/src/pdca_harness/leaves.py:199`, `template/src/pdca_harness/leaves.py:5445`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
