Review #919: quarantine new evidence planted by the Do builder so later beats and human sign-off cannot be skipped.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief makes ownership, clean-build compatibility, and persistent fail-closed recovery falsifiable, with pre-existing-file restoration explicitly deferred (brief.md:3, brief.md:6). |
| C2 Reproduction (red pre-fix) | PASS | Independent stash/revert reproduced 24 assertion failures across 33 tests, including forged COMPLETE instead of BUILT, without import errors (target/template/tests/test_evidence_provenance.py:386; reviewer-evidence/red.log:225). |
| C3 Change | NEEDS-HUMAN | Decide whether to relax the fail-closed scope through Plan — the patch adds an unwritable-bundle residual absent from the accepted residuals, permitting forged completion after recovery fails (target/docs/04-do.md:412; brief.md:7). |
| C4 Verification (red→green) | PASS | Independently stashed all production changes while retaining the exact test bytes, restored the patch, and reproduced 24 failures → all 33 passing; this verifies the asserted tests, with the uncovered case recorded under C5 (reviewer-evidence/red.log:225; reviewer-evidence/green.log:3). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Repair persistent refusal when permission recovery fails — a read-only bundle plus simulated chmod denial leaves state COMPLETE and the next run also returns COMPLETE, bypassing Check despite EvidenceHold (target/template/src/pdca_harness/provenance.py:278; target/template/src/pdca_harness/provenance.py:283; reviewer-evidence/readonly-hold.log:2). |
| T1 Structure | PASS | Ownership and quarantine remain deterministic driver responsibilities, with one reusable quarantine module and a bounded assembly hook; no model gains transition authority (target/template/src/pdca_harness/driver.py:82; target/template/src/pdca_harness/assemble.py:474). |
| T2 Shape | PASS | Independent whitespace check, docs lint, 71-page render/link audit, and production-import scanner passed; frozen docs and host-parity logs corroborate those checks (reviewer-evidence/docs-render.log:4; reviewer-evidence/production-path.log:3; gate-logs/host-ci-docs.log:11). |
| T3 Runtime | PASS | Independently reran 2,988 driver tests successfully, with two skips; the frozen log shows all 52 root tests passed, while local root reproduction lacks importable Copier (reviewer-evidence/driver-suite.log:1983; gate-logs/T3-suite.log:83; reviewer-evidence/root-suite.log:6). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the deferred gate explicitly owes their substantive audit to publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm affected-path merged history and closed/rejected prior work — this target contains one synthetic base commit and no remotes, so the brief's prior-art conclusion cannot be independently settled from the supplied history (reviewer-evidence/prior-art.log:3; brief.md:41). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the ownership boundary and accepted residuals provide sufficient sign-off integrity after C5 is resolved, and whether to accept ADR-0022's proposed supersession (brief.md:7; target/docs/design/adr/0022-evidence-written-by-its-owning-beat.md:4). |

**P2 — Failed permission restoration leaves forged completion effective.** A builder writes `patch.diff`, passing `check-gates.json`, and an accepted `SUMMARY.md`, then makes its bundle directory mode 0555. When the required permission-restoration operation raises, quarantine cannot move the plants. `_hold` also cannot unlink `patch.diff` or create `EVIDENCE_HOLD`, but merely records those failures in its diagnostic (target/template/src/pdca_harness/provenance.py:275). The hold predicate therefore remains false, the state reader trusts the forged summary (target/template/src/pdca_harness/state.py:465), and `run_issue` returns COMPLETE without dispatching another beat (target/template/src/pdca_harness/driver.py:204). The diagnostic incorrectly says the bundle “is held.”

I reproduced this on the sandbox's non-root user using a real read-only bundle and a mocked chmod error, without modifying production or tests. The existing chmod-failure test makes only `gate-logs/` read-only, leaving the bundle writable, so it misses this combination (target/template/tests/test_evidence_provenance.py:713). Preserve a persistent refusal through this failure and add a regression covering both immediate state and a subsequent run. Treating it as a new residual instead requires an explicit scope decision; documentation alone does not satisfy brief.md:3.

Reproduce from this review directory:

```sh
TMPDIR="$PWD/reviewer-evidence/tmp" PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH=target/template/src:target/template/tests \
  python3 reviewer-evidence/reproduce_readonly_hold.py
```

Observed output, also saved in reviewer-evidence/readonly-hold.log:1:

```text
first advance raised: EvidenceHold
state after failed sweep: COMPLETE
hold marker exists: False
subsequent run_issue result: COMPLETE
```

All frozen gate logs were read. Instance-scoped wrappers were adjudicated from their captured output and their available underlying checks were rerun. Local root-suite execution returned 77 because this interpreter cannot import Copier; that is a local toolchain limitation, not a patch defect or a claim that rendering/update compatibility was independently reproduced. The frozen root-suite log shows that coverage actually executed. The target patch was restored after the red leg; no source fixes were made.

<!-- pdca:leaf-complete -->
