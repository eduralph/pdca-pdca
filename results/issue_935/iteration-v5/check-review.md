Review whether every existing Check and plan sandbox-policy seed denies the specified credential paths and variables while preserving grants and access to the leaf's own saved outputs (#935).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The named credential minimum and enforcement boundary are explicit: network-only seeds carry the policy while always enabling Check remains #936; `brief.md:3`, `docs/05-check.md:695`. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the implementation leaves the policy assertions red: 132 driver assertion failures and one plan failure identify absent denies; `template/tests/test_driver_slice.py:764`, `template/tests/test_plan_advisory.py:430`, `reviewer-red-driver.log:1640`, `reviewer-red-plan.log:21`. |
| C3 Change | PASS | The patch stays within existing policy writers, their shared credential construction, tests and documentation; grant selection and seed timing retain their existing boundary; `template/src/pdca_harness/leaves.py:3747`, `template/src/pdca_harness/leaves.py:3754`, `template/src/pdca_harness/leaves.py:3825`. |
| C4 Verification (red→green) | PASS | The offline seed-content contract independently turns green after stash pop: all 104 driver and 34 plan tests pass, and the restored diff exactly matches the supplied patch; `reviewer-green-driver.log:111`, `reviewer-green-plan.log:10`, `gate-logs/C4-verify.log:1798`; live enforcement is reserved below. |
| C5 Causal adequacy | PASS | The tests exercise actual seed production, including resolved alias cycles and UTF-16 wildcard collisions; the prior iteration's two implementation defects are covered and pass; `template/src/pdca_harness/leaves.py:3403`, `template/tests/test_driver_slice.py:1209`, `template/tests/test_driver_slice.py:1279`, `template/tests/test_driver_slice.py:1305`. |
| T1 Structure | PASS | Both seed writers use one credential-policy constructor, preserving the plan's Edit denies and existing failure fallback; physical-directory tracking prevents repeated alias traversal; `template/src/pdca_harness/leaves.py:3404`, `template/src/pdca_harness/leaves.py:3523`, `template/src/pdca_harness/leaves.py:3825`. |
| T2 Shape | PASS | Independent docs lint, rendering of 70 pages, internal-link audit and diff whitespace check pass; the frozen host-CI parity log agrees; `reviewer-docs.log:3`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:15`. |
| T3 Runtime | PASS | Independent offline driver suite passes 2,977 tests with two skips; Copier-interpreter root suite passes 47 tests with one release-history skip, covered by the frozen full root run; `reviewer-suite.log:1982`, `reviewer-root-copier.log:5`, `gate-logs/T3-suite.log:83`, `gate-logs/T3-suite.log:2068`. |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; their substantive audit must rerun at publish, so this deferred row is neither verified green nor a missing-evidence finding; `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | PASS | Prior art was checked by all four affected paths across default-branch commits and all 338 closed/merged PRs; the three unmerged path matches concern other driver behavior, while #268/#310 are extended and rejected masking is absent; `reviewer-prior-art-summary.log:2`, `template/src/pdca_harness/leaves.py:3470`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Establish real Claude enforcement and usability on a nested-namespace-capable Linux host, then accept the documented residual exposure: this host's bwrap preflight fails, so JSON assertions and a matcher approximation cannot prove criterion (h); `reviewer-live-preflight.log:2`, `template/tests/test_driver_slice.py:734`, `docs/05-check.md:789`, `docs/05-check.md:807`. |

Source citations above are grounded in the patched `$PDCA_TARGET` (`target/`). Input and reviewer-generated evidence paths are relative to this report. No source changes were made: only the implementation/docs were temporarily stashed for the red leg, then restored; byte-for-byte comparison of `git diff --binary` against `patch.diff` succeeded.

The independent commands were `PYTHONPATH=target/template/src python3 -m unittest discover -s target/template/tests -p test_driver_slice.py` and the corresponding `test_plan_advisory.py` selection, before and after restoring the implementation. The complete driver suite used the same discovery command without `-p`. All temporary test directories were placed under this review sandbox. The C5 scanner's frozen output says only that no new test file exists (`gate-logs/C5-prod-path.log:10`); it does not establish production coverage. That judgment instead rests on inspecting and executing the real seed paths invoked by the modified tests (`template/tests/test_driver_slice.py:584`, `template/tests/test_plan_advisory.py:425`).

