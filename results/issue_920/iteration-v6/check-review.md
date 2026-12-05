Review of #920, which restores the bundle being built to its launch-time inputs after Do and before a retry reads them.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether to record #920 as #1030’s prerequisite so the overlapping #1030–#1032 chain runs in the intended order, and clear the closed/rejected prior-art check by affected path before relying on the novelty decision. The brief records that part of the search by keyword (`brief.md:116`, `brief.md:207`, `brief.md:213`). |
| C2 Reproduction (red pre-fix) | PASS | With the production fix stashed, the tests reproduced a forged clearance left on disk, a retry reading the rewritten brief, and a directory left as a symlink (`template/tests/test_do_input_hold.py:387`, `template/tests/test_do_input_hold.py:486`, `template/tests/test_do_input_hold.py:620`). |
| C3 Change | PASS | The patch stays within command-mode Do’s own bundle and its documented scope. Sibling bundles and builder confinement remain separate work (`template/src/pdca_harness/leaves.py:4562`, `docs/04-do.md:592`). |
| C4 Verification (red→green) | PASS | The same two suites reported 47 failures including subtests and one provenance failure before the fix, then passed all 82 tests after it was restored. Both independent legs and both frozen legs had zero skips (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:691`, `gate-logs/C4-verify.log:710`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the final refusal survive a retry that removes an earlier attempt’s driver-owned `close-disposition` marker. The real retry wrapper removed the marker before the second spawn, then copied in the clean retry’s outputs and advanced to BUILT (`template/src/pdca_harness/state.py:247`, `template/src/pdca_harness/leaves.py:3110`, `template/src/pdca_harness/leaves.py:3463`). |
| T1 Structure | PASS | The deterministic driver owns the launch snapshot and the decision to stop a retry, so refusal does not depend on the builder reporting its own writes (`template/src/pdca_harness/leaves.py:4562`, `template/src/pdca_harness/leaves.py:4572`). |
| T2 Shape | PASS | Docs lint, the 72-page render and internal-link audit, and six docs-check tests passed locally. Both frozen docs checks also passed (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | NEEDS-HUMAN | Confirm native Windows 3.11–3.12 restoration before treating the platform criterion as verified. Linux exercised exact bytes and the missing-`fchmod` fallback. Full-suite reds were in publisher PATH comparison on the frozen host and the installed bubblewrap trust check locally (`template/tests/test_do_input_hold.py:529`, `template/tests/test_leaf_workspace_admission.py:1462`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate deferred by design and audits them at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the path to the builder’s directory on a failed restore. When both installation and rollback raised an I/O error, `sources/` disappeared and the refusal omitted the temporary name holding the intact tree, leaving the operator without a path to recover it (`template/src/pdca_harness/leaves.py:2924`, `template/src/pdca_harness/leaves.py:2930`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether restoring holdable inputs and warning once about unrestored inputs is sufficient for unattended `pdca flow`, where the next Do can build from a modified entry the driver could only fingerprint (`docs/04-do.md:568`, `docs/04-do.md:635`). |

**Prior art and target.** The supplied target contained the complete applied diff and one synthetic base commit naming `0304352`. A path-scoped Git history query returned only that commit, and the upstream base and prior-art commit objects were absent. The brief records a merged-history search scoped to the existing affected paths and closed-PR searches by issue number and keywords. The closed/rejected search by file path remains unconfirmed. The production-test scan independently verified imports from `pdca_harness` and that the retry cases patch the spawn while running the production retry wrapper. (`brief.md:207`, `template/tests/test_do_input_hold.py:40`, `template/tests/test_do_input_hold.py:245`, `template/tests/test_do_input_hold.py:623`, `gate-logs/C5-prod-path.log:10`)

**Runtime evidence.** The frozen rendered slice and offline suite both failed on the same publisher PATH comparison. The publisher admission suite passed all 62 tests locally on both the base and patched tree. The local Copier-rendered slice and 3,401-test offline suite each had one failure because the installed bubblewrap copy and its directory failed the existing ownership and permission trust check. The same test failed with the production fix stashed. The local checkout had no release tags, so the update-compat class skipped locally and all five update cases passed in the frozen log. (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:1466`, `gate-logs/T3-suite.log:3495`, `template/src/pdca_harness/leaves.py:649`, `template/tests/test_leaf_sandbox_install.py:1293`)

**Windows reproduction.** On a Windows checkout of the patch with Git installed, run the following from `template/` in PowerShell. Repeat with `py -3.12`. Expect the Do fixture to refuse and restore the file and tree with their launch modes. The second command should exit zero with the CRLF and Ctrl-Z bytes preserved by the production hold and restore functions. (`template/tests/test_do_input_hold.py:529`, `template/src/pdca_harness/leaves.py:3025`)

```powershell
$env:PYTHONPATH = "src"
py -3.11 -m unittest discover -s tests -p test_do_input_hold.py -k no_os_fchmod -v
@'
from pathlib import Path
from tempfile import TemporaryDirectory
from pdca_harness import leaves

with TemporaryDirectory() as tmp:
    path = Path(tmp) / "notes.json"
    original = b"a\r\nb\x1ac\r\n"
    path.write_bytes(original)
    held = leaves._read_held(path)
    path.write_bytes(b"changed")
    assert leaves._put_back_file(path, held)
    assert path.read_bytes() == original
'@ | py -3.11 -
```

<!-- pdca:leaf-complete -->
