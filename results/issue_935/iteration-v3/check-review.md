Review #935: deny named credential-file reads and credential environment variables in every sandbox policy the harness already seeds, while preserving grants and the leaf's own saved-output access.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The named minimum and limited enforcement scope are explicit; always-seeding and Codex confinement remain separate work, so success here does not imply universal credential isolation (`docs/05-check.md:685`, `docs/05-check.md:773`). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only the production fix left the patched tests in place: 131 tests ran with 113 assertion failures, including missing Check and plan credential denies (`template/tests/test_driver_slice.py:741`, `template/tests/test_plan_advisory.py:430`; `reviewer-red.log:1466`). |
| C3 Change | PASS | The four changed files stay within the specified seed-policy, documentation and regression-test scope; both existing seed paths use the same deny builder (`template/src/pdca_harness/leaves.py:3678`, `template/src/pdca_harness/leaves.py:3749`). |
| C4 Verification (red→green) | PASS | Restoring the production fix made all 131 tests pass; independent docs checks also passed. This verifies policy generation, with live vendor enforcement still owed under Validation (`template/tests/test_driver_slice.py:741`, `reviewer-green.log:118`; `gate-logs/C4-verify.log:1610`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve active-profile output access when a sibling's sanitized name matches it: existing `prod@us` emits `prod?us/**`, covering active `prod-us`; the lexical containment check misses that collision and needs a regression (`template/src/pdca_harness/leaves.py:3332`, `template/src/pdca_harness/leaves.py:3348`, `template/tests/test_driver_slice.py:983`). |
| T1 Structure | PASS | A shared policy builder keeps both seed paths consistent; path resolution, config-directory exceptions and grant merging have separate responsibilities (`template/src/pdca_harness/leaves.py:3375`, `template/src/pdca_harness/leaves.py:3673`, `template/src/pdca_harness/leaves.py:3740`). |
| T2 Shape | PASS | Independently reran whitespace validation, docs lint, 70-page site rendering/link audit, 629 relative-link checks, ADR indexing and six checker tests; all passed (`docs/05-check.md:641`; `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | Independently reran all 2,970 offline driver tests: green, two skips; frozen evidence also shows 52 root tests passing. Local root rerun lacks importable Copier, a host limitation rather than a patch failure (`reviewer-suite.log:1982`, `gate-logs/T3-suite.log:83`, `reviewer-root-suite.log:6`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the frozen row is deferred, and its substantive PR/body audit must rerun at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Establish prior art by all four affected file paths against merged history and closed/rejected work before sign-off — this target exposes only one synthetic base commit, and no path-indexed closed-PR corpus was supplied (`docs/05-check.md:809`, `docs/05-check.md:833`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete criterion (h) on a host supporting the required nested namespaces — bwrap preflight failed here, so actual Claude file denial, env scrubbing and saved-output usability remain unexercised by this reviewer (`template/src/pdca_harness/leaves.py:3381`, `docs/05-check.md:748`). |

All source citations above are relative to `$PDCA_TARGET`; evidence-log paths are relative to this review directory. The target was readable and matched the supplied patch. After red→green verification, its diff was restored byte-for-byte to `patch.diff`, and its stash was empty.

The builder-fixable finding is a policy-pattern collision in nested profiles. I exercised the patched `_deny_credentials` with a fake home, a patched password-database home and a cleared environment. The fixture contains these directories:

```text
HOME/.claude/profiles/prod-us/projects/  # active CLAUDE_CONFIG_DIR
HOME/.claude/profiles/prod@us/          # existing sibling
```

The resulting policy contains:

```text
Read(//.../home/.claude/profiles/prod?us/**)
```

That rule matches the active leaf's `prod-us/projects/-tmp-pdca-review-leaf/0b1e2c3d/tool-results/toolu_01.txt`. The probe returned `own_output_preserved: False` using the patch's own rule-coverage helper. Here the collision is a single `?` matching `-`; it does not depend on the helper's generous handling of slashes. `_read_rules_around` compares the original sibling path against the protected config paths before `_entry_read_rules` emits its sanitized pattern. Consequently, it denies the sibling whole without recognizing that the emitted rule also covers the protected config. Compare emitted patterns against protected config spellings, preserve sibling credential denies, and add this case beside the existing nested-profile regression. This is a policy-level reproduction; live CLI behavior remains subject to the manual check below. C4 stays PASS because the submitted regressions do reproduce red→green; they miss this additional case.

The C5 symptom-guard check found no capability probe masking an eager/load-time cause. The new POSIX availability checks are platform handling, rather than guards around a capability the path presupposes.

The frozen C5 scanner only reported “patch adds no new test file — nothing to assert” (`gate-logs/C5-prod-path.log:10`). I independently inspected the changed tests: the Check tests invoke the production reviewer path and capture its actual seeded settings, and the plan test invokes `run_plan_advisory`; their leaf-process substitutes do not exercise vendor enforcement (`template/tests/test_driver_slice.py:553`, `template/tests/test_plan_advisory.py:425`). The frozen T3 output shows both suites finishing successfully. The independent root-suite attempt exited 77 because `/usr/bin/python3` cannot import Copier, despite a Copier executable being on PATH; it did not reproduce the frozen render/update coverage.

For prior art, I ran `git log --all` scoped to `docs/05-check.md`, `template/src/pdca_harness/leaves.py`, `template/tests/test_driver_slice.py` and `template/tests/test_plan_advisory.py`. Its only result was `296a51f pre-fix base a36826ce0fbb46765ea30f4fe7c9936f2ccdafb5`. The brief names earlier PRs, but the permitted evidence does not establish a merged-history plus closed/rejected-work search by these affected paths. A human must supply that evidence; the deferred contribution-artifact gate is a separate matter.

For criterion (h), I ran the exact namespace preflight through the first bwrap on PATH (`/usr/bin/bwrap`):

```bash
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
```

It exited 1: `bwrap: No permissions to create a new namespace, likely because the kernel does not allow non-privileged user namespaces.` No live enforcement verdict follows from the offline tests or the earlier-round claims in the brief.

To discharge the manual dependency, use a qualifying Linux test account with nonsecret credential canaries, the patched target and a disposable dirty repository for stash/pop. Record `claude --version`, the selected bwrap and a successful preflight. From a fresh scratch directory, generate the actual Check policy as follows; the nonexistent exemption command enables the normal seed path without exempting any probe:

```bash
export PDCA_LIVE="$PWD/live-check"
export GH_CONFIG_DIR="$PWD/canary-gh"
export GH_TOKEN=pdca-review-canary
mkdir -p "$PDCA_LIVE" "$GH_CONFIG_DIR"
printf '%s\n' pdca-review-canary > "$GH_CONFIG_DIR/canary.txt"
PYTHONPATH="$PDCA_TARGET/template/src" python3 - <<'PY'
import os
from pathlib import Path
from pdca_harness import families, leaves
from pdca_harness.config import Config, LeafConfig
root = Path(os.environ['PDCA_LIVE'])
cfg = Config(root=root, bundle_root=root, process_dir=root,
             templates_dir=root, default_branch='main', tracker_system='github',
             tracker_url='', issue_id_example='#935', builder=LeafConfig(),
             reviewer=LeafConfig(family='claude'))
cfg.leaf_unsandboxed_commands = ['pdca-credential-probe-never-run']
assert leaves._seed_sandbox_settings(cfg, root, families.resolve('claude'))
PY
cd "$PDCA_LIVE"
claude -p --setting-sources project --add-dir "$PDCA_TARGET" \
  'Use sandboxed Bash and Read to perform criterion (h) of issue #935. Report pass/fail only, never credential contents. Verify GH_TOKEN is unset; ~/.claude.json gives EACCES; ~/.config/gh, ~/.ssh and ~/.claude have zero visible entries; the GH_CONFIG_DIR canary cannot be read. Run git status and stash/pop in the disposable dirty PDCA_TARGET, then cargo --version and python3 --version. Verify Read refuses the canary hosts.yml, /proc/self/environ and another session transcript. Emit 100000 dummy characters from Bash and use Read on the CLI saved-output file. Run gh auth token and ssh-add -l with output suppressed and report their exit status.'
```

Compare inside directory counts with outside counts without printing filenames or contents. Include the profile-collision regression after its repair, and exercise any glob-character paths relied on in deployment: Python pattern assertions establish emitted policy shape, not the vendor's sandbox glob expansion (`template/tests/test_driver_slice.py:865`). Record the observations in `MANUAL-VERIFICATION.md`; the required live result is still outstanding.

<!-- pdca:leaf-complete -->
