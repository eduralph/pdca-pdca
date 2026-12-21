Issue #957 delivers bashwalker 0.2.1 to the STOP guard and corrects malformed hook-input exits while preserving the command policy until #898.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Parser delivery, malformed-input handling, and verdict parity on retry are independently testable, with the parser-based policy assigned to #898 (`brief.md:11`, `docs/design/adr/0024-stop-guard-shell-parser.md:62`). |
| C2 Reproduction (red pre-fix) | PASS | On the stashed base, JSON `[]` exited 1 and the current regression file showed 47 assertion failures, including missing interpreter delivery and an allowed read without the parser (`template/tests/test_guard_parser.py:311`, `template/tests/test_guard_parser.py:500`). |
| C3 Change | PASS | The exact dependency pin and the original command decision rules are present in the reviewed patch. I compared the rule and diagnostic definitions with the base (`template/pyproject.toml.jinja:14`, `template/.claude/hooks/builder_guard.py:54`). |
| C4 Verification (red→green) | PASS | All 27 regression tests passed after restoring the patch with the real parser, and the rendered hook found its own installed venv. The frozen gate also ran both legs (`template/tests/test_guard_parser.py:345`, `gate-logs/C4-verify.log:131`, `gate-logs/C4-verify.log:1018`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the command already decoded by the parent across the isolated retry — with UTF-16LE stdin, a valid PR read returned 0 with the parser loaded directly and 2 through the retry (`template/.claude/hooks/builder_guard.py:192`, `template/.claude/hooks/builder_guard.py:246`). |
| T1 Structure | PASS | The spawn and publisher preflight share one environment composition, the patch passes Git's whitespace check, and the ADR-0008 supersession changes frontmatter only (`template/src/pdca_harness/leaves.py:945`, `template/src/pdca_harness/leaves.py:8006`, `docs/design/adr/0008-stdlib-only-python.md:4`). |
| T2 Shape | PASS | The local docs lint, site render, link audit, ADR checker, and workflow-pin checks passed. Both frozen docs runs show a clean render and audit (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm interpreter delivery in a real confined Claude launch — the offline gates passed, and the live run skipped because this host denied the nested user namespace, leaving that launch path covered by offline proxies (`template/tests/test_builder_sandbox_claude.py:2246`, `gate-logs/T3-suite.log:3882`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and rejected prior art for the leaf environment change — the brief records both searches for the hook, shim, pin, and prior ADR, while the disposable single-commit target cannot settle the additional `leaves.py` path (`brief.md:38`, `template/src/pdca_harness/leaves.py:848`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the mandatory reinstall and interim parser requirement fit release 0.61.0 — upgraded instances depend on the install step and the brief ties shipping this slice to #898 (`docs/10-upgrading-an-instance.md:78`, `brief.md:15`). |

The disposable target matched the patch, and I restored it after the red run. The production-path check is grounded in the test's imports and its execution of the real hook and leaf spawn. The retry parity test generates UTF-8 input throughout, so it leaves the C5 encoding case uncovered (`template/tests/test_guard_parser.py:46`, `template/tests/test_guard_parser.py:188`, `template/tests/test_guard_parser.py:258`, `template/tests/test_guard_parser.py:497`, `gate-logs/C5-prod-path.log:10`). A parser-free run exercised the fallback and input checks with parser-dependent cases skipped. A fresh Copier render installed the declared dependency into a real `.venv`, and the ordinary system Python found it via the rendered hook's normal retry.

The frozen runtime log shows 62 root tests and 4,162 offline driver tests, with five driver skips. The disposable target has no prior release tag, so the prior-release upgrade result comes from the frozen log (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3880`). The local driver rerun also ran 4,162 tests and reported 19 skips and one failure. The sole failure, the installed-bwrap trust check, reproduced on the base (`template/tests/test_leaf_sandbox_install.py:1301`).

For the live sign-off check, use a host with authenticated Claude Code and working sandbox namespaces. From the patched checkout's `template/` directory, run the existing probe with the instance's parser-equipped Python. The transcript should show the harmless Bash probe succeeding and the seeded hook returning the normal STOP-policy block on the help-only guard probe. A missing-parser diagnostic would leave interpreter delivery unverified (`template/tests/test_builder_sandbox_claude.py:2660`, `template/tests/test_builder_sandbox_claude.py:2680`).

```sh
PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src /path/to/instance/.venv/bin/python -m unittest -v \
  tests.test_builder_sandbox_claude.RealClaudeSandbox.test_a_builder_whose_argv_names_no_agent_runs_as_builder_guarded
```

<!-- pdca:leaf-complete -->
