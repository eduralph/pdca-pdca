# Advisory code review — issue 865 (merged-into-checks-patch-digest)

Lens: correctness bugs the patch introduces, plus reuse / simplification / efficiency.
Grounded on the patched target at `$PDCA_TARGET`. Gates: C4 and T3 pass (`gate-logs/`).

I found no correctness bug that needs a human, and no NEEDS-HUMAN item. The release rule
has one definition (`merged.for_this_patch`, `template/src/pdca_harness/merged.py:282-291`,
sharing `_is_this_patch` with `marked_for_this_patch`, `merged.py:273-279`). It is read once
at the release (`merged.py:142-149`) and reached by every caller through `flow._released`
(`template/src/pdca_harness/flow.py:1432-1438`; callers at `flow.py:1267` and `flow.py:2330`).
Publish writes a fresh record, so a re-publish drops a stale `merge_eligible_patch` along
with the old digest (`template/src/pdca_harness/publish.py:438-453`). There is no import
cycle: `merged.py` imports only `state` and `config` (`merged.py:48-49`), and publish computes
the digest from the same file `git apply` pushes (`publish.py:393`). The iteration-2 fix for
the `Onto branch` note is in place (`flow.py:1463-1470`).

These minor findings are advisory only. None of them blocks:

- `template/src/pdca_harness/flow.py:1312-1313` with `flow.py:1511`: in stack mode, every
  older-attempt prerequisite costs a second `gh pr view`, per dependent. `merged.merged_into`
  has already read the same PR's state (`merged.py:129`), and `_older_attempt` reads it again
  to word the step. Unlike `lacks` (`flow.py:1216`), nothing caches it per prerequisite. This
  only runs for a record whose digest differs, so the cost is small. A
  `(p.name, repo, base) → way` cache next to `lacks` would cut it to one read per
  prerequisite per wave.
- `template/src/pdca_harness/flow.py:1331-1342`: in stack mode, a dependent with one
  older-attempt prerequisite and one plain unmerged prerequisite now gets **two**
  `flow: issue_D held` lines (the `elif unmerged:` line and the new `older` line). Before, it
  got one. This matches how `busy` already prints its own line (`flow.py:1343`), and the new
  tests filter on both names (`_older_held`), so nothing breaks. But any tooling that
  counts one held line per dependent would see two. This is cosmetic.
- `template/tests/test_flow_out_of_batch_prereq_hold.py` `_older_held`: the negative check
  `"drop issue_P" not in line` passes without exercising the squash path. In that offline
  module, the record counts, so `_uncounted_squash` returns before any read
  (`flow.py:1545-1548`), and its checkout fetch would fail closed anyway. If someone later
  changed `_uncounted_squash` to return a merge commit for a counting record, this test would
  not catch it. The brief allowed this case in `test_stack_squash_merge.py` (real git) instead.
  It was left out of that file, likely because 861 conflicts with it. This is a weak test,
  not a code bug.
- `template/src/pdca_harness/flow.py:2290`: the pre-wave walk's `takes()` still checks only
  `merge_eligible_patch` (`marked_for_this_patch`), while the release now also checks
  `patch_digest`. No writer can make the two differ: both are written in the same run, and
  publish rewrites the whole record. So the walk cannot merge a PR that the release then
  refuses, unless a record was edited by hand. Calling `merged.for_this_patch(p, rec) is True`
  there as well would leave one definition of "this patch". This is optional.
<!-- pdca:leaf-complete -->
