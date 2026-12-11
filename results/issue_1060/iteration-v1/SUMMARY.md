# Result — issue 1060 / gates-overall-unverifiable-rollup

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `gates._finalize` (`template/src/pdca_harness/gates.py:928-938`, main `7bd3061`) sets `overall = "fail" if any gating row failed else "pass"` (`:932-933`). A gating row that is `unverifiable` therefore rolls up to `"pass"`, whether it is a 7200 s timeout, a hang, a missing tool, or a declared `PDCA-UNVERIFIABLE`. Seen in a downstream instance: a gating C4 CI row timed out, and `check-gates.json` / `check-gates.md` said **Overall (gating): pass**. Per bundle it is caught: `assemble._unverifiable_items` → §6 → C6. But `_classify`'s own docstring (`gates.py:875-881`, #329) names three consumers that read `overall` with no §6 in the path, and on main all three treat a gating unverifiable as green:
  - `flow._fold_lines` (`flow.py:2252-2256`): `red` is set only when `run_integration(...)["overall"] == "fail"`. An unverifiable re-gate between waves does not stop the run, and later waves build on a tip whose CI never finished.
  - `revalidate.revalidate` (`revalidate.py:68-74`): `regression` counts only gating `pass → fail`, so a frozen pass that now times out is reported as an ordinary delta.
  - `cli._gates` (`cli.py:1187-1207`): returns `1 if overall == "fail" else 0`, so it exits 0. So does every `pdca gates --working-tree` CI step (`template/.github/workflows/check-gates.yml.jinja:32`).

  #329 fixed a *failure* being misread as unverifiable. A *genuine* gating unverifiable still reaches all three as green. A grep of `template/src` for `overall` finds no other reader: `assemble.py:642` only prints it, and `publish.py:1540` writes its own record.
- Success criterion: With the patch, the new `template/tests/test_gates_overall_unverifiable.py` shows all of the following.
  - (a) `gates._finalize` on rows where a gating row is `unverifiable` and none fails gives `overall == "unverifiable"`.
  - (b) gating `fail` + gating `unverifiable` gives `"fail"`.
  - (c) a NON-gating `unverifiable` row with everything else passing gives `"pass"`.
  - (d) gating `deferred` rows (with no fail or unverifiable) give `"pass"`, and a `deferred` row never changes the outcome.
  - (e) `check-gates.md` from `render_md` opens with `**Overall (gating): unverifiable**` for (a).
  - (f) `cli._gates` exits `gates.UNVERIFIABLE_RC` (77) when `run_gates` / `run_working_tree` returns overall `unverifiable`, still exits 1 on `fail` and 0 on `pass`.
  - (g) `flow._fold_lines`, with `cfg.regate_between_waves` on and `gates.run_integration` returning overall `unverifiable`, returns `red == (<target>, "unverifiable")`; with it returning `fail`, `red == (<target>, "fail")`. Return shape: `_fold_lines` keeps its 3-tuple `(folded, tips, red)` arity, and `red` changes from a bare target to a `(target, overall)` pair, or `None`, which is unchanged. Both consumers act on the verdict. The wave loop (`flow.py:4908` → `:4934-4939`) prints `flow: wave <k> integration re-gate UNVERIFIABLE — the re-gate of a combination reached no verdict; STOPPING (later waves not run).` for `unverifiable` and keeps today's `FAILED` line for `fail`. The carry (`flow.py:2893` → `:2927`) records `the re-gate of <line> carrying it reached no verdict{said}` for `unverifiable`, and keeps `… carrying it is red{said}` for `fail`. Leg (g) asserts both the returned pair AND the wave loop's `UNVERIFIABLE` stderr line (and that the `FAILED` text is absent). Existing mocks need no change: `test_flow_conflict_partner_hold.py:154-155` returns `red=None`, `test_stack_squash_merge.py:2051-2068` wraps the real function, and `test_flow_wave_mode_none.py:127` only spies on it. Both consumers test `red` for truthiness only today.
  - (h) `revalidate.revalidate` with a frozen gating `pass` and a fresh gating `unverifiable` (`gates.run_gates_dry` mocked) returns a result with the NEW key `lost_verification` set to `True`, while `regression` stays `False`. `render_md(result)` carries the verdict line `**LOST VERIFICATION — a frozen gating PASS is now UNVERIFIABLE.**`. Verdict precedence: `regression` first, then `lost_verification`, then "deltas found", then "no change". The leg reads the key with `result.get("lost_verification")`, so on main the red leg is an assertion failure, not a `KeyError`. It writes no `check-gates.json` (only its own `revalidation-<date>.json`, as today). A gating `unverifiable → unverifiable` row leaves `lost_verification` `False`.

  Existing tests that pinned the superseded rule are updated to the new rollup, and both suites stay green. This is the complete set: verified at Plan by applying the three-valued rollup to `_finalize` in a scratch copy of `7bd3061` and running all 17 `template/tests` modules that assert on `"overall"` (622 tests). Exactly these five went red:
  - `template/tests/test_gates_unverifiable.py:90` (`test_exit_77_is_unverifiable_not_fail`), `:97` (`test_marker_line_wins_over_exit_zero`) and `:158` (`test_a_declaration_after_relayed_text_is_still_honoured`);
  - `template/tests/test_host_ci.py:318` (`test_rows_are_unverifiable_without_a_patched_tree`);
  - `template/tests/test_progress.py:413` (`test_timeout_secs_row_records_unverifiable_with_the_bound_named`), plus its class docstring `GateTimeoutRow` (`:384-387`, "it never fails `overall`").

  Do may edit these five pins and that docstring, and no other existing test assertion. With the production hunks reverted, (a), (e), (f), (g) and (h) fail.