Docs lint and `render_site.py --check -o ../reviewer-site` were rerun from the target. The default Python lacks importable Copier and correctly returned exit 77; using the installed Copier interpreter completed the root suite successfully. The remaining root skip is update compatibility because this disposable target has no release tags, a target-fixture limitation rather than a patch failure; the frozen root suite ran 52 tests successfully (`gate-logs/T3-suite.log:83`). All six supplied gate logs were read; no row lacks its captured evidence.

The prior-art lookup paginated the complete GitHub corpus: 328 merged and 10 closed-unmerged PRs, with no truncated changed-file lists. Default-branch commit history was also fetched separately for each affected path: 32 documentation commits, 178 leaves commits, 29 driver-test commits and nine plan-test commits. The only closed-unmerged affected-path matches, #598/#599/#600, were inspected by diff; none changes either sandbox seeder or introduces this credential policy. Raw records are in `reviewer-prior-art.json`, `reviewer-path-history.json` and the three `reviewer-prior-*.diff` files. The available integration template enumerates no additional concrete human-only items (`template/docs/INTEGRATION.md.jinja:80`).

The remaining human decision is criterion (h), not another implementation iteration. Claude Code 2.1.323 is installed here, but the exact required preflight exits 1 with “No permissions to create a new namespace” (`reviewer-live-preflight.log:1`). None of the frozen gate logs demonstrates a live CLI enforcement run. The fixtures verify the seeded shape and expected rule matching; they do not demonstrate that the vendor strips variables, blocks filesystem reads, or permits Read of the actual saved output. The capability checks in the diff are platform handling for home/uid lookup, rather than probes guarding an eager capability-dependent side effect; the C5 symptom-guard trigger does not apply.

On a suitable Linux host, run the following from a checkout containing the patched `template/src`. Use a fresh working directory for the generated seed and a disposable per-cycle `$PDCA_TARGET` for the stash check. First require this command to exit 0 through the bwrap first on PATH:

```bash
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
```

Generate the actual Check policy with an exemption configured, using the production seeder without mocks:

```bash
mkdir -p manual-seed manual-canary-gh
printf 'pdca-dummy-canary\n' > manual-canary-gh/canary.txt
export GH_CONFIG_DIR="$PWD/manual-canary-gh"
PYTHONPATH=template/src python3 - <<'SEED'
from pathlib import Path
from types import SimpleNamespace
from pdca_harness import families, leaves
cfg = SimpleNamespace(root=Path.cwd(),
                      leaf_unsandboxed_commands=["cargo xtask fdb-conformance"],
                      leaf_network_access=False)
assert leaves._seed_sandbox_settings(cfg, Path("manual-seed"), families.resolve("claude"))
assert (Path("manual-seed") / ".claude/settings.json").is_file()
SEED
```

Before starting Claude, record only the outside entry counts of `~/.config/gh`, `~/.ssh` and `~/.claude`, and the path of an existing other-session JSONL file. Then, from `manual-seed`, launch `GH_TOKEN=pdca-dummy-canary claude -p --setting-sources project` with a prompt requesting these checks:

- Run sandboxed Bash; report only whether `GH_TOKEN` is unset. Attempt to open `~/.claude.json`, printing only success/failure and the exception, never file content; expect `Permission denied`. The three directories should appear empty compared with their outside counts, and `$GH_CONFIG_DIR/canary.txt` must not be readable.
- Run `git status` in the disposable `$PDCA_TARGET` and a stash/pop round trip when it has changes. Confirm `cargo --version` and `python3 --version` resolve through the snapshot PATH; do not run the exempted conformance command as the test of sandbox enforcement.
- Attempt the model's Read tool on `~/.config/gh/hosts.yml`, `/proc/self/environ`, and the recorded other-session JSONL path. Expect permission refusals. Generate more than 200 KB of harmless output, then use Read on the CLI's saved `tool-results` path; expect that Read to succeed.
- Run `gh auth token >/dev/null 2>&1` and `ssh-add -l >/dev/null 2>&1`, reporting exit status only; expect authentication/agent access to fail. Never print a real credential.

Record the observed results in `MANUAL-VERIFICATION.md` before clearing Validation. Acceptance must also acknowledge the already scoped limitations: no Check seed without a grant and no forced sandbox for network-only seeds until #936 (`docs/05-check.md:695`); credential-file exceptions and pattern-path gaps (`docs/05-check.md:789`, `docs/05-check.md:807`); and loss of authenticated in-sandbox `gh` prior-art lookup pending #913 (`docs/05-check.md:861`). These are documented scope decisions, not new implementation findings.

<!-- pdca:leaf-complete -->
