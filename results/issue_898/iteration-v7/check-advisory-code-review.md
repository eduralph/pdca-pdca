# Advisory code review — issue 898 / stop-guard-gh-allow-list

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This is advisory and does not gate anything. I checked every line cited below on `$PDCA_TARGET` with the patch applied. bashwalker is not installed in this sandbox, so I could not re-run the hook myself. Verdicts that depend on how bashwalker marks a word come from the frozen C4 log (`gate-logs/C4-verify.log`, green leg: 35 + 14 tests OK).

## Findings

- NEEDS-HUMAN [human] — **The patch edits `template/tests/test_guard_parser.py`, which the brief froze.** Brief §Test file says this file is a regression guard: "unchanged, must stay green". The patch rewrites three of its `UNCHANGED` rows: `template/tests/test_guard_parser.py:94` (2→0), `:96` (SUBST→UNTRUSTED text) and `:100` (0→2, BLOCK). It also edits the module docstring (`:8-9`).
  - Rows `:94` and `:100` follow from the brief's own Cases. `gh pr comment 5 --body 'x; gh pr merge 5'` is in must-allow. `FOO=1 gh pr merge 5` must block, because leading assignments are on the look-through list. So the brief contradicts itself, and the builder picked the Cases.
  - Row `:96` still exits 2, but with a different message: the untrusted-line rule this patch adds (`template/.claude/hooks/builder_guard.py:508-509`) now fires before the substitution rule.
  - A human should decide whether this edit to the #957 file is accepted, since it goes against a plain "unchanged".

- **`\bgh\b` matches words that are not `gh`, which causes false blocks (fail-closed, low severity).** The patch reuses #957's no-parser regex `_GH_WORD = re.compile(r"\bgh\b")` (`template/.claude/hooks/builder_guard.py:202`) in three new places:
  - the `trap`/`alias` rule (`:494` → `:397`);
  - the untrusted-line gate (`:501`, `:508`);
  - the wrapper/shell "unreadable" fallbacks (`:486`, `:491`).

  `\b` sits between `h` and `-`, so `trap 'git push origin gh-pages' EXIT` is blocked even though no `gh` runs. So is any line bashwalker does not trust that merely contains the text `gh`, such as a commit-message heredoc that says "gh". The brief asks for "a word naming `gh`". Matching a whole shell word (e.g. `(?<![\w./-])gh(?![\w.-])`, or comparing word basenames for `trap`/`alias`) would conform more closely. It is a P3 because it fails closed and never allows anything it should block, so a follow-up issue is enough under the rubric.

- **The substitution message is out of date (P3).** `_SUBST_MSG` (`template/.claude/hooks/builder_guard.py:97-100`) is still the text for any `gh pr …` word holding `$(`/backticks (`:321-323`). It tells the model to "write the gh arguments literally". After this patch, a double-quoted `"$(…)"` `--title`/`--body` value is allowed, so for `gh pr create --draft --title $(x)` the right advice is to quote it, which is what `_EXPANSION_MSG` (`:109-115`) says. The text is kept so `test_guard_parser.py`'s `SUBST` rows still match byte for byte. That is fine, but the model gets weaker guidance on `gh pr` lines than on other `gh` lines.

- **A duplicated constant, held together only by an indirect test (informational, no action needed).** `_ALLOW = "pdca-guard: allow"` is defined twice: in `template/src/pdca_harness/guard.py:40` and in the hook at `template/.claude/hooks/builder_guard.py:131`. Both have comments that pair them. The hook is a standalone file the shim cannot import, so the duplication is justified. If the two drift, the shim fails closed, and `test_shim_judges_the_arguments_as_gh_gets_them` (`template/tests/test_guard_shim.py:357`) would go red, because it runs the real hook through the real shim.

## Checked and clean

- **Shim (`template/src/pdca_harness/guard.py:42-53`):**
  - `--argv gh "$@" </dev/null` passes the arguments exactly as `gh` gets them and gives the hook a closed stdin.
  - `|| exit 2`, plus an exact match on the allow answer, keeps the real `gh` from running when an old hook exits 0 with no answer.
  - `$(…)` strips only the trailing newline. If writing the answer fails (`:667-669`, caught at `:671-674`), the hook returns 2 for any `gh` argv.
- **Hook entry point (`main`, `:648-674`):** the allow line is printed only in `--argv` mode, and only after the verdict, re-run included. The child prints `_LOADED`, not the allow answer, and its stdout is never forwarded. An empty `--argv` returns 0 with no answer, so the shim blocks.
- **Flag reading (`_pflag`, `:221-269`):**
  - It matches pflag's long/`=`/shorthand-bundle/`-x=v` rules for the cases in the brief.
  - Unknown flags and missing values return `None`, so the command blocks.
  - A word taken as a value never counts as `--draft`.
  - Bundles that hold `d` block because of `_DRAFT` (`:135`, `:334`).
- **Expansion exemption (`:299-324`):** it is matched by the identity of the value word that pflag returns, so only a real title/body value is exempt. The `-t"$T"` and `-dt "$T"` spellings fall through to a block (fail closed).
- **Wrapper and shell reading (`_after_options`/`_code`, `:402-460`):** these cover option bundles, `--opt=v`, `nice -N`, `env` assignments, and `-o`/`-O` arguments. Anything they cannot read is "unreadable", and that blocks when the line names `gh`.
- **Carry-forward items from iteration 6:**
  - The block table now calls `require_bashwalker(self)` (`template/tests/test_guard_shim.py:218`).
  - Brace-expansion must-block cells were added (`:137-145`) and are green on C4.
- **Tests:**
  - New hook and shim cells use an explicit stdin and `timeout=` (`:209-213`, `:338-343`).
  - Both fake `gh` scripts record argv exactly (`:291`, `:409`).
  - The edits to existing assertions are limited to the `:315` / `:443-449` rewrites the brief allows.
- **Template and rendered docs:** no new config key was added. Every changed doc is under `template/` or is a harness doc the brief lists.

<!-- pdca:leaf-complete -->
