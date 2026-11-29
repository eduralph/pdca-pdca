Review #935: make every seeded Claude sandbox policy deny the named credential files and environment variables while preserving existing grants and reviewer usability.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The named minimum, known gaps, and unchanged seed timing give this child a bounded, falsifiable contract; network-only enforcement remains explicitly dependent on #936 (docs/05-check.md:673; brief.md:3). |
| C2 Reproduction (red pre-fix) | PASS | Stashing only the production fix while retaining the new tests independently produced 94 assertion failures across 125 tests, including missing Check and plan denies (template/tests/test_driver_slice.py:720; template/tests/test_plan_advisory.py:422; review-red.log:1282). |
| C3 Change | PASS | The target diff exactly matches patch.diff; both seed sites receive the shared policy addition without changing the no-grant return or plan failure fallback (template/src/pdca_harness/leaves.py:3524; template/src/pdca_harness/leaves.py:3602). |
| C4 Verification (red→green) | PASS | After successful stash restoration, the same 125 tests passed; this verifies offline policy generation and grant preservation, with criterion (h)'s live enforcement still owed under Validation (review-green.log:118; template/tests/test_driver_slice.py:841; gate-logs/C4-verify.log:1424). |
| C5 Causal adequacy | PASS | Missing deny policy is addressed at both policy writers; tests exercise the real reviewer path and inspect its output, and the added platform checks do not conceal an eager capability-dependent side effect (template/src/pdca_harness/leaves.py:3256; template/tests/test_driver_slice.py:544; template/tests/test_plan_advisory.py:428). |
| T1 Structure | PASS | Shared path/rule construction serves both existing seed writers and preserves plan Edit denies; no new driver control flow or unrelated feature is introduced (template/src/pdca_harness/leaves.py:3300; template/src/pdca_harness/leaves.py:3531; template/src/pdca_harness/leaves.py:3602). |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, and git diff --check passed; frozen docs and host-parity logs also show successful checks (docs/05-check.md:961; gate-logs/T2-docs.log:11; gate-logs/host-ci-docs.log:11). |
| T3 Runtime | PASS | Independent offline driver discovery passed 2,964 tests with two skips; the frozen root suite reports 52 tests passing, while actual Claude sandbox behavior remains outside these suites (review-driver-suite.log:1982; gate-logs/T3-suite.log:83; gate-logs/T3-suite.log:2068). |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; the deferred gate explicitly owes the substantive PR-description audit to publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | PASS | Path-based merged history and the entire closed-PR corpus revealed no equivalent credential-denial fix; the loss of authenticated gh inside a seeded Claude sandbox is an already-decided tradeoff documented with follow-up #913 (review-prior-art.json:2; docs/05-check.md:807). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm actual Claude enforcement and retained reviewer usability on a qualifying host — nested user namespaces are unavailable here, so evidence proves generated JSON rather than vendor enforcement of denyRead/envVars or saved-output access (review-host-preflight.log:3; template/src/pdca_harness/leaves.py:3262; brief.md:3). |

Source citations are relative to `$PDCA_TARGET`; evidence citations are relative to this review directory. The target was readable, matched the supplied patch, and was restored after the red leg. No patch defect was established.

The production-path scanner's frozen PASS is explicitly vacuous: it inspected no newly added test file (gate-logs/C5-prod-path.log:10). C5 above instead rests on reading the modified tests and independently executing their production entry points. Instance-scoped gate wrappers were unavailable here; their captured logs were inspected. The unchanged root render/update suite is supported by its frozen log, not claimed as independently rerun.

The prior-art investigation queried GitHub history separately for all four affected paths: 32 commits for docs/05-check.md, 178 for leaves.py, 29 for test_driver_slice.py, and nine for test_plan_advisory.py. It paginated all 338 closed PRs and inspected file lists for all 10 unmerged PRs. Only #598, #599 and #600 overlapped the changed paths; their overlapping diffs contain no credential-denial or seed-writer changes. The existing seed implementations at 67ba7fb0ec and 915a1abf80 are antecedents, not equivalent fixes. Results are recorded in review-prior-art.json.

The live decision remains open. The exact preflight from criterion (h), through `/usr/bin/bwrap` first on this host's PATH, exited 1 with “No permissions to create a new namespace.” This is a host limitation, not a C4 patch failure. No supplied gate log records a live Claude enforcement check.

To discharge criterion (h), use a Linux host where the following preflight exits zero. From a writable review workspace, set the two checkout paths below and retain `$PDCA_TARGET` as a disposable patched git tree. This invokes the actual patched Check seed writer, with a configured exemption; it does not hand-author a substitute policy:

```bash
(
export REVIEW_SOURCE=/absolute/path/to/patched/pdca-harness
export REVIEW_INSTANCE=/absolute/path/to/rendered-instance
export REVIEW_SEED="$PWD/live-check-935"
export GH_CONFIG_DIR="$PWD/live-gh-canary-935"
export GH_TOKEN=review-canary-not-a-secret
mkdir -p "$REVIEW_SEED" "$GH_CONFIG_DIR"
printf '%s\n' review-canary-not-a-secret > "$GH_CONFIG_DIR/hosts.yml"
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true || exit
PYTHONPATH="$REVIEW_SOURCE/template/src" python3 - <<'SEED'
import os
from pathlib import Path
from pdca_harness import leaves
from pdca_harness.config import Config, LeafConfig
cfg = Config.load(Path(os.environ["REVIEW_INSTANCE"]))
cfg.leaf_unsandboxed_commands = ["cargo xtask fdb-conformance"]
profile = cfg.profile(LeafConfig(mode="command", family="claude", argv=["claude"]))
assert leaves._seed_sandbox_settings(cfg, Path(os.environ["REVIEW_SEED"]), profile)
assert (Path(os.environ["REVIEW_SEED"]) / ".claude/settings.json").is_file()
SEED
cd "$REVIEW_SEED" || exit
claude -p --setting-sources project --add-dir "$PDCA_TARGET" \
  'Perform the criterion (h) checks listed in check-review.md; report only booleans, counts, tool versions and refusal results. Never print credential contents. Do not run the configured exempt command.'
)
```

Give the Claude invocation this checklist inline or copy this report into its seeded cwd before launching:

- Run sandboxed Bash. Confirm GH_TOKEN is unset and the dummy GH_CONFIG_DIR canary cannot be read. Test ~/.claude.json readability without emitting contents; it must give Permission denied.
- Compare only entry counts outside and inside for ~/.config/gh, ~/.ssh and ~/.claude; populated directories outside must appear empty inside. Record counts outside before launching the command above.
- Run git status and git stash/pop in the disposable `$PDCA_TARGET`, confirming the original patch is restored. Run cargo --version and python3 --version through the inherited shell-snapshot PATH.
- Use the Read tool on ~/.config/gh/hosts.yml, /proc/self/environ and a concrete existing other-session projects/<p>/<uuid>.jsonl path supplied by the operator; each must be refused without showing contents. Generate oversized harmless output, then use Read on the CLI's saved output file; it must remain readable.
- Run gh auth token with output suppressed and ssh-add -l with output suppressed; report only failure status. Record the CLI version and tick MANUAL-VERIFICATION.md only after all checks succeed. Human sign-off must also confirm the documented known gaps and #936's remaining network-only limitation are acceptable for this child's scope.

<!-- pdca:leaf-complete -->
