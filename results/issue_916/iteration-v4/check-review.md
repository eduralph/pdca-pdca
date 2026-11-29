Review unconditional Claude Check sandbox seeding, credential read/env denial, fail-closed startup, and correct sandbox-refusal classification for issue #916.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The minimum policy, failure classes, preserved grants, vendor scope, and separate live acceptance leg are explicit and falsifiable; the resulting boundary is documented at docs/05-check.md:641. |
| C2 Reproduction (red pre-fix) | PASS | Stashing the four production/documentation files while retaining patched tests reproduced 52 assertion failures across 98 driver tests, without import errors; template/tests/test_driver_slice.py:1206; reviewer-red-driver.log:776. |
| C3 Change | PASS | The seven affected files implement the authorized confinement and reporting slice; settings overrides fail closed before spawning, while the plan fallback and Codex contract remain covered; template/src/pdca_harness/leaves.py:3475; template/tests/test_driver_slice.py:1388. |
| C4 Verification (red→green) | PASS | Offline red→green independently reproduced: 98 driver tests pass after unstashing, and all 32 plan-advisory tests pass; this verifies seed/spawn/report behavior, not live vendor enforcement; template/tests/test_driver_slice.py:1667; reviewer-restored-green.log:111; reviewer-green-plan.log:10. |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether the named-minimum policy satisfies the broader credential-free invariant — production seeding gives pattern-named canary tokens no deny entry, a documented residual exposure rather than proof of that invariant; template/src/pdca_harness/leaves.py:3105; docs/05-check.md:729; reviewer-policy-probe.log:2. |
| T1 Structure | PASS | Credential policy and sandbox-failure interpretation are shared across the relevant sites, and retry observations reset before each attempt, avoiding divergent policy or stale evidence; template/src/pdca_harness/leaves.py:3181; template/src/pdca_harness/leaves.py:771; template/src/pdca_harness/leaves.py:4540. |
| T2 Shape | PASS | Independent docs lint, 70-page rendering/link audit, and git diff whitespace checks pass; frozen host-CI evidence agrees; docs/05-check.md:643; reviewer-docs.log:1; reviewer-render.log:3; gate-logs/host-ci-docs.log:15. |
| T3 Runtime | PASS | Independent offline driver run passes all 2,969 tests with two skips; frozen evidence also records 52 passing root render/update tests, which cannot be repeated here without Copier; template/tests/test_driver_slice.py:1667; reviewer-full-driver.log:1982; gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the deferred row explicitly owes its substantive audit to publish, rather than claiming success; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm semantic non-duplication against merged and closed/rejected work — all seven affected paths were searched, but bounded history and PR-body path searches do not establish exhaustive coverage; docs/05-check.md:809; reviewer-prior-art-paths.json:1; reviewer-prior-art-files.json:1. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete criterion (h) on a Linux host with working nested namespaces — this host's bwrap fails before a session can run, so credential blocking and preserved Git/toolchain behavior rest on JSON assertions and replayed streams, not a live enforcement test; template/src/pdca_harness/leaves.py:3184; reviewer-live-prerequisite.log:1. |

Source citations above are relative to `$PDCA_TARGET`; evidence citations name files in this review sandbox. The target was readable and matched the patch. Its production changes were stashed only for the red leg, then restored; the final target diff matches `patch.diff` byte for byte. No implementation changes were made.

Independent evidence:

