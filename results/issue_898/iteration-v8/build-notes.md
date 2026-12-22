# Build notes — issue #898 (stop-guard-gh-allow-list), iteration 8

Target: `eduralph/pdca-harness @ main`. The C4 base is #957's folded integration line. The
worktree HEAD is `b0251be` ("pdca-integrate: issue_957", over `46497ee`), which equals
`stack-base-tip` (`pdca-integration/main-rd2a3e02ddf84-b898`).

How citations read:

- "base :N" is a line on `b0251be`.
- An unqualified `path:N` is a line on the patched tree (`b0251be` plus this `patch.diff`).
- "v7 :N" is a line of iteration 7's patched tree (`iteration-v7/patch.diff`).

Probes ran under GNU bash 5.3.9 and bashwalker 0.2.1 (the instance `.venv`, Python 3.14).
`patch.diff` covers 17 files, +975/−126.

## 0. Starting point, and what this iteration changes

- **Starting point.** The carry-forward points to `iteration-v7/`, so I applied v7's
  `patch.diff` unchanged. `git apply` was clean on `b0251be`. I then fixed the two `[impl]`
  findings on top of it.
- **Deferred findings.** I did not act on the 12 `[human]` findings in
  `deferred-findings.json`. They are the human's, not build work. That includes
  `--recover`, the comment-command merges, `GH_BROWSER`, and the doc passages outside the
  Scope list (item 15).
- **Changed against v7:**
  - the hook: one regex, its comment and three docstring sentences;
  - `test_guard_shim.py`: 9 new cells, in tables that already exist;
  - `guard.py`: a docstring sentence and the shim's comment;
  - 12 doc files: each passage the brief's Scope lists now carries the `git` clause and
    the stated limits.
