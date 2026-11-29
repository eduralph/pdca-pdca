Bash was unavailable in this run (every command failed with `apply-seccomp: … Permission denied`); this review used Read, Grep and Glob only.

# Plan cases — advisory (merge-mode-remark-round-reply-resolve-merge, #923)

I listed the states of these inputs: PR state at the reply step and after the merge, PR head, the comment read, our reply, the thread's comments, the mutation answer, the thread on the host, the verdict, the thread's recorded status, the round publish, `merge_requires`, the pending mark, the claim on a picked-up bundle, the merged-head proof, the readers of an ended round, and the batch shape. The brief's **Cases** table is unusually complete. It also states ONE fail-closed default rule (brief line 140), so the "missing default rule" finding does not apply. Every finding below is a cell where the brief does **not** fall back to that rule: either the brief's own text names a mechanism that contradicts a leg, or the default rule's outcome breaks the clean path.

- NEEDS-HUMAN — **Recorded thread status on a re-run: the iterator the brief names cannot see the threads legs (a) and (b) need.**
  - Design C says "For each thread of the current round (`_this_round`, `remark_round.py:856`)". `_this_round` keeps only entries with `e.get("status") == OPEN and e.get("round") == n` (`remark_round.py:861-862`).
  - Leg (a)'s re-run has to resolve T1 while it reads `replied:<sha>`. Leg (b)'s second half has to re-post when the record says `replied:<sha>` but the host has no such comment. `_this_round` returns neither thread, so a build that follows C to the letter fails both legs. A build that drops the filter then has to invent a policy for statuses it now sees.
  - The brief gives no case for a **current-round** thread that already reads `resolved:<sha>` (resolve done, merge failed or queued, then a re-run). Line 17's "never acted on again" covers only threads resolved "in an earlier round".
  - Needed: one row per recorded status (`open` / `replied:<sha>` / `resolved:<sha>` / `resolved-elsewhere` / `declined` / anything else) saying what the reply step does with it in the current round. Also say whether `exhausted()` (`remark_round.py:315-317`, which lists only `status == OPEN`) should still list `replied:` threads in the cap line.

- NEEDS-HUMAN — **Which sha is "the round commit" when the two records disagree.**
  - B takes the commit from `publish.json`'s `round_commits[-1]`. The reply suffix uses "the full 40-char round sha". `pushed_entry` reads `pushed[<round>]` from `remark-round.json`.
  - #922 writes these two records in separate steps: `remark-round.json` first (`publish.py:904-908`), then `publish.json` (`:909-916`). A failed second write is a state the code already reports (`unrecorded`, `:898-902`): `pushed[n]` is done, but `round_commits[-1]` is the previous round's commit or absent.
  - In that state B's head check passes on the older commit, and the reply names the wrong sha. Also unsaid: an empty `round_commits` with a sha `pushed_entry`.
  - Needed: name the one source, presumably `pushed_entry`, and treat a mismatch as a refusal.

- NEEDS-HUMAN — **A re-run while the merge is still queued (PR OPEN, ready, in the queue).**
  - Leg (l) covers the first run (queued, non-zero, ready kept) and the re-run "after the stub lands it". It does not cover the re-run that comes first, while the PR is still in the queue.
  - On that path A → B (OPEN) → C (nothing to post) → rollup → `gh pr merge` again. A non-zero merge, or a pending rollup, takes `_undo_ready` (`merge.py:1080`, `:1122`). That turns the PR back to draft, which pulls it out of the queue. D promises the opposite: "the ready-mark is NOT undone (a queue needs it ready)".
  - Needed: one row for "PR reads OPEN and the round's replies/resolves are all recorded done", for example "re-run D's wait only, no second `gh pr merge`", or a stated reason why a second merge call is safe.

- NEEDS-HUMAN — **D's proof needs the merged head locally, and the brief does not say how it gets there.**
  - D says the merged head "must contain the commit named in B. Check that in the target checkout after a fetch." `merged_head` / `pr_state` return `headRefOid` (`merged.py:159-193`, `:219-229`). The brief names no ref to fetch.
  - On a host that deletes the head branch on merge, or after a squash or rebase merge (`cfg.merge_method`), that commit is on no branch a plain fetch brings in. The containment check is then "unreadable", and the default rule ends the run non-zero with the round still live.
  - That is fail-closed, but it means the clean path never ends a round on those repos.
  - Needed: say which ref is fetched (e.g. `refs/pull/<n>/head` or the recorded branch) and what a missing object means. The "branch deleted after merge" cell is unsaid.