- Repo + branch target: eduralph/pdca-harness @ main   (main only. No backport: the human ruled 2026-12-10 that this needs no `release/0.59` backport. `v0.59.1` keeps its rollup (`gates.py:930-931` there), so the change in what passes CI (exit 77 → red in every instance's `check-gates.yml`) ships from main only, never in a 0.59 patch release.)
- Scope (one logical fix) / out of scope: Make a gating `unverifiable` row roll up to a third `overall` value, and make each consumer of `overall` treat it as not-green: the integration re-gate stops (own message), revalidate reports `pass → unverifiable` on a gating row as a loss of verification, the CLI exits 77, and the `check-gates.md` header shows it. Update the records that state the old rule (see Supersedes) and the three test pins. / out of scope: how a row is classified `unverifiable` / `deferred` (`_classify`, #329 / #401 / #428); §6 routing (`assemble._unverifiable_items`, already correct); rewriting existing frozen `check-gates.json` files (they are read as written); `publish.py`'s own T4 record; `run-verify.sh`'s exit codes; changing whether any row is gating.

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

Review issue #1060 — keep a gating check that reached no verdict from reading green in the rollup, CLI, flow, or revalidation.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines an observable no-verdict result for every consumer, preserves hard-failure precedence, and distinguishes deferred and advisory rows so they do not stop a run (`brief.md:15`, `brief.md:46`). |
| C2 Reproduction (red pre-fix) | PASS | With the production hunks stashed, the direct reproducer printed `pass` for a gating `unverifiable` row, and all required red legs failed by assertion rather than setup or import error (`template/tests/test_gates_overall_unverifiable.py:102`, `gate-logs/C4-verify.log:98`). |
| C3 Change | PASS | The patch stays within one verdict contract across the rollup and its consumers, without changing how individual checks are classified, changing which checks gate, or rewriting frozen evidence (`template/src/pdca_harness/gates.py:941`, `template/src/pdca_harness/revalidate.py:82`). |
| C4 Verification (red→green) | PASS | The four affected modules went from 20 assertion failures to 89 passing tests after restoring the patch. An independent real integration re-gate stopped the next wave on 77, continued on 0, and kept the distinct failure stop on 1 (`gate-logs/C4-verify.log:414`, `template/src/pdca_harness/flow.py:4951`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Do not report a lost frozen gating pass where none existed — an actual advisory `pass` followed by promotion and a gating exit 77 produced `lost_verification=true` and the “frozen gating PASS” banner because revalidation uses the fresh gating bit (`template/src/pdca_harness/revalidate.py:59`, `template/src/pdca_harness/revalidate.py:78`, `template/src/pdca_harness/revalidate.py:99`). |
| T1 Structure | PASS | The stop remains deterministic, and the same lock still spans the fold, tip read, and re-gate, so another run cannot change the tree being attested (`template/src/pdca_harness/flow.py:2246`, `template/src/pdca_harness/flow.py:2264`). |
| T2 Shape | PASS | Docs lint, site rendering, internal links, and the base-pinned relative-link and ADR checks passed independently, corroborating both frozen docs rows (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | NEEDS-HUMAN | Confirm both runtime legs on a representative runner — the frozen publisher `PATH` assertion failed in both suites but passed locally on base and patch, while both local suites hit a baseline-reproduced host `bwrap` trust failure. The frozen update tests passed, but the review copy has no release tags (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:67`). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check, so the deferred gate owes its substantive audit to the mandatory publish rerun (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the remaining merged-history search by affected path — the brief records closed PRs for all four production paths but shows merged-history results only for gates and revalidate, and the supplied target has only its synthetic base commit (`brief.md:62`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether blocking upgraded CI and dependent waves on no verdict is the right policy for existing instances — a missing gating tool can now stop work that previously appeared green (`template/PCDA/quality-cycle/04-validation-tooling.md:87`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1060 / gates-overall-unverifiable-rollup

Scope: `patch.diff` against `$PDCA_TARGET` (pre-fix base `7bd3061` with the patch applied). I re-ran the proof myself in a scratch copy under this sandbox and did not write to the target.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:2261-2267`: the cross-target scan now stops at the first re-gate that is not `pass`. That reverses the patch's own precedence (`fail` > `unverifiable`, `gates.py:942-944`) whenever a fold spans more than one target, and it turns a real red into "no verdict".
  - **Failing case** (I ran it): `folded = {A: wtA, B: wtB}`, where A's re-gate rolls up `unverifiable` and B's rolls up `fail`.
    - **On main:** `red = B`. Both re-gates ran, and the wave loop prints `integration re-gate FAILED — a combination is red`.
    - **With the patch:** `red = (A, "unverifiable")`. B's re-gate never runs, and the wave loop prints `UNVERIFIABLE — … reached no verdict` (`flow.py:4952-4955`).
  - **Effect:** the run still stops, so nothing green leaks through. But a combination that is red is reported as one with no verdict. That is the inverse of the #329 mislabel this invariant guards against. The operator installs the missing tool, re-runs, and only then finds out B is red.
  - **Comment and test:** the comment at `flow.py:2256-2258` ("stops the scan, as the first "fail" did") is wrong for this input. The new test pins the downgrade: `template/tests/test_gates_overall_unverifiable.py:237-242` asserts `("unverifiable", "fail") → (_TARGET, "unverifiable")` with `call_count == 1`.
  - **Fix:** keep scanning past an `unverifiable` target, stop at the first `fail`, and return that `fail`, else the first non-`pass`. This costs nothing compared with main, which already re-gated B in this case. Update that test leg to match.

- P3, a follow-up issue is enough — `flow.py:2941-2943` with the `open` hint at `flow.py:2345`: when the carry's re-gate reaches no verdict, the new reason is followed by a remedy that does not fit it. I captured the stderr from the patched `_drive_and_act` run:
  - `… the re-gate of pdca-integration/main-… carrying it reached no verdict — holding issue_D this run; get issue_P's PR open with its branch on origin (re-open it, `pdca publish P`, or re-drive issue_P), then re-issue.`
  - The PR is already open (the fixture answers OPEN). The real step for this case is to install the gate's tool, raise `timeout_secs`, or make the row advisory.
  - The red case already got the same hint on main, so this is mostly existing debt, newly reached. The brief only specified the reason text.

## Attempted refutations that did not land

- **Red→green evidence.** I reproduced it in a scratch copy of the target.
  - Green: all 89 tests in the four bundle modules pass with the fix.
  - Red: with only `template/src/pdca_harness/` reverted, 15 of 24 tests in `test_gates_overall_unverifiable` fail on their assertions, not on imports. That covers every leg the brief requires to fail: (a), (e), (f) on both runners plus the end-to-end exit-77 case, (g) for `_fold_lines`, the wave loop and the carry, and (h). This matches `gate-logs/C4-verify.log` (red leg: `FAILED (failures=15)`, then 3 + 1 + 1 pin failures).
  - The legs use the production code, not copies:
    - `_finalize` and `render_md` are the real functions.
    - (f) also runs `cli._gates` end to end, with nothing mocked, over a real `exit 77` row through `_run_checks`.
    - (g) drives the real `_drive_and_act` and the real `integrate.fold` over real git. Only build, publish, the text pre-pass and `gh` are stubbed.
  - I found no tautology. Two revalidate legs (`test_a_non_gating_…`, `test_a_pass_to_fail_…`) go red on main only because `.get("lost_verification")` is `None`, not `False`. They work as guards, not as proof, and that is harmless.

- **Other readers of `overall`, or per-row readers that treat a gating `unverifiable` as green.** I searched `template/src`, `template/{engine,scripts,agents,templates,process}`, `tools/` and `.github/` and found none.
  - `publish.py:1561` (host CI) fails closed on `!= "pass"`.
  - The publish T4 gate fails closed on `rc != 0`.
  - `driver.py:442` only builds iterate messages.
  - `size_signal.py:226` and `assemble.py:642/746` neither branch on green.
  - The brief's three-consumer list holds.

- **Return-shape break for `red`.** The only callers are `flow.py:2905` and `flow.py:4923`. The existing mocks (`test_flow_conflict_partner_hold.py:154`, `test_stack_squash_merge.py:2051-2068`, `test_flow_resume_stack_prereqs.py:355-357`) either return `None` or wrap the real function. The re-gate loop is still inside the lock scope (`flow.py:2260-2267` under the `ExitStack` that opens at `:2246`). The off and dry-run paths are unchanged.

- **Advisory T3 red** (`gate-logs/T3-suite.log:2107-2130`, `:5915-5938`). The only failure is `test_leaf_workspace_admission.PublisherLeafEnvironment` (`['PATH'] != []`). The root suite's `test_render_then_slice` is the same failure inside the rendered instance. I reproduced it identically on the pre-fix copy, so it is environmental and existing, and has nothing to do with this diff.

- **Stale records of the superseded rule.** Every item in the brief's Supersedes list is updated. ADR-0006 (`docs/design/adr/0006-red-green-is-the-blocking-evidence.md:23-25`, "not a pass and not a fail") stays consistent. The example at `docs/05-check.md:76` is still true: its `unverifiable` row is non-gating (`:54`). No CLI help text or prompt template states the old exit rule.

- **The CI-red consequence** (exit 77 fails every instance's `check-gates.yml` on a gating repo-scoped row that could not run). This is intended, documented in two places, and ruled main-only by the human. It is not a defect.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1060 / gates-overall-unverifiable-rollup

Lens: correctness bugs the patch introduces, and reuse / simplification / efficiency. Grounded on `$PDCA_TARGET` (the patched tree).

**Verdict: the diff is clean on both lenses. No NEEDS-HUMAN items.** I found no correctness bug in the patch. The notes below are informational or P3.

## Correctness — checked, nothing found

- `template/src/pdca_harness/gates.py:941-945`: the three-valued rollup over gating rows (`fail` > `unverifiable` > `pass`) is correct. `deferred`, `none` and advisory rows cannot change it, and an empty row set stays `pass`. Every producer of `overall` goes through `_finalize`, including `run_integration` (`gates.py:268`), so no reader can get a dict without the key from a gate run.
- `template/src/pdca_harness/cli.py:1212-1215`: exit 0 / 1 / 77 is right and fails closed. A missing or unknown `overall` exits 1, and `test_any_other_overall_fails_closed` pins that.
- `template/src/pdca_harness/flow.py:2259-2267`: the rewrite from `next(...)` to an explicit loop behaves the same. The scan still stops at the first not-green target. The `regate_between_waves and not dry` check moved out of the loop, which is equivalent. Any value other than `"pass"` now counts as red, as the brief's fail-closed rule asks. `red` is a non-empty tuple, so the truthiness checks at `flow.py:2933` and the wave loop's `if red:` (`flow.py:4951`) still work. Neither consumer ever used `red` as a target: the carry uses its own loop `tgt`. The only other references to `_fold_lines` (`test_stack_squash_merge.py:2051`, `test_flow_conflict_partner_hold.py:154`, `test_flow_wave_mode_none.py:127`) wrap the real function, return `None`, or only spy on it, so none of them breaks.
- `template/src/pdca_harness/revalidate.py:78-79,98-101`: `lost_verification` is computed per gating row, and the verdict order is regression > lost verification > deltas > no change. The `regression` meaning that Act relies on is unchanged, and `render_md` reads the new key with `.get`, so older stamps written without it still render.
- `template/tests/test_gates_overall_unverifiable.py`: the tests can fail. Legs (a), (e), (f), (g) and (h) assert values that the old code does not produce. (g) drives the wave loop and the carry through real git, not just the mocked `_fold_lines`. The CI leg `test_f_the_ci_re_gate_of_a_gating_row_that_cannot_run_exits_77` runs a real `exit 77` gate with nothing mocked. The C4 log shows red before the fix and green after it.

## Notes (informational / P3, none needs routing)

- `template/tests/test_gates_unverifiable.py:134` (P3, not routed): this docstring still says a relayed-marker `unverifiable` "drops a genuine green out of `overall` — it does not count toward it". Under the new rule it would turn `overall` into `unverifiable`. The assertion is still correct, because the row really is `pass`, and the brief limits Do to the five listed pins plus the `GateTimeoutRow` docstring, so I'm not routing this back. It is a one-line wording fix for a follow-up.
- T3-suite (advisory row, `fail`): `gate-logs/T3-suite.log` has one real failure, `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, where `PATH` differs between the probe and the leaf. It shows up in both the rendered and the driver runs, and the root `test_render_then_slice` failure comes from that same driver-suite run. The module tests leaf environment admission and imports nothing this diff changes in a way that touches `PATH`. My reading is that it's environmental, not caused by this patch. I'm noting it so the human can see why the advisory row is red; I'm not raising it as a finding against the diff.
- Simplification: none worth making. The `cli._gates` branch could be a dict lookup with 1 as the default, but the explicit form reads clearly and is already pinned by tests.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Do not report a lost frozen gating pass where none existed — an actual advisory `pass` followed by promotion and a gating exit 77 produced `lost_verification=true` and the “frozen gating PASS” banner because revalidation uses the fresh gating bit (`template/src/pdca_harness/revalidate.py:59`, `template/src/pdca_harness/revalidate.py:78`, `template/src/pdca_harness/revalidate.py:99`).
- [ ] T3 Runtime — Confirm both runtime legs on a representative runner — the frozen publisher `PATH` assertion failed in both suites but passed locally on base and patch, while both local suites hit a baseline-reproduced host `bwrap` trust failure. The frozen update tests passed, but the review copy has no release tags (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:67`).
- [ ] T5 Judgment — Confirm the remaining merged-history search by affected path — the brief records closed PRs for all four production paths but shows merged-history results only for gates and revalidate, and the supplied target has only its synthetic base commit (`brief.md:62`).
- [ ] Validation — fitness-to-purpose — Decide whether blocking upgraded CI and dependent waves on no verdict is the right policy for existing instances — a missing gating tool can now stop work that previously appeared green (`template/PCDA/quality-cycle/04-validation-tooling.md:87`).
- [ ] `template/src/pdca_harness/flow.py:2261-2267`: the cross-target scan now stops at the first re-gate that is not `pass`. That reverses the patch's own precedence (`fail` > `unverifiable`, `gates.py:942-944`) whenever a fold spans more than one target, and it turns a real red into "no verdict".
- [ ] **The list of existing tests to update is incomplete, so "both suites stay green" will fail as the brief is written.** The brief names only `test_gates_unverifiable.py:90`, `:97` and `test_host_ci.py:318`. At least two more tests assert `overall == "pass"` next to a *gating* `unverifiable` row and will turn red under the new rollup:
- [ ] **The falsifiability list leaves out the revalidate leg.** Success criterion: "With the production hunks reverted, (a), (e), (f) and (g) fail". Leg (h) is not in that list. On main, `revalidate.revalidate` (`revalidate.py:72-73`) has no loss-of-verification flag and `render_md` (`:92-94`) has no matching verdict line, so (h) *must* be red on main. Leaving it out means one of the three named consumers can ship with no red→green proof. (h) also never names its result key or the exact verdict text ("reports that row as a loss of verification … distinctly"), so a reviewer cannot check it mechanically. Add (h) to the must-fail-when-reverted set, and name the key and the line text.
- [ ] **Leg (g) needs a return-shape change to `_fold_lines` that the brief does not acknowledge, and the carry message breaks the same way.** `_fold_lines` returns `red` as a bare target name (`flow.py:2237-2239`, `2252-2256`). Both consumers then print the *fail* wording:
- [ ] **The "consumers of `overall`" framing is not accurate for revalidate.** The Defect says the three consumers "read `overall`", and Cases sets a "Fail-closed rule: any consumer that branches on `overall`". But `revalidate` never branches on `overall`. It only copies it (`revalidate.py:68-69`) and derives `regression` from per-row `old`/`new` (`:72-73`). So the revalidate fix is a row-level change that the stated invariant ("every reader that acts on `overall` treats `unverifiable` as not-green") does not cover. This is not a scope problem, but the invariant should be restated so it covers row-level PASS→UNVERIFIABLE, or reviewers will judge (h) against a rule it does not fall under.
- [ ] **The CI exit-77 change breaks downstream instances, and that is planned for a patch-release backport.** After this change every instance's `check-gates.yml` step (`template/.github/workflows/check-gates.yml.jinja:32`, `ubuntu-latest`, only `pip install -e .`) goes red whenever a repo-scoped gating row declares `unverifiable` on the runner, for example a tool that is not installed there. The brief accepts this ("That is intended … Document it.") and also plans a `release/0.59` → `v0.59.1` backport. A human should confirm two things:
- [ ] **The Supersedes list is incomplete beyond the tests.** `docs/05-check.md:536-538` is listed. These records of the old rule are not:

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Do not report a lost frozen gating pass where none existed — an actual advisory `pass` followed by promotion and a gating exit 77 produced `lost_verification=true` and the “frozen gating PASS” banner because revalidation uses the fresh gating bit (`template/src/pdca_harness/revalidate.py:59`, `template/src/pdca_harness/revalidate.py:78`, `template/src/pdca_harness/revalidate.py:99`).; T3 Runtime — Confirm both runtime legs on a representative runner — the frozen publisher `PATH` assertion failed in both suites but passed locally on base and patch, while both local suites hit a baseline-reproduced host `bwrap` trust failure. The frozen update tests passed, but the review copy has no release tags (`gate-logs/T3-suite.log:2107`, `gate-logs/T3-suite.log:5915`, `template/tests/test_leaf_sandbox_install.py:1299`, `gate-logs/T3-suite.log:67`).; `template/src/pdca_harness/flow.py:2261-2267`: the cross-target scan now stops at the first re-gate that is not `pass`. That reverses the patch's own precedence (`fail` > `unverifiable`, `gates.py:942-944`) whenever a fold spans more than one target, and it turns a real red into "no verdict".. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
