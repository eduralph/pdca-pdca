# Advisory code review — issue 894 (stack-refresh-strict-line-level-work-guard)

Lens: correctness bugs the patch adds, plus reuse / simplification / efficiency. Advisory only.
All lines are cited against the patched tree at `$PDCA_TARGET`.

## Correctness

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:2181-2182` (`_dropped_lines`): `git diff -U0` still follows `diff.interHunkContext` from the user's or repo's git config. With it set, git joins two nearby base hunks into one, and the old-side range then covers the unchanged lines between them. `_blamed` then counts any bundle line in that gap as lost. Checked in a scratch repo: on a 5-line file with lines 1 and 4 changed, `git -c diff.interHunkContext=3 diff -U0` gives one hunk `@@ -1,4 +1,4 @@` where plain `-U0` gives `@@ -1 @@` and `@@ -4 @@`. So leg (v) ("base edit beside W's lines → kept") turns into a false refusal on a machine with that setting. The refusal then repeats on every re-run, and its warning tells the user to delete the line. Fix: pass `--inter-hunk-context=0`. Passing `--diff-algorithm=myers` or `--no-indent-heuristic` would also stop the choice of which identical line counts as deleted from depending on local config. The test suite runs without that config, so it cannot catch this.
- NEEDS-HUMAN [human] — `template/tests/test_flow_continued_line_refresh_guard.py:232-248` together with `docs/07-crosscutting.md:1042-1045`: brief leg (vii-a) asks that after `main` edits `caf\xe9.txt`, "re-run 2 is judged … and kept, no raise". The test's second half does not do a re-run. It calls `integrate.fold` directly, and its own comment (:241-243) says why: a real re-run also merges D's branch, and `_keep_merge` (left alone on purpose, per (viii)) raises on that name. The docs now say so ("it stops the run during the fold's check of a bundle's branch"). The refresh itself no longer raises, but a real re-run on such a base still stops after the first refresh brings the file in. A human should decide whether that partial result meets (vii-a) or needs a follow-up issue.
- `template/src/pdca_harness/integrate.py:2185` and `:2198`: `str.splitlines()` runs on decoded diff and blame output, and both outputs contain file content. `splitlines` also splits on `\x0b`, `\x0c`, `\x1c`–`\x1e`, U+0085 and U+2028/2029. A content line holding one of those followed by text shaped like `@@ -N` or `<sha> n n` would be read as a header. It is unlikely, but `split("\n")` is exact and costs nothing. Low.

## Reuse / simplification / efficiency

- `template/src/pdca_harness/integrate.py:2277`: `_lines_lost` calls `merged.merged_head` (a `gh pr view` network call) for every owner. `_owned` (:2110) only calls it when the published branch cannot be read. This is what the brief asks for (both tips, leg (x)), and it only runs on the refusal path. The cost: one extra host round-trip per owner, and when `gh` fails, an extra "could not read PR state … treating as not merged" stderr/SAY line for owners whose branch read fine. Low. Make sure that noise is acceptable next to the one-warning tests.
- `template/src/pdca_harness/integrate.py:2055`, `:2073`, `:2094`, `:2099`, `:2113-2114`: the patch removed the only caller that passed `unread=` (the old `_refresh_line` body). The parameter on `_undone_paths` / `_owned`, and its docstring sentence, are now dead code. The brief says not to change `_undone_paths`, so keeping it is defensible, but it is now unused (#893 leftover). Low. Remove it, or note it for a follow-up.
- `template/src/pdca_harness/integrate.py:2195-2197`: `git blame` has no lower bound, so it walks the file's full history for the dropped ranges. Passing `^<cut>` (when there is a cut) would stop the walk at the cut point. Lines older than the cut would come back as boundary commits, which are never in `line_work`, so the result is the same. Only the dropped lines of touched paths are blamed, so this is a minor speed-up, not a problem.

## Checked and found fine

- `diff-tree --stdin -z` output: commit ids and paths are NUL-separated items, so the `item in line_work` split at :2249-2255 parses correctly (checked against a scratch repo with a merge).
- `_own_by_bundle` (:2127-2143): the refactor keeps `_owned`'s old behaviour. Each tip list has one element, so `us != ts` is the old `t != tip`.
- Pure insertions (`-N,0` hunks) are skipped (:2187). A path missing at `before` gets no blame run and falls through to the cut-point test, as (ix) needs.
- Fold merges are always `--no-ff` (:2346), so a bundle's commits stay off the chain and are reached through its side parent at :2236.

<!-- pdca:leaf-complete -->
