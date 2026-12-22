# Build notes — issue #898 (stop-guard-gh-allow-list), iteration 7

Target: `eduralph/pdca-harness @ main`. The C4 base is #957's folded integration line: the
worktree HEAD is `b0251be` ("pdca-integrate: issue_957", over `46497ee`), which is
`stack-base-tip`. A "base :N" is a line on `b0251be`. An unqualified `path:N` is a line on
the patched tree, which is `b0251be` with `patch.diff` applied. Probes ran under GNU bash
5.3.9, bashwalker 0.2.1 (the instance `.venv`, Python 3.14.4) and gh 2.108.0.

`patch.diff` covers 17 files, +893/−124. The production code is the hook and the shim. The
tests are `template/tests/test_guard_shim.py` (the file the brief names) and three rows of
`test_guard_parser.py` (§3). The docs are the passages listed under Scope (§5).

## 0. This iteration: the carry-forward, addressed

**Starting point.** I applied v6's `patch.diff` (`iteration-v6/`) unchanged; `git apply` was
clean on `b0251be`. I then fixed the three implementation findings on top of it. The diff
from v6 touches only the hook (its docstring, one message, one constant, one check in
`_one_quoted_word`) and `test_guard_shim.py`. The shim, the docs and `test_guard_parser.py`
are byte-identical to v6. I did not act on the 13 deferred findings; they are held for the
human.

### Finding 1 — a one-word scalar in a text value was blocked (C5)

- **Cause.** v6's `_one_quoted_word` refused any `@` inside a parameter expansion
  (`b"@" in text`, v6 `builder_guard.py:280`). That blocked
  `"${MESSAGE:-contact@example.com}"`, which bash makes ONE word of. It returned 2 in both
  text modes.
- **Ground truth.** I asked bash 5.3.9 rather than reasoning. I counted the words (`$#` of a
  function given the value) with 0, 1 and 2 positional parameters, `A=(a1 "a 2")` set and
  `X` unset:
  - **One word in every scenario:** `"${MESSAGE:-contact@example.com}"`, `"${X:-@}"`,
    `"${MAIL#*@}"`, `"${MAIL/@/ at }"`, `"${Y@Q}"`, `"$*"`, `"${A[*]}"`,
    `"${X:-$(echo "$@")}"`, `"${X:=$@}"`.
  - **Zero or several words:** `"$@"`, `"${@}"`, `"${@:2}"`, `"${@@Q}"`, `"${A[@]}"`,
    `"${A[@]:-x}"`, `"${A[@]@Q}"`, `"${!P@}"` (14 words), `"${!A[@]}"`.
  - **Nested in a default, also several:** `"${X:-$@}"`, `"${X:-"$@"}"`, `"${X:-${@}}"`,
    `"${X-$@}"`, `"${Y:+$@}"`, `"${X:-${A[@]}}"`.
  - **Not an all-elements form:** `${A[ @ ]}`, `${A["@"]}` and `${A[\@]}` are arithmetic
    errors in bash.
  - **Indirection:** `"${!Y}"` with `Y=@` or `Y='A[@]'` gives 2 words, so every `${!…}`
    must stay blocked.
- **Fix.** I added `_MANY_WORDS = re.compile(rb"\$@|\$\{[@!]|\[@\]")`
  (`template/.claude/hooks/builder_guard.py:143`, comment `:138-142`). `_one_quoted_word`
  searches each parameter-expansion part's text for it (`:291-293`, docstring `:273-276`).
  It names exactly the forms that split: `$@`, `${@…}`, `[@]` and `${!…}`, wherever they
  stand in the expansion. That includes a default, and so all six nested cells above.
- **Why the expansion's text and not its tree-sitter node types.** tree-sitter-bash parses
  the default in `${X:-$@}` as a plain `word '$@'`, not as a `special_variable_name`. It
  parses `${MESSAGE:-contact@example.com}` as `variable_name 'contact'` + `word
  '@example.com'`. A node-type walk would therefore pass `"${X:-$@}"`, which bash splits.
  The line is still read only by bashwalker. The regex judges the text of an expansion node
  that bashwalker's grammar has already delimited; it reads no shell.
