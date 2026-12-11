# Advisory code review — issue_1040 (settled-round gate rows), round 3

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every
cited line is on the patched tree at `$PDCA_TARGET`. Gates: C4 is red without the fix and
green with it (`gate-logs/C4-verify.log`: 36 of 40 tests fail with the fix reverted), and T3
and host-CI docs pass. I found no P1 or P2 defect. The two-pass control flow, the
all-or-nothing splice, the marker phases, the tick-proof `accept_blockers` refusal, the
`_flow_span` scoping (leg (e)), and the `pending` roll-up and rendering match the brief. The
offline suite exercises each of them.

- NEEDS-HUMAN [impl] — The guard that both passes ran on one tree fails open when git cannot read the base. `template/src/pdca_harness/gates.py:304` records `base` as `""` both when there is no worktree and when `worktree.head(wt)` returns None, meaning git could not say. `_drift` at `template/src/pdca_harness/gates.py:340` then treats two unknown bases as equal (`"" == ""`). Pass B therefore attests a tree whose base it never identified, while an unknown patch digest is already handled fail-closed (`None` matches nothing, a few lines above). That breaks the rubric's rule that "a gate, a guard or a state check fails closed". Fix: record `None` for "git cannot say" when `wt is not None`, and have `_drift` treat a `None` base the way it treats a `None` patch. Severity: P3. It is unlikely in practice, because `rebuild_for_gate` has just checked HEAD against the base.
- NEEDS-HUMAN [human] — The backstop at `template/src/pdca_harness/driver.py:211-213` runs for every `driver.run_issue` caller outside a flow, not only `pdca run`. That includes `pdca cleanup`'s `_discontinue` (`template/src/pdca_harness/cleanup.py:169`): when `signoff.record` does not take (a SUMMARY without canonical §9, the case that code exists for), the bundle stays AWAITING_SIGNOFF, and cleanup would then run the settled rows and possibly the reviewer leaf, and overwrite SUMMARY.md through `explicit=True`. It also includes `pdca signoff` (`template/src/pdca_harness/cli.py:1604`). Brief Design §5 places the backstop in `run_issue`, so this follows the brief. Whether a reconcile verb should pay for hours of gate rows is a scope call. Severity: P3.
- Duplicate lines when accept is refused. `driver.accept_refusals` (`template/src/pdca_harness/driver.py:393`) concatenates `settle_blockers` with §6's open rows. §6 already holds a "NEVER RAN" item for each pending row (`assemble._pending_items`), so `pdca signoff`, `pdca run` and the flow report print each pending row twice in slightly different wording. This is cosmetic (P3), not a correctness issue.
- Reuse: `state.write_whole` (`template/src/pdca_harness/state.py:346`) is a second copy of the temp-sibling + `os.replace` writer in `autoiterate._write_ledger` (`template/src/pdca_harness/autoiterate.py:292-299`). The new version is the more careful one: it removes the temp file on failure and does no newline translation. The ledger writer could call it. Optional (P3).

No other findings. `row_rounds` warns on every consumer of a row, and its duplicate-id scan is O(n²). That is deliberate (warn wherever the row is read) and negligible at `[[gates.checks]]` sizes.

<!-- pdca:leaf-complete -->
