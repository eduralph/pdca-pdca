# Build notes — issue 898 / stop-guard-gh-allow-list (Do, after the 2026-11-12 re-plan)

Target: `eduralph/pdca-harness` @ `main`. The worktree base is `a36826c` (the integration
line); every file this patch touches is byte-identical between `a36826c` and
`origin/main` `43b112c` (`git diff --stat 43b112c HEAD -- <files>` is empty), so the line
numbers below hold on both. `patch.diff` applies cleanly to a fresh index of `origin/main`
(`git read-tree origin/main && git apply --cached --check`). Line numbers are post-patch
unless marked "base".

No carry-forward block in the brief, so this is a first Do on the narrowed (`gh`-only)
scope. I did not read iteration-v1..v3.

## What changed

### 1. `template/.claude/hooks/builder_guard.py` — the rules (base `:26-82` replaced, `main` base `:85-98` extended)

- `:1-47` docstring: the allow-list in short form, `git` not judged, protected branches are
  the host's job (branch protection, a token that cannot write them), the text-mode
  look-through set, the stated limits, and the three protocols.
- `:57` `ALLOW` — the answer `--argv` prints on an allow.
- `:62-73` `_GH` — the allow-list table (verb → allowed sub-verbs; `None` = any arguments).
- `:76-81` — the three text commands (`pr create`, `pr comment`, `issue comment`) and the
  value-taking flags of those commands (from `gh … --help`, gh 2.x).
- `:97` `_gh` — `gh --version`; global flags before the verb (`-R <v>`, `--repo <v>`,
  `--repo=<v>`, `--help` only); verb/sub-verb lookup; any expansion in the global flags,
  verb or sub-verb blocks; dispatch to the text-command rule or the `api` rule; any
  expansion in any other gh command blocks.
- `:128` `_text_args` — reads the flags of the three text commands the way gh's pflag does:
  a value flag takes the next word (`--title --draft` makes `--draft` the title), short
  clusters (`-dt x`, `-wd=false`), `--` ends flags, and the last `--draft`/`-d` wins
  (`--draft --draft=false` is not a draft). `pr create` needs a final draft value from
  `--draft`, `-d`, `--draft=true` (or `-d=true`). An expansion is allowed only as the
  value of `--title`/`-t`/`--body`/`-b` (next word, or `=`-attached) and only inside double
  quotes.
- `:172` `_api` — GET only: `--method`/`-X` in every spelling (`-X GET`, `-XGET`, `-X=GET`,
  `--method GET`, `--method=get`, inside clusters like `-iXPUT`), and none of
  `-f`/`-F`/`--field`/`--raw-field`/`--input` in any spelling (`-fk=v`, `--field=k=v`,
  `-if a=b`). Every word is inspected, values included, so a flag cannot hide behind a
  value; this only ever adds blocks.
- The shell reader (text modes only): `_Word` `:207`, `_lex` `:230`, `_heredoc_bodies`
  `:279`, `_word` `:303`, `_dquote` `:341`, `_expansion` `:364`, `_commands` `:398`.
  It handles `;` `&&` `||` `|` `|&` `&` newline `(` `)` as separators; single, double,
  `$'…'` and `$"…"` quotes; backslash escapes and line continuations; `#` comments only at
  a word start; redirections with their target word and fd numbers (`2>/dev/null`,
  `2>&1`, `&>f`, `<<<`); heredoc bodies as text (quoted delimiter: pure text; unquoted:
  only its `$(…)`/backticks are judged, because those run); nested `$(…)`, backticks and
  `${…}`. Every command substitution is lexed and judged as commands of its own.
