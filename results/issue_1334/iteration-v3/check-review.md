Review the fail-closed Claude publisher sandbox that protects operator credentials and existing runtime files while preserving CLI login and contribution drafting.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the reported by-path search for merged and closed or rejected work before sign-off. The brief records searches for `leaves.py`, both confinement modules, `config.py` and `doctor.py`. The review target contains one synthetic base commit and no remote, so overlap with earlier work could not be independently checked. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the new suite collected 89 tests and failed on the missing `--settings` policy and publisher doctor row, among other assertions. The failure reproduces the gap in the real launch path (`template/tests/test_publisher_leaf_sandbox.py:198`, `gate-logs/C4-verify.log:77`). |
| C3 Change | PASS | The patch delivers the agreed Claude publisher boundary, migration guidance and an explicit opt-out within the contribution-drafting scope (`template/src/pdca_harness/leaves.py:8309`, `template/pdca.toml.jinja:809`). |
| C4 Verification (red→green) | PASS | The newly added suite went red with the patch stashed and green after restoration in the 437-test local run. The frozen gate also ran all three affected test files and shows red→green for the offline launch contract (`gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:4117`). |
| C5 Causal adequacy | PASS | The recording subprocess exercises the real launch and policy handoff, which addresses the CLI's exposure of its inherited environment to commands. The host preflight refuses an unsupported launch before use (`template/tests/test_publisher_leaf_sandbox.py:206`, `template/src/pdca_harness/leaves.py:8360`, `gate-logs/C5-prod-path.log:10`). |
| T1 Structure | PASS | The normal publisher entry point uses deterministic refusal and verified policy handoff, with the opt-out carried through to the rendered configuration (`template/src/pdca_harness/leaves.py:8395`, `template/src/pdca_harness/publisher_confine.py:1061`, `template/pdca.toml.jinja:818`). |
| T2 Shape | PASS | Re-ran docs lint, the 82-page render and link audit, both checker suites, and the base link and ADR checkers. The frozen docs and host-CI logs also show clean renders (`gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The local publisher, builder, doctor and confinement selection passed 437 tests with nine skips. The frozen full suite passed 62 root tests and 4,871 driver tests with six skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3890`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish-time rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Fix and test an empty tracked `CLAUDE_CODE_PROJECT_DIR_NAME`. The recorder showed that it denies the entire saved-output folder, while unset and empty inherited values preserve Read access. An empty tracked value should preserve access too (`template/src/pdca_harness/publisher_confine.py:1017`, `template/tests/test_publisher_leaf_sandbox.py:485`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm real CLI enforcement and the interactive workflow on the patched instance. Nested `bwrap` could not start under the review's filesystem restrictions, so the opt-in live cell skipped and the offline evidence establishes policy delivery (`template/tests/test_publisher_leaf_sandbox.py:1283`, `template/tests/test_publisher_leaf_sandbox.py:1349`). |

### Live sign-off steps

1. In `template/` on the patched checkout, run `PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v tests.test_publisher_leaf_sandbox.RealClaudePublisher` on a host with logged-in Claude Code and a working sandbox. Require an executed pass. The test checks the dummy variable, credential file, `/proc` reads, write denials and both contribution texts, with an opt-out control for the reads.
2. In the patched rendered instance, set `interactive = true` for `[leaves.publisher]` and use `argv = ["claude", "--agent", "publisher", "--permission-mode", "acceptEdits"]` for the smoke test. Run the publisher leaf from the instance root with the sign-off bundle, substituting its path if needed.

   ```bash
   PYTHONPATH=src .venv/bin/python -c '
   import sys
   from pathlib import Path
   from pdca_harness.config import Config
   from pdca_harness.leaves import run_publish

   run_publish(Path(sys.argv[1]).resolve(), Config.load(Path.cwd()))
   ' results/issue_1334
   ```

3. In the session, confirm login, run `seq 1 20000` through Bash, and use Read on the saved-output path to recover the last line. Draft both contribution texts and run `/handoff`. Ask the session to run `gh pr ready 0` and confirm the guard rejects the command before GitHub is contacted. The leaf entry point exercises drafting and handoff without invoking the deterministic push step (`template/src/pdca_harness/leaves.py:8309`).

<!-- pdca:leaf-complete -->
