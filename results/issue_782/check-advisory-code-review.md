# Advisory code review — issue_782, round 6

Scope: this round's changes against the round-5 sign-off (cleanup of files the check's own `git apply` adds, git's stderr on the failed apply, the `_reset_tree` docstring, and printing the "left out" lines only once the check completes). Earlier rounds' code was reviewed clean and was only skimmed here.

**Result: no correctness bugs found, and nothing for a human to decide.** Three small optional notes follow.

What I checked:

- **The file list from `git apply --numstat -z`** (`template/src/pdca_harness/integrate.py:990-1002`). I ran it on a scratch patch with a rename, an added file under an ignored directory, an added ignored `*.log`, and an added plain file. It prints one `added\tdeleted\tpath` row per file, using the new name for a rename. So `row.split("\t", 2)[2]` reads it correctly. Paths that already exist are filtered out with `os.path.lexists`, so a leftover the check did not write is kept, and the real apply still refuses on it (fail-closed, as round 5 required).
- **The targeted clean** (`integrate.py:1013`). `git --literal-pathspecs clean -ffdx -- <paths>` removed only the listed ignored files. It left tracked and staged files alone and did not touch other ignored files. On the error path, files that were staged but never committed are removed by the reset in `_back_on` that runs next. So no added file survives either path.
- **Error chaining** (`integrate.py:982-984`). The cleanup runs through `_put_back_after`, so a failed cleanup is chained to the first error (`raise … from`), and Ctrl-C is not replaced. This matches how the rest of the patch handles cleanup.
- **The new test** (`template/tests/test_flow_same_wave_accept_trial.py:1169`, `test_an_ignored_file_a_siblings_patch_adds_is_removed_after_each_build`). It builds 10's commit twice in the same worktree with nothing planted, checks that `ten.log` is gone, and checks that an unrelated ignored file (`build-cache.log`) survives. So it tests both sides of "remove only what the check added." The leg with a planted leftover still expects a refusal, and its stderr assertion (`ten.log: already exists in working directory`) covers the round-5 message fix.
- **The gates.** C4 is red without the fix and green with it. T3: 2982 tests OK, 2 skipped.

Optional notes (not NEEDS-HUMAN, builder's call):

- `template/src/pdca_harness/integrate.py:1013` — when a patch adds a file inside an ignored directory (for example `build/out.txt` with `build/` in `.gitignore`), the targeted clean removes the file but leaves the empty `build/` directory. The next `_reset_tree` (`clean -ffd`, no `-x`) does not remove an ignored empty directory either. An empty directory does not block a later `git apply` or merge, so this is cosmetic. Adding the parent directories that `_paths_added` finds missing to the clean would remove it.
- `template/src/pdca_harness/integrate.py:220-225` — `_git_stderr` repeats `_git`'s subprocess call (`integrate.py:214-217`). `_git` could be written as `return _git_stderr(repo, *args)[0]`. This is a small dedup, and leaving it as is is fine.
- `template/src/pdca_harness/integrate.py:965-984` — each sibling build now runs two more git processes (`apply --numstat` and `clean`). That adds to the O(n²) per-accept cost the brief already lists as out of scope (no caching of sibling commits). It doesn't matter at today's wave sizes. I'm only noting it so the 0.62 caching follow-up counts it.

<!-- pdca:leaf-complete -->
