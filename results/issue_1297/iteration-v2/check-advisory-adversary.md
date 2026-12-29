# Adversarial review: issue #1297

The red→green proof holds. I re-ran the new file on the patched target: 44 tests, OK. The red leg in `gate-logs/C4-verify.log` has 137 failures, all assertions, no errors, and every command is a real `pdca` process. The fix itself does not fully meet (e), (g) or its own "each is named" rule. Every case below was run with the target's own fixtures (`_Commands`, a really killed gate run); the probes are in `work/probe*.py` and `work/probe*.log`.

## Refuted

- NEEDS-HUMAN [impl] — **A merge attempt still drops the record before the host is touched, so (e) fails and the later "judged once more" checks see nothing.** `template/src/pdca_harness/merge.py:835` (stale `merge-remarks.json`), `:883` (the mark) and `:944` (the base) call `may_write(d, "merge")` without `only=`, which deletes the record. `may_act` at `:957` and `settle` at `:1076` then have nothing to compare with. This is the defect sign-off sent back for `publish` (item 1), left in merge mode.
  - Plain resume: bundle 7 is COMPLETE, marked, has a clean leftover record and a `merge-remarks.json` from the last blocked attempt. `pdca flow 8` (8 depends on 7) runs, and a row changes `patch.diff` during `gh pr ready`. The driver goes on to `gh pr merge`, and 7 reads COMPLETE with no record. Without the remarks file, the same run stops before the merge and 7 reads HELD.
  - Nothing to do: with `merge-remarks.json` present and the PR already merged, the attempt returns 0 and the record is gone. The brief's merge-mode case and the docstring at `merge.py:818-819` both say it stays.
  - Host refuses `pr ready`: the record is also gone for an unmarked PR and after a retarget. A row that then plants `patch.diff` leaves the bundle COMPLETE.
  - The tests miss this. `template/tests/test_unfinished_commands.py:829` and `:873` use only `MARKED` records with no remarks file, and `:1036` asserts that the record is gone after these merge attempts, so that assertion has to change with the fix.

- NEEDS-HUMAN [impl] — **`record_step` does not write the record "whatever has become of bundle `d`", so (g) fails.** `template/src/pdca_harness/unfinished.py:1152` is a bare `write_text`. The tests only plant a regular file there. A row that acts during the push (or the PR close) gives:
  - `publish.json` made a directory, or the bundle removed: the branch is pushed and the PR opened, then an `IsADirectoryError` or `FileNotFoundError` traceback. Nothing is recorded, and no line says the push is done. `revert.json` as a directory does the same after `gh pr close`.
  - `publish.json` made a link to `../issue_8/publish.json`: the driver writes through it and **overwrites issue_8's publish record** with 7's PR, while its line calls the file "the driver's own record". Replace the entry in one step rather than following it, and always print the "is done" line, with the content or PR URL, when the write fails.

- NEEDS-HUMAN [impl] — **`pdca flow` can exit 1 with no line saying why.** `template/src/pdca_harness/flow.py:5482-5483` adds a bundle to `unsettled` silently, though the comment at `:5020` says each one "is named on stderr with what to do about it".
  - With 7 accepted and published, and held from `_maybe_run_act` on (an Act session can take minutes), `pdca flow 7` prints `COMPLETE` for issue_7 on stdout and exits 1. No stderr line mentions a hold or the record.
  - Held from the end-of-run sweep on, stdout says `HELD`, and stderr is just as silent.
  - The test for this path (`test_unfinished_commands.py:533-535`) checks only that the "publish stopped" line is absent, so it passes on the silence.

## For the human

- NEEDS-HUMAN [human] — **A PR body that no gate saw can still be sent, with exit 0.** This follows from the ruling to settle with `only=(COMMIT_MSG, PR_BODY)`. If `publish` drafted the texts, the record leaves them out. The body is read at `template/src/pdca_harness/publish.py:448`, well after T4 judged it at `:249`. A row that writes `pr-description.md` in between (tried at `git remote get-url`) gets its text into the PR: exit 0, bundle COMPLETE. If the texts were there before the gate run, the same write is caught. ADR-0026 (`docs/design/adr/0026-an-unfinished-beat-holds-its-bundle.md:69-70`) states the trade-off for the hold, but not that T4 is bypassed. Decide whether that is accepted, or whether `publish` should send only the bytes T4 passed.

## Attempted, could not refute

- **Sign-off item 1, for `publish`:** a failed push, a failed host CI and `--dry-run` all keep the record, with texts drafted or corrected.
- **Sign-off item 2, as worded:** a body changed during the push is not sent, and the push is recorded.
- **Sign-off item 3:** `cleanup` with no ids exits 0 past a held bundle and exits 1 when it is named, for an archived bundle too. Nothing was written or closed.
- **Sign-off item 4:** the release advice for archived bundles works when followed (`ToldOfAnother`).
- **Sign-off item 5:** by reading, `in_the_way` is asked only where publish did not complete, and `waves` looks at each named id once.
- **C5:** the tests import and run the production package, not a copy.

<!-- pdca:leaf-complete -->
