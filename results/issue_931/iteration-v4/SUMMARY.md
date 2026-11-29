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
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (builder-declared external dependency confirmed, #341)

The builder declared an unmet external dependency in build-notes.md and the claim was CONFIRMED deterministically (the named [[doctor.checks]] row's detect cmd exited non-zero), so the Check beat was not spent adjudicating a patch already stated to be unverifiable. Gates are recorded N/A; no reviewer or adversary ran. The bundle is resumable.

- NEEDS-HUMAN — External dependency `windows-host` confirmed absent (detect cmd `grep -qs 'windows-' ../pdca-harness-0.59/.github/workflows/render-check.yml` exited 1). Install hint: the target supports Windows (scripts/install.ps1, os.name == 'nt' branches) but no gate or CI job runs there; validate a Windows-only change by hand on a Windows host, or add a windows-latest job to the target's render-check.yml. Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] External dependency `windows-host` confirmed absent (detect cmd `grep -qs 'windows-' ../pdca-harness-0.59/.github/workflows/render-check.yml` exited 1). Install hint: the target supports Windows (scripts/install.ps1, os.name == 'nt' branches) but no gate or CI job runs there; validate a Windows-only change by hand on a Windows host, or add a windows-latest job to the target's render-check.yml. Provide it and answer iterate-do to resume the full Do+Check band, or discontinue at sign-off.
- [ ] external dependency: windows-host — a native Windows Python to run the publisher's git check where it matters: Windows starting `git.exe` / `git.cmd` itself, case-insensitive names, and the `os.name == "nt"` default when `PATHEXT` is unset. The gate host is Linux, and the target's CI runs only on `ubuntu-latest`. The test drives the same lookup code with a Windows `PATHEXT` on Linux, so the lookup rule is proven, but the native Windows run is not.
- [ ] **The tracker record cannot be checked.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; the only input is `brief.md`. So several load-bearing claims cannot be verified here:
- [ ] **The scrub can be skipped on an untested path.** `handoff.session` yields `{}` when it cannot register the state file (`template/src/pdca_harness/handoff.py:508-512`). For a `native_guard` (claude) publisher, `run_publish` then passes `env=merged or None`, which is `None` (`leaves.py:4607`, `:4612`, `:4617`). At `:644` the `if env else None` short-circuit then hands the child the full `os.environ`. If the new `drop_env` path is gated the same way (drop only when `env` is truthy), or the scrub keys are merged in after a step that can come out empty, the publisher spawns unscrubbed exactly when handoff fails.
- [ ] **Cell (h) contradicts the brief's own test rule.** Cell (h) says the other five leaves "get no `drop_env`". The Test-file line says "Assert on the dump, the filesystem and exit codes, never on a new symbol by name." `drop_env` is a new keyword, and the module's existing `fake_invoke` (`tests/test_leaf_workspace_admission.py:89-91`) captures only `extra_argv`, `env` and `prompt`. So (h) cannot be checked as written without naming the new kwarg. Under C4 (production hunks reverted) a kwarg-based check is also not falsifiable.
- [ ] **The new "real spawn" cells cannot go into the existing test class.** The brief appends them to `test_leaf_workspace_admission.py`. That module's `setUp` replaces `leaves._invoke` with a fake for every test (`:86-96`). A cell in that class never reaches the real `_invoke` or the `:644` env build, so it passes trivially or tests nothing. The brief should require a separate `TestCase` that does not patch `_invoke`. Otherwise Do may build cells that are green on `main` and lose the RED the Falsifiability line promises.
- [ ] **"Zero skips" depends on unchecked host tools.** The brief requires the module's skip count to stay at zero on the gate host. Cells (d) and (e) need the real `gh` binary and a working fake Secret Service bus. External dependencies list `gh` but give it no "no-check: base toolchain" status the way git gets one. The RED evidence names one host only: "Linux, git 2.53, gh 2.103.3".
- [ ] **One side effect of the scrub is not in the residual list.** The brief points `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at an empty file, which drops the operator's `safe.directory` (and `core.sshCommand`, `includeIf`, …). The leaf is told to cite the checkout only via `git -C <checkout>` (`leaves.py:4659-4660`, `agents/publisher.md.jinja:65-66`). Where the operator relies on a global `safe.directory` (a checkout owned by another uid, a container mount), every `git -C` read in the leaf fails with "dubious ownership". The Publish leaf then loses its only sanctioned way to cite the target.
- [ ] **A second behaviour change is folded into the fix (scope, minor).** `_PUBLISHER_MIN_GIT` / `_publisher_git_refusal` (cell f) is more than a scrub: on git < 2.32 the publisher session does not start at all. It is coupled to the fix, because `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` are ignored by older git and the scrub would then fail open, but the brief never states that reason. The human should knowingly accept that `publish` stops with missing texts on old-git hosts, and the brief should say why the refusal belongs to this fix rather than a follow-up.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Accept the recorded prior-art check for the proposed scope — the brief records a merged-history search covering all four changed paths and lists seven closed-unmerged PRs. The disposable target has one synthetic commit and zero remotes, so the historical findings could only be checked against that record. `brief.md:48`
- [ ] `template/src/pdca_harness/leaves.py:5331-5342` against `leaves.py:3119-3127`: the codebase already names forge tokens that the new drop lists miss. `_DENIED_ENV_VARS` (reviewer sandbox) lists `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN`. None of these match `_PUBLISHER_DROP_PREFIXES` or `_PUBLISHER_DROP_NAMES`, so a publisher started from a GitLab CI job or a GitHub Actions runner still gets a token that can push or mint credentials. The brief fixes the lists exactly ("the lists in code and docs 03 match exactly"), and residual 4 already admits that removal goes by name. So this is a scope call, not a builder fix: either add these names (in code and in `docs/03-plan.md:14-20` together), or leave them under residual 4 and name them there.
- [ ] C1 Spec — Confirm the affected-path prior-art result against current merged and closed work before accepting the scope — the brief records both searches for all four changed paths, but the disposable target has one synthetic commit and no remote (`brief.md:48`).
- [ ] T5 Judgment — Accept the loss of `safe.directory` on shared or container-mounted checkouts — where access depends on the operator’s global exception, the publisher loses Git grounding unless it runs as the checkout owner (`docs/03-plan.md:563`).
- [ ] C1 Spec — Confirm the affected-path prior-art disposition before sign-off — the brief records merged-history and closed-PR searches, and the supplied one-commit target has no upstream history or remote to corroborate them (`brief.md:48`).
- [ ] T5 Judgment — Accept the loss of Git-based checkout citations for publishers on shared or mounted repositories that depend on `safe.directory` — real Git accepted the simulated foreign-owned fixture with the operator config and refused it with the publisher config (`docs/03-plan.md:567`, `template/src/pdca_harness/leaves.py:5402`).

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
- Iteration delta (if iterating): Round 4 was never checked: the builder declared `windows-host` as an unmet external dependency, so Check was skipped. Rebuild with these changes: 1. Windows: the Linux test that drives the git lookup with a Windows PATHEXT is enough evidence. Do NOT declare `windows-host` as a blocking external dependency in build-notes.md. Instead, name "no native Windows run" as a residual in the docs 03 publisher paragraph (the `os.name == "nt"` default and dropping the POSIX lookup are unexercised on the gate host). Keep the round-4 Windows lookup otherwise. 2. safe.directory loss (brief residual 7): ACCEPTED by the human. Keep it documented with the "run the publisher as the checkout's owner" workaround; no test cell. 3. CI tokens: add `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN` (already in `_DENIED_ENV_VARS`, leaves.py:5331-5342) to the publisher drop list, in code and in docs 03 together so the lists still match exactly; extend cell (a) to cover them. Keep the change tight: no other scope growth, this is round 4 of the old-git preflight churn.
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
