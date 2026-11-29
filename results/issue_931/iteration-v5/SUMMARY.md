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

Review of #931, which removes inherited forge and Git access from publisher leaves while preserving the driver’s ability to publish the draft.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether existing checkout-local credential helpers fall within the default-reach guarantee — both real publisher spawn paths could still read an inert `credential.helper` setting in the granted checkout, and the documented exception concerns config planted for later driver calls. `template/src/pdca_harness/leaves.py:5409`, `template/src/pdca_harness/leaves.py:5560`, `docs/03-plan.md:571` |
| C2 Reproduction (red pre-fix) | PASS | I stashed the fix and retained the tests. The spawned publisher inherited the fixture’s forge and CI credential keys, and the local push fixtures also went red. `template/tests/test_leaf_workspace_admission.py:1000`, `template/tests/test_leaf_workspace_admission.py:1090`, `gate-logs/C4-verify.log:1087` |
| C3 Change | PASS | The change preserves the existing publisher checkout grant and limits the environment drop to the publisher, leaving deterministic publication and the existing admission tests intact. `template/src/pdca_harness/leaves.py:5522`, `template/src/pdca_harness/leaves.py:5560` |
| C4 Verification (red→green) | PASS | The unpatched run recorded 63 failures across 33 tests and the restored patch passed all 100 focused tests with zero skips, including real Git, both real `gh` login fixtures and the unchanged publish slice. `template/tests/test_leaf_workspace_admission.py:1033`, `template/tests/test_leaf_workspace_admission.py:1059`, `gate-logs/C4-verify.log:1088` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the manual publish fallback for unreadable Git versions — a real `run_publish` call with a shim reporting a 4,301-digit major version raised `ValueError` before it could print the fallback instructions. `template/src/pdca_harness/leaves.py:5503`, `template/src/pdca_harness/leaves.py:5552` |
| T1 Structure | PASS | Both spawn modes use the same environment construction, and the added cases are discovered through the existing test module and drive the production publisher entry point. `template/src/pdca_harness/leaves.py:667`, `template/tests/test_leaf_workspace_admission.py:916` |
| T2 Shape | PASS | Docs lint, the 70-page render and link audit, all six checker tests and the two base-source docs scanners passed locally. The twelve exact drop names and eight prefixes match the docs. `.github/workflows/docs-check.yml:40`, `docs/03-plan.md:501`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15` |
| T3 Runtime | PASS | The local driver suite passed 3,002 tests with two skips, and 47 root cases executed successfully with Copier. The tagless target skipped release updates, which ran in the frozen 52-test root suite. `tests/test_update_compat.py:244`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068` |
| T4 Contribution | N/A | The contribution texts are drafted after Check. The gate records the missing PR description as deferred by design and runs the substantive audit at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded path-scoped prior-art search still covers the verified base — the brief records all four affected paths and the closed-unmerged PR results, while the disposable checkout exposes one synthetic commit and no closed PR metadata. `brief.md:48` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the demonstrated reduction in default reach meets the publisher’s needs — Linux authentication and transport checks used real binaries, the draft PR call used a recording `gh`, and Windows lookup evidence came from Linux `PATHEXT` fixtures. `template/tests/test_leaf_workspace_admission.py:1059`, `template/tests/test_leaf_workspace_admission.py:1274`, `template/tests/test_leaf_workspace_admission.py:1381`, `docs/03-plan.md:582` |

The frozen C5 scanner reported that the patch adds no new test file. The independent rerun exercised the class appended to the existing file through real `run_publish` spawns. The local-config probe read only an inert fixture setting and returned `local` for both the Claude and Codex publisher paths. `gate-logs/C5-prod-path.log:10`, `template/tests/test_leaf_workspace_admission.py:916`

The recorded sign-off accepted the shared-checkout `safe.directory` behavior and Linux-based Windows lookup evidence. The docs retain the checkout-owner workaround and spell out the unexercised native-Windows branches. `brief.md:75`, `docs/03-plan.md:576`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_931 (publisher spawn drops forge/git credentials)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency.
Advisory only: none of these blocks accept.

**Bottom line:** I found no correctness bug in the production hunks. The drop and overlay
order in `_leaf_env` is right (drop first, overlay second, and the drop still applies
when the overlay is empty or None). The git preflight asks the same environment and
working directory that `_invoke` later uses. The empty `GIT_ALLOW_PROTOCOL` does what
the comment says. Python 3.11 is the floor (`template/pyproject.toml.jinja:10`), so
`contextlib.chdir`, `str.removesuffix` and `ignore_cleanup_errors=` are all available.
The notes below are minor. None of them is worth another rebuild round on its own, so
none is tagged NEEDS-HUMAN.

## Findings

