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

Review #1060 — stop treating a gating check that reached no verdict as green in the gate report, CI exit, wave flow, and frozen-bundle revalidation.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The main-only brief makes the new not-green outcome falsifiable at every affected boundary and preserves the distinction between an actual failure and missing evidence (`brief.md:15`, `brief.md:38`, `brief.md:39`, `brief.md:54`). |
| C2 Reproduction (red pre-fix) | PASS | On the base, a real repo-scoped gating command exiting 77 still printed overall `pass` and exited 0. With the production fix stashed, the same false green failed the rollup, report, CLI, wave, and revalidation assertions (`review-cli-smoke.log:1`, `review-red.log:543`, `template/tests/test_gates_overall_unverifiable.py:111`). |
| C3 Change | PASS | All three acting readers are covered in the same patch, so the new verdict does not become an interim false green. The change leaves row classification, frozen evidence, and publish policy intact (`template/src/pdca_harness/cli.py:1211`, `template/src/pdca_harness/flow.py:2943`, `template/src/pdca_harness/flow.py:4962`, `template/src/pdca_harness/revalidate.py:70`). |
| C4 Verification (red→green) | PASS | The same five touched test modules produced 27 assertion failures with the production fix stashed and passed all 115 tests after restore. A separate CLI process changed from `pass`/0 to `unverifiable`/77 while advisory and hard-failure controls stayed unchanged (`review-red.log:541`, `review-green.log:225`, `review-cli-smoke.log:1`, `gate-logs/C4-verify.log:556`). |
| C5 Causal adequacy | PASS | A genuine failure still wins both within one gate rollup and across folded targets, and a promoted advisory pass cannot masquerade as lost frozen gating evidence. No capability probe masks the cause (`template/src/pdca_harness/gates.py:943`, `template/src/pdca_harness/flow.py:2270`, `template/src/pdca_harness/revalidate.py:76`, `template/tests/test_gates_overall_unverifiable.py:562`). |
| T1 Structure | PASS | The decision stays in deterministic code and within the existing fold, tip-read, and re-gate lock scope. Neither the accept guard nor the draft-only publish boundary is changed (`template/src/pdca_harness/flow.py:2251`, `template/src/pdca_harness/flow.py:2270`, `AGENTS.md:48`). |
| T2 Shape | PASS | The exit-code and upgrade docs describe the same user-visible behavior. Independent lint, site render, link, and ADR checks passed, corroborating both frozen docs rows (`docs/08-command-reference.md:278`, `template/PCDA/quality-cycle/04-validation-tooling.md:87`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11`). |
| T3 Runtime | NEEDS-HUMAN | Decide whether to accept the baseline-red full-suite evidence or require a clean run on a representative, tag-complete runner — both frozen legs hit the pre-existing publisher `PATH` assertion and both local legs hit the base-reproduced Bubblewrap trust failure. The frozen update tests passed, but the local update fixture had no release tags (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2112`, `gate-logs/T3-suite.log:5924`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:55`). |
| T4 Contribution | N/A | The contribution gate ran before its publish-only artifacts were drafted. Its substantive audit is owed to the publish re-gate (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Merged history for all 18 affected paths and file lists for all 12 closed-unmerged PRs were checked at the brief's base. None provides or rejects this three-valued contract, and the behavior is covered against production rather than a copy (`brief.md:62`, `docs/05-check.md:1062`, `template/tests/test_gates_overall_unverifiable.py:52`, `gate-logs/C5-prod-path.log:10`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that upgraded instances should fail the previously green CI step and stop later waves when a required check cannot answer — that is the intended operational cost of refusing to build or merge on unverified evidence (`template/.github/workflows/check-gates.yml.jinja:32`, `template/PCDA/quality-cycle/04-validation-tooling.md:87`, `template/src/pdca_harness/flow.py:4962`). |

The local T3 rerun used the Copier installation's Python for the root suite, so it rendered and ran the generated driver suite. Its only failure was the same Bubblewrap trust assertion as the standalone driver run, reproduced on the base without a shim (`review-root-with-copier.log:2092`, `review-driver-suite.log:3782`, `review-base-caveats.log:12`). The publisher assertion passed normally here. A diagnostic selecting only the trusted sandbox-bin branch reproduced the frozen `PATH` mismatch on both base and patch (`review-path-base.log:18`, `review-path-patched.log:18`, `template/src/pdca_harness/leaves.py:840`, `template/src/pdca_harness/leaves.py:10258`). These are host or baseline issues, not C4 patch defects.

The prior-art scan found nine closed-unmerged PRs touching changed files. #648 carried forward the older fail-only re-gate comparison, and the two open overlaps #975 and #983 did not change this verdict contract. #329 concerns a hard failure misclassified at the row level, the inverse of this rollup problem. [Closed carry proposal](https://github.com/eduralph/pdca-harness/pull/648), [row-classification issue](https://github.com/eduralph/pdca-harness/issues/329).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1060 / gates-overall-unverifiable-rollup

Lens: try to show the red→green proof is hollow, find an input that breaks the three-valued rollup or one of its consumers, and find where the reviewer may have rationalized. Every `path:line` below is on the target at `$PDCA_TARGET`, with the patch applied.

## Refutation attempts

- **Evidence: re-ran the red→green myself. Could not refute.** I copied the target into my sandbox and ran `tests.test_gates_overall_unverifiable`. With the patch: 31/31 pass. With `template/src` reverted (`git checkout -- template/src`): 22 fail, all on assertions, none on import. That matches `gate-logs/C4-verify.log:158-413`. The legs call the production symbols directly: `gates._finalize` at `template/src/pdca_harness/gates.py:943-946`, `cli._gates` at `template/src/pdca_harness/cli.py:1212-1215`, `flow._fold_lines` at `template/src/pdca_harness/flow.py:2265-2276`, and `revalidate.revalidate` at `template/src/pdca_harness/revalidate.py:81-84`. Leg (g) also runs the real `flow._drive_and_act` over real git commits (the `StackFoldGit` fixture), not a copy of the logic. Only the build, the publish, `gh` and the re-gate verdict are stubbed. Each leg would fail under a plausible wrong implementation: wrong precedence (b), counting advisory rows (c), counting `deferred` (d), 77 on any non-pass (f), and ignoring the frozen gating bit (`test_a_row_promoted…`). No leg asserts something that is always true, and none mocks the defect away.
- **Fix: hunted for a reader of `overall` the patch missed. Could not refute.** A grep of the target for `overall` (`.py`, `.sh`, `.jinja`, `.yml`, outside the tests) turns up exactly:
  - three readers that branch on it: `cli.py:1212-1215`, `flow.py:2270-2276` and `revalidate.py:70-71`, where `revalidate` only copies the value;
  - one that only prints it: `assemble.py:642`;
  - publish's own record: `publish.py:1540`.

  No agent prompt or `template/engine` script reads it. `cli.main` passes `_gates`' return value straight to the exit code (`cli.py:480`, `:1606`), so 77 reaches the shell intact. `template/.github/workflows/check-gates.yml.jinja:32` has no exit-code handling, so 77 turns the CI step red. A freshly rendered instance is unaffected: its only shipped gating row is the bundle-scoped T4 (`template/pdca.toml.jinja:1182`), which `--working-tree` never runs.
- **Fix: tried to break `_fold_lines` across several targets. Could not refute.** The iteration-1 precedence finding is fixed. Unless a later target fails, the first target with no verdict is the one reported, and the first failure still ends the scan (`flow.py:2271-2276`). A missing or garbled verdict fails closed as a failure (`test_a_verdict_it_cannot_read_fails_closed`). The re-gates still run inside the fold's lock scope, and on main an `unverifiable` result did not stop the scan either, so no re-gate runs that would not have run before. Both callers test `red` for truthiness, and a non-empty tuple is always truthy, so the shape change cannot silently skip a stop.
- **Fix: tried to break `lost_verification`. Could not refute.** `old_by[k]` is only reached once `r["old"] == "pass"`, and that guarantees the frozen row exists, so no `KeyError` (`revalidate.py:81-84`). The check reads the gating bit both when the row froze and today, while `regression` reads only today's bit. So does an advisory row promoted since freezing come out differently? Yes: going PASS→FAIL it is still a `regression`, but going PASS→UNVERIFIABLE it is only "deltas found". This difference is deliberate (iteration-1 C5), pinned by a test, and consistent with the banner's wording ("a frozen *gating* PASS"). The delta is not silent either: `pdca revalidate` still exits 1 because `changed` is set (`cli.py:1379`).
- **Verdict: the reviewer's acceptance of T3 is warranted.** The T3 row is advisory `fail`. Its only failure, in both suites, is `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`template/tests/test_leaf_workspace_admission.py:1462`, a `PATH` mismatch; `gate-logs/T3-suite.log:2112`, `:5924`). I reproduced the same failure on the **unpatched** base in my sandbox. My own full driver-suite run on the patched copy found 3809 tests, and that one failure was the only one. The diff touches nothing on that path. This is not a refutation of the fix.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/flow.py:2951-2953` gives the new "reached no verdict" carry hold the existing `"open"` hint when the base was not merged in (`flow.py:2354-2355`), and that advice is wrong for this cause. Concrete case: I captured it from the patch's own `FlowRegateStops._carry("unverifiable")` fixture, where P's PR is already OPEN:
  `flow: issue_P … is not carried onto pdca-integration/main-…: the re-gate of … carrying it reached no verdict — holding issue_D this run; get issue_P's PR open with its branch on origin (re-open it, \`pdca publish P\`, or re-drive issue_P), then re-issue.`
  The PR is already open, and re-driving P does nothing about a re-gate tool that times out or is missing. Re-issuing just re-runs the same re-gate and stalls on the same hold. The remedy should match the cause: install or fix the re-gate's tool on this host, or make that row advisory (`gating = false`), as the new upgrade note in `template/PCDA/quality-cycle/04-validation-tooling.md:87-96` already says. Severity about P3: the stop itself is correct, and the brief fixed only the *reason* text, not the hint. A follow-up issue reference settles it under the rubric.

