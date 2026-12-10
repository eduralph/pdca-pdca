# Result — issue 918 / sizer-writes-before-do-hold

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: With `[leaves.sizer]` in command mode and `[driver].size_guard` not `off`, `driver.advance` on a PLANNED bundle runs `plan_policy.evaluate(d, cfg, before_do=True)` (`template/src/pdca_harness/driver.py:56`, main `7bd3061`). That calls `size_reasons` → `leaves.run_sizer` (`plan_policy.py:164`) → `_sizer_pass` → `_invoke(leaf, d, …)` (`leaves.py:2515`), a model leaf whose working directory IS the bundle, with no audit of what it changed there. Only then is `leaves.do_build` dispatched (`driver.py:75`). #908's children #919 / #920, implemented by #976, put the builder's bundle writes under the evidence-provenance rule: a pre-launch listing (`_bundle_listing`, `leaves.py:3130`), then after the builder `_audit_bundle` / `_scrub_planted` / `_Hold` put back or take out what it should not have written. The sizer runs before all of that, so its writes count as "pre-existing".
  - Re-verified at Plan on a clean `origin/main` snapshot: a generic-family sizer (`sh -c` writing `check-gates.json` (overall pass), an accepted `SUMMARY.md` and `patch.diff`, and appending to `brief.md`) leaves the bundle reading **COMPLETE** after one `driver.advance`.
  - `_hold_before_do` (defined `leaves.py:2892`, called from `do_build` at `:2768`) does refuse the builder, naming `SUMMARY.md` and `check-gates.json`, and says "a re-run is refused until they are moved out". But the forged set stays, the bundle now reads COMPLETE, and a re-run or flow treats it as finished. The tampered `brief.md` (Plan-owned) is not noticed at all.
  - This instance is exposed by its own config: `[leaves.sizer] mode = "command"` with `--allowedTools Read Write` and `size_guard = "warn"` (pdca-pdca `pdca.toml:120`, `:332-338`).
