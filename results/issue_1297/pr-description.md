## Summary
**User impact:** if the tool is killed while something it started is still running, that leftover process can change a work item's files, for example by marking it approved. The item is then shown as `HELD`, but several commands ignored this. They could push those files, open, merge or close pull requests and issues, or discard the note that was holding the item.

This PR makes the other commands honour the hold. They refuse, say which record holds the item, and say how to release it.

Reported in [#1297](https://github.com/eduralph/pdca-harness/issues/1297). It builds on the hold record from #1294.

## What to look at
- **Refusals:** `publish`, `revert`, `revalidate`, `split`, `try`, `cleanup` and `flow`'s merge mode now leave a held item alone, on disk and on the host.
- **`flow`:** if you name a held item, the run drives nothing and exits 1. A held item you did not name is skipped, anything depending on it waits, and the rest goes on.
- **Release stays manual.** A command that refuses, fails or has nothing to do does not remove the hold.
- **`publish`** now commits and sends exactly the texts that passed the contribution check, even if the files change afterwards.
- **One change beyond held items:** an unreadable `patch.diff` now counts as a patch when bases are planned, so a dependent waits instead of the run crashing.

To try it: kill `pdca gates <id>` while one of its checks is still running, have that process write an approval into the item, then run `pdca status` and `pdca publish <id>`. The first shows `HELD`; the second prints the record and changes nothing.

## Root cause
The record that holds an item after an interrupted run was consulted only by the commands up to the accept. The rest read the item's files directly, and `hold.unheld` and the base guards knew only about holds taken by the current `flow` run.

## Fix
All paths are under `template/src/pdca_harness/`. The rule is shared, in `unfinished.py`:

- Each command asks about the hold on entry, without changing anything.
- It asks again right before a host step that cannot be undone (`may_act`).
- It removes a leftover record that holds nothing only right before its first write, so its own writes are not mistaken for those of a dead run.
- After a host step that has happened, it records the step even if the item is held by then (`record_step`, `step_done`).

`hold.unheld` and `publish.held_base_refusal` now also read the records on disk, inside a run and outside one. `flow`, `waves` and `integrate` leave held items out and name the record. The docs, including ADR-0026, are updated to match. The record's format, location, lock and the way it is judged are unchanged.

**Known limits**
- Once a `publish` has succeeded, including with `--no-pr`, its leftover record is gone. A process still running can then change `patch.diff`, and a second `publish` would force-push it.
- A file the driver wrote itself and left out of the record is not protected (noted in ADR-0026).
- A held item's readable `brief.md` is still believed for `Conflicts with`, so it can make an unrelated item wait.
- In a multi-wave `flow`, if an item this run has still to build becomes held and its `brief.md` is not UTF-8, the run still ends in a traceback.

## Verification
- **Claim:** held items are refused, with nothing changed locally or on the host.
  - **Checked:** `unfinished.py:952` (the refusal line), `publish.py:525` and `:733`, `revert.py:134` and `:172`, `merge.py:967` (the re-check before each host step).
  - **Test:** `HeldIsRefused` in `template/tests/test_unfinished_commands.py`, with a control showing the same commands do act once the record is deleted.
- **Claim:** a push with no pull request keeps the hold.
  - **Checked:** `publish.py:619-620`, `unfinished.py:1159`.
  - **Test:** `test_so_does_one_that_opens_no_pr_once_its_push_is_done`.
- **Claim:** nothing is built on a held prerequisite.
  - **Checked:** `integrate.py:1315`, `publish.py:1258`.
  - **Test:** `ScansAndGuards`, `test_so_it_does_where_the_files_of_that_one_cannot_be_read`.
- **Claim:** a hold belonging to a run that is still alive is left alone.
  - **Test:** `test_no_command_removes_or_rewrites_the_record_of_a_live_run`.
- **Red to green:** the new file has 73 tests. All pass with the change; with the production change reverted, 67 fail on assertions. The other 6 cover behaviour that already held. No existing test file is modified.
- **Suites:** the root and driver test suites, the docs lint and the site render with link audit pass.

The tests run the real CLI in separate processes against a real git origin, with a scripted `gh`. They have not been run against live GitHub.

Fixes #1297
