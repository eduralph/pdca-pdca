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
