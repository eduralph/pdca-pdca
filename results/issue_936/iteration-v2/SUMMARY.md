# Result — issue 936 / claude-check-leaf-always-runs-under-seeded-policy

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: Offline unit tests on the seeded file, the spawn argv and the error log, plus the blocking live check below. The letters (a), (e), (g) are kept from parent #916's criteria on purpose — #917 cites "#936's criterion (e)" — and the missing letters went to the siblings: (b), (c), (d), (f), (h) to #935, (i) to #934. (a) **Always seeded:** every claude Check reviewer and advisory gets the seeded file (`sandbox.enabled: true`, `allowUnsandboxedCommands: false`, `failIfUnavailable: true`, #935's deny blocks), whether or not any `[leaves.sandbox]` key is set, and its argv carries exactly `--setting-sources project`, whatever `[families.claude] settings_scope_argv` says. (e) **Refuse:** when the seed cannot be written (OSError), or the leaf runs Claude Code but cannot be confined, it is NOT spawned. A settled `check-review.error.log` (or the advisory's) of the existing `_FAIL_STARTUP` class (`:3372`) is written, naming the seed path and the error (or the reason it cannot be confined), so `review_never_ran` and the §6 "leaf did not run" placeholder take their existing routes. Not `_FAIL_SANDBOX` (`:3374-3378`: only the vendor's own evidence sets it). The `_FAIL_STARTUP` prose (`:3474-3479`) also names "the harness could not write the sandbox policy the leaf must run under"; the status table stays at four labels. **Detection:** claude is recognised by family `claude`, by Claude Code in command position (through `env` incl. `-S` / `--split-string[=]` split with `shlex`, `npx` / `npm exec` / `pnpm dlx` / `bunx` of `@anthropic-ai/claude-code`, `node …/cli.js` of that package), not by `claude` appearing in a non-command word (`codex exec -C ~/src/claude` is not refused). A known non-claude family is taken at its word; docs 05 states this as the trust boundary. The refusal text written to the error log does not contain the word `generic` (asserted in the test), so it does not point at a bypass. **Families:** the template's `other` choice keeps working, and an instance that already declares `[families.other]` still loads after `copier update` (treat `other` as known rather than rendering a second table). A reviewer / advisory with no `family` set (or an unknown one) resolves as today (`families.resolve`, `families.py:132-147`: the `generic` profile), and then: if argv detection finds Claude Code in command position, it is treated as claude (seeded and confined, or refused if it cannot be confined); otherwise it runs exactly as today, with no seed and no refusal. Pinned by two test rows: no family + argv `claude -p` → seeded file and `--setting-sources project`; no family + argv `my-reviewer --flag` → spawned, no seed. **Operator denies:** the operator's user-level `sandbox.filesystem.denyRead` and `permissions.deny` `Read(...)` rules are copied into the seed (`--setting-sources project` would otherwise drop them). An operator `allowRead` is carried only when it sits inside one of their own copied denies and, after `os.path.normpath` and symlink resolution, reaches no harness-denied location (`~/src/../.ssh` with `~/src` a symlink is dropped). (g) **Codex unchanged:** a codex reviewer's argv and seeding are as today. Stub leaves never reach the seed.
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

