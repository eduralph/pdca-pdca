Review the STOP guard’s allow-lists, shared `gh`/`git` shims, protected-branch exports, and regression evidence.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The permitted operations, protected destinations, exceptions, and falsifying cases are explicit; brief.md:6 and brief.md:16. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing production changes and running the patched tests produced 174 assertion failures across 34 tests, without missing-symbol errors; review-red.log:1309. |
| C3 Change | PASS | Both leaf spawn sites export protection before constructing shims, and both shims require the shared hook’s positive handshake; target/template/src/pdca_harness/leaves.py:2522, target/template/src/pdca_harness/leaves.py:4612, target/template/src/pdca_harness/guard.py:51. |
| C4 Verification (red→green) | PASS | Restoring the patch made all 34 tests pass, independently reproducing the frozen gate’s result; this establishes the supplied cases, with the additional bypass recorded under C5; review-green.log:38, gate-logs/C4-verify.log:14. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Close the reproduced `--bare` config-context bypass before relying on protected pushes: a guarded invocation created `main` on the simulated host; target/template/.claude/hooks/builder_guard.py:1305, target/template/.claude/hooks/builder_guard.py:1005, review-bare-regression.log:1. |
| T1 Structure | PASS | The hook remains the single policy source for both argument-preserving shims; the driver composes protection before invoking either leaf; target/template/src/pdca_harness/guard.py:51, target/template/src/pdca_harness/leaves.py:2522. |
| T2 Shape | PASS | Independently passed whitespace checks, docs lint, 70-page render/link audit, and six docs-checker tests; frozen host-parity evidence agrees; review-doc-checkers.log:9, gate-logs/T2-docs.log:15, gate-logs/host-ci-docs.log:14. |
| T3 Runtime | NEEDS-HUMAN | Confirm authenticated real-`gh` draft creation, including its implicit push, under both shims — the CLI ran, but dummy credentials and a closed-port proxy prevent exercising that dependency end to end; target/template/tests/test_guard_shim.py:860 and target/template/tests/test_guard_shim.py:894. |
| T4 Contribution | N/A | Contribution artifacts are intentionally absent at Check; the substantive audit must run at publish; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm current merged and closed/rejected prior work by affected path before sign-off — brief.md:29 records a dated path-based check, but this target has only a synthetic base commit and no remote, preventing independent settlement; review-history.log:17. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept or revise the backstop’s documented limits and local-remote exception after C5 is repaired — implicit current-branch pushes, script execution, and bypassing PATH remain outside its protection; target/docs/03-plan.md:513 and target/docs/09-configuration-reference.md:191. |

**P2: `--bare` makes the guard inspect a different repository from the real push.** At target/template/.claude/hooks/builder_guard.py:1305, `--bare` is accepted but omitted from `locate`. Consequently `_push_config` and `_local_remote` query ordinary repository discovery, while the eventual real Git receives `--bare`. In a directory containing both an ordinary `.git/` and bare repository files, these modes read different configs. An ordinary config with a local `origin` grants the local exception at target/template/.claude/hooks/builder_guard.py:1005, even though the bare config’s `origin` points to the host.

I reproduced this twice through the actual shim and real Git, using the existing SSH fixture: `git --bare push origin HEAD:main` returned 0 and the receiving bare repository gained `refs/heads/main`. The SSH endpoint is entirely local but uses a host-style URL, so the intended local-remote exception does not apply to the actual destination. Run `python3 review-bare-repro.py` from this directory to reproduce the failing assertion; captured output is in review-bare-regression.log:1. Forward the repository-context option to every inspection, or refuse it, and add a regression asserting no protected ref is created.

The supplied tests invoke the actual hook and production `guard` module. The production-path heuristic adds no substantive assurance here because it only examines newly added test files; the frozen log explicitly says there are none (gate-logs/C5-prod-path.log:10). Its underlying scanner was also rerun successfully. No capability-probe symptom guard matching the specified C5 smell was found.

Independent verification passed all 2,983 driver tests, with two skips (review-suite.log:1982), including the unedited JSON-hook regression. The focused 34-test run passed both real-`gh` tests without skips. The frozen root-suite log reports 52 passing tests (gate-logs/T3-suite.log:83). My first root-suite attempt returned 77 because the default interpreter could not import Copier (review-root.log:6). Retrying with Copier’s installed interpreter succeeded: 47 cases, one skip (review-root-copier.log:5). The disposable target has no release tags, so this retry does not reproduce the frozen run’s historical update coverage; that limitation is target state, not a patch defect.

For the remaining real-host decision, use a human-authorized disposable GitHub repository with a patched rendered instance, authenticate `gh`, and create a committed, unpushed feature branch. From the rendered instance root, run the following to exercise draft creation through both production shims. Confirm the feature branch is pushed, the resulting PR remains draft, and no STOP error rejects `gh`’s internal Git calls. This creates a draft PR and therefore remains a human-run check in this artifact-only review.

```sh
PYTHONPATH=src python3 - <<'PY'
import os
import subprocess
from pdca_harness.config import Config
from pdca_harness import guard
cfg = Config.load()
env = {**os.environ, **guard.shim_env(cfg, {
    'PDCA_PROTECTED_BRANCHES': guard.protected_branches(cfg)
})}
subprocess.run(['gh', 'pr', 'create', '--draft', '--title', 'Guard smoke test',
                '--body', 'Disposable authenticated guard verification'],
               env=env, check=True)
subprocess.run(['gh', 'pr', 'view', '--json', 'isDraft,url'], env=env, check=True)
PY
```

The target’s tracked patch was restored after the red leg and passes `git apply --reverse --check ../patch.diff`; no production fix was made during review. The report is advisory and does not gate acceptance.

<!-- pdca:leaf-complete -->
