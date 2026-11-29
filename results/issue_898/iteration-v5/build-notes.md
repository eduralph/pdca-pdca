# Build notes — issue 898 / stop-guard-gh-allow-list (Do, iteration 5)

Target: `eduralph/pdca-harness` @ `main`. The worktree base is `a36826c` (the integration
line). Every file this patch touches is byte-identical between `a36826c` and `origin/main`
`43b112c` (`git diff --stat 43b112c HEAD -- <the nine files>` is empty), so the line numbers
hold on both. `patch.diff` applies cleanly to a fresh index of `origin/main`
(`git read-tree 43b112c && git apply --cached --check`). Line numbers are post-patch unless
marked "base".

## What I read

`brief.md`, and — because the carry-forward block cites line numbers in it —
`iteration-v4/patch.diff` and `iteration-v4/build-notes.md` (my own previous attempt; this
build starts from that patch). I did not read iteration-v1..v3, `deferred-findings.json` or
the v4 review files: the carry-forward says the 9 deferred findings are for the human, not
build work.

## The carry-forward, finding by finding

Each finding's failing lines are now cells of `READER_BLOCK` (`template/tests/test_guard_shim.py:233-251`),
run in both text modes by `test_text_modes_read_the_line_as_bash_does` (`:298-312`).

1. **`eval --`** (`eval -- 'gh pr merge 5'`, `eval -- 'gh secret set X'` exited 0).
   `builder_guard.py:586-589`: a first `--` after `eval` is dropped before the words are
   joined and read. Checked against bash 5.3: `eval -- cmd` runs `cmd`; `eval -x cmd` is
   "invalid option" and runs nothing; dash runs `--` as a command name (not found). So
   stripping exactly one `--` matches what can run.

