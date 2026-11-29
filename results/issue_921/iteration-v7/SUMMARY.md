# Result — issue 921 / merge-mode-remark-round-open-and-build

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On `StackFoldGit` (`template/tests/test_integrate_stack_bases.py`) with `gh` stubbed (PR state, rollup, 838's `mergeStateStatus` / `reviewThreads` reads, now with `authorAssociation`), builder/reviewer/sign-off leaves stubbed, publisher **not** in stub mode (the merge branch passes `dry_run` when it is, `flow.py:3471`), `wave_mode = "merge"`, run through `flow.flow_ids`, P in a non-final wave (with a dependent Q in a later wave) blocked by collaborator threads T1 (`a.py:12`) and T2 (`b.py:3`) and a non-collaborator thread T9, `remark_rounds = 1`:
  (1) after `merge_wave`'s refusal: `iteration-v1/` holds SUMMARY.md (§9 `accepted`), patch.diff and merge-remarks.json; `remark-round.json` has `rounds: 1`, `pinned_head` = the stubbed PR head, `contribution: ["iteration-v1"]`, T1/T2 `open`, T9 `ignored: non-collaborator`; `brief.md` ends with `## Remark round 1 — carry-forward` naming T1 and T2 with path:line, contains no `## Iteration 1 — carry-forward` block, and T9's body appears nowhere in it; `state.state(P)` is PLANNED; the stub builder is invoked once;
  (2) the builder worktree HEAD is `pinned_head`; the per-fix verifier's env carries `PDCA_BASE=origin/<P's branch>` and that ref resolves to `pinned_head`; with the stub moving the branch tip before Check, the gate fails with "PR head moved" naming both shas; `drift` checks base + `iteration-v1/patch.diff` + `patch.diff` against the target base, and no fetch of the PR branch is recorded;
  (3) P reaches AWAITING_SIGNOFF; SUMMARY.md has the reply-plan section with T1 `addressed` (responses mark T1 addressed, delta touches `a.py`) and T2 `declined`; no `gh pr merge`, no GraphQL mutation and no push is recorded;
  (4) after the stub `accept`: the run exits non-zero with the "round publish not available yet" line naming the PR, Q is not built, and nothing is pushed. A re-run with `remark_rounds = 2`, the stub still reporting T1 and T2 unresolved, and Q in the drive set: no second round opens, no `gh pr merge` is recorded for P, and Q's hold line carries the round line and does not contain `pdca publish`. (In this child a COMPLETE P is never driven again, so the trigger cannot meet P a second time; the "new thread id" rule first becomes reachable once #923 re-runs `merge_wave`, and #923's leg (f) is where it is tested red→green.)
  Legs: (a) `remark_rounds = 0` / unset → the run stops exactly as 838 leaves it (no archive, no builder call); (b) with `remark_rounds = 1` already used → no round, and the stop line contains "remark rounds exhausted" naming the PR and the open threads; (c) a round leaves `auto-iterate.json` absent/unchanged, and `cfg.auto_iterate` off does not prevent it; (d) a §6 row raised this round naming `a.py:12` holds T1 even with `addressed: true`; a carried-over row or the Validation row does not, and a row naming only the basename `a.py` does not; (e) `addressed: true` on T1 with a delta that does not touch `a.py` → `declined`; (f) `threads: []` / `null` → no round; (g) an archive that fails after `patch.diff` moved but before `SUMMARY.md` moved (stubbed) → `patch.diff` is back at the top level, `state.state(P)` is COMPLETE, no `remark-round.json` is written; (h) §6 rows the human cleared before the reopen stay cleared in the round's SUMMARY.md; (i) `remark_rounds` = `1.9`, `"2"`, `-1` and `true` → a `config:` warning and no round; (j) dry run, `--no-publish` and `wave_mode = "stack"` → no round; (k) T4 fails a reply text that breaks its rules; (m) after the round's accept, `pdca publish P` and a re-run's publish loop both refuse with the "round publish not available yet" line, and no push, no `gh pr create` and no branch cut is recorded; (n) P with an earlier rejected `iteration-v1/` (iterated-to-Do before its accept) → the reopen archives to `iteration-v2/`, `contribution` is `["iteration-v2"]`, and `drift` applies only `iteration-v2/patch.diff` + `patch.diff`; (o) the round signed `iterated-to-Do` → a rebuild on `pinned_head`, the rejected delta's archive is not in `contribution`; (p) a stale `merge-remarks.json` with threads on a sibling of the wave, where the wave stops on a different bundle for another reason → no round; a `merge-remarks.json` whose `pr_url` differs from P's `publish.json` → no round; (q) `[driver].worktree = false` → no round, stop line names the setting; (r) the fetch of `origin/<branch>` failing at the reopen → no archive, no round record; (s) T1 marked outdated, and a whole-file thread T5 with `line: null`: both eligible; a §6 row naming `a.py:12` does not hold the whole-file thread; (t) `remark-responses.json` missing → T1 and T2 `declined`; (l) `test_merge.py`, `test_merge_review_remarks.py` and the flow suites stay green, and the root suites (`python3 -m unittest discover -s tests`, needs copier) stay green because `pdca.toml.jinja` changes.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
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
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review stage-one merge-mode remark rounds: reopen an accepted bundle on its PR head, rebuild and present a checked reply plan, while holding publication, merge and dependents.

Source citations are relative to `$PDCA_TARGET` (`target/`). Evidence files are relative to this review directory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The opt-in stage-one boundary and failure behavior are explicit and testable; invalid round counts safely disable reopening rather than enabling it accidentally (`brief.md:5`; `template/src/pdca_harness/config.py:776`). |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the production patch leaves the feature unavailable: 59 tests produce 50 failures and 6 errors, matching the frozen red evidence (`review-red.log:1114`; `template/tests/test_merge_remark_round_open.py:488`). |
| C3 Change | PASS | Reopening is restricted to the stopping bundle and preserves the accepted contribution; publishing a live round is refused before branch mutation (`template/src/pdca_harness/flow.py:3570`; `template/src/pdca_harness/remark_round.py:450`; `template/src/pdca_harness/publish.py:163`). |
| C4 Verification (red→green) | PASS | Stash → red → restore → green reproduced independently: all 59 feature tests pass after restoration, including moved/deleted-head and unresolved-target cases (`review-restored-green.log:3`; `template/tests/test_merge_remark_round_open.py:702`; `template/tests/test_merge_remark_round_open.py:1618`). |
| C5 Causal adequacy | PASS | A changed/unreadable PR head now stops automatic rebuilding, including beside another implementation finding; an unresolved round target cannot silently gate in place; production-path tests cover both causes (`template/src/pdca_harness/gates.py:580`; `template/src/pdca_harness/autoiterate.py:229`; `template/src/pdca_harness/worktree.py:681`). |
| T1 Structure | PASS | Round state survives iteration while attempt responses are archived, and the reopen can restore partial writes/moves; control remains deterministic (`template/src/pdca_harness/state.py:197`; `template/src/pdca_harness/remark_round.py:435`; `template/src/pdca_harness/remark_round.py:477`). |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, six checker tests, 629 relative links and ADR-index checks pass; patch whitespace is clean (`docs/07-crosscutting.md:1117`; `review-host-docs.log:3`; `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Independent driver run passes 3,040 tests (two skips); frozen evidence also shows all 52 root tests passing, including render/update compatibility, whose Copier-dependent cases cannot run in this interpreter (`gate-logs/T3-suite.log:83`; `gate-logs/T3-suite.log:2061`; `review-root-validator.log:65`). |
| T4 Contribution | N/A | Contribution artifacts are absent by design; the frozen row explicitly defers their substantive audit to the mandatory publish check, while round-reply regressions pass (`gate-logs/T4-contribution.log:10`; `template/tests/test_merge_remark_round_open.py:1191`). |
| T5 Judgment | NEEDS-HUMAN | Confirm affected-path prior art in merged history and closed/rejected work — all 22 affected paths were investigated, but this target contains only a synthetic base commit and no remote/history evidence, so duplication or prior rejection cannot be settled (`review-prior-art.log:1`; `review-prior-art.log:24`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the stage-one manual delta handoff and persistent dependent hold meet operator needs — offline tests establish control flow, but cannot decide the usability of manual completion or the deferred round-verifier/recovery policy (`docs/07-crosscutting.md:1154`; `docs/07-crosscutting.md:1169`; `brief.md:62`). |

Independent evidence: `review-red.log`, `review-restored-green.log`, `review-driver-suite.log`, `review-docs.log`, `review-host-docs.log` and `review-prior-art.log`. The feature tests use real local Git with `gh` and model leaves stubbed, as specified. The production-package import scan passes. No load-time capability-probe workaround was found.

The instance-scoped gate wrappers are not supplied here; their frozen logs were read alongside independent equivalent checks. The local root validator explicitly reports missing importable Copier, so its 47-test run with three skips is not claimed as render/update verification; that coverage rests on the frozen 52-test gate output. No stale-target caveat was needed: the restored tree accepts the entire patch in reverse-check mode, and `git diff --check` passes. No production source was edited.

For the fitness decision, the offline scenario can be inspected with `cd target/template && PYTHONPATH=src python3 -m unittest discover -s tests -p test_merge_remark_round_open.py -v`: it checks the reply plan, nonzero round stop, blocked publish and dependent hold. Live-host/manual completion remains a sign-off judgment, not a verified outcome here.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue #921, iteration 7

Scope: the two fixes the iteration-6 sign-off asked for. (1) A failed round PR-head check becomes a HUMAN row and stops auto-iterate. (2) The gate reads (`for_gate`, `rebuild_for_gate`) refuse a live round whose target cannot be resolved. All `path:line` cites are against `$PDCA_TARGET`.

## The evidence

- Could not refute it. The C4 red leg reverts the whole production change (`gate-logs/C4-verify.log:16-17`, almost every test red), so on its own it says nothing about the iteration-7 fixes. I re-ran each fix in a scratch copy. I undid only the `stops_rebuilds` hunks (`template/src/pdca_harness/assemble.py:812-814` and the `eligible` change in `autoiterate.py`) and the two new `_refuse_round_in_place(d, _NO_TARGET)` calls (`template/src/pdca_harness/worktree.py:294`, `:681`). The four new tests then go red for the right reasons:
  - The moved-head and deleted-head tests get 3 round builds instead of 1 (`template/tests/test_merge_remark_round_open.py:702-723`).
  - Both gate reads fail with `WorktreeError not raised` (`template/tests/test_merge_remark_round_open.py:1638-1644`).
  - With the patch, all of them pass.

  The tests drive production code (`flow.flow_ids`, `gates.run_gates_dry`, `worktree.for_gate`, `assemble.collect_needs_human`), not a copy. Their negative asserts match the real text: `"size backstop"` is the prefix of `size_signal.SIZE_ITEM_PREFIX` (`template/src/pdca_harness/size_signal.py:520`).

## The fix

- NEEDS-HUMAN [impl] — Fix (2) brings back the defect fix (1) closed, for the "PR head unreadable" family of failures.
  - **The path.** `_refuse_round_in_place` (`template/src/pdca_harness/worktree.py:681`, `:294`) raises `WorktreeError`. `gates.run` turns that into one synthetic row, `C4 Verification (worktree mismatch)`, with `element="C4"` and no `stops_rebuilds` (`template/src/pdca_harness/gates.py:378-384`). `assemble.py:812` tags that row IMPL, so `autoiterate.eligible` (`template/src/pdca_harness/flow.py:350`) rebuilds. No rebuild can fix it: `worktree.ensure` refuses the same round at `template/src/pdca_harness/worktree.py:414`, so Do fails closed on every pass.
  - **Probe.** Scratch copy, the test file's own fixture, `auto_iterate` on, `max_auto_iters = 3`. After the round's Do, `repo_checkouts["org/repo"]` is pointed at a missing path. Result:
    - `flow: issue_50 — auto-iterate 1/3: rebuilding for 1 implementation-level finding(s)`
    - the round's build is archived to `iteration-v2/` and `auto-iterate.json` is written
    - P is left PLANNED with no `patch.diff`, followed by `build/check failed (WorktreeError: …)` on each later pass

    The human never gets the round's SUMMARY, so they never get the "discontinue it" way out.
  - **Second trigger, same result.** A record with an unusable `pinned_head` makes `_target` return `<no usable pinned_head in remark-round.json>` (`template/src/pdca_harness/worktree.py:138`). `rebuild_for_gate`'s reset then fails (`:310`), and the same IMPL row fires auto-iterate. The HUMAN "names no usable pinned_head" branch of `head_check` (`template/src/pdca_harness/remark_round.py:645-647`) can no longer be reached from `gates.run`, because `for_gate` raises first.
  - **Fix.** When `remark_round.live(bundle)`, mark the synthetic row at `gates.py:378-384` `stops_rebuilds` (or give the round refusals their own HUMAN row). Add a test with auto-iterate on where the target goes missing after the round's Do.
  - **Severity: low.** The checkout has to disappear, or the record go bad, between the round's Do and its Check.
- Note, not tagged: the head-check row takes the C4 row's own `gating` (`template/src/pdca_harness/gates.py:576-579`). If an instance sets its C4 row to `gating = false`, a moved PR head becomes a non-gating fail. `_failed_gating_items` skips it (`template/src/pdca_harness/assemble.py:817`), so it never reaches §6 and never stops auto-iterate. The shipped template keeps C4 gating (`template/pdca.toml.jinja:1051-1053`), so this is an instance choice, not a defect in this diff.

## The verdict

- The `check-gates.json` C4 claim ("red without the fix, green with it") is true but coarse, because it reverts the whole feature. My per-fix re-run backs it up for both iteration-7 items, so I don't count it as unwarranted.
- Things I tried that did not break the fix:
  - **Truncation.** `path_line` is cut at 400 characters (`gates.py:578`). The moved-head line is about 240 characters with SHA-256 commits, so the way out still shows.
  - **Flaky re-run.** The confirm re-run cannot turn a failed head check into a flaky pass, because the head check returns before the confirm step at `gates.py:619`.
  - **Deferral.** The moved-head row cannot be deferred to the ledger while the loop goes on: `flow.py:350-365` stops before `write_decision`.
  - **Ordinary bundles.** They keep their in-place fallback. `_refuse_round_in_place` raises only when `remark_round.live`, and the "ordinary" subtest (`test_merge_remark_round_open.py:1635-1637`) checks this.
  - **Docs.** They no longer say only the size backstop stops the loop (`docs/07-crosscutting.md:519` now says three things do).
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #921 (iteration 7)

Lens: bugs the patch adds, plus reuse / simplification / efficiency. I read the diff
against the patched target and focused on the two iteration-6 fixes (the `stops_rebuilds`
path for a failed PR-head check, and the in-place refusals in `for_gate` /
`rebuild_for_gate`). I also re-checked the earlier carry-forward fixes the diff touches:
the empty-delta merge hold, the rollback, path parsing, and the hold rule. I found no
correctness bug that blocks accept. All gating rows pass (C4, host-ci-docs); T4 is
deferred to publish by design.

## Findings

- `template/src/pdca_harness/gates.py:377-384` (existing code, now reached by the round
  refusals the patch adds at `worktree.py:677`, `:681`, `:294`): a live round that
  `for_gate` refuses (worktree turned off, or the target cannot be resolved) becomes the
  generic `worktree-mismatch` row with `element="C4"` and no `stops_rebuilds`. So
  `assemble._failed_gating_items` (`assemble.py:812`) tags it IMPL, and auto-iterate would
  rebuild for it. That is the same class iteration 6 fixed for the head check. In practice
  it rarely matters: `worktree.ensure` makes the same refusal at Do first
  (`worktree.py:410`, `:414`), so the loop dies at the rebuild's Do. It only shows when the
  condition first appears between Do and Check, or on a standalone re-check. Low
  severity, so not tagged NEEDS-HUMAN. If wanted, the fix is small: when
  `remark_round.live(bundle)`, add `stops_rebuilds=True` to that row.

- `template/src/pdca_harness/gates.py:569-590`: on every base-verifying row of a round
  bundle, the head check runs a network `git fetch` (`remark_round.py:234`). With the
  usual single C4 verifier row this costs one fetch per Check, which is fine. An instance
  with several `verifies_base` rows would fetch once per row. Efficiency note only; no
  change needed now.

- `template/src/pdca_harness/gates.py:569`: `from . import remark_round` runs on every
  `_run_one` call, before the `if`. It is cheap after the first import, so this is style
  only, and it matches the lazy `publish` import below it.

- `template/src/pdca_harness/remark_round.py:826-862`: `record_reply_plan` runs
  `git apply --numstat` twice and rewrites `remark-round.json` on every
  `assemble_summary`, including for threads whose verdict did not change. It is correct
  (atomic write through `_write`, `:170-180`), and SUMMARY assembly is not a hot path. No
  change needed.

Checked and found sound, nothing to file:
- `stops_rebuilds` flows from the gate row (`gates.py:580`) through
  `_failed_gating_items` (`assemble.py:810-815`) to `autoiterate.eligible`
  (`autoiterate.py:230-232`) and the stop line (`flow.py:361`). No other
  `NeedsHumanItem` constructor or `_replace` drops it. Tests at
  `test_merge_remark_round_open.py:702-723` cover moved, deleted, and moved-plus-IMPL heads.
- The new `_refuse_round_in_place` calls in `for_gate` / `rebuild_for_gate`
  (`worktree.py:294`, `:681`) are tested for both readers, plus the ordinary-bundle
  fallback (`test_merge_remark_round_open.py:1618-1654`).
- The live-round check comes before the empty-patch return in `merge._merge_one`
  (`merge.py:791`), `merged.is_merged` (`merged.py:69`), and `merged.merged_into`
  (`merged.py:113`).
- The reopen's snapshot and rollback cover `brief.md` and the record, and catch
  `BaseException` (`remark_round.py:435-487`). The brief is cut back with `os.truncate`,
  so the restore needs no free space.
- Changed paths are read with `git apply --numstat -z` under a ceiling directory, and
  only rename sources (not copy sources) count from the reverse pass
  (`remark_round.py:741-808`).
- The `path:line` hold rule is exact, and whole-file threads are held only by id
  (`remark_round.py:811-823`).

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm affected-path prior art in merged history and closed/rejected work — all 22 affected paths were investigated, but this target contains only a synthetic base commit and no remote/history evidence, so duplication or prior rejection cannot be settled (`review-prior-art.log:1`; `review-prior-art.log:24`).
- [ ] Validation — fitness-to-purpose — Decide whether the stage-one manual delta handoff and persistent dependent hold meet operator needs — offline tests establish control flow, but cannot decide the usability of manual completion or the deferred round-verifier/recovery policy (`docs/07-crosscutting.md:1154`; `docs/07-crosscutting.md:1169`; `brief.md:62`).
- [ ] Fix (2) brings back the defect fix (1) closed, for the "PR head unreadable" family of failures.
- [ ] **No default rule for unlisted cells.** The brief lists cells only: legs (a)–(m), "`threads: []` / `null` → no round", and the failed-archive leg (g). It never states one rule for everything else, such as "any state not listed here → no round, the run stops exactly as 838 leaves it, nothing is archived or written". Several of the unsaid cells below sit after the reopen, where "838's stop" no longer applies, so the rule also has to say what happens once a round exists (hold P at its current state with a named line, and push nothing). Without it, Do invents a policy for each cell below.
- [ ] **"Fresh" `merge-remarks.json` is not defined, and stale files can exist.** The Trigger says "a bundle P of the wave has a fresh `merge-remarks.json`". But `merge_wave` returns on the first failing bundle (`merge.py:171-175`), and the file is only unlinked when *that bundle's* attempt starts (`merge.py:779-780`). So when sibling Q fails first (rollup, base, ready-mark), a later P in the same wave still holds an earlier run's file, and a reading of "any bundle of the wave" would open a round on remarks nobody checked this run. Two things are unsaid: that only the bundle whose `_merge_one` returned the refusal, in this call, counts; and whether the file's `pr_url` must match P's current `publish.json` `pr_url`. The refusal can also come from a CHANGES_REQUESTED review with no threads (`merge.py:679-693`), which writes `threads: []` and so falls under "no round". That is fine, but it should be named, because an approval-only block is the common case.
- [ ] **Thread shapes the eligibility and hold rules do not cover.** `_review_threads` reports an outdated thread with `line` = `originalLine` (`merge.py:617-622`: the line in old code, not in `pinned_head`). A whole-file thread has `line: null`. A deleted author has `author: ""` (`merge.py:576-579`). The brief does not say:
- [ ] **A part-way archive failure is unsaid.** Leg (g) covers "a failed archive (stubbed) → no `remark-round.json`". But `_archive_iteration` moves files one at a time (`driver.py:488-494`). If it dies after `patch.diff` moves but before `SUMMARY.md`, P reads PLANNED (`state.py:360-375`) with no round record. The next run then rebuilds P as an ordinary bundle off the *target base*, not `pinned_head`. That produces a whole patch, and the ordinary publish would push it over the PR, which is exactly what the `publish.py:314-321` refusal exists to prevent, and the refusal keys on the round record that was never written. The brief needs to say what P's state must be after a failed or partial archive, or how the cell is held (for example, refuse the reopen unless every move succeeded, and restore on failure).
- [ ] **Earlier iteration archives break the `drift` rule and the round numbering.** The `drift` line says "target base + `iteration-v*/patch.diff` in order + `patch.diff`". But any accepted bundle that went through iterate-do or iterate-plan before acceptance already holds `iteration-v1/`, `iteration-v2/`, … containing *superseded whole patches* (`driver.py:131-143`, `_next_iteration_no` at `driver.py:361-363`). Stacking those would apply rejected attempts on top of each other. The same applies to an iterate-do *within* a round, which archives a rejected delta. Criterion (1)/(2) only exercises a P with no prior archives ("`iteration-v1/` holds …"). Unsaid:
- [ ] **Sign-off outcomes on a round other than `accept` are unsaid.** `state._OUTCOME_TO_STATE` (`state.py:187-193`) lets the round's SUMMARY be signed `iterated-to-Do`, `iterated-to-Plan` or `discontinued`, and the brief covers only accept (4).
- [ ] **The flow after the re-drive is unsaid.** The brief says P "is re-driven through `_drive_wave` in the same wave iteration" and "stops at AWAITING_SIGNOFF". It does not say what the wave loop does next: break with which line, or call `merge_wave` again, where P (not COMPLETE) returns 0 per `merge.py:769-770` and the loop would go on to later waves. The same gap applies to the wave's other bundles that `merge_wave` never attempted (`merge.py:171-175`): are they merged, left, or named in the stop line? It also applies when the stub sign-off accepts in the same run: does the accept line fire in that run, or only on the next?
- [ ] **The round record's lifetime is unsaid.** Publish refuses "any bundle with a live `remark-round.json`", and the run stops on the accept line. But the record is CYCLE_EVIDENCE_ONLY (`state.py:183`), so `_archive_iteration` never moves it, and nothing in the brief ever makes it not "live". The expected human path is: apply `patch.diff` by hand, resolve the threads, re-run. On that re-run, does the run stop again on the "round publish not available yet" line before `merge_wave`, or go on to merge? If it goes on, the PR merges when ready, but P's #839 marker carries the hash of the *original* patch (`merge.py:825-827`, `merged.py:257`), and `patch.diff` is now the delta. So the pre-wave prerequisite merge (`flow._merge_prereqs`, `flow.py:1639`, `:1722`) no longer recognises P for its dependents in a later run. The brief needs to name what ends a live round in this child, or state that P is held permanently until #922, and what a re-run prints.
- [ ] **PR and branch states after the round opens are only partly covered.** Only "branch tip moved before Check → 'PR head moved'" is specified (criterion (2)). Unsaid:
- [ ] **`remark_rounds` values beyond the two listed.** Leg (i) names `1.9` and `"2"` as config errors. Unsaid:
- [ ] **I could not check the brief against the tracker thread.** The sandbox holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json` (Glob of cwd). So the "Design (binding, from #840)" and "Plan decision 1–4" claims can't be traced to a maintainer comment. The human should confirm at sign-off that the brief matches #921/#840. The base it builds on does exist on main: 838's `MERGE_REMARKS` is at `state.py:156`, `_remarks_block` at `merge.py:639`, and the `threads` list/`null` contract at `merge.py:657-691`. So the missing `Depends on` for 838 is not a phantom prerequisite.
- [ ] **The `drift` rule ("target base + `iteration-v*/patch.diff` in order + `patch.diff`") is wrong whenever P has any non-round iteration.** `_next_iteration_no` counts every `iteration-v*` (`driver.py:361-363`), and ordinary iterate-do/plan archives land in the same namespace (`driver.py:131-143`). If P was iterated-to-Do once before it was accepted, `iteration-v1/patch.diff` is a *rejected* full attempt, and stacking it under the accepted patch is nonsense. The same thing happens when the human iterates-to-Do *inside* the round: the rejected round delta gets archived and would then be applied. The brief needs to say which archives make up the contribution: only the one(s) whose archived SUMMARY §9 reads `accepted`, or ids recorded in `remark-round.json`. Criterion (2) needs a leg where P has a prior rejected iteration. As written, criterion (2) only exercises the case where every archive is a round-opening one.
- [ ] **The `drift` change belongs to the next child (#922).** In this child the round's delta is never pushed: publish refuses (Defect line, leg m). So after an accepted round, P's PR does *not* contain base+v1+delta. A `drift` that checks that stack reports on a contribution that doesn't exist on the host yet, while today's `drift._resolve_base` (`drift.py:49-70`) would at least check what the PR really holds. That is a second logical change with its own test surface (criterion 2, last clause). Unless #840 really pins it to this child, I'd move it to #922, where the delta first reaches the PR.
- [ ] **Leg (4)'s "a re-run opens no second round" can't fail with `remark_rounds = 1`.** The cap alone (leg b) already forbids a second round, so the test passes even if the "same threads" rule is missing. The trigger wording also contradicts itself. It requires an eligible thread "still `open` (not yet recorded in P's round record)", yet the record itself stores recorded threads with `status: "open"` (Reopen bullet). Is "open" the host's unresolved state or the record's status? Fix: run the re-run leg with `remark_rounds = 2`, and say in one phrase that "new" means "id absent from `remark-round.json.threads`".
- [ ] **What a re-run does with an accepted round is unspecified, and today's code would merge the PR without the round's fix.** After the accept, a re-run's publish loop refuses P (leg m). But flow still calls `merge.merge_wave(cfg, complete, …)` unconditionally (`flow.py:3470-3477`). `merge_wave` attempts every bundle and uses `pushed` only to decide marking (`merge.py:171-173`). If the human resolves the threads at the host without hand-applying the delta, the re-run `gh pr merge`s the pre-round head, and the accepted round work is silently dropped. Criterion (4)/(m) asserts "no push, no `gh pr create`" but not "no `gh pr merge`" on the re-run. Either specify that merge_wave refuses a bundle with a live `remark-round.json` whose PR head is still `pinned_head`, or assert the current behaviour on purpose.
- [ ] **The build-base rung is skipped when `[driver].worktree = false`.** Every `_target` caller first returns or yields early on `if not cfg.worktree` (`worktree.py:142`, `:182`, `:356`). Do then edits the primary checkout on the target base, not on `pinned_head`. The resulting `patch.diff` is then a full patch, not "the DELTA against `pinned_head`", while the gate's `PDCA_BASE=origin/<branch>` says otherwise. The worktree setting can be turned off (`config.py:338-341`, `:730`). The brief should either refuse to open a round when worktree isolation is off (and add a leg for it) or say how the rung applies there.
- [ ] **"Through the `_carry_forward_into_brief` channel" doesn't produce the heading the criterion checks for.** That function hard-codes `## Iteration {n} — carry-forward` and appends the §9 sign-off rationale and failing gates (`driver.py:394-411`). Calling it as iterate-do does (`driver.py:134`) would add an `Iteration 1` block about an *accepted* attempt next to the `Remark round 1` block. Criterion (1) requires the brief to *end* with `## Remark round 1 — carry-forward`. The brief should say whether that function is skipped, generalised (heading parameter), or replaced by a sibling writer. Otherwise Do will guess, and the guess is review surface.
- [ ] **Scope is wide for "one logical fix", and the brief admits it (Difficulty: high).** It touches ten modules plus a template and docs: `flow`, `driver`, `state`, `merge`, `worktree`, `gates`, `drift`, `publish`, `config`, the SUMMARY assembly + T4, `pdca.toml.jinja` and `docs/07`. It also carries 13 legs (a–m) on top of four main assertions. The pieces I'd defer first are the `drift` rung (finding above) and the T4 reply-text check (leg k). Replies are not sent until #923, so T4-gating text that this child never uses adds review surface with no observable effect yet.
- [ ] size backstop — this slice is behaving oversized: patch is 240 KB (threshold 125 KB); 6 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] **Once the PR head moves, a round can only be accepted with a red gate or discontinued.** `head_check` fails the verifier with "PR head moved" (`remark_round.py:414`). Nothing in this child updates `pinned_head` again (only `open_round` writes it), and iterate-do rebuilds on the same pinned head by design, so every rebuild fails the same way. With `auto_iterate = true`, the failed C4 is an IMPL item (`assemble.py:801-807`), so auto-iterate spends its whole budget on rebuilds that cannot pass. Common triggers are a collaborator committing a GitHub "suggested change" or a bot pushing to the branch. The failure line doesn't tell the human what to do next.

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
- Iteration delta (if iterating): One small rebuild, fix in place; do not widen scope or rework anything the round-7 review passed. The live-round refusals in worktree.for_gate / rebuild_for_gate (`_refuse_round_in_place`, worktree.py:294, :681; also the unusable-pinned_head path, worktree.py:138 -> :310) surface through gates.run as the generic "C4 Verification (worktree mismatch)" row (gates.py:378-384) with no stops_rebuilds, so assemble.py:812 tags it IMPL and auto-iterate rebuilds for a failure no rebuild can fix (worktree.ensure refuses the same round at :414), and the human never sees the round's SUMMARY. When remark_round.live(bundle), mark that row stops_rebuilds=True (or give round refusals their own HUMAN row), as round 6 did for the head check. Add a regression with auto_iterate on where the target checkout goes missing after the round's Do: exactly one round build, no auto-iterate line, the row reaches the human.
- By / date: Eduard Ralph / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 18 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