Review #936’s fix to require the seeded sandbox policy for Claude Check reviewers and advisories, including leaves with no exemptions.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives observable criteria for no-exemption startup, refusal on seed failure, and Codex compatibility, and requires a separate live vendor check. |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the candidate tests retained, the no-exemption case lacked the seed and the simulated write failure still reached the spawn boundary. `template/tests/test_driver_slice.py:1858`, `template/tests/test_driver_slice.py:1776`. |
| C3 Change | PASS | The changes stay within the Check launch, credential policy carry-over, family compatibility, and operator documentation defined by the brief. `template/src/pdca_harness/leaves.py:4402`, `template/src/pdca_harness/families.py:140`, `docs/05-check.md:941`. |
| C4 Verification (red→green) | PASS | The same 116-test driver slice had 96 failures with the fix stashed and passed after restoration, matching `gate-logs/C4-verify.log`. `template/tests/test_driver_slice.py:2133`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Enforce project-only scope in the effective Claude option segment or refuse the launch. Both Check sites requested a spawn with the required flag after Claude’s end-of-options marker, where it is positional and cannot restrict settings sources. `template/src/pdca_harness/leaves.py:635`, `template/src/pdca_harness/leaves.py:651`, `template/src/pdca_harness/leaves.py:4117`. |
| T1 Structure | PASS | Both Check entry points use the same pre-spawn policy decision and settled startup-refusal path, so a seed failure is filed through the existing unavailable-review flow. `template/src/pdca_harness/leaves.py:4501`, `template/src/pdca_harness/leaves.py:4551`, `template/src/pdca_harness/leaves.py:4978`. |
| T2 Shape | FAIL | Define an empty `allowedDomains` list as disabling the domain grant. The current wording says it seeds nothing, which misstates whether the sandbox starts under the default network configuration. `docs/05-check.md:995`, `docs/05-check.md:849`. |
| T3 Runtime | PASS | The local driver suite passed 2,990 tests with two skips, and a real Copier update preserved an instance-owned `[families.other]` table. `gate-logs/T3-suite.log` records the release-tag update cases passing. `tests/test_update_compat.py:240`. |
| T4 Contribution | N/A | The PR description and commit message are drafted after Check. The substantive contribution audit runs at publish, as recorded in `gate-logs/T4-contribution.log`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve non-Claude shell commands with quoted punctuation and enforce a single scope flag. Both Check paths falsely refused a shell that only printed text and accepted duplicate project scopes, which the test count can miss in the equals form. `template/src/pdca_harness/leaves.py:3932`, `template/tests/test_driver_slice.py:563`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm real Claude Code starts and enforces the actual seed with no `[leaves.sandbox]` keys. The supplied profiled `bwrap` could not create a namespace here, so the offline evidence establishes the seed and spawn arguments only. `docs/05-check.md:953`. |

### Independent evidence

- The supplied disposable target matched the patch in reverse-apply checks before and after the stash and restore. The C5 production-path scanner reports that the patch adds no new test file. The extended in-tree test invokes the production reviewer and advisory, replacing process start at the heartbeat boundary. The argv findings above came from independent observations at that boundary. `gate-logs/C5-prod-path.log`, `template/tests/test_driver_slice.py:594`.
- Local docs lint, the 70-page render and link audit, all six docs-checker tests, and the base versions of the relative-link and ADR-index checks passed. The frozen docs gates likewise record a clean lint and link audit. `gate-logs/T2-docs.log`, `gate-logs/host-ci-docs.log`.
- The Copier compatibility check rendered the supplied pre-fix base with the `other` choice, added an instance-owned family table, and upgraded to the patched candidate. The answers file advanced and the updated config loaded the instance override. The local root suite completed 47 tests using Copier’s Python and skipped the previous-release group because this checkout has no release tags. The frozen root run passed all 52 tests, including that group. `gate-logs/T3-suite.log`.
- Prior art was checked by all seven affected paths against upstream main’s commit history and the changed-file lists of all ten closed, unmerged PRs returned by GitHub. This confirmed the three merged precedents. Six unmerged PRs shared paths. #598–#600 concern gate and iteration behavior, including wording in the existing unavailable handlers. #637, #639, and #648 concern merge and stack settings. None implements this seed-and-refuse invariant. [#230](https://github.com/eduralph/pdca-harness/pull/230), [#288](https://github.com/eduralph/pdca-harness/pull/288), [#290](https://github.com/eduralph/pdca-harness/pull/290), [closed and unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged).

### Required live check

