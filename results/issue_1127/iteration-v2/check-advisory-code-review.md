# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lens: bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is in the patched tree at `$PDCA_TARGET`. The gates are not disputed: C4, T2 and T3 pass, and T4 is deferred to publish. Overall: the `leaves.py` plumbing is right. Names are handed on before the retry halt (`leaves.py:7494`) and in the builder's `finally` (`leaves.py:7557`), so cells (b) and (c) are really covered. The publish, draft, fold and no-PR exclusions in `_drive_and_act` all key on `held_named` alone. One gap is still there in the same wave.

- NEEDS-HUMAN [impl] — **A named bundle in the same wave is still put through the sign-off steps of `_drive_wave`.** The patch keeps a named bundle out of only `_build_all` (`template/src/pdca_harness/flow.py:4242-4243`), `_advance_one` (`flow.py:954-955`) and the `_warn_abandoned` lists (`flow.py:4301-4302`, `:4351`). Three later steps in the same pass still go over the whole `wave` / `names` without checking `_named_by_a_do`:
  1. The auto-iterate loop (`flow.py:4253-4256`).
  2. The settle pass, which runs `driver.settle`, i.e. gates over the planted tree (`flow.py:4264-4277`).
  3. The sign-off queue (`pending`, `flow.py:4281-4283`). Its items go to `_apply_recorded_decision` (`flow.py:4318-4322`) and then to `leaves.run_signoff_batch` (`flow.py:4325-4340`).

  **Failing case:** A's unconfined builder plants into B a `patch.diff`, a passing `check-gates.json` and a `signoff-decision` reading accept, but no accepted §9. B then reads AWAITING_SIGNOFF. In that same wave, #1038 names B, and then the run itself:
  - applies the forged decision (`_apply_recorded_decision` → `signoff.record`), or
  - opens a sign-off session for the human over B, or
  - auto-iterates B (writing an `iterate-do` decision into B).

  `_hold_named` later stops the publish. But the run has already written a real-looking §9 acceptance into B. A later `pdca publish` (which the hold line itself suggests) then sees a sign-off recorded by the driver, not a forged one. That launders the forgery the issue is about. It also contradicts `docs/04-do.md:1050-1053` ("no longer plans or builds it") and the `_advance_one` docstring ("no beat of it starts once it is named").

  **Fix:** filter `_named_by_a_do(cfg, d)` out of those three places too. Simplest is once at the top of each pass: `live = [d for d in wave if not _named_by_a_do(cfg, d)]`. Then the `all(...terminal or settled)` exit at `flow.py:4341` must also skip named bundles, or the wave spins to `max_passes` on a B that never moves.

  **Test gap:** no cell in `template/tests/test_flow_forged_sibling_publish.py` plants a non-COMPLETE AWAITING_SIGNOFF set. Add one that asserts B's §9 is not written and no `run_signoff_batch` chunk contains B.

- **P3, wording only, no fix needed this round:** in a real (non-stub) stack-mode run, an earlier-wave bundle whose push failed is first held "unpushed". That prints its line at `flow.py:5171-5174`. If a later Do names it, `_hold_named` (`flow.py:4593-4626`) prints a second hold line for it, and `holds` swaps `"unpushed"` for `"untrusted"` (`flow.py:5276`). The exit code is the same (3). Both lines are correct, but the human gets two "held" lines for one bundle. Only the stub path is tested (`AfterAPublishThatOnlyTried`), which would not show this. Leaving it is fine; if anyone touches it, mention it in the hold line or skip the unpushed line.

- **P3, docs drift:** the new comment at `flow.py:3224-3228` says `cli._results_rc` reads `"untrusted"` as a hold. The behaviour is right: any non-empty `holds` gives 3, and a PLANNED bundle with no `base`/`unmerged` hold gives 1. But the `_results_rc` docstring (`template/src/pdca_harness/cli.py:754-789`) lists every hold reason except the new one. Adding one bullet there would keep the exit-code contract in one place.

- Reuse and efficiency: nothing to raise. `_DoNamed` takes a lock because lane threads write it, which is right. `covering()` fails closed when it cannot resolve a path, as the brief asks. Its `absolute()`/`resolve()` calls for each beat are trivial next to a beat. `_same_path` affects only the wording of the hold line. `_runnable` looks up each dependency once (`flow.py:1318-1320`), which is cheap.

<!-- pdca:leaf-complete -->