- `template/tests/test_leaf_workspace_admission.py:1462-1476` — Cell (i) forces the
  handoff failure with `self.root.chmod(0o555)`. Root ignores that mode, so in a CI
  container running as root, handoff registers its state file and the fixture check at
  `:1476` fails. The test errors instead of exercising the fix. Elsewhere this suite skips
  in that case (`tests/test_driver_slice.py:1169`, `tests/test_attempt_harvest.py:186`).
  Patching `handoff.session` to yield `{}` would be simpler and work for any user.
  `_invoke` itself would stay real, which is what the brief requires. This does not affect
  the gate host, which is not root. It only matters if the suite runs as root somewhere.
- `template/src/pdca_harness/leaves.py:5530` and `:589-596` — The drop list is a snapshot
  of `os.environ` names taken by `_publisher_drop_keys()` before `handoff.session` is
  entered. `_inherited_env` filters `os.environ` again at spawn time. Today nothing in
  between adds a forge-prefixed key to `os.environ` (`handoff.session` does not change it,
  and cell (g) asserts the driver's environment is unchanged). Still, the two reads are
  separate, and a key added later would slip through. Passing the rule itself (a predicate
  on the name) into `_inherited_env` instead of a list of names would close that gap and
  remove the separate snapshot. This is a small simplification, not a live bug.
- `template/src/pdca_harness/leaves.py:5456` / `docs/03-plan.md:533` — The Windows
  lookup says it finds `git` "as cmd and PowerShell find it". But cmd.exe searches the
  current directory before `PATH` (unless `NoDefaultCurrentDirectoryInExePath` is set),
  and the leaf's current directory is the instance root. An old `git.exe` sitting in the
  instance root would run under cmd without being checked. This is unlikely in practice,
  and the same "no native Windows run" residual (docs item 8) covers it. The wording could
  either say PowerShell only, or the cmd lookup could add `cwd` as its first directory.
- `template/src/pdca_harness/leaves.py:5343-5356` vs `docs/03-plan.md:499-508` — The brief
  requires the code lists and the docs lists to match exactly. They do match today: 12
  names and 8 prefixes. Nothing enforces it, though, so they will drift silently. A small
  test that reads the docs paragraph and compares it with `_PUBLISHER_DROP_NAMES` /
  `_PUBLISHER_DROP_PREFIXES` would catch that. Optional.
- `template/src/pdca_harness/leaves.py:5551` — `_leaf_env(merged, drop)` is built here
  for the preflight and built again inside `_invoke` (`:667`). It copies the environment
  twice per publish. That costs nothing that matters, and using the same function keeps
  the two from diverging. No change suggested. I note it only so nobody "simplifies" it
  by passing a precomputed environment that `_invoke` would then overlay a second time.

## Gates

`check-gates.json` reports `overall: pass`. C4 is red without the fix and green with it,
and T3 (the full suite) passes. T4 is deferred to publish as designed. I saw nothing in
the gate evidence that contradicts the findings above.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether existing checkout-local credential helpers fall within the default-reach guarantee — both real publisher spawn paths could still read an inert `credential.helper` setting in the granted checkout, and the documented exception concerns config planted for later driver calls. `template/src/pdca_harness/leaves.py:5409`, `template/src/pdca_harness/leaves.py:5560`, `docs/03-plan.md:571`
- [ ] C5 Causal adequacy — Preserve the manual publish fallback for unreadable Git versions — a real `run_publish` call with a shim reporting a 4,301-digit major version raised `ValueError` before it could print the fallback instructions. `template/src/pdca_harness/leaves.py:5503`, `template/src/pdca_harness/leaves.py:5552`
- [x] T5 Judgment — Confirm the recorded path-scoped prior-art search still covers the verified base — the brief records all four affected paths and the closed-unmerged PR results, while the disposable checkout exposes one synthetic commit and no closed PR metadata. `brief.md:48`
- [ ] Validation — fitness-to-purpose — Decide whether the demonstrated reduction in default reach meets the publisher’s needs — Linux authentication and transport checks used real binaries, the draft PR call used a recording `gh`, and Windows lookup evidence came from Linux `PATHEXT` fixtures. `template/tests/test_leaf_workspace_admission.py:1059`, `template/tests/test_leaf_workspace_admission.py:1274`, `template/tests/test_leaf_workspace_admission.py:1381`, `docs/03-plan.md:582`
- [x] **The tracker record cannot be checked.** This sandbox has no `notes.json`, no `sources/` and no `dependency-state.json`; the only input is `brief.md`. So several load-bearing claims cannot be verified here:
- [x] **The scrub can be skipped on an untested path.** `handoff.session` yields `{}` when it cannot register the state file (`template/src/pdca_harness/handoff.py:508-512`). For a `native_guard` (claude) publisher, `run_publish` then passes `env=merged or None`, which is `None` (`leaves.py:4607`, `:4612`, `:4617`). At `:644` the `if env else None` short-circuit then hands the child the full `os.environ`. If the new `drop_env` path is gated the same way (drop only when `env` is truthy), or the scrub keys are merged in after a step that can come out empty, the publisher spawns unscrubbed exactly when handoff fails.
- [x] **Cell (h) contradicts the brief's own test rule.** Cell (h) says the other five leaves "get no `drop_env`". The Test-file line says "Assert on the dump, the filesystem and exit codes, never on a new symbol by name." `drop_env` is a new keyword, and the module's existing `fake_invoke` (`tests/test_leaf_workspace_admission.py:89-91`) captures only `extra_argv`, `env` and `prompt`. So (h) cannot be checked as written without naming the new kwarg. Under C4 (production hunks reverted) a kwarg-based check is also not falsifiable.
- [x] **The new "real spawn" cells cannot go into the existing test class.** The brief appends them to `test_leaf_workspace_admission.py`. That module's `setUp` replaces `leaves._invoke` with a fake for every test (`:86-96`). A cell in that class never reaches the real `_invoke` or the `:644` env build, so it passes trivially or tests nothing. The brief should require a separate `TestCase` that does not patch `_invoke`. Otherwise Do may build cells that are green on `main` and lose the RED the Falsifiability line promises.
- [x] **"Zero skips" depends on unchecked host tools.** The brief requires the module's skip count to stay at zero on the gate host. Cells (d) and (e) need the real `gh` binary and a working fake Secret Service bus. External dependencies list `gh` but give it no "no-check: base toolchain" status the way git gets one. The RED evidence names one host only: "Linux, git 2.53, gh 2.103.3".
- [ ] **One side effect of the scrub is not in the residual list.** The brief points `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at an empty file, which drops the operator's `safe.directory` (and `core.sshCommand`, `includeIf`, …). The leaf is told to cite the checkout only via `git -C <checkout>` (`leaves.py:4659-4660`, `agents/publisher.md.jinja:65-66`). Where the operator relies on a global `safe.directory` (a checkout owned by another uid, a container mount), every `git -C` read in the leaf fails with "dubious ownership". The Publish leaf then loses its only sanctioned way to cite the target.
- [x] **A second behaviour change is folded into the fix (scope, minor).** `_PUBLISHER_MIN_GIT` / `_publisher_git_refusal` (cell f) is more than a scrub: on git < 2.32 the publisher session does not start at all. It is coupled to the fix, because `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` are ignored by older git and the scrub would then fail open, but the brief never states that reason. The human should knowingly accept that `publish` stops with missing texts on old-git hosts, and the brief should say why the refusal belongs to this fix rather than a follow-up.
- [x] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Accept the recorded prior-art check for the proposed scope — the brief records a merged-history search covering all four changed paths and lists seven closed-unmerged PRs. The disposable target has one synthetic commit and zero remotes, so the historical findings could only be checked against that record. `brief.md:48`
- [ ] `template/src/pdca_harness/leaves.py:5331-5342` against `leaves.py:3119-3127`: the codebase already names forge tokens that the new drop lists miss. `_DENIED_ENV_VARS` (reviewer sandbox) lists `GL_TOKEN`, `CI_JOB_TOKEN`, `ACTIONS_ID_TOKEN_REQUEST_TOKEN` and `ACTIONS_RUNTIME_TOKEN`. None of these match `_PUBLISHER_DROP_PREFIXES` or `_PUBLISHER_DROP_NAMES`, so a publisher started from a GitLab CI job or a GitHub Actions runner still gets a token that can push or mint credentials. The brief fixes the lists exactly ("the lists in code and docs 03 match exactly"), and residual 4 already admits that removal goes by name. So this is a scope call, not a builder fix: either add these names (in code and in `docs/03-plan.md:14-20` together), or leave them under residual 4 and name them there.
- [x] C1 Spec — Confirm the affected-path prior-art result against current merged and closed work before accepting the scope — the brief records both searches for all four changed paths, but the disposable target has one synthetic commit and no remote (`brief.md:48`).
- [ ] T5 Judgment — Accept the loss of `safe.directory` on shared or container-mounted checkouts — where access depends on the operator’s global exception, the publisher loses Git grounding unless it runs as the checkout owner (`docs/03-plan.md:563`).
- [x] C1 Spec — Confirm the affected-path prior-art disposition before sign-off — the brief records merged-history and closed-PR searches, and the supplied one-commit target has no upstream history or remote to corroborate them (`brief.md:48`).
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
- Iteration delta (if iterating): Fix the one implementation bug only: `_publisher_git_refusal` (template/src/pdca_harness/leaves.py, the `(int(line[1]), int(line[2]))` comparison) raises ValueError when git reports a version number too long for int() (e.g. a 4,301-digit major), so `run_publish` crashes instead of printing the "write the two texts yourself and publish again" fallback. Treat an unparsable/oversized version as "can't be read" (fail closed, same refusal path), and add a test cell for it through the real `run_publish`. Do NOT split the slice (human ruled: no split unless logic exceeds 150K; production logic is ~20 KB). Keep everything else as is — the human cleared prior-art, tracker-record, the plan-time test-design notes, the size backstop, and accepted the old-git refusal as part of this fix. Do not widen scope (CI tokens, checkout-local helper, safe.directory stay as they are for this round).
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
