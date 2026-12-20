Review #909’s protection of Check evidence and pre-run bundle inputs from writes by gate commands, including standalone `pdca gates`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which evidence the driver owns, what later rows must read, and when a failed run must leave the bundle at BUILT or earlier (`brief.md:3`, `brief.md:6`, `brief.md:34`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the tests retained, 238 tests ran and 35 failed on assertions, including a surviving unconfigured log and modified bytes reaching the later verifier (`template/tests/test_evidence_provenance.py:1346`, `template/tests/test_evidence_provenance.py:1465`, `gate-logs/C4-verify.log:1405`). |
| C3 Change | NEEDS-HUMAN | Decide whether to re-enter Plan for the missing hold and quarantine interfaces — the supplied base lacks the planned state marker, the patch deletes recoverable plants, and the existing pinned-cleanup test returned CHECKED after the run raised (`brief.md:6`, `template/src/pdca_harness/gates.py:1265`, `template/src/pdca_harness/state.py:544`, `template/tests/test_evidence_provenance.py:1843`). |
| C4 Verification (red→green) | PASS | After restoring the production patch, all 238 cases from the red run and 37 additional regression cases passed, including the byte-for-byte clean-run comparison. The frozen C4 log also shows assertion failures on the red leg and green on the patched leg (`template/tests/test_evidence_provenance.py:1441`, `gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:1407`, `gate-logs/C4-verify.log:2375`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep a damaged hash-only input from becoming the baseline for the next Check — the large-input test raises and leaves the bundle BUILT, with the changed patch still at its live path and no durable hold (`template/tests/test_evidence_provenance.py:1571`, `template/src/pdca_harness/gates.py:1015`, `template/src/pdca_harness/gates.py:1403`, `docs/05-check.md:665`). |
| T1 Structure | PASS | The deterministic matrix still takes its result from configured and host rows, and their logs are captured before the record is published. The existing row format survives the clean-run comparison (`template/src/pdca_harness/gates.py:694`, `template/src/pdca_harness/gates.py:781`, `template/tests/test_evidence_provenance.py:1441`). |
| T2 Shape | PASS | Independent docs lint, the 79-page render and internal link audit, and six docs-check unit tests passed. Both frozen docs logs show lint and link results, and the shipped template explains the gate author contract (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `template/PCDA/quality-cycle/10-adapting.md:79`). |
| T3 Runtime | PASS | The frozen run completed 61 root and 4,140 driver tests, with five driver skips. The local suite reruns hit the same installed-sandbox ownership check, and local upgrade cases skipped because the disposable copy has no release tags (`gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3891`, `template/tests/test_leaf_sandbox_install.py:1295`, `template/src/pdca_harness/leaves.py:731`). |
| T4 Contribution | N/A | The configured audit ran before the contribution artifacts were drafted. The mandatory publish gate reruns the substantive audit (`check-gates.json:96`, `gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Complete the prior-art search by affected path and verify native case-only rename behavior — the brief records merged history for `gates.py` and one closed issue, while the case-alias tests use a shim on the case-sensitive reviewer filesystem (`brief.md:35`, `template/tests/test_evidence_provenance.py:2012`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the resulting protection is sufficient for how Check and standalone `pdca gates` are used, given the documented limits around interrupted runs, surviving writers, and writes outside the bundle (`brief.md:7`, `docs/05-check.md:659`). |

## Evidence behind the judgments

- The supplied disposable checkout matched the patch before and after the red-to-green run. A path-scoped Git history query across all 11 changed files returned only the synthetic base commit. The brief establishes that a prior-art search ran for `gates.py`, but provides no merged or closed/rejected search results by path for the other changed files (`brief.md:35`).
- The existing fault-injection case passed after `run_gates` raised `BundleChanged`. An independent state read immediately after the raise returned `CHECKED`. The large-input case raised the same exception and read `BUILT`. The brief explicitly requires a durable hold for hash-only loss and says to stop for a scope decision if the available state machinery cannot cover a stuck plant (`template/tests/test_evidence_provenance.py:1843`, `template/tests/test_evidence_provenance.py:1571`, `brief.md:6`, `brief.md:32`).
- The production-path scanner selected zero new test files, matching the frozen log. The independently rerun edited tests import the production package and exercise the real gate entry point. The patch adds no production capability probe of the kind covered by the C5 smell test (`gate-logs/C5-prod-path.log:10`, `template/tests/test_evidence_provenance.py:35`, `template/tests/test_evidence_provenance.py:1312`).
- The single failure in each local full-suite invocation came from the existing real-sandbox test. The installed `bwrap` was visible with UID 65534 inside the reviewer sandbox, and the trust rule requires UID 0. The frozen environment exercised the update-compat cases that skipped locally (`template/src/pdca_harness/leaves.py:721`, `template/tests/test_leaf_sandbox_install.py:1293`, `gate-logs/T3-suite.log:77`).

To check native casing, run the existing case-only rename fixture from `template/` with `TMPDIR` set to a writable directory on a case-insensitive volume. This invocation disables the fixture’s path shim. The assertions check that the verifier sees the original patch, the original directory spelling and input bytes return, and assembly emits one §6 item (`template/tests/test_evidence_provenance.py:2102`).

```sh
TMPDIR=/path/to/case-insensitive-test-dir PYTHONPATH=src python3 - <<'PY'
from contextlib import nullcontext
import unittest
from tests import test_evidence_provenance as evidence

evidence._case_insensitive = nullcontext
name = "test_a_case_only_rename_is_moved_back_on_a_case_insensitive_filesystem"
case = evidence.ARenamedEntryIsMovedBackNotTakenOut(name)
result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([case]))
raise SystemExit(not result.wasSuccessful())
PY
```

<!-- pdca:leaf-complete -->
