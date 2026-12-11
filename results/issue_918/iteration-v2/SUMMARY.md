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

Review #918 — prevent either pre-Do command-sizer pass from leaving untrusted bundle evidence or passing a rejected verdict on to the builder.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable boundary: both model passes run before Do, only their verdict is permitted, and a finding must stop the builder without advancing bundle state (`brief.md:13`, `brief.md:29`, `template/src/pdca_harness/driver.py:56`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the real driver read the planted set as `COMPLETE` instead of leaving the bundle `PLANNED` (`template/tests/test_sizer_provenance.py:216`). |
| C3 Change | PASS | The change stays on the two command-sizer paths, before builder dispatch, and does not change the stub, add a model-controlled state transition, or alter publish authority (`template/src/pdca_harness/leaves.py:2356`, `template/src/pdca_harness/leaves.py:2371`, `template/src/pdca_harness/leaves.py:2531`). |
| C4 Verification (red→green) | PASS | The same 16-test module produced 17 assertion failures, including subtests, with the fix stashed and passed all 16 after restoration. The frozen run agrees (`template/tests/test_sizer_provenance.py:216`, `gate-logs/C4-verify.log:244`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Refuse before dispatch when the bundle itself became unwritable and scrub known new owned paths when only listing fails — the first case launched the builder and the second left a removable owned file unnamed (`template/src/pdca_harness/leaves.py:2608`, `template/src/pdca_harness/leaves.py:2640`, `brief.md:43`). |
| T1 Structure | PASS | The tests use a real command and driver dispatch with real local Git history, and fake only the builder output and unrelated host check for the normal cases. The no-finding controls distinguish cleanup from an unconditional refusal (`template/tests/test_sizer_provenance.py:124`, `template/tests/test_sizer_provenance.py:177`, `template/tests/test_sizer_provenance.py:448`). |
| T2 Shape | PASS | Docs lint, the 76-page render and site link audit, and the workflow's relative-link and ADR checks passed independently (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | NEEDS-HUMAN | Confirm clean render and offline runs on the publish host — the frozen runs failed the interactive publisher `PATH` assertion, while the review host hit a sandbox-copy trust failure also seen on base (`gate-logs/T3-suite.log:2118`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive T4 audit is required at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Keep a verdict from a refused pass ineligible even when removal fails and its cache key matches — the next-beat test covers only a cache miss, and the cache hit returns before the refusal check (`template/src/pdca_harness/leaves.py:2366`, `template/src/pdca_harness/leaves.py:2645`, `template/tests/test_sizer_provenance.py:313`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether refusing Do and requiring operator repair when evidence cannot be restored is sufficient for the deployed sizer — the audit covers this bundle after the pass and does not confine the leaf (`docs/04-do.md:904`, `docs/04-do.md:911`). |

- **C5 and T5 spot checks.** A real command sizer changed only the bundle mode. On this unprivileged host, the driver called the fake builder once before raising `PermissionError`, with the bundle still `PLANNED`. In a separate permission check, listing failed but the exact-path rename of the new `notes.json` succeeded after the audit left it in place. A cache-hit unit probe returned a matching residual record without calling the pass that checks for a stuck verdict. The production-import scan passed independently and agrees with `gate-logs/C5-prod-path.log:10`.
- **Prior art.** Checked merged history at the reviewed base and all 12 closed-unmerged PR file lists by `docs/04-do.md`, `template/src/pdca_harness/leaves.py`, and `template/tests/test_sizer_provenance.py`. Five rejected PRs touched those paths, but none implemented the sizer audit. The merged provenance work covered the builder (`template/src/pdca_harness/leaves.py:3306`).
- **T3 evidence.** The offline and rendered driver suites each executed 3,794 tests and each had one failure, the same `bwrap` trust assertion reproduced with the patch stashed. The frozen publisher `PATH` failure did not reproduce here. This disposable checkout has no prior-release tag, so the five update-compat passes are established by the frozen run, not the local root run (`gate-logs/T3-suite.log:67`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 918 / sizer-writes-before-do-hold

Two lenses: correctness bugs the patch introduces, and reuse or simplification. Every line cited is from the patched target at `$PDCA_TARGET`.

## Correctness

- NEEDS-HUMAN [impl] — **A sizer can still change a Plan-owned entry by making `sizing.json` a link to it (P2).** `_sizer_audited` leaves every entry named `sizing.json` out of the listing and the audit, whatever kind of entry it is (`template/src/pdca_harness/leaves.py:105-106`). `_after_sizer` never checks that file either (`leaves.py:177-182`). Then `run_sizer` reads the verdict through it (`_read_sizing`, `leaves.py:2307-2320`) and `_stamp` writes back through it with a plain `write_text` (`leaves.py:2495`), which follows a link of either kind.
  - **Reproduced** with the patch's own `_Case` fixture (probe script in this sandbox, `probe/probe_hardlink.py`). The bundle holds `notes.json` = `{"keep": "me"}`. The sizer script is `ln notes.json sizing.json`, or `ln -s notes.json sizing.json`.
    - In both cases there was no refusal and the builder was launched (1 call); the bundle reads BUILT.
    - `notes.json` was rewritten by the driver as `{"keep": "me", "brief_sha": "…"}`.
  - This is Success-criterion case (b), "rewrites `notes.json`", reached by another route. It also breaks the Invariant ("may leave the bundle changed only in … `sizing.json`"). The same route works against `plan-advisory-cleared.json` or any other JSON-object entry in the bundle.
  - **Suggested fix:** in `_after_sizer`, count a `sizing.json` that is not a regular, single-link file (`os.lstat`: `S_ISREG` and `st_nlink == 1`) as a finding.
  - Defence in depth: have `_stamp` write to a temp file and `os.replace` it in, so the driver never writes through a name the leaf made.
  - Add a cell for the hard-link case and one for the symlink case.
- **Minor, no action needed: one more step now sits outside the advisory `try`.** `_sizer_prompt(d, cfg)` now runs before the `try` (`leaves.py:70`); before the patch it ran inside the `try`, as an argument to `_invoke`. An exception there would now abort the beat instead of falling back to the structural estimate. In practice `_pointer_clause` / `_artifact_path` already catch `OSError` (`leaves.py:2479`), and `_sizer_key` reads `brief.md` earlier. So I found no way to reach this today.

## Reuse and simplification

- **P3, optional: `_sizer_audit` is a third copy of the audit logic.** It (`leaves.py:134-163`) restates most of `_audit_bundle` / `_audit_known` (`leaves.py:3306-3341`): planted vs changed, the snapshot moved into planted, Do paths, and the close-marker fallback when the bundle can't be listed. The differences are real: Do-owned top-level entries are audited too, and nothing is left in place for Check. Still, a later fix to one copy (for example the close-marker or snapshot rules) can easily miss the others. A shared core with an `include_do` / `held=()` switch would keep the three in step. This is not a blocker.
- **P3, optional: the "put back" wording names a different leaf than the other messages.** `_put_back_said(hold, who="sizer")` (`leaves.py:195`) hard-codes `"sizer"`, while `_take_hold(..., who=label)` (`leaves.py:126`) and the refusal text use `label`. So on the escalated pass, one line says both "sizer (escalated)" and "the sizer". Passing `label` would make them match.

## Checked and found sound

- Every path out of `_sizer_pass` runs the audit:
  - a clean exit;
  - an `Exception` with no finding, which stays advisory;
  - an `Exception` after planting, where the refusal wins;
  - an interrupt, which is cleaned up and named, and then re-raised.
- A verdict from a pass that left a finding is removed and never stamped, because `DoRefused` propagates before `_stamp`. So (e) holds.
- A rubric snapshot the sizer removed counts as `hold.lost`, so the builder is refused. That settles the iteration-1 carry-forward.
- `_refuse_unreadable` now names the leaf it was about to start (`leaves.py:231-243`).
- The tests cover the plant-then-fail cell (`template/tests/test_sizer_provenance.py:223-229`), which the carry-forward asked for.
- T3: the two failures in the log are `test_render_then_slice` and the publisher-environment test (`gate-logs/T3-suite.log:83`, `:2107`, `:5914`). Neither touches the sizer path. The earlier round already recorded both as reproducing on base.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Refuse before dispatch when the bundle itself became unwritable and scrub known new owned paths when only listing fails — the first case launched the builder and the second left a removable owned file unnamed (`template/src/pdca_harness/leaves.py:2608`, `template/src/pdca_harness/leaves.py:2640`, `brief.md:43`).
- [ ] T3 Runtime — Confirm clean render and offline runs on the publish host — the frozen runs failed the interactive publisher `PATH` assertion, while the review host hit a sandbox-copy trust failure also seen on base (`gate-logs/T3-suite.log:2118`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`).
- [ ] T5 Judgment — Keep a verdict from a refused pass ineligible even when removal fails and its cache key matches — the next-beat test covers only a cache miss, and the cache hit returns before the refusal check (`template/src/pdca_harness/leaves.py:2366`, `template/src/pdca_harness/leaves.py:2645`, `template/tests/test_sizer_provenance.py:313`).
- [ ] Validation — fitness-to-purpose — Decide whether refusing Do and requiring operator repair when evidence cannot be restored is sufficient for the deployed sizer — the audit covers this bundle after the pass and does not confine the leaf (`docs/04-do.md:904`, `docs/04-do.md:911`).
- [ ] **A sizer can still change a Plan-owned entry by making `sizing.json` a link to it (P2).** `_sizer_audited` leaves every entry named `sizing.json` out of the listing and the audit, whatever kind of entry it is (`template/src/pdca_harness/leaves.py:105-106`). `_after_sizer` never checks that file either (`leaves.py:177-182`). Then `run_sizer` reads the verdict through it (`_read_sizing`, `leaves.py:2307-2320`) and `_stamp` writes back through it with a plain `write_text` (`leaves.py:2495`), which follows a link of either kind.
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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Refuse before dispatch when the bundle itself became unwritable and scrub known new owned paths when only listing fails — the first case launched the builder and the second left a removable owned file unnamed (`template/src/pdca_harness/leaves.py:2608`, `template/src/pdca_harness/leaves.py:2640`, `brief.md:43`).; T3 Runtime — Confirm clean render and offline runs on the publish host — the frozen runs failed the interactive publisher `PATH` assertion, while the review host hit a sandbox-copy trust failure also seen on base (`gate-logs/T3-suite.log:2118`, `gate-logs/T3-suite.log:5925`, `template/tests/test_leaf_sandbox_install.py:1299`).; T5 Judgment — Keep a verdict from a refused pass ineligible even when removal fails and its cache key matches — the next-beat test covers only a cache miss, and the cache hit returns before the refusal check (`template/src/pdca_harness/leaves.py:2366`, `template/src/pdca_harness/leaves.py:2645`, `template/tests/test_sizer_provenance.py:313`).; **A sizer can still change a Plan-owned entry by making `sizing.json` a link to it (P2).** `_sizer_audited` leaves every entry named `sizing.json` out of the listing and the audit, whatever kind of entry it is (`template/src/pdca_harness/leaves.py:105-106`). `_after_sizer` never checks that file either (`leaves.py:177-182`). Then `run_sizer` reads the verdict through it (`_read_sizing`, `leaves.py:2307-2320`) and `_stamp` writes back through it with a plain `write_text` (`leaves.py:2495`), which follows a link of either kind.. Deferred, not addressed here: 4 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
