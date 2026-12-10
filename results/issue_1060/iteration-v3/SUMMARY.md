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

Issue #1060 prevents a gating check that reached no verdict from reading as green in the gate summary, CLI, integration flow, or revalidation.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable three-way verdict, names the consumers that must stop treating no verdict as green, and keeps deferred contribution checks neutral (brief.md:15, brief.md:38, brief.md:46). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the brief's reproducer returned `pass` for a gating `unverifiable` row, and 27 of 115 tests failed on assertions, with no import or collection errors (template/tests/test_gates_overall_unverifiable.py:111, gate-logs/C4-verify.log:377). |
| C3 Change | PASS | The rollout changes the verdict and the callers that act on it together. Row classification, frozen evidence, and publish-time gating retain their existing roles (template/src/pdca_harness/gates.py:934, template/src/pdca_harness/revalidate.py:38, template/src/pdca_harness/cli.py:1211). |
| C4 Verification (red→green) | PASS | All 115 focused tests passed after restoring the patch. A separate CLI process also returned 77 for a real gating timeout, 1 when a gating failure accompanied the timeout, and 0 for an advisory timeout (gate-logs/C4-verify.log:556, template/src/pdca_harness/gates.py:665, template/src/pdca_harness/cli.py:1212). |
| C5 Causal adequacy | PASS | The rollup fixes the false-green source without a capability probe. A real gate exiting 77 stopped the later wave and held the carry's dependent, a later hard failure retains priority across targets, and promotion alone does not invent a frozen gating pass (template/src/pdca_harness/flow.py:2267, template/tests/test_gates_overall_unverifiable.py:398, template/src/pdca_harness/revalidate.py:81). |
| T1 Structure | PASS | Gate and stop decisions remain deterministic, the fold retains its lock through the re-gate, and the same CLI gate entry point serves CI without changing the workflow (template/src/pdca_harness/flow.py:2250, template/src/pdca_harness/flow.py:2270, template/.github/workflows/check-gates.yml.jinja:32). |
| T2 Shape | PASS | Both documented gate paths agreed with the independent rerun of docs lint, the 76-page site render, and internal-link audit. The exit contract and the instance upgrade guidance are both present (gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10, docs/08-command-reference.md:279, template/PCDA/quality-cycle/04-validation-tooling.md:87). |
| T3 Runtime | NEEDS-HUMAN | Confirm both full suites on a representative, tag-complete runner — the frozen runs hit a publisher PATH mismatch reproduced on the base in a diagnostic, and both local suites hit an installed Bubblewrap trust failure also reproduced on the base (gate-logs/T3-suite.log:2111, gate-logs/T3-suite.log:5923, template/tests/test_leaf_sandbox_install.py:1299). |
| T4 Contribution | N/A | The contribution gate ran before the PR description existed by design. Its substantive audit is required at publish, so there is no Check-time verdict to reproduce (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm no merged or closed/rejected work already covers these paths — Plan records merged-history checks for `gates.py` and `revalidate.py` and a closed-PR sweep for all four production modules, but the one-commit target cannot corroborate the history or settle the other two merged paths (brief.md:62). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the main-only rollout is suitable for existing instances — exit 77 makes a previously green CI step go red when required tooling is unavailable, and a between-wave re-gate with no verdict now stops later work (brief.md:39, template/PCDA/quality-cycle/04-validation-tooling.md:87, template/src/pdca_harness/flow.py:4962). |

The frozen T3 log shows all five Copier update tests passed. The local rendered suite skipped that coverage because the review copy has no release tags. Its rendered driver run and the standalone driver run each ran 3,809 tests, with the same single Bubblewrap trust failure. The publisher test passed unmodified on the local base. Supplying an inert PATH prefix through the trusted-directory lookup reproduced the frozen assertion on both base and patch, consistent with the preflight taking its environment before spawn applies that prefix. This diagnostic explains a host-sensitive failure and does not replace a clean runtime run. On the representative runner, rerun `python3 -m tests.run_root_suite -v` and `cd template && PYTHONPATH=src python3 -m unittest discover -s tests`. (gate-logs/T3-suite.log:67, template/tests/test_update_compat.py:244, template/src/pdca_harness/leaves.py:840, template/src/pdca_harness/leaves.py:10258.)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 1060 / gates-overall-unverifiable-rollup

**Verdict: not refuted.** I re-ran the red→green proof myself and attacked each consumer of `overall` the patch changes. Nothing broke. What follows is what I tried, then four minor (P3) notes. None of them needs a rebuild.

## Evidence: re-run independently, holds
- **Red leg.** I copied `$PDCA_TARGET` into my scratch sandbox and reverted only the four production files (`cli.py`, `flow.py`, `gates.py`, `revalidate.py`). `template/tests/test_gates_overall_unverifiable.py` then fails 22 of 31 tests, on assertions, not import errors. Legs (a), (e), (f), (g) and (h) are all among the failures, which matches `gate-logs/C4-verify.log`. The three legs that stay green on base are (c), (d) and the off/dry case, and they should stay green. So the red is real.
- **Green leg.** On the patched tree, the new module plus the four edited pin modules pass: 115 tests. The full driver suite (3809 tests) has one failure: `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH']`). That test fails the same way with the production change reverted, and it has nothing to do with gates, flow or revalidate. So the advisory T3 `fail` in `check-gates.json` comes from the environment, not this diff. The root suite's `test_render_then_slice` fails only because that same test fails inside the rendered instance (`gate-logs/T3-suite.log:2111`).
- **Production path.** The tests call the real `_finalize`, `render_md`, `cli._gates` and `revalidate`. They also include end-to-end legs that run real `exit 77` gate commands (`tests/test_gates_overall_unverifiable.py:190-202`, `:552-570`). Leg (g) drives the real `flow._drive_and_act` on the real-git `StackFoldGit` fixture, with only `gh`, build and publish stubbed. No test re-implements the code under test, and none would pass for the wrong reason: the absence checks (`assertNotIn("re-gate FAILED")`, `"carrying it is red"`) are paired with presence checks.

