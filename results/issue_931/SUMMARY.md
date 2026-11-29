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

Review issue #931’s fix for inherited forge and Git credentials in the publisher, including the manual fallback for an unreadable Git version.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives observable pass conditions for publisher isolation, legacy Git refusal, and the driver’s continued ability to publish. The boundary matches the project’s sign-off rule (`brief.md:4`, `docs/03-plan.md:490`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing only the production change left all 34 tests runnable and reproduced 71 assertion failures, including inherited credentials and successful pushes from the unpatched publisher (`template/tests/test_leaf_workspace_admission.py:1000`, `template/tests/test_leaf_workspace_admission.py:1090`, `review-red.log:1330`). |
| C3 Change | PASS | Only the publisher opts into environment filtering. The unchanged admission tests passed, and a real spawn stayed scrubbed when handoff registration failed (`template/src/pdca_harness/leaves.py:5565`, `template/tests/test_leaf_workspace_admission.py:1482`, `review-green.log:47`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether the offline evidence suffices for legacy Git and draft creation on the forge — all 34 cases passed after restore with real Git, real `gh` auth checks, and a local push, while legacy version output used a shim and the draft request went to a recording `gh` (`review-green.log:45`, `gate-logs/C4-verify.log:1208`, `template/tests/test_leaf_workspace_admission.py:1151`, `template/tests/test_leaf_workspace_admission.py:1402`). |
| C5 Causal adequacy | PASS | Removing credentials at process creation addresses the default inheritance path. The optional Git check refused oversized version fields without spawning or throwing, and the suite still passed the no-Git case (`template/src/pdca_harness/leaves.py:5362`, `template/src/pdca_harness/leaves.py:5547`, `template/tests/test_leaf_workspace_admission.py:1241`, `template/tests/test_leaf_workspace_admission.py:1393`). |
| T1 Structure | PASS | All four changed paths serve the publisher boundary, with regression cases in the existing leaf-admission suite and prompt guidance in the canonical publisher role (`template/tests/test_leaf_workspace_admission.py:790`, `template/agents/publisher.md.jinja:63`). |
| T2 Shape | PASS | The documented 12 names and eight prefixes match the source. Local docs lint and the 70-page render/link audit passed, consistent with both frozen docs checks (`docs/03-plan.md:501`, `template/src/pdca_harness/leaves.py:5344`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | PASS | The 67-case publish slice passed locally. The frozen run shows all 52 root cases passed, including update compatibility, and the 3,003-case offline driver suite passed with two skips (`template/tests/test_publish_slice.py:26`, `review-publish.log:54`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2068`). |
| T4 Contribution | N/A | The contribution texts are drafted after Check by design. Publish reruns the substantive audit on the drafted texts before any push (`gate-logs/T4-contribution.log:10`, `template/src/pdca_harness/publish.py:198`). |
| T5 Judgment | PASS | The oversized-version regression requires both a suppressed spawn and a usable manual-drafting message. The real-spawn case passed with Python’s digit limit set to 640, and the authentication and transport cases have pre-fix failures that establish the fixtures can expose the defect (`template/tests/test_leaf_workspace_admission.py:1199`, `template/tests/test_leaf_workspace_admission.py:1241`, `review-narrow.log:1`, `review-red.log:19`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether reduced default credential access is sufficient for this release — native Windows launch and the vendor REPL remain unexercised, and checkout-local Git configuration remains exposed under the separately tracked hardening work (`docs/03-plan.md:571`, `docs/03-plan.md:582`). |

The disposable target matched the patch and was restored after the re-run. The production-path scanner only covers new test files. This patch extends an existing module, and the independent stash run exercised real production spawns (`template/scripts/checks/test_exercises_production.py:30`, `gate-logs/C5-prod-path.log:10`). The brief records merged-history and closed-work checks by affected path and the maintainer’s clearance of prior art and the `safe.directory` tradeoff. The snapshot has a single base commit and no remote, so it cannot independently repeat the history search (`brief.md:48`, `brief.md:76`, `brief.md:85`).

For a vendor REPL smoke test, use a rendered instance with an accepted disposable bundle that still needs its contribution texts. Run `pdca publish <id> --dry-run`. In the publisher session, check that `gh auth status` reports no login and that `git ls-remote https://127.0.0.1:1/test.git` reports that HTTPS transport is disallowed. Draft both texts, then run `/handoff issue_<id>` and confirm the session returns to the driver’s dry-run plan. The corresponding command-mode auth, HTTP transport, and handoff checks passed locally (`docs/08-command-reference.md:151`, `template/tests/test_leaf_workspace_admission.py:1059`, `template/tests/test_leaf_workspace_admission.py:1115`, `review-narrow.log:76`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 931 (publisher spawn drops forge/git credentials), round 6

Two lenses: bugs the patch adds, and reuse/simplification/efficiency. Paths are against `$PDCA_TARGET`.

## Round-5 fix (oversized version number)

- `template/src/pdca_harness/leaves.py:5371` — Fixed. `_GIT_VERSION_LINE` caps each number at 1–9 ASCII digits. A 4,301-digit major, minor or patch now fails the `fullmatch`, so it takes the normal refusal path. `int()` is only reached on a match, so it can't raise. The new test `test_publisher_is_not_started_on_a_version_number_too_long_to_read` (`template/tests/test_leaf_workspace_admission.py`) goes through the real `run_publish` for both claude and codex, and also covers a ten-digit major. The C4 log shows red before the fix and green after it.

## Findings (none block)

- `template/src/pdca_harness/leaves.py:5371` — Low, fail-closed. The regex needs a numeric third part. A git built from a source tree with no tag and no version file reports `DEF_VER`, e.g. `git version 2.53.GIT`. That git is refused even though it is new enough. This is rare, it fails closed, and the refusal message tells the operator what to do. I'm noting it only so nobody is surprised; no change asked for.
- NEEDS-HUMAN [impl] — `template/tests/test_leaf_workspace_admission.py:1490` — Cell (i) makes the state file impossible to write with `self.root.chmod(0o555)`. Run as root (a common CI container setup), the chmod does nothing: handoff registers anyway, and the "fixture check" assert at the next lines fails. It fails loudly, not falsely green, so the gate host isn't affected. But the suite turns red under uid 0. A sturdier way to force `{}`: make `cfg.root` a path whose parent is a regular file, or patch the one `open`/write that handoff uses. Either keeps the real `_invoke`.
- `template/src/pdca_harness/leaves.py:5556` — Low, efficiency. `_leaf_env(merged, drop)` builds the full environment once for the git check, and `_invoke` builds it again at `:667`. That costs one extra dict copy per publish, which is negligible. Building it twice from the same inputs is how the check and the spawn get the same environment, and the comment says so. Fine as written.
- `template/src/pdca_harness/leaves.py:260` + `:5411` (scrub) — Checked, no bug. When a memory bound is set, the leaf's argv starts with `systemd-run --user --scope`, which now runs with the fake `DBUS_SESSION_BUS_ADDRESS`. I ran `DBUS_SESSION_BUS_ADDRESS=unix:path=<missing> systemd-run --user --scope --quiet -- true` on this host and it exited 0: systemd reaches the user manager through its private socket, not the session bus. So a capped publisher still starts. No test covers a publisher with a memory bound. If the human wants that covered, it is a small addition, but it isn't required.

## Clean on the rest

- `_leaf_env` / `_inherited_env` (`leaves.py:583-597`): the overlay is applied after the drop. The drop works with `env=None` or `{}`. With neither given, `run_env` is `None` as before, so the other five leaves are unchanged. Cell (h) checks this.
- The drop lists (`_PUBLISHER_DROP_NAMES` / `_PUBLISHER_DROP_PREFIXES`) match the docs 03 paragraph exactly. That includes `SSH_ASKPASS_REQUIRE`, `DBUS_STARTER_BUS_TYPE` and the four CI tokens. The forge entries in `_DENIED_ENV_VARS` (`leaves.py:3128`) are all covered by a name or a prefix. Keeping a separate list, instead of reusing that one, is correct: the reviewer list also strips model keys, which the publisher must keep.
- `_publisher_gits` / `_publisher_git_refusal`: relative and empty PATH entries resolve against the instance root. The check skips directories and non-executable files the way `exec` does. It refuses on a non-zero exit even when stdout looks fine. It catches `OSError` and `SubprocessError` (timeout included). `TemporaryDirectory(ignore_cleanup_errors=True)` and `str.removesuffix` are both fine on the project floor of Python 3.11 or newer.
- I found no correctness bug in the production hunks.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C4 Verification (red→green) — Decide whether the offline evidence suffices for legacy Git and draft creation on the forge — all 34 cases passed after restore with real Git, real `gh` auth checks, and a local push, while legacy version output used a shim and the draft request went to a recording `gh` (`review-green.log:45`, `gate-logs/C4-verify.log:1208`, `template/tests/test_leaf_workspace_admission.py:1151`, `template/tests/test_leaf_workspace_admission.py:1402`).
- [x] Validation — fitness-to-purpose — Decide whether reduced default credential access is sufficient for this release — native Windows launch and the vendor REPL remain unexercised, and checkout-local Git configuration remains exposed under the separately tracked hardening work (`docs/03-plan.md:571`, `docs/03-plan.md:582`).
- [x] `template/tests/test_leaf_workspace_admission.py:1490` — Cell (i) makes the state file impossible to write with `self.root.chmod(0o555)`. Run as root (a common CI container setup), the chmod does nothing: handoff registers anyway, and the "fixture check" assert at the next lines fails. It fails loudly, not falsely green, so the gate host isn't affected. But the suite turns red under uid 0. A sturdier way to force `{}`: make `cfg.root` a path whose parent is a regular file, or patch the one `open`/write that handoff uses. Either keeps the real `_invoke`.
- [x] **The tracker record cannot be checked.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; the only input is `brief.md`. So several load-bearing claims cannot be verified here:
- [x] **The scrub can be skipped on an untested path.** `handoff.session` yields `{}` when it cannot register the state file (`template/src/pdca_harness/handoff.py:508-512`). For a `native_guard` (claude) publisher, `run_publish` then passes `env=merged or None`, which is `None` (`leaves.py:4607`, `:4612`, `:4617`). At `:644` the `if env else None` short-circuit then hands the child the full `os.environ`. If the new `drop_env` path is gated the same way (drop only when `env` is truthy), or the scrub keys are merged in after a step that can come out empty, the publisher spawns unscrubbed exactly when handoff fails.
- [x] **Cell (h) contradicts the brief's own test rule.** Cell (h) says the other five leaves "get no `drop_env`". The Test-file line says "Assert on the dump, the filesystem and exit codes, never on a new symbol by name." `drop_env` is a new keyword, and the module's existing `fake_invoke` (`tests/test_leaf_workspace_admission.py:89-91`) captures only `extra_argv`, `env` and `prompt`. So (h) cannot be checked as written without naming the new kwarg. Under C4 (production hunks reverted) a kwarg-based check is also not falsifiable.
- [x] **The new "real spawn" cells cannot go into the existing test class.** The brief appends them to `test_leaf_workspace_admission.py`. That module's `setUp` replaces `leaves._invoke` with a fake for every test (`:86-96`). A cell in that class never reaches the real `_invoke` or the `:644` env build, so it passes trivially or tests nothing. The brief should require a separate `TestCase` that does not patch `_invoke`. Otherwise Do may build cells that are green on `main` and lose the RED the Falsifiability line promises.
- [x] **"Zero skips" depends on unchecked host tools.** The brief requires the module's skip count to stay at zero on the gate host. Cells (d) and (e) need the real `gh` binary and a working fake Secret Service bus. External dependencies list `gh` but give it no "no-check: base toolchain" status the way git gets one. The RED evidence names one host only: "Linux, git 2.53, gh 2.103.3".
- [x] **One side effect of the scrub is not in the residual list.** The brief points `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at an empty file, which drops the operator's `safe.directory` (and `core.sshCommand`, `includeIf`, …). The leaf is told to cite the checkout only via `git -C <checkout>` (`leaves.py:4659-4660`, `agents/publisher.md.jinja:65-66`). Where the operator relies on a global `safe.directory` (a checkout owned by another uid, a container mount), every `git -C` read in the leaf fails with "dubious ownership". The Publish leaf then loses its only sanctioned way to cite the target.
- [x] **A second behaviour change is folded into the fix (scope, minor).** `_PUBLISHER_MIN_GIT` / `_publisher_git_refusal` (cell f) is more than a scrub: on git < 2.32 the publisher session does not start at all. It is coupled to the fix, because `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` are ignored by older git and the scrub would then fail open, but the brief never states that reason. The human should knowingly accept that `publish` stops with missing texts on old-git hosts, and the brief should say why the refusal belongs to this fix rather than a follow-up.
- [x] size backstop — this slice is behaving oversized: 5 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] `template/src/pdca_harness/leaves.py:5331-5342` against `leaves.py:3119-3127`: the codebase already names forge tokens that the new drop lists miss. `_DENIED_ENV_VARS` (reviewer sandbox) lists `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN`. None of these match `_PUBLISHER_DROP_PREFIXES` or `_PUBLISHER_DROP_NAMES`, so a publisher started from a GitLab CI job or a GitHub Actions runner still gets a token that can push or mint credentials. The brief fixes the lists exactly ("the lists in code and docs 03 match exactly"), and residual 4 already admits that removal goes by name. So this is a scope call, not a builder fix: either add these names (in code and in `docs/03-plan.md:14-20` together), or leave them under residual 4 and name them there.
- [x] T5 Judgment — Accept the loss of `safe.directory` on shared or container-mounted checkouts — where access depends on the operator’s global exception, the publisher loses Git grounding unless it runs as the checkout owner (`docs/03-plan.md:563`).
- [x] T5 Judgment — Accept the loss of Git-based checkout citations for publishers on shared or mounted repositories that depend on `safe.directory` — real Git accepted the simulated foreign-owned fixture with the operator config and refused it with the publisher config (`docs/03-plan.md:567`, `template/src/pdca_harness/leaves.py:5402`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
