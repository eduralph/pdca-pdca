# Advisory code review — issue 898 / stop-guard-gh-allow-list

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Cited lines are in the patched target at `$PDCA_TARGET`. bashwalker is not installed in this sandbox, so I could not run the hook. Verdicts below come from reading the code, and the gate logs show the bundle's 49 tests passing on the green leg with nothing skipped (C4 `OK`, T3 `OK`).

## Findings

- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:374-375`: `_gh` allows the call when `texts in ([], ["--version"], ["--help"])` and returns before `_expansions` runs. Every other allowed path ends in `_expansions(command, args, read)` (`:400`). This one checks `Word.text` but never `Word.literal`. Suppose bashwalker's `.text` for a non-literal word drops or blanks out the expansion (I could not check its semantics here). Then a word such as `${X}--help` or `${X}--version` would be allowed even though bash splits `$X` into extra words before `gh` sees them. The brief says an expansion anywhere outside the four text-value flags blocks. What `gh` can do with the result looks harmless (`… --help` prints help, and an unknown `--version` on a sub-command errors), so the risk is small. The fix is one condition: `if texts in (...) and all(w.literal for w in args)`. A `--command` must-block cell such as `gh ${X}--help` would cover it.
- NEEDS-HUMAN [human] — `template/tests/test_guard_parser.py:94`, `:96`, `:100` (with the docstring and comment changes at `:8`, `:77-85`): the brief's Test file section says #957's `test_guard_parser.py` is a regression guard that must stay "unchanged". The patch rewrites three `UNCHANGED` rows:
  - `gh pr comment 5 --body 'x; gh pr merge 5'` changes from 2 to 0.
  - `FOO=1 gh pr merge 5` changes from 0 to 2.
  - The Markdown-body draft row keeps exit 2, but its stderr changes from `SUBST` to the new `UNTRUSTED` text.

  The first two are forced by the brief's own Success criterion and its must-allow / must-block cells, so the brief contradicts itself here. The builder did not overreach. Still, a human should confirm that editing #957's guard file is accepted, and that the third row is intended: a single-quoted Markdown body on `gh pr create --draft` now gets a different block reason and points the model to `--body-file`.
- `template/src/pdca_harness/guard.py:49` and `template/.claude/hooks/builder_guard.py:135`: the allow answer `pdca-guard: allow` is defined twice, and only comments keep the two copies in sync. If they drift, the shim fails closed (no `gh` runs), so this cannot cause a false allow. The brief forbids asserting the literal, so no test can tie the two together either. This is informational and needs no action.

## Checked and found clean

- **`_pflag`** (`builder_guard.py:229-277`): handles `--`, `--flag=v`, shorthand bundles, `-X=v` and `-XGET`, and a value-taking flag with no value left (returns None, which blocks). This matches how pflag reads arguments. Through it, `--attach --draft` and `-t --draft` both give a draft-less read.
- **`_pr_create`, `_api`, `_auth_status`** (`:335-368`): an operand, an unknown flag, a non-GET method, a field / input / verbose flag in any spelling, and `-t`, `-at` or `--show-token=*` all block.
- **Wrapper and shell look-through:**
  - `_after_options` (`:410-444`) blocks when a word before the command is not literal.
  - `_code` (`:447-468`) skips the value of `-o`, `+o`, `-O` and `+O`.
  - Depth is bounded at `_MAX_DEPTH` (`:206`, `:510`).
- **`--argv` path:**
  - The allow line is printed only when `argv[:1] == ["--argv"]` and the verdict is 0 (`:675-677`).
  - A re-run passes the words as ASCII JSON (`:601-603`); lone surrogates round-trip through `ensure_ascii`.
  - If printing the allow line fails, the `except` block judges the call as with no parser, which blocks a `gh` call.
- **Shim** (`guard.py:50-66`): it passes `"$@"` with stdin from `/dev/null`, `|| exit 2` catches a block, and it compares exactly against the allow line, so an old hook that exits 0 and prints nothing fails closed. The `.format` placeholders do not collide with any other braces in the script.
- **Tests** (`template/tests/test_guard_shim.py`):
  - New cells use `_hook` / `_shim`, which give an explicit stdin and `timeout=_BOUND`.
  - Last round's finding is fixed: `test_blocks_every_gh_command_off_the_allow_list` now calls `require_bashwalker` (`:230`), so it can fail.
  - The fake `gh` records the exact argv (`:303`, `:421`).
  - The stand-in hook cells (`:378-403`) cover exit 0 with no output, exit 0 with another line, exit 2, and a closed stdin.
- **Doc passages:** consistent with the code. Under the rubric, `template/` and the rendered docs stay in step, and no new config key is added.

<!-- pdca:leaf-complete -->
