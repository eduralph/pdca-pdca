# Advisory code review — issue 1127 (flow-hold-publish-of-do-named-sibling)

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. Advisory only, so none of this blocks accept.

**Verdict: no P1 or P2 correctness defect found.** The plumbing covers every way a Do can end, as the brief asks:

- **Before a retry (`_RetryHalt`):** `_hand_named` is called at `template/src/pdca_harness/leaves.py:7494`.
- **Builder's `finally`:** it is called again at `leaves.py:7557`. That call runs before the copy-in refusal and before the builder's own failure or `raise err` moves on.

**Flow filtering.** `flow.py` filters held bundles at three points: the wave entry, `_runnable`, and the `complete` list (`flow.py:5044-5046`). The later steps all derive from `complete`:

- the draft/T4 pre-pass;
- `_publish_bundle`;
- `accepted`, and through it the stack fold;
- the merge `attempt`.

A held bundle never enters `published`, so later waves cannot reach it either.

**Thread safety.** `cfg.do_named` is swapped in and out with try/finally around `_drive_wave`, the same way as `defer_settled_rows`. `_DoNamed` takes a lock for the lane threads. No `dataclasses.replace`, `copy` or `deepcopy` of `Config` exists in `src/` that would drop or choke on the new `init=False` callable.

**Exit codes.** `cli._results_rc` (`cli.py:799-804`) treats any reason outside its fixed sets as a generic hold. So `UNTRUSTED_HOLD` gives exit 3 for a COMPLETE bundle and 1 for one that is not COMPLETE, matching the docs text without a change to `cli.py`.

**Red leg.** `gate-logs/C4-verify.log` shows the red leg failing on the actual publish assertion (`'2' unexpectedly found in ['2'] : issue_2 was published`) in every cell except `--no-publish`. That cell fails on the missing hold line, which is the only thing it can assert. So the red is not just a wording mismatch.

## Findings

- `template/src/pdca_harness/flow.py:4591` — **Wrong advice for a held bundle that is not COMPLETE (P3, wording).** The hold line always ends "Check it by hand … then `pdca publish {iid}`". In the root-not-checked case (`_hold_named` at `:4564` loops over every bundle of the run), that line is also printed for bundles that are still PLANNED:
  - bundles of later waves that were never built;
  - the refused bundle A itself.

  For those, `pdca publish` is the wrong next step. The `later` clause already branches on `state.state(d)`; the "what to do" clause should branch the same way, for example "then re-run `pdca flow <id>`" when the bundle is not COMPLETE. Fail-closed behaviour is right; only the advice misleads. A follow-up issue is enough for this.
- `template/src/pdca_harness/flow.py:1314-1316` — **Repeated `cfg.find_bundle` calls (simplification).** `cfg.find_bundle(dep)` is called twice per dependency, once to build `named_deps` and once to filter `deps`, and each call does up to two `exists()` checks. Resolving once (`names = {dep: cfg.find_bundle(dep).name for dep in deps}`) and deriving both lists from that would be cheaper and simpler. It is not a hot path, so this is minor.
- `template/src/pdca_harness/flow.py:4574` / `:4596` — **Duplicated path matching (reuse).** `_same_path` repeats the "as written, made absolute, or as resolved" comparison that `_DoNamed.covering` already does inline (`flow.py:~4538-4548`). It only picks the wording of the hold line, so drift between the two cannot affect *whether* a bundle is held. One small shared helper would keep them in step, but this is optional.
- `template/src/pdca_harness/flow.py:1313-1316`, `:1573-1580` — **Weaker hold for a transitive dependent (P3, behaviour note).** A bundle held through `named_deps` (dependent C of a named B) is not added to any `held*` collection. So a second-level dependent D (`Depends on: C`) is held by the generic "unmet prerequisite" rule (C is PLANNED), not by a #1127 hold line. It is still never built or published, which is fail-closed and correct, and the run exits 1 because C is unfinished. But D's line does not trace back to the untrusted B. The brief asks for "the same reach as an unpushed bundle's" (#593), whose hold chains down. None of the required cells (a)–(g) covers this; a follow-up issue reference is enough.

No NEEDS-HUMAN items. Nothing found on either lens needs an architectural decision.
<!-- pdca:leaf-complete -->
