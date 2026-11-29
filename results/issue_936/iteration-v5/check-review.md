Review #936 to ensure Claude Check reviewers and advisories always receive the seeded sandbox policy and refuse to start when the harness cannot establish it.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives observable criteria for a no-exemption launch, refusal before spawn, non-Claude compatibility, and live enforcement on the build host (`brief.md:3`, `brief.md:9`, `docs/05-check.md:847`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed and the regression tests retained, the no-grant run had no seed and both Check sites spawned after the injected write failure (`template/tests/test_driver_slice.py:1831`, `template/tests/test_driver_slice.py:2077`). |
| C3 Change | PASS | The behavior change stays at the two Check launch sites and their shared policy and family handling. The updated migration guidance covers auth, tool access, and hosts where the sandbox cannot start (`template/src/pdca_harness/leaves.py:4895`, `template/src/pdca_harness/leaves.py:5322`, `docs/05-check.md:994`). |
| C4 Verification (red→green) | PASS | I ran the same 117 tests on each leg. The base failed the missing-seed and unsafe-spawn assertions, and the patched run passed all 117. The frozen verifier recorded the same outcome (`template/tests/test_driver_slice.py:1831`, `template/tests/test_driver_slice.py:2077`, `gate-logs/C4-verify.log:2292`). |
| C5 Causal adequacy | PASS | For the supported Claude launches, loss of the seed now stops both Check paths before spawn. The tests exercise real launch construction up to the process boundary and inspect the resulting policy and argv. The production-path scanner had no new test file to inspect (`template/src/pdca_harness/leaves.py:4753`, `template/tests/test_driver_slice.py:599`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | Both Check paths share the confinement decision and settled startup-failure record, keeping reviewer and advisory behavior consistent without changing the Plan fallback (`template/src/pdca_harness/leaves.py:4843`, `template/src/pdca_harness/leaves.py:4895`, `template/src/pdca_harness/leaves.py:5322`). |
| T2 Shape | PASS | Local docs lint, 70-page render and link audit, workflow checker tests, and ADR index check passed. Both frozen docs gates also show lint and link-audit success (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The local driver run matched the frozen result of 2,991 tests with two skips. The frozen root run exercised render and update compatibility, and I independently used Copier to update and load an instance with an existing `[families.other]` table (`template/src/pdca_harness/families.py:133`, `gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2068`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The deferred gate records that its substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve ordinary non-Claude Bash conditionals — both production Check paths recorded a startup refusal when `claude` appeared only as a text operand in a Bash comparison, preventing a valid no-family leaf from running (`template/src/pdca_harness/leaves.py:4099`, `template/tests/test_driver_slice.py:2395`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that real Claude starts and enforces the actual no-exemption seed on the build host — the designated `bwrap` was present, but this review sandbox denied the namespace preflight. The offline replay captured the policy and argv at the process boundary (`brief.md:10`, `docs/05-check.md:1009`). |

### Independent checks

- I stashed the six non-test changes in the disposable target, retained the revised regression test for the red leg, and restored the patch before the green leg. A reverse-apply check confirmed the restored target still matches `patch.diff`. The red run had 168 assertion failures and one error. The missing-seed and unintended-spawn assertions establish the reproduction directly.
- For T5, Bash printed `ok` and exited 0 for the command below. With the same script in a no-family leaf and the process start replaced by the regression fixture, both the reviewer and the advisory recorded zero spawns and a settled “cannot be confined” refusal. The unquoted `&&` inside the comparison is treated as a command separator. `template/src/pdca_harness/leaves.py:4099`

  ```bash
  bash --noprofile --norc -c '[[ marker == marker && claude == claude ]] && printf "%s\n" ok'
  ```
- The disposable target has one commit and no release tags. Its default Python also lacks Copier as an importable library. I used the installed Copier interpreter for the targeted base-to-patch update and used the frozen T3 log for the real prior-release run. `tests/test_update_compat.py:233`, `gate-logs/T3-suite.log:67`
- I queried merged `main` history for all seven changed paths and checked the changed-file lists of all ten closed, unmerged PRs returned for the repository. The merged precedents cover startup refusal, exemptions, and vendor profiles. The closed overlaps concern flow or gate handling and do not duplicate the seed decision reviewed here. [#290](https://github.com/eduralph/pdca-harness/pull/290), [#288](https://github.com/eduralph/pdca-harness/pull/288), [#230](https://github.com/eduralph/pdca-harness/pull/230), [#598](https://github.com/eduralph/pdca-harness/pull/598), [#599](https://github.com/eduralph/pdca-harness/pull/599), [#600](https://github.com/eduralph/pdca-harness/pull/600), [#637](https://github.com/eduralph/pdca-harness/pull/637), [#639](https://github.com/eduralph/pdca-harness/pull/639), [#648](https://github.com/eduralph/pdca-harness/pull/648).

### Manual validation on the build host

1. In a disposable rendered instance with the patch and a copy of the test bundle, configure a command-mode Claude reviewer for the #935(h) smoke probe. Leave `[leaves.sandbox]` unset and use synthetic canaries. From the instance root, put the approved binary first on PATH and require the namespace preflight to exit 0. [#935(h) live criteria](https://github.com/eduralph/pdca-harness/issues/935)

   ```bash
   review_bwrap_bin=$(mktemp -d "$PWD/.pdca-live-bin.XXXXXX")
   ln -s /usr/local/lib/crpdca/bwrap "$review_bwrap_bin/bwrap"
   export PATH="$review_bwrap_bin:$PATH"
   bwrap --ro-bind / / --dev /dev --proc /proc --unshare-user --unshare-pid --unshare-net unshare -Ur true
   ```

2. Launch the reviewer directly from that instance to exercise the actual Check seed. Use the copied bundle ID in place of `936` if it differs. `template/src/pdca_harness/leaves.py:2905`

   ```bash
   PYTHONPATH=src python3 -c 'from pdca_harness.config import Config; from pdca_harness.leaves import run_review; cfg = Config.load(); run_review(cfg.bundle("936"), cfg)'
   ```

3. Observe one effective `--setting-sources project` in the Claude argv and the actual spawn directory's `.claude/settings.json` with the required sandbox switches and denies. Confirm sandboxed Bash starts, the synthetic #935(h) denies hold, and the permitted target operations still work. Record the CLI version, bwrap path, and observations in `MANUAL-VERIFICATION.md`. `docs/05-check.md:847`, `template/templates/MANUAL-VERIFICATION.md.tpl:7`

<!-- pdca:leaf-complete -->