- What each command runs: `_RESERVED`/`_ASSIGNMENT`/`_SHELLS`/`_WRAPPERS` `:418-438`,
  `_simple` `:445`, `_unwrap` `:475`, `_shell_string` `:501`, `_text` `:520`. Leading
  `VAR=value` words, reserved words (`then`, `do`, `!`, `{`, …) and `function NAME` are
  skipped; the command word's basename decides (`/usr/bin/gh` is gh); the ten wrappers
  with their own option grammars (an option the hook cannot read → block only if a later
  word's basename is `gh`); the `-c` string of `sh`/`bash`/`dash`/`zsh`/`ksh`, combined
  flags such as `-lc`, after `-o opt`/`--rcfile f`; the words of `eval`.
- `:535` `block_reason` (text modes) — an unbalanced line, or any exception inside the
  reader, falls back to: block iff some word's basename is `gh`.
- `:545` `argv_reason` (`--argv`) — the same `_simple` → `_gh` judgment, no tokenising.
- `:553` `main` — `--argv` prints `ALLOW` and exits 0, or exits 2; `--command` and the
  stdin JSON exit 0 with EMPTY stdout, or 2 with the reason on stderr. Unparseable stdin
  and an empty `command` still exit 0, as before (base `:91-97`).

Every block message starts `Blocked by the STOP discipline:` (`_deny`, `:93`), which keeps
the existing assertion at `test_guard_shim.py:93` (base) true.

### 2. `template/src/pdca_harness/guard.py` — the shim

- `:1-30` module docstring (allow-list in short form, `--argv`, fail-closed answer, what
  the shim sees that the text hook does not, `git` not judged, stated limits).
- `:43` `_ALLOW` — the same answer string as the hook's `ALLOW`.
- `:45-58` `_SHIM`: `verdict=$("{python}" "{guard}" --argv gh "$@" </dev/null) || exit 2`
  (`:52`), then `[ "$verdict" != "{allow}" ]` → exit 2 with a message, else
  `exec "{gh}" "$@"` (`:57`). So the hook gets the argv exactly as gh would, its stdin is
  `/dev/null`, and gh runs only on the exact allow answer.
- `:74` the `format` call passes `allow=_ALLOW`.
- Unchanged: the degrade path (`:67-70`, base `:46-49`), the tempdir, `shutil.which("gh")`.

### 3. Docs (each: the allow-list in short form, `git` not judged, protected branches are the host's job, the stated limits)

`template/AGENTS.md.jinja:12-25`, `docs/04-do.md:34-46`, `template/CLAUDE.md.jinja:44-50`,
`template/docs/INTEGRATION.md.jinja:136`, `template/PCDA/quality-cycle/08-glossary.md:313-321`,
`template/.claude/agents/publisher.md.jinja:17-22` (YAML comment only).

### 4. Test — `template/tests/test_guard_shim.py`

- Helpers: `_fake_gh` `:40` (the fake gh now appends `json.dumps(argv)` per call, so one
  argument and four are different records), `_gh_calls` `:53`, `_hook` `:60` (runs the
  REAL hook file `HOOK` `:20`; stdin is `/dev/null` unless JSON is given, so an old hook
  falling back to JSON cannot wait on the runner's stdin), `_bash_call` `:68`.
- Tables `:75-229`: every must-block and must-allow cell of the brief, and the ⁺ subsets.
- `CommandMode` (appended): `test_allow_list_blocks_everything_else` `:254` and
  `test_allow_list_allows_reads_comments_and_drafts` `:262` run every cell in BOTH text
  modes (`--command` and the Claude Code JSON); `test_argv_mode_judges_split_arguments`
  `:270` runs the ⁺ cells through `--argv` (split with `shlex.split`, as a shell would);
  `test_only_argv_mode_prints_an_answer` `:283` holds the brief's JSON-mode cells (empty
  stdout for JSON and `--command` allows, non-empty for `--argv gh pr view 5`, unparseable
  stdin and empty command → 0).
- `ShimEnv` (appended): `test_shim_hands_gh_each_argument_whole` `:361`,
  `test_hook_exit_0_without_an_answer_fails_closed` `:368`, `test_hook_exit_2_stops_gh`
  `:375`, `test_hook_gets_a_closed_stdin` `:381` (a stand-in hook records what it reads
  from stdin while the leaf's stdin carries data; it must read nothing).
- `DoBuildWiring`: the probe line `gh pr comment 5 --body 'x; gh pr merge 5'` (`:421-422`),
  `comment-rc=0` (`:436`), and the call recorded as one argument (`:440`).
- The only edits to existing assertions are the three the brief permits: base `:98` →
  `:334-335`, base `:160` → `:438`, base `:161` → `:439` (same meaning, on recorded argv).
  The two fake gh scripts (base `:76`, `:134`) became `_fake_gh(...)` (`:313`, `:410`).
- Asserts only on exit codes, stderr text, stdout empty/non-empty, recorded argv and the
  env. It names no new Python symbol and never the allow answer's literal.

## Why this shape

- **Allow-list, fail closed.** Unknown verbs, sub-verbs, global flags and aliases block.
  `gh pr`/`gh issue` with no sub-verb block (not on the list); `gh -R o/r` with no verb is
  allowed as bare `gh`.
- **One rule source.** JSON and `--command` share `block_reason` → `_text`; `--argv` goes
  straight to `_simple` → `_gh`, the same judgment without tokenising.
- **A positive answer, not exit 0.** An instance that upgrades the package but keeps an
  old hook file gets the new shim and the old hook. The old hook sees `--argv` as an
  unknown flag, reads JSON from stdin, fails to parse and returns 0. Today's shim would
  run gh on that. The new shim needs the printed answer, so it fails closed (exit 2 with
  "no allow answer from <hook>; gh not run").
- **`</dev/null` rather than `<&-`.** Both make a stdin read end at once. `<&-` leaves fd 0
  closed, so the hook's first `open()` would get fd 0 and `sys.stdin` is `None`; `/dev/null`
  avoids both and is the usual idiom. The test proves the property (the hook reads nothing
  even when the leaf's stdin has data), which holds for either.
- **Expansions only double-quoted.** An unquoted `--body $B` word-splits, so `$B` could add
  words such as `--draft=false`. Only a double-quoted value counts as "the value of
  `--title`/`--body`". Cost: `gh pr comment 5 --body $MSG` is blocked with a message that
  says to quote it. The brief's must-allow cells are all quoted.
- **Reserved words and `function NAME` skipped at command start.** Not in the brief's list
  by name, but "every command of a compound line" needs it: without it
  `for n in 5 6; do gh pr merge $n; done` reads as the command `do`, a plausible
  confused-model loop. Cost: one set and four lines in `_simple` (`:445-454`).
- **Exceptions inside the reader fall back like an unbalanced line.** A crash would exit
  1, which Claude Code treats as a non-blocking error, so the call would run. The fallback
  blocks only lines naming gh, so `git` is never blocked by it.
- **A dynamic directory with a literal `gh` basename** (`"$HOME/bin/gh" pr merge 5`) is
  judged as gh (path rule). `"$G" …` and `$(which gh) …` stay unseen (stated limit).

## Rejected alternatives, with costs

1. **`shlex` with `punctuation_chars` as the tokeniser** (the brief: "use the stdlib where
   it fits"). Checked with `shlex.shlex(s, posix=True, punctuation_chars=True)`,
   `whitespace_split=True`:
   - `echo a#b; gh pr merge 5` → `['echo', 'a']` (mid-word `#` read as a comment; the
     merge is never seen — a false allow).
   - `echo hi\ngh pr merge 5` → one command `echo hi gh pr merge 5` (newline is
     whitespace — a false allow).
   - `--body 'x $(gh pr merge 5)'` and `--body "x $(gh pr merge 5)"` give the same token;
     the first is text, the second runs gh. Quote type is lost, so the variable rule
     and the substitution rule cannot be applied.
   - `gh pr view 2>/dev/null` → `['gh','pr','view','2','>','/dev/null']` (fd number split
     off).
   - `cat <<'EOF'\ngh pr merge is now blocked\nEOF` → body lines become words (a false
     block on a commit message heredoc).
   Fixing these on top of `shlex` needs hand code for quote tracking, substitutions,
   heredocs and comments, which is most of `_lex`/`_word`/`_dquote`/`_expansion` anyway
   (about 170 of the reader's lines), plus fighting `shlex`'s lookahead to skip heredoc
   lines. So I wrote the reader by hand and used `shlex` nowhere.
2. **A plain "is `--draft` among the words" check for `pr create`** instead of the pflag
   walk in `_text_args` (`:128-169`, 42 lines). Sketch, about 10 lines:
   ```python
   texts = [w.text for w in words]
   on = any(t in ("--draft", "-d", "--draft=true") for t in texts)
   off = any(t.startswith("--draft=") and t != "--draft=true" for t in texts)
   if draft_needed and (not on or off): return _deny(...)
   for k, w in enumerate(words):      # variable rule: previous word is a text flag
       if w.dynamic and not (... or words[k-1].text in ("--title", "-t", "--body", "-b")):
           return _deny(_EXPANSION)
   ```
   Saves about 30 lines. Rejected: `gh pr create --title --draft --fill` (gh reads
   `--draft` as the title, so no draft flag) and `gh pr create -wd=false` would both pass
   and open a non-draft PR, and the "previous word" test misreads `--base --title "$T"`.
3. **A blocklist widened to the issue's spellings** (keep the three regexes and add
   `secret`, `api -X PUT`, …). Rejected by the brief's success criterion (allow-list, fail
   closed); it also leaves every unlisted verb open.

## Known gaps beyond the closed set (not fixed: "do not add anything beyond the listed set")

All are spellings an adversary would use, not a confused model; on a non-claude leaf the
shim sees the real argv and catches each of them.
- Bash brace expansion and globs are not treated as expansions: `{gh,pr} merge 5` runs
  `gh pr merge 5` but reads as the command `{gh,pr}`. A brace word in an argument position
  cannot change a verb (sub-verbs must be literal allow-list words).
- `coproc gh …`, `sudo gh …`, `su -c '…'`, `watch gh …`: not in the wrapper set.
- A `case` pattern's `)` inside `$(…)` ends the substitution early, and bash's
  `EOF)` heredoc terminator inside `$(…)` on the same line is not recognised. Both make
  the line unreadable, so the hook blocks it only if it names gh (false block, safe side).
- `$'…'` escapes are kept as written (`$'\x67h'` is not decoded to `gh`).

## Evidence

- **C4 gate** (`engine/scripts/run-verify.sh`, the project's runner, run with
  `PDCA_BUNDLE`/`PDCA_WORKTREE` set, on the final patch): green leg `Ran 14 tests … OK`;
  red leg `Ran 14 tests … FAILED (failures=152)`; `PDCA-EVIDENCE: C4 PASS — red without
  the fix, green with it`. Red tests: `test_allow_list_blocks_everything_else` (124 of 152
  sub-cases; the other 28 are cells the old three patterns already blocked),
  `test_allow_list_allows_reads_comments_and_drafts` (4: exactly the brief's two false
  blocks, `--body 'x; gh pr merge 5'` and the heredoc draft, in both text modes),
  `test_argv_mode_judges_split_arguments` (all 19), `test_only_argv_mode_prints_an_answer`,
  `test_shim_hands_gh_each_argument_whole`, `test_hook_exit_0_without_an_answer_fails_closed`,
  `test_hook_gets_a_closed_stdin`, `test_generic_builder_gets_the_shim`. The six that stay
  green are the five pre-existing tests other than `DoBuildWiring` (which goes red on its
  new probe line) plus the new `test_hook_exit_2_stops_gh`; the old code already satisfied
  all six, so they are regression guards.
- **Each production file alone**: only `guard.py` reverted → 4 shim tests fail
  (one-argument passing, silent exit-0 hook, stdin, DoBuildWiring); only the hook
  reverted → 151 sub-case failures, including the shim tests, because the new shim then
  refuses gh for lack of an answer (the designed fail-closed path).
- **Whole suites with the patch**: offline driver suite `Ran 2963 tests … OK (skipped=2)`
  (includes `test_driver_slice.BuilderGuard` `:1128-1154`, unchanged and green); root
  suite `Ran 52 tests … OK` (copier present, so render and update-compat ran).
- **Docs**: `docs/publishing/tools/lint_docs.py` OK; `render_site.py --check` link audit OK
  (70 pages). `git diff --check` clean.
- **Dev probes** (scratch only, not shipped): every brief cell plus about 90 extra
  (pflag tricks, clusters, loops, subshells, process substitution, `<<-`, two heredocs,
  unquoted heredoc substitutions, `exec`/`time`/`stdbuf`/`ionice`, path command words) →
  0 mismatches. **Bash differential**: for 211 probe lines without control flow, bash's own
  split (a DEBUG trap with `extdebug` lists each simple command and skips it) matches the
  reader's; the 4 differences are bash hiding `time` (a keyword) and bash skipping the
  `||` branch after a skipped command. **Fuzz**: 30,000 random shell-like lines, no
  exception escaped, worst 0.2 ms per line, no gh-free line blocked; pathological inputs
  (400 nested `$(`, 3,000 nested `env`, a 100,000-line heredoc) under 100 ms each.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 gate reverted the production hunks (both code files and
  the docs) with the test file kept and got 8 failing tests out of 14 (152 failing
  sub-cases), then restored the fix and got 14/14. Reverting each code file alone also
  goes red (above). No test failed on an import: the module imports only
  `pdca_harness.guard`/`config`, which exist on the base.
- **(b) Production path? Yes.** Every hook cell runs the real file
  `template/.claude/hooks/builder_guard.py` as a subprocess, in all three modes. The shim
  is the one the real `guard.shim_env` writes, run through `sh -c` with that env, and
  `DoBuildWiring` drives the real `leaves.do_build` with a `generic`-family builder, so
  the real wiring (`leaves.py:2520-2523`) applies the shim. The stand-ins are only (1) the
  fake gh binary, standing in for the external CLI the shim execs, and (2) the three
  stand-in hook files the brief asks for, which test the shim's own fail-closed handling
  of an older or blocking hook; the shim under test is still the production one.
- **(c) Fixture includes the fault? Yes.** The tables hold the exact spellings the issue
  reports as allowed today (`gh secret set X`, `gh -X PUT api …`, `gh api -X PUT …`,
  non-draft `gh pr create --title x`, `gh workflow run x.yml`, `2>/dev/null gh pr merge 5`,
  `bash -c 'gh pr merge 5'`) and the two it reports as falsely blocked. The shim fixtures
  include the real failure inputs: an argument containing `; gh pr merge 5`, a hook that
  exits 0 silently (the old hook's answer to `--argv`), and a leaf stdin that carries data.

## How the `.claude/` files were written

Claude Code refused Edit/Write on `template/.claude/hooks/builder_guard.py` and on
`template/.claude/agents/publisher.md.jinja` ("sensitive file"); a `cp` from the latter
was refused too. As the brief expects, I wrote both files to `.pdca-scratch/` inside the
worktree, built `diff -u` hunks with `a/`/`b/` labels, and `git apply`-ed them to the
worktree; `patch.diff` is then `git diff` of the nine target files. Checked byte for
byte: applying `patch.diff` to a fresh index of `origin/main` yields a hook and a
publisher wrapper identical (`cmp`) to the scratch drafts. My first publisher draft
added a final newline the original lacks; I caught it in the hunk and rebuilt it, so the
hunk changes only the comment lines. `.pdca-scratch/` is untracked and not in the patch;
I left it for the harness to reclaim.

## Commit readiness

The target configures no formatter, linter or git hook (no `.pre-commit-config.yaml`, no
`core.hooksPath`, no ruff/black/flake8 config). Its commit-time checks are CI: DCO
sign-off (the publish commit), docs lint and render (both OK above), and the immutability
check (no ADR/proposal/spec touched). `git diff --check` is clean. The `.jinja` edits add
no Jinja syntax and render in the root suite.

## External dependencies

None missing. Everything ran offline with the fake gh; no real GitHub call was made.

## Size

Hook: 582 lines (76 docstring, about 430 code). `patch.diff`: 57 KB over 9 files (v3
was 165 KB, mostly `git` rules). Of the hook's code, about 220 lines are the shell reader
the look-through set needs, about 110 the gh allow-list with its pflag reading, and the
rest the command walk (wrappers, shells, `eval`) and entry points.
