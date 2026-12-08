# Advisory code review — issue #920 (own-bundle put-back)

Scope: `patch.diff` checked against the target at `$PDCA_TARGET`. That tree's head is
`e24acfd`, the "pre-fix base 71eeff3", so all `leaves.py` line numbers below are the
patched lines in that tree. This review only advises; it does not gate.

## Correctness

The main paths look sound.
- `_RetryHalt` (`template/src/pdca_harness/leaves.py:2622`) subclasses `BaseException`, so it gets past the
  wrapper's `except Exception` (`leaves.py:919`) without settling the record. `_do_build_command`
  catches it ahead of the `OSError`/`BaseException` handlers (`leaves.py:3600`).
- `_Hold.settle` counts an entry as put back only after its fingerprint matches the launch listing
  again. `_put_back`/`_put_back_tree` write under random short names and never raise an `Exception`.
- The 64 MiB order comes from `before`, sorted by name with `brief.md` first, so it does not depend on
  `os.listdir` order (`leaves.py:3064-3087`).

I found nothing that breaks the brief's cases. Remaining points:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:2886-2892` (`_swap_in`): if the target is or
  becomes a directory, it is first renamed aside (`:2887`). It is renamed back only on `OSError`
  (`:2890`). A `KeyboardInterrupt` between `os.rename(p, aside)` and `os.replace(tmp, p)` leaves `p`
  missing. Then `_put_back_tree`'s `except BaseException` (`:2950`) deletes `tmp`, which is the held
  good copy, so `sources/` or `iteration-v1/` is gone, not just left changed. A gone
  `iteration-v*/` changes the iteration number (`driver.py:363`). The window is a few syscalls and
  needs a second Ctrl-C during the put-back that follows a first one. The fix is cheap: catch
  `BaseException` for the rename-back in `_swap_in`, or skip the `tmp` deletion once the aside rename
  has happened. Severity P3.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:3027-3038` (`_Hold.before_retry`) /
  `docs/04-do.md:397-398`: before a retry, only `audit.changed` is put back. Entries attempt 1
  *planted* (new top-level audited names, such as a `plan-advisory-cleared.json` that was absent at
  launch, a new `plan-advisory-*.md`, or `iteration-v9/`) and Check/sign-off files it `held` stay in
  place while attempt N runs. The end-of-Do audit still scrubs them and refuses, so nothing reaches
  BUILT. But the doc sentence "a retry reads the bundle, `brief.md` included, as it was at launch" and
  the docstring at `:3028-3029` claim more than the code does. Either narrow the wording to "every
  entry that was there at launch", or scrub plants before the retry and carry them to the end-of-Do
  line, as `restored` already is. Severity P3.

## Reuse, simplification and efficiency

These are notes only, not NEEDS-HUMAN.
- `template/src/pdca_harness/leaves.py:3080-3087` (`_take_hold`) reads every held byte a second time,
  just after `_bundle_listing` (`leaves.py:2779`) hashed the same files. That is up to about 64 MiB
  read twice per Do launch. The fingerprint could be derived from the held bytes instead. The double
  read also leaves a small window in which the held bytes and the listing can disagree. That fails
  closed, as "not put back", but is avoidable. Severity P3.
- `template/src/pdca_harness/leaves.py:2866-2876`: the patch moves `_scrub_planted`'s inline delete
  into a new helper, `_delete_aside`, and reuses it. This is a good dedup, and it uses `_lmode`, so a
  linked directory is never followed into. No action needed.

## Tests

- `template/tests/test_do_input_hold.py:480-497`: the failing-put-back retry cell runs the real wrapper
  (`patch="_invoke"`). It checks spawn count 1, `DoRefused` rather than `LeafError`, an unsettled
  `build.error.log` and exactly one line (`_one_line`, `:219-223`). These assertions can fail on the
  base, and C4 records red-then-green. One gap: no cell checks the brief's
  `_drop_output_dir(cfg, out, only_if_empty=True)` requirement on the halt path (`leaves.py:3612`).
  The code does it; only the test is missing. Severity P3, not NEEDS-HUMAN.

## Gate evidence

- The T3 failure is not caused by this diff. `gate-logs/T3-suite.log:3483-3500` shows one failure,
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  with a `PATH` mismatch between the publisher's git probe and the leaf environment. The root-suite
  `test_render_then_slice` failure (`:83-89`) runs that same driver suite in the rendered instance.
  None of the diff's code (Do launch, audit and put-back) touches the publisher environment, and that
  test file is unmodified. Severity P3, not NEEDS-HUMAN; worth re-running on a clean host.

## Base

- NEEDS-HUMAN [human] — `template/src/pdca_harness/leaves.py:2903` (`_put_back`, written fresh in
  this patch): the tree this was built and gated on is `e24acfd`, "pre-fix base 71eeff3". The brief
  says that is the #950/#932/#917 fold *without* #1029. But the brief says `Depends on: 1029`, that
  Do "never builds on an unaccepted #1029", and that it should reuse `leaves._put_back` if the fold has
  it. So this patch's launch-block hunks (`leaves.py:3560-3660`) and its own `_put_back` may conflict
  with or duplicate #1029's accepted form once the patch is folded. C4 also ran on this base, not on
  the `$PDCA_VERIFY_BASE` fold the criterion names. Someone needs to confirm the base is right, or
  rebase onto the #1029 fold.
<!-- pdca:leaf-complete -->
