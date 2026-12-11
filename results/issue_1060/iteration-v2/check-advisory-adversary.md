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
