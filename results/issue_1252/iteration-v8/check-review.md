Fix external-dependency markers in build notes so §6 and Do exit ignore prose and explicit absence while retaining named dependencies and empty separator markers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an offline, falsifiable line-level contract for both readers, including the accepted prefix expansion and the deliberate cost of keeping empty markers (`brief.md:18`, `brief.md:26`, `brief.md:56`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the added suite produced 48 assertion failures, including the wrapped prose and explicit absence cases and the extra §6 rows (`template/tests/test_dependency_marker_prose.py:184`, `template/tests/test_dependency_marker_prose.py:244`). |
| C3 Change | PASS | The change stays within the approved one-line classification, documentation and tests. Both consumers still share the parser, so the two decisions have one source (`template/src/pdca_harness/assemble.py:1122`, `template/src/pdca_harness/dependency_halt.py:87`, `docs/04-do.md:300`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 8 regression tests and all 96 tests across the four focused suites passed locally. The frozen C4 log records the same 48 pre-fix assertion failures and an 8-test pass with the fix (`template/tests/test_dependency_marker_prose.py:175`, `gate-logs/C4-verify.log:14`, `gate-logs/C4-verify.log:792`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the full literal name before checking for explicit absence — a valid code span with an internal run of two backticks returned one item in both readers on the base and zero after the patch, hiding a declared dependency from §6 and Do exit. Add coverage for the reproduced cases below (`template/src/pdca_harness/assemble.py:1077`, `template/src/pdca_harness/assemble.py:1079`, `template/src/pdca_harness/assemble.py:1085`, `template/tests/test_dependency_marker_prose.py:111`). |
| T1 Structure | PASS | The regression is discoverable in the shipped driver suite and exercises the production readers and §6 assembly. The production-import scanner also passed locally (`template/tests/test_dependency_marker_prose.py:18`, `template/tests/test_dependency_marker_prose.py:257`, `tests/test_render_and_run.py:81`). |
| T2 Shape | PASS | Local docs lint, the 80-page render and internal-link audit, the checker tests, and the base-version relative-link and ADR checks passed. Both frozen docs logs also show clean render and link audits (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | PASS | The frozen run completed 62 root tests and 4,198 driver tests with five driver skips. The local focused rerun passed all 96 tests, and the review copy has no release tags for the full update-compat run (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`, `tests/test_update_compat.py:248`). |
| T4 Contribution | N/A | The gate ran before the contribution artifacts were drafted. The substantive audit of the PR description and commit message is due at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art pass still covers the reviewed base — the brief records a path-based search of merged and closed/rejected work at `3047b92`, while the review copy exposes a single synthetic commit based on `463654a` with no remote, so the intervening history and closed corpus could not be independently checked (`brief.md:61`, `docs/05-check.md:1218`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the one-line rule's agreed tradeoff fits sign-off — empty separator markers can still cost a manual tick, and malformed prose-shaped names can be missed. The acceptance decision concerns those deliberate limits after the named-dependency regression is addressed (`brief.md:54`, `brief.md:55`, `template/src/pdca_harness/assemble.py:1114`). |

### C5 reproduction

Run the following from the target's `template/` directory. I ran it with the patch stashed and again with the patch restored. Each line produced one item in each reader on the base and zero on the patched tree. I also ran the first line through `assemble_summary` and observed one open §6 row on the base and zero after restoring the patch.

```sh
PYTHONPATH=src python3 -B - <<'PY'
from pdca_harness import assemble, dependency_halt

for line in (
    "NEEDS-HUMAN external dependency `none`` tool`",
    "NEEDS-HUMAN external dependency: `none`` — helper`",
    "NEEDS-HUMAN external dependency: none..",
):
    print(repr(line))
    print(assemble._declared_external_deps(line))
    print(dependency_halt.declared_dependencies(line))
PY
```

In the first two lines, the two-backtick run is literal text inside the single-backtick delimiters. The patched matcher ends the candidate early, and the absence check accepts the extra backtick. The third line has two periods, which the absence check accepts even though the brief allows one optional final period. Keep these declarations visible in both readers while preserving the rejection of a code span containing only `none` or `n/a` (`brief.md:19`, `brief.md:20`, `template/src/pdca_harness/assemble.py:1075`, `template/src/pdca_harness/assemble.py:1085`).

<!-- pdca:leaf-complete -->
