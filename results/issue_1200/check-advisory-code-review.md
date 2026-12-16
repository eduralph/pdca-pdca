# Advisory code review: #1200, draft proposal 0009 (docs only)

Scope: `patch.diff` adds `docs/design/proposals/draft/0009-installable-package.md` (new, 597 lines) and one index row in `docs/design/proposals/README.md`. There is no code, so the correctness lens covers two things: whether each cited path:line on the target matches what the draft says, and whether the draft's decided rules contradict each other. The gates agree with what I found: `host-ci-docs` and `T2-docs` pass, and C4 exits 77 as the brief expects for a docs-only patch.

## Findings

I found no P0 or P1 defects, so this report has no `NEEDS-HUMAN` bullet.

- **Citations checked and correct on the target.** About 40 of the draft's path:line citations match the target source:
  - copier and template: `copier.yml:13`, `:90-97`; `template/pyproject.toml.jinja:6-17`; `template/Makefile:16`, `:24`, `:53-61`, `:77`; `template/scripts/install.ps1:1-14`; `template/scripts/bootstrap-tools.sh:79-88`; `template/scripts/install-leaf-sandbox.sh:36`
  - driver source: `template/src/pdca_harness/leaves.py:668-670`, `:693-718`, `:4532-4537`, `:6288-6301` (the file is 11,797 lines, as the draft says); `template/src/pdca_harness/guard.py:56`; `template/src/pdca_harness/doctor.py:38`
  - workflows and tests: `.github/workflows/render-check.yml:26`, `:38`, `:49-61`; the only `id-token: write` lines are `scorecard.yml:23` and `triage-priority.yml:87`; `tests/test_workflows.py:1-13`, `:79-83`; `tests/test_update_compat.py:55-69` (the `--merged HEAD` behaviour is described correctly)
  - ADRs and proposals: ADR-0007 `:14-15`, `:21-22`, `:29-30`; ADR-0008 `:19-22`; ADR-0016 `:27`, `:34-36`; ADR-0018 `:4`, `:36-38`; ADR-0019 `:21-33`; draft 0006 `:526-529`, `:559-561`, `:567-570`, `:572-580`
  - docs: `docs/03-plan.md:622-623`; `docs/05-check.md:1039-1040`; `docs/01-render-and-integrate.md:506`; `docs/10-upgrading-an-instance.md:18`, `:87-96`; `docs/design/proposals/README.md:14-15`, `:26`
- **The decided rules do not contradict each other.** I traced the states the draft decides, `docs/design/proposals/draft/0009-installable-package.md:140-186`:
  - The hardened-declaration precedence at `:180-183` settles the round-5 conflict: a locally built wheel installed root-owned now fails.
  - The rule that the approved run's own wheel counts as a release source (`:164-169`) settles the round-6 conflict over suite 2 needing a published wheel before the upload. It agrees with item 7's order at `:277-280`, where the record job runs, then the suites, then the publish job.
  - The rule that "existence of a release never establishes origin" (`:158-163`) agrees with Security impact at `:476-480`.
- P3 (citation precision, deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:499` cites `10-quality-risks-glossary.md:46-47` for "a leaf nothing confines can still rewrite … `pdca.toml`". Only `:46` (R10, "interactive leaves have none") supports that. `:47` is R11, evidence provenance, which is related but not the same claim. Line `:136` of the draft already cites `:46` correctly.
- P3 (brief conformance, deferred): the draft is 597 lines (`docs/design/proposals/draft/0009-installable-package.md:1-597`). The brief's design-depth rule asks for about 300–400 and expected this version to come out shorter than v4's ~510. The extra length is mostly mechanism-adjacent detail about which release-workflow job holds which credential (`:250-284`, `:452-467`). That is a judgment for the human on how deep the design should go. It is not a correctness defect, and under the brief's severity rule it does not trigger a rebuild.
- **Reuse and simplification:** none in scope. The draft already defers reusing `_root_owned_unwritable` (`:560-562`) and draft 0006's settings auditor (`:598-600`) to implementation instead of re-specifying them. The index row at `docs/design/proposals/README.md:28` follows the 0006 row's format, sits directly after the 0007 row (the highest number on base), and uses the same number, 0009, as the file name.

The diff is otherwise clean on both lenses.
<!-- pdca:leaf-complete -->
