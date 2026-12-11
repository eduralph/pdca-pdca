# Advisory code review — issue 918 / sizer-writes-before-do-hold

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. All line numbers refer to the patched tree at `$PDCA_TARGET`.

## Findings

- NEEDS-HUMAN [impl] — **A Do-owned path that was there at launch and that the sizer deleted is reported as "could NOT be put back", and the bundle is marked untrusted (P3).**
  - **Where:** `template/src/pdca_harness/leaves.py:2617-2623`, in `_sizer_audit`.
  - **What happens:** an entry of `before` that is gone after the pass (`there` is False) and was not absent at launch goes to `changed`, even when it is a Do path (`_left_to_do`). An example is the brief's test path, such as `tests/test_x.py`. `_take_hold` never holds Do paths (`leaves.py:3693`), so `_Hold.settle` files the entry under `lost` (`leaves.py:3714-3730`). `_put_back_said` then prints "could NOT be put back: put those right by hand now", and `_after_sizer` adds "Do NOT trust that state" (`leaves.py:2737-2738`).
  - **Why it matters:** the builder's rule never counts a missing Do path as changed (`_audit_bundle`, `leaves.py:3444`: `not _left_to_do(n, owned)`). Do rebuilds those files anyway. The behaviour fails closed, which is correct, but the wording is wrong and diverges from the peer rule. It is rare in practice, because a PLANNED bundle seldom holds a test path at launch.
  - **Suggested fix:** for `_left_to_do(n, owned)` entries that are now gone, report them as "removed by the {label}" (they are still a finding) instead of sending them through `settle`. Add a test cell: a test file in the bundle at launch, plus a sizer that runs `rm`.
- `template/src/pdca_harness/leaves.py:2510-2515` (`_sizer_pass`, the `except BaseException` arm): `contextlib.suppress(Exception)` swallows the `DoRefused` that `_after_sizer` raises. The refusal line is still printed by `_refuse` (`leaves.py:3165`), and the original interrupt goes on. `test_a_sizer_stopped_after_planting…` (`template/tests/test_sizer_provenance.py:249`) pins this. The design is fine; no action needed.
- `template/src/pdca_harness/leaves.py:2493-2508` (`_stamp`): writing to a temp file and renaming it over `sizing.json` is correct. `.pdca-stamp-*` matches no `state.EVIDENCE_OWNERS` pattern (`state.py:228-281`), so a temp file left behind after a crash is not state. This is the same approach `_REMOVING_PREFIX` already uses (`leaves.py:3125`). No finding.
- **Reuse:** the patch reuses the builder's own machinery rather than a second copy of it: `_fingerprint`, `_take_hold`/`_Hold.settle`, `_scrub_planted`, `_put_back_said`, `_refuse` and `_left_to_do`/`_is_snapshot`. `_sizer_audit` (`leaves.py:2596-2624`) does partly repeat `_audit_bundle`/`_audit_known` (`leaves.py:3424-3469`), but the rules really do differ (no `held` set; Do paths and `sizing.json` handled differently). Merging them would make the builder's path harder to follow, so I am not raising it. **Efficiency:** `_sizer_hold` reads every held entry into memory, `iteration-v*` archives included, once per pass, so twice when an escalation runs. This happens only when the cache misses, and the builder's hold does the same work, so it is acceptable.
- **Gate evidence:**
  - **T3** (`gate-logs/T3-suite.log`): 3 failures across the two suites — `test_render_then_slice` (`:83`, a leaf `overloaded_error 529`) and `PublisherLeafEnvironment…interactive=True` (`:2106`, `:5914`). These are the infra and publisher-`PATH` failures the carry-forward already confirmed on base (`gate-logs/T3-suite.log:2117`, `:5925`). No test in `test_sizer_provenance` or any sizer suite fails. Nothing here was introduced by this diff.
  - **C4** (`gate-logs/C4-verify.log`): red before the fix, green after. That log's "FAILED (failures=27)" is the red leg; its last line is the PASS verdict.

The diff is otherwise clean on both lenses. I found no correctness bug that would change the outcome of a refusal, a put-back or the cache.

<!-- pdca:leaf-complete -->
