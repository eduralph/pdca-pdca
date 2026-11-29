# Advisory code review — issue 923 (reply, resolve, merge for a remark round)

Lens: bugs the patch adds, plus reuse and simplification. Line numbers are on the patched
tree at `$PDCA_TARGET` (`template/src/pdca_harness/`).

**Result: no correctness bug found, and nothing needs a human.** The notes below are
optional cleanups. None of them blocks.

## What I checked and found sound

- An unreadable `remark-round.json` still fails closed in `_merge_one`. `remark_round.read`
  returns `{}` for a record that exists but can't be parsed, so `in_round` is True,
  `pushed_entry({})` is `(None, "")`, and the bundle is refused
  (`merge.py:1760-1766`). It is never treated as a close/no-fix (`merge.py:1769`).
- `merged.is_merged` returns False for a round that has not ended (`merged.py:75-77`). So
  the `is_merged` skip at `merge.py:1818` can't jump over the reply step or the end check
  for a PR that already reads MERGED.
- The reply step checks every thread before it posts anything. It judges the record
  (`_judge`), reads the viewer, then reads every acting thread and looks for a person's
  comment (`merge.py:1310-1340`). Only then does it make the first mutation. Each status is
  written before the next call. This follows the repo's rule to validate before the first
  write and to save each result before the next step.
- `waited` is set on both `merge_requires` paths before `_round_end` uses it
  (`merge.py:1911`, `:2061`). The `"required"` pin can't be empty: `_round_on_head` already
  refused an empty head or one that isn't a sha (`merge.py:1074-1083`).
- The new strict mode of `_review_threads` (`every=True`, `merge.py:690-694`) only changes
  behaviour when the flag is set. The default caller works as before.
- `_merge_rounds` can't loop forever. Each `"again"` needs `open_round` to open a new
  round, and the cap and the pass pool limit that. Its handling of `NOT_ENDED` and
  `REPLY_STOPPED` matches the return codes `merge_wave` passes through (`merge.py:211-216`).
- The tests cover the risky paths: the head pin under both `merge_requires` values
  (`tests/test_merge_remark_round_resolve.py:1270`, `:1840`), a queued merge, a failed
  `merge_requested` write, a squash merge proven through `refs/pull/<n>/head`, a person's
  comment, our suffix posted by someone else, and a thread list that can't be read in full.
  The gate logs show the suites green (`gate-logs/T3-suite.log`: 3136 tests OK) and the fix
  red before, green after (`gate-logs/C4-verify.log`).

## Optional cleanups (advisory, not routed)

- `merge.py:1074` (`_round_on_head`) and `merge.py:1412` (`_merged_holds`) repeat the same
  steps: check the head is a sha, return early on equal shas, find the checkout from
  `publish.json`'s `repo`, then call `_contains`. They differ only in how they fetch:
  `_fetch`/`_have` in one, `refs/pull/<n>/head` in the other. One shared helper that takes
  the fetch step as an argument would remove about 15 duplicated lines and keep the two
  error messages in step.
- `merge.py:1253` and `merge.py:1636`: `_round_replies` and `_round_plan` both run
  `_round_commit`, parse the host with `urlsplit`, and call
  `reply_threads` + `_judge` in the same order. `_round_plan`'s docstring says this is on
  purpose, so the dry run never plans what the live step would refuse. A small shared
  "preflight" function would keep that promise by design instead of by copying.
- `merge.py:1811-1816`: when the record has `merge_requested`, the dry run returns 0
  (`"wait"`). In a dry run `merge_wave` then goes on to the next members, while a live run
  stops on them with `NOT_ENDED` if the PR still reads OPEN. That's the hopeful reading a
  dry run normally takes, and the `"wait"` line says so. Worth one sentence in the
  docstring so nobody reads the later dry-run merge lines as a promise.
- `merge.py:1412-1456` (`_merged_holds`) reads `publish.json` again with
  `publish._publish_record(d)`, although `_round_end` reads the same record at `:1572`. That
  is one extra small file read per round end, so the cost is negligible. Passing the record
  in would make it clear both checks look at the same record.

<!-- pdca:leaf-complete -->
