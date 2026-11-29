# Adversarial review — issue 923 (merge-mode remark round: reply, resolve, merge)

Two refutations stand. Both are dead ends: the line tells the human to do X, the human does X, and the next run stops in the same place. I reproduced both on the real `StackFoldGit` fixture by subclassing the bundle's own test class. The probes live in this sandbox's `probe/` folder; the target tree was left untouched.

## Refutations

- NEEDS-HUMAN [impl] — **The "merge it by hand" way out is a dead end for a round bundle.** In `template/src/pdca_harness/flow.py:1714-1718`, a published round whose `patch.diff` no longer matches its recorded `patch_sha256` gets the line "…put that patch.diff back, or merge the PR by hand, then re-run" (`by_hand`, `flow.py:1704`). A merge by hand never ends the round:
  - `takes()` still needs `merged.marked_for_merge` (`flow.py:1967`), so the pre-wave walk never takes P.
  - `_runnable` keeps holding Q while `live and not ended` (`flow.py:837`).
  - The docs agree that a by-hand merge does not release dependents (`docs/07-crosscutting.md:1245`), and `ENDS` says not to delete the record (`remark_round.py:140`).

  **Failing case** (probe `probe_wayout.py`): start from `_published()`, add one byte to P's `patch.diff`, then run `flow_ids([Q])`. Q is held with that line. Then `_land(P)`, so the host reads MERGED into `main` with the round commit, and run `flow_ids([Q])` again. Q is held with the same line, there is no `ended` entry, rc is 1, and Q is not built. Nothing a run does will ever end that round.

  The `in_round` branch inherits the same advice from the not-marked line (`flow.py:1706`), the other-target line (`flow.py:1708-1709`) and the unreadable-`patch.diff` line. Each of them also needs `takes()` to pass before a run can end the round. **Fix:** for `in_round`, drop `by_hand` and name a step that actually clears the hold (put back the published `patch.diff`, or set the round's `patch_sha256` by hand). Add one assertion to `test_e_a_round_bundle_is_marked_only_for_the_patch_its_round_published`. Today it only checks the "is not shown to be what its remark round published" part (`test_merge_remark_round_resolve.py:820`), so the wrong advice passes.

- NEEDS-HUMAN [impl] — **A person's comment holds P forever, even after the human resolves the thread.** `_thread_state` reports a person whatever the thread's `isResolved` is (`merge.py:1051`). `_round_replies` stops on that (`merge.py:1268-1272`) before the resolved-elsewhere rule gets a chance (`merge.py:1284`). The stop line ends with `_THAT` = "resolve that, then re-run" (`merge.py:552`, `:1156`).

  **Failing case** (probe `probe_person.py`): use leg (g)'s setup (alice comments in T1) and run `flow_ids([P,S,Q])`. P is held, as expected. Then, at the host, the operator answers alice in T1 and resolves T1. Re-run. You get the same refusal ("a comment on it is by alice…"), statuses `{T1: open, T2: open}`, 0 merges, no `ended`, rc 1, and Q is not built.

  The only ways out are to delete alice's comment at the host or to hand-edit T1's status in `remark-round.json`, and the line names neither. Brief C has two rules that both apply here: "addressed thread the host reports already resolved, no reply of ours → `resolved-elsewhere`, no call" and "a person's comment → not merged **this run**". The code always picks the hold, with no exit. **Fix:** let a thread the host shows resolved, with no reply of ours, take the `resolved-elsewhere` path even when a person commented, since the human's resolve is the human's answer. Or, if the hold must stay, make the line name the step that works (set T1 to `declined` or `resolved-elsewhere` in `remark-round.json`). Add a re-run case either way. The same dead end hits leg (v): our suffix posted by someone else.

## Things I tried to break and could not

- **Red→green evidence.** `gate-logs/C4-verify.log` shows all 46 new tests in `test_merge_remark_round_resolve.py` red with the production hunks reverted. I compared the test-name list against the FAIL lines and none of the 46 stays green. Running the class here with the fix in place gave 46/46 OK; my probes ran green alongside it. The tests drive the real `flow.flow_ids`, `merge.merge_wave`, publish and git, with only `gh` and the leaves stubbed. The stub refuses a `--match-head-commit` that differs from the head it reports (`test_…_resolve.py:307-310`). The re-run legs that seed the hash also go red on the re-run itself (for example `test_a_the_rerun…`: "Lists differ: [] != ['T1']"). The hash that publish writes is used without seeding by `test_a_a_failed_resolve…`'s second run, so `publish.py:723-728` is exercised directly.
- **Fail-open merges.** I looked for a path that merges, or ends a round, without proof:
  - `is_merged` and `merged_into` return False until `ended` (`merged.py:76-77`, `:122-123`), so the `is_merged` skip in `_merge_one` cannot jump past the reply step.
  - Reply-step and end-of-round refusals return `REPLY_STOPPED` (3) or `NOT_ENDED` (2). `merge_wave` passes them through unchanged, and `_merge_rounds` routes them to "no round opens".
  - Under `merge_requires = "required"`, `waited` is defined (`merge.py:1811`) and D still runs.
  - `merge_requested` is written before the post-merge read, so a failed read never leads to a second `gh pr merge` or a `ready --undo`.
  - `end_entry` is tied to the current round number.
- **Dedup / identity.** The suffix and viewer match runs before the bot filter. A signed comment from anyone else counts as a person's. A `replied:<sha>` record with no reply on the host clears to `open` before the reply is posted again. All thread reads, including the person check, finish before the first mutation.
- **Ordering.** The reply step runs before `expected_checks_error`, `_target_base` and the ready-mark, so a later gate can leave threads resolved and the PR unmerged. That is brief A and decision 10, not a defect in this diff.

<!-- pdca:leaf-complete -->