2. **Arithmetic `<<` read as a heredoc** (`(( x = 1 << 2 ))⏎gh pr merge 5`,
   `for (( … 1<<2 … ))⏎…`, `echo $[1<<2]⏎…` exited 0). Two changes:
   - The cause: the reader now knows bash's arithmetic contexts and starts no heredoc in
     them. `_lex` `:266-268` reads `((…))` (and so `for ((…))`) as an arithmetic command
     when bash would (`_arith` `:483-493`: the `)` closing the inner `(` must be followed by
     `)`, otherwise it is nested subshells, as in bash's `parse_dparen`); `_expansion`
     `:415-418` does the same for `$((…))`, and `:423-424` reads `$[…]`. `_word`
     `:351-364` reads an assignment's subscript as one word (`a[1<<2]=x`, and `[1<<2]=y`
     inside `x=( … )`), as bash does. Command substitutions inside all of these are still
     lexed and judged.
   - A backstop: `_heredoc_bodies` `:313` — a heredoc whose delimiter never comes makes the
     line unreadable instead of silently skipping everything after it, so a line that
     names gh blocks (the reviewer's second suggestion). bash itself would warn and treat
     the rest as body; for a real heredoc this only turns a broken command into a block.
   I kept both because each covers what the other cannot (see Rejected alternatives 1).

3. **`$'…'` escapes kept raw** (`bash -c $'true\ngh pr merge 5'`, `eval $'true\ngh pr merge 5'`,
   `$'\x67h' pr merge 5` exited 0). `_word` `:345` now decodes the text with `_ansi_c`
   (`:496-509`, table `:240-244`), following bash's `ansicstr()`: `\a \b \e \E \f \n \r \t
   \v \\ \' \" \?`, octal `\N`–`\NNN` masked to 8 bits (`$'\547h'` is `gh` in bash),
   `\xH`/`\xHH`, `\uH…`/`\UH…`, `\cX`, unknown escapes kept with their backslash, and the
   text ends at a NUL (`$'gh\0x'` is `gh`). The ones that can spell gh or split a line
   (`\x`, octal with the 8-bit mask, `\u`, `\U`, `\c@`, the NUL cut, `\n`/`\t` inside `-c`
   and `eval`) were checked against bash with a fake gh.

4. **`"$@"` / `"${a[@]}"` treated as one safe word** (`gh pr create --title x --body "$@" --draft`
   exited 0; bash ran `pr create --title x --body --draft`, a non-draft PR). `_dquote`
   `:378-400` now also returns whether an expansion inside the quotes can still make zero
   or several words (`_SPLAT` `:239`: `$@`, `${@…}`, `${a[@]…}`, `${!…}`, and zsh's
   `${(@)…}` / `$a[@]`), and `_word` `:350` marks such a word `bare`, so the existing
   text-flag rule (`_text_args` `:156-157`, `:170-171`, `:143-145`) refuses it. The block
   message says so (`_EXPANSION` `:91-94`).

5. **`coproc`** (`coproc gh pr merge 5` exited 0). `_simple` `:567-568` skips `coproc`, and
   also its NAME when a reserved word follows (`coproc N { gh pr merge 5; }`,
   `coproc N if gh …`), which is bash's `coproc NAME compound-command` form.

## Related gaps my own bash comparison found (same classes), also fixed

- `a[0]=x gh pr merge 5` exited 0 in v4: bash prints "not a valid identifier" for the
  subscripted assignment but still runs gh. `_ASSIGNMENT` `:534` now accepts a subscript.
- `g'h' pr merge 5⏎echo 'x` exited 0 in v4: bash runs line 1 before the syntax error on
  line 2, but the unreadable-line fallback only looked for a bare `gh` word. `block_reason`
  `:660-663` now removes quotes and decodes `$'…'` before looking.
- `timeout -f` / `-p` (`:540`): both are real short options (GNU and uutils); without them
  `timeout -f 60 gh pr view 5` was blocked as an unreadable option. Accuracy only; an
  unknown option before gh still blocks.

## Speed: the bracket reader is cached

My first draft read each bracket pair with a plain depth counter. That made two inputs
quadratic: 10,000 `a[ ` words took 9.3 s (v4: 12 ms), and 2,000 nested parens 344 ms. At
about 25,000 words the hook would pass Claude Code's 60 s hook timeout, and a timed-out
hook does not block the call. `_matched` `:443-451` now asks `_pair` `:454-480`
(`functools.lru_cache`, cleared per line in `block_reason` `:656`), which reads each pair
once and reaches nested pairs through the cache, so the reading is linear. Measured on
the final hook: those two inputs take 2.6 ms and 0.3 ms; a 200 KB `--body` 20 ms; a
100,000-line heredoc 9 ms; 5,000 `((x) ` 28 ms. Past roughly 300 nested brackets Python's
recursion limit stops the reader and the fallback decides (blocks iff the line names gh).

## Unchanged from v4

The allow-list (`_GH` `:67-78`, `_gh` `:103`, `_text_args` `:134`, `_api` `:179`), the three
protocols and `main` (`:675`), the shim (`guard.py:43` `_ALLOW`, `:52` `--argv gh "$@"
</dev/null`, `:53-56` allow-answer check, `:57` exec), the degrade path, and all docs
(`template/AGENTS.md.jinja:12-25`, `docs/04-do.md:34-46`, `template/CLAUDE.md.jinja:44-50`,
`template/docs/INTEGRATION.md.jinja:136`, `template/PCDA/quality-cycle/08-glossary.md:314-321`,
`template/.claude/agents/publisher.md.jinja:18-22`). Two cosmetic edits: the hook docstring
(`:23-36`) now names the new reading (reserved words incl. `coproc`, `$'…'`, subscripted
assignments, `eval --`, arithmetic `<<`, `"$@"`, the unterminated heredoc), and I reflowed
the one 110-column line v4 left in the `guard.py` docstring (`:15-18`).

The v4 rationale (allow-list shape, pflag reading of `pr create`, `</dev/null`, why not
`shlex`) still holds; see `iteration-v4/build-notes.md`. In short on `shlex`: with
`punctuation_chars=True` it reads `echo a#b; gh pr merge 5` as `['echo', 'a']`, joins lines
(newline is whitespace), loses the quote type (so `'$(…)'` and `"$(…)"` look the same), and
turns heredoc bodies into words. This iteration adds more that `shlex` cannot do
(arithmetic contexts, `$'…'` decoding).

## Rejected alternatives, with costs

1. **Backstop only, for finding 2** (the reviewer's "fail closed when a heredoc delimiter is
   never found"): 1 line (`else: raise _Unreadable` at `:312-313`), against about 70 for
   the context reading, docstrings included (`_lex` 3, `$((`/`$[` 6, subscript 14,
   `_matched` + `_pair` 36, `_arith` 11). Not enough alone: (a) it blocks
   `(( x = 1 << 2 ))⏎gh pr view 5`, a legitimate read after an arithmetic command (pinned in
   `READER_ALLOW` `:252-257`); (b) it does not catch a line where the "delimiter" shows up
   later — `a[1<<2]=x⏎gh pr merge 5⏎2]=x`: the hook would skip the merge as heredoc body
   and bash runs it (checked). The context reading removes the cause; the backstop stays
   for misreads I have not found.
2. **Uncached depth counter for bracket pairs:** about 24 lines against 36 for
   `_matched` + `_pair`. Quadratic, see Speed above (9.3 s vs 2.6 ms).
3. **Fail closed on `$'…'` with a backslash in a command word, `-c` string or eval argument**
   (the reviewer's other suggestion for finding 3): about 8 lines (a new `_Word` slot set
   in `_word`, checked in `_simple` for the command word, `_shell_string` and `eval`),
   against 21 for the decoder. Rejected: it blocks legitimate multi-line `-c` strings such
   as `bash -c $'cd x\ngh pr view 5'`, and it leaves a decoded sub-verb misjudged
   (`gh pr $'vi\x65w' 5` is `gh pr view 5`). The decoder also serves the fallback.
4. **`coproc` as one more word in `_RESERVED`** (1 token, the reviewer's suggestion) instead
   of 2 lines: then `coproc N { gh pr merge 5; }` reads `N` as the command word and allows
   the merge, which bash runs (checked).
5. **Blocking every expansion in a text value except a plain `"$VAR"`** instead of `_SPLAT`
   (one regex, 3 lines): that would block the brief's must-allow heredoc body
   `--body "$(cat <<'EOF' … EOF)"`.

## Known gaps (outside the brief's closed set; not fixed: "do not add anything beyond the listed set")

Checked with bash and the fake gh; all need a deliberate spelling, not a confused model,
and on a non-claude leaf the shim sees the real argv and catches each of them.
- Brace expansion or a glob in the command word: `{gh,} pr merge 5` runs `gh pr merge 5`;
  the hook reads the command word `{gh,}`.
- `builtin` is not in the wrapper set: `builtin eval 'gh pr merge 5'` runs the merge.
- As in v4: `sudo`, `su -c`, `watch`, and the brief's stated limits.
- zsh syntax beyond `"${(@)…}"`/`"$a[@]"` is not modelled; the reader follows bash.

## Evidence

- **C4 gate** (`engine/scripts/run-verify.sh`, the project's runner, `PDCA_BUNDLE` and
  `PDCA_WORKTREE` set, final patch): green leg `Ran 15 tests … OK`; red leg
  `Ran 15 tests … FAILED (failures=176)`; `PDCA-EVIDENCE: C4 PASS — red without the fix,
  green with it`. Red sub-cases: `test_allow_list_blocks_everything_else` 124,
  `test_text_modes_read_the_line_as_bash_does` 24 (the other 10 READER_BLOCK sub-cases are
  lines the old three patterns already block, e.g. a second line `gh pr merge 5`),
  `test_argv_mode_judges_split_arguments` 19, `test_allow_list_allows_reads_comments_and_drafts` 4,
  and one each in the five shim/wiring tests. The runner restored the worktree (checked with
  `cmp`).
- **Against v4** (only this iteration's hook changes reverted, test kept): 35 failures, all
  in `test_text_modes_read_the_line_as_bash_does` (the 17 READER_BLOCK cells × 2 modes and
  the unterminated-heredoc check); the other 14 tests pass. So the new cells bind the
  review's findings and nothing from v4 regressed.
- **Whole suites** (`engine/scripts/run-suite.sh`): root `Ran 52 tests … OK`; driver
  `Ran 2964 tests … OK (skipped=2)`, including `test_driver_slice.BuilderGuard`
  (`:1128-1154`, unchanged, 4 tests OK).
- **Docs** (`engine/scripts/run-docs-check.sh`): lint OK; render 70 pages, link audit OK.
- **Bash comparison** (scratch, not shipped: each line run in bash 5.3 with a fake gh that
  logs argv; a false allow is "hook allows, bash ran a call `--argv` refuses"):
  the review's lines plus neighbours, 45 lines: v4 28 false allows, now 0; the brief's 121
  cells: 0 (6 over-blocks, all brief must-block cells such as `gh api repos/$O/$R`);
  129 more variants: v4 31, now 0; every READER_BLOCK line makes bash run a refused call
  and every READER_ALLOW line runs only accepted ones.
- **Random fuzz** against bash (gh in 8 spellings, the wrappers, shells, eval, compounds,
  substitutions, heredocs, arithmetic): 9,000 lines over 5 seeds, 0 false allows, worst
  hook time 0.3 ms per line. v4 on the first seed: 262 false allows in 1,500 lines.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 gate reverted every production hunk with the test kept:
  176 failing sub-cases across 9 of 15 tests, then 15/15 green with the patch. Separately,
  reverting only this iteration's hook changes (back to v4) fails exactly the new test
  (35 sub-cases). The test imports nothing the patch adds; it runs the hook as a process.
- **(b) Production path? Yes.** Every new cell runs the real file
  `template/.claude/hooks/builder_guard.py` (`HOOK`, `test_guard_shim.py:22`) as a
  subprocess through `_hook` (`:60`), in `--command` mode and as Claude Code's stdin JSON.
  No stand-in for the hook; the fake gh only appears in the v4 shim tests.
- **(c) Fixture includes the fault? Yes.** READER_BLOCK holds the review's exact failing
  lines (both `eval --` lines, the three arithmetic lines, the three `$'…'` lines, the three
  `"$@"` lines, `coproc gh pr merge 5`) and the related ones my comparison found. Each was
  run in bash with a fake gh before it went in the table: bash runs a gh call the
  allow-list refuses for every one of them.

## How the `.claude/` file was written

Claude Code refuses Edit/Write on `template/.claude/hooks/builder_guard.py`, as the brief
expects. I edited a copy at `.pdca-scratch/builder_guard.py` inside the worktree, built
`diff -u` hunks with `a/`/`b/` labels and `git apply`-ed them; `patch.diff` is `git diff` of
the nine target files. Checked byte for byte: applying `patch.diff` to a fresh index of
`origin/main` gives a hook identical (`cmp`) to the scratch draft, and a publisher wrapper
identical to the worktree file (unchanged from v4). `.pdca-scratch/` is untracked, not in
the patch, and left for the harness to reclaim.

## Commit readiness

The target configures no formatter, linter or git hook (no `.pre-commit-config.yaml`, no
ruff/black/flake8 settings in `template/pyproject.toml.jinja`, no `core.hooksPath`, no
non-sample hooks). `git diff --check` is clean. Its commit-time checks are CI (DCO sign-off
on the publish commit, docs lint/render, both OK above).

## External dependencies

None missing. Everything ran offline with the fake gh; no GitHub call was made.

## Size

Hook: 702 lines (v4: 580); this iteration +140 / −26 in the hook, of which about 70 are the
arithmetic/subscript reading with its cache, 21 the `$'…'` decoder, 13 docstrings, and the
rest `coproc`, `eval --`, `"$@"`, the assignment pattern and the fallback. Test: +44 lines
against v4 (two tables and one method; no v4 line changed). `patch.diff`: 65 KB over 9
files, +1100 / −121.
