Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); the review was done with Read, Grep and Glob.

# Plan cases — issue 922 / merge-mode-remark-round-publish

Dimensions I went through: the thread author (bot type × listed login), the change-request read, the `review_bots` value, the round record (`remark-round.json`, including the new `pushed`), `publish.json`, the PR, the branch on origin, the push, the commit hook, the operator's checkout, host CI, the publisher mode, the batch and wave shape, re-runs, and the bytes of `patch.diff` over time.

The brief states one fail-closed default rule (brief:58). Its Cases table (brief:46-57) covers most cells and ties each to a lettered leg. The cells below are still unsaid. For most of them the default rule's second half ("a state that fails no step → the steps above run as written") does not pick an outcome, because no step reads the state at all.

- NEEDS-HUMAN — **The new `pushed` field has no stated shape check. A malformed value is a cell the default rule cannot settle.** Step 2 (brief:27) checks `pinned_head`, `branch`, `pr_url` and `rounds`, but not `pushed`. Step 3 (brief:28) reads `pushed[str(rounds)]`, and `line` (brief:43) has wording only for a sha or for `no-change`. Four states are unsaid:
  - `pushed` is not a dict (a list or a string). Indexing it raises TypeError, or a defensive read takes it as "absent", which pushes a second commit.
  - `pushed[str(rounds)]` is `""`, an int, or a short string. Step 3 says "exists", so this counts as done, but `line` has no wording for it.
  - A `pushed` entry exists for an earlier round number only.
  - `rounds` is 0. `_rounds` accepts `n >= 0` (`remark_round.py:132-134`), so the key `"0"` is legal.

  The brief should say whether a malformed `pushed` refuses at step 2 like the other fields, and what `line` prints for it.
- NEEDS-HUMAN — **The two records can disagree on `pr_url` or `branch`, and the brief does not say which one wins.** Step 7 (brief:32) checks the open PR against "the record's `pr_url`", and the flow's `open_round` takes `pr_url` and the branch from `publish.json` (`remark_round.py:375-378`, `:414-416`). Steps 7, 11 and 12 use "<branch>" without naming a source. A `remark-round.json` whose `pr_url` or `branch` differs from `publish.json`'s fails no step: `gh pr list --head <branch>` can find a PR matching one record and not the other. Name the source for each field, or add "both records agree" to step 2.
- NEEDS-HUMAN — **`patch.diff` is read at four separate times, and only one pair of reads is compared.**
  - Steps 4 and 5 (brief:29-30) check for an empty patch and a gitlink change on the bundle's file.
  - Step 8 then runs a publisher leaf. The flow notes that leaves run from the shared root and can touch bundle artifacts (`flow.py:3522-3526`).
  - Step 9 takes the snapshot.
  - Step 12 compares the bundle file against that snapshot.
  - Step 13 hashes the bundle file again for the merge marker (`merged.patch_hash(d)`).

  So if `patch.diff` changes between step 5 and step 9, the gitlink and empty checks were run on different bytes from the ones that get committed. If it changes between step 12 and step 13, the marker is tied to a patch that was never pushed. Leg (m) covers only a hook that edits `patch.diff` during the commit. Either take the snapshot before step 4, or state that steps 4/5 and the marker hash all use the snapshot.
- NEEDS-HUMAN — **The brief doesn't say where the new hold sits in `open_round`'s order, so two cells are unsaid.**
  - **Rounds off.** `open_round` returns `(False, "")` when `remark_rounds` is 0, when there is no recorded PR, or when there are no threads (`remark_round.py:372-381`). The brief does not say whether the new "the human's to answer" line also prints with rounds off (`remark_rounds = 0`). Leg (d) sets only `review_bots`, not `remark_rounds = 0`.
  - **Re-run on a live round.** `_merge_one` refuses a live round before it unlinks `merge-remarks.json` (`merge.py:791-796` comes before `:805-806`). `merge_wave` then appends the bundle to `stopped` (`merge.py:180-181`), so the flow calls `open_round` again on a live, possibly pushed, round (`flow.py:3571-3573`). It does so with an earlier run's remarks file. Placed early, the hold prints a stale human-thread line, or drops `change_requests` from an old-format file. Placed after `used >= cap` (`remark_round.py:391-395`), it never prints there.

  The brief should name the position (for example "after the knob, record and `_remarks` checks, before the cap"). It should also say what a re-run with an already-pushed round prints.
- NEEDS-HUMAN — **"Other states unchanged" in `line` keeps wording this change makes false.** Brief:43 rewrites only the COMPLETE wording. The non-COMPLETE branch still says "round publish not available yet" (`remark_round.py:168`), and the module docstring says "A later stage (#922) pushes the round's commit; until then …" (`remark_round.py:9-12`). After this child, a live round in PLANNED or IN-PROGRESS state, or one that stops in the in-wave path without COMPLETE (brief:41), would say the publish does not exist. There are two more cells:
  - The publish-loop hold at `flow.py:3508-3511` appends "; NOT published this run" to a round `line` that may now say "round commit <sha> pushed".
  - That comment (`flow.py:3503-3507`, "no publish of a round exists yet") is not in the list of stale comments to fix (brief:41 names only `:497-498`).

  Either list these wordings for change, or mark them out of scope.
- NEEDS-HUMAN — **A remarks file with `threads: null` (the thread read failed) has no hold cell.** `_remarks_block` writes `threads: null` when the thread read fails but a change request stands (`merge.py:687`, `:694-707`). The hold rule (brief:23) checks only "an open thread on P is not a bot thread" against the raw list. When the list is `null` and every change request is a bot's, no clause holds. #921's `_remarks` then gives `[]` and `open_round` returns silently (`remark_round.py:217-219`, `:379-381`). So the PR stops as #838 leaves it, without the line saying the threads are unknown and the human's. That is probably fine, but it is unsaid. State it as "unknown threads → held, `?`" next to the `change_requests: null` clause, or explicitly accept the silent stop.

The batch and wave shapes are covered by existing code and match what the brief says:
- Final-wave PRs never reach `merge_wave` (`flow.py:3558`).
- The second blocked bundle of a wave is never attempted (`flow.py:3588`).
- Q is held.
- Stack mode is out of scope.

The publisher modes, host CI, a branch moved or deleted, a closed or replaced PR, hooks, and the operator's checkout states are all listed and tied to legs.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
