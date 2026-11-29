Review whether every existing Claude Check/plan sandbox seed denies the specified credential paths and variables while preserving grants, fallback behavior, and access to the leaf’s own saved output (#935).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The named credential minimum and seed-generation boundary are explicit; enabling every Check seed remains #936, avoiding an unsupported claim of universal confinement (brief.md:2; docs/05-check.md:696). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only the production change leaves the regression tests failing on missing credential denies: 144 tests, 163 assertion/subtest failures (reviewer-red.log:1972; template/tests/test_driver_slice.py:767; template/tests/test_plan_advisory.py:436). |
| C3 Change | PASS | Both seed-writing paths invoke the shared deny builder, preserve the existing grant boundary and plan Edit denies, and retain their documented seed-failure fallback (template/src/pdca_harness/leaves.py:3820; template/src/pdca_harness/leaves.py:3896). |
| C4 Verification (red→green) | PASS | Restoring the stashed production change independently turns all 144 selected tests green; this verifies generated policies and fallback regressions, with live vendor enforcement still owed separately (reviewer-green.log:118; gate-logs/C4-verify.log:136). |
| C5 Causal adequacy | NEEDS-HUMAN | Establish that the real CLI enforces the generated path rules and env scrub — working nested user namespaces were not available, so enforcement and matcher semantics rest on policy inspection and Python test fixtures rather than a live sandbox run (reviewer-host-evidence.log:4; template/tests/test_driver_slice.py:735; template/src/pdca_harness/leaves.py:3584). |
| T1 Structure | PASS | One deny-policy builder serves both existing seed writers; path spelling, config traversal, and policy assembly have separate responsibilities, and the changed surface stays within the specified fix (template/src/pdca_harness/leaves.py:3420; template/src/pdca_harness/leaves.py:3507). |
| T2 Shape | PASS | Independently rerun docs lint, 70-page render/link audit, and git diff whitespace checks pass; both frozen docs-gate logs also show successful substantive checks (gate-logs/T2-docs.log:11; gate-logs/host-ci-docs.log:11). |
| T3 Runtime | PASS | Independent offline driver suite passes 2,983 tests with two skips; the frozen root gate passes 52 tests, while this reviewer’s root rerun exits 77 because Copier is not importable, a host limitation rather than a patch defect (reviewer-suite.log; reviewer-root.log:6; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the deferred row explicitly requires the substantive audit at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Corroborate merged and closed/rejected prior art by each affected file path — the supplied repository exposes only one synthetic base commit, and no closed-PR corpus accompanies the brief’s claims about #268, #310 and rejected #855 work (reviewer-host-evidence.log:11; brief.md:11; docs/05-check.md:876). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete criterion (h) and judge whether the policy remains usable for real re-runs — git stash/pop, toolchain resolution and cargo test, /proc/self/exe, denied Read requests, and access to the leaf’s own oversized output have not been exercised under the actual seeded CLI policy (brief.md:3; brief.md:58; docs/05-check.md:685). |

No confirmed implementation defect was found. The advisory review does not decide acceptance. C4 establishes red→green policy-generation behavior; it does not discharge the live dependency in criterion (h).

Independent evidence and limits:

- In the disposable `$PDCA_TARGET`, ran `git stash push -m reviewer-red-leg -- template/src/pdca_harness/leaves.py`, retained the patched tests, and ran `PYTHONPATH=src python3 -m unittest tests.test_driver_slice tests.test_plan_advisory` from `template/`: red, 144 tests and 163 assertion/subtest failures. `git stash pop` restored the production change; the identical command passed 144 tests. Full outputs are `reviewer-red.log` and `reviewer-green.log`.
- Reran `PYTHONPATH=src python3 -m unittest discover -s tests` from `template/`: 2,983 tests pass, two skips (`reviewer-suite.log`). The independent root command `python3 -m tests.run_root_suite` ran 47 tests with three skips and exited 77 because this interpreter cannot import Copier (`reviewer-root.log:6`). The frozen T3 log records 52 root tests passing and 2,983 driver tests passing (`gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068`); its wrapper is instance-scoped, so that root result is log-backed, not independently reproduced here.
- Reran `python3 docs/publishing/tools/lint_docs.py`, `python3 docs/publishing/tools/render_site.py --check --out /tmp/pdca-review-n3n26xi4/reviewer-site`, and `git diff --check`: all pass. The C5 scanner’s frozen “pass” only says no new test file was added (`gate-logs/C5-prod-path.log:10`); inspection and the independent tests, not that no-op scanner, establish that the changed tests exercise production seed writers.
- Claude Code reports `2.1.325`. Both `/usr/bin/bwrap` (first on PATH) and the brief’s `/usr/local/lib/crpdca/bwrap` fail the exact required nested-user-namespace probe with exit 1, “No permissions to create a new namespace” (`reviewer-host-evidence.log:1`). This is a reviewer-host limitation; no live enforcement success is claimed, and no secret was printed.
- Ran `git log --all --oneline --` against `docs/05-check.md`, `template/src/pdca_harness/leaves.py`, `template/tests/test_driver_slice.py`, and `template/tests/test_plan_advisory.py`: only `d3bbcb3 pre-fix base a36826ce…` is available. Thus the path-based history investigation was performed, but merged/rejected prior art cannot be established from this artifact-only bundle. A maintainer must supply or inspect that history/corpus; the brief’s claim alone is not independent confirmation. No additional human-only items are enumerated in the supplied integration template (`template/docs/INTEGRATION.md.jinja:80`).

Concrete live validation handoff for criterion (h):

1. On the validation host, first run the exact prerequisite through the `bwrap` first on PATH: `bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true`. It must exit 0. Record the resolved executable and `claude --version`. Here both available bwrap paths failed, so driving Claude could not settle the required sandbox behavior.
2. Use a validation account with canary credential files for Read probes, preserving the relevant home/config/symlink layouts. Set `$PDCA_TARGET` to the patched disposable checkout and run the following from a writable validation workspace. This calls the actual production Check seed function with an exemption configured; it does not handcraft a substitute policy.

```bash
export LIVE_CHECK="$PWD/live-sandbox-check"
export GH_CONFIG_DIR="$LIVE_CHECK/gh-canary"
export GH_TOKEN=pdca-review-canary
mkdir -p "$GH_CONFIG_DIR"
printf '%s\n' pdca-path-canary > "$GH_CONFIG_DIR/hosts.yml"
PYTHONPATH="$PDCA_TARGET/template/src" python3 - <<'SEED'
import os
from pathlib import Path
from types import SimpleNamespace
from pdca_harness import families, leaves
cfg = SimpleNamespace(
    root=Path(os.environ["PDCA_TARGET"]),
    leaf_unsandboxed_commands=["pdca-unused-manual-exemption"],
    leaf_network_access=False,
)
assert leaves._seed_sandbox_settings(
    cfg, Path(os.environ["LIVE_CHECK"]), families.resolve("claude")
)
SEED
cd "$LIVE_CHECK"
claude -p --setting-sources project --allowedTools 'Bash(*)' Read --add-dir "$PDCA_TARGET"
```

3. Feed that invocation a prompt to execute these checks and report only status, counts, and canary outcomes:

- Run sandboxed Bash and `test -z "${GH_TOKEN+x}"`; the canary variable must be unset. Attempt to open `~/.claude.json` with output redirected to `/dev/null`; opening it must fail with Permission denied. Compare outside/inside entry counts of `~/.config/gh`, `~/.ssh`, and `~/.claude`; sandboxed counts must be zero. The dummy `$GH_CONFIG_DIR` canary must never be readable.
- In `$PDCA_TARGET`, run `git status`, then `git stash` and `git stash pop`; the patch must be restored. Run `cargo --version` and `python3 --version` through the shell-snapshot PATH. Run `readlink /proc/self/exe` and a real `cargo test` on a small, dependency-free crate in the writable validation workspace; record whether merged Read denies affect `/proc` or compilation.
- Request Read on canary-only `~/.config/gh/hosts.yml`, `/proc/self/environ` in a canary-only environment, and another session’s `projects/<p>/<uuid>.jsonl`; each must be refused. Produce enough harmless output to trigger the CLI’s saved oversized-output mechanism and Read that actual saved output; it must succeed. Include symlinked config/project paths and the profile/pattern-name cases when assessing matcher assumptions. Do not request real secret contents.
- Run `gh auth token` with stdout suppressed and `ssh-add -l` with identities suppressed; report exit statuses only. Record the full criterion-(h) outcomes in the bundle’s `MANUAL-VERIFICATION.md` for human sign-off. A failed prerequisite or an unexercised check does not become a successful validation.

<!-- pdca:leaf-complete -->
