## Summary
**User impact:** if `pdca` is killed while it is running a bundle's checks (out of memory, a closed terminal, a reboot), whatever those check commands had written into the bundle is believed afterwards. A check that wrote a fake "accepted" result makes the work show as finished, although nobody accepted it.

This PR makes `pdca` note on disk that a check run is open. If the run never finished cleanly and files differ from before, the bundle shows as `HELD`, and `pdca` says which files differ and how to release it.

Reported in [#1294](https://github.com/eduralph/pdca-harness/issues/1294). This is the first of four parts of #1287.

## What to look at
The main idea: before the first check command starts, `pdca` saves a small record of what the bundle looked like. A clean finish removes it. A leftover record that no longer matches the bundle stops `run`, `gates`, `signoff` and `flow`, and `status` shows `HELD`.

To try it, give a check command that writes `check-gates.json` and a `SUMMARY.md` containing `- Outcome: accepted` into `$PDCA_BUNDLE`, then sleeps. Kill the `pdca gates` process with `kill -9` and run `pdca status <id>`. Before this change it prints `COMPLETE`; now it prints `HELD`.

Behaviour that operators will notice:
- To release a hold, make sure the old check command has ended, then put the named files right or delete the record the message names.
- Your own edit made after the kill (a ticked box, a revised `brief.md`) also counts as a change. `pdca` cannot tell it apart from a check's write. In that case, delete the record. When `signoff` refuses an accept because items are still open, it now warns about a leftover record before you edit anything.

## Root cause
The comparison of a bundle before and after its gate rows (`gates._Watch`) lived only in memory. If the driver died in between, or could not undo a change, later processes had no way to know that the bundle's files were not yet evidence.

## Fix
- A new module, `unfinished.py`, keeps one record per open gate run under `<bundle root>/.unfinished-beats/` (git-ignored). It holds the kind and a content digest of each entry the comparison covers, and a lock shows whether the run is still alive.
- `gates.py` writes the record as the last step before the rows, and removes it only after a clean comparison. If the record cannot be written, no row is started.
- `hold.held`, and so `state.state`, returns `HELD` while a leftover record differs from the bundle. A record that cannot be read, or a read that fails for any reason other than a missing file, also holds.
- Commands up to the accept remove a leftover record that matches the bundle just before they first write to it. Asking for the state changes nothing.
- Docs 05, 08, 10 and 11 are updated. ADR-0026 (Proposed) is added, and one sentence of ADR-0025 (still Proposed) is changed to allow this record.

**Not covered here:**
- The Do, sizer and sign-off session windows have no record yet, and `publish`, merge mode, `revert`, `cleanup`, `split`, `revalidate` and `init-issue` do not settle leftover records.
- A write made after the last comparison is tracked in #1289.

**Known limits:**
- A check command that swaps a test *directory* for another real directory is refused by a live run, but no hold remains, so the next `pdca run` goes on to sign-off. `main` behaves the same way. The refusal wrongly says the change was gone again, and the comment in `gates.py` and the docs 05 text overstate what is compared here.
- On Windows the shared lock is exclusive, so while another command is settling a record, a held bundle can briefly read as not held. This was reproduced by imitating those lock semantics on Linux, not on Windows.
- For a bundle that is a link to another bundle, the `HELD` line names only one of the two records, so releasing it takes two steps.

## Verification
Paths and lines are as they are with this PR applied to `main`.

- **Claim:** the open run is on disk before any row runs.
  **Checked:** `template/src/pdca_harness/gates.py:1270` opens the record; `template/src/pdca_harness/unfinished.py:628` writes it.
- **Claim:** a leftover record that differs makes every state read answer `HELD`.
  **Checked:** `template/src/pdca_harness/hold.py:542` asks `unfinished.found` (`unfinished.py:486`), and `state.state` consults the hold before reading any bundle file.
- **Claim:** `signoff` changes nothing on a held bundle.
  **Checked:** `template/src/pdca_harness/cli.py:1630` stops before anything is recorded.
- **Claim:** the message names the files, says that the old check command may still be running, and gives the ways out.
  **Checked:** `template/src/pdca_harness/unfinished.py:866`.
- **Test:** `template/tests/test_unfinished_gate_run.py` (new, 117 tests) kills a real driver process with SIGKILL and asks each question in a new process. It passes with this change. Without the source changes it fails (201 assertion failures, counting subtests).
- **Suites:** the root render and update-compat tests and the offline driver suite pass, as do the docs lint and the site render with its link audit. No existing test file is changed.
- **Not tested:** Windows, or a real NFS mount.

Fixes #1294
