# Advisory code review — issue_894 (stack-refresh-strict-line-level-work-guard)

Lens: bugs the patch introduces, plus reuse / simplification / efficiency. Grounded on the patched tree at `$PDCA_TARGET`. Nothing here blocks accept.

Overall: on the bug lens the diff looks sound. I found no logic bug that loses a line, and no wrong parse. Last round's `diff.interHunkContext` finding is fixed: `--inter-hunk-context=0` is passed, and `_dropped_lines` counts `-` rows itself instead of reading the hunk widths (`template/src/pdca_harness/integrate.py:2192-2206`). A test pins it (`template/tests/test_flow_continued_line_refresh_guard.py:227-242`). Two items are below, one of them for the human.

## Checked and clean

- `git diff-tree --stdin -z` output (`integrate.py:2278-2284`): I checked on git 2.53 in a scratch repo. Each commit id comes out NUL-terminated, before its paths, so the `item in line_work` switch reads it right.
- Hunk walk in `_dropped_lines` (`integrate.py:2198-2205`): pure additions (`-N,0`) count nothing. `\ No newline` rows and `---`/`+++` header rows are skipped. Any context that `GIT_DIFF_OPTS` forces in is counted but not flagged as dropped.
- Repeated text (leg ii): I probed `rep.txt` (nine `alpha`/`beta` pairs, W inserts an `alpha` at seven different positions, main merges then reverts). In every case `_LINE_DIFF` picked W's line as the dropped one, and blame gave that line to W's commit. So the diff and blame agree on which duplicate is W's.
- `_raw` (`integrate.py:2146-2160`) keeps the original bytes both ways: args go out through the filesystem encoding, stdin is encoded with `surrogateescape`, and stdout is decoded the same way. `_out` and `_changed` are untouched, as the brief requires.
- `_owned` now passes one-element lists to the shared `_own_by_bundle` (`integrate.py:2104-2115`, `:2127-2143`). That reproduces the old `t != tip` / `_in_line` logic exactly for `_take_in_base`, `_keep_merge` and `_last_changed`, so leg (viii) is unchanged in behaviour.

## Findings

- `template/src/pdca_harness/integrate.py:2306` — `_lines_lost` now calls `merged.merged_head` (a `gh pr view` run) for every owner, even when the owner's published tip reads fine. `_owned` only asks `gh` when `_rev` fails (`integrate.py:2110`). The brief wants both tips (leg x), so this is intended. The side effect: with `gh` down or rate-limited, a refusal prints one extra `merged: could not read PR state for …` line per owner (`merged.py:170-175`). It only happens on the refusal path, after `found` is non-empty, so the cost is small. A future simplification could skip the host call when the published tip already holds every protected commit. Not worth a rebuild on its own.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/integrate.py:1651` (with `docs/07-crosscutting.md:1047-1050` as patched): the refresh now keeps a base merge that brings in a file name that is not valid UTF-8 (leg vii-a), and pushes it. That file then sits in `cut..tip` for good, because the cut point never moves past a refresh. After that, every bundle fold onto that line reaches `_keep_merge` → `_undone_paths` → `_changed`, which decodes strictly. It raises `UnicodeDecodeError`, which the `except IntegrationError` at :1652 does not catch. So the line is not reset (`_reset_line` is skipped) and the run stops with a traceback. Before this patch the crash happened at the refresh. Now it moves to a later fold step, and it hits that line on every run until the line is deleted. The new docs sentence admits this, and the brief puts `_changed`/`_undone_paths` out of scope, so this is not a builder fix inside this bundle. The human should decide whether to accept it as documented or open a follow-up issue that gives `_changed` the same byte-preserving reader (per AGENTS.md, a P3 is settled by a follow-up issue number).

<!-- pdca:leaf-complete -->
