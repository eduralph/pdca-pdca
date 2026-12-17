# Advisory code review — issue_926 (no-pr hold)

Lens: correctness bugs the patch introduces, and reuse, simplification or efficiency. Grounded on `$PDCA_TARGET` (the patched tree). Gates: all rows pass (C4 red→green, T3 suites green, host-CI docs, T4).

**Verdict: clean on both lenses.** I found no correctness defect in the patch, and nothing worth routing back to Do. I checked the following and found each correct:

- `_NoPrCheck` is one shared check for the whole run (`template/src/pdca_harness/flow.py:4108-4113`, handed in at `:4832`). Each bundle is read and held once, and `noted` is the same set that `_note_no_digest` uses (`flow.py:4178`). This settles the duplicate-note findings from iterations 1 and 2.
- The holds are written on every exit path that returns a hold:
  - the terminal-only `flow_ids` return (`flow.py:4821`);
  - the adoption pre-pass no-op (`flow.py:4138`);
  - the normal end of `_drive_and_act` (`flow.py:4475`).

  A `PreflightError` raise loses the holds, but that run already exits non-zero.
- The end-of-run check (`flow.py:4452-4455`) skips the `held_unpushed` bundles, which is leg (g). It runs after the merge-wave `break`, so leg (h2) still exits 1, and 1 outranks 3.
- `_publish_bundle` fills `pushed` only when the `publish.json` mtime changes (`flow.py:1088`). So a publish that refused before its push correctly counts as "not pushed" for R1.
- `publish._pr_base` (`template/src/pdca_harness/publish.py:791-799`) is a refactor that keeps the old inline expression's behaviour, and `merge_base_refusal` (`publish.py:930-951`) reuses it, so the two cannot drift.
- `_publish_stacked` hashes the patch before the stash and apply (`publish.py:558`). If the patch cannot be read, the record holds `None`, and `merged.for_this_patch` then returns False. That fails closed, the same way as the new-PR path at `publish.py:449`.
- `on_pr_target`'s missing-`repo` default (`publish.py:878`) uses the same `.get("repo", repo)` form as `_batch_branch_producer` (`publish.py:953-965`).

Minor, non-blocking notes (neither needs a human):

- `template/src/pdca_harness/flow.py:2895-2903`: part of the legacy-record note in `_no_pr` repeats the "if it was rebuilt after that PR was published, re-publish, else `--iterate-do`" advice from `_note_no_digest` (`flow.py:1479-1490`). The two notes are about different situations (a PR this check trusts vs. a merged prerequisite that was counted), so they cannot simply be merged into one. But the shared "rebuilt after …" sentence could come from one small helper, so the two cannot drift apart in wording. This is a cosmetic reuse nit only.
- `template/src/pdca_harness/flow.py:4475-4476`: suppose a bundle the fold held as `"conflict"` also had its `gh pr create` fail. It then prints both a no-pr hold line and the conflict line, and the `holds` map keeps only `"conflict"` because that entry is written last. The exit code is 3 either way, and both lines are true, so this is acceptable. The brief's one-hold rule (g) covers only `"unpushed"`. I mention it so the behaviour is a known choice and not a surprise.

The test changes look sound. The new suite `template/tests/test_flow_no_pr_hold.py` covers each leg from (a) to (i), plus the probes from earlier rounds. The two existing tests were edited to write records that are on target and carry a digest (`test_flow_dependency_scoped_bases.py:159-166`, `test_merge_resume_stranded_prereq.py:264-276`). Those edits only bring the fixtures in line with the new invariant. They do not weaken what the tests assert.
<!-- pdca:leaf-complete -->