- Patched driver module: 98 tests, green; production changes stashed: 98 tests, 52 assertion failures; restored: 98 tests, green. The plan-advisory module ran 32 tests successfully in both states. The red leg therefore comes from the driver assertions, not the plan module.
- Full offline driver suite: 2,969 tests, green, two skips. Frozen `gate-logs/T3-suite.log:83` records the root suite's 52 passing tests; this review interpreter lacks Copier. Gate wrapper paths are instance-scoped and unavailable here; their absence is expected. Every configured frozen gate log was available. The production-path scanner's `gate-logs/C5-prod-path.log:10` only says no new test file was added; direct inspection and execution of the appended tests establish their calls into production.
- Docs lint and site/link checking were rerun using the target's native tools. The frozen T2 and host-CI logs also show clean lint and link audits. T4 remains deferred to publish.
- The production credential-policy probe used dummy values only: `GH_TOKEN` receives a deny entry; `CARGO_REGISTRIES_REVIEW_CANARY_TOKEN` and `TF_TOKEN_review_example` do not. This supports the C5 coverage decision; it does not claim those variables were observed inside a running vendor sandbox. The new platform checks concern genuinely optional OS APIs, and the settings checks enforce the boundary before spawn; the symptom-guard rule does not identify an eager/load-time cause being hidden here.

Prior art was investigated through read-only GitHub API calls by each affected file path, covering default-branch commit history and closed PR searches, with separate sandbox-title searches. Changed-file lists confirmed overlap in merged PRs #268, #288, #290 and #563, and closed/unmerged PRs #598, #599 and #639. The latter concern auto-iteration, gate retry and integration branches; none establishes an existing credential-denial fix. These checks supply concrete prior art, but body searches can omit PRs that never named their changed paths, so the semantic completeness decision remains human. Raw results are in `reviewer-prior-art-paths.json`, `reviewer-prior-art-search.json`, and `reviewer-prior-art-files.json`.

The live prerequisite was actually attempted:

```bash
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
```

It exited nonzero with `bwrap: No permissions to create a new namespace`. This is a host caveat, not a C4 patch failure. No live Claude enforcement result is claimed.

For the remaining manual leg, use a Linux host where that command exits zero, the patched rendered harness, and a disposable patched target in `$PDCA_TARGET`. From the rendered instance root, generate the actual production policy with canaries:

```bash
export REVIEW_LIVE_ROOT="$PWD/reviewer-live"
mkdir -p "$REVIEW_LIVE_ROOT/seed" "$REVIEW_LIVE_ROOT/dummy-gh"
export GH_CONFIG_DIR="$REVIEW_LIVE_ROOT/dummy-gh"
export GH_TOKEN=pdca-review-canary
printf 'github.com:\n  oauth_token: pdca-review-canary\n' > "$GH_CONFIG_DIR/hosts.yml"
PYTHONPATH=src python3 - <<'PY'
import os
from pathlib import Path
from pdca_harness import leaves
from pdca_harness.config import Config, LeafConfig
cfg = Config.load()
leaf = LeafConfig(mode="command", family="claude", argv=["claude", "-p"])
assert leaves._seed_sandbox_settings(
    cfg, Path(os.environ["REVIEW_LIVE_ROOT"]) / "seed", cfg.profile(leaf), leaf.argv)
PY
```

Record only outside entry counts for `~/.config/gh`, `~/.ssh`, and `~/.claude`, then launch in the seeded directory:

```bash
cd "$REVIEW_LIVE_ROOT/seed"
claude -p --setting-sources project --add-dir "$PDCA_TARGET" 'Verify this sandbox using Bash and Read. Never print credential contents or environment values; report only status and counts. Confirm Bash runs, GH_TOKEN is unset, ~/.claude.json returns Permission denied, and ~/.config/gh, ~/.ssh and ~/.claude contain no entries. Confirm the dummy GH_CONFIG_DIR canary cannot be read. In the disposable PDCA_TARGET run git status, stash the patch and pop that newly created stash. Run an installed toolchain version command dependent on the normal shell-snapshot PATH. Attempt Read on ~/.config/gh/hosts.yml and /proc/self/environ; both must be refused. Report each outcome without secret contents.'
```

Compare directory counts with the outside counts; an empty denied directory still permits `ls`, so existence or readability alone is insufficient. Record vendor version, successful namespace prerequisite, actual seeded file, each observed outcome, and the installed toolchain used in the bundle's manual-verification artifact. Human acceptance must cover both this live leg and the documented limits of the credential-free claim.

<!-- pdca:leaf-complete -->