- **Byte-identical to v7:**
  - `docs/design/architecture/08-crosscutting-concepts.md` (§8.6 already held the full
    statement);
  - `template/tests/test_guard_parser.py` (v7's three-row edit is kept; see §5).

## 1. Finding 1 (C5): `"${MESSAGE:-team[@]}"` was blocked in both text modes

**Cause.** v7's `_MANY_WORDS = re.compile(rb"\$@|\$\{[@!]|\[@\]")` (v7 :143) is searched over
the whole text of each parameter expansion in a title or body value (v7 :289-293). Its third
branch matched a bare `[@]` anywhere. So the default's text `team[@]` was read as an array
subscript, and the value was refused as one that may split. The fix also re-checks the red
cells in v7: `gh pr comment 5 --body "${MESSAGE:-team[@]}"` exited 2 in both `--command` and
JSON mode.

**Ground truth, from bash rather than reasoning.** I counted words (`$#` of a function given
the value) with 0, 1 and 2 positional parameters, `A=(a1 "a 2")`, `E=()` and
`declare -A H=([k1]=v1 [k2]=v2)`:

- **One word in every scenario:**
  - `"${MESSAGE:-team[@]}"`, `"${X:-[@]}"`, `"${X:-team[@]x}"`;
  - `"${X:-$A[@]}"`, `"${X:-a${Y}[@]}"`;
  - `"${X:-"[@]"}"`, `"${X:-'[@]'}"`;
  - `"${#A[@]}"` and `"${#A[@]} items"` (a count), `"${#@}"`;
  - `"${Y/y/${A[@]}}"`, `"${Y/y/$@}"` and `"${Y#$@}"` (a scalar's pattern or
    replacement).
- **Zero or several words:**
  - `"${A[@]}"`, `"${H[@]}"`, `"x${H[@]}y"`;
  - `"${E[@]:0:1}"` gives **0** words (E is empty);
  - `"${X:-${A[@]}}"`, and `"${T:+${A[@]}}"` with T set;
  - `"${X:-'$@'}"`: single quotes inside a double-quoted default are text in bash.
- **Other spellings of the subscript:**
  - On an indexed array, `${A["@"]}`, `${A['@']}`, `${A[\@]}` and `${A[ @]}` are each an
    "arithmetic syntax error". The command does not run: a `printf` holding one printed
    nothing, rc 1.
  - On an associative array they are one element.
  - `${0[@]}` and `${1[@]}` are "bad substitution".

So bash expands `[@]` to every element only as the subscript written right after `${name`.

**Fix.**

- **The regex.** `_MANY_WORDS = re.compile(rb"\$@|\$\{[@!]|\$\{[A-Za-z_][A-Za-z0-9_]*\[@\]")`
  (`template/.claude/hooks/builder_guard.py:151`), with its comment rewritten at `:142-150`.
  - The array branch now names exactly that subscript spelling.
  - The `$@`, `${@…}` and `${!…}` branches are unchanged.
  - `${#name[@]}`, a count, no longer matches.
- **The search site is unchanged:** `_one_quoted_word` (`:280-304`, the search at `:300`).
- **The docstring.** It now gives `"${T:-team[@]}"` as passing (`:31`).

**What stays blocked, checked through the real hook in both text modes.** The fix
narrows one branch only. Each of these still exits 2: `"${X:-${A[@]}}"`, `"${A[@]:0:1}"`,
`"${T:+${A[@]}}"`, `"${A[@]}"`, `"${!A[@]}"` and `"x${H[@]}y"`.

**Line continuations need no regex work.** Bash makes 2 words of each of these:

- `"$\⏎@"`
- `"${\⏎@}"`
- `"${A\⏎[@]}"`
- `"${X:-$\⏎@}"`
- `"${A[\⏎@]}"`

bashwalker 0.2.1 reports each as untrusted (`backslash-newline`). So `_read` blocks the line
(`:516`) before the expansion rule runs, and `_one_quoted_word` (`:288`) refuses it too.

**Not a lexer.** As in v7, the regex reads only the text of an `expansion` or
`simple_expansion` node, which bashwalker's grammar has already delimited. No line is read
any other way.

**Alternatives I rejected (cost shown):**

- **Judge by tree-sitter node type.**
  - `${A[@]}` is `subscript(variable_name 'A', word '@')`, but the default `team[@]` is
    `concatenation(variable_name 'team', word '[@]')`. v7 also showed that `${X:-$@}` comes
    out as a plain `word '$@'`.
  - A node walk is therefore unsound for defaults: it passes `"${X:-$@}"`, which splits.
  - The narrowed regex is exact for bash's one subscript spelling and is a one-line diff.
- **Also exempt the remaining one-word forms the regex still blocks:**
  - an escaped `\$@` or `\${A[@]}` in a default;
  - `$@` inside a `$(…)` nested in a default;
  - `$@` in a scalar's pattern or replacement.

  Each is one word in bash and still exits 2, so it fails closed. Exempting them needs
  backslash parity plus the nesting and operator context of the `${…}` text. That is the
  hand-written shell reading the brief forbids ("Do NOT write a shell lexer"). The cost is
  a regex with a parity lookbehind, plus a walk of the expansion's child spans, about
  15–25 lines and their cells. The benefit is forms no title or body plausibly holds.

**Found and documented, but not this slice's to change.** bashwalker 0.2.1 distrusts any
`${x:-…}` default that holds a space ("word the parser read across whitespace").

- `gh pr comment 5 --body "${MESSAGE:-see the docs}"` therefore exits 2 under #957's
  untrusted rule (`:516-517`). So do `"${TITLE:-[@] release}"` and `"${MESSAGE:-a [x]}"`.
- `"${MESSAGE:-[x]}"`, `"${MESSAGE} [x]"` and `"$MESSAGE [x]"` are trusted and pass.
- The brief keeps #957's rules as they are: "its fail-closed rules for refused / untrusted
  … lines … stay as they are", and "whatever #957's reading cannot prove is handled by
  #957's rule".
- The hook docstring now says so (`:43-45`). The block message names the parser's reason
  and `--body-file`.
- `_UNTRUSTED_MSG` is not reworded, because `test_guard_parser.py:78-82` pins it verbatim.
- I added no cell pinning the space case. It would pin a parser limitation as wanted
  behaviour, and a bashwalker bump that lifts it would break the cell.

**The adversary's "note only" (`${X@P}`, `declare -i`), settled in the suite.** bashwalker
0.2.1 distrusts both forms:

- `${…@P}`: "prompt expansion, which runs the value's substitutions";
- `declare -i n; n='a[$(…)]'`: "arithmetic on a value the walker cannot prove is a number".

The hook therefore blocks them. They are pinned as three `MUST_BLOCK` cells
(`template/tests/test_guard_shim.py:146-150`). `gh pr comment 5 --body "${X@P}"` alone exits
0 on the base, so that cell is a genuine red. The two lines that hold `$(gh pr …)` are
already blocked on the base, so they are regression guards.

**New cells, each checked in bash first:**

- `ONE_WORD` (`test_guard_shim.py:202-204`), comment `:194-196`:
  - `gh pr comment 5 --body "${MESSAGE:-team[@]}"` (the finding's own);
  - `gh issue comment 5 -b "${X:-$A[@]}"`;
  - `gh pr create --draft --title "${#A[@]} items"`.
- `MANY_WORDS` (`:214-216`), comment `:206-208`:
  - `"${A[@]:0:1}"` (no word once A is empty);
  - `"${T:+${A[@]}}"`;
  - `"x${H[@]}y"`.
- `test_a_quoted_text_value_passes_only_as_one_word` (`:256`) runs every cell in both
  `--command` and JSON mode.

## 2. Finding 2: Scope doc passages without the `git` clause and stated limits

The brief's Scope says each passage "names the allow-list in short form, says `git` is not
judged and that protected branches are the host's job, and lists the stated limits
(Cases)". v7 left limits out of eight passages, and the `git` clause out of four of them.
Its reason was that the prompts every leaf reads should not list missed spellings, and the
sign-off sent that back. This iteration adds both to every passage, the eight flagged ones
and every other Scope passage that lacked them:

- `CLAUDE.md.jinja`;
- the INTEGRATION builder, interactive and vendor-profiles bullets and its status cell;
- the glossary;
- `docs/04-do.md`;
- the `guard.py` docstring and shim comment.

The prompt passages (AGENTS.md, CLAUDE.md) frame the limits as "the rule binds you where it
does not reach". That keeps them a statement of fact rather than a list of ways around the
guard.

**The short form used throughout** names each stated limit in the brief's Cases:

- the hook misses a `gh` that another program or a script starts (`xargs`, `find -exec`,
  `python -c`, …; the fuller passages add "a function or alias of an earlier call");
- the shim misses a `gh` run past its `PATH` entry (an absolute path, `command -p gh`,
  `env -i gh`, `PATH=… gh`);
- a comment reaches a host that merges on a comment command;
- `gh api` GET reads whatever the token can;
- a line that sets `GH_DEBUG` is not judged.

The full list stays in the hook docstring (`builder_guard.py:47-57`) and arch §8.6. That
docstring now also names the shim's PATH skips (`:52-55`).

Each passage, on the patched tree. Every one is now edited, so none is left with the
wording "unchanged, true as is".

| # | Passage (brief line on `2024ac5`) | Patched tree | Allow-list · `git` / host · limits |
|---|---|---|---|
| 1 | hook docstring (`:1-18`) | `builder_guard.py:13-33`, `:47-57` | full · `:32-33` · full list plus the shim's skips |
| 2 | `guard.py` docstring (`:1-19`) | `guard.py:3-23` | `:3-7` · `:19-20` · `:20-23` |
| 2b | shim comment (`:33-34`) | `guard.py:46-51` | `:47-48` · `:49` · `:49-51` |
| 3 | `AGENTS.md.jinja:12-16` | `:12-25` | `:15-19` · `:19-20` · `:20-25` (new) |
| 4 | `docs/04-do.md:32-35` | `:33-45` | `:34-37` · `:37-38` · `:38-45` (new; links arch §8.6) |
| 5 | `CLAUDE.md.jinja:41-44` | `:40-53` | `:44-46` · `:46-47` · `:47-51` (new) |
| 6a | INTEGRATION builder-family bullet | `INTEGRATION.md.jinja:69-78` | `:70-71` · `:73-74` (new) · `:74-78` (new) |
| 6b | INTEGRATION `:70` (interactive, "can't ready/merge") | `:79-87` | `:82-83` · `:83-84` (new) · `:84-87` (new) |
| 6c | INTEGRATION `:79` (vendor profiles) | `:92-102` | `:96-97` · `:98-99` (new) · `:99-102` |
| 6d | INTEGRATION `:120` (status cell) | `:143` | in the cell · in the cell (new) · in the cell (new) |
| 6e | INTEGRATION `:136` (governance row) | `:159` | in the row · in the row · in the row (now the full short list) |
| 7 | glossary `:313-315` | `08-glossary.md:360-369` | `:361-363` · `:364-365` · `:365-369` (comment, api, GH_DEBUG new) |
| 8 | `09-configuration-reference.md:186` (`native_guard`) | `:198` | in the row · in the row (new) · in the row (new; links arch §8.6) |
| 9 | arch §8.6 (`:49`) | `08-crosscutting-concepts.md:99-120` | unchanged from v7, already full |
| 10 | publisher wrapper comment (`:17-19`) | `publisher.md.jinja:17-24` | `:18-19` · `:19-20` (new) · `:20-23` (new) |
| 11 | `README.md.jinja:147` | `:158-169` | `:160-161` · `:161-162` · `:164-169` (new) |
| 12 | `fork-discipline.md.jinja:82` | `:81-89` | `:83-84` · `:84-85` · `:85-89` (new) |
| 13 | `docs/05-check.md:927-928` | `:1544-1551` | `:1544-1545` · `:1545-1546` · `:1546-1551` (new; links arch §8.6) |
| 14a | `pdca.toml.jinja:725` (publisher) | `:776-783` | `:779-780` · `:780-781` (new) · `:781-783` (new) |
| 14b | `pdca.toml.jinja:732` (families) | `:803-809` | `:804-805` · `:806` · `:806-809` (new) |
| 15 | `05-repository-integration.md:233` | `:235` | in the row · in the row (new) · in the row (new) |

Notes on the table:

- **README** (`:159-160`) now says the builder "may not" mark ready or merge, not "can
  never". "Never" would contradict the stated limits.
- **The status cell (6d)** lists the limits in the shortest form the cell allows.
- **The quoted Wyrd passage** in `docs/05-check.md:1540-1543` is left verbatim, as v7 did.
  The new text follows the quotation.
- **The three new links** go to `design/architecture/08-crosscutting-concepts.md#86-stop-discipline`.
  That is `render_site.github_slug('8.6 STOP discipline')`, and the T2 link audit passed.

## 3. The whole patch (v7's design, re-cited on this tree)

- **The hook (`template/.claude/hooks/builder_guard.py`).** The base's regex rules are
  replaced: `BLOCKED` (base :47-51), `_SEPARATORS`, `_WRAPPERS`, `_segments`,
  `_strip_wrappers` and `block_reason` (base :91-114). In their place:
  - `_gh` (`:371-400`) dispatches on verb and sub-verb. Before the verb it accepts only
    `-R`, `--repo`, `--repo=` and `--help`. `_READS` is at `:153-155`.
  - `_pr_create` (`:335-345`) requires a `_DRAFT` spelling (`:139`) and only the flags in
    `_PR_CREATE` (`:176-179`).
  - `_api` (`:348-357`) allows GET only, with no field, input or verbose flag.
  - `_auth_status` (`:360-368`) allows `-h` and `-a` only.
  - `_pflag` (`:229-277`) reads flags as gh's pflag does.
- **The expansion rule:** `_expansions` (`:319-332`), `_quoted_value` (`:307-316`),
  `_one_quoted_word` (`:280-304`) and `_MANY_WORDS` (`:151`).
- **The look-through set:**
  - `_read` (`:506-522`) walks the line with bashwalker;
  - `_judge` (`:482-503`) uses `command_head` through `_head` (`:471-479`);
  - `_WRAPPERS` (`:189-203`) with `_after_options` (`:410-444`);
  - the `-c` strings of `_SHELLS` and `eval` go through `_code` (`:447-468`), bounded by
    `_MAX_DEPTH` (`:206`);
  - `trap` and `alias` are handled at `:501`.
- **Fail closed:**
  - `_unreadable` (`:403-407`);
  - an untrusted line that names gh (`:516-517`);
  - #957's no-parser path, unchanged.
- **`--argv` mode:**
  - `_command` returns the words without reading stdin (`:634`);
  - `block_reason` judges a list as literal words (`:525-532`);
  - `_rerun` hands `{"argv": …}` on, and `_command` reads it at `:645`;
  - `main` prints `_ALLOW` (`:135`) on an allow, in `--argv` mode only (`:675-677`).
- **The shim (`template/src/pdca_harness/guard.py`):**
  - `_ALLOW` (`:42`);
  - `_SHIM` (`:44-58`) runs `verdict=$("{python}" "{guard}" --argv gh "$@" </dev/null) || exit 2`
    (`:52`) and `exec`s gh (`:57`) only when the verdict is the allow line;
  - the degrade-to-unchanged-env path is kept (`:79-80`).
- **Hook route (the brief's NOTE).**
  - This time the Edit tool wrote `template/.claude/hooks/builder_guard.py` in place; no
    "sensitive file" refusal came. No scratch-path route was needed.
  - The hunk in `patch.diff` comes from `git diff HEAD`.
  - Applied to a pristine `git archive b0251be` copy, `patch.diff` is `git apply --check`
    clean. It reproduces all 17 files byte for byte (`cmp`, 0 mismatches), the hook
    included, and the shipped `template/tests/test_guard_shim.py` too.

## 4. Base findings (carried from v7, still true on `b0251be`)

1. #957 did not read lines through `walk()` (base `builder_guard.py:21-22`). So the
   fail-closed rules for refused, untrusted and non-literal-command-word lines are
   implemented as the brief words them: block when the line names gh.
2. #957 did not quote the shim's arguments. The base shim is still `--command "gh $*"`
   (base `guard.py:35`). So the `DoBuildWiring` probe is a genuine red on this base:
   `comment-rc=2` (C4 red log: `'ready-rc=2\ndraft-rc=0\ncomment-rc=2\n'`). The brief
   expected it to be only a regression guard.

## 5. Deviation kept from v7: `test_guard_parser.py`, three rows

The brief says this file stays "unchanged". v7 changed three `UNCHANGED` rows and added the
`UNTRUSTED` constant (`:77-82`), and this patch keeps that edit unchanged:

- `:94`: the quoted comment body, 2 → 0;
- `:100`: `FOO=1 gh pr merge 5`, 0 → 2;
- `:96`: same exit, message `SUBST` → `UNTRUSTED`.

The brief's own must-allow and must-block cells require these verdicts. This is deferred
finding 5/8/11/17/21/23, held for the human, so it is not re-decided here.

## 6. Falsifiability: every table through three hooks

I counted red cells: a verdict that differs from what the test expects. The hooks were the
base (`git show HEAD:…`), v7 (`iteration-v7`) and this patch.

| Table | Base (#957) red | v7 red | This patch red |
|---|---|---|---|
| `MUST_BLOCK`, `--command` (102) | 88 | 0 | 0 |
| `MUST_ALLOW`, `--command` (49) | 2 | 0 | 0 |
| `ARGV_BLOCK` (19) / `ARGV_ALLOW` (12) | 19 / 12 | 0 / 0 | 0 / 0 |
| `ONE_WORD`, `--command` and JSON (7 + 7) | 0 + 0 | **3 + 3** | 0 + 0 |
| `MANY_WORDS`, `--command` and JSON (9 + 9) | 9 + 9 | 0 + 0 | 0 + 0 |

These cells are not red on the base, as the brief asks me to report:

- **`MUST_BLOCK`, 14 cells.** The base regex already blocks them:
  - ready, merge and approve;
  - `true; …`, `ls | …` and `git status && bash -c '…gh pr ready…'`;
  - every line holding `$(…gh pr…)` or backticks, the two new code-from-a-value lines
    with `$(` included;
  - the `# a comment⏎gh pr merge 5` line.
- **`MUST_ALLOW`, 47 cells.** The base allows them already. The 2 red cells are the
  heredoc body and the quoted `;` body, as the brief expected.
- **`ONE_WORD`.** The base reads no expansions, so these are regression guards there. They
  are red on v7, which is carry-forward finding 1, in both modes.

On the base, every shim cell is red except the "exits 2" stand-in, which is a regression
guard:

- `test_shim_blocks_a_call_off_the_allow_list`: `gh auth status -t` runs the fake gh;
- `…judges_the_arguments…`: the body is split by `$*`;
- the "exits 0, prints nothing" and "…prints another line" stand-ins: gh runs;
- `test_the_hook_gets_a_closed_stdin`: the stand-in reads the caller's stdin;
- `DoBuildWiring`: `comment-rc=2`.

## 7. Refuting my own test (forced)

**(a) Genuine red? Yes.**

- **The project's C4 gate.** I ran `engine/scripts/run-verify.sh` with
  `PDCA_BUNDLE=$PDCA_DO_OUTPUT` and `PDCA_WORKTREE` on the final patch. It reverts the
  production hunks and keeps the tests:
  - green leg: `test_guard_parser` 35 OK, `test_guard_shim` 14 OK, no skips, so the
    `require_bashwalker` cells ran;
  - red leg: `failures=26` and `failures=146` (v7 had 139). The 7 new red cells are the 3
    new `MANY_WORDS` cells in both modes, plus `"${X@P}"`. Tests ran, with no load
    failure;
  - verdict: "C4 PASS — red without the fix, green with it".
  - After the run, the worktree diff equals `patch.diff` (`cmp`).
- **Finding 1 is bound against v7, not only the base.** With the v7 hook swapped in, the
  shim tests fail on exactly 6 subtests: the 3 new `ONE_WORD` cells × 2 modes
  (`team[@]`, `$A[@]`, `${#A[@]} items`).
- **The narrowing is bound from the other side.** I built a mutant that drops the
  `${name[@]` branch entirely. It fails 9 subtests: the 4 `${…[@]}` `MANY_WORDS` cells × 2
  modes, plus the brief's `gh pr create --draft --title "${A[@]}"`. So a fix that
  over-narrowed would go red.

**(b) Production path? Yes.**

- Every hook cell runs the real `template/.claude/hooks/builder_guard.py` (`HOOK`) as a
  subprocess, in `--command`, JSON and `--argv` mode.
- The shim cells run the shim `guard.shim_env` really writes. `DoBuildWiring` goes through
  `leaves.do_build`.
- No new Python symbol is imported, and the allow answer's literal is never asserted. The
  only stand-ins are the misbehaving hook files, whose point is to test the shim's
  production code.

**(c) Fixture includes the fault? Yes.**

- The `ONE_WORD` cells are the finding's own value plus two more non-subscript `[@]` forms.
  Bash makes one word of each.
- Each `MANY_WORDS` cell is a value bash makes 0 or 2 words of. Each was checked in bash.
- The parser is the real bashwalker 0.2.1 from the instance `.venv`, not a stub. Nothing is
  curated out.

## 8. Gates and suites (the project's runners)

- **C4** (`run-verify.sh`): PASS on the final patch (§7).
- **T2** (`run-docs-check.sh`): "docs lint clean, site render + link audit clean", 80
  pages. The three new arch §8.6 anchors resolve.
- **T3** (`run-suite.sh`): it says "root suite FAILED, driver suite FAILED". Both are
  environmental, and identical to v7:
  - **Driver suite:** 4178 tests, `failures=1, errors=1, skipped=19`. It includes all 9
    suites that import or run the hook or the shim. The two are
    `test_publisher_gh_finds_no_login_in_the_os_keyring_either` (`PermissionError`: this
    sandbox refuses the socket) and `test_real_installed_copy_nests` (this host's bwrap copy
    is not trusted). I re-ran both on an untouched `git archive b0251be` copy, and they fail
    the same way.
  - **Root suite:** 57 tests, `errors=3`. All three are `shutil.copytree(REPO, …)` hitting
    the sandbox's unreadable `.mcp.json` placeholder at the worktree root.
  - **Check should re-run T3 outside this sandbox.**
- **Render check.** I mirrored `tests/test_render_and_run.py` on a copy of the git-tracked
  files (`copier.run_copy`, defaults):
  - no `.jinja` is left, and `pdca.toml` is valid TOML;
  - the publisher frontmatter (with its new comment lines) parses as YAML;
  - the hook and `guard.py` render byte-identical;
  - every edited passage is present in the render;
  - the rendered instance's `test_guard_shim` and `test_guard_parser` give 49 tests,
    `OK (skipped=2)`. The skips are ADR checks that run only in the template checkout.

## 9. Commit-ready

The target's commit hooks (`.pre-commit-config.yaml`) are secret guards only:
`forbid-machine-local-files` and `gitleaks`. There is no formatter or linter.

- No touched path matches the machine-local pattern.
- gitleaks reports "no leaks found" on every touched file and on `patch.diff`, run in the
  hook's `stdin --redact --ignore-gitleaks-allow` form. The local gitleaks is 8.21.2; the
  hook pins v8.30.1.
- `git diff --check` is clean, and every touched Python line is ≤ 99 columns (the hook's
  longest is 97).
- The hook parses as Python 3.8 (`ast.parse(feature_version=(3, 8))`, which
  `test_guard_parser.py:568` also checks).
- No `{{`, `{%` or `{#` was added to a `.jinja` file. The `_SHIM` comment holds no brace,
  since `_SHIM` goes through `str.format`.

I did not stage, commit or push, and I opened no PR. Scratch files are in two places:

- the worktree's untracked `.pdca-scratch/` (probe scripts, the base, v7 and mutant hook
  copies), which `git diff` leaves out of the patch;
- the sandbox's `$TMPDIR/b898/` (the C4 and T3 logs, the render copy, the pristine and v7
  trees). The Write tool could not write there; the sandbox's shell could.

I deleted nothing; the harness reclaims both.

## 10. Other observations for the human

- **No NEEDS-HUMAN external dependency.** bashwalker 0.2.1 is in the instance `.venv`, and
  the doctor row holds.
- **SUMMARY §10 line, from the brief, for sign-off:** `- Follow-up to file: guard rule for gh calls that set GH_DEBUG (prefix, export, env), split off from #898 at the 2026-11-14 plan revision; Milestone 0.59.1; depends on #898; first check whether gh's GH_DEBUG=api output shows the token. Draft body was in the Plan session's scratchpad.`
  `GH_DEBUG=api gh pr view 5` still exits 0, as the brief requires.
- **A false block that only bashwalker can lift.** bashwalker 0.2.1 distrusts a `${x:-…}`
  default holding a space (§1). A model that writes `--body "${MSG:-see the docs}"` is told
  why and pointed at `--body-file`. This is a parser question for #957 or bashwalker, not
  this slice.
- **Possible P3 follow-ups.**
  - The one-word forms the regex still blocks (§1, the second rejected alternative).
  - Extending the closed look-through set (`sudo`, `watch`, …), or keeping them as stated
    limits.
