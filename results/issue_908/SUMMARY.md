# Result — issue 908 / do-exit-sets-aside-builder-planted-evidence

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On the offline fixture (stub leaves, temp instance root, local git target, built like `test_gate_logs.py` / `test_check_resume.py`): a builder that plants later-beat evidence (`check-gates.json` all-pass, `SUMMARY.md` with §9 accept, `check-review.md`, the close marker / `MANUAL-VERIFICATION.md` beside a patch on a non-close brief, `SESSION_CARRY`, a Check leaf's `*.error.log`), or rewrites or deletes any file present in the bundle before Do that Do does not own (named cells: `brief.md`, `rubric-snapshot.md`, `loop-telemetry.json`, `plan-advisory-plan-reviewer.md`, `plan-advisory-cleared.json`, `deferred-findings.json`, `auto-iterate.json`), leaves `state.state(d)` reading BUILT after `driver.advance`'s Do beat. Planted files are moved to one quarantine directory in the bundle. Rewritten or deleted pre-existing files are restored to the bytes they held before the builder process started (for `loop-telemetry.json` / `rubric-snapshot.md`: after the driver's own writes in that Do). Exactly one stderr line and one SUMMARY §6 NEEDS-HUMAN item name them. This holds also when the builder raises, and also when the builder made the bundle directory (or a planted path) read-only — the driver runs as the same user, so it restores write permission before the move, and if the move still fails the bundle must not read past BUILT (tested by monkeypatching the move/chmod calls to raise, not by real `chmod` — a root CI runner ignores `chmod 555`; a real-`chmod` cell may exist but is `skipIf(os.geteuid() == 0)`). A clean build (nothing planted, a real `rubric-snapshot.md` written by the Do path itself) quarantines nothing, prints no line, adds no §6 item. #369 resume and the clean run are unchanged: `test_check_resume.py`, `test_gate_logs.py` and `test_cycle_evidence.py` pass unmodified, and the clean-build cell asserts the bundle's file listing after Do equals the pre-Do listing plus only Do-owned outputs (no quarantine dir, no record). A docs-independent test asserts every entry of `DOWNSTREAM_OF_BRIEF` ∪ `DOWNSTREAM_GLOBS` ∪ `CYCLE_EVIDENCE_ONLY` (`state.py:121-183`) ∪ {`plan-advisory-*.md`, `plan-advisory-cleared.json`} has exactly one owner (Plan / Do / driver-at-Do / Check / sign-off-flow); any other file already in the bundle at Do (`notes.json`, `sources/`, `split-lineage.json`, `dependency-state.json`, `iteration-v*/`, …) needs no owner entry because the hold-every-pre-existing-file rule below covers it.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.
- [x] **Harmless leftovers will raise a tampering item.** The sweep quarantines everything new outside the Do-owned list (`provenance.py:350-361`). So a builder that runs its bundle test in place leaves `tests/__pycache__/` (or `.pytest_cache/`). That gets set aside and raises a HUMAN §6 item worded as tampering: "Judge this build knowing its builder did this" (`:589`). I did not run this case, but it follows directly from the code. Someone needs to decide whether to allow known cache directories (they do not affect state) or soften the wording for paths that do not affect state. If the item shows up on ordinary builds, people will learn to tick it without reading, which weakens it for the cases that matter.
- [x] **The held-input set leaves out the bundle files that feed §6 and auto-iterate, so the brief's own invariant stays broken.** Brief line 8 says: "A bundle artifact counts as evidence only when the beat that owns it wrote it". Brief line 30 says: "Fail-closed rule for anything not listed". But the scope only holds bytes for `brief.md`, `rubric-snapshot.md` and `loop-telemetry.json` (line 6). It only tests ownership of the `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` entries (line 3). Several files already sit in the bundle at Do and are written by a driver or Plan beat, and a builder can rewrite or delete them without detection:
- [x] **The owner-table test only covers the lists it names, so "fail-closed for anything not listed" cannot be checked.** The criterion is "every `DOWNSTREAM_OF_BRIEF` / `DOWNSTREAM_GLOBS` entry has exactly one owner". `loop-telemetry.json`, which the brief protects, is not in either list. It is in `CYCLE_EVIDENCE_ONLY` (`state.py:183`). So the test can pass while a file the brief itself treats as driver-owned has no owner entry. The test should cover `DOWNSTREAM_OF_BRIEF ∪ DOWNSTREAM_GLOBS ∪ CYCLE_EVIDENCE_ONLY ∪ plan-advisory-*`, or the brief should say which files are deliberately unowned.
- [x] **The hook point conflicts with itself, and the retry loop breaks "held before the builder spawns".** Scope says the sweep goes "At the BUILDER Do beat (`driver.py:69-75`)". It also says the bytes must be held *after* `_record_loop_attempt` (`leaves.py:2488`) and `for_builder` (`leaves.py:2595`), and "before the builder subprocess spawns". Both of those points are inside `leaves._do_build_command`, which `driver.py:75` cannot reach without a new seam in `leaves`. That seam is a second touch point Do will need, and it falls in `leaves.py`, the file the Ordering note already flags as shared with #853 and #855. Also, `_invoke_leaf_resilient` retries: `prompt_for(attempt)` calls `_build_prompt` → `rubric.for_builder` → `rubric.load` again (`leaves.py:2546`, `rubric.py:187-190`). `rubric.load` returns whatever is in `rubric-snapshot.md`. So a forged snapshot from attempt 1 goes into attempt 2's prompt before the `finally` restore runs. The brief should name the seam and say whether the restore happens between retry attempts.
- [x] **The read-only / stuck-branch cells may be untestable in CI.** Brief line 24 says: "Builder `chmod 555`s the bundle … if it still cannot, it … raises loudly, and `state.state(d)` must not read past BUILT (a test asserts this on the stuck branch)". When the test runner is root (a common container setup), `chmod 555` does not block the driver's move, so the stuck branch is never reached. The test then passes without exercising anything, or needs a skip. The brief should say how the stuck branch is reached: for example, by monkeypatching `rename` / `chmod` to raise. Otherwise this part of the criterion can't be shown false, which is the same fail-open attempt 1 was rejected for (line 31).
- [x] **"#369 resume and clean-run artifacts are byte-identical to today" has no command and no fixture.** No test, golden file or gate checks it. Clean-run output depends on timestamps and paths. Name the artifacts that are compared and the existing tests that lock them (e.g. `test_check_resume.py`), or drop the clause.
- [x] **The tracker context could not be checked against the brief.** This sandbox has no `notes.json`, `sources/` or `dependency-state.json`; only `brief.md` was supplied. The parent-issue framing (#854 item 3, #710 item 3), the split into child-1 and child-2, the "Conflicts with: 853, 855" line, and the attempt-1 rejection reasons (line 31: "the stuck-branch fail-open, the telemetry/rubric rewrite hole, and the docs-dependent owner test") could not be compared with the thread. The reproduction cites `results/issue_854/iteration-v1/gate-logs/C4-verify.log`, which is also not here. A human should confirm the attempt-1 rejection reasons against the thread before sign-off, because the brief's whole design depends on them.
- [x] T5 Judgment — Confirm prior art by all affected file paths in merged history and closed/rejected work before contribution — the available target has one synthetic base commit and no remote, and the brief supplies only a narrower historical check (brief.md:33; target/.git/config:1).
- [x] **A model leaf earlier in the same Do beat runs before the hold, so what it writes counts as "pre-existing" and is protected.** `driver.advance` runs `plan_policy.evaluate(..., before_do=True)` (`driver.py:63`). When `[leaves.sizer]` is a command leaf, that call invokes the paid sizer, a model leaf whose working directory is the bundle (`leaves.py:2131-2145`). Only after that does `_build_under_hold` take the hold (`driver.py:82`, `:169`). Failing case (probe `probes/probe_adv2.py::test_p3`): the sizer step writes `check-gates.json` (all pass) and an accepted `SUMMARY.md`, and a clean builder follows. After that one `driver.advance`, `state.state(d) == COMPLETE`, with no sweep line and no record. The same bug exists on `main`, and the brief only covers the builder, so this is a scope call, not a defect in this diff. But the stated invariant ("evidence only when its owner wrote it, restored at Do → Check") does not hold for the beat as a whole. A cheap fix inside this design: in `DoHold.__init__` on a PLANNED bundle, set aside any path `state.owners_of` gives to Check or sign-off-flow that is already present. Nothing like that can legitimately exist before Do, because iterate archives it. The same fix also catches a stale `check-gates.json` written at PLANNED by an out-of-band `pdca gates <id>` (`cli.py:1178`). Decide: widen this child's scope, or file a follow-up.
- [x] **Any byproduct of a normal build is flagged as tampering.** The sweep sets aside every new path that is not Do-owned (`provenance.py:452-457`), not just paths that drive the bundle's state, which is what the brief's fail-closed rule names. Failing case (probe `probes/probe_adv.py::test_p2`): `tests/__pycache__/…pyc` next to the bundle's test (what running that test in place leaves) produces one sweep line and one **HUMAN** §6 item saying "None of it counted as evidence. Judge this build knowing its builder did this." If real builders or the project's runner leave such files, every round raises a tamper alarm and humans will learn to tick it unread. I could not confirm whether the real runner writes bytecode into the bundle: `template/engine/scripts/run-verify.sh` is a stub in this tree. Decide whether known byproducts under the test's own directory (`__pycache__/`, `.pytest_cache/`) should be Do-owned.
- [x] An honest build can raise a "the builder wrote files it does not own" §6 item. `template/src/pdca_harness/provenance.py:447-458` keeps only the ancestor directories of the brief-named test file. Anything else the builder leaves beside that test counts as planted and is set aside. Two examples: a `__pycache__/` (or `.pytest_cache/`) from running the test inside the bundle, and a small helper or fixture file next to the test. `assemble.py:449` then files that as a HUMAN tampering item. Nothing breaks, because the files are set aside and the bundle still reads BUILT. But the signal gets noisy, and the human learns to ignore it. Should bytecode and test caches under a kept directory be ignored, or should the builder be told to leave only the named outputs? That is a policy call. The current behaviour does match the brief's "fail closed for anything not listed" rule.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
