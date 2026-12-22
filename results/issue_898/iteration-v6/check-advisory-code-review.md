# Advisory code review — issue 898 / stop-guard-gh-allow-list

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. This is a static review: bashwalker is not importable in this sandbox, so I could not run any hook cell myself. For verdicts I rely on the frozen gate logs: C4 PASS, T3 root and driver suites OK.

## Findings

- NEEDS-HUMAN [human] — `template/tests/test_guard_parser.py:94`, `:96`, `:100` (plus docstring `:8` and the new `UNTRUSTED` constant `:77-82`). The brief's Test file clause names #957's `test_guard_parser.py` as a regression guard that must stay "unchanged". The patch edits three `UNCHANGED` rows:
  - `gh pr comment 5 --body 'x; gh pr merge 5'`: 2 → 0.
  - `FOO=1 gh pr merge 5`: 0 → 2.
  - `gh pr create --draft --body 'see [x](\`y\`)'`: SUBST → UNTRUSTED.

  Each new verdict is what the brief's own allow-list demands, and the first two are listed must-allow / must-block cells. So the brief contradicts itself here, and leaving the file alone was not an option. A human should accept the deviation explicitly at sign-off and not let it pass silently. The third row also changes the user-facing text: a single-quoted Markdown body is now refused with the "does not trust" message, not the substitution one. That follows from #957's untrusted rule, but it is a visible behaviour change and the human should know about it.
- NEEDS-HUMAN [impl] — `template/.claude/hooks/builder_guard.py:212-260` (`_pflag`) and `:302-315` (`_expansions`). Brace expansion is not handled anywhere. Whether a `gh` call can be blocked by the expansion rule depends entirely on bashwalker marking a word `literal=False`. Suppose bashwalker 0.2.1 reports a brace word such as `{-XPUT,x}` as literal. Then `gh api {-XPUT,x}` reads as operand-only, a GET, and is allowed, while bash runs `gh api -XPUT x`. Likewise `gh api x {-f,a=b}` would let a field through. I could not check this without bashwalker. Add these two must-block cells (and `gh pr create --draft {--web,--title=x}`-style variants) so the suite settles it. If they are allowed, block any literal word that holds an unquoted `{…,…}` or `{a..b}` in a `gh` command.
- NEEDS-HUMAN [impl] — `template/tests/test_guard_shim.py:186` (`test_blocks_every_gh_command_off_the_allow_list`). Unlike the allow test, this test has no `require_bashwalker(self)`. Every `MUST_BLOCK` / `ARGV_BLOCK` line names `gh`, so without the parser the hook's no-parser path (`builder_guard.py:532-540`) blocks every one of them, and that message also contains `STOP discipline`. The test therefore passes whatever the allow-list does on any runner without bashwalker; AGENTS.md says the allow cells skip in exactly that case. It does bite in C4/T3, where `.venv` has bashwalker. Still, a run without the parser reports it green when it has proved nothing. Rubric: "a test must be able to fail". Add `require_bashwalker(self)`, or assert that stderr does not contain the no-parser text.
- `template/.claude/hooks/builder_guard.py:454-462` (`_head`). This builds a fresh `bashwalker.Invocation(...)` by keyword for every simple command on every line, including non-`gh` ones such as `ls`. That ties the hook to the dataclass's full constructor signature, not just to the `walk` / `ParseRefused` surface that `_parser_problem` (`:549`) checks. The same goes for `_one_quoted_word` (`:263-287`), which walks raw tree-sitter node types (`command` / `command_name` / `string`, `start_byte`). Both fail closed for `gh` lines through `main`'s `except BaseException` (`:662-665`), so this is safe under the exact pin. But a bashwalker bump that changes either surface turns every `gh` call into the opaque "The guard failed: TypeError" block. Simpler options:
  - at depth 0, call `command_head(invocation)` on the reported invocation itself, and only build a synthetic one for a wrapper's tail;
  - extend `_parser_problem` to probe `command_head`, `Invocation`, `parse_source` and `untrusted_features` too, so a drifted parser gets the actionable install message.

  Advisory, P3.
- `template/src/pdca_harness/guard.py:49`. The new refusal line interpolates `{guard}` inside a double-quoted `echo` string. A harness root path containing `$`, a backtick or `"` would be expanded or break the shim's syntax. The same path is already interpolated at `:47` (and was before this patch), so this adds little new exposure; quoting both through `shlex.quote` would close it. P3.
- `template/.claude/hooks/builder_guard.py:128` / `template/src/pdca_harness/guard.py:40`. `_ALLOW` is defined twice, and only a comment says the two must match. The shim tests that need an allow (`test_guard_shim.py`: `test_shim_judges_the_arguments_as_gh_gets_them`, the allowed path of `test_shim_blocks_ready_and_passes_draft_through` (`:254`), `DoBuildWiring`) would go red on drift, so the duplication is covered by the suite. No action needed; noted for reuse only.

Beyond the bullets above, I traced the rest of the new code by hand and found no defect:
- `_pflag`: attached, bundled and `--` forms; value consumption that hides `--draft`.
- `_pr_create`, `_api`, `_auth_status`.
- `_after_options`: timeout operand, `nice -N`, `env -`, assignments.
- `_code`: `-lc`, `--rcfile`, `-o`.
- The `--argv` / `--child` re-run hand-off: an allow is printed only by the parent, only in `--argv` mode.
- The shim's `|| exit 2` plus exact-answer check.

They match the brief's Success criterion and Cases.

<!-- pdca:leaf-complete -->
