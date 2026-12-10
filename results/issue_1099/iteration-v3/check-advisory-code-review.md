# Advisory code review: #1099 (gemini `--include-directories` widening)

Lens: bugs the patch introduces, plus reuse, simplification and efficiency. Every line cited is on the patched target tree.

**Verdict: I found no correctness bug and nothing that needs a human.** Below are two optional cleanups and a list of what I checked.

## Optional cleanups (P3, not NEEDS-HUMAN)

- `template/src/pdca_harness/leaves.py:5945`: the offset of the driver's own grants comes from a second `_spawn_head(...)` call that runs separately from the `_spawn_argv(...)` at `leaves.py:5940`. Today the two agree, because `_spawn_argv` puts `extra_argv` right after `_spawn_head` (`leaves.py:224-225`). If someone later inserts a word between them, `own` would shift without any error. `DriverGrantsWithCommaAndPercent.test_the_drivers_own_grants_are_found_after_what_the_config_maps` (`template/tests/test_builder_sandbox_gemini_include_dirs.py`) covers this for the `-m` mapping, so I'm only noting it. If `_spawn_argv` returned the offset of `extra` itself, this would be correct by construction.
- `template/src/pdca_harness/families.py:661`, `families.py:683`: `gemini_include_dirs` and `gemini_cwd_moved` each run `_gemini_parse` over the same argv again. `gemini_argv_unconfined` (`leaves.py:5941`) has already parsed it twice. The cost is trivial because this runs once per Do launch on a short argv. Parsing once and passing the `sets` in would remove the duplication, but it isn't required.

## What I checked and found correct

- **Ownership test** (`families.py:670`): `own` counts the `gemini` word and `at` doesn't, and the `+1` adjustment lines them up. I checked it against `launched()` in the reader cells. A value is exempt only when all the words that give it lie inside the driver's range. After an operator's `--`, `_gemini_parse` stops before the driver's words, so nothing is exempt, which is right.
- **Trailing operator option before the driver's grants.** A trailing `--include-directories`, `-p`, `-w` or `--worktree` can't take the driver's `--include-directories` word as its value: `_gemini_takes` refuses a value that starts with `-` for `list` and `one`, and refuses `--x` for a short `str` option. The value-taking cases fall into `unread`, so they hit the earlier unconfined line, and a valueless `-w`/`--worktree` still counts as moving the cwd (`gemini_cwd_moved`). No case lets an operator's value pass as the driver's.
- **Lone empty value** (`families.py:671`): it's kept only when it is the only value across all spellings, driver's included. That matches `coerceCommaSeparated` running once over the whole array.
- **Quote stripping**: it applies only to a one-word (`=`) value with `len > 1`, which matches yargs-parser's `stripQuotes`, including its lone-quote behaviour.
- **Environment**: `{**os.environ, **env}` in `_gemini_widened` matches `_leaf_env` / `_inherited_env` (`leaves.py:636-649`), whose `drop` removes only sandbox keys. So `HOME` and `GEMINI_CLI_HOME` are read as the builder sees them.
- **Fail-closed rule**: no-string, `-`-leading, relative under `--worktree`, `%`-bearing, drive-relative and Windows-like-host values each add a reason and `continue`. None of them falls through to "confined".
- **Path containment**: `Path.is_relative_to` needs Python 3.9+, and `requires-python >=3.11` covers it. Both the grants and the values are compared by real path, so a symlink inside the bundle that points outside it is reported.
- **`_windows_like` extraction**: `leaves.py:5951` is a pure refactor of the `_gemini_sandbox_env` condition, with the same behaviour.
- **Sibling test change**: in `template/tests/test_builder_sandbox_gemini.py`, VALUES now uses `--allowed-tools skills` instead of `--include-directories skills`. `allowed-tools` is also a `("list", "")` option (`families.py:448`), so the cell still tests that a value-taking list option consumes a subcommand-named word. It doesn't weaken the test.
- **Gate evidence**: C4 is red without the fix and green with it (`gate-logs/C4-verify.log`). Both T3 suites fail only on the Claude publisher `PATH` test (`gate-logs/T3-suite.log:2106`, `:5913`) and on `test_render_then_slice` (`:83`). Neither touches code in this diff, and no `include_dirs` test fails.

<!-- pdca:leaf-complete -->