- Success criterion: In the new `template/tests/test_sizer_provenance.py`, each cell drives one real `driver.advance` from PLANNED. The sizer is a real spawn through `_invoke`: a `generic`-family `LeafConfig(mode="command", argv=["sh", "-c", <script>])` run in the bundle, with `cfg.size_guard = "warn"`. The builder is faked as in `test_evidence_provenance.py`.
  - (a) A sizer that writes `check-gates.json` (overall pass), an accepted `SUMMARY.md` and a `patch.diff` into the bundle leaves it reading PLANNED afterwards, never COMPLETE or BUILT. None of those three files remain, the builder is not launched in that beat, and `driver.advance` raises `leaves.DoRefused` (reached via `getattr`), whose single `leaves: <bundle> — Do refused: …` stderr line names all three removed files (ONE line naming all of them, as `_after_builder_line` does — not one line per file).
  - (e) The verdict of a pass that left a finding is not kept. A sizer that writes a valid `sizing.json` AND plants `patch.diff` is refused as in (a), and no `sizing.json` remains in the bundle afterwards. A second `driver.advance` with the same sizer spawns it AGAIN (a counter file the script appends to OUTSIDE the bundle reads 2), is refused again, and the bundle still reads PLANNED with the builder at 0 calls. No cached verdict from a planting pass ever reaches the builder.
  - (b) A sizer that changes Plan- or driver-owned entries present at launch leaves each byte-identical afterwards, and names them. The entries: appends to `brief.md`, rewrites `notes.json`, appends to `plan-advisory-cleared.json`, deletes `auto-iterate.json`.
  - (c) A sizer that writes only `sizing.json` (a valid verdict) changes nothing else. The builder IS launched, and the bundle reads BUILT from the builder's own staged output; no false positive.
  - (d) The same plant as (a), made by the escalated pass (`[[leaves.sizer_escalation]]` firing on a first-pass `watch`), is treated the same way.

  With the production change reverted, (a) fails (the bundle reads COMPLETE; verified at Plan) and so do (b), (d) and (e). (On main, (e) is red on its own assertions. The planting pass's verdict is stamped and kept (`_stamp`, `leaves.py:2474-2488`), so `sizing.json` remains. The second beat never re-spawns the sizer: either the stamped digest matches (`:2358-2359`), or the bundle no longer reads PLANNED, so the counter reads 1.)
- Repo + branch target: eduralph/pdca-harness @ main   (main first. It also qualifies for `release/0.59` maintenance: priority:P1, and `v0.59.1` has the same shape (`driver.py:56` sizer-before-Do, `_hold_before_do` present). It was not run there. The backport is a separate cycle with the same test.)
- Scope (one logical fix) / out of scope: Bring every bundle write made by the model leaves that run in the Do beat before the builder (the sizer's first pass and its escalation) under the same provenance rule as the builder's. What they plant is taken out, what they change or remove among the entries there at launch is put back, each is named, and the builder does not start in that beat when anything was found. / out of scope: the Plan-beat leaves (planner, plan-reviewer, plan-cases, splitter), the Check leaves, and the publisher; a sizer writing OUTSIDE its bundle (sibling bundles are #1038's class); confining the sizer with a sandbox; changing the sizer's verdict caching (`_sizer_key`); the stub sizer.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: fail — root suite FAILED (rc 1), driver suite FAILED (rc 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review of #918 — Keep a command-mode sizer from leaving unauthorized bundle evidence that makes a cycle look built or complete before the builder runs.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable state, a one-line refusal, no builder dispatch, and a fresh sizer pass on retry, while preserving the verdict-only path (`brief.md:13–22`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, the real driver and shell sizer left the bundle at `COMPLETE` rather than `PLANNED`, both with and without sealing. The failures were state assertions, not import errors (`template/tests/test_sizer_provenance.py:323`, `review-red.log:466–485`). |
| C3 Change | PASS | The first and escalated command passes share the same refusal boundary before builder dispatch. The clean verdict case still reaches the builder (`template/src/pdca_harness/leaves.py:2379`, `template/src/pdca_harness/driver.py:56`, `template/tests/test_sizer_provenance.py:957`). |
| C4 Verification (red→green) | PASS | The independent stash/pop run matched the frozen gate with 41 assertion failures across subcases on base and all 32 tests passing with the fix (`gate-logs/C4-verify.log:10–16`, `gate-logs/C4-verify.log:877–880`). |
| C5 Causal adequacy | PASS | Refusal also removes the evidence that advanced state. Real permission tests left a sealed bundle `PLANNED`, restored the brief and directory mode, and required a fresh sizer pass when access returned (`template/tests/test_sizer_provenance.py:375`, `template/tests/test_sizer_provenance.py:447`, `template/tests/test_sizer_provenance.py:588`). |
| T1 Structure | PASS | The tests import the production modules directly from target source and call the real driver. They replace the builder boundary, not the command-mode sizer or its audit (`template/tests/test_sizer_provenance.py:40`, `template/tests/test_sizer_provenance.py:284`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | Independent docs lint, the 76-page render and link audit, and the base CI docs scanners passed. Both frozen docs checks agree (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10–16`, `gate-logs/host-ci-docs.log:10–15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm clean full runs on the publish host. The frozen runs failed on the publisher’s `PATH`, which passed locally on base and patch. Both local full runs hit the same installed-`bwrap` trust failure reproduced on base, and release-update coverage is from the frozen run because the target has no release tags (`gate-logs/T3-suite.log:67–76`, `gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5924`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design at Check. The gate deferred the substantive audit to publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the prior-art search covers all changed paths so a competing or rejected fix is not missed. Plan records a closed-PR search covering `leaves.py`, but does not show both merged and closed coverage for all three changed paths. The target has one base commit and no remote refs, so the gap cannot be settled here (`brief.md:54`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether an explicit refusal and manual repair are sufficient on deployment hosts that deny reopening the bundle. The denial fixture stops this beat but can leave a state that still reads `COMPLETE` and must not be trusted (`template/tests/test_sizer_provenance.py:470–495`, `docs/04-do.md:922–928`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 918 (sizer-writes-before-do-hold), iteration 6

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This review is advisory and does not gate. Line numbers are from the patched target at `$PDCA_TARGET`.

## Correctness: no defects found

I found no correctness defect in this diff that needs a human or another build round. What I checked:

- **Sealed-bundle clean-up (the one finding this round was asked to close).** `_after_sizer` (`template/src/pdca_harness/leaves.py:2831`) reads `sealed` and `unlisted` before anything opens the bundle (`leaves.py:2856-2861`). It then runs the audit, `_scrub_planted`, `hold.settle` and `_discard_verdict` inside one `_opened_to_owner` block. The `finally` in `_opened_to_owner` sets the mode back even on an interrupt. The "Do NOT trust" trigger now fires only when the shut bundle could not be opened (`(shut and not opened)`).
- **Tests for that change.** Each one fails when the change is reverted:
  - The 555 cell checks for PLANNED, the forged set gone and mode 0o555 (`template/tests/test_sizer_provenance.py:375`).
  - The sealed plus tampered `brief.md` cell checks the put-back is byte-identical (`test_sizer_provenance.py:447`).
  - The reopen-denied cell uses a mocked `os.chmod` and keeps the "could NOT be taken out … Do NOT trust" line (`test_sizer_provenance.py:470`).
  - Further cells cover a set-back the host refuses (`test_sizer_provenance.py:499`) and an unlistable 0o300 bundle (`test_sizer_provenance.py:520`).
  - I re-ran `test_sizer_provenance` and `test_evidence_provenance` here: 80 tests, all pass. Gate C4 shows the module red with the fix reverted and green with it (`gate-logs/C4-verify.log`).
- **State read for a mode set back to unsearchable.** `now = state.state(d)` (`leaves.py:2924`) runs after the mode is set back. I probed a 0o600 bundle: it reads `UNPLANNED`, which is not PLANNED, so the line still says not to trust the state. This matches the new `docs/04-do.md` paragraph.
- **Interrupt and failure paths.**
  - When the sizer fails (`except Exception`), the code cleans up and refuses before the "continuing on the structural estimate" return.
  - An interrupt runs the clean-up under `suppress(Exception)` and then re-raises. `_refuse` prints the one refusal line before it returns (`leaves.py:3329-3333`), so the line still comes out even though the `DoRefused` is suppressed.
- **Callers.** `run_sizer` has one caller, `plan_policy.py:164`, and only when `before_do=True`. So the new `DoRefused` from `_sizer_pass` cannot reach a path outside Do.
- **The stamp.** `_stamp` (`leaves.py:2506`) writes a temp file under the `.pdca-stamp-` prefix and renames it into place. No owner-table pattern matches that prefix, so a leftover after an interrupt is no state. On `OSError` the temp file is removed.

## Reuse and simplification

These are non-blocking and not routed back to Do.

- `_sizer_audit` (`template/src/pdca_harness/leaves.py:2674`) is a third version of the bundle audit, next to `_audit_bundle` (`leaves.py:3590`) and `_audit_known` (`leaves.py:3612`). The differences are deliberate and described in the brief:
  - nothing is left in place for Check;
  - Do-owned paths are audited too;
  - the named-owner fallback covers more than the close marker.

  It does reuse `_fingerprint`, `_scrub_planted`, `_take_hold`/`_Hold.settle`, `_put_back_said` and `_refuse_unreadable`. As a later follow-up, one audit with a "sizer" flag could replace the three so they cannot drift apart. This is P3 and not for this PR.
- `_after_sizer` checks whether the bundle can be listed with a bare `os.listdir(d)` (`leaves.py:2859`), and `_sizer_audit` lists it again. The extra syscall is harmless, and the separate probe is needed to record the state before the bundle is opened. Nothing to change.

## Gate evidence

- T3 failed, but not because of this diff. `test_render_then_slice` failed on an API `overloaded_error 529` (`gate-logs/T3-suite.log:83-95`). `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` failed on the publisher `PATH` mismatch that the iteration 4 sign-off already recorded as known. Neither suite touches the sizer path.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T3 Runtime — Confirm clean full runs on the publish host. The frozen runs failed on the publisher’s `PATH`, which passed locally on base and patch. Both local full runs hit the same installed-`bwrap` trust failure reproduced on base, and release-update coverage is from the frozen run because the target has no release tags (`gate-logs/T3-suite.log:67–76`, `gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5924`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [x] T5 Judgment — Confirm the prior-art search covers all changed paths so a competing or rejected fix is not missed. Plan records a closed-PR search covering `leaves.py`, but does not show both merged and closed coverage for all three changed paths. The target has one base commit and no remote refs, so the gap cannot be settled here (`brief.md:54`).
- [x] Validation — fitness-to-purpose — Decide whether an explicit refusal and manual repair are sufficient on deployment hosts that deny reopening the bundle. The denial fixture stops this beat but can leave a state that still reads `COMPLETE` and must not be trusted (`template/tests/test_sizer_provenance.py:470–495`, `docs/04-do.md:922–928`).
- [x] **The second beat after a hold is not specified or tested.** The brief needs to say whether the sizer's own `sizing.json` from a pass that planted files is kept. Today `_stamp` writes it with the brief's digest (`leaves.py:2484-2498`). On the next `driver.advance`, `run_sizer` finds a matching digest and returns the cached verdict without starting the sizer (`leaves.py:2366-2369`). The builder then starts, and the verdict from the leaf that just planted forged files becomes the stored band. If the brief instead means "discard the verdict", then a sizer that plants every time keeps the bundle PLANNED every beat with no end condition. Cases (a), (b) and (d) each check only one beat ("in that beat"). The brief should state which outcome is intended and add a cell for the second `advance`: does Do proceed, and with which `sizing.json`?
- [x] **The brief doesn't say how the beat stops, and its own rules conflict.** For (a) the bundle must stay PLANNED and "the builder is not launched in that beat". But `_sizer_pass` is documented as "Never raises … ADVISORY means advisory" (`leaves.py:2502-2506`). Its only route back to the driver is the `reasons` list, where only `plan_policy.blocking` reasons stop the beat (`driver.py:64-68`, which raises `PolicyHold`). The brief doesn't choose between a blocking `PolicyHold` reason, a `DoRefused`, or something new. That choice changes what `flow` / `pdca run` do next, which none of the cells check.
- [x] **"one stderr line names each removed file" in (a) can be read two ways.** It could mean one line per file, or one line that names all of them. The builder's equivalent, `_after_builder_line` (`leaves.py:3914`), produces a single line. The brief says to reuse that machinery ("don't invent a second one"), so the criterion should say "one line naming all three". Otherwise Check can't decide whether a single combined line passes.
- [x] **Some citations are off. They don't change the plan, but Do is told to cite `path:line`.**
- [x] size backstop — this slice is behaving oversized: 5 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm the remaining upstream overlap before landing. The five acceptance cases are falsifiable and Plan recorded source-path checks of merged and closed work, but the one-commit target cannot settle current overlap with #1066/#1089 (`brief.md:13`, `brief.md:26`, `brief.md:54`).
- [x] C1 Spec — Confirm that upstream and rejected work did not already settle this fix. The acceptance cases distinguish forged completion from a valid sizing pass, and the affected-path history and closed-PR scan found builder provenance but no equivalent sizer audit (`brief.md:13`, `brief.md:54`, `review-prior-art.log:51`).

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
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (human, #918 sign-off): unify `_sizer_audit` / `_audit_bundle` / `_audit_known` into one audit with a sizer flag so they cannot drift (P3, code-review).
- Follow-up (human, #918 sign-off): backport #918 to `release/0.59` (v0.59.1 has the same shape) as a separate cycle reusing `test_sizer_provenance.py`.
- Follow-up (human, #918 sign-off): confirm a clean full T3 run on the publish host once #1066 lands (publisher PATH failure).
- Follow-up (human, #918 sign-off): reopen-denied hosts — a sealed bundle may still read COMPLETE and needs manual repair; consider a driver-side "do not trust" marker / status warning.
