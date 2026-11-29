# Advisory code review — issue 898 / stop-guard-gh-allow-list

Lens: bugs the patch introduces, plus reuse and simplification. Grounded on the patched tree at `$PDCA_TARGET`. I checked each finding by running the real hook with `--command`, and checked the bash side with a fake `gh` on `PATH`.

## Correctness

- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:279-283`: inside `$(…)`, the lexer ends the substitution at the first `)` it sees at depth 0. A `case` pattern's `)` is not an opening paren, so a `case` inside `$(…)` closes the substitution too early. Everything after that point is read as plain words of the outer command, or as text inside the outer double quotes. Each of these exits 0 from `--command`, and bash runs `gh pr merge 5` (confirmed with a fake `gh`):
  - `echo $(case x in x) gh pr merge 5;; esac)`
  - `echo "$(case x in x) gh pr merge 5;; esac)"`
  - `gh pr comment 5 --body "$(case x in x) gh pr merge 5;; esac)"`

  The last one is the realistic case: a body built from a `case` in an allowed text-flag value. `x=$(case …)` happens to block, because the leftover `gh` becomes the command word after the assignment. Possible fixes: track `case … in` / `esac` while `close` is set, so a pattern `)` doesn't count, or fail closed when a `$(…)` body holds the word `case` and the rest of the line names `gh`. Add these lines to `READER_BLOCK`.
- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:425-438`: the unquoted `${…}` scan ends at the first `}` and ignores single quotes. Bash treats `'…'` as quoting inside an unquoted `${x:-…}`. So `echo ${x:-'}'} "'" ; gh pr merge 5 # "` exits 0 from the hook: the hook reads the rest of the line as one quoted word, while bash runs `gh pr merge 5` (confirmed). This is contrived, and a confused model is unlikely to write it. The fix is small, though: skip `'…'` in that loop, the way `_pair` does at `:465-469`.
- `template/.claude/hooks/builder_guard.py:153-154` and `:162-164`: `--draft=1`, `--draft=TRUE` and `-d=1` are blocked. pflag (the flag library `gh` uses) reads all of them as true. This fails closed and the brief only names `--draft=true`, so I'm noting it, not raising it.
- NEEDS-HUMAN [human] — `template/.claude/hooks/builder_guard.py:143-145`, `:156`, `:170`: an expansion is allowed only when it is double-quoted. So `gh pr comment 5 -b $MSG` and `gh pr create --draft --title $T` exit 2. The Success criterion allows an expansion "as the value of `--title`/`-t`/`--body`/`-b`" and doesn't say it must be quoted. Every must-allow cell in the brief is quoted, so the tests pass. The stricter rule makes sense: an unquoted `$T` can split into extra flags such as `--draft=false`. But it narrows the stated allow-list, so a human should confirm it.

## Shim (`template/src/pdca_harness/guard.py`)

- `template/src/pdca_harness/guard.py:52-57`: correct. `"$@"` is passed through, stdin is `/dev/null`, and `gh` runs only when the hook prints the exact allow line. A non-zero exit, a silent exit 0 or any extra output all fail closed. No issues found.

## Reuse / simplification

- `template/.claude/hooks/builder_guard.py:62` and `template/src/pdca_harness/guard.py:43`: the allow token is defined in two places. The hook is a standalone script and can't import from the package, so the copy is reasonable. A drift between the two would make `ShimEnv.test_shim_hands_gh_each_argument_whole` fail (it runs the real hook), so a mismatch can't ship silently. No change needed.
- Beyond that, the reader is large but scoped to the brief's closed look-through set. I found no duplicated helper or needless hot-path work: the `_pair` cache is cleared on every `block_reason` call (`:656`), and the hook runs as a short-lived process.

<!-- pdca:leaf-complete -->