- **Same pattern as bashwalker.** The pattern is the `@`/`!` half of bashwalker's own
  private `_MANY_WORDS` (`bashwalker/core.py:4256`, used by `_may_split` `:4286-4306`). Its
  `$*`/`[*]` forms give one word when quoted, so I left them out. I did **not** import the
  private symbol. A rename on a future pin bump would raise inside the hook, and `main`
  would turn that into "every gh command blocked" (`:671-674`).
- **The remaining route to a split: a nameref.** In bash 5.3.9, `declare -n R='A[@]'` makes
  a plain `"$R"` two words. So `A=(x --draft=false); declare -n R='A[@]'; gh pr create
  --draft --title "$R"` would run `gh pr create --draft --title x --draft=false`, a
  non-draft PR. Neither v6 nor this patch needs new code for this:
  - bashwalker marks every `declare|typeset|local -n` untrusted (`core.py:2687-2693`).
  - The hook blocks an untrusted line that names gh (`builder_guard.py:508-509`).
  - The `eval 'declare -n …'` spelling is caught when `_judge` walks eval's code again
    with `names_gh` carried along (`:488-492`).

  Spellings through `bash -c` and a function are blocked too. All four exit 0 on the base.
  I pinned the direct and the `eval` spellings as cells, so a parser bump that dropped the
  untrust could not reopen the route silently.
- **Docs.** The hook docstring's expansion paragraph (`:26-33`) now gives
  `"${T:-me@host}"` as passing and names what never passes.
- **Cells.** `ONE_WORD` (`template/tests/test_guard_shim.py:189-196`, 4 cells) and
  `MANY_WORDS` (`:197-207`, 6 cells), each judged in **both** text modes, `--command` and
  JSON, by `test_a_quoted_text_value_passes_only_as_one_word` (`:244-258`).

### Finding 2 — brace expansion was never settled

- **What bashwalker reports (checked, not assumed).** bashwalker 0.2.1 gives every
  unquoted `{` or `}` the cause "brace", so the word is `literal=False` (`lex_word`,
  `core.py:404-405`). `walk` reports `{-XPUT,x}`, `{-f,a=b}`, `-X{PUT,}`, `x{1..3}` and
  `repos/{owner}/{repo}` as not literal. Quoted (`'{a,b}'`) or escaped (`\{a,b\}`) braces
  stay literal, and bash does not expand those either. A brace word in a gh command is
  therefore an expansion, and the expansion rule blocks it. A brace that hides the command
  word or a wrapper operand is blocked as untrusted or unreadable.
- **No hook logic was needed.** The finding's fallback was "block any literal word that
  holds an unquoted `{…,…}`". Rejected: with 0.2.1 no such word is literal, so the check
  would be dead code, and deciding "unquoted" means scanning quotes and escapes. That is the
  hand lexer the brief forbids.
