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

Review of #918 — prevent the command-mode sizer and its escalation from leaving bundle evidence that can be mistaken for valid Do, Check, or sign-off output.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by actual changed path and confirm ordering with #1066/#1089 — the brief records a closed-PR search for `leaves.py`, but its explicit merged path searches cover `driver.py` and `plan_policy.py`, and the one-commit target cannot settle overlap (`brief.md:26`, `brief.md:54`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the real command sizer left the fixture reading `COMPLETE` rather than `PLANNED`, confirming this is a false-completion defect even though Do is refused (`template/tests/test_sizer_provenance.py:254`, `review-red.log:367`). |
| C3 Change | PASS | The first and escalated passes are both audited before Do dispatch, including on leaf failure, with the cache key and out-of-scope leaves unchanged (`template/src/pdca_harness/leaves.py:2378`, `template/src/pdca_harness/leaves.py:2549`). |
| C4 Verification (red→green) | PASS | Independently reran the new module with production stashed and restored: 34 failing cases or subcases on base and all 27 tests passing with the fix, consistent with the frozen C4 log (`template/tests/test_sizer_provenance.py:218`, `gate-logs/C4-verify.log:10`, `gate-logs/C4-verify.log:692`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep an undiscarded verdict ineligible after filesystem access returns — the same surviving stamp becomes reusable as soon as permissions are restored, so the next Do can skip the audited sizer (`template/src/pdca_harness/leaves.py:2374`, `template/src/pdca_harness/leaves.py:2733`, `template/src/pdca_harness/leaves.py:2780`). |
| T1 Structure | PASS | The driver still decides whether Do starts from filesystem ownership and the existing refusal path, without delegating state or acceptance to the sizer (`template/src/pdca_harness/driver.py:56`, `template/src/pdca_harness/leaves.py:2801`, `template/src/pdca_harness/leaves.py:2878`). |
| T2 Shape | PASS | The updated Do documentation passed local lint, a 76-page render and link audit, and the base-tree docs and ADR scanners, consistent with both frozen docs gates (`docs/04-do.md:891`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | NEEDS-HUMAN | Confirm a clean full run on the publish host — the frozen suites hit a publisher `PATH` mismatch and both local suites hit an installed-`bwrap` trust failure reproduced on base (`gate-logs/T3-suite.log:2118`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `review-runtime-base.log:77`). |
| T4 Contribution | N/A | `pr-description.md` and `commit-msg.txt` are drafted after Check and get their substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Exempt only the actual verdict entry — on this case-sensitive filesystem a distinct `SIZING.JSON` is driver-owned but is excluded from the audit and does not resolve as `sizing.json` (`template/src/pdca_harness/state.py:293`, `template/src/pdca_harness/leaves.py:2593`, `review-names.log:1`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether an exit-time audit with manual repair when cleanup is denied is sufficient for the deployed command sizer — it prevents Do in the affected beat but cannot guarantee recovery of everything the leaf changed (`docs/04-do.md:903`, `template/src/pdca_harness/leaves.py:2858`). |

Evidence notes

- The target is the matching disposable snapshot of `7bd3061`. I checked the restored tree against `patch.diff`. The new module imports the shipped `pdca_harness` and drives `driver.advance`; its sizer is a real subprocess and the downstream builder is faked for the core reproduction (`template/tests/test_sizer_provenance.py:38`, `template/tests/test_sizer_provenance.py:186`, `template/tests/test_sizer_provenance.py:214`, `gate-logs/C5-prod-path.log:10`). The brief identifies no external dependency for C4.
- The permission check used an ordinary stamped fixture. Discard returned `kept`, reuse was false while read-only, and reuse became true with the stamp still present after restoring access (`review-cache.log:3`). The current recovery test tries again while the bundle is still unwritable, then restores write access without another attempt (`template/tests/test_sizer_provenance.py:459`).
- The local offline and Copier-rendered suites each ran 3,805 driver tests and failed only the installed sandbox-copy trust assertion (`review-driver-suite.log:8245`, `review-root-copier.log:2034`). The frozen log shows five update-compat cases passing, while the tagless review snapshot could not exercise release-update compatibility (`gate-logs/T3-suite.log:67`, `tests/test_update_compat.py:247`). The local publisher assertion passed on both base and head.
- The path-based history command against the supplied target returned only the squashed base for the existing changed files. It has no remote or closed PR file lists. The Plan record is evidence the listed searches ran, but it does not independently confirm merged and closed/rejected coverage for `template/src/pdca_harness/leaves.py`, `docs/04-do.md`, and the new test path (`brief.md:54`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 918 / sizer-writes-before-do-hold (iteration 4)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I read `patch.diff`, `brief.md`, `check-gates.json` and `gate-logs/`. Every line reference is to the patched tree at `$PDCA_TARGET`.

**Correctness: I found no new P1 or P2 defects.** I traced each path of the new sizer provenance code:

- **Pass outcomes.** `_sizer_pass` handles a clean exit, an `Exception` and a `BaseException` (`template/src/pdca_harness/leaves.py:2519-2562`).
- **Pre-launch hold.** `_sizer_hold` refuses before spawning when the bundle cannot be listed, cannot be written to, or has an unreadable entry (Do's own paths included).
- **Audit.** I checked `_sizer_audit` for planted, changed, went and unseen entries, and for an unlisted bundle.
- **Verdict discard.** `_discard_verdict` / `_empty_in_place` open with `O_NOFOLLOW`, match the inode, and require `nlink == 1`.
- **Stamp.** `_stamp` writes to a temp file and renames it into place, so it never writes through a link (`:2491-2516`).
- **Cache.** The cache only reuses a verdict that passes `_verdict_reusable` (`:2374`, `:2726`).

All four implementation findings carried forward from round 3 are handled:

- An unreadable Do-owned test path is refused before launch (`:2625`, using `_unreadable(before, [])`).
- A verdict that cannot be looked up is reported as `"unseen"`, never as discarded (`:2763-2780`).
- A Do-owned path the sizer deleted is reported as "went" and does not trigger the "Do NOT trust" warning.
- A rubric snapshot the sizer removed is refused without the "Do NOT trust" warning.

The tests cover each of these, plus the advisory-failure branch (`FORGE; exit 3`). The only caller of `run_sizer` that spawns a model is `plan_policy.py:164`, and only when `before_do` is true. The Check-time path uses `current_sizing` and is unaffected.

**T3 gate.** Both legs of the advisory T3 failure are the same failures seen in earlier rounds, and neither touches the sizer:

- The root-suite leg is `test_render_and_run.test_render_then_slice`, where the leaf exited on a transient `overloaded_error 529` (`gate-logs/T3-suite.log:83-95`).
- The driver-suite leg is the interactive publisher `PATH` assertion in `test_leaf_workspace_admission` (`gate-logs/T3-suite.log:2107`, `:5914`).

None of the failures is in `test_sizer_provenance` or `test_sizing`.

## Findings

- NEEDS-HUMAN [human] — **(P3, reuse/composition) A second audit routine alongside the builder's.** The brief's "Citations expected" says: "apply the provenance rule the builder already has, don't invent a second one". The patch reuses the builder's primitives (`_fingerprint`, `_take_hold` / `_Hold.settle`, `_scrub_planted`, `_put_back_said`, `_refuse`). The comparison itself, though, is a new `_sizer_audit` (`template/src/pdca_harness/leaves.py:2666-2713`) with its own `_named_owned` fallback for an unlisted bundle (`:2649`). It sits beside the builder's `_audit_bundle` / `_audit_known` (`:3509`, `:3531`), and the two rules now differ:
  - The sizer audit compares Do-owned paths and takes them out; the builder's leaves them to Do.
  - When the bundle cannot be listed, the sizer audit looks for every fully spelled-out owned name; the builder's looks only for the close marker.
  - It adds a "can no longer be looked up" category (`_there`) that the builder path lacks.

  Each difference has a reason the comments give: the sizer may write nothing but `sizing.json`. But a future fix to one audit will not reach the other. Someone needs to decide whether to accept the parallel routine, or to fold the sizer case into `_audit_bundle` / `_audit_known` behind a parameter. A follow-up issue would cover it. It is not build work for this round.
- **(P3, efficiency; follow-up issue at most)** Every sizer pass that misses the cache does a lot of reading. It fingerprints every owned top-level entry, including all `iteration-v*` archives and `sources/`, and reads their bytes into memory through `_take_hold` (`template/src/pdca_harness/leaves.py:2615-2626`). After the pass it fingerprints all of them again (`:2696-2698`). With an escalation this happens twice per beat. The builder's hold does the same work, so this follows existing design rather than adding a new cost class. It only matters on bundles with many archived iterations.

Neither lens turned up anything else.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art by actual changed path and confirm ordering with #1066/#1089 — the brief records a closed-PR search for `leaves.py`, but its explicit merged path searches cover `driver.py` and `plan_policy.py`, and the one-commit target cannot settle overlap (`brief.md:26`, `brief.md:54`).
- [ ] C5 Causal adequacy — Keep an undiscarded verdict ineligible after filesystem access returns — the same surviving stamp becomes reusable as soon as permissions are restored, so the next Do can skip the audited sizer (`template/src/pdca_harness/leaves.py:2374`, `template/src/pdca_harness/leaves.py:2733`, `template/src/pdca_harness/leaves.py:2780`).
- [ ] T3 Runtime — Confirm a clean full run on the publish host — the frozen suites hit a publisher `PATH` mismatch and both local suites hit an installed-`bwrap` trust failure reproduced on base (`gate-logs/T3-suite.log:2118`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`, `review-runtime-base.log:77`).
- [ ] T5 Judgment — Exempt only the actual verdict entry — on this case-sensitive filesystem a distinct `SIZING.JSON` is driver-owned but is excluded from the audit and does not resolve as `sizing.json` (`template/src/pdca_harness/state.py:293`, `template/src/pdca_harness/leaves.py:2593`, `review-names.log:1`).
- [ ] Validation — fitness-to-purpose — Decide whether an exit-time audit with manual repair when cleanup is denied is sufficient for the deployed command sizer — it prevents Do in the affected beat but cannot guarantee recovery of everything the leaf changed (`docs/04-do.md:903`, `template/src/pdca_harness/leaves.py:2858`).
- [ ] **(P3, reuse/composition) A second audit routine alongside the builder's.** The brief's "Citations expected" says: "apply the provenance rule the builder already has, don't invent a second one". The patch reuses the builder's primitives (`_fingerprint`, `_take_hold` / `_Hold.settle`, `_scrub_planted`, `_put_back_said`, `_refuse`). The comparison itself, though, is a new `_sizer_audit` (`template/src/pdca_harness/leaves.py:2666-2713`) with its own `_named_owned` fallback for an unlisted bundle (`:2649`). It sits beside the builder's `_audit_bundle` / `_audit_known` (`:3509`, `:3531`), and the two rules now differ:
- [ ] **The second beat after a hold is not specified or tested.** The brief needs to say whether the sizer's own `sizing.json` from a pass that planted files is kept. Today `_stamp` writes it with the brief's digest (`leaves.py:2484-2498`). On the next `driver.advance`, `run_sizer` finds a matching digest and returns the cached verdict without starting the sizer (`leaves.py:2366-2369`). The builder then starts, and the verdict from the leaf that just planted forged files becomes the stored band. If the brief instead means "discard the verdict", then a sizer that plants every time keeps the bundle PLANNED every beat with no end condition. Cases (a), (b) and (d) each check only one beat ("in that beat"). The brief should state which outcome is intended and add a cell for the second `advance`: does Do proceed, and with which `sizing.json`?
- [ ] **The brief doesn't say how the beat stops, and its own rules conflict.** For (a) the bundle must stay PLANNED and "the builder is not launched in that beat". But `_sizer_pass` is documented as "Never raises … ADVISORY means advisory" (`leaves.py:2502-2506`). Its only route back to the driver is the `reasons` list, where only `plan_policy.blocking` reasons stop the beat (`driver.py:64-68`, which raises `PolicyHold`). The brief doesn't choose between a blocking `PolicyHold` reason, a `DoRefused`, or something new. That choice changes what `flow` / `pdca run` do next, which none of the cells check.
- [ ] **"one stderr line names each removed file" in (a) can be read two ways.** It could mean one line per file, or one line that names all of them. The builder's equivalent, `_after_builder_line` (`leaves.py:3914`), produces a single line. The brief says to reuse that machinery ("don't invent a second one"), so the criterion should say "one line naming all three". Otherwise Check can't decide whether a single combined line passes.
- [ ] **Some citations are off. They don't change the plan, but Do is told to cite `path:line`.**
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Confirm the remaining upstream overlap before landing. The five acceptance cases are falsifiable and Plan recorded source-path checks of merged and closed work, but the one-commit target cannot settle current overlap with #1066/#1089 (`brief.md:13`, `brief.md:26`, `brief.md:54`).
- [ ] C1 Spec — Confirm that upstream and rejected work did not already settle this fix. The acceptance cases distinguish forged completion from a valid sizing pass, and the affected-path history and closed-PR scan found builder provenance but no equivalent sizer audit (`brief.md:13`, `brief.md:54`, `review-prior-art.log:51`).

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
- Iteration delta (if iterating): Human: size is not a concern (production delta ~30 KB, threshold for worry is 150K) — do NOT re-plan/split; keep this slice and rebuild. The core fix (forged COMPLETE via the sizer) is proven (C2/C4 pass). Rebuild to close the two remaining implementation findings: - C5: a verdict that could not be discarded (bundle unwritable during the pass) must stay ineligible for reuse after write access returns — today the surviving stamp becomes reusable and the next Do skips the audited sizer (leaves.py:2374, :2733, :2780). Add a cell that restores access and advances again. - T5: exempt only the exact `sizing.json` entry from the audit — a distinct `SIZING.JSON` (case-sensitive FS) is currently excluded from the audit without resolving as the verdict (state.py:293, leaves.py:2593). Add a cell for it. T3 failures (API overload 529, publisher PATH, bwrap trust) are known and unrelated — not build work.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
