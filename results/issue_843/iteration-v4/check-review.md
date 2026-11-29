Review adding `wave_mode = "none"` so accepted bundles publish independent draft PRs without wave integration, with dependency refusal and persistent no-PR holds.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable wave, publication, recovery and exemption behavior, including preservation of the `Stacks on` base across verification and publication (brief.md:9; brief.md:13). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashed production changes: all 28 new tests executed, reporting 31 failures and 3 errors, including refused `none` configuration and unexpected carry execution (reviewer-evidence/red.log:220; reviewer-evidence/red.log:539). |
| C3 Change | PASS | Changes remain within the specified mode, publication records, recovery checks and documentation; the default remains `stack` (target/template/src/pdca_harness/config.py:364; target/template/src/pdca_harness/publish.py:597). |
| C4 Verification (red→green) | PASS | Restoring the patch made all 28 supplied new tests pass; frozen evidence also shows the modified test modules passing and the production-reverted leg failing; this does not cover the additional regression below (reviewer-evidence/green.log; gate-logs/C4-verify.log:10). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the `Stacks on` parent as the verifier base when ignoring a stale marker — the reproduced patch sends verification to `origin/main` while Do uses `origin/fix/P`, invalidating evidence against the publication base (target/template/src/pdca_harness/gates.py:570; target/template/tests/test_flow_wave_mode_none.py:825). |
| T1 Structure | PASS | Mode selection and publication holds remain deterministic and use existing configuration, record and CLI mechanisms without new dependencies (target/template/src/pdca_harness/flow.py:2699; target/template/src/pdca_harness/flow.py:4337). |
| T2 Shape | PASS | Independently reran documentation lint, rendered 70 pages with a clean link audit, and passed `git diff --check`; both frozen documentation gates also show clean execution (gate-logs/T2-docs.log:10; gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Independent driver discovery passed 3,055 tests with 2 skips; frozen root evidence shows 52 tests passing, including render/update compatibility; copier is unavailable for a local root rerun (reviewer-evidence/driver-suite.log:2219; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are intentionally not drafted at Check; the substantive contribution audit must rerun at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by all affected paths across merged and closed/rejected work — the supplied target has one synthetic commit and no remotes, so the brief's narrower history claim cannot be independently established (brief.md:26; reviewer-evidence/prior-art.log:19). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the split rulings and accept the offline evidence scope — real GitHub was not exercised, so PR recovery rests on stubbed host responses; strict dependency refusal, legacy-record trust and all-held sweep success remain human policy decisions (brief.md:7; brief.md:9; brief.md:12; target/template/tests/test_flow_wave_mode_none.py:183). |

**P2 — verifier and publication bases diverge for a preserved `Stacks on` bundle.** The brief explicitly preserves this fallback while ignoring only the stale marker. After that marker is ignored, `publish._stack_base_branch` selects the parent's branch, which Do and drift use. The verifier instead falls through directly to the brief's ordinary base at `target/template/src/pdca_harness/gates.py:574`. A dependent patch can consequently fail to apply during verification, or be tested against a tree lacking its prerequisite. The normal `none` flow's dependency refusal does not discharge the explicitly preserved behavior outside that flow.

I extended the supplied marker fixture in a separate reviewer script, without editing target source. Run from the review directory:

```sh
TMPDIR="$PWD/reviewer-evidence/tmp" PYTHONDONTWRITEBYTECODE=1 \
  python3 reviewer-evidence/repro_stacks_on_base.py
```

With production changes stashed, the assertion passes: both bases are `origin/pdca-integration/main-rold`. With the patch restored, it fails: Do uses `origin/fix/P`, while the verifier exports only `PDCA_BRIEF_BASE=origin/main`. Captured output is in `reviewer-evidence/stacks-on-base.log` and `reviewer-evidence/stacks-on-patched.log`. The shipped test checks Do and drift for this case, but never checks the verifier (`target/template/tests/test_flow_wave_mode_none.py:825`). Preserve the parent fallback in verification under `none` and add the missing base-alignment assertion.

The production-import scanner also passed independently. All frozen gate logs were inspected; none lacks evidence. The target source was restored after both stash comparisons. No target-state staleness was encountered. The available integration document contains only a TODO for additional project-specific human items (`target/template/docs/INTEGRATION.md.jinja:80`).

This review is advisory; deterministic gate results remain as reported above.
<!-- pdca:leaf-complete -->
