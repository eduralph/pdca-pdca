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

Issue #918 prevents the command sizer and its escalation from leaving unauthorized bundle evidence or starting a builder after such a write.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that upstream and rejected work did not already settle this fix. The acceptance cases distinguish forged completion from a valid sizing pass, and the affected-path history and closed-PR scan found builder provenance but no equivalent sizer audit (`brief.md:13`, `brief.md:54`, `review-prior-art.log:51`). |
| C2 Reproduction (red pre-fix) | PASS | With the production change stashed, the real command-sizer test made the base bundle read `COMPLETE`. This was an assertion failure, not a load error (`template/tests/test_sizer_provenance.py:233`, `review-red.log:298`). |
| C3 Change | PASS | The change is scoped to the paid pre-Do passes and applies the same refusal to escalation. It does not introduce a new policy hold or change entry into the stub or size-guard-off paths (`template/src/pdca_harness/leaves.py:2359`, `template/src/pdca_harness/leaves.py:2377`, `template/src/pdca_harness/plan_policy.py:147`). |
| C4 Verification (red→green) | PASS | All 21 tests ran on both legs locally, with 27 failed assertions on base and none after restoring the patch. The production-import scanner also passed (`review-red.log:532`, `review-green.log:24`, `gate-logs/C4-verify.log:514`, `gate-logs/C5-prod-path.log:10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Refuse when a Do-owned test path cannot be audited — the launch check accepted a permission-denied path as `?`, and two unknown fingerprints compare equal, so the builder can start without knowing whether its evidence changed (`template/src/pdca_harness/leaves.py:2619`, `template/src/pdca_harness/leaves.py:2663`, `template/src/pdca_harness/leaves.py:3777`, `review-readability.log:2`). |
| T1 Structure | PASS | Shared ownership, hold and cleanup keep the sizer and builder under one evidence rule. The driver still decides whether Do starts before dispatching the builder (`template/src/pdca_harness/leaves.py:2620`, `template/src/pdca_harness/leaves.py:2745`, `template/src/pdca_harness/driver.py:56`). |
| T2 Shape | PASS | The new Do guidance passed local lint, a 76-page render and link audit, and the host workflow’s link and ADR checkers. Both frozen docs checks agree (`docs/04-do.md:891`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | NEEDS-HUMAN | Confirm clean render and offline runs on the publish host. The frozen runs failed on the publisher’s `PATH`, while both local runs hit an installed-`bwrap` trust failure also seen on base. This snapshot has no release tags, so update compatibility rests on the frozen run (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:247`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check. The substantive T4 audit is required at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Treat an inaccessible verdict as unresolved and ineligible for reuse — a permission-denied lookup returned the discard-success result even though the file survived, so the refusal can tell an operator it was discarded when it was not (`template/src/pdca_harness/leaves.py:2725`, `template/src/pdca_harness/leaves.py:2775`, `review-discard.log:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether detection and repair within one bundle are sufficient for the deployed sizer — when cleanup cannot finish, the operator has to repair and recheck the bundle before trusting an apparent completion (`docs/04-do.md:906`, `template/src/pdca_harness/leaves.py:2781`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 918 / sizer-writes-before-do-hold

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All line numbers refer to the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **A Do-owned path that was there at launch and that the sizer deleted is reported as "could NOT be put back", and the bundle is marked untrusted (P3).**
  - **Where:** `template/src/pdca_harness/leaves.py:2617-2623`, in `_sizer_audit`.
  - **What happens:** an entry of `before` that is gone after the pass (`there` is False) and was not absent at launch goes to `changed`, even when it is a Do path (`_left_to_do`). An example is the brief's test path, such as `tests/test_x.py`. `_take_hold` never holds Do paths (`leaves.py:3693`), so `_Hold.settle` files the entry under `lost` (`leaves.py:3714-3730`). `_put_back_said` then prints "could NOT be put back: put those right by hand now", and `_after_sizer` adds "Do NOT trust that state" (`leaves.py:2737-2738`).
  - **Why it matters:** the builder's rule never counts a missing Do path as changed (`_audit_bundle`, `leaves.py:3444`: `not _left_to_do(n, owned)`). Do rebuilds those files anyway. The behaviour fails closed, which is correct, but the wording is wrong and diverges from the peer rule. It is rare in practice, because a PLANNED bundle seldom holds a test path at launch.
  - **Suggested fix:** for `_left_to_do(n, owned)` entries that are now gone, report them as "removed by the {label}" (they are still a finding) instead of sending them through `settle`. Add a test cell: a test file in the bundle at launch, plus a sizer that runs `rm`.
- `template/src/pdca_harness/leaves.py:2510-2515` (`_sizer_pass`, the `except BaseException` arm): `contextlib.suppress(Exception)` swallows the `DoRefused` that `_after_sizer` raises. The refusal line is still printed by `_refuse` (`leaves.py:3165`), and the original interrupt goes on. `test_a_sizer_stopped_after_planting…` (`template/tests/test_sizer_provenance.py:249`) pins this. The design is fine; no action needed.
- `template/src/pdca_harness/leaves.py:2493-2508` (`_stamp`): writing to a temp file and renaming it over `sizing.json` is correct. `.pdca-stamp-*` matches no `state.EVIDENCE_OWNERS` pattern (`state.py:228-281`), so a temp file left behind after a crash is not state. This is the same approach `_REMOVING_PREFIX` already uses (`leaves.py:3125`). No finding.
- **Reuse:** the patch reuses the builder's own machinery rather than a second copy of it: `_fingerprint`, `_take_hold`/`_Hold.settle`, `_scrub_planted`, `_put_back_said`, `_refuse` and `_left_to_do`/`_is_snapshot`. `_sizer_audit` (`leaves.py:2596-2624`) does partly repeat `_audit_bundle`/`_audit_known` (`leaves.py:3424-3469`), but the rules really do differ (no `held` set; Do paths and `sizing.json` handled differently). Merging them would make the builder's path harder to follow, so I am not raising it. **Efficiency:** `_sizer_hold` reads every held entry into memory, `iteration-v*` archives included, once per pass, so twice when an escalation runs. This happens only when the cache misses, and the builder's hold does the same work, so it is acceptable.
- **Gate evidence:**
  - **T3** (`gate-logs/T3-suite.log`): 3 failures across the two suites — `test_render_then_slice` (`:83`, a leaf `overloaded_error 529`) and `PublisherLeafEnvironment…interactive=True` (`:2106`, `:5914`). These are the infra and publisher-`PATH` failures the carry-forward already confirmed on base (`gate-logs/T3-suite.log:2117`, `:5925`). No test in `test_sizer_provenance` or any sizer suite fails. Nothing here was introduced by this diff.
  - **C4** (`gate-logs/C4-verify.log`): red before the fix, green after. That log's "FAILED (failures=27)" is the red leg; its last line is the PASS verdict.

The diff is otherwise clean on both lenses. I found no correctness bug that would change the outcome of a refusal, a put-back or the cache.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm that upstream and rejected work did not already settle this fix. The acceptance cases distinguish forged completion from a valid sizing pass, and the affected-path history and closed-PR scan found builder provenance but no equivalent sizer audit (`brief.md:13`, `brief.md:54`, `review-prior-art.log:51`).
- [ ] C5 Causal adequacy — Refuse when a Do-owned test path cannot be audited — the launch check accepted a permission-denied path as `?`, and two unknown fingerprints compare equal, so the builder can start without knowing whether its evidence changed (`template/src/pdca_harness/leaves.py:2619`, `template/src/pdca_harness/leaves.py:2663`, `template/src/pdca_harness/leaves.py:3777`, `review-readability.log:2`).
- [ ] T3 Runtime — Confirm clean render and offline runs on the publish host. The frozen runs failed on the publisher’s `PATH`, while both local runs hit an installed-`bwrap` trust failure also seen on base. This snapshot has no release tags, so update compatibility rests on the frozen run (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:247`).
- [ ] T5 Judgment — Treat an inaccessible verdict as unresolved and ineligible for reuse — a permission-denied lookup returned the discard-success result even though the file survived, so the refusal can tell an operator it was discarded when it was not (`template/src/pdca_harness/leaves.py:2725`, `template/src/pdca_harness/leaves.py:2775`, `review-discard.log:1`).
- [ ] Validation — fitness-to-purpose — Decide whether detection and repair within one bundle are sufficient for the deployed sizer — when cleanup cannot finish, the operator has to repair and recheck the bundle before trusting an apparent completion (`docs/04-do.md:906`, `template/src/pdca_harness/leaves.py:2781`).
- [ ] **A Do-owned path that was there at launch and that the sizer deleted is reported as "could NOT be put back", and the bundle is marked untrusted (P3).**
- [ ] **The second beat after a hold is not specified or tested.** The brief needs to say whether the sizer's own `sizing.json` from a pass that planted files is kept. Today `_stamp` writes it with the brief's digest (`leaves.py:2484-2498`). On the next `driver.advance`, `run_sizer` finds a matching digest and returns the cached verdict without starting the sizer (`leaves.py:2366-2369`). The builder then starts, and the verdict from the leaf that just planted forged files becomes the stored band. If the brief instead means "discard the verdict", then a sizer that plants every time keeps the bundle PLANNED every beat with no end condition. Cases (a), (b) and (d) each check only one beat ("in that beat"). The brief should state which outcome is intended and add a cell for the second `advance`: does Do proceed, and with which `sizing.json`?
- [ ] **The brief doesn't say how the beat stops, and its own rules conflict.** For (a) the bundle must stay PLANNED and "the builder is not launched in that beat". But `_sizer_pass` is documented as "Never raises … ADVISORY means advisory" (`leaves.py:2502-2506`). Its only route back to the driver is the `reasons` list, where only `plan_policy.blocking` reasons stop the beat (`driver.py:64-68`, which raises `PolicyHold`). The brief doesn't choose between a blocking `PolicyHold` reason, a `DoRefused`, or something new. That choice changes what `flow` / `pdca run` do next, which none of the cells check.
- [ ] **"one stderr line names each removed file" in (a) can be read two ways.** It could mean one line per file, or one line that names all of them. The builder's equivalent, `_after_builder_line` (`leaves.py:3914`), produces a single line. The brief says to reuse that machinery ("don't invent a second one"), so the criterion should say "one line naming all three". Otherwise Check can't decide whether a single combined line passes.
- [ ] **Some citations are off. They don't change the plan, but Do is told to cite `path:line`.**
- [ ] C1 Spec — Confirm the remaining upstream overlap before landing. The five acceptance cases are falsifiable and Plan recorded source-path checks of merged and closed work, but the one-commit target cannot settle current overlap with #1066/#1089 (`brief.md:13`, `brief.md:26`, `brief.md:54`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — Refuse when a Do-owned test path cannot be audited — the launch check accepted a permission-denied path as `?`, and two unknown fingerprints compare equal, so the builder can start without knowing whether its evidence changed (`template/src/pdca_harness/leaves.py:2619`, `template/src/pdca_harness/leaves.py:2663`, `template/src/pdca_harness/leaves.py:3777`, `review-readability.log:2`).; T3 Runtime — Confirm clean render and offline runs on the publish host. The frozen runs failed on the publisher’s `PATH`, while both local runs hit an installed-`bwrap` trust failure also seen on base. This snapshot has no release tags, so update compatibility rests on the frozen run (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2117`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:247`).; T5 Judgment — Treat an inaccessible verdict as unresolved and ineligible for reuse — a permission-denied lookup returned the discard-success result even though the file survived, so the refusal can tell an operator it was discarded when it was not (`template/src/pdca_harness/leaves.py:2725`, `template/src/pdca_harness/leaves.py:2775`, `review-discard.log:1`).; **A Do-owned path that was there at launch and that the sizer deleted is reported as "could NOT be put back", and the bundle is marked untrusted (P3).**. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