Net: I tried to break the evidence, the rollup, the three consumers, multi-target precedence, the revalidate edge cases and the reviewer's T3 call, and could not refute any of them. The only defect is the misleading remedy hint above.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1060 / gates-overall-unverifiable-rollup

Lenses: bugs the patch introduces, plus reuse, simplification and efficiency. The review is grounded on the patched tree at `$PDCA_TARGET` (base `7bd3061`). It is advisory and gates nothing.

**Result: clean on both lenses. There are no NEEDS-HUMAN items.** I checked these points:

- `template/src/pdca_harness/gates.py:940-947`: the `_finalize` rollup works on the set of gating results and ranks them `fail` > `unverifiable` > `pass`. `deferred` and `none` rows, advisory rows and an empty row set all stay `pass`. It agrees with brief §Cases. The record writes are unchanged, so it adds no new partial-state window.
- `template/src/pdca_harness/cli.py:1212-1215`: `_gates` fails closed. Only `"pass"` returns 0, `"unverifiable"` returns `gates.UNVERIFIABLE_RC` (77), and any other value, `None` included, returns 1. It uses `result.get`, so a record without `overall` cannot raise `KeyError`. This meets the rubric's "a gate … fails closed" rule.
- `template/src/pdca_harness/flow.py:2265-2276`: the `_fold_lines` scan is correct.
  - A failure, or any unreadable value (fail closed), ends the scan. An `unverifiable` result is remembered and the scan goes on, so a later target's `fail` outranks it. This fixes the round-1 precedence finding.
  - The guard `cfg.regate_between_waves and not dry` is now checked once, before the loop. Before, it was checked for each target inside `next(...)`; the behaviour is the same.
  - Efficiency: after an `unverifiable` result the scan still re-gates the remaining targets. Before the patch every one of those re-gates ran too, because only `== "fail"` stopped the scan, so this adds no cost.
