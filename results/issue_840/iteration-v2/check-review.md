Review #840: add opt-in, bounded merge-mode review-remark rounds that rebuild on the PR head, require human acceptance, append the delta, and answer addressed threads before retrying merge.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The acceptance criteria distinguish addressed, declined and human-held threads, define the pinned build base, and keep the feature off by default; brief.md:7, brief.md:10, target/template/src/pdca_harness/config.py:403. |
| C2 Reproduction (red pre-fix) | PASS | The enhancement is falsifiable: stashing production changes leaves all 21 tests runnable and produces 15 assertion failures, including no round build; review-red.log:424, target/template/tests/test_merge_remark_round.py:478. |
| C3 Change | PASS | The changed configuration, base resolution, archive lifecycle, publication and thread handling serve the specified round lifecycle; target/template/src/pdca_harness/flow.py:3562, target/template/src/pdca_harness/worktree.py:98, target/template/src/pdca_harness/publish.py:602. |
| C4 Verification (red→green) | PASS | Independently restored the patch after the red run and passed all 21 tests; this confirms the asserted offline gate, with the additional recovery defect recorded separately below; review-red.log:426, review-green.log:3, gate-logs/C4-verify.log:443. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make reply recovery idempotent when local persistence fails after a successful remote reply — the independent probe posts twice to T1 on retry, violating the once-only contract; target/template/src/pdca_harness/merge.py:887, review-reply-fault.log:5. |
| T1 Structure | PASS | Control flow and eligibility remain deterministic, and the persistent round budget is separate from attempt-specific responses; target/template/src/pdca_harness/state.py:193, target/template/src/pdca_harness/state.py:219, target/template/src/pdca_harness/merge.py:794. |
| T2 Shape | PASS | Independent docs lint, 70-page site rendering, internal-link audit and whitespace checks passed; frozen docs and host-CI logs agree; target/docs/07-crosscutting.md:1095, gate-logs/T2-docs.log:11, gate-logs/host-ci-docs.log:14. |
| T3 Runtime | PASS | Independent driver suite passed 3,022 tests and root suite passed 47 tests; local update compatibility lacks release tags, while frozen evidence shows the five update tests and all 52 root tests passing; review-driver-suite.log, review-root-suite.log, gate-logs/T3-suite.log:67, gate-logs/T3-suite.log:83. |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check; the frozen row explicitly defers its substantive audit to the mandatory publish-time gate; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm overlap with merged history and closed/rejected work by affected path — the search covered all 12 paths but found only one synthetic base commit, no remotes, and no supplied closed/rejected-work evidence; review-prior-art.log:14, review-prior-art.log:16, review-prior-art.log:20. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the default-off feature is fit to ship before real-PR validation — actual GitHub mutation authorization and host review policy were not exercised, so verification rests on stubbed GraphQL and local Git; target/template/tests/test_merge_remark_round.py:187, target/template/src/pdca_harness/config.py:403, brief.md:27. |

**P2 — A successful reply followed by a failed record write is duplicated on retry.** At `target/template/src/pdca_harness/merge.py:887`, the remote reply succeeds before `replied:<sha>` is saved at line 891. If that save raises, the disk record still says `open`. The next merge-mode flow run sends the same reply again, then resolves and merges. This contradicts the stated recovery guarantee at `target/docs/07-crosscutting.md:1125` and the persistence discipline at `target/AGENTS.md:82`.

I exercised the real flow using the supplied test fixture and its existing `_fail_once` helper, failing only the first `remark-round.json` write containing `replied:`. The observed output is in `review-reply-fault.log`:

```text
FIRST reply calls: 1
FIRST saved status: open
FIRST merged: False
RERUN reply calls: 2
RERUN resolve calls: 1
RERUN merged: True
```

Reproduce from this review directory:

```bash
TMPDIR="$PWD/review-tmp" PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="$PWD/target/template/src" python3 review-reply-fault.py
```

Persist enough intent to reconcile an uncertain reply against the host before retrying, or stop automatic retries of that uncertain operation. Add a regression covering a successful reply followed by a failed local save; the existing failed-resolve test covers a later failure, after the reply status was already recorded (`target/template/tests/test_merge_remark_round.py:709`).

The other supplied regressions passed, including a human finding cited only by location, diff-body text impersonating a file header, quoted filenames, and recovery of a pushed commit whose publication record failed. The production-import scanner also confirmed that the added test imports `pdca_harness` (`target/template/tests/test_merge_remark_round.py:51`; gate-logs/C5-prod-path.log:10). No capability-probe symptom guard was introduced.

For live validation, use a disposable repository with two dependent bundles P and D, set `[driver].wave_mode = "merge"` and `remark_rounds = 1`, and run `pdca flow P D`. While P's initial PR awaits host checks, add review threads on two files. At the round's sign-off, confirm no round commit or reply has reached the PR; after accepting, confirm one appended commit, a reply naming its SHA and resolution for the addressed thread, and no reply or resolution for the declined thread. Confirm the remaining thread blocks the merge until its reviewer resolves it. This requires the human-controlled repository and credentials; the offline fixture supplies neither real authorization nor host-policy evidence.

The target patch was restored after the stash-based red run. The root rerun used the installed Copier interpreter; update compatibility could not be repeated against this history-limited snapshot, so that portion is supported by the frozen gate log rather than claimed as independently rerun. All actual gate rows have readable logs; T4's deferred result is not an unresolved failure. This report is advisory and makes no accept decision.

<!-- pdca:leaf-complete -->