## Attacks on the fix that did not land
- **Rollup** (`template/src/pdca_harness/gates.py:942-945`). Tried fail+unverifiable, deferred mixed with each verdict, `none` rows, advisory rows and the empty set. All give the brief's results. The only result values any code assigns are pass, fail, unverifiable, deferred and none (`gates.py:385-435`, `:523`, `:669-673`, `:1007-1012`), so no unknown value can slip through to `pass`.
- **CLI exit code** (`template/src/pdca_harness/cli.py:1212-1215`). An unknown `overall` exits 1, so it fails closed. `main` passes 77 through unchanged (`cli.py:479-480`). The shipped workflow runs `pdca gates --working-tree` as a plain step (`template/.github/workflows/check-gates.yml.jinja:32`), so 77 turns it red. The shipped `pdca.toml.jinja` has no active repo-scoped row (`:1151-1181`), so a freshly rendered instance's CI is not newly red out of the box.
- **`_fold_lines` across targets** (`template/src/pdca_harness/flow.py:2265-2276`).
  - Ranking still holds when an unverifiable target comes before a failing one.
  - The scan still stops at the first `fail`.
  - A missing or garbled verdict ranks as a failure.
  - A dry run, or `regate_between_waves` off, re-gates nothing.
  - An `IntegrationError` thrown after an unverifiable target still propagates to the existing "did not integrate" stop (`flow.py:4941-4948`).
  - The carry folds exactly one target per call (`flow.py:2902-2919`), so `red[0]` is always `tgt`.
  - The only two callers are `:2915` and `:4934`. The existing mocks return explicit verdicts (`tests/test_flow_resume_stack_prereqs.py:357`, `tests/test_flow_continued_line_refresh.py:409`, `tests/test_stack_squash_merge.py:1541`).
  - The re-gate only runs between waves (`flow.py:4879`), so stopping on it always leaves later bundles unbuilt, and the run exits non-zero.