- `template/src/pdca_harness/flow.py:2943-2953` and `:4962-4972`: both consumers of `red` index `red[1]` only after checking `red` for truthiness. The tuple shape matches every return path, including the `IntegrationError` branch, which sets `red = None` at `:2921`. The existing mocks that return `red=None` still hold.
- `template/src/pdca_harness/revalidate.py:81-84`: `lost_verification` reads `old_by[k]` only after `r["old"] == "pass"`. A row that only the current engine has has `old is None`, so the lookup is short-circuited and cannot raise `KeyError`. Requiring the row to have been gating when it froze addresses the round-1 C5 finding about promoted rows. `render_md` (`:103-107`) checks `regression` first, then `lost_verification`, then deltas, as the brief specifies.
- `template/tests/test_gates_overall_unverifiable.py`: the test can fail.
  - It uses only symbols that exist on main and reads the new key with `.get`.
  - The real-gate legs run actual `exit 77` commands: (f) at `:190-201` and (h) at `:552-569`.
  - The wave-loop and carry legs run `_drive_and_act` over real git (`:304-441`). The `C4-verify` log shows the test red without the fix and green with it.
- Gate evidence: the `T3-suite` failures (`gate-logs/T3-suite.log:83`, `:2112`, `:5924`) are a publisher `PATH` environment assertion, plus a rendered-instance run that hit transient `overloaded_error 529` leaf retries. Neither touches a module this diff changes. Earlier rounds reproduced the `PATH` failure on base. I am filing no code finding for them.

