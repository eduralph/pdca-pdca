# Advisory code review: issue_1297 (correctness, reuse and efficiency)

Scope: the code hunks of `patch.diff` (`cleanup`, `cli`, `flow`, `hold`, `leaves`, `manual_test`, `merge`, `publish`, `record`, `revalidate`, `revert`, `split`, `unfinished`, `waves`) and the new `template/tests/test_unfinished_commands.py`. Cited lines are in `$PDCA_TARGET`. Gate evidence: C4 is green with the fix (44 tests) and red without it (`gate-logs/C4-verify.log`). T3 and host-CI docs pass.

**No P1 or P2 correctness defect found.** The command paths I traced behave as the brief says: the intake asks, settling happens right before the first write, and `may_act` runs right before each host step that cannot be undone. Those paths are `publish` and its stacked path, `revert` (push and close), `merge` (remarks, mark, base, ready, merge), `cleanup` (planned row, re-check before the action, re-check before the close), `split` (both halves, `file_children`, `accept` through `settle_all`), `revalidate`, `try`, `init-issue` and `waves`. Things I checked that hold up:
- `pr_cmd[:-1]` swapping in the snapshot body is sound. `--body-file <path>` is the last element of `pr_cmd` (`template/src/pdca_harness/publish.py:418-420`), and nothing is appended before `template/src/pdca_harness/publish.py:526`.
- `c[3] == "push"` picks out the push step. Every step is built as `["git", "-C", repo, <sub>, …]` (`template/src/pdca_harness/revert.py:108-116`).
- A held id that appears between the CLI check and `flow_ids`' own check still exits 1, not 3. `HELD` is not in `ok` (`template/src/pdca_harness/cli.py:838`).
- cleanup's `_discontinue` needs no `before_write` of its own. `signoff.record` already settles first (`template/src/pdca_harness/signoff.py:366`).
- The carry-forward items are each addressed:
  - texts are settled with `only=` (`template/src/pdca_harness/publish.py:90`)
  - the body snapshot is taken before the push (`template/src/pdca_harness/publish.py:447-456`)
  - cleanup's no-ids exit code (`template/src/pdca_harness/cleanup.py:670-671` of the patched tree)
  - `in_the_way` is only called when `rc` is non-zero (`template/src/pdca_harness/flow.py:1217`, `:1422`)
  - each named id is judged once in `pdca waves` (`template/src/pdca_harness/cli.py:1180`)

Findings, all P3 or informational:

- **Efficiency (P3, not tagged NEEDS-HUMAN):** `held_base_refusal` (`template/src/pdca_harness/publish.py:1228`) calls `unfinished.under(cfg.bundle_root)` every time a base guard runs, and both `_batch_branch_producer` and `_branch_producer` run a guard. `under` (`template/src/pdca_harness/unfinished.py:1000-1011`) calls `found()` for every active **and** archived bundle. Each `found()` runs `_left()`, which runs `os.listdir(RECORD_DIR)` again (`template/src/pdca_harness/unfinished.py:414-419`), so one guard call costs O(bundles × records) syscalls, repeated for each bundle in each wave. A simpler equivalent with the same answer: list `RECORD_DIR` once. If it is missing, nothing is held, so return `{}`. If it lists, only the keys `whose()` names can be held. Fall back to the full `_listing` scan only when listing fails for another reason, or for names cut short by `_stem`. Correct as written; suggest a follow-up issue rather than an in-PR fix.
- **Residual gap, by design (informational, not tagged NEEDS-HUMAN):** once `publish` drafts its texts, they are dropped from the record (`only=(COMMIT_MSG, PR_BODY)`, `template/src/pdca_harness/publish.py:90`), so the last check at `may_act` (`template/src/pdca_harness/publish.py:461-462`) no longer covers them. A row that rewrites `commit-msg.txt` after drafting and before `git commit -F` (`template/src/pdca_harness/publish.py:387`) is committed and pushed. The same goes for `pr-description.md` rewritten before the snapshot at `:447`. This follows from the sign-off ruling (carry-forward item 1), and the tests cover the cases the ruling named (`template/tests/test_unfinished_commands.py:948`, `:963`, `:1197`). I note it so the sign-off can confirm that this window is accepted, or file it with #1289's "write after the last comparison".
- **Nit (not tagged NEEDS-HUMAN):** `record.select` builds its "excluded" line with `unfinished.short(d)` after it has already read `s = state.state(d)` (`template/src/pdca_harness/record.py:53-58` of the patched tree). That second look runs for every excluded id, and it can disagree with `s`: a bundle held in between would print, say, `PLANNED (held by …)`. Only call `short(d)` when `s == state.HELD`. That reads once per id and makes the line consistent. It only affects a message, and the exit code does not change.

The diff has no correctness defect that needs another Do round. The items above are advisory cleanups for a follow-up issue.

<!-- pdca:leaf-complete -->
