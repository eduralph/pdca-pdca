# Advisory code review — issue 923 (iteration 9)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
I read the patched tree at `$PDCA_TARGET` (`merge.py`, `remark_round.py`, `merged.py`,
`publish.py`, `flow.py`) and the resolve test file, and checked the gate logs (T3: 3140 tests OK;
C4 red-then-green).

## Correctness

I found no correctness bug that needs a human or another Do pass. What I checked:

- Iteration-8 item 1 (a thread on another PR) is closed. `_thread_state` reads
  `pullRequest { url }` on every page and returns `{"on": url}` before it looks at any comment
  (`template/src/pdca_harness/merge.py:1048-1056`). `_round_replies` stops on that before any
  mutation, and also before any `declined` write (`merge.py:1342-1347`). The regression test is
  at `template/tests/test_merge_remark_round_resolve.py:2060`.
- Iteration-8 item 2 (an incomplete `ended` entry) is closed. `_round_entry` now needs a round
  number, a commit sha and a real `YYYY-MM-DD` date (`template/src/pdca_harness/remark_round.py`,
  `_round_entry`), and `_round_end` checks its own entry with `end_entry` before it writes it
  (`merge.py:1599-1604`). The wrong-base test covers five broken shapes as subtests
  (`test_merge_remark_round_resolve.py:1402-1429`).
- Write order in `_round_replies` is right. Every host read and every person / other-PR check
  runs for all acting threads before the first write or mutation (`merge.py:1329-1358`), and
  each status is written before the next call (`merge.py:1360-1427`).
- In `_round_end`, a failed `ended` write rolls back only the in-memory key. The
  `merge_requested` entry popped just before it is still on disk, so a re-run only waits
  (`merge.py:1605-1610`). That is safe.
- The pin under `merge_requires = "required"` (`merge.py:2035`) can only be a sha. `_holds`
  returned "" for that head, so it had passed the `_SHA.fullmatch` check (`merge.py:1091`).
- I wondered whether a round bundle added to `held_round` before wave 0
  (`flow.py:3635`) could skip `published.add` at `flow.py:3773` and be published a second time
  in a wave. It can't: `takes()` only picks COMPLETE bundles, and COMPLETE bundles are never in
  the drive set (`_finished_named`, `flow.py:1439-1449`). So nothing is wrong there.

## Low-severity notes (no action needed)

- `template/src/pdca_harness/merge.py:1055`: the PR check compares URLs as exact strings. If the
  repo is renamed or moved after publish, the host returns the new canonical URL, so every
  addressed thread stops as "on another PR". The stop line then points at the record's
  `threads`, not at the rename. This fails closed (nothing posted), so it is safe, but the
  advice could mislead. You could add "or the repo was renamed" to the line.
- `template/src/pdca_harness/flow.py:1827-1834` (`_reply_stopped`, called at `flow.py:1879`):
  in a dry run (`dry=True`), the line says the merge "was stopped by the reply step … (see the
  `merge:` line above)". The line above is actually `merge --dry-run — …: would refuse`. This is
  wording only.

## Reuse / simplification (optional, carried from iterations 6-8, still not done)

- `template/src/pdca_harness/merge.py:1636-1659` vs `merge.py:1257-1313`: `_round_plan`
  repeats `_round_replies`' preflight step by step: `_round_commit`, host parse,
  `MERGE_REQUESTED`, `reply_threads`. The two use the same helpers, so they agree today, but
  the order of the checks is written twice. One shared preflight helper would stop the dry run
  from drifting from the live run. The sign-off already marked this optional.
- `template/src/pdca_harness/merge.py:1292-1294`: the queued path builds its own "done" set of
  statuses. That repeats `_judge`'s `"done"` rule (`merge.py:1186-1188`). Reading the leftover
  threads off `_judge`'s plan would keep one definition. The same goes for the
  `mine` / `finished` strings, which are rebuilt at `merge.py:1169-1170` and `merge.py:1326-1327`.
- The `urlsplit(pr_url).hostname` + `ValueError` parse now appears three times
  (`merge.py:678`, `merge.py:1263-1266`, `merge.py:1639-1642`). A small `_host(pr_url)` helper
  would cover all three.
- `template/src/pdca_harness/merge.py:663-665`: the reflow of the `_review_threads` docstring
  left a broken line ("with the end cursor of" / "the page before it"). Cosmetic.

No NEEDS-HUMAN items. Both lenses are clean apart from the optional notes above.

<!-- pdca:leaf-complete -->