Minor observations. None needs action:

- `template/src/pdca_harness/revalidate.py:83`: `old_by[k].get("gating", False)` treats a frozen row with no `gating` key as advisory, which fails toward "no lost verification". `gates._row` always writes the key, so this matters only for hand-made or very old records. Those still appear as a delta on the row, and `current_overall` reads `unverifiable`. This is noted for completeness only; it is not a defect.
- `template/src/pdca_harness/flow.py:2947-2953`: when the carry merged the base, the hold reason for `unverifiable` reads "…reached no verdict (… `<base>` itself may be red)". That matches the wording the brief fixed in (g), `reached no verdict{said}`, so it is not a finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T3 Runtime — Decide whether to accept the baseline-red full-suite evidence or require a clean run on a representative, tag-complete runner — both frozen legs hit the pre-existing publisher `PATH` assertion and both local legs hit the base-reproduced Bubblewrap trust failure. The frozen update tests passed, but the local update fixture had no release tags (`gate-logs/T3-suite.log:67`, `gate-logs/T3-suite.log:2112`, `gate-logs/T3-suite.log:5924`, `template/tests/test_leaf_sandbox_install.py:1299`, `tests/test_update_compat.py:55`).
- [x] Validation — fitness-to-purpose — Confirm that upgraded instances should fail the previously green CI step and stop later waves when a required check cannot answer — that is the intended operational cost of refusing to build or merge on unverified evidence (`template/.github/workflows/check-gates.yml.jinja:32`, `template/PCDA/quality-cycle/04-validation-tooling.md:87`, `template/src/pdca_harness/flow.py:4962`).
- [x] `template/src/pdca_harness/flow.py:2951-2953` gives the new "reached no verdict" carry hold the existing `"open"` hint when the base was not merged in (`flow.py:2354-2355`), and that advice is wrong for this cause. Concrete case: I captured it from the patch's own `FlowRegateStops._carry("unverifiable")` fixture, where P's PR is already OPEN: `flow: issue_P … is not carried onto pdca-integration/main-…: the re-gate of … carrying it reached no verdict — holding issue_D this run; get issue_P's PR open with its branch on origin (re-open it, \`pdca publish P\`, or re-drive issue_P), then re-issue.` The PR is already open, and re-driving P does nothing about a re-gate tool that times out or is missing. Re-issuing just re-runs the same re-gate and stalls on the same hold. The remedy should match the cause: install or fix the re-gate's tool on this host, or make that row advisory (`gating = false`), as the new upgrade note in `template/PCDA/quality-cycle/04-validation-tooling.md:87-96` already says. Severity about P3: the stop itself is correct, and the brief fixed only the *reason* text, not the hint. A follow-up issue reference settles it under the rubric.
- [x] **The list of existing tests to update is incomplete, so "both suites stay green" will fail as the brief is written.** The brief names only `test_gates_unverifiable.py:90`, `:97` and `test_host_ci.py:318`. At least two more tests assert `overall == "pass"` next to a *gating* `unverifiable` row and will turn red under the new rollup:
- [x] **The falsifiability list leaves out the revalidate leg.** Success criterion: "With the production hunks reverted, (a), (e), (f) and (g) fail". Leg (h) is not in that list. On main, `revalidate.revalidate` (`revalidate.py:72-73`) has no loss-of-verification flag and `render_md` (`:92-94`) has no matching verdict line, so (h) *must* be red on main. Leaving it out means one of the three named consumers can ship with no red→green proof. (h) also never names its result key or the exact verdict text ("reports that row as a loss of verification … distinctly"), so a reviewer cannot check it mechanically. Add (h) to the must-fail-when-reverted set, and name the key and the line text.
- [x] **Leg (g) needs a return-shape change to `_fold_lines` that the brief does not acknowledge, and the carry message breaks the same way.** `_fold_lines` returns `red` as a bare target name (`flow.py:2237-2239`, `2252-2256`). Both consumers then print the *fail* wording:
- [x] **The "consumers of `overall`" framing is not accurate for revalidate.** The Defect says the three consumers "read `overall`", and Cases sets a "Fail-closed rule: any consumer that branches on `overall`". But `revalidate` never branches on `overall`. It only copies it (`revalidate.py:68-69`) and derives `regression` from per-row `old`/`new` (`:72-73`). So the revalidate fix is a row-level change that the stated invariant ("every reader that acts on `overall` treats `unverifiable` as not-green") does not cover. This is not a scope problem, but the invariant should be restated so it covers row-level PASS→UNVERIFIABLE, or reviewers will judge (h) against a rule it does not fall under.
- [x] **The CI exit-77 change breaks downstream instances, and that is planned for a patch-release backport.** After this change every instance's `check-gates.yml` step (`template/.github/workflows/check-gates.yml.jinja:32`, `ubuntu-latest`, only `pip install -e .`) goes red whenever a repo-scoped gating row declares `unverifiable` on the runner, for example a tool that is not installed there. The brief accepts this ("That is intended … Document it.") and also plans a `release/0.59` → `v0.59.1` backport. A human should confirm two things:
- [x] **The Supersedes list is incomplete beyond the tests.** `docs/05-check.md:536-538` is listed. These records of the old rule are not:
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm the remaining merged-history search by affected path — the brief records closed PRs for all four production paths but shows merged-history results only for gates and revalidate, and the supplied target has only its synthetic base commit (`brief.md:62`).
- [x] T5 Judgment — Confirm upstream has not already solved the same failure on the remaining affected paths — the brief records closed/rejected candidates for the four production paths but shows merged-history checks only for `gates.py` and `revalidate.py`, and the one-commit review copy has no remote history to corroborate the rest (brief.md:62).
- [x] The `lost_verification` flag needs a row that was already gating when it froze (`revalidate.py:83`). That contradicts the brief's invariant (`brief.md:38`): "a gating row going `pass → unverifiable` is a loss of verification, never … a mere delta". It also breaks the symmetry with `regression`, which reads only today's gating bit (`:74-75`).
- [x] T5 Judgment — Confirm no merged or closed/rejected work already covers these paths — Plan records merged-history checks for `gates.py` and `revalidate.py` and a closed-PR sweep for all four production modules, but the one-commit target cannot corroborate the history or settle the other two merged paths (brief.md:62).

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
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (issue_1060 sign-off): the flow's carry hold for a re-gate that reached no verdict reuses the "open" hint (get the PR open / re-drive) — wrong for this cause; it should say to fix/install the re-gate's tool on the host or make that row advisory (`gating = false`) (`flow.py:2951-2953`, `:2354-2355`).