- **`lost_verification`** (`template/src/pdca_harness/revalidate.py:81-84`). Looking up `old_by[k]` cannot raise `KeyError`: `old == "pass"` is checked first and implies the row was frozen. Promoted rows, demoted rows, `unverifiable→unverifiable`, and a new row with no frozen counterpart all behave as the brief says. Act only ever reads changed rows (`act.py:803`, `revalidate.deltas`), so nothing needs to read the new key.
- **Readers the patch might have missed.** I searched `template/`, `tools/`, `deploy/` and `tests/` for `overall`, `Overall (gating)` and any parser of the `check-gates.md` header, and checked the leaf prompts. Nothing reads the value apart from the readers the brief names, plus `assemble.py:642`, which only prints it.

## Minor notes (P3; follow-up issues if wanted, not blockers)
- **Carry advice doesn't fit the new case.** At `template/src/pdca_harness/flow.py:2951-2953`, an `unverifiable` carry re-gate gets the `"open"` hint (`flow.py:2354-2355`). Here is the line I captured from leg (g): `…carrying it reached no verdict — holding issue_D this run; get issue_P's PR open with its branch on origin (re-open it, `pdca publish P`, or re-drive issue_P), then re-issue.` The PR is already OPEN, so following that step just hits the same hold again. The fix the patch documents itself (install the row's tool, or set `gating = false`; `template/PCDA/quality-cycle/04-validation-tooling.md:87-96`) is never mentioned. The brief only specified the reason text, and the `fail` case already uses the same hint.
- **Config comment is incomplete.** `template/pdca.toml.jinja:226-229` (and `template/src/pdca_harness/config.py:418-421`) still name only a red combination as what stops the run. Under this patch, a re-gate with no verdict stops it too. The comment isn't wrong, just incomplete; the operator-facing note is in the 04 upgrade blockquote.
- **Wording in `docs/05-check.md:540-542`.** The sentence "Any advisory row can fail without touching it" originally referred back to `Overall (gating)`. It now follows "the flow's re-gate … stops on it", so "it" reads as the re-gate.
- **77 also means "skipped" in some test harnesses.** Exit 77 is the automake/meson SKIP code, and the patch's own docs call it that (`04-validation-tooling.md:67`). Wrapped in automake `TESTS` or a meson `test()`, `pdca gates --working-tree` exiting 77 would read as skipped, not failed. That only matters if an instance wraps the CLI that way. The brief chose 77 deliberately, and GitHub Actions (the shipped CI) treats it as red, so I note it without raising it.
- **Considered and not raised:** publish's T4 re-gate decides on the exit code alone (`template/src/pdca_harness/publish.py:1467`), so a gate that exits 0 while printing `PDCA-UNVERIFIABLE:` would pass at publish. That code is outside this diff and outside the brief's scope, and the human has already cleared the Check-time row through §6/C6.

Attempted to refute the red→green evidence, the rollup, the CLI exit contract, the cross-target re-gate ranking, the carry and wave-loop consumers, and the revalidate flag; could not.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1060 (gates-overall-unverifiable-rollup)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Advisory only: none of these findings gates accept.

**Result: clean on both lenses.** No NEEDS-HUMAN items.

What I checked against `$PDCA_TARGET` with the patch applied:

- **Rollup.** `template/src/pdca_harness/gates.py:943-946`: `fail` ranks above `unverifiable`, which ranks above `pass`, and only gating rows count. `deferred`, `none`, advisory rows and an empty row set all leave it `pass`. This matches the brief's Cases. `render_md` prints the value unchanged (`gates.py:1022`).
- **CLI.** `template/src/pdca_harness/cli.py:1212-1215`: `pass` exits 0, `unverifiable` exits `gates.UNVERIFIABLE_RC`, and any other value exits 1. It fails closed as the brief asks. A repo-wide grep finds no harness or engine script that calls `pdca gates` and branches on its exit code. The only caller is `template/.github/workflows/check-gates.yml.jinja:32`, which treats any non-zero exit as a failure, and that is documented.
- **Flow re-gate.** `template/src/pdca_harness/flow.py:2265-2276`:
  - The first failure still ends the scan.
  - An `unverifiable` result does not end it. Before this patch it didn't either, so no extra re-gates run.
  - A later failure outranks an earlier `unverifiable`, which fixes the carry-forward finding that the cross-target precedence was reversed.
  - A `None` or garbled verdict now fails closed. Before, it was silently green.
  - `_fold_lines` has only two callers (`flow.py:2915` and `:4934`). Both use `red` as a truthy value plus `red[1]`, so the shape change from a bare target to a `(target, overall)` pair is safe. The `None` result in the `IntegrationError` branch (`flow.py:2921`) is unchanged.
- **Revalidate.** `template/src/pdca_harness/revalidate.py:81-84`: `old_by[k]` is only read after `r["old"] == "pass"` holds. That means a frozen row exists, so the lookup cannot raise `KeyError`. The verdict order in `render_md` (`revalidate.py:103-107`) matches the brief: regression, then lost verification, then deltas, then no change. Existing readers of `regression` are untouched.
- **Records the patch supersedes.** A grep of `template/`, `docs/` and `AGENTS.md` finds no remaining statement of the old "does not count toward `overall`" rule. The exceptions are the historical clauses the brief keeps on purpose: `template/PCDA/quality-cycle/04-validation-tooling.md:67` and `:76`, and the #329 narrative in `gates.py:878-886`, which is past tense.
- **Tests.**
  - The existing test edits stay within the five allowed pins and the `GateTimeoutRow` docstring. The `test_gate_deferred.py` edits change docstrings only, not assertions.
  - The new module can fail: `gate-logs/C4-verify.log:158-191` shows its (g) legs red without the fix.
  - `sb.StackFoldGit()` used as a standalone fixture with a manual `setUp`/`tearDown` follows the existing pattern (`template/tests/test_stack_squash_merge.py:97` and others).
  - The T3 failures (`gate-logs/T3-suite.log:2111`, `:5923`) are the publisher `PATH` assertion already carried forward, not caused by this diff.

Optional cleanups (P3, no action needed):

- `template/src/pdca_harness/revalidate.py:81-84`: `lost_verification` re-walks `zip(keys, rows)` to look up `old_by[k]`. Recording the frozen gating bit on each row in the loop at `:53-62` (for example `"old_gating": bool(o and o.get("gating"))`) would make the check a single-row expression like `regression`. It would also put the frozen bit into the dated stamp, so a reader can see why a promoted row is not flagged. This is cosmetic, and the current form is correct.
- `template/src/pdca_harness/flow.py:2947-2952`: under `unverifiable`, the carry reason still appends "`<base>` itself may be red" when the base was merged in. The brief asks for exactly this (`reached no verdict{said}`), so it conforms. The wording is a little off for a no-verdict case, but changing it would be a brief change, not an implementation fix.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T3 Runtime — Confirm both full suites on a representative, tag-complete runner — the frozen runs hit a publisher PATH mismatch reproduced on the base in a diagnostic, and both local suites hit an installed Bubblewrap trust failure also reproduced on the base (gate-logs/T3-suite.log:2111, gate-logs/T3-suite.log:5923, template/tests/test_leaf_sandbox_install.py:1299).
- [ ] T5 Judgment — Confirm no merged or closed/rejected work already covers these paths — Plan records merged-history checks for `gates.py` and `revalidate.py` and a closed-PR sweep for all four production modules, but the one-commit target cannot corroborate the history or settle the other two merged paths (brief.md:62).
- [ ] Validation — fitness-to-purpose — Decide whether the main-only rollout is suitable for existing instances — exit 77 makes a previously green CI step go red when required tooling is unavailable, and a between-wave re-gate with no verdict now stops later work (brief.md:39, template/PCDA/quality-cycle/04-validation-tooling.md:87, template/src/pdca_harness/flow.py:4962).
- [ ] **The list of existing tests to update is incomplete, so "both suites stay green" will fail as the brief is written.** The brief names only `test_gates_unverifiable.py:90`, `:97` and `test_host_ci.py:318`. At least two more tests assert `overall == "pass"` next to a *gating* `unverifiable` row and will turn red under the new rollup:
- [ ] **The falsifiability list leaves out the revalidate leg.** Success criterion: "With the production hunks reverted, (a), (e), (f) and (g) fail". Leg (h) is not in that list. On main, `revalidate.revalidate` (`revalidate.py:72-73`) has no loss-of-verification flag and `render_md` (`:92-94`) has no matching verdict line, so (h) *must* be red on main. Leaving it out means one of the three named consumers can ship with no red→green proof. (h) also never names its result key or the exact verdict text ("reports that row as a loss of verification … distinctly"), so a reviewer cannot check it mechanically. Add (h) to the must-fail-when-reverted set, and name the key and the line text.
- [ ] **Leg (g) needs a return-shape change to `_fold_lines` that the brief does not acknowledge, and the carry message breaks the same way.** `_fold_lines` returns `red` as a bare target name (`flow.py:2237-2239`, `2252-2256`). Both consumers then print the *fail* wording:
- [ ] **The "consumers of `overall`" framing is not accurate for revalidate.** The Defect says the three consumers "read `overall`", and Cases sets a "Fail-closed rule: any consumer that branches on `overall`". But `revalidate` never branches on `overall`. It only copies it (`revalidate.py:68-69`) and derives `regression` from per-row `old`/`new` (`:72-73`). So the revalidate fix is a row-level change that the stated invariant ("every reader that acts on `overall` treats `unverifiable` as not-green") does not cover. This is not a scope problem, but the invariant should be restated so it covers row-level PASS→UNVERIFIABLE, or reviewers will judge (h) against a rule it does not fall under.
- [ ] **The CI exit-77 change breaks downstream instances, and that is planned for a patch-release backport.** After this change every instance's `check-gates.yml` step (`template/.github/workflows/check-gates.yml.jinja:32`, `ubuntu-latest`, only `pip install -e .`) goes red whenever a repo-scoped gating row declares `unverifiable` on the runner, for example a tool that is not installed there. The brief accepts this ("That is intended … Document it.") and also plans a `release/0.59` → `v0.59.1` backport. A human should confirm two things:
- [ ] **The Supersedes list is incomplete beyond the tests.** `docs/05-check.md:536-538` is listed. These records of the old rule are not:
- [ ] T5 Judgment — Confirm the remaining merged-history search by affected path — the brief records closed PRs for all four production paths but shows merged-history results only for gates and revalidate, and the supplied target has only its synthetic base commit (`brief.md:62`).
- [ ] T5 Judgment — Confirm upstream has not already solved the same failure on the remaining affected paths — the brief records closed/rejected candidates for the four production paths but shows merged-history checks only for `gates.py` and `revalidate.py`, and the one-commit review copy has no remote history to corroborate the rest (brief.md:62).
- [ ] The `lost_verification` flag needs a row that was already gating when it froze (`revalidate.py:83`). That contradicts the brief's invariant (`brief.md:38`): "a gating row going `pass → unverifiable` is a loss of verification, never … a mere delta". It also breaks the symmetry with `regression`, which reads only today's gating bit (`:74-75`).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — T3 Runtime — Confirm both full suites on a representative, tag-complete runner — the frozen runs hit a publisher PATH mismatch reproduced on the base in a diagnostic, and both local suites hit an installed Bubblewrap trust failure also reproduced on the base (gate-logs/T3-suite.log:2111, gate-logs/T3-suite.log:5923, template/tests/test_leaf_sandbox_install.py:1299).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