- NEEDS-HUMAN — **Readers of an ended round that D does not list, where "not live" reads patch.diff as the whole contribution.**
  - D lists `cleanup` and `revert` among the readers for which an ended round "is no longer live". A's rule ("an empty `patch.diff` is not a close/no-fix for a bundle that has a round record, ended or not") applies only to `_merge_one`, `is_merged` and `merged_into`.
  - Once `revert` passes its live guard (`revert.py:41-50`), it reverts `patch.diff`. That file is only the last round's delta, or empty for a no-change round: the guard's own comment says reversing it "would not undo that PR". `cleanup` (`cleanup.py:320-327`) would read an empty delta as a no-fix.
  - Other `live()` readers D names nowhere: `publish.py:170` (the round publish path), `drift.py:94`, `cli.py:1581`/`:1592` (signoff), `flow.py:499`, `:669`, `:2181`, `worktree.py:141` (`pinned_head`), `builder_notice`, `head_check`.
  - Needed: one row per reader, or a single rule such as "ended means not live only for the merge/hold readers listed; every other reader keeps today's live-round behaviour". Without it, Do will pick per reader.

- NEEDS-HUMAN — **The pick-up (F) works on bundles the run has already released from its claim.**
  - `flow_ids` releases every terminal named id at once ("Let this one go now", `flow.py:4006-4011`). `_merge_prereqs` claims each bundle before it reads it, precisely so that two runs cannot both update a PR, undo each other's ready-mark or rewrite its record (`flow.py:1738-1763`).
  - F posts replies, resolves threads and merges finished named ids. It does not say it claims them.
  - Unsaid cells: the pending member is held by another live run, or cannot be claimed. The likely outcome is two runs both passing C's check for an existing reply and posting duplicate replies.
  - Needed: "F claims as `_merge_prereqs` does; a member it cannot claim is not judged, and its dependents and partners are held", or an explicit ruling.

- NEEDS-HUMAN — **The pending mark has no way out except MERGED.**
  - F says "The pending mark is cleared only once that PR reads MERGED". The pending-mark rows (brief lines 122-128) give CLOSED, not marked for its patch, and unreadable as "not taken; held, named". F also says "The run ends non-zero with that id held, even when nothing waits for it".
  - So a pending member whose PR a human **closed** makes every later run of that batch exit non-zero, and nothing clears the mark. No command is named, and DISCONTINUED is not a row: `_finished_named` takes only COMPLETE, `flow.py:1436`, so a discontinued member is skipped silently and its mark stays on disk.
  - "Named on one line with the way out" is promised, but the way out for these cells is never stated.
  - Needed: the way out per cell, e.g. "discontinue it", "delete the key", or "a CLOSED PR clears the mark and holds once".

- NEEDS-HUMAN — **"Our own reply" is identified by its suffix alone, whoever wrote it.**
  - C's match is "a comment whose body ends with ` (addressed in <full 40-char round sha>)`", and that same test exempts the comment from the person's-comment stop (C, line 14).
  - Unsaid: a comment with that suffix written by someone other than the authenticated `gh` viewer, such as a person who pasted the line or another tool. It would count as "found, record `replied:<sha>`, post nothing", and it would hide a person's word in the thread.
  - Related gap: the brief does not say whether the per-thread query must fetch `author { __typename login }` as `_is_bot` needs (`remark_round.py:257-261`). Without that, every bot comment reads as a person's.
  - Needed: whether the match also requires the viewer's login, and which fields the comment query reads.

- NEEDS-HUMAN — **`open_round`'s `pushed` for a second round opened at the wave boundary, and the same bundle reached twice before wave 0.**
  - G states `pushed` only for the pre-wave step (line 44). At the wave boundary, today's code passes `p.name in pushed` (`flow.py:3579`). That set is filled only by the ordinary publish loop (`:3552`), not by a round publish.
  - Legs (f) second half and (p) need round 2 to open in the same run, which needs a stated rule (e.g. "the round publish of this run counts as pushed").
  - Also unsaid: a bundle that is both a pending finished named id (F) and a prerequisite `_merge_prereqs` reaches. G is called "for `_merge_prereqs`' bundles … and for the pick-ups". Should it be merged once, and does a failed first attempt hold it for both lists?

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
