# Plan cases: issue 710 / signoff-session-cannot-grant-an-outcome

I checked these inputs: §9 after the session (unchanged, forged outcome, other fields changed, removed or doubled), the `signoff-decision` file (absent, valid, refused by C6 or the same-wave check, parked), how the session ends (returns, raises, `KeyboardInterrupt`, SIGKILL), the session shape (single, batch chunk, stub, decision recorded beforehand, auto-iterate), the outcome token (all five), the reviewer and builder family values (set, unset, `other`/unknown, stub, variant or escalation rung), and `same_family_reason` (absent, blank, wrong type, set while the families differ).

The brief is unusually thorough on cases. It states one fail-closed rule: "if the driver cannot show that §9 is as it was before the session, the bundle is not COMPLETE and is not published". Most cells are covered by a named leg or by "as today". Two groups of cells are still left for Do to decide. A third is minor.

- NEEDS-HUMAN — **The fail-closed rule names a result but no mechanism, and the one fallback the brief names can itself fail and leave the bundle COMPLETE.** The bundle's state is read only from disk. `state.py:546-554` returns COMPLETE whenever `signoff.is_set(SUMMARY.md)`, and the Invariant line forbids a side record. So "not COMPLETE" can only mean that §9 on disk gets changed back, or that `SUMMARY.md` is moved away. The brief does not say what happens when neither works:
  - (i) Putting §9 back fails with an `OSError`.
  - (ii) §9 is doubled or headless and still parses as set, and the brief sends it to `flow._repair_unsignable`. But `_repair_unsignable` returns `None` with the file left in place when `_quarantine_summary` cannot move it ("could not be moved aside", `flow.py:133-138`).
  - (iii) The session raised `KeyboardInterrupt` and the put-back step itself raises.

  In the single-issue flow, a `None` breaks the loop at `flow.py:927-928`, and then `final == state.COMPLETE` publishes at `flow.py:937-941`. The rule says "is not published", but nothing in the brief names the check before publish that enforces it. A later `pdca flow` or beat also sees COMPLETE from disk. **Suggested fix:** name the last resort for "cannot restore and cannot quarantine". For example, the publish step checks a marker the driver writes before the session and removes only after it has verified §9. Or that state is simply out of scope, like SIGKILL (#854). Then add a criterion leg or an explicit out-of-scope line.

- NEEDS-HUMAN — **An empty or unknown family is read three different ways in the target. The brief settles only the reviewer side, so doctor (d) and the §6 row (e) can disagree on the same instance.**
  - The brief: "an empty family read the way the harness reads it for that leaf (an unset reviewer family is claude, `leaf_confine.py:1007`)". But there is no single harness reading:
    - `leaf_confine.py:1007` maps empty to `claude`.
    - `families.resolve` maps empty to `generic` (`families.py:169-173`).
    - The reviewer prompt prints `cfg.reviewer.family or 'stub'` (`leaves.py:6546`).
  - For the **builder**, Do records the raw `builder.family` in telemetry (`leaves.py:3297`). So a base builder with no family set records `""`, which `_resolved_builder_family` returns as "unknown" (`leaves.py:6647-6662`). The brief's §6 cell then says "not recorded → the row says the builder's family is unknown". With the same config, doctor would read that builder as claude and fail REQUIRED against a claude reviewer, while every Check writes "family unknown" instead of "not independent".
  - It is also unsaid what happens when both sides are copier's `other` choice (`copier.yml:181-197`, "Other / not yet wired"), or are the same undeclared name. Compared "trimmed and case-folded", they are equal, so doctor fails REQUIRED, although `other` names no vendor.

  **Suggested fix:** give one rule for empty builder and reviewer families that is shared by (d) and (e), and say how `other`/`generic`/unknown names compare: equal, unknown → WARN, or not compared.

- NEEDS-HUMAN — **Minor cells in §9 and config.**
  - "Other §9 fields filled in but no valid outcome → … the driver's own record overwrites them" only covers the case where a `signoff-decision` exists. With no decision file, `signoff.record` never runs (`flow.py:187-190`). The brief does not say whether the changed by/date/delta lines are restored or kept. Under the rule as written, "cannot show §9 is as it was" would apply, which is harmless at AWAITING_SIGNOFF but should be said.
  - `same_family_reason` set while the families differ (a stale exemption) is not addressed for either the doctor row or the §6 row. "OK" is presumably meant, but quoting or ignoring the reason is Do's guess.

Everything else is covered by a criterion leg, "as today", or an explicit out-of-scope line:
- the batch chunk, including raising sessions (`flow.py:4311-4325`)
- a decision recorded before the session (`flow.py:687-729`)
- stub sign-off (`leaves.py:7778`)
- C6 and same-wave refusals under (b) ("exactly as it would have been")
- `pdca signoff` from another shell
- SIGKILL and bundles outside the session (#854)
- variant and escalation rungs
- a blank or wrong-type reason

The reviewer has no fallback at run time (`run_review` uses only `cfg.reviewer`), so the §6 row's reviewer side has no further cells.

<!-- pdca:leaf-complete -->
