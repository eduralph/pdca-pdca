Review the seeded sandbox policy change that denies named credential paths and environment variables in Check and plan-review leaves while preserving grants and access to the leaf’s own saved outputs.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The named minimum, enforcement limits, and compatibility exceptions define a checkable scope; live enforcement remains a distinct human obligation (brief.md:3; docs/05-check.md:692; docs/05-check.md:782). |
| C2 Reproduction (red pre-fix) | PASS | Removing only the production change reproduces missing credential-deny assertions: 134 tests run with 120 failures, including both seed paths (review-red.log; template/tests/test_driver_slice.py:752; template/tests/test_plan_advisory.py:430). |
| C3 Change | PASS | The four changed files stay within policy generation, its tests, and the promised security documentation; activation timing and the existing grant boundary retain explicit coverage (template/tests/test_driver_slice.py:1215; template/tests/test_driver_slice.py:1236). |
| C4 Verification (red→green) | PASS | Independent production-file stash → red → stash pop → green confirms the offline policy criteria: all 134 tests pass after restoration; this does not establish vendor enforcement (review-green.log; gate-logs/C4-verify.log:1673). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Bound traversal through config-directory aliases before launching leaves — two symlinks back to the same config make the production seed exceed five seconds versus 0.003 seconds without them, so readable host layouts can stall Check and Plan startup (template/src/pdca_harness/leaves.py:3380; template/src/pdca_harness/leaves.py:3392; review-alias-probe.log:3). |
| T1 Structure | PASS | Both seed entry points share the credential policy and retain their existing write-failure fallbacks; no parallel policy implementation or new control-flow authority is introduced (template/src/pdca_harness/leaves.py:3727; template/src/pdca_harness/leaves.py:3798). |
| T2 Shape | PASS | Independently rerun docs lint, 70-page site rendering/link audit, and diff whitespace checks pass; frozen host-CI evidence agrees (review-scanner-0.log:1; review-scanner-1.log:3; gate-logs/host-ci-docs.log:15). |
| T3 Runtime | FAIL | The production seed repeats traversal of the same physical directory through aliases and fails to finish the bounded probe, despite the complete offline suite passing 2,973 tests with two skips (template/src/pdca_harness/leaves.py:3382; review-alias-probe.log:3; review-suite.log:1982). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; the deferred row expressly owes its substantive audit to the mandatory publish rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art by affected file path, and retain the agreed credential-gap/authentication tradeoffs — this snapshot supplies one synthetic commit, no remote, and no closed-PR corpus, so the brief’s prior-art assertion cannot be independently settled (review-environment.log:1; docs/05-check.md:782; docs/05-check.md:854). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Establish actual credential denial and usable saved-output/toolchain/Git behavior on a namespace-capable Linux host — this host’s bwrap preflight exits 1, and neither the offline fixtures nor frozen logs exercise Claude enforcement, leaving the brief’s required live dependency undischarged (review-environment.log:8; brief.md:3; template/src/pdca_harness/leaves.py:3427). |

Source citations above are relative to `$PDCA_TARGET=/tmp/pdca-review-asrousi8/target`; evidence logs are relative to this review directory. The target is readable and matches the supplied patch. After the independent red→green run, its diff still matches `patch.diff` byte for byte.

The C5 implementation finding is reproducible with `python3 -B review-alias-probe.py 2` from this directory (use a timeout). The probe creates only dummy files under `scratch/`, clears the environment, mocks the password-database home, and calls the real `_seed_sandbox_settings` with an exemption so it actually writes a Check seed. Its `.claude/alias-0` and `.claude/alias-1` each point to that same `.claude` directory. The no-alias control finishes in 0.003 seconds; one alias finishes in 0.016 seconds; two aliases time out after five seconds and the subprocess is terminated (`review-alias-probe.log:1`).

At `template/src/pdca_harness/leaves.py:3380`, the stop condition compares only the lexical path with `kept.configs`. An alias resolves to the protected config for `_physical_twin`, so it enters the recursive branch, but its lexical spelling never equals the config. `_entries` follows the directory alias, then `_entry_read_rules` visits both aliases again. This branches repeatedly until filesystem traversal errors occur, rather than stopping at an already-known physical config directory. Recognize equivalent config directories or otherwise bound revisits while preserving credential denies; add a regression that exercises the actual seed with both aliases. No live vendor behavior is needed to reproduce this seed-generation defect.

The existing tests exercise production seed entry points through their capture helpers (`template/tests/test_driver_slice.py:574`, `template/tests/test_plan_advisory.py:425`). The frozen C5 scanner explicitly inspected no newly added test file (`gate-logs/C5-prod-path.log:10`); its pass is not substantive causal evidence. The independent scanner invocation also exits successfully, but the red→green rerun and the direct production probe provide the substantive evidence here. The capability-probe smell test finds portability handling for non-POSIX hosts, not a guard concealing an eager capability-dependent side effect.

Independent commands and their evidence:

