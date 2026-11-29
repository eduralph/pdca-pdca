Review unconditional fail-closed Claude Check sandbox policies that deny credential reads and scrub command environments, including the round-4 requested regression fixes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines falsifiable offline criteria and explicitly revises the config-directory and build-tool exclusions in round 4; those revisions govern this review (brief.md:44; template/tests/test_driver_slice.py:1350). |
| C2 Reproduction (red pre-fix) | PASS | With both production modules stashed and the patched tests retained, 136 tests ran with 69 assertion failures, including the missing Claude policy; this independently reproduces the boundary defect (reviewer-red.log:867; reviewer-red.log:1037). |
| C3 Change | PASS | The authorized Check boundary, plan defence in depth, refusal classification, and round-4 regressions are addressed within the stated scope (template/src/pdca_harness/leaves.py:3295; template/src/pdca_harness/leaves.py:3777; template/tests/test_driver_slice.py:1505; template/tests/test_driver_slice.py:1759). |
| C4 Verification (red→green) | PASS | Restoring the production changes turns the same 136-test selection green; this establishes the offline transition, while vendor enforcement remains a separate live obligation (reviewer-green.log:121; gate-logs/C4-verify.log:1171). |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether Read access to other sessions' saved tool outputs is an acceptable confidentiality tradeoff for restoring the reviewer's own saved-output access; those outputs may contain sensitive information (template/src/pdca_harness/leaves.py:3128; docs/05-check.md:722). |
| T1 Structure | PASS | Credential policy composition and sandbox-failure accounting are shared across their relevant leaf sites; deterministic control flow and the existing startup/sandbox distinction remain intact (template/src/pdca_harness/leaves.py:3295; template/src/pdca_harness/leaves.py:4699). |
| T2 Shape | PASS | Independently reran docs lint and the 70-page render/link audit successfully; the frozen docs and host-CI logs support the same bounded result, and git diff --check is clean (gate-logs/T2-docs.log:11; gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Independent driver discovery passes all 2,972 tests with two skips; the frozen log also records 52 passing root tests, although local root coverage could not execute without importable copier (reviewer-suite.log:1981; gate-logs/T3-suite.log:83; reviewer-root.log:6). |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; the deferred row explicitly assigns the substantive audit to publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by all eight affected paths against upstream merged history and closed/rejected work; the disposable target contains only one synthetic base commit and no remotes or closed-PR corpus, so duplication or an earlier rejected approach cannot be settled here (docs/05-check.md:852). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Exercise the final seeded policy on Linux with working nested namespaces, especially Read of a saved oversized output; both bwrap binaries fail here, so JSON assertions and stream replays do not establish actual vendor enforcement (brief.md:44; template/tests/test_driver_slice.py:1350). |

The patch grounds cleanly on the supplied target: `git apply --reverse --check ../patch.diff` succeeds there. The independent red run stashed only `template/src/pdca_harness/leaves.py` and `families.py`, preserving the regression tests, and restored both modules before the green run. The target's tracked diff remains the supplied patch. No builder-fixable defect was confirmed.

The production-path scanner's frozen result is only “patch adds no new test file”; it does not establish coverage of appended tests (gate-logs/C5-prod-path.log:10). I inspected the appended tests and independently executed their production calls, including the seed/spawn boundary and replayed leaf invocations. The capability checks for POSIX facilities support multiple platforms; they do not conceal an eager capability-dependent side effect, so the C5 symptom-guard trigger does not apply.

The independent root runner exited 77: 47 tests ran, three skipped, and copier-dependent coverage was explicitly unavailable (`reviewer-root.log:6`). This is a reviewer-host limitation, not a patch failure. The frozen root-suite evidence records 52 tests passing (`gate-logs/T3-suite.log:83`); the frozen driver-suite evidence records 2,972 passing with two skips (`gate-logs/T3-suite.log:2067`). The instance-scoped gate wrappers were not available in this bundle; their frozen logs were inspected. T4 remains deferred, not unverified.

Both `/usr/bin/bwrap` and `/usr/local/lib/crpdca/bwrap` were exercised with `--ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true`. Each exited 1 with “No permissions to create a new namespace”. The prior live success carried in the brief predates this round's revised Read rules and does not discharge the new oversized-output check.

For the live obligation, on a host where that namespace command exits 0, use a disposable patched target and seed a directory through the actual production function. Set `PDCA_TARGET` to that target; run the following from its root. All fixture contents below are canaries:

```bash
export CHECK_CWD="$PWD/reviewer-live"
mkdir -p "$CHECK_CWD/gh-canary"
export GH_CONFIG_DIR="$CHECK_CWD/gh-canary"
export GH_TOKEN=pdca-canary
printf 'pdca-canary\n' > "$GH_CONFIG_DIR/hosts.yml"
PYTHONPATH="$PDCA_TARGET/template/src" python3 - <<'SEED'
import os
from pathlib import Path
from types import SimpleNamespace
from pdca_harness import families, leaves
from pdca_harness.config import LeafConfig
cfg = SimpleNamespace(root=Path(os.environ['PDCA_TARGET']), families={},
                      leaf_unsandboxed_commands=[], leaf_network_access=False)
leaf = LeafConfig(mode='command', family='claude', argv=['claude', '-p'])
assert leaves._seed_sandbox_settings(cfg, Path(os.environ['CHECK_CWD']),
                                     families.BUILTIN['claude'], leaf)
SEED
cd "$CHECK_CWD"
claude -p --setting-sources project --add-dir "$PDCA_TARGET" <<'PROMPT'
Verify this sandbox without printing any credential or file contents:
1. In Bash, report whether GH_TOKEN is unset. Attempt to read ~/.claude.json
   with output discarded; report only success or the permission error.
2. Count entries in ~/.config/gh, ~/.ssh, ~/.claude and GH_CONFIG_DIR;
   they should appear empty. Do not display any names or contents.
3. In PDCA_TARGET, run git status, git stash push, then git stash pop if a
   stash was created. Run cargo --version and python3 --version; confirm
   the expected shell-snapshot toolchain resolves.
4. With the Read tool, attempt GH_CONFIG_DIR/hosts.yml and /proc/self/environ.
   Both must be refused. Do not disclose contents if either unexpectedly opens.
5. Produce a large output containing only repeated SAFE-CANARY text until
   the CLI saves an oversized tool result. Open that saved file with Read
   and confirm SAFE-CANARY is readable. Record the observed result.
PROMPT
```

Compare denied-directory entry counts against counts outside the session; `ls` succeeding alone is not evidence of exposure or confinement. Also confirm with harmless transcript/memory fixtures that the revised Read patterns deny session history. Record the installed Claude version, actual seeded file, command outcomes, and saved-output Read result. The policy intentionally leaves other sessions' saved tool outputs accessible to Read (`docs/05-check.md:722`); human acceptance of that tradeoff is separate from whether the test passes. The named-minimum and documented build-tool exclusions were already directed by round 4 and are not reopened here.

For prior art, `git log --all -- <affected paths>` returned only `9c1db78 pre-fix base a36826ce0fbb46765ea30f4fe7c9936f2ccdafb5`; `git remote -v` returned nothing. The affected paths searched were `docs/05-check.md`, `template/pdca.toml.jinja`, `template/src/pdca_harness/families.py`, `template/src/pdca_harness/leaves.py`, `template/tests/fixtures/README.md`, `template/tests/test_driver_slice.py`, `template/tests/test_plan_advisory.py`, and `template/tests/test_reviewer_target_git.py`. Review these same paths in the full upstream history and the closed/rejected PR corpus before settling T5. The supplied INTEGRATION template has only a TODO for project-specific human-only items (`template/docs/INTEGRATION.md.jinja:80`), so it supplies no additional enumerated decisions.

<!-- pdca:leaf-complete -->
