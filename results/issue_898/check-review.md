Review #898’s `gh` allow-list for the builder and publisher STOP guard, including the shared hook and PATH shim.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the permitted reads, comments and draft creation, pins the three caller contracts and identifies the folded parser prerequisite, so the intended behavior is testable offline (`brief.md:14`, `brief.md:19`, `brief.md:37`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the revised tests retained, the parser and shim suites failed 26 and 272 assertions respectively, reproducing the base’s verdict errors (`reviewer-red-parser.log:391`, `reviewer-red-shim.log:3363`). |
| C3 Change | PASS | The changes stay within the hook, shim, tests and STOP documentation. The shim requires both a successful exit and an explicit allow answer before handing off to `gh` (`template/src/pdca_harness/guard.py:54`). |
| C4 Verification (red→green) | PASS | Restoring the production patch moved both suites to green with pinned bashwalker 0.2.1, with 35 parser tests and 19 shim tests passing locally, matching the frozen run (`reviewer-green-parser.log:5`, `reviewer-green-shim.log:9`, `gate-logs/C4-verify.log:3780`). |
| C5 Causal adequacy | PASS | Both leaf entry points exercise the production allow-list, and the shim tests cover exact argument delivery and withholding execution on an absent verdict (`template/.claude/hooks/builder_guard.py:593`, `template/tests/test_guard_shim.py:528`, `template/tests/test_guard_shim.py:543`). |
| T1 Structure | PASS | One deterministic rule source serves both modes and the shim consumes its verdict, keeping policy consistent across vendors (`template/.claude/hooks/builder_guard.py:397`, `template/.claude/hooks/builder_guard.py:593`, `template/src/pdca_harness/guard.py:54`). |
| T2 Shape | PASS | Local lint, the 80-page render and internal-link audit, and all six docs-check unit tests passed, consistent with both frozen docs gates (`.github/workflows/docs-check.yml:41`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | All four existing BuilderGuard cells passed locally. The frozen full run records 62 root tests and 4,183 offline driver tests with five skips and zero failures (`template/tests/test_driver_slice.py:2654`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3893`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the block message follow the expansion the parser found. An ordinary variable beside escaped substitution text currently gets the command-substitution message, which misdirects the caller (`template/.claude/hooks/builder_guard.py:349`, `template/.claude/hooks/builder_guard.py:364`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm this safeguard fits the intended builder and publisher workflow and that host controls enforce STOP wherever the hook or shim has documented coverage limits (`docs/design/architecture/08-crosscutting-concepts.md:121`). |

The T5 probe passed `gh pr view "$N-\$(example)"` as text to the hook. It exited 2 with the command-substitution message. Bashwalker reported one invocation, with a nonliteral variable part and literal trailing text. The block is correct and the diagnostic is wrong under the brief’s message rule (`brief.md:25`).

The target’s disposable base identifies folded `b0251be`, and the restored patch passed the reverse-apply check. The parser prerequisite was exercised, including the child-interpreter tests (`template/tests/test_guard_shim.py:407`). Its upstream [PR #1245](https://github.com/eduralph/pdca-harness/pull/1245) remains open, so the brief’s publish ordering still applies (`brief.md:19`). The frozen C5 scanner only reports that the patch adds no test file. The production-path verdict comes from reviewing and rerunning the modified suites (`gate-logs/C5-prod-path.log:10`).

For prior art, I queried commit history by each of the 20 changed paths through #957’s `46497ee` and compared those paths against all 14 closed-unmerged PR file lists. [#1088](https://github.com/eduralph/pdca-harness/pull/1088) was the only rejected overlap on the hook, shim or guard-test paths. It backported confinement work. The remaining overlaps concern workflow or configuration docs. I found no prior implementation of this allow-list (`brief.md:40`).

<!-- pdca:leaf-complete -->
