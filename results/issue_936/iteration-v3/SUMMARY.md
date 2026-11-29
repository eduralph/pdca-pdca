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

Review #936, which requires Claude Code Check reviewers and advisories to load the harness-seeded deny policy even without a sandbox exemption, or be refused before spawn.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable outcomes for unconditional seeding, refusal before spawn, and Codex compatibility, with a separate live acceptance check (`brief.md:3`, `brief.md:10`). |
| C2 Reproduction (red pre-fix) | PASS | With the production fix stashed and the new tests retained, the no-grant assertion found no policy and both Check sites tried to spawn despite an injected seed-write error (`template/tests/test_driver_slice.py:1781`, `template/tests/test_driver_slice.py:1856`). |
| C3 Change | PASS | The changes address one Check launch invariant across both entry points, including family resolution and the operator's read-deny migration (`template/src/pdca_harness/leaves.py:3714`, `template/src/pdca_harness/leaves.py:4776`, `template/src/pdca_harness/leaves.py:5203`, `template/src/pdca_harness/families.py:133`). |
| C4 Verification (red→green) | PASS | The same 116-test suite reported 130 failing assertions or subtests with the fix stashed and passed after restoration, matching the frozen gate's green and red legs (`template/tests/test_driver_slice.py:599`, `gate-logs/C4-verify.log:121`, `gate-logs/C4-verify.log:1824`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Refuse the launch when Claude's effective environment suppresses project settings — both Check sites wrote a seed and requested a spawn with restricted mode inherited, even though that mode discards the policy (`template/src/pdca_harness/leaves.py:4300`, `template/src/pdca_harness/leaves.py:644`, `docs/05-check.md:941`). |
| T1 Structure | PASS | Both Check entry points share the same confinement decision and settled startup classification, so orchestration sees a pre-spawn refusal consistently (`template/src/pdca_harness/leaves.py:4726`, `template/src/pdca_harness/leaves.py:4776`, `template/src/pdca_harness/leaves.py:5203`). |
| T2 Shape | PASS | The docs lint, 70-page site link audit, relative links, and ADR checks passed on rerun, and the migration instructions cover auth, network grants, and host startup (`docs/05-check.md:959`, `docs/09-configuration-reference.md:155`, `docs/11-troubleshooting.md:155`, `template/pdca.toml.jinja:873`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | The local driver suite ran 2,990 tests with two skips and the Copier interpreter passed the render suite. The frozen log shows the prior-release update cases that need tags absent from this copy (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2069`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve non-Claude shell launchers — a valid POSIX `case` label named `claude` made both Check sites refuse a command that only printed text (`template/src/pdca_harness/leaves.py:4035`, `template/src/pdca_harness/leaves.py:4129`, `template/tests/test_driver_slice.py:2138`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that the real Claude CLI loads the production seed and enforces it with no sandbox grant on the build host — the exact nested-user-namespace preflight exited 1 here, so the evidence stops at the seed and requested argv (`brief.md:9`, `brief.md:10`, `docs/05-check.md:974`). |

## Evidence

The C5 production-path gate scanned for newly added test files, of which there were none (`gate-logs/C5-prod-path.log:10`). I traced the changed tests through both production Check paths and reran the two uncovered cases with the subprocess start replaced by a recorder. Each restricted-mode invocation requested one spawn after writing the policy. Each invocation with the non-Claude `case` command requested zero spawns. Running the same `case` in `sh` exited 0 and printed only `non-Claude reviewer`. The parser treats a parenthesized pattern as a nested command.

I checked main's commit history for all seven changed paths and compared those paths with the changed-file lists of all 10 closed, unmerged PRs. Merged history includes the earlier fail-closed seed and family-profile changes. Six rejected PRs shared paths, and their overlapping hunks dealt with merge settings, gate retries, or placeholder reporting. I found no rejected prior implementation of unconditional Claude Check seeding. [Merged sandbox history](https://github.com/eduralph/pdca-harness/commit/5223533bd), [merged family profiles](https://github.com/eduralph/pdca-harness/commit/2ee991e42), [closed PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged).

## Live verification on the build host

1. Put the build host's AppArmor-enabled `bwrap` first on the flow's PATH. Verify the nested namespace condition with `command -v bwrap` and `bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true`. The review host returned “No permissions to create a new namespace” even through the intended `/usr/local/lib/crpdca/bwrap` binary.
2. From an empty scratch directory, point `review_source` at the patched template repository. The following calls the production seed writer with an empty `pdca.toml` and verifies the argv the harness would append. I ran this seed check here with a dummy GitHub config directory and confirmed its path and the `GH_TOKEN` deny were in the policy.

   ```bash
   review_live=$(mktemp -d "$PWD/pdca-936-live.XXXXXX")
   mkdir "$review_live/leaf" "$review_live/canary-gh"
   touch "$review_live/pdca.toml" "$review_live/canary-gh/hosts.yml"
   export GH_CONFIG_DIR="$review_live/canary-gh"
   PYTHONPATH="$review_source/template/src" python3 - "$review_live" <<'PY'
   import sys
   from pathlib import Path
   from pdca_harness import leaves
   from pdca_harness.config import Config, LeafConfig

   root = Path(sys.argv[1])
   cfg = Config.load(root)
   leaf = LeafConfig(mode="command", family="claude", argv=["claude", "-p"])
   profile = cfg.profile(leaf)
   decision = leaves._claude_check_leaf(profile, leaf, cfg)
   seeded = leaves._seed_sandbox_settings(cfg, root / "leaf", profile, decision)
   assert seeded and (root / "leaf/.claude/settings.json").is_file()
   assert leaves._sandbox_argv(cfg, profile, seeded=seeded, confine=decision) == [
       "--setting-sources", "project",
   ]
   PY
   ```

3. In `$review_live/leaf` launch `GH_TOKEN=pdca-review-canary claude -p --setting-sources project --allowedTools Bash Read` and feed it the #935(h) checklist on stdin. Use a disposable patched `PDCA_TARGET` inside the leaf directory for the Git checks. Confirm that ordinary Bash and the Git and toolchain checks run, the dummy credential env/file and protected Read targets are inaccessible, and the leaf can read its own saved output. Record statuses and counts only in the bundle's `MANUAL-VERIFICATION.md`. [Issue #935, criterion (h)](https://github.com/eduralph/pdca-harness/issues/935).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: #936, a claude Check leaf always runs under the seeded policy

I could not break the core fix. A claude reviewer or advisory with no `[leaves.sandbox]` key now gets the seed and exactly one `--setting-sources project`. A failed seed write stops the spawn. Family overrides of `settings_scope_argv`, `stream_argv`, `effort_argv`, `model_flag` and `agent_flag` cannot slip a second scope, a `--settings` or a `--` past the check. I did find two concrete defects in the new detection code, plus two items that need a human decision.

## Findings

- NEEDS-HUMAN [impl] — **`env CLAUDE_CODE_RESTRICTED=1 claude -p` is spawned as "confined".** The patch's own docs say this variable "drops the seed just as `--restricted` does" (`docs/05-check.md:942-943`). `--restricted` is refused, but only as a flag (`template/src/pdca_harness/leaves.py:3838`). `_launch` reads `NAME=value` words after `env` / `sudo` and throws them away (`leaves.py:4226`), so the same setting written on the leaf's own command line is never checked. I ran it through both real spawn sites (`_run_review_sandboxed`, `_run_advisory_sandboxed`), with family `claude` and with no family. Each time: `spawned=1`, seed written, argv `['env', 'CLAUDE_CODE_RESTRICTED=1', 'claude', '-p', '--setting-sources', 'project', …]`. By the patch's own reading of the CLI, that leaf then loads no settings file and runs with no sandbox, while the harness has filed it as confined. `env -S 'CLAUDE_CODE_RESTRICTED=1 claude -p'` and `sudo CLAUDE_CODE_RESTRICTED=1 claude -p` behave the same way. Fix: have `_launch` keep the assignments it skips and refuse when `CLAUDE_CODE_RESTRICTED` is set to a non-empty value. Add a refused row for it to `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`template/tests/test_driver_slice.py:2138`).

- NEEDS-HUMAN [impl] — **The new parser can crash the Check instead of refusing the leaf.** `_ShellLine.dollar` calls `quoted` for `${…}` (`leaves.py:4078`), and `quoted` calls `dollar` again (`leaves.py:4061`). That loop has no depth limit. Only `nested`, which handles `$(…)` and backticks, has one (`leaves.py:3957`). With no family and argv `["sh", "-c", "echo " + "${"*600 + "x" + "}"*600]`, `_claude_check_leaf` raises `RecursionError`. It is called outside any `try` at both sites (`leaves.py:4776`, `leaves.py:5203`), and `run_advisory_leaves` has no catch either (`leaves.py:5182`). I ran it through `_run_advisory_sandboxed` and the `RecursionError` came straight out. That breaks the promise that an advisory failure "never crash[es] the cycle" (`leaves.py:5162`). Nobody writes this input by accident, but any future bug in roughly 300 lines of new parsing code takes the same path. Fix: count depth in `dollar` too. Also wrap the `_claude_check_leaf` call so that any exception becomes a refusal (`_Confinement(True, refusal=…)`), which fails closed rather than crashing.

- NEEDS-HUMAN [human] — **The blocking live check has no evidence here.** The brief makes the by-hand run part of the success criterion: re-run #935's (h) against the real seed, with no `[leaves.sandbox]` key and a working bwrap first on PATH. `check-gates.json` has no C6 row, and nothing I was given shows that `MANUAL-VERIFICATION.md` ships or that the run happened. C4 and T3 prove only the offline behaviour, with the process start mocked (`test_driver_slice.py:629`). I cannot run Claude Code under bwrap from this sandbox, so this part of the verdict is provisional until a human confirms the live run.

- NEEDS-HUMAN [human] — **Is a hand-written shell parser worth keeping?** `_ShellLine` / `_runs_claude` (`leaves.py:3935-4130`) only matter for a leaf with no claude family. A `claude`-family leaf with any shell `-c` is refused whatever the line says (`leaves.py:4234`). The parser grew round by round under review pressure, and it still misses ordinary forms. Each of these returns `False` from `_runs_claude`, so a no-family leaf running it gets no seed and no flag:
  - `bash -c 'function f { claude -p; }; f'`
  - `sh -c "trap 'claude -p' EXIT"`
  - `sh -c 'echo x | xargs claude -p'`

  Every round can add another grammar case. The alternative is a blunter rule: refuse a no-family shell `-c` whose line contains the word `claude` anywhere. That accepts false refusals like `echo claude`, which round 2 objected to. Which way to go is a scope and maintenance call, not a bug for the builder to patch. Low priority: docs 05 already tells operators to set `family = "claude"`.

## Attempts that did not refute

- **Red→green evidence holds.** `gate-logs/C4-verify.log`: the red leg ends `FAILED (failures=130)`. 110 of those are the new test: all 35 refused rows and all 20 confined rows, times 2 sites. The other 20 are the rewritten seed tests. The green leg passes 116 tests, and I got the same 116 OK locally. The test drives the real `_run_review_sandboxed` / `_run_advisory_sandboxed` and replaces only `progress.run_with_heartbeat` (`test_driver_slice.py:599-637`), so it exercises the production path. C5's "nothing to assert" passes vacuously because the test lives in an existing file. It does not mean a copy of production is being tested.
- **Placement of the flag and the guards around it held**, for both sites, against:
  - an argv ending on `--model`
  - `--append-system-prompt --`
  - a `--` from `effort_argv`
  - `--setting-sources` twice, in either spelling
  - `--settings` / `--managed-settings` / `--restricted` in argv, `env -S` and stream flags
  - `env -S` `\_` escapes
  - `env -iC/x`, `env --ch=`, `sudo -i`, `npx -w`, `pnpm --dir`, `yarn --cwd`, `bun --cwd`
  - codex (unchanged), stub leaves (never seeded) and `other` (known, overridable)
- **Fuzzing found nothing else.** 200,000 random `sh -c` / `env -S` / `npx -c` strings raised no exception except the deep `${` case above.
- **Documented gaps, not counted against the patch.** A `claude` leaf behind a launcher the harness doesn't know is reported confined even when the launcher moves the CLI's working directory or swallows the flag: `systemd-run --working-directory=/x claude`, `ssh host claude`, `ionice claude`, or a script of your own. Docs 05 names this as the trust boundary (`docs/05-check.md:930-938`).
- **One false refusal.** `bash -c 'exec claude "$@"' bash` is refused even though it would pass the flag through. It fails closed, and docs 05 gives the `env PATH=…` alternative.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #936 (iteration 3)

Lens: correctness bugs the patch introduces, plus reuse / simplification / efficiency.
Grounded on the patched tree at `$PDCA_TARGET` (`template/src/pdca_harness/leaves.py`, 6259 lines).

**Verdict: no correctness defect that needs routing back.** I found no NEEDS-HUMAN items. The three
notes below are minor and none of them weakens the invariant.

What I checked, beyond reading the diff:

- I ran `_claude_check_leaf` / `_settings_scope_argv` directly on 38 argv shapes. They covered both brief rows
  (no family + `claude -p` gives the seed and one `--setting-sources project`; no family + `my-reviewer --flag`
  is not claude), `codex exec -C ~/src/claude`, `env -S` with `\_`, `npx -y` / `pnpm dlx` / `bunx` / `yarn dlx` /
  `node …/cli.js`, `npm exec` with and without `--`, `bash -lc`, `sh -c` with quoted `;`, `env -C`, a trailing
  `--model`, a trailing `--`, `--settings` in both spellings, a doubled `--setting-sources`, and `gemini` + `claude -p`.
  Every result matched the brief and docs 05.
- The argv order `_claude_check_leaf` assumes (leaf argv, then role, then mapped model/effort, then grounding, then the
  harness flag, then stream flags) matches `_invoke` (`leaves.py:631-643`). The memory-cap prefix is
  `systemd-run --user --scope`, which keeps the cwd, so the seed is still found.
- `_claude_check_leaf` is called outside any `try` at both sites (`leaves.py:4776`, `leaves.py:5203`). So a crash in
  the new parser would end the Check. I fuzzed `_launch` with 200,000 random argvs built from shell
  metacharacters, launcher names, `env -S` escapes, heredocs and `eval`. Nothing raised.
- Both spawn sites now route `_LeafNotSpawned` through `_refuse_unspawned` (`leaves.py:4723`). That writes a
  settled record and then the `_FAIL_STARTUP` placeholder, with the same signatures `_review_unavailable` /
  `_advisory_unavailable` already take (`leaves.py:4885`, `leaves.py:5254`). No other caller of
  `_seed_sandbox_settings` / `_sandbox_argv` exists, so no spawn path skips the new reading.

Findings (all advisory, none routed):

- `template/src/pdca_harness/leaves.py:3694` — `_operator_read_denies` is described as best-effort ("an unreadable
  one costs these extras, never the harness's own policy"). But only the read and parse at `:3677-3681` are inside
  the `try`. The `allowRead` loop runs `_allow_spellings` → `_spellings_along` / `_spellings`, which catch only
  `OSError` / `RuntimeError`. An operator `allowRead` holding a NUL (`"~/a\u0000b"` in JSON) raises
  `ValueError: lstat: embedded null character` (reproduced). That error reaches the seed's broad `except`, so
  **every** claude Check leaf is refused with an obscure message. It fails closed, so the boundary holds, and the
  input is contrived. A cheap fix is to skip any entry containing `\x00`, or to catch `ValueError` around the per-entry
  work and add it to `dropped`. Low priority.
- `template/src/pdca_harness/leaves.py:3719` — `_carry_operator_denies` calls `_credential_homes()` and, through
  `_operator_read_denies`, `_claude_config_dirs()` again, though `_deny_credentials` just computed both
  (`leaves.py:3544`, `:3549`). The cost is trivial (once per spawn). Passing `homes` through would remove the repeat
  and guarantee both halves of the seed see the same home list. Optional.
- `template/src/pdca_harness/leaves.py:3599-4349` — about 750 lines of command-line reading land in a file that was
  already over 5,000 lines: the `env -S` splitter (`:3850`), the POSIX shell reader `_ShellLine` (`:3935`), the
  launcher table and `_launch` (`:4171`), and the settings-flag checks (`:4242`, `:4261`). This code is pure, with no
  I/O apart from `os.environ` in `_env_split`. It would be easier to test and review in its own module (for example
  `pdca_harness/launch.py`), with `leaves.py` keeping only `_claude_check_leaf` and the seed. This is a
  maintainability suggestion, not a defect. It is reasonable to leave it for a follow-up.

Test quality: the new table test (`test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned`) drives both
real Check sites and replaces only `progress.run_with_heartbeat`. So the real `_invoke` builds the argv the
assertions read, and the `refused` / `confined` / `unchanged` rows exercise production code, not a copy. The
seed-write failure test patches only the seed's own `write_text` and asserts the seed path and `OSError` in the
settled log at both sites, with and without an exemption. The `generic` text check sits in `_assert_not_spawned`,
so every refused row applies it. I saw no test that passes without exercising the fix.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Refuse the launch when Claude's effective environment suppresses project settings — both Check sites wrote a seed and requested a spawn with restricted mode inherited, even though that mode discards the policy (`template/src/pdca_harness/leaves.py:4300`, `template/src/pdca_harness/leaves.py:644`, `docs/05-check.md:941`).
- [ ] T5 Judgment — Preserve non-Claude shell launchers — a valid POSIX `case` label named `claude` made both Check sites refuse a command that only printed text (`template/src/pdca_harness/leaves.py:4035`, `template/src/pdca_harness/leaves.py:4129`, `template/tests/test_driver_slice.py:2138`).
- [ ] Validation — fitness-to-purpose — Confirm that the real Claude CLI loads the production seed and enforces it with no sandbox grant on the build host — the exact nested-user-namespace preflight exited 1 here, so the evidence stops at the seed and requested argv (`brief.md:9`, `brief.md:10`, `docs/05-check.md:974`).
- [ ] **`env CLAUDE_CODE_RESTRICTED=1 claude -p` is spawned as "confined".** The patch's own docs say this variable "drops the seed just as `--restricted` does" (`docs/05-check.md:942-943`). `--restricted` is refused, but only as a flag (`template/src/pdca_harness/leaves.py:3838`). `_launch` reads `NAME=value` words after `env` / `sudo` and throws them away (`leaves.py:4226`), so the same setting written on the leaf's own command line is never checked. I ran it through both real spawn sites (`_run_review_sandboxed`, `_run_advisory_sandboxed`), with family `claude` and with no family. Each time: `spawned=1`, seed written, argv `['env', 'CLAUDE_CODE_RESTRICTED=1', 'claude', '-p', '--setting-sources', 'project', …]`. By the patch's own reading of the CLI, that leaf then loads no settings file and runs with no sandbox, while the harness has filed it as confined. `env -S 'CLAUDE_CODE_RESTRICTED=1 claude -p'` and `sudo CLAUDE_CODE_RESTRICTED=1 claude -p` behave the same way. Fix: have `_launch` keep the assignments it skips and refuse when `CLAUDE_CODE_RESTRICTED` is set to a non-empty value. Add a refused row for it to `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned` (`template/tests/test_driver_slice.py:2138`).
- [ ] **The new parser can crash the Check instead of refusing the leaf.** `_ShellLine.dollar` calls `quoted` for `${…}` (`leaves.py:4078`), and `quoted` calls `dollar` again (`leaves.py:4061`). That loop has no depth limit. Only `nested`, which handles `$(…)` and backticks, has one (`leaves.py:3957`). With no family and argv `["sh", "-c", "echo " + "${"*600 + "x" + "}"*600]`, `_claude_check_leaf` raises `RecursionError`. It is called outside any `try` at both sites (`leaves.py:4776`, `leaves.py:5203`), and `run_advisory_leaves` has no catch either (`leaves.py:5182`). I ran it through `_run_advisory_sandboxed` and the `RecursionError` came straight out. That breaks the promise that an advisory failure "never crash[es] the cycle" (`leaves.py:5162`). Nobody writes this input by accident, but any future bug in roughly 300 lines of new parsing code takes the same path. Fix: count depth in `dollar` too. Also wrap the `_claude_check_leaf` call so that any exception becomes a refusal (`_Confinement(True, refusal=…)`), which fails closed rather than crashing.
- [ ] **The blocking live check has no evidence here.** The brief makes the by-hand run part of the success criterion: re-run #935's (h) against the real seed, with no `[leaves.sandbox]` key and a working bwrap first on PATH. `check-gates.json` has no C6 row, and nothing I was given shows that `MANUAL-VERIFICATION.md` ships or that the run happened. C4 and T3 prove only the offline behaviour, with the process start mocked (`test_driver_slice.py:629`). I cannot run Claude Code under bwrap from this sandbox, so this part of the verdict is provisional until a human confirms the live run.
- [ ] **Is a hand-written shell parser worth keeping?** `_ShellLine` / `_runs_claude` (`leaves.py:3935-4130`) only matter for a leaf with no claude family. A `claude`-family leaf with any shell `-c` is refused whatever the line says (`leaves.py:4234`). The parser grew round by round under review pressure, and it still misses ordinary forms. Each of these returns `False` from `_runs_claude`, so a no-family leaf running it gets no seed and no flag:
- [ ] **The prerequisite is not on the base, and the brief still targets `main`.** Brief line 4 says "eduralph/pdca-harness @ main". Line 11 says "Depends on #935 (its deny builder is what this child always seeds)". Criterion (a) requires "#935's deny blocks" in the seed. `dependency-state.json` shows `935` as `"state": "PLANNED"`, so it is not merged. Grepping `template/src/pdca_harness` on the target for `935|denyRead|def _.*deny` finds nothing. Line 14 also says "Import only existing API". If Do starts from `main`, it either has to rebuild #935's deny builder (a hidden second change) or cannot meet (a). The brief should either declare `Stacks on: 935` with 935's branch as the base, or hold this bundle until 935 lands.
- [ ] **This is several fixes, not one.** The in-scope list on line 6 has at least four separable changes, each with its own tests and review surface:
- [ ] **One criterion has two acceptable outcomes, so it can't fail.** Line 3 says: "A reviewer / advisory with no `family` set keeps running, **or gets a clear release note**." Either branch passes, and "clear" can't be checked by a gate. The brief should pick one behaviour and test it, for example: with no family set, the leaf is treated as claude when argv detection matches; otherwise it is `generic` and runs, and a named test proves which. "The refusal message does not steer to `generic` as a bypass" is also a prose judgement. It should be pinned as an assertion on the message text.
- [ ] **The criterion labels skip (b), (c), (d) and (f).** Line 3 lists only (a), (e) and (g), and line 9 refers to "#935's (h)". Either criteria were lost when the brief was condensed, or the letters were copied from #935 or an earlier round. A reviewer can't tell whether (b)–(f) are intentionally dropped. The planner should re-letter the criteria or say what was removed.
- [ ] **The brief relies on evidence outside the bundle and the target.** Line 16 points Do at `/home/eddie/pdca/pdca-pdca-0.59/results/issue_916/iteration-v6/patch.diff`, a different checkout under `release/0.59`. It calls this a "working shape" with "four open defects". There was no `notes.json` or `sources/` in this run's inputs; only `brief.md` and `dependency-state.json` were present. So I could not check the claimed prior-attempt history, the four defects, or any maintainer constraint against the thread. If the round-6 patch matters, its relevant parts or a summary belong in `sources/`. Otherwise Do and Check can't see it, and the human should confirm that the "round 6" defects listed match the thread.
- [ ] **The by-hand check that blocks acceptance can't run on hosts like this one.** Line 10 makes a live run of #935's (h) "BLOCKING, part of the success criterion". This advisory itself could not start its sandbox here (nested userns denied). Line 6 (iii) predicts that every Check advisory on this instance gets a placeholder unless a bwrap with an AppArmor `userns` grant comes first on PATH. The brief defers the host fix to #917, which is also out of scope. As written, accepting this bundle is gated on a host property that no bundle in this wave provides. The human should decide which host will run it, or whether to downgrade it to a non-blocking §6 item.
- [x] size backstop — this slice is behaving oversized: patch is 140 KB (threshold 125 KB). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm merged and closed or rejected prior art for all seven changed paths before treating this approach as current. The brief lists #290, #288, and #230, while the by-path search exposed one synthetic base commit and the bundle supplied no closed-PR records (`brief.md:12`, `docs/05-check.md:949`).
- [ ] **The blocking live check has no evidence here.** The brief makes the by-hand check BLOCKING and part of the success criterion. That check re-runs #935 (h) against the real seeded file with no `[leaves.sandbox]` key and `/usr/local/lib/crpdca/bwrap` first on PATH. `check-gates.json` has no C6 row, and its `overall: "pass"` covers only the offline legs. Every offline test mocks `_invoke`, so none of them shows that the sandbox starts with the unconditional `failIfUnavailable`. The bwrap copy is present on this host (`/usr/local/lib/crpdca/bwrap`). Someone must run the check before accept. One related observation: this advisory's own seed, written by the instance's pre-fix harness, holds only `allowLocalBinding`, with no `enabled` key. That is the defect as it stands. After the fix, this instance's claude advisories will refuse to start unless the flow's PATH has that bwrap first.
- [ ] **For leaves with no family, detection is an allow-list of launchers, and it misses real ones without a word.** With no family set, all of these return `(False, "")` and run with no seed, no flag and no warning: `ionice -c3 claude -p`, `flock /tmp/l claude -p`, `systemd-run --user --scope claude -p`, `mise exec -- claude -p`, `direnv exec . claude -p`, and `node --title x …/@anthropic-ai/claude-code/cli.js -p` (`leaves.py:3830`, `_LAUNCHERS`). This meets the brief's required set, and docs 05 says "and similar" and states the trust boundary (`docs/05-check.md:878-895`). Still, a launcher missing from the list silently means "unconfined". A human should decide whether that is acceptable, or whether a generic-profile Check leaf with a `claude` or `@anthropic-ai/claude-code` word anywhere in its argv should at least get a stderr warning (a warning, not a refusal, so `codex exec -C ~/src/claude` still runs).
- [ ] **The blocking live check has no evidence, yet the overall result is pass.** `brief.md:10` calls the by-hand re-run of #935's check (h) BLOCKING and "part of the success criterion, not optional". That check runs against the real seed, with no `[leaves.sandbox]` key and the `/usr/local/lib/crpdca/bwrap` link first on PATH.
- [ ] **Claude is detected only through a fixed list of launchers. With no family set, any other wrapper still runs claude without the seed.**
- [ ] When no family is set, the command check only knows the launchers in `_LAUNCHERS` (`template/src/pdca_harness/leaves.py:3777`). Some common wrappers are not on that list, so a leaf behind one of them runs Claude Code without the seed or the flag, as it did before #936. Probes that returned `claude=False`: `ionice -c3 claude -p`, `taskset -c 0 claude -p`, `uv run claude -p`, `script -qc 'claude -p' /dev/null`, and `node -e "require('@anthropic-ai/claude-code/cli.js')"`. The last one gets through because `-e` / `--eval` / `-p` are missing from `_NODE_VALUES` (`:3771`). This matches the brief's rule ("otherwise it runs exactly as today") and the trust boundary in docs 05, so it is not a bug. A human should still decide whether to add `ionice`, `taskset`, `chrt` and `uv run`, and node's `-e`. Either way, docs 05 should say plainly that an unlisted wrapper without `family = "claude"` is not detected. With `family = "claude"` these cases are fine: the flag is appended and reaches the CLI, except for `script -c`, which fails loudly instead.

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
- Iteration delta (if iterating): Size backstop overridden by the human: keep this as one slice, do not split. Live check (MANUAL-VERIFICATION.md) is deferred until the implementation findings below are fixed; it is still required before accept. Fix these implementation defects found by Check (round 3): 1. `env CLAUDE_CODE_RESTRICTED=1 claude -p` (also via `env -S` and `sudo`) is spawned as "confined" although that variable drops the seed. `_launch` must keep the NAME=value assignments it skips and refuse when CLAUDE_CODE_RESTRICTED is non-empty; also refuse when it is inherited from the harness's own environment. Add refused rows to test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned. 2. Unbounded recursion in `_ShellLine.dollar` <-> `quoted` on nested `${…}` raises RecursionError and crashes the Check. Add a depth limit to `dollar`, and wrap the `_claude_check_leaf` call at both sites so any exception becomes a refusal (fail closed), not a crash. 3. A POSIX `case` label named `claude` (e.g. `case x in claude) …`) is refused although it only prints text; the parser treats a parenthesized pattern as a nested command. Fix and add an "unchanged" test row. 4. (minor) An operator allowRead entry with a NUL raises ValueError and refuses every claude leaf; skip such entries into `dropped`. Keep fixes minimal — do not grow the shell parser beyond what these require.
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
