# Advisory code review — issue 898 / stop-guard-gh-allow-list

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. I
grounded every line cited here on `$PDCA_TARGET` (the patched tree). I could not run the hook
myself: no Python in reach of this sandbox has `bashwalker`, and I did not search other
checkouts for one. Runtime behaviour is therefore taken from the frozen gate logs:
`gate-logs/C4-verify.log` shows the green leg OK at 35 + 19 tests and the red leg failing on
verdicts; `gate-logs/T3-suite.log` shows 4183 tests OK.

**Verdict: no correctness defect found, and no NEEDS-HUMAN item.** What I traced:

- Hook `--argv` mode is fail-closed end to end: `template/.claude/hooks/builder_guard.py:700-702`
  takes the words as given, `:599-600` judges them as literal words with `names_gh=True`, and
  `:619` blocks any missing-parser case because the joined words always hold `gh`. The re-run
  passes the words on as a JSON list (`:669-670`, read back at `:713-716`), never joined. Only
  the parent prints the allow answer, and only in `--argv` mode (`:743-745`). An empty `--argv`
  returns 0 with no answer (`:731-732`), which the shim treats as a block.
- Shim, `template/src/pdca_harness/guard.py:54-55`: `$?` inside `[ … ]` is the exit status of
  the `verdict=$(…)` assignment, and command substitution strips the trailing newline. So the
  real `gh` runs only on exit 0 together with the exact answer, and stdin is closed. This is
  correct POSIX sh.
- The pflag emulation (`builder_guard.py:263-310`) matches pflag on the cases that matter:
  - a value-taking flag takes the next word even when it starts with `-`;
  - `-X=GET` and `-XPUT` bundles are read correctly;
  - after `--` every word is an operand.
  
  `_pr_create` (`:369-377`) blocks bundles that contain `d`, operands, `--draft=false` and
  unknown flags. `_api` (`:380-386`) compares the method in upper case and blocks a `--method=`
  with no value.
- Expansion rule: `_expansions` (`:349-366`) checks every word of the call, pre-verb
  `--repo=$R` included. A refused text value returns `_EXPANSION_MSG`, which names
  `--body-file`, before the `_SUBST_MSG` check runs, which is Block-messages rule (4).
  `_SUBST_MSG` is reached only for `pr` sub-verbs on the list, because `_gh` (`:424-425`)
  returns earlier for every other sub-verb. In `_text_value` (`:337-346`), the
  `opening.end_byte - len(opening.type)` offset handles the leading blanks that the `$`/`${`
  token absorbs. Arithmetic, `${…}` operators and positional parameters fail the fullmatch.
- Look-through:
  - `_after_options` (`:434-468`) gives up on unknown options and on non-literal words before
    the command.
  - `_code` (`:471-497`) treats an unknown `--long` shell option as unreadable, while
    `--rcfile` / `--init-file` take their value. It handles `trap --` and `eval --`.
  - `alias` is never walked (`:533`).
  - The command word is lower-cased and `.exe` is stripped (`:519-520`), while `_GH_WORD`
    stays case-sensitive (`:244`), as the brief requires.
- No rubric defect class applies. The change touches no bundle, branch, tracker, lock or
  workflow state. The new code parses shell, not Markdown. The test changes stay inside the
  two guard suites that T3 runs. Template and docs move together: the `pdca.toml.jinja`
  comments and the `docs/` passages are both updated.

Notes below P3; none needs action. I list them so a later round does not raise them again:

- `template/src/pdca_harness/guard.py:44` repeats the hook's `_ALLOW` literal
  (`builder_guard.py:160`) instead of reusing it. The hook is not importable as a module, so
  the copy is reasonable. If the two drift apart, the shim fails closed, and the ShimEnv
  draft pass-through cell (`template/tests/test_guard_shim.py:473-486`) would go red. No change
  is needed.
- `template/src/pdca_harness/guard.py:56`: when the hook blocks, the user sees two
  `Blocked by the builder STOP discipline` lines, the hook's reason and then the shim's
  "did not allow it". This is cosmetic, and the second line is the only message when the hook
  is too old or crashes, so it is worth keeping.
- `builder_guard.py:223` with `:456-459`: `env -S 'gh pr merge 5'` gives an empty command
  after the options and passes. The brief lists `env -S` as a stated limit (Cases → Stated
  limits), so I am not raising it as a finding.
- Efficiency: one `gh` line can be parsed up to four or five times by bashwalker (`walk`,
  `_with_dashes`, an optional second `walk`, `_unread_substitution`, and one `parse_source`
  per text value). Lines are capped at 8 KiB and the hook runs once per tool call, so the cost
  is negligible. Simplifying this is not worth the risk.

<!-- pdca:leaf-complete -->
