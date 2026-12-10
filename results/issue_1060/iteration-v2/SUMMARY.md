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

Review of #1060 — stop reporting a gating check that reached no verdict as green in the gate rollup, CLI, flow, or revalidation.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The main-only brief makes the false-green behavior falsifiable at every affected decision point and specifies what must remain unchanged, including frozen evidence and advisory and deferred gates (brief.md:15–38, brief.md:45–56). |
| C2 Reproduction (red pre-fix) | PASS | With the production fix stashed, the supplied repro printed `pass` for a gating `unverifiable` row, and the wave-stop and carry-hold tests failed on their behavioral assertions (brief.md:55, template/tests/test_gates_overall_unverifiable.py:110, template/tests/test_gates_overall_unverifiable.py:397, template/tests/test_gates_overall_unverifiable.py:420). |
| C3 Change | PASS | The patch reaches the CLI, both flow decisions, and revalidation without changing gate classification, gating policy, publish, or prior records. The existing test changes are limited to the five authorized assertions and one docstring (brief.md:25–30, template/src/pdca_harness/cli.py:1212, template/src/pdca_harness/flow.py:2940, template/src/pdca_harness/flow.py:4958, template/src/pdca_harness/revalidate.py:81). |
| C4 Verification (red→green) | PASS | The same 96 tests produced 27 assertion failures with production stashed and passed after it was restored, so the evidence distinguishes the fix from the base rather than a runner failure (review-red.log:496, review-green.log:180, gate-logs/C4-verify.log:508). |
| C5 Causal adequacy | PASS | A real exit-77 gate stopped the next wave and held the carry's dependent. A later hard failure still takes priority across targets, and promotion of an advisory pass does not invent a lost frozen gating pass (template/src/pdca_harness/gates.py:942, template/tests/test_gates_overall_unverifiable.py:256, template/tests/test_gates_overall_unverifiable.py:397, template/tests/test_gates_overall_unverifiable.py:561). |
| T1 Structure | PASS | The stop remains a deterministic driver decision under the existing fold, tip-read, and re-gate lock scope. No new state writer or ready/merge path is introduced (AGENTS.md:65–68, template/src/pdca_harness/flow.py:2249, template/src/pdca_harness/flow.py:2268). |
| T2 Shape | PASS | Native lint, the 76-page site and link audit, six checker tests, and both base-owned CI checkers passed. The command reference and shipped upgrade note describe the observed exit-77 behavior (gate-logs/T2-docs.log:11, gate-logs/host-ci-docs.log:11, docs/08-command-reference.md:279, template/PCDA/quality-cycle/04-validation-tooling.md:87). |
| T3 Runtime | NEEDS-HUMAN | Confirm both runtime legs on a representative, tag-complete runner — the frozen runs failed on a publisher `PATH` assertion that passed locally on base and patch, while both local full runs hit the same Bubblewrap trust failure reproduced on base (gate-logs/T3-suite.log:2111, gate-logs/T3-suite.log:5923, template/tests/test_leaf_sandbox_install.py:1299). |
| T4 Contribution | N/A | The contribution artifacts are absent by design at Check, and their substantive audit must rerun at publish (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm upstream has not already solved the same failure on the remaining affected paths — the brief records closed/rejected candidates for the four production paths but shows merged-history checks only for `gates.py` and `revalidate.py`, and the one-commit review copy has no remote history to corroborate the rest (brief.md:62). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether affected instances are ready to stop CI and later waves when a gating tool cannot give a verdict — instances relying on the old green exit may need to provision the tool or explicitly make that check advisory before upgrading (template/PCDA/quality-cycle/04-validation-tooling.md:87–96, template/.github/workflows/check-gates.yml.jinja:32). |

The disposable target matched the supplied patch, and the patch was restored after the red leg. Both actual CLI invocations, `gates --working-tree` and `gates 1060`, returned 0, 1, and 77 for shell gates returning those codes, with matching Markdown verdicts. The wave and carry assertions also passed with a real shell gate running in the folded Git tree in place of the fixture's mocked verdict. A legacy frozen `pass` beside a gating `unverifiable` row stayed byte-for-byte unchanged. Revalidation recorded the current rollup as `unverifiable` with neither a row delta nor a loss of verification (template/src/pdca_harness/revalidate.py:70–84).

For T3, the local rendered and offline driver suites each ran 3,809 tests and each had one failure, the Bubblewrap trust assertion. The local update-compat leg skipped because the review snapshot has no release tags, but the frozen log shows all five update-compat tests ran and passed. To close the runtime caveat, run `python3 -m tests.run_root_suite -v` from the patched, tag-complete repository with Copier importable and trusted Bubblewrap, then run `PYTHONPATH=src python3 -m unittest discover -s tests` from `template/` (review-root.log:57, review-root.log:2093, review-driver.log:3782, gate-logs/T3-suite.log:67).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 1060 / gates-overall-unverifiable-rollup

**Verdict: I could not break the code.** The red→green proof is real, and the tests run the production paths. What remains: two docs this patch made stale, one revalidate rule that goes against the brief's invariant, and a hold message that gives advice that can't help.

## Evidence (re-run, not taken on trust)

- **C4 reproduced.** Copies of `template/` in my sandbox. Patched copy: `tests.test_gates_overall_unverifiable` → 31/31 OK. Same copy with only the `template/src` hunks reversed (cli/flow/gates/revalidate): 22 failures. They cover legs (a), (e), (f), (g) and (h), matching `gate-logs/C4-verify.log:110-365`.
  - The tests call real code, not a copy of it: `gates._finalize`, `cli._gates`, and a real gate command exiting 77 through `run_working_tree` (`template/tests/test_gates_overall_unverifiable.py:190-200`).
  - `flow._fold_lines` itself runs, and the two places that use its result are driven through `flow._drive_and_act` on real git, with only `run_integration` mocked (`:303-440`).
  - `revalidate` runs over real `true` / `exit 77` gates (`:551-568`).
  - 363 tests in 13 neighbouring modules all pass on the patched copy: the flow, revalidate, act and assemble suites, plus `test_gates_unverifiable`, `test_host_ci` and `test_progress`.
- **The T3 red is not this diff.** `tests.test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails the same way (`['PATH'] != []`) on the copy with the production hunks reversed (`template/tests/test_leaf_workspace_admission.py:1462`; `gate-logs/T3-suite.log:2111`, `:5923`). It is a pre-existing failure that depends on the environment. The root-suite `test_render_then_slice` failure (`gate-logs/T3-suite.log:83`) is the same test failing inside the rendered copy. This is not a refutation.

## Refutation attempts that failed

- **Fold order** (`template/src/pdca_harness/flow.py:2263-2274`). The old code stopped scanning only on `== "fail"`. So for any `pass`/`unverifiable`/`fail` mix it runs the same number of re-gates as the new code, and a later `fail` still outranks an earlier `unverifiable` (`:616-634`). `None` or an unknown value now counts as a failure (fail-closed). `run_integration` always goes through `_finalize`, so that case can't come from production.
- **Exit 77 reaches the shell.** `cli.py:479-480` returns `_gates` unchanged from `main`, and the console script is `pdca_harness.cli:main` (`template/pyproject.toml.jinja:17`). Nothing remaps 77.
- **Possible `KeyError` in revalidate** (`revalidate.py:81-84`). A row the current engine added has `old is None`, so `r["old"] == "pass"` short-circuits before `old_by[k]` is read. `zip(keys, rows)` stays aligned because `rows` is built in `keys` order (`:51-64`).
- **A reader the brief missed.** I grepped `overall` across `template/src`, `tools/`, `deploy/` and all yml/json files. The only other hits are `assemble.py:642` (a print) and `publish.py:1540` (its own record). `render_md` interpolates the value as-is, with no lookup table that could `KeyError` (`gates.py:1022`). Host-CI `unverifiable` rows appear only when gating a bundle (`gates.py:420-431`), so `--working-tree` CI is not newly reddened by them.

## Findings

- NEEDS-HUMAN [impl] — Two records still state the rule this patch replaced, and the brief requires "no reader finds the patch contradicting them".
  - (1) `template/PCDA/quality-cycle/08-glossary.md:160-161`, shipped to every instance, says `deferred` differs from `unverifiable` in only "the one difference" — not being routed to §6. After this patch there is a second difference: a gating `unverifiable` turns `overall` into `unverifiable`, while `deferred` leaves it `pass`. The patch's own rewrite of `04-validation-tooling.md:69` ("Unlike `unverifiable` it is **also** not routed…") already admits two differences.
  - (2) `docs/07-crosscutting.md:965-966` says a finished prerequisite is clean when "the carried line's re-gate is not red". Concrete case: a re-gate returns `unverifiable` (not red), and the carry now holds the prerequisite anyway (`flow.py:2940-2950`, pinned by `test_g_the_carry_holds_its_dependent_when_the_regate_reaches_no_verdict`). The condition should read "passed".
  - Both are P3 doc edits; T2 can't catch them.
- NEEDS-HUMAN [human] — The `lost_verification` flag needs a row that was already gating when it froze (`revalidate.py:83`). That contradicts the brief's invariant (`brief.md:38`): "a gating row going `pass → unverifiable` is a loss of verification, never … a mere delta". It also breaks the symmetry with `regression`, which reads only today's gating bit (`:74-75`).
  - Concrete case: C4 froze as an advisory `pass`, and C4 has since been promoted to gating. If C4 now exits 1, the stamp says `regression=true` and the verdict line is **REGRESSION**. If C4 now exits 77, the weaker outcome, it says `lost_verification=false` and **deltas found**. Two tests pin this: `template/tests/test_gates_overall_unverifiable.py:506-519` and `:561-568`.
  - This came from a round-1 auto-iterate finding, not a human ruling. The other fix would satisfy both sides: flag the promoted row and reword the verdict line so it doesn't claim a "frozen gating PASS". Which meaning the flag carries is a scope decision.
- (P3, no rebuild; better as a follow-up issue) When the carry holds for an `unverifiable` re-gate, it reuses the existing hold advice (`flow.py:2949-2950` → `_CARRY_HINTS["open"]`, `:2352-2353`). I printed the actual hold line from the probe: "…carrying it reached no verdict — holding issue_D this run; get issue_P's PR open with its branch on origin (re-open it, `pdca publish P`, or re-drive issue_P), then re-issue." The PR is already open, and the real fix is to install the tool on the runner or make the row advisory. Re-issuing as told hits the same hold again. The `"is red"` case already has the same mismatch, and the `{said}` suffix ("— main itself may be red") was specified by the brief. So this is old debt the new message inherits, not a defect in the patch.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1060 (gates-overall-unverifiable-rollup)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. The diff is clean on both lenses. I found no NEEDS-HUMAN items. What I checked, and two minor notes:

- **Rollup is correct and fails closed.** `template/src/pdca_harness/gates.py:942-946` ranks the gating results `fail` > `unverifiable` > `pass`. `deferred` and `none` rows, and every advisory row, leave the result unchanged. An empty row set still gives `pass`. `render_md` (`gates.py:1022`) prints the value as it is, so the header leg (e) holds without any other change.
- **Every reader of `overall` is covered.** I grepped `template/src` and found no other consumer besides `cli.py:1212`, `flow.py:2268`, `revalidate.py:70-71` (copied only), `assemble.py:642` (print only) and `publish.py:1540` (its own record). Outside `src`, no workflow or script reads `overall`. The CI step depends only on the exit code.
- **CLI exit code.** `template/src/pdca_harness/cli.py:1212-1215` returns 0 only for `pass`, `gates.UNVERIFIABLE_RC` for `unverifiable`, and 1 for anything else (fail-closed). It reuses the module constant rather than repeating the literal 77.
- **Flow re-gate ranking across targets.** This was the iteration-1 finding, now fixed. `template/src/pdca_harness/flow.py:2263-2274` stops at the first non-`pass`/non-`unverifiable` verdict, exactly as the old lazy `next(...)` did. It keeps scanning past an `unverifiable` target, which matches the old behaviour, since the old scan only stopped on `fail`. So no extra re-gates run compared with main, and a later `fail` outranks an earlier `unverifiable`. `None` or a garbled value ranks as a failure and gets the red wording. Both consumers are the carry at `flow.py:2948` and the wave loop at `flow.py` (`red[1] == "unverifiable"` branch). They index `red[1]` only behind `if red:`, and the `IntegrationError` path still sets `red = None` (`flow.py:2918`). This makes the index safe.
- **Revalidate promotion case.** This was the iteration-1 C5 finding, now fixed. `template/src/pdca_harness/revalidate.py:80-84` also requires the frozen row's own `gating` bit. `old_by[k]` cannot raise a `KeyError`, because `r["old"] == "pass"` short-circuits first and implies the frozen row exists. `zip(keys, rows)` is in lockstep because `rows` is built by iterating `keys` (`revalidate.py:47-63`). Precedence in `render_md` (`revalidate.py:103-107`) follows the brief: regression, then lost verification, then deltas, then no change.
- **Tests can fail.** The new module drives the production symbols directly. It has real-gate end-to-end legs: `cli._gates` with a repo-scoped `exit 77` row, and `revalidate` with real `true` / `exit 77` gates. It also drives the wave loop and the carry through `flow._drive_and_act` on the real-git `StackFoldGit` fixture, so the stderr wording in both consumers is exercised, not just the returned pair. The C4 log shows red before the fix and green after it.
- Minor, no action needed: `template/src/pdca_harness/flow.py:2944-2949`. When the carry merged the base into the line and the re-gate is `unverifiable`, the reason reads "…carrying it reached no verdict (this run merged <base> into <line> before the re-gate — <base> itself may be red)". "May be red" fits the `fail` case better than "no verdict". The brief prescribes `{said}` unchanged for both verdicts, so this conforms. It is only a wording option for a later pass.
- Minor, optional simplification: `template/src/pdca_harness/revalidate.py:80-84`. The `zip(keys, rows)` re-lookup into `old_by` could be avoided by recording the frozen gating bit while `rows` is built, at `revalidate.py:53-62`. But doing so would add a key to the persisted stamp, so the current form is a reasonable choice. Not a defect.
- T3 (advisory) failed, but not because of this patch. Its two failures are `test_render_and_run` (an upstream API `overloaded_error 529` from a live leaf, `gate-logs/T3-suite.log:83-95`) and `test_leaf_workspace_admission…PublisherLeafEnvironment` (a `PATH` mismatch in the host environment, `gate-logs/T3-suite.log:2111-2130`, `:5923`). Neither touches gates, flow, revalidate or cli. The iteration-1 carry-forward already recorded the second as reproducing on the base. No module this patch touches appears among the failures.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T3 Runtime — Confirm both runtime legs on a representative, tag-complete runner — the frozen runs failed on a publisher `PATH` assertion that passed locally on base and patch, while both local full runs hit the same Bubblewrap trust failure reproduced on base (gate-logs/T3-suite.log:2111, gate-logs/T3-suite.log:5923, template/tests/test_leaf_sandbox_install.py:1299).
- [ ] T5 Judgment — Confirm upstream has not already solved the same failure on the remaining affected paths — the brief records closed/rejected candidates for the four production paths but shows merged-history checks only for `gates.py` and `revalidate.py`, and the one-commit review copy has no remote history to corroborate the rest (brief.md:62).
- [ ] Validation — fitness-to-purpose — Decide whether affected instances are ready to stop CI and later waves when a gating tool cannot give a verdict — instances relying on the old green exit may need to provision the tool or explicitly make that check advisory before upgrading (template/PCDA/quality-cycle/04-validation-tooling.md:87–96, template/.github/workflows/check-gates.yml.jinja:32).
- [ ] Two records still state the rule this patch replaced, and the brief requires "no reader finds the patch contradicting them".
- [ ] The `lost_verification` flag needs a row that was already gating when it froze (`revalidate.py:83`). That contradicts the brief's invariant (`brief.md:38`): "a gating row going `pass → unverifiable` is a loss of verification, never … a mere delta". It also breaks the symmetry with `regression`, which reads only today's gating bit (`:74-75`).
- [ ] **The list of existing tests to update is incomplete, so "both suites stay green" will fail as the brief is written.** The brief names only `test_gates_unverifiable.py:90`, `:97` and `test_host_ci.py:318`. At least two more tests assert `overall == "pass"` next to a *gating* `unverifiable` row and will turn red under the new rollup:
- [ ] **The falsifiability list leaves out the revalidate leg.** Success criterion: "With the production hunks reverted, (a), (e), (f) and (g) fail". Leg (h) is not in that list. On main, `revalidate.revalidate` (`revalidate.py:72-73`) has no loss-of-verification flag and `render_md` (`:92-94`) has no matching verdict line, so (h) *must* be red on main. Leaving it out means one of the three named consumers can ship with no red→green proof. (h) also never names its result key or the exact verdict text ("reports that row as a loss of verification … distinctly"), so a reviewer cannot check it mechanically. Add (h) to the must-fail-when-reverted set, and name the key and the line text.
- [ ] **Leg (g) needs a return-shape change to `_fold_lines` that the brief does not acknowledge, and the carry message breaks the same way.** `_fold_lines` returns `red` as a bare target name (`flow.py:2237-2239`, `2252-2256`). Both consumers then print the *fail* wording:
- [ ] **The "consumers of `overall`" framing is not accurate for revalidate.** The Defect says the three consumers "read `overall`", and Cases sets a "Fail-closed rule: any consumer that branches on `overall`". But `revalidate` never branches on `overall`. It only copies it (`revalidate.py:68-69`) and derives `regression` from per-row `old`/`new` (`:72-73`). So the revalidate fix is a row-level change that the stated invariant ("every reader that acts on `overall` treats `unverifiable` as not-green") does not cover. This is not a scope problem, but the invariant should be restated so it covers row-level PASS→UNVERIFIABLE, or reviewers will judge (h) against a rule it does not fall under.
- [ ] **The CI exit-77 change breaks downstream instances, and that is planned for a patch-release backport.** After this change every instance's `check-gates.yml` step (`template/.github/workflows/check-gates.yml.jinja:32`, `ubuntu-latest`, only `pip install -e .`) goes red whenever a repo-scoped gating row declares `unverifiable` on the runner, for example a tool that is not installed there. The brief accepts this ("That is intended … Document it.") and also plans a `release/0.59` → `v0.59.1` backport. A human should confirm two things:
- [ ] **The Supersedes list is incomplete beyond the tests.** `docs/05-check.md:536-538` is listed. These records of the old rule are not:
- [ ] T5 Judgment — Confirm the remaining merged-history search by affected path — the brief records closed PRs for all four production paths but shows merged-history results only for gates and revalidate, and the supplied target has only its synthetic base commit (`brief.md:62`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — T3 Runtime — Confirm both runtime legs on a representative, tag-complete runner — the frozen runs failed on a publisher `PATH` assertion that passed locally on base and patch, while both local full runs hit the same Bubblewrap trust failure reproduced on base (gate-logs/T3-suite.log:2111, gate-logs/T3-suite.log:5923, template/tests/test_leaf_sandbox_install.py:1299).; Two records still state the rule this patch replaced, and the brief requires "no reader finds the patch contradicting them".. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
