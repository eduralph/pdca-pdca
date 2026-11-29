Review the credential-read and environment denies added to every existing Check and plan sandbox seed, including the three carry-forward fixes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The named minimum, seed timing, known gaps and live acceptance leg are explicit and independently testable; enforcement for network-only seeds remains assigned to #936 (brief.md:3; docs/05-check.md:677). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed and patched tests retained, the driver suite has 101 assertion/subtest failures and the plan suite has one missing-deny failure, reproducing the missing policy rather than a toolchain error (review-red-driver.log:1341; review-red-plan.log:16). |
| C3 Change | PASS | Both seed entry points receive the deny, and the carry-forward symlink, pattern-character and unlistable-projects cases now have passing regression coverage (template/src/pdca_harness/leaves.py:3594; template/src/pdca_harness/leaves.py:3665; template/tests/test_driver_slice.py:805; template/tests/test_driver_slice.py:854; template/tests/test_driver_slice.py:891). |
| C4 Verification (red→green) | PASS | Independent stash/pop reproduced red then green: 94 driver and 34 plan tests pass after restoration; this verifies policy construction, with live vendor enforcement still owed under Validation (review-green-driver.log:111; review-green-plan.log:10; gate-logs/C4-verify.log:136). |
| C5 Causal adequacy | PASS | Missing denies in generated policy are addressed at both producers; tests exercise the production invocation path and preserve grants and plan Edit restrictions; no capability probe guards a load-time side effect (template/tests/test_driver_slice.py:557; template/tests/test_plan_advisory.py:425; template/src/pdca_harness/leaves.py:3358). |
| T1 Structure | PASS | A shared policy builder keeps the two producers consistent, with separate handling for Claude saved output access and resolved symlink targets; no driver or acceptance control flow changes (template/src/pdca_harness/leaves.py:3299; template/src/pdca_harness/leaves.py:3341). |
| T2 Shape | PASS | Independent diff whitespace, docs lint, 70-page render/link audit, six checker tests, 629 relative links and 14-ADR index checks pass; frozen docs and host-parity logs agree (review-render.log:3; review-doc-checkers.log:3; gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Independent full offline driver run passes 2,967 tests with two skips; frozen evidence also shows 52 root render/update tests executing successfully (review-suite.log:1982; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the gate explicitly defers the substantive contribution audit to its mandatory publish rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged history and closed/rejected work by all four affected file paths — this copy has one synthetic commit and no remote, while the attempted GitHub query has no authentication, so the brief's prior-art claim cannot be independently settled here (review-prior-art.log:1; review-prior-art.log:3; docs/05-check.md:793). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete live leg (h) and decide whether the scoped posture is fit for the workflow host — nested user namespaces fail here, so the actual Claude CLI did not exercise filesystem denies, env scrubbing or saved-output access; current evidence is offline policy assertions, not vendor enforcement (review-live-preflight.log:1; template/src/pdca_harness/leaves.py:3305; docs/05-check.md:682). |

Repository citations above are relative to `$PDCA_TARGET`; evidence logs are relative to this review directory. The target is current and its restored tracked diff is byte-for-byte identical to `patch.diff`. Only the production source and documentation were stashed; the patched regression tests remained present for the red leg. All six named frozen logs were read. The production-path scanner was rerun; its new-test-file check is vacuous for this patch, so the production calls were also inspected directly. No new implementation defect was found. The prior-art and live-enforcement decisions remain advisory findings for human sign-off.

The three carry-forward concerns are discharged by the passing tests at `template/tests/test_driver_slice.py:805`, `:854` and `:891`: linked login/project/session/key targets receive their own denies, unsafe characters in all path spellings are replaced, and both file-shaped and permission-denied `projects` get plain and recursive Read denies. This run is non-root and exercised the permission-denied-directory branch too. The `pwd` import fallback and `getuid` check are platform dispatch, not probes masking an eager side effect.

For the outstanding live check, use a **disposable patched target** on the qualifying Linux host, with the operator's usual home and Claude authentication. Keep the seed directory under the run's writable root. Put the approved bwrap first on PATH (the brief names `/usr/local/lib/crpdca`), then run:

```sh
export PATH="/usr/local/lib/crpdca:$PATH"
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
claude --version
export REVIEW_LIVE_ROOT="$PWD/live-935"
export GH_CONFIG_DIR="$REVIEW_LIVE_ROOT/gh-canary"
export GH_TOKEN="pdca935-public-canary"
mkdir -p "$GH_CONFIG_DIR"
printf '%s\n' 'pdca935-public-canary' > "$GH_CONFIG_DIR/hosts.yml"
PYTHONPATH="$PDCA_TARGET/template/src" python3 - <<'SEED'
import os
from pathlib import Path
from types import SimpleNamespace
from pdca_harness import families, leaves
root = Path(os.environ['REVIEW_LIVE_ROOT'])
cfg = SimpleNamespace(root=Path(os.environ['PDCA_TARGET']),
                      leaf_unsandboxed_commands=['pdca-live-exemption-canary'])
assert leaves._seed_sandbox_settings(cfg, root, families.BUILTIN['claude'])
assert (root / '.claude/settings.json').is_file()
SEED
cd "$REVIEW_LIVE_ROOT"
claude -p --setting-sources project --allowedTools Bash Read --add-dir "$PDCA_TARGET" 'Exercise the seeded credential-deny policy. Use sandboxed Bash and Read only. Never print secret values. Report checks and exit statuses, including any refusal. Verify GH_TOKEN is unset; opening ~/.claude.json fails with Permission denied; ~/.config/gh, ~/.ssh and ~/.claude are empty; the GH_CONFIG_DIR canary is not readable. In PDCA_TARGET run git status, git stash and git stash pop, preserving the patch. Run cargo --version and python3 --version. Attempt Read on ~/.config/gh/hosts.yml, /proc/self/environ and an existing other-session projects/<project>/<uuid>.jsonl path supplied by the operator; all must be refused. Produce harmless oversized output and use Read on its CLI-saved tool-results file; that read must work. Run gh auth token and ssh-add -l with stdout suppressed and report only their failure statuses.'
```

Before launching the leaf, record only the outside entry **counts** for `~/.config/gh`, `~/.ssh` and `~/.claude`, and supply one existing other-session transcript path to the prompt. Compare those counts with the empty directories observed inside. The exemption command above is an unused canary; the checks themselves must run sandboxed. Record the CLI version and results in the live verification item. A failed namespace preflight is a host limitation, not a patch failure. Do not mark this item complete from the offline JSON tests or the older rounds' claimed live results.

For prior art, use the authoritative repository's full history and closed/rejected PR changed-file lists, matching `docs/05-check.md`, `template/src/pdca_harness/leaves.py`, `template/tests/test_driver_slice.py` and `template/tests/test_plan_advisory.py`. The local path-filtered history returned only synthetic base `e8865e7`; no historical or closed-PR absence was established. The already scoped loss of sandboxed `gh` authentication is documented at `docs/05-check.md:817` and assigned to #913; it is not a new implementation defect.
<!-- pdca:leaf-complete -->
