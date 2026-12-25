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

Review #981’s fix for credential reads by commands run by Codex Check reviewers and advisories, including fail-closed startup and matching doctor diagnostics.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable file, environment, approval, refusal, and doctor outcomes for both Check roles, including the two carry-forward requirements (brief.md:10, brief.md:92). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the retained regression suite ran 28 tests and reported 167 failures, including decoy reads in both real Codex Check roles (template/tests/test_codex_check_leaf_confine.py:908, gate-logs/C4-verify.log:1101). |
| C3 Change | PASS | The patch covers both Check entry points and doctor within the approved slice, and the two carry-forward cases have dedicated coverage for both roles (template/tests/test_codex_check_leaf_confine.py:637, template/tests/test_codex_check_leaf_confine.py:777, template/tests/test_codex_check_leaf_confine.py:929). |
| C4 Verification (red→green) | PASS | After restoring the patch, the independent run reported 390 tests with 15 skips and no failures. All four LiveCodex tests ran on Codex 0.179.0 for both roles, and the frozen C4 run also passed all 28 new tests without a skip (template/tests/test_codex_check_leaf_confine.py:867, gate-logs/C4-verify.log:10). |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether to exclude installations whose managed settings require model-approved escalation — that configuration was unexercised, and the documented possibility of a command running outside the sandbox exceeds what the local file and environment proof establishes (docs/05-check.md:1307, template/src/pdca_harness/leaf_confine.py:1030). |
| T1 Structure | PASS | Both Check roles share the confinement and startup refusal path, and the production-boundary tests passed with the adversarial refusal cases exercising the real entry points (template/src/pdca_harness/leaves.py:6284, template/tests/test_leaf_confine_boundary.py:158, template/tests/test_codex_check_leaf_confine.py:275). |
| T2 Shape | PASS | Local docs lint, the 80-page site link audit, 755 tracked relative links, and the 17-entry ADR index passed. Both frozen docs gates also recorded clean renders (gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | The frozen run completed 62 root and 4,326 offline driver tests with five skips overall. The independent affected-suite run passed, with local skips including the unavailable bashwalker parser (gate-logs/T3-suite.log:95, gate-logs/T3-suite.log:3891). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN [impl] | Correct the guidance that `network_access` settles authenticated prior art — with the grant enabled, both real Codex roles reached loopback, while `gh pr list` exited 1 because its config was denied (docs/05-check.md:1372, docs/05-check.md:1504). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that including doctor and changing the instance’s bypass-enabled reviewer configuration at upgrade are acceptable for this rollout — a reviewer still configured with the bypass is refused before it can review a bundle (brief.md:21, brief.md:56, template/tests/test_codex_check_leaf_confine.py:604). |

I checked merged history for all 26 affected paths and intersected the changed-file lists for all 14 closed-unmerged PRs returned by GitHub with those paths. The overlaps covered builder confinement, remark rounds, stack and merge behavior, gate retries, and a PR check probe. No overlap duplicated Codex Check credential confinement. The disposable target matched the patch, and I restored it after the pre-fix run. [Merged history](https://github.com/eduralph/pdca-harness/commits/main/) [Closed pull requests](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged)

I used the frozen logs for the instance-level wrappers. The disposable checkout has a single base commit and no release tags, so the full render and update-compatibility result comes from the frozen T3 run. I independently checked that the new suite imports the production package and invokes both production Check entry points (template/tests/test_codex_check_leaf_confine.py:50, template/tests/test_codex_check_leaf_confine.py:275, gate-logs/C5-prod-path.log:10).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 981, codex Check leaf denied credential reads

**Verdict: could not refute the fix.** I found no way to a credential read, a write outside the
policy, or an unproved spawn. One small defect is in the option list this diff adds. It fails
closed and exposes nothing.

My sandbox cannot nest `bwrap`, so the four `LiveCodex` tests skip here (24 others pass). For
those I rely on the frozen C4 log. My own probes ran the real codex-cli 0.179.0 against a
loopback model and read the policy codex handed to its sandbox helper. They show which policy
codex applied, not that the kernel enforced it.

## Finding

- NEEDS-HUMAN [impl] — `--json` is documented and allow-listed for the leaf's `argv`, but a leaf that carries it can never run (`template/src/pdca_harness/families.py:433`, `docs/05-check.md:1243`). Severity P3.
  - **Failing case:** `argv = ["codex", "exec", "--sandbox", "workspace-write", "--skip-git-repo-check", "--json"]`. `codex_check_argv` keeps the word, then `_spawn_argv_at` adds the family's own `--json` (`template/src/pdca_harness/leaves.py:290-291`). I ran that composed argv: codex exits 2 with `the argument '--json' cannot be used multiple times` and makes no model request.
  - **Why nothing catches it:** the proof runs `codex sandbox` without `--json`, so it passes and doctor has nothing to report (`template/src/pdca_harness/doctor.py:264-268`). The test that calls this argv confined and spawned (`template/tests/test_codex_check_leaf_confine.py:389`) uses a fake `codex` that accepts the repeat.
  - **Scope:** a doubled `--json` failed before this diff too. New here are the docs line, the allow-list entry and the test that say it works.
  - **Fix:** drop `--json` from the returned `argv`, as `--sandbox` is dropped, or take it off the list and out of docs 05. Make the fake refuse a repeated `--json`. The other options I composed and ran did reach the model: `--ephemeral`, `--ignore-rules`, `--strict-config`, `--color`, `-m` given twice, `--disable`, `-c`. I did not run `--oss`, `--local-provider` or `--enable`.

## Attempted to refute, could not

- **The red→green evidence.** The C4 green leg ran all 28 tests of the new file with no skip, so criterion (a) ran on the gate host. The red leg fails for the right reasons: the decoy login reached the model's requests (`template/tests/test_codex_check_leaf_confine.py:922`) and the escalated command ran (`:964`), for the reviewer and the advisory. The tests drive the production Check sites, not a copy.
- **Iteration 2, item 1: remote executors** (`template/src/pdca_harness/leaf_confine.py:1228`). Real codex did contact my listener with `CODEX_EXEC_SERVER_URL` set, and with the three `CODEX_EXEC_SERVER_NOISE_*` variables set, so refusing both is warranted. Empty values contacted nothing, as the code claims. The same names in `$CODEX_HOME/.env`, which the harness does not read, contacted nothing either.
- **Iteration 2, item 2: codex's login variables.** With `GH_TOKEN` and `CODEX_API_KEY` set in the flow, neither was in the environment of the command's sandbox helper. C4 shows codex still logging in with each of its two variables.
- **`codex exec` applying a weaker policy than the `codex sandbox` proof** (`template/src/pdca_harness/leaf_confine.py:1030`). Both applied the same policy, or both refused to start, under a default config and 13 hostile ones. These included `sandbox_mode = "danger-full-access"`, a legacy profile, a same-named permission profile, `writable_roots = ["/"]`, `experimental_use_profile` and several feature flags.
- **Organisation settings served from the cloud.** `codex sandbox` fetches the same settings bundle `codex exec` uses, so the proof is not blind to it.
- **The operator's own execpolicy `allow` rules.** A command matching one still got the full deny and the same write limits, also for a `read-only` leaf.
- **Sub-agents,** which codex offers the leaf by default. A child under a custom role that set its own `sandbox_mode`, `default_permissions`, `shell_environment_policy`, `allow_login_shell` or approval keys still ran under the harness's policy. Login shells and escalation were refused.
- **The deny list on an ordinary home** (`template/src/pdca_harness/leaf_confine.py:966`). The live tests only use a home below `/tmp`. For a home the leaf cannot write to, codex masked each existing location once and skipped the missing ones, so the double mount of iteration 1 does not come back there.
- **Plan advisories losing their network grant** through the changed `network_argv`. They never receive it (`template/src/pdca_harness/leaves.py:7587-7600`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 981 (codex Check leaf: credential reads)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every
line cited is on the patched tree at `$PDCA_TARGET`.

**Verdict: I found no correctness bug that needs a fix in this PR.** The items below are
minor advisory notes, and none of them needs a human decision.

What I checked and found sound:

- **Refusals are filed as #936's are.** A refusal from the preflight surfaces as `_LeafNotSpawned`.
  `_invoke_leaf_resilient` treats it as non-transient, so it stops after one attempt and writes the
  record settled. `_format_leaf_attempt` writes the same "not spawned" record as
  `_confine_and_seed`, and `_LeafHarvest.run` files it as `_FAIL_STARTUP`
  (`template/src/pdca_harness/leaves.py:1426`). The two text helpers
  `_not_spawned_reason` / `_not_spawned_record` are a good reuse: they remove the copy that was
  inlined in `_confine_and_seed`.
- **The proof subprocess cannot be left running.** It runs in its own session, the deadline is
  checked inside a polling loop, and on timeout or cancel the whole group is killed with
  `killpg` and the pipes are drained (`template/src/pdca_harness/leaf_confine.py`,
  `_CodexPolicy._run`).
- **Glob paths are handled.** `_codex_denies` tests for a pattern with `"?" in path`, and that
  is right: `_rule_path` (`leaf_confine.py:303-305`) rewrites every glob character to `?`
  before the path gets there. Two paths missing the same parent collapse to one deny through
  `_cut_where_closed` and `dict.fromkeys`, which is the carry-forward item 1 fix.
- **Doctor's posture row and dependency rows treat a codex leaf correctly.** `exempted` stays
  False for codex, because `c.confined` is False and the codex profile has no
  `settings_scope_argv`. `_sandbox_expected` (`template/src/pdca_harness/doctor.py:419-422`)
  does not count a codex leaf. Both match the brief's cases.
- **The live test ran.** In the C4 green leg the new module reports `Ran 28 tests … OK` with no
  `skipped=` (`gate-logs/C4-verify.log:11-15`), so the `LiveCodex` cells ran and passed for
  both sites. In the red leg the offline cells fail without the fix, so the tests can fail.

Minor notes (P3, advisory):

- `template/src/pdca_harness/doctor.py:266-268`: doctor runs the proof in a fresh `/tmp`
  directory with an environment that has no `PDCA_TARGET`. So the first refusal in
  `_CodexPolicy.prove` never fires in doctor: it refuses a leaf whose cwd or target lies under a
  denied path (`leaf_confine.py`, the loop at the top of `prove`). In that one edge case doctor
  could say OK for a leaf that the spawn then refuses, which falls short of the letter of
  criterion (d). Doctor cannot know a bundle's target, so this is probably acceptable. A
  one-line note in the doctor docstring would make the limit explicit.
- `template/src/pdca_harness/doctor.py:266`: `tempfile.TemporaryDirectory(...)` sits inside a
  `try` that catches only `leaves._LeafNotSpawned`. An `OSError` from creating the directory,
  such as a full or unwritable `$TMPDIR`, would crash `pdca doctor` instead of becoming a row.
  That is unlikely, and it fails loudly rather than open.
- `template/src/pdca_harness/leaf_confine.py:995-1007`, `_codex_shell`: this rebuilds codex's
  choice of shell from `pw_shell`, then `bash` on PATH, then `zsh`. The variable check in the
  proof (`leaf_confine.py:1068`) only means something while that choice matches the shell
  codex really gives the leaf's commands. If the user's login shell is something other than
  bash, zsh or sh, or a later codex changes its rule, the proof could run bash while the
  commands run in a shell that reads a different startup file (`~/.zshenv`). The live test
  covers bash only. That is acceptable given `allow_login_shell=false`, but a drift here goes
  unnoticed.
- `template/src/pdca_harness/leaf_confine.py:1282`: `_note_ignored_overrides` now runs for
  codex leaves too, but its text still says the harness "confines it to its seeded sandbox
  policy". A codex leaf gets no seeded policy: its policy is on the argv. This is only the
  wording of a stderr note.
- `template/src/pdca_harness/leaves.py:6449`: the `_LeafNotSpawned` arm added to
  `_failure_class` cannot be reached on the Check paths, because `_LeafHarvest.run`
  (`leaves.py:1426`) catches the exception first. The other caller, the plan advisory at
  `leaves.py:7554`, passes no preflight. It is harmless as a defensive default, and it can stay.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Decide whether to exclude installations whose managed settings require model-approved escalation — that configuration was unexercised, and the documented possibility of a command running outside the sandbox exceeds what the local file and environment proof establishes (docs/05-check.md:1307, template/src/pdca_harness/leaf_confine.py:1030).
- [x] T5 Judgment — Correct the guidance that `network_access` settles authenticated prior art — with the grant enabled, both real Codex roles reached loopback, while `gh pr list` exited 1 because its config was denied (docs/05-check.md:1372, docs/05-check.md:1504).
- [x] Validation — fitness-to-purpose — Confirm that including doctor and changing the instance’s bypass-enabled reviewer configuration at upgrade are acceptable for this rollout — a reviewer still configured with the bypass is refused before it can review a bundle (brief.md:21, brief.md:56, template/tests/test_codex_check_leaf_confine.py:604).
- [x] `--json` is documented and allow-listed for the leaf's `argv`, but a leaf that carries it can never run (`template/src/pdca_harness/families.py:433`, `docs/05-check.md:1243`). Severity P3.
- [x] external dependency: codex-sandbox — criterion (a): the live cells with the real codex and its real sandbox, for the reviewer and the advisory, could not run in this session
- [x] builder-declared external dependency `codex-sandbox` was REFUTED deterministically — its detect cmd (`codex sandbox -- /bin/sh -c :`) exited 0, so the dependency is present and full Check ran (#341); weigh the builder's claim against the review before accept
- [x] **The operator's own denies are left out of the policy dimension.** Criterion (b) pins the argv to "every location `_deny_credentials` puts in `denyRead`", and the bullet on deny locations follows `_deny_credentials` ("denied where `_deny_credentials` denies it for claude"). A confined claude leaf also gets the operator's own `denyRead` paths, `envVars` denies and checked `allowRead` carve-outs from each Claude Code config dir's `settings.json` (`leaf_confine.py:760-790` `_operator_denies`, applied at `:842-855` and `:1275-1276` "theirs, which the scope flag would drop (#936)"). The brief does not say whether a codex leaf carries them as extra `"deny"` entries or `shell_environment_policy.exclude` names, or deliberately does not. If it does not, then a claude leaf and a codex leaf under the same `pdca.toml` deny different sets, and the same doctor text (`_NAMED_MINIMUM`, `doctor.py:280`) describes both. "New credential locations" is out of scope, but these locations are not new. The default rule cannot decide this because it is not a refusal case. Name it in scope (with an allowRead rule, since codex profiles have no allow-inside-deny equivalent stated in Facts) or out of scope.
- [x] **The flow-environment dimension has no codex row.** For claude the harness refuses a confined leaf when the flow sets a variable that defeats the seed (`leaf_confine.py:881-885` `_REFUSED_ENV`: `CLAUDE_CODE_RESTRICTED`, `NODE_OPTIONS`; checked at `:1020-1021`). The brief's *Cases* cover the operator's `config.toml` (a `sandbox_mode` there does not win, and a same-named profile merges). They do not cover the environment that decides which `config.toml` codex reads, or what codex does: `CODEX_HOME` pointing at a directory with a merged same-name profile, `NODE_OPTIONS` reaching the npm `codex` shim, or any codex environment switch for the sandbox. The default rule says "not spawned" only for cells Do recognises. As written, Do may never list this cell, and (a) runs with a scratch `CODEX_HOME` that hides it. Say whether `_unconfinable_env` applies to codex, and give the codex list or state that there is none.
- [x] **The "no home found" outcome of building the deny conflicts with the default rule.** `_deny_credentials` does not fail when `$HOME` is empty or relative and the system records no home. It prints a note and denies only the locations named by a variable or under `/run` (`leaf_confine.py:654-657`), and a confined claude leaf still runs. For codex the brief says nothing. The default rule ("not spawned") and the bullet "denied where `_deny_credentials` denies it for claude" lead to opposite outcomes here. (A build that *raises* is covered: `:1286-1294` refuses a confined leaf, which matches (c).) Pick one outcome.
- [x] **Doctor (d) does not cover the version and sandbox-start states, and the claim that codex never counts.** The *Cases* make "codex too old for permission profiles, or its sandbox cannot start" a refusal. Criterion (d) wants doctor's row to be "a required failure for one the harness refuses". But doctor's posture comes from `_check_leaf_readings`, the argv-only reading of the spawn (`doctor.py:1135-1137`, `_check_leaf_posture` `:300-337`). The brief does not say whether doctor probes `codex --version` and sandbox start, so that a too-old or unstartable codex shows MISSING, or reports OK for a leaf that will then be refused at spawn. Separately, `_sandbox_expected` says "codex and gemini have none, so they never count" (`doctor.py:372-373`, and `:382-385`). Once codex is confined by its own sandbox, the brief does not say whether the "leaf sandbox" dependency rows should count a confined codex leaf (for example bwrap/landlock on Linux) or stay silent.
- [x] **"Confined" is wired as "claude" today, and the Cases don't say how a confined codex leaf avoids that.**
- [x] **A `read-only` reviewer gets *widened*.**
- [x] **The scope goes beyond what the issue scoped.**
- [x] **The approval-policy claim isn't backed by any criterion.**
- [x] **(b) and the "too old" case can't be checked as written.**
- [x] size backstop — this slice is behaving oversized: patch is 183 KB (threshold 125 KB); patch touches 26 files (threshold 25). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- By / date: Eduard Ralph / 2026-12-24

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up: codex Check leaf, managed settings. Before each spawn and in doctor, read the approval settings codex resolves (`codex app-server`, `thread/start`; not `config/read`, which still says "never") and refuse the leaf when approval is not "never" and the reviewer is a model.
- Follow-up: docs 05 says `network_access` settles a codex reviewer's closed-PR prior-art check; no longer true, since `gh` has no login inside the sandbox (see #913). Correct the text.
- Follow-up (P3): `--json` in a codex Check leaf's `argv` is documented and allowed, but the harness adds it again and codex exits 2. Drop the repeat or take it off the list, and make the fake codex refuse it.
