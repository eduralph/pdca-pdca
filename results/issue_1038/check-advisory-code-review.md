# Advisory code review — issue 1038 (unconfined builder, sibling bundles)

Lenses: bugs the patch introduces, and reuse / simplification / efficiency. All lines are on the patched tree at `$PDCA_TARGET`. This review is advisory and does not gate.

On correctness I found no blocking bug. I traced these paths:

- **Retry path:** `prompt_for` sets `outside`, raises `_RetryHalt`, and the `finally` block skips a second walk, so the sibling is named once. See `leaves.py:7477-7482` and `:7537-7538`.
- **Failed or raised builder:** the sibling lines are printed inside `_siblings_changed` (`leaves.py:7008`). They still appear when the caller drops the return value.
- **Grouping:** `_bundle_under` and the `parents` skip handle a new `completed/issue_N`, a sibling moved away and a sibling replaced by a link.
- **Fail-closed branches:** each branch in `_sibling_walk` and `_sibling_record` either refuses or names the root. None of them returns "unchanged".
- **Confined Do:** no walk (`leaves.py:7417`). `AConfinedDoWalksNothing` covers this.

Gates: C4 is red before the fix and green after it (`gate-logs/C4-verify.log`, 45 of 51 tests fail on the reverted tree). T3 and host-ci-docs pass.

Findings (all P3, cleanup only):

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:7537-7538` (P3, efficiency, and refusal text): **the bundle root is walked twice when a retry is not spawned for a non-sibling reason.**
  - `_RetryHalt` is always raised from `prompt_for` before the next attempt spawns.
  - When the check before a retry walked the root and found nothing (`:7477-7479`), `outside` stays empty. The halt can then come from `between`, `hold.before_retry` (`:7483`), the seed (`:7488`) or TMPDIR (`:7494`). In each of these cases the `finally` block passes `watch` again and does a second full walk of the bundle root.
  - No builder ran between the two walks, so the second one can only pick up a concurrent write.
  - The `_RetryHalt` handler builds `why` from `outside` only (`:7551-7555`), so whatever the second walk finds is printed but left out of the refusal text.
  - Possible fix: record in `prompt_for` that the check ran for this halt and pass `watch=None` in the `finally` in that case. The same `outside` test covers it.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:6761-6762` and `:6817` (P3, reuse): **the 6-field identity tuple is written out by hand twice.** `(st_dev, st_ino, st_mode, st_size, st_mtime_ns, st_ctime_ns)` is built in `_led_to` and in `_sibling_walk.read`, while `_lstat_id(..., ctime=True)` builds the same tuple at `:4635-4636`.
  - The walk depends on all three staying the same length and order. The final pass slices `got[:len(top)]` (`leaves.py:6903`), and `_leads_to_dir` reads `got[2]` and `got[-1][2]`.
  - If someone later adds a field to `_lstat_id` and misses one of the copies, every link or root read would compare unequal. That would show up as false "raced" or "changed" refusals, not as a missed forgery.
  - Possible fix: one helper such as `_st_id(st, ctime=True)`, used by `_lstat_id` and by both call sites.
- `template/src/pdca_harness/leaves.py:6972-6981` (P3, minor efficiency, refusal path only): `_sibling_take` walks the whole bundle root, including this Do's own bundle because `own` is `None`, before it refuses for "this bundle does not lie under the root". Checking `own is None` before the walk is cheaper and says the same thing. No human decision needed.

The `[driver].lanes > 1` false positive is already listed in the brief as NEEDS-HUMAN for sign-off, so I have not raised it again here.

<!-- pdca:leaf-complete -->