- **Cells.** Seven must-block cells (`test_guard_shim.py:137-145`). For each, I confirmed in
  bash what it makes (shown on the right of each cell):
  - `gh api {-XPUT,x}` → `gh api -XPUT x`
  - `gh api x {-f,a=b}` → `-f a=b`
  - `gh pr create --draft {--web,--title=x}` (the finding's own example)
  - `gh pr create {--draft,--draft=false} --title x` → `--draft=false` last, so not a draft
  - `gh api -{X..X}PUT x` (`{a..b}`) → `-XPUT`
  - `timeout {5,gh} pr merge 5` → `timeout 5 gh pr merge 5`
  - `gh pr {merge,} 5` → `gh pr merge 5`

  All seven exit 0 on the base.
- **Proof that they can fail.** I built a scratch mutant hook that forces brace words to
  `literal=True`, which is the finding's hypothetical. Three cells go red under it:
  `gh api {-XPUT,x}`, `gh api x {-f,a=b}` and `timeout {5,gh} pr merge 5`. The other four
  stay blocked by independent rules: an operand on `pr create`, the unknown shorthand
  `-{`, and an unlisted sub-verb. The suite settles the question either way.
- **Side effect: a false block, now explained to the model.** bashwalker cannot prove
  gh's unquoted `{owner}`/`{repo}` placeholders literal, so `gh api repos/{owner}/{repo}/…`
  is blocked. v6 blocked it too; the base allowed it.
  - `_EXPANSION_MSG` now names "an unquoted {…}" and says to quote a `{owner}` placeholder
    (`builder_guard.py:109-115`). The docstring says the same (`:27-28`).
  - The quoted workaround `gh api 'repos/{owner}/{repo}/pulls'` is a must-allow cell
    (`test_guard_shim.py:170`).
  - Rejected: reading `{word}` without a comma or `..` as literal. That is bash's
    brace-expansion grammar written by hand (commas, `..`, quoting, `${`, nesting), and the
    brief forbids it. Its cost would be about 20 lines plus their tests, against quoting
    one argument.

### Finding 3 — the block test could not fail without the parser

- **Fix.** `require_bashwalker(self)` now opens
  `test_blocks_every_gh_command_off_the_allow_list` (`test_guard_shim.py:215-218`). A
  comment says why: every line in it names gh, and #957's no-parser rule blocks those
  whatever the allow-list says.
- **The same vacuity, also fixed.** `test_shim_blocks_a_call_off_the_allow_list` had it
  too, because `gh auth status -t` names gh. I added `require_bashwalker(self)` there as
  well (`:349-350`).
- **Evidence.** Under `/usr/bin/python3`, which has no bashwalker, both tests now **skip**
  with the stated reason (`Ran 14 … OK (skipped=9)`). Before, they passed.
- **Rejected:** asserting that stderr lacks the no-parser text. Once the test needs the
  parser, that assertion is redundant, and it would pin #957's wording in a #898 test.

## 1. What the whole patch changes (v6's design, cited on this tree)

### The hook — `template/.claude/hooks/builder_guard.py`

- **Rule set replaced.** The base's regex rule set is removed:
  - `BLOCKED` base :47-51, `_SEPARATORS` :52, `_WRAPPERS` :53 and `_GH_PR`/`_SUBSTITUTION`
    :57-58;
  - `_segments`, `_strip_wrappers` and `block_reason` at base :91-114.

  The allow-list the Success criterion spells out takes their place:
  - **`_gh`** (`:363-392`) dispatches on verb and sub-verb. Before the verb it accepts only
    `-R <v>`, `--repo <v>`, `--repo=<v>` and `--help` (`:369-375`). `_READS` (`:145-147`)
    lists the reads.
  - **`_pr_create`** (`:327-337`) passes only a draft: a `_DRAFT` spelling (`:135`), no
    operand, and only the flags in `_PR_CREATE` (`:168-171`, the brief's list exactly).
  - **`_api`** (`:340-349`): no method flag, or GET in any case; no field, raw-field, input
    or verbose flag.
  - **`_auth_status`** (`:352-360`): only `-h/--hostname` and `-a/--active` (with
    `true|false`).
  - **`_pflag`** (`:221-269`) reads flags the way gh's pflag does: `--` ends flags; `--x=v`;
    a long value-taking flag takes the next word; shorthand bundles; `-f=v`. So a word
    consumed as a value is never `--draft`.
- **Expansion rule.** `_expansions` (`:311-324`), `_quoted_value` (`:299-308`) and
  `_one_quoted_word` (`:272-296`, with §0's `_MANY_WORDS`). An expansion passes only as a
  `--title/-t/--body/-b` value, alone or `=`-attached, on `pr create`, `pr comment` or
  `issue comment`, written as one double-quoted word bash cannot split.
- **Look-through set.**
  - `_read` (`:498-514`) walks the line with bashwalker and judges every invocation it
    reports: compound lines, substitutions and function bodies.
  - `_judge` (`:474-495`) uses bashwalker's `command_head` (via `_head`, `:463-471`; it
    looks through `command`, `builtin` and the reserved `time`). It also handles a command
    word given as a path (basename).
  - The wrappers in `_WRAPPERS` (`:181-195`) are looked through with their own options
    (`_after_options`, `:402-436`).
  - The `-c` string of `_SHELLS` (`:196`) and the words of `eval` (`_code`, `:439-460`) are
    each walked again, bounded by `_MAX_DEPTH` (`:198`).
  - `trap`/`alias` code that names gh is blocked (`:493-494`). bashwalker separates leading
    assignments and redirections from the words.
- **Fail closed (#957's rules).** A refused line, a non-literal command word, and a wrapper
  option or word the guard cannot read are blocked when the line names gh (`_unreadable`,
  `:395-399`). So is an untrusted line (`:508-509`, `_UNTRUSTED_MSG` `:121-126`).
- **`--argv` mode.**
  - `_command` returns the words after `--argv` without reading stdin (`:624-626`).
  - `block_reason` judges a list as literal words with no shell reading (`:517-524`).
  - `_rerun` hands `{"argv": […]}` to a re-run (`:593-594`), which reads it at `:637-640`.
  - `main` prints `_ALLOW` (`:131`) only for an allow in `--argv` mode (`:667-669`). JSON
    and `--command` allows keep stdout empty.
- **Block texts.** `_BLOCK_MSG` (`:92-96`) and `_SUBST_MSG` (`:97-100`) are #957's,
  verbatim, so its pinned stderr holds. `_NOT_LISTED_MSG`, `_EXPANSION_MSG`,
  `_UNREADABLE_MSG` and `_UNTRUSTED_MSG` (`:101-126`) are new. Every block names "STOP
  discipline".
- **Python 3.8 syntax is kept.** `ast.parse(feature_version=(3,8))` passes, and
  `test_guard_parser` checks it. #957's machinery is unchanged in substance.
- **Hook route (brief NOTE).** I edited a scratch draft (`.pdca-scratch/builder_guard.py` in
  the worktree) and copied it over the worktree file with `cp`. `cmp` confirms the two are
  byte-identical, and the hunk in `patch.diff` comes from `git diff`. After every temporary
  swap (v6 hook, mutant) I restored the draft and re-ran `cmp`.
- **The hunk matches the draft byte for byte.** `git apply --check` of `patch.diff` is clean
  on a pristine `git archive b0251be` copy. Applying it there gives a hook that `cmp` finds
  identical to the draft, and a `test_guard_shim.py` identical to the shipped one.

### The shim — `template/src/pdca_harness/guard.py` (unchanged from v6)

- `_ALLOW` (`:40`) is the same line as the hook's `_ALLOW`.
- `_SHIM` (`:42-53`) runs
  `verdict=$("{python}" "{guard}" --argv gh "$@" </dev/null) || exit 2` (`:47`). gh runs
  (`exec`, `:52`) only when the verdict equals the allow line (`:48-51`). A hook that exits 0
  silently, or prints anything else, is a block.
- The degrade-to-unchanged-env path is kept (`:74-75`; base :58-59).
- The module docstring (`:1-26`) gives the allow-list, says git is not judged and protected
  branches are the host's, and lists the shim's misses.

## 2. Base finding (carried from v6, still true on `b0251be`)

1. **#957 did not read lines through `walk()`.** Its docstring says "#898 switches them to
   read the line through walk" (base `builder_guard.py:21-22`). So I implemented the
   fail-closed rules for refused, untrusted and non-literal-command-word lines as the brief
   words them: block when the line names gh, using #957's own `_GH_WORD`.
2. **#957 did not quote the shim's arguments.** The base shim is still `--command "gh $*"`
   (base `guard.py:35`). So the DoBuildWiring probe is a **genuine red cell** on this base
   (`comment-rc=2`), not only a regression guard as the brief expected.

## 3. Deviation: `test_guard_parser.py` has three rows edited (the brief says "unchanged")

`UNCHANGED` pins main's verdicts. The criterion has to change three of them, and #957's
comments had marked them for #898. I changed only these rows, their comments and docstring
lines 8-9; everything else is untouched, and all 35 tests pass.

| Row | Base | Now | Why |
|---|---|---|---|
| `gh pr comment 5 --body 'x; gh pr merge 5'` | 2, BLOCK | 0, "" | single-quoted text is literal |
| `FOO=1 gh pr merge 5` | 0, "" | 2, BLOCK | leading assignments are looked through |
| `gh pr create --draft --body 'see [x](`y`)'` | 2, SUBST | 2, UNTRUSTED | bashwalker distrusts it; same exit, true reason |

The rows are at `template/tests/test_guard_parser.py:94`, `:100` and `:96`. The
`UNTRUSTED` constant is at `:77-82`.

## 4. Decisions, and the alternatives I rejected

These are carried from v6. I re-checked every behaviour named here on the final hook.

- **Untrusted Markdown bodies are blocked.** This is a new false block, documented.
  - bashwalker 0.2.1 distrusts quoted text that holds `[…]` together with backticks or
    `$(…)`. The hook blocks such a gh line; both `'see [x](`y`)'` and
    `'- [x] `make test` passes'` exit 2.
  - `--body-file` passes, and the message says so.
  - Rejected: exempting that untrusted feature when the only invocation is gh. The flag
    carries weight: `printf -v 'a[$(gh pr merge 5)]' x` runs gh in bash, and is blocked
    only through it (exit 2, checked).
- **`_SUBST_MSG` is kept for `gh pr` plus a substitution.** Using one message everywhere
  would also change the `gh pr view $(echo 5)` row of `UNCHANGED`, for a text-only gain.
- **A non-literal word before a wrapper's command blocks** (`_after_options` `:436`).
  - `timeout "$OPT" 5 gh pr merge 5` exits 2.
  - The cost is a false block for `env FOO="$X" gh pr view 5` (2). The plain prefix
    `FOO="$X" gh pr view 5` passes (0).
- **Conservative false blocks, all inside the brief's enumeration.** Each was checked:
  - `pr create` with `-R` is blocked.
  - The draft spellings `-dt x` and `-d=true` are blocked.
  - `gh pr view "$N"` and `gh -R "$R" …` are blocked.
  - `-b"$X"` (attached without `=`) is blocked; `--body="$X"` and `-b "$X"` pass.
  - `gh --help pr create`, `gh pr --help`, `gh status` and `gh auth status -a=1` are
    blocked.
  - Unquoted gh `{owner}` placeholders are blocked (§0, finding 2).
- **New this iteration: the `@` test is a regex over the expansion text** (§0), not a
  tree-sitter node walk. The node walk misses `"${X:-$@}"`.
- **Kept per the closed look-through set:** `sudo gh pr merge 5` and `watch gh pr merge 5`
  exit 0. The brief says "a non-gh command passes unless it is a look-through wrapper…",
  so these are listed as stated limits in the hook docstring (`:46-53`) and arch §8.6. This
  is a P3 follow-up candidate.

## 5. Scope doc passages, line by line

The docs are unchanged from v6 in this iteration. Each passage is cited as its added lines
on the patched tree; the brief's numbers are for `2024ac5`, so I located each by content.

1. **Hook docstring** (brief :1-18) — rewritten, `builder_guard.py:2-82`:
   - the allow-list `:13-24`;
   - the expansion rule `:26-33` (edited again this iteration, §0);
   - git is not judged and protected branches are the host's `:31-33`;
   - the reading `:35-44`;
   - the stated limits `:46-53`;
   - the protocols `:55-64`.
2. **`guard.py` module docstring and shim comment** (brief :1-19, :33-34) — `guard.py:1-26`
   and `:44-46`.
3. **`template/AGENTS.md.jinja`** (brief :12-16) — `:15-20`: the short allow-list; git is
   not judged; protected branches are the host's. The evasion limits are deliberately left
   out, because every leaf reads this prompt and a list of missed spellings would teach a
   confused model the way around. They are in the hook docstring, arch §8.6, INTEGRATION
   and the glossary.
4. **`docs/04-do.md`** (brief :32-35) — `:34-40`.
5. **`template/CLAUDE.md.jinja`** (brief :41-44) — `:44-48`. It adds the `--body-file` hint;
   the limits are left out for the reason in item 3.
6. **`template/docs/INTEGRATION.md.jinja`** — all five passages:
   - the builder-family bullet `:70-73`;
   - "can't `gh pr ready`/`merge`" `:77-78`;
   - the vendor-profiles bullet: `--argv`, the allow answer and the shim's PATH-skip limits
     `:87-90`;
   - the status table: "[built — `gh` allow-list enforced]" `:131`;
   - the governance row: a backstop, the limits, git not judged `:147`.
7. **`template/PCDA/quality-cycle/08-glossary.md`** (brief :313-315) — `:361-367`.
8. **`docs/09-configuration-reference.md`** (brief :186) — the `native_guard` row, `:198`.
   The old wording ("same rules") was still true; this makes it precise.
9. **`docs/design/architecture/08-crosscutting-concepts.md`** (brief :49) — §8.6,
   `:100-120`. It gives the full statement and every stated limit. The file is
   `status: living`.
10. **`template/.claude/agents/publisher.md.jinja`** (brief :17-19) — the comment only,
    `:18-20`.
11. **`template/README.md.jinja`** (brief :147) — `:160-162`.
12. **`template/docs/fork-discipline.md.jinja`** (brief :82) — `:81`, `:83-85`. "For `gh`
    this is …", because a push and a draft PR-open are not judged.
13. **`docs/05-check.md`** (brief :927-928):
    - The passage at :1540-1542 quotes Wyrd's INTEGRATION §10 verbatim. It is **left as
      quoted**, with a sentence added after it at `:1544-1546`.
    - :1201 (the shim stays first on PATH) is **left**: it is true and says nothing about
      what is blocked.
14. **`template/pdca.toml.jinja`** (brief :725, :732):
    - the publisher comment `:778-779`;
    - the families comment `:800-801`;
    - :566 ("adds the `gh` STOP-shim") is **left**: it is true and names no rule.
15. **`template/PCDA/quality-cycle/05-repository-integration.md`** (brief :233) — `:235`.
    The file is `status: active`.

ADR-0004 is not touched: it is out of scope and frozen.

## 6. Falsifiability: every table through three hooks

I ran every table cell through each hook: the **base** hook (`git show HEAD:…`), the **v6**
hook, and **this** patch's hook. A cell is red when the verdict differs from the test's.

| Table | Base (#957) red | v6 red | This patch red |
|---|---|---|---|
| `MUST_BLOCK`, `--command` (99) | 87 | 0 | 0 |
| `MUST_ALLOW`, `--command` (49) | 2 | 0 | 0 |
| `ARGV_BLOCK` (19) / `ARGV_ALLOW` (12) | 19 / 12 | 0 / 0 | 0 / 0 |
| `ONE_WORD`, `--command` and JSON (4 + 4) | 0 + 0 | **4 + 4** | 0 + 0 |
| `MANY_WORDS`, `--command` and JSON (6 + 6) | 6 + 6 | 0 + 0 | 0 + 0 |

- **Base, `MUST_BLOCK`.** All 7 new brace cells are red. The 12 that are not red are the
  ones the base regex already blocks: ready/merge/approve, `;` `|` `&&` compounds,
  substitutions holding `gh pr`, and the comment line.
- **Base, `MUST_ALLOW`.** The 2 red cells are the heredoc body (as the brief expected) and
  the quoted `;` comment body. The new quoted-placeholder cell is a regression guard.
- **`ONE_WORD`.** These cells pass on the base, which reads no expansions. They are red on
  **v6**, which is exactly carry-forward finding 1, in both text modes.
- **Shim cells (from v6).** On the base:
  - `gh auth status -t` runs the fake gh.
  - The comment body is blocked by the `$*` flattening.
  - The exit-0 stand-ins let gh run.
  - The stdin stand-in receives the caller's stdin.
  - DoBuildWiring gives `comment-rc=2`.

  The "exits 2" stand-in is a regression guard.

## 7. Refuting my own test (forced)

**(a) Genuine red? Yes.**

- The project's C4 gate (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE=$PDCA_DO_OUTPUT`) ran
  on the final patch. It reverts the production hunks and keeps the tests:
  - green leg: `test_guard_parser` 35 OK and `test_guard_shim` 14 OK, with no skips;
  - red leg: failures=26 and failures=139, on tests that ran (no load failure);
  - verdict: "C4 PASS — red without the fix, green with it".
- In the red-leg log, every iteration-7 cell fails on its own: each brace cell once, and
  each `MANY_WORDS` cell (the namerefs included) twice, once per text mode.
- Finding 1 is bound against **v6**, not only the base. With the v6 hook swapped in, the
  new test fails exactly the 8 `ONE_WORD` subtests (4 cells × 2 modes).
- Finding 2 is bound by the brace-as-literal mutant: 3 cells go red (§0).
- Finding 3 is bound by the run under a Python with no bashwalker: the tests skip instead
  of passing.

**(b) Production path? Yes.**

- Every hook cell runs the real `template/.claude/hooks/builder_guard.py` (`HOOK`) as a
  subprocess.
- Every shim cell runs the shim that `guard.shim_env` really writes.
- DoBuildWiring goes through `leaves.do_build`.
- The only stand-ins are the misbehaving "hook" files whose point is to test the shim's
  production code.
- No new production symbol is imported, and the allow answer's literal is never asserted.

**(c) Fixture includes the fault? Yes.**

- Each brace cell is a spelling that bash turns into a blocked call (checked in bash).
- Each `MANY_WORDS` cell is a value that bash splits (checked by word count). The nameref
  cells carry the `--draft=false` payload.
- `ONE_WORD` is the finding's own `"${MESSAGE:-contact@example.com}"`, plus three other
  readings of `@`.
- The fake gh records argv exactly, so "one argument" versus "split" is observable.
- Nothing is curated out. `require_bashwalker` skips only under an interpreter without the
  parser, never in the gates' `.venv`.

## 8. Gates and suites (the project's runners, or its documented invocation)

- **C4** (`run-verify.sh`): PASS, final patch (§7).
- **T2** (`run-docs-check.sh`): "docs lint clean, site render + link audit clean".
- **Every suite that imports or runs the hook or the shim** (rubric: "Tests CI does not
  run"): `test_builder_sandbox_claude`, `do_confine`, `driver_slice`,
  `gate_input_integrity`, `guard_parser`, `guard_shim`, `leaf_sandbox_install`,
  `leaf_workspace_admission` and `publish_slice`. That is 513 tests: 1 failure and 1 error,
  both **identical on an untouched base copy** (`git archive HEAD template`):
  - `test_publisher_gh_finds_no_login_in_the_os_keyring_either`: this sandbox refuses
    `socket(AF_UNIX)`, a `PermissionError`.
  - `test_real_installed_copy_nests`: this host's installed bwrap copy is not trusted.
- **T3** (`run-suite.sh`): "root suite FAILED, driver suite FAILED". Both are
  environmental:
  - **Driver suite:** 4178 tests, `failures=1, errors=1, skipped=19`. They are exactly the
    two base-identical failures above.
  - **Root suite:** 57 tests, `errors=3`. All three are `shutil.copytree(REPO, …)` hitting
    this sandbox's unreadable placeholders at the worktree root (`.mcp.json`, `.claude/*`):
    `test_render_then_slice`, `test_namespaced_cli_name_reaches_every_rendered_command` and
    `UpdateCompat.setUpClass`.
- **Render check** (`test_render_and_run`'s copier render, done on a copy of the
  git-tracked files so the sandbox placeholders are not copied):
  - no `.jinja` file is left, and `pdca.toml` is valid TOML;
  - the rendered hook is byte-identical to the template's;
  - every edited passage is present in the render;
  - the rendered instance's `test_guard_shim` + `test_guard_parser`: 49 tests, `OK
    (skipped=2)`. The skips are `test_guard_parser.py:849`, ADR checks that run only in the
    template checkout.

  **Check should re-run T3 outside this sandbox.**

## 9. Commit-ready

The target's hooks (`.pre-commit-config.yaml`) are secret guards only:
`forbid-machine-local-files` and `gitleaks`. There is no formatter or linter.

- No touched path matches the machine-local pattern.
- gitleaks 8.21.2 is local; the hook pins v8.30.1. In the hook's `stdin --redact
  --ignore-gitleaks-allow` form it reports "no leaks found" on every touched file and on
  `patch.diff`.
- `git diff --check` is clean, no touched line exceeds 99 columns, and every Python file
  compiles; the hook also parses as Python 3.8.

I did not stage, commit or push, and I opened no PR.

## 10. Other observations for the human

- **No NEEDS-HUMAN external dependency.** bashwalker 0.2.1 is in the instance `.venv`, and
  gh 2.108.0's flag lists match the brief's.
- **`test_leaf_workspace_admission` is slightly weaker for a shimmed leaf.** `gh auth token`
  is now blocked (rc 2), but the following `gh auth status` still reaches the real gh, so a
  reachable login still fails the test. Not edited (out of scope); P3 at most.
- **SUMMARY §10 line, for sign-off (from the brief):** `- Follow-up to file: guard rule for gh calls that set GH_DEBUG (prefix, export, env), split off from #898 at the 2026-11-14 plan revision; Milestone 0.59.1; depends on #898; first check whether gh's GH_DEBUG=api output shows the token. Draft body was in the Plan session's scratchpad.`
  `GH_DEBUG=api gh pr view 5` still exits 0, as the brief requires.
- **Possible P3 follow-ups.**
  - Extend the closed look-through set (`sudo`, `watch`, `strace`, `chrt`, `taskset`,
    `script -c`, `su -c`), or keep it as a stated limit.
  - Whether gh's unquoted `{owner}` placeholder should pass. That would need bashwalker to
    prove a comma-less brace literal; it is a parser question for #957 / bashwalker, not
    this slice.
