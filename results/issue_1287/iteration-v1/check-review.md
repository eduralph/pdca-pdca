Review of issue #1287 to keep changed bundles held after a driver dies or cannot finish restoring them.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when interrupted work must block later commands and when an ordinary crash must resume, with observable criteria for all four windows (`brief.md:12`, `brief.md:31`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the real SIGKILL test reproduced a later process reading `COMPLETE` where `HELD` was required (`template/tests/test_unfinished_beat_hold.py:248`, `gate-logs/C4-verify.log:1390`). |
| C3 Change | PASS | The patch matches the supplied base and covers the four planned windows, including settled gate rows and batched sign-off (`template/src/pdca_harness/leaves.py:2768`, `template/src/pdca_harness/leaves.py:5758`, `template/src/pdca_harness/gates.py:1258`, `template/src/pdca_harness/flow.py:4521`). |
| C4 Verification (red→green) | PASS | All four focused suites failed against pre-fix production and all 154 tests passed with the patch restored (`template/tests/test_unfinished_beat_hold.py:245`, `gate-logs/C4-verify.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep an unfinished record when a concurrent command observes its window closing with outstanding changes — the two-process check reproduced `HELD` becoming `PLANNED` as settlement deleted the retained record (`template/src/pdca_harness/unfinished.py:437`, `template/src/pdca_harness/unfinished.py:450`). |
| T1 Structure | PASS | The shipped package discovers the module, the rendered ignore rule covers runtime records, and the proposed ADR is indexed (`template/pyproject.toml.jinja:19`, `template/.gitignore.jinja:55`, `docs/design/adr/README.md:82`). |
| T2 Shape | PASS | Local docs lint, the 82-page render and link audit, and the base commit's link and ADR checkers passed, consistent with the frozen docs logs (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Fresh rendering and the offline driver suite passed locally. The frozen gate also ran all five prior-release update tests, which require tags absent from the review checkout (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3894`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art by path for the additional command modules — Plan records both checks for four core modules, and this one-commit checkout lacks the history for the remaining paths (`brief.md:65`, `template/src/pdca_harness/publish.py:1185`, `template/src/pdca_harness/cli.py:1636`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether host-local holds, explicit operator release, and pausing other publish bases under the same root fit the recovery workflow — one unresolved bundle can delay other publishes and deleting its record accepts the files as they stand (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:41`, `docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:74`). |

The production-path scan confirmed the added regression imports and drives the real package (`template/tests/test_unfinished_beat_hold.py:44`, `template/tests/test_unfinished_beat_hold.py:151`, `gate-logs/C5-prod-path.log:10`). The live-window and concurrent-reader tests cover steady states. Add a regression for the transition from a live window to a retained hold during settlement (`template/tests/test_unfinished_beat_hold.py:286`, `template/tests/test_unfinished_beat_hold.py:675`).

The local driver run reported 4,470 tests with 35 skips. The frozen driver run reported 4,470 tests with five skips. The local root suite reported 57 passing tests and skipped the prior-release update class because the review checkout has no release tags (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3894`, `tests/test_update_compat.py:245`).

<!-- pdca:leaf-complete -->
