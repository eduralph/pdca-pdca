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
