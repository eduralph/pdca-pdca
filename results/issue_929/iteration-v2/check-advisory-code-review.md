# Advisory code review: issue 929

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/unfinished.py:387` (via `_covers`, `:310-311`, and `template/src/pdca_harness/bundle_watch.py:143`): **a well-behaved publisher that `cd`s into its bundle can make publish stop and leave the bundle HELD.** The comparison counts every new name but the two texts as a change. Claude Code itself can create one.
  - Seen here on 2.1.358, the version the brief was checked with, in a headless session with Linux sandboxed Bash. When one Bash call ended with `cd` into a fresh subdirectory of the working directory, an otherwise empty `.claude/.cc-writes/` appeared there. It was still there after the shell had moved elsewhere (2 of 2 fresh directories). It appeared around the following call; I did not touch it.
  - The bundle normally lies under the publisher's cwd (the instance root), and no deny covers a new name in it, so `cd results/issue_N` followed by another command should do the same. I did not run a real publisher session.
  - I simulated the result with the patch's own test fixture: a leaf that writes both texts and makes `.claude/.cc-writes` in the bundle. `publish` returned 1 with `[".claude"] appeared`, and the record held the bundle for every later command.
  - The error blames the session for something the vendor's CLI did, and it can recur on each redraft.
  - Possible fix: let the comparison ignore exactly this scaffold (a real `.claude` directory holding only an empty, real `.cc-writes` directory, with neither there at launch) and still stop on any file or link in it. Telling the leaf in `_publish_prompt` not to `cd` into the bundle would help, but is not enough alone. Add a cell for it: `test_nor_does_anything_else_it_does_to_the_bundle_pass` covers only entries that must stop publish.
  - The real publish planned for sign-off should include a `cd` into the bundle followed by a second command.

## Checked, nothing to report

- **Second lens:** the shared code is moved, not copied (`_edit_rules`, `_settings_object`, `_seed_undoing_argv`), and the builder now calls the moved versions. I found no duplicated helper or needless hot-path work worth a change.
- **Carry-forward items 1 to 5:** each has code and a test that exercises it: the planted `stack-base`, the moved bundle and swapped root, literal `denyWrite` with the glob refusal, `/*` read denies, non-string `env` values, and long `projects` names.
- **Tests:** `tests.test_publisher_leaf_sandbox` and `tests.test_publisher_confine_boundary` pass here (80 tests). The frozen C4 log shows red without the fix and green with it; the T3 log shows both suites OK.

## Not verified

- Enforcement by the real CLI under this policy, macOS, native Windows, and an interactive session.

## Side effects of this review

- Running the tests from `$PDCA_TARGET/template` left ignored `__pycache__` directories there. The CLI also left empty `.claude/.cc-writes` directories under `template/` and `template/src/pdca_harness/`, the same effect as in the finding. No tracked file was changed. `probe/` and `probe2/` in the scratch cwd are mine.

<!-- pdca:leaf-complete -->