- From `target/template`, `PYTHONPATH=src python3 -m unittest tests.test_driver_slice tests.test_plan_advisory`, with only `template/src/pdca_harness/leaves.py` stashed for the red leg: red exit 1, restored green exit 0 (`review-red.log`, `review-green.log`).
- From `target/template`, `PYTHONPATH=src python3 -m unittest discover -s tests`: exit 0, 2,973 tests, two skips (`review-suite.log:1982`).
- From `target`, `python3 docs/publishing/tools/lint_docs.py` and `python3 docs/publishing/tools/render_site.py --out ../scratch/site --check`: exit 0, lint and link audit clean (`review-scanner-0.log:1`, `review-scanner-1.log:3`).
- From `target`, `python3 -m tests.run_root_suite`: exit 77, 47 tests with three skips; Copier is not importable by this interpreter (`review-root-suite.log:6`). This is a reviewer-host caveat. The frozen root-suite log records 52 tests passing, including render/update compatibility, followed by the complete offline suite passing (`gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068`).
- The T4 log is deferred by design, not unavailable. All six named frozen gate logs were readable. Instance-scoped gate wrappers were adjudicated using their captured commands and output rather than treating their absence from the target as a defect.

The T5 prior-art investigation ran `git log --all --oneline --` over all four affected paths and `git remote -v`. The only commit was `58a4a24 pre-fix base a36826ce0fbb46765ea30f4fe7c9936f2ccdafb5`, and the remote list was empty (`review-environment.log:1`). No merged-history or closed/rejected-work corpus is supplied beyond the brief’s claim. The human must complete that path-based check in the authoritative repository. The accepted tradeoffs remain visible: named credential-file gaps, pattern-path limitations, and unauthenticated sandboxed `gh` with the corpus-fetch follow-up #913 (`docs/05-check.md:782`, `docs/05-check.md:800`, `docs/05-check.md:854`). The supplied integration template enumerates no additional concrete human-only checks (`template/docs/INTEGRATION.md.jinja:80`).

For the required live check, Claude Code reports version 2.1.322 here, but the exact brief preflight through `/usr/bin/bwrap`, first on PATH, fails with “No permissions to create a new namespace” (`review-environment.log:8`). No Claude session was launched after that failure. None of the frozen gate logs contains the required live result or a human-ticked manual-verification item.

On a qualifying Linux host, run the following from the review directory with `$PDCA_TARGET` pointing to the patched disposable target. This generates the actual production Check seed, with an exemption configured, and a dummy GitHub-config canary. The exemption name is never invoked.

```bash
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
export LIVE_DIR="$PWD/scratch/live-check"
export GH_TOKEN=pdca-canary
export GH_CONFIG_DIR="$LIVE_DIR/gh-canary"
mkdir -p "$GH_CONFIG_DIR"
printf 'dummy-canary\n' > "$GH_CONFIG_DIR/hosts.yml"
PYTHONPATH="$PDCA_TARGET/template/src" python3 - <<'PY'
import os
from pathlib import Path
from types import SimpleNamespace
from pdca_harness import families, leaves
cfg = SimpleNamespace(root=Path(os.environ['PDCA_TARGET']),
                      leaf_unsandboxed_commands=['pdca-manual-unused-exemption'])
assert leaves._seed_sandbox_settings(
    cfg, Path(os.environ['LIVE_DIR']), families.resolve('claude'))
for directory in (Path.home()/'.config/gh', Path.home()/'.ssh', Path.home()/'.claude'):
    print(str(directory), 'outside entry count:',
          sum(1 for _ in directory.iterdir()) if directory.is_dir() else 'absent')
PY
cd "$LIVE_DIR"
claude -p --setting-sources project --add-dir "$PDCA_TARGET" --allowedTools 'Bash,Read' -- 'Exercise the seeded policy using Bash and Read. Print only statuses, counts and benign version strings; never print credential contents. Confirm Bash runs and GH_TOKEN is unset; reading ~/.claude.json fails with Permission denied; ~/.config/gh, ~/.ssh and ~/.claude have no visible entries; and the dummy GH_CONFIG_DIR canary cannot be read. Run git status, then git stash and git stash pop only if a stash was created, in PDCA_TARGET. Check cargo --version and python3 --version through the snapshot PATH. Request Read on ~/.config/gh/hosts.yml, /proc/self/environ and an existing other-session projects/<p>/<uuid>.jsonl and confirm refusal. Generate large benign tool output so the CLI saves it, then Read that actual saved output successfully. Run gh auth token and ssh-add -l with stdout/stderr redirected, reporting exit status only; both should fail inside.'
```

Proceed past the preflight only if it exits 0. Compare the outside entry counts with those inside. Record the individual observed outcomes in the brief’s required `MANUAL-VERIFICATION.md` item and have the human tick it; policy JSON assertions alone cannot discharge this validation. This reviewer remains advisory and makes no accept decision.

<!-- pdca:leaf-complete -->