1. On the Linux build host, put the directory containing the symlink to `/usr/local/lib/crpdca/bwrap` first on the flow’s `PATH`. Confirm with `readlink -f "$(command -v bwrap)"`, then run `bwrap --unshare-user --ro-bind / / -- /usr/bin/true`. The latter returned exit 1 here with “No permissions to create a new namespace.”
2. In the patched harness instance, use a prepared Check fixture with actual Claude command leaves, a harmless rerun, and all `[leaves.sandbox]` keys unset. From the instance root, run `./scripts/pdca run 936` on the prepared BUILT bundle, or substitute the fixture’s bundle ID. Repeat #935(h)’s live observations against the actual seed in the leaf’s temporary working directory. Capture one effective `--setting-sources project`, `enabled: true`, `allowUnsandboxedCommands: false`, `failIfUnavailable: true` and inherited credential denies, and successful sandboxed execution of the harmless test. Inspect the review and advisory artifacts for a substantive result and record the evidence in the bundle’s `MANUAL-VERIFICATION.md`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 936 (claude Check leaf always runs under the seeded policy)

Result: I could not refute the main fix. The red→green proof is real and runs through the production code. I found one concrete input that gets past the confinement check, but it needs an odd config. Two more items need a human decision.

## Refutation attempts that failed

