# Advisory code review — issue 918 / sizer-writes-before-do-hold (iteration 4)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I read `patch.diff`, `brief.md`, `check-gates.json` and `gate-logs/`. Every line reference is to the patched tree at `$PDCA_TARGET`.

**Correctness: I found no new P1 or P2 defects.** I traced each path of the new sizer provenance code:

- **Pass outcomes.** `_sizer_pass` handles a clean exit, an `Exception` and a `BaseException` (`template/src/pdca_harness/leaves.py:2519-2562`).
- **Pre-launch hold.** `_sizer_hold` refuses before spawning when the bundle cannot be listed, cannot be written to, or has an unreadable entry (Do's own paths included).
- **Audit.** I checked `_sizer_audit` for planted, changed, went and unseen entries, and for an unlisted bundle.
- **Verdict discard.** `_discard_verdict` / `_empty_in_place` open with `O_NOFOLLOW`, match the inode, and require `nlink == 1`.
- **Stamp.** `_stamp` writes to a temp file and renames it into place, so it never writes through a link (`:2491-2516`).
- **Cache.** The cache only reuses a verdict that passes `_verdict_reusable` (`:2374`, `:2726`).

All four implementation findings carried forward from round 3 are handled:

- An unreadable Do-owned test path is refused before launch (`:2625`, using `_unreadable(before, [])`).
- A verdict that cannot be looked up is reported as `"unseen"`, never as discarded (`:2763-2780`).
- A Do-owned path the sizer deleted is reported as "went" and does not trigger the "Do NOT trust" warning.
- A rubric snapshot the sizer removed is refused without the "Do NOT trust" warning.

The tests cover each of these, plus the advisory-failure branch (`FORGE; exit 3`). The only caller of `run_sizer` that spawns a model is `plan_policy.py:164`, and only when `before_do` is true. The Check-time path uses `current_sizing` and is unaffected.

**T3 gate.** Both legs of the advisory T3 failure are the same failures seen in earlier rounds, and neither touches the sizer:

- The root-suite leg is `test_render_and_run.test_render_then_slice`, where the leaf exited on a transient `overloaded_error 529` (`gate-logs/T3-suite.log:83-95`).
- The driver-suite leg is the interactive publisher `PATH` assertion in `test_leaf_workspace_admission` (`gate-logs/T3-suite.log:2107`, `:5914`).

None of the failures is in `test_sizer_provenance` or `test_sizing`.

## Findings

- NEEDS-HUMAN [human] — **(P3, reuse/composition) A second audit routine alongside the builder's.** The brief's "Citations expected" says: "apply the provenance rule the builder already has, don't invent a second one". The patch reuses the builder's primitives (`_fingerprint`, `_take_hold` / `_Hold.settle`, `_scrub_planted`, `_put_back_said`, `_refuse`). The comparison itself, though, is a new `_sizer_audit` (`template/src/pdca_harness/leaves.py:2666-2713`) with its own `_named_owned` fallback for an unlisted bundle (`:2649`). It sits beside the builder's `_audit_bundle` / `_audit_known` (`:3509`, `:3531`), and the two rules now differ:
  - The sizer audit compares Do-owned paths and takes them out; the builder's leaves them to Do.
  - When the bundle cannot be listed, the sizer audit looks for every fully spelled-out owned name; the builder's looks only for the close marker.
  - It adds a "can no longer be looked up" category (`_there`) that the builder path lacks.

  Each difference has a reason the comments give: the sizer may write nothing but `sizing.json`. But a future fix to one audit will not reach the other. Someone needs to decide whether to accept the parallel routine, or to fold the sizer case into `_audit_bundle` / `_audit_known` behind a parameter. A follow-up issue would cover it. It is not build work for this round.
- **(P3, efficiency; follow-up issue at most)** Every sizer pass that misses the cache does a lot of reading. It fingerprints every owned top-level entry, including all `iteration-v*` archives and `sources/`, and reads their bytes into memory through `_take_hold` (`template/src/pdca_harness/leaves.py:2615-2626`). After the pass it fingerprints all of them again (`:2696-2698`). With an escalation this happens twice per beat. The builder's hold does the same work, so this follows existing design rather than adding a new cost class. It only matters on bundles with many archived iterations.

Neither lens turned up anything else.

<!-- pdca:leaf-complete -->