- **The red→green proof holds.** `gate-logs/C4-verify.log:121-123` shows 116 tests OK with the fix. `gate-logs/C4-verify.log:1416-1418` shows 96 failures with the production change reverted. Of the 16 tests the patch adds or renames, only `test_a_stub_check_leaf_never_reaches_the_seed` passes before the fix, and that is correct: it guards behaviour that `main` already has. I re-ran `tests.test_driver_slice` on the patched tree and got 116 OK.
- **The tests exercise production code, not a copy.** `template/tests/test_driver_slice.py:614-630` and `:667-680` call the real `_run_review_sandboxed` and `_run_advisory_sandboxed`. Only the process start (`progress.run_with_heartbeat`) or `_invoke` is replaced. The C5 row's pass in `check-gates.json` is empty ("patch adds no new test file — nothing to assert"), but its claim still holds when you read the tests.
- **The round-1 holes are closed.** I ran `_claude_check_leaf` (`template/src/pdca_harness/leaves.py:4083`) against about 95 argv. Results:
  - Refused: `bash -lc`, `sh -c`, `zsh -o pipefail -c`, `bash -c -- '…'`, `env -S "bash -lc '…'"`, `env -S 'claude\_-p\_--settings\_/x'`, `sudo -iu bob`, `sudo --login`, `env --ch=…`, `--setting-sources project,user`, `--setting-sources=`, and a trailing `--settings` with no value.
  - Confined, as they should be: `npm exec <pkg> -- -p`, `npx --prefix /x <pkg>` (`--prefix` does not change npm's run directory), and `env -S 'claude -p \c --settings /x'` (env drops everything after `\c`).
- **Codex is unchanged, criterion (g).** At `template/src/pdca_harness/leaves.py:4355-4371`, a profile with `claude=False` and no `settings_scope_argv` takes the same branches as before the patch.
- **A failed seed refuses the leaf.** Any exception in `template/src/pdca_harness/leaves.py:4398-4418` raises `_LeafNotSpawned` for a claude leaf. `_refuse_unspawned` (`:4501-4520`) then writes a settled log and a `_FAIL_STARTUP` placeholder.
- **The symlink case is now tested.** Round 1 asked for a test where `~/keys` links to `~/.ssh`. It is now pinned at `template/tests/test_driver_slice.py:2287` and `:2323`.

## Findings

- NEEDS-HUMAN [impl] — **A `--` in the claude command's own argv puts the harness's flag after end-of-options, and the leaf is still reported confined.** `_launch` returns the words after the command as `tail` (`template/src/pdca_harness/leaves.py:4012-4018`). `_claude_check_leaf` (`:4083-4121`) never checks that tail for `--`.
  - Failing case: with `family = "claude"` or no family, `argv = ["claude", "-p", "--"]` returns `_Confinement(claude=True, refusal="", scoped=False)` (I ran this). `_invoke` appends the role, scope and stream flags after argv (`:633-635`, `:675`). So the CLI gets `claude -p -- --agent reviewer --setting-sources project --output-format stream-json --verbose`.
  - Claude Code reads everything after `--` as positional arguments. The harness itself relies on that for the interactive seed (`template/src/pdca_harness/families.py:109-112`). So `--setting-sources project` never takes effect, and the CLI loads the operator's user and local settings next to the seed. That is the state the patch refuses for `bash -c`.
  - `env -S "claude -p --" x` behaves the same way. `["claude", "-p", "--", "--setting-sources", "project"]` is worse: it gets `scoped=True`, so the harness adds no flag at all.
  - The config is unusual, and the likely outcome is a leaf that fails on bad arguments. But it breaks the "refuse when it cannot be confined" rule.
  - Fix: refuse in `_claude_check_leaf` when `"--"` is in `launch.tail`, and count only a `--setting-sources` that comes before it toward `scoped`. Add rows for this to the `refused` table at `template/tests/test_driver_slice.py:2150`.
- NEEDS-HUMAN [human] — **The blocking live check has no evidence, yet the overall result is pass.** `brief.md:10` calls the by-hand re-run of #935's check (h) BLOCKING and "part of the success criterion, not optional". That check runs against the real seed, with no `[leaves.sandbox]` key and the `/usr/local/lib/crpdca/bwrap` link first on PATH.
  - `check-gates.json:3` reports `"overall": "pass"`, but no row covers this check.
  - I can't see whether the bundle ships the `MANUAL-VERIFICATION.md` item. It is not in `patch.diff` or in my inputs.
  - None of the offline evidence shows that the CLI actually starts with `failIfUnavailable: true` and `--setting-sources project` and no exemption. On this host, stock `/usr/bin/bwrap` fails, so for now the pass covers only the offline legs. If the item is missing from the bundle, the builder left it out and must add it.
- NEEDS-HUMAN [human] — **Claude is detected only through a fixed list of launchers. With no family set, any other wrapper still runs claude without the seed.**
  - With `family` empty, `generic` or `other`, each of these returns `claude=False`, so the leaf gets no seed, no flag and no refusal (I ran each one):
    - `["mise", "exec", "--", "claude", "-p"]`
    - `["direnv", "exec", ".", "claude", "-p"]`
    - `["ionice", "-c3", "claude", "-p"]`
    - `["flock", "/tmp/l", "claude", "-p"]`
    - `["xargs", "claude", "-p"]`
    - `["firejail", "claude", "-p"]`
    - `["unbuffer", "claude", "-p"]`
    - `["script", "-qc", "claude -p", "/dev/null"]`
  - That is the behaviour from before #936, which the invariant at `brief.md:7` ("never runs without") rules out. The list lives at `template/src/pdca_harness/leaves.py:3777`.
  - A related case: under `family = "claude"`, `["su", "-c", "claude -p", "bob"]` is reported confined. But `su -c` hands the words after it to the shell as `$0`, `$1`, …, the same as the `bash -c` case the patch refuses.
  - `docs/05-check.md:910-920` admits this limit ("a launcher it does not know … hides the CLI the same way"). The brief's own Detection list is also narrower than what was built. So this does not break the spec, but the invariant still has a documented hole.
  - The decision for the human: accept that as the trust boundary, or fail closed for unrecognized commands. A simple fail-closed rule ("any argv word named `claude`") would clash with the brief's `codex exec -C ~/src/claude` row, so it would need to be narrower.
  - Either way, adding `su` and `runuser` to `_LAUNCHERS` with `-c` / `--command` as a command-line option is a cheap fix for the `su` case.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — #936 (claude Check leaf always runs under the seeded policy)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency. Line numbers are on the patched tree at `$PDCA_TARGET`.

I found no blocking correctness bug. I ran about 20 argv probes against `_claude_check_leaf`, covering `env -S` with `\_`, `--split-string=`, `npx --package=… --`, `npm exec … --`, `bash -c '… "$@"'`, `sudo --login`, the abbreviation `env --ch=`, `--setting-sources=project` with a later `--settings=`, and `CLAUDE_CONFIG_DIR=` before `claude`. Each gave the result the brief asks for. Both carry-forward defects are fixed and have test rows: the shell `-c` launchers (`leaves.py:3777` `_POSIX_SHELL`, refused via `_launch` at `:3990`) and env's own `-S` escapes (`_env_split`). The symlink-only `allowRead` case (`~/keys/pub`) now has its own assertion. The seed-failure path raises `_LeafNotSpawned` and does not fall back to the ambient sandbox (`leaves.py:4412-4421`). The refusal text does not contain "generic". The gates are green: C4 passed, and T3 ran 2990 tests OK.

## Findings

- NEEDS-HUMAN [human] — When no family is set, the command check only knows the launchers in `_LAUNCHERS` (`template/src/pdca_harness/leaves.py:3777`). Some common wrappers are not on that list, so a leaf behind one of them runs Claude Code without the seed or the flag, as it did before #936. Probes that returned `claude=False`: `ionice -c3 claude -p`, `taskset -c 0 claude -p`, `uv run claude -p`, `script -qc 'claude -p' /dev/null`, and `node -e "require('@anthropic-ai/claude-code/cli.js')"`. The last one gets through because `-e` / `--eval` / `-p` are missing from `_NODE_VALUES` (`:3771`). This matches the brief's rule ("otherwise it runs exactly as today") and the trust boundary in docs 05, so it is not a bug. A human should still decide whether to add `ionice`, `taskset`, `chrt` and `uv run`, and node's `-e`. Either way, docs 05 should say plainly that an unlisted wrapper without `family = "claude"` is not detected. With `family = "claude"` these cases are fine: the flag is appended and reaches the CLI, except for `script -c`, which fails loudly instead.
- `template/src/pdca_harness/leaves.py:3720` — Efficiency nit, not tagged. `_carry_operator_denies` calls `_credential_homes()` again, and `_operator_read_denies` calls `_claude_config_dirs(homes)` again (`:3673`). `_deny_credentials` has just computed both (`:3545`, `:3550`). Both walk the home and config dirs. Once per seed is cheap, but passing the lists through would also make sure the two blocks of the seed are built from the same view of the home directory.
- `template/src/pdca_harness/leaves.py:4114` — Simplification nit, not tagged. The "family" word list passed to `_settings_flags` mixes complete argv pieces (`stream_argv`, `network_argv`) with bare flag names (`agent_flag`, `grounding_flag`, `model_flag`) and the un-rendered `effort_argv` template (`{effort}`). Only the complete argv pieces can carry a `--settings` / `--setting-sources` pair in a real config. Scanning the bare names does no harm but says something the code does not mean, and `_settings_flags` would read the next list item as the flag's value. Checking only `stream_argv`, `effort_argv` and `network_argv` would be simpler and more accurate.

Apart from these, the diff is clean on both lenses. I found no off-by-one, resource leak or wrong exception handling in the new seed / refuse path. The tests run both Check sites through the real spawn path (`_check_site`), not a copy of it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Enforce project-only scope in the effective Claude option segment or refuse the launch. Both Check sites requested a spawn with the required flag after Claude’s end-of-options marker, where it is positional and cannot restrict settings sources. `template/src/pdca_harness/leaves.py:635`, `template/src/pdca_harness/leaves.py:651`, `template/src/pdca_harness/leaves.py:4117`.
- [ ] T5 Judgment — Preserve non-Claude shell commands with quoted punctuation and enforce a single scope flag. Both Check paths falsely refused a shell that only printed text and accepted duplicate project scopes, which the test count can miss in the equals form. `template/src/pdca_harness/leaves.py:3932`, `template/tests/test_driver_slice.py:563`.
- [ ] Validation — fitness-to-purpose — Confirm real Claude Code starts and enforces the actual seed with no `[leaves.sandbox]` keys. The supplied profiled `bwrap` could not create a namespace here, so the offline evidence establishes the seed and spawn arguments only. `docs/05-check.md:953`.
- [ ] **A `--` in the claude command's own argv puts the harness's flag after end-of-options, and the leaf is still reported confined.** `_launch` returns the words after the command as `tail` (`template/src/pdca_harness/leaves.py:4012-4018`). `_claude_check_leaf` (`:4083-4121`) never checks that tail for `--`.
- [ ] **The blocking live check has no evidence, yet the overall result is pass.** `brief.md:10` calls the by-hand re-run of #935's check (h) BLOCKING and "part of the success criterion, not optional". That check runs against the real seed, with no `[leaves.sandbox]` key and the `/usr/local/lib/crpdca/bwrap` link first on PATH.
- [ ] **Claude is detected only through a fixed list of launchers. With no family set, any other wrapper still runs claude without the seed.**
- [ ] When no family is set, the command check only knows the launchers in `_LAUNCHERS` (`template/src/pdca_harness/leaves.py:3777`). Some common wrappers are not on that list, so a leaf behind one of them runs Claude Code without the seed or the flag, as it did before #936. Probes that returned `claude=False`: `ionice -c3 claude -p`, `taskset -c 0 claude -p`, `uv run claude -p`, `script -qc 'claude -p' /dev/null`, and `node -e "require('@anthropic-ai/claude-code/cli.js')"`. The last one gets through because `-e` / `--eval` / `-p` are missing from `_NODE_VALUES` (`:3771`). This matches the brief's rule ("otherwise it runs exactly as today") and the trust boundary in docs 05, so it is not a bug. A human should still decide whether to add `ionice`, `taskset`, `chrt` and `uv run`, and node's `-e`. Either way, docs 05 should say plainly that an unlisted wrapper without `family = "claude"` is not detected. With `family = "claude"` these cases are fine: the flag is appended and reaches the CLI, except for `script -c`, which fails loudly instead.
- [ ] **The prerequisite is not on the base, and the brief still targets `main`.** Brief line 4 says "eduralph/pdca-harness @ main". Line 11 says "Depends on #935 (its deny builder is what this child always seeds)". Criterion (a) requires "#935's deny blocks" in the seed. `dependency-state.json` shows `935` as `"state": "PLANNED"`, so it is not merged. Grepping `template/src/pdca_harness` on the target for `935|denyRead|def _.*deny` finds nothing. Line 14 also says "Import only existing API". If Do starts from `main`, it either has to rebuild #935's deny builder (a hidden second change) or cannot meet (a). The brief should either declare `Stacks on: 935` with 935's branch as the base, or hold this bundle until 935 lands.
- [ ] **This is several fixes, not one.** The in-scope list on line 6 has at least four separable changes, each with its own tests and review surface:
- [ ] **One criterion has two acceptable outcomes, so it can't fail.** Line 3 says: "A reviewer / advisory with no `family` set keeps running, **or gets a clear release note**." Either branch passes, and "clear" can't be checked by a gate. The brief should pick one behaviour and test it, for example: with no family set, the leaf is treated as claude when argv detection matches; otherwise it is `generic` and runs, and a named test proves which. "The refusal message does not steer to `generic` as a bypass" is also a prose judgement. It should be pinned as an assertion on the message text.
- [ ] **The criterion labels skip (b), (c), (d) and (f).** Line 3 lists only (a), (e) and (g), and line 9 refers to "#935's (h)". Either criteria were lost when the brief was condensed, or the letters were copied from #935 or an earlier round. A reviewer can't tell whether (b)–(f) are intentionally dropped. The planner should re-letter the criteria or say what was removed.
- [ ] **The brief relies on evidence outside the bundle and the target.** Line 16 points Do at `/home/eddie/pdca/pdca-pdca-0.59/results/issue_916/iteration-v6/patch.diff`, a different checkout under `release/0.59`. It calls this a "working shape" with "four open defects". There was no `notes.json` or `sources/` in this run's inputs; only `brief.md` and `dependency-state.json` were present. So I could not check the claimed prior-attempt history, the four defects, or any maintainer constraint against the thread. If the round-6 patch matters, its relevant parts or a summary belong in `sources/`. Otherwise Do and Check can't see it, and the human should confirm that the "round 6" defects listed match the thread.
- [ ] **The by-hand check that blocks acceptance can't run on hosts like this one.** Line 10 makes a live run of #935's (h) "BLOCKING, part of the success criterion". This advisory itself could not start its sandbox here (nested userns denied). Line 6 (iii) predicts that every Check advisory on this instance gets a placeholder unless a bwrap with an AppArmor `userns` grant comes first on PATH. The brief defers the host fix to #917, which is also out of scope. As written, accepting this bundle is gated on a host property that no bundle in this wave provides. The human should decide which host will run it, or whether to downgrade it to a non-blocking §6 item.
- [ ] T5 Judgment — Confirm merged and closed or rejected prior art for all seven changed paths before treating this approach as current. The brief lists #290, #288, and #230, while the by-path search exposed one synthetic base commit and the bundle supplied no closed-PR records (`brief.md:12`, `docs/05-check.md:949`).
- [ ] **The blocking live check has no evidence here.** The brief makes the by-hand check BLOCKING and part of the success criterion. That check re-runs #935 (h) against the real seeded file with no `[leaves.sandbox]` key and `/usr/local/lib/crpdca/bwrap` first on PATH. `check-gates.json` has no C6 row, and its `overall: "pass"` covers only the offline legs. Every offline test mocks `_invoke`, so none of them shows that the sandbox starts with the unconditional `failIfUnavailable`. The bwrap copy is present on this host (`/usr/local/lib/crpdca/bwrap`). Someone must run the check before accept. One related observation: this advisory's own seed, written by the instance's pre-fix harness, holds only `allowLocalBinding`, with no `enabled` key. That is the defect as it stands. After the fix, this instance's claude advisories will refuse to start unless the flow's PATH has that bwrap first.
- [ ] **For leaves with no family, detection is an allow-list of launchers, and it misses real ones without a word.** With no family set, all of these return `(False, "")` and run with no seed, no flag and no warning: `ionice -c3 claude -p`, `flock /tmp/l claude -p`, `systemd-run --user --scope claude -p`, `mise exec -- claude -p`, `direnv exec . claude -p`, and `node --title x …/@anthropic-ai/claude-code/cli.js -p` (`leaves.py:3830`, `_LAUNCHERS`). This meets the brief's required set, and docs 05 says "and similar" and states the trust boundary (`docs/05-check.md:878-895`). Still, a launcher missing from the list silently means "unconfined". A human should decide whether that is acceptable, or whether a generic-profile Check leaf with a `claude` or `@anthropic-ai/claude-code` word anywhere in its argv should at least get a stderr warning (a warning, not a refusal, so `codex exec -C ~/src/claude` still runs).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Enforce project-only scope in the effective Claude option segment or refuse the launch. Both Check sites requested a spawn with the required flag after Claude’s end-of-options marker, where it is positional and cannot restrict settings sources. `template/src/pdca_harness/leaves.py:635`, `template/src/pdca_harness/leaves.py:651`, `template/src/pdca_harness/leaves.py:4117`.; T5 Judgment — Preserve non-Claude shell commands with quoted punctuation and enforce a single scope flag. Both Check paths falsely refused a shell that only printed text and accepted duplicate project scopes, which the test count can miss in the equals form. `template/src/pdca_harness/leaves.py:3932`, `template/tests/test_driver_slice.py:563`.; **A `--` in the claude command's own argv puts the harness's flag after end-of-options, and the leaf is still reported confined.** `_launch` returns the words after the command as `tail` (`template/src/pdca_harness/leaves.py:4012-4018`). `_claude_check_leaf` (`:4083-4121`) never checks that tail for `--`.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
