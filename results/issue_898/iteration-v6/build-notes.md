# Build notes — issue #898 (stop-guard-gh-allow-list)

Target: `eduralph/pdca-harness @ main`. The C4 base is #957's folded integration line. The
worktree HEAD is `b0251be` ("pdca-integrate: issue_957", over `46497ee`). Every "base :N"
below is a line on `b0251be`. Every unqualified `path:N` is a line on the patched tree,
which is `b0251be` with `patch.diff` applied.

`patch.diff` covers 17 files, +835/−124. Production code: the hook and the shim. Tests:
`test_guard_shim.py`, which the brief names, and three rows of `test_guard_parser.py` (see
§3). Docs: the passages listed under Scope.

## 1. What changed, and why

### The hook — `template/.claude/hooks/builder_guard.py`

- **Rule set replaced.** On the base, the rule function is the regex rule set: `BLOCKED`
  base :47-50, `_SEPARATORS` :52, `_WRAPPERS` :53, `_GH_PR`/`_SUBSTITUTION` :57-58,
  `_segments`/`_strip_wrappers`/`block_reason` :91-114. It is replaced by the allow-list
  the Success criterion spells out:
  - `_gh` :354-384 dispatches on verb and sub-verb. Before the verb it accepts only
    `-R <v>`, `--repo <v>`, `--repo=<v>` and `--help` (:359-366).
  - `_READS` :136-139 lists the reads.
  - `_pr_create` :318-329 passes only a draft (`_DRAFT` :132), with no operand and only the
    flags of `_PR_CREATE` :159-161 (the brief's list exactly).
  - `_api` :331-341: no method, or GET in any case; no field, raw-field, input or verbose
    flag.
  - `_auth_status` :343-352: `-h/--hostname` and `-a/--active` only.
  - `_pflag` :212-260 reads a command's flags the way gh's pflag does: `--` ends flags,
    `--x=v`, a long flag that takes a value takes the next word, shorthand bundles, `-f=v`.
    So a word that a value-taking flag consumes never counts as `--draft`, and
    `--attach --draft` cannot hide the flag.
- **The expansion rule** is `_expansions` :302-316, `_quoted_value` :290-300 and
  `_one_quoted_word` :263-288. An expansion is allowed only as a `--title/-t/--body/-b` value,
  written alone or `=`-attached, on `pr create`, `pr comment` or `issue comment`, and only
  as ONE double-quoted word. `"$@"`, `[@]` and `${!…}` are refused (:282-284).
- **The look-through set:**
  - `_read` :489-506 walks the line with bashwalker and judges each reported invocation.
    That covers compound lines, substitutions and function bodies.
  - `_judge` :465-487 uses bashwalker's `command_head` through `_head` :454-463, which looks
    through `command`, `builtin` and the reserved word `time`. It also handles a path given as
    the command word (basename), the wrappers in `_WRAPPERS` :172-185 with their own options
    via `_after_options` :393-427, the `-c` string of `_SHELLS` :187 and the words of `eval`
    via `_code` :430-452 (each walked again, depth-bounded by `_MAX_DEPTH` :189), and
    `trap`/`alias` code that names gh.
  - Leading assignments and redirections are already separated from the words by bashwalker.
- **Fail closed (#957's rule, as the brief states it).**
  - A refused line, a non-literal command word, a wrapper option or word the guard cannot
    read, and a nesting past the depth bound are each blocked when the line names gh
    (`_unreadable` :386-391).
  - A line bashwalker does not trust is blocked when it names gh (:499-500, `_UNTRUSTED_MSG`
    :118-123).
- **`--argv` mode.**
  - `_command` :609-637 returns the words after `--argv` without reading stdin (:615-617).
  - `block_reason` :508-516 judges a list as literal words with no shell reading.
  - `_rerun` passes `{"argv": [...]}` to a re-run (:584-585), and the child reads it at
    :628-631.
  - `main` prints `_ALLOW` ("pdca-guard: allow", :127-128) only for an allow in `--argv`
    mode (:658-660). JSON and `--command` allows keep stdout empty.
  - `--argv` also needs the parser (ADR-0024's "no verdict without the parser"), so a
    Python without it re-runs, or blocks a gh word list via `_no_parser` :532-541.
- **Block texts.** `_BLOCK_MSG` :90-94 and `_SUBST_MSG` :95-98 are kept verbatim, so #957's
  pinned stderr still holds. `_NOT_LISTED_MSG` :99-106, `_EXPANSION_MSG` :107-112,
  `_UNREADABLE_MSG` :113-117 and `_UNTRUSTED_MSG` :118-123 are new. Every block contains
  "STOP discipline".
- **Python 3.8 syntax is kept** (`ast.parse(feature_version=(3,8))` passes;
  `test_guard_parser.ExitCodes` checks it). The #957 machinery is unchanged in substance:
  `_parser_problem`, `_venv_python`, `_rerun`, `_exit`.
- **Hook route (brief NOTE).** I wrote the hook as a scratch draft, `.pdca-scratch/builder_guard.py`
  in the worktree, then copied it over the worktree file with `cp`. The `patch.diff` hunk
  comes from `git diff`. `cmp` confirms the worktree file is byte-identical to the draft, and
  `git apply --check -R patch.diff` is clean.

### The shim — `template/src/pdca_harness/guard.py`

- `_ALLOW` :40 is the same line as the hook's `_ALLOW`.
- `_SHIM` :42-53: `verdict=$("{python}" "{guard}" --argv gh "$@" </dev/null) || exit 2`
  (:47). gh runs (`exec` :52) only when the verdict equals the allow line (:48-51). An old
  hook that exits 0 with no output, or a hook that prints anything else, is blocked with a
  STOP-discipline message.
- The format call passes `allow=_ALLOW` (:79). `shim_env` keeps its degrade-to-unchanged-env
  rule when the hook file or gh is missing (:73-75, base :57-59).
- The module docstring (:1-25) names the allow-list, says that git is not judged and that
  protected branches are the host's, and lists the shim's misses: an absolute path,
  `command -p gh`, `env -i gh` and `PATH=… gh`.

## 2. Base finding: #957's result is not what the brief assumed

1. **#957 does not read lines through `walk()`.** Its docstring says the rules still decide
   and "#898 switches them to read the line through walk". ADR-0024 says the same
   (`docs/design/adr/0024-one-pinned-shell-reader.md`, Decision, last bullet). So the
   fail-closed rules for refused, untrusted and non-literal-command-word lines did not exist
   on the base. Only the missing-parser rule did. I implemented them as the brief words them:
   block when the line names gh (`\bgh\b`, the same test as #957's missing-parser rule).
2. **#957 did not quote the shim's arguments.** The base shim is still
   `--command "gh $*"` (base `guard.py:35`). So the DoBuildWiring probe
   `gh pr comment 5 --body 'x; gh pr merge 5'` is a **genuine red cell** on this base, not
   only a regression guard as the brief expected. On the red leg it gives `comment-rc=2`.

## 3. Deviation: `test_guard_parser.py` is edited (the brief says "unchanged")

`UNCHANGED` (`template/tests/test_guard_parser.py:87-104`) pins main's verdicts. The
Success criterion necessarily changes three of them, because those three rows are exactly
the defects #898 fixes. #957's own comments marked them for #898 ("today's false block",
"today's false allow (#898)"). I changed only these three rows, plus their comments and the
docstring line (:8-9, :84-86). Every other row and class is untouched, and all 35 tests
pass:

| Row | Base (main) | Now | Why |
|---|---|---|---|
| `gh pr comment 5 --body 'x; gh pr merge 5'` (:94) | 2, BLOCK | 0, "" | Single-quoted text is literal; a body is text (criterion). |
| `FOO=1 gh pr merge 5` (:100) | 0, "" | 2, BLOCK | Leading assignments are looked through (criterion). |
| `gh pr create --draft --body 'see [x](`y`)'` (:96) | 2, SUBST | 2, UNTRUSTED (new constant :77-82) | bashwalker 0.2.1 marks the line untrusted ("quoted text holding a subscript with a substitution bash may evaluate"). The line names gh, so #957's untrusted rule blocks it. The exit code is unchanged; only the text names the real reason. |

Leaving the table as it was is impossible: the green leg would be red. On the red leg these
rows go red too (26 failures in that module, rows plus the start-count cascade in
`test_judged_through_a_re_run`). That does no harm, because C4 counts any red.

## 4. Decisions, and the alternatives I rejected

- **Untrusted Markdown bodies are blocked (a new limit, documented).**
  - bashwalker 0.2.1 distrusts any quoted text, single-quoted or a heredoc body, that holds a
    `[…]` together with backticks or `$(…)`. Examples: `'see [x](`y`)'`,
    `'- [x] `make test` passes'`, and a heredoc `--body` with both.
  - On the claude leaf, such a `gh` line is blocked. `_UNTRUSTED_MSG` names bashwalker's
    reason and says to use `--body-file`, and `--body-file` passes (checked).
  - The shim (`--argv`) is not affected, because it reads no shell.
  - Rejected: whitelisting this untrusted feature when the only invocation is gh. That is
    hand-written shell knowledge (the brief: "Do NOT write a shell lexer … #957's rule"), and
    the flag carries real weight: `printf -v 'a[$(gh pr merge 5)]' x` runs `gh pr merge` in
    bash, and bashwalker reports it only through this flag. The hook blocks it (checked).
  - This is a real false block for draft-PR bodies with checkboxes and inline code. It is
    documented in the hook docstring (:39-42), arch §8.6 and `CLAUDE.md.jinja`.
- **`_SUBST_MSG` is kept for `gh pr` plus a substitution** (`_expansions` :311-314), and
  `_EXPANSION_MSG` is used elsewhere. Rejected alternative: one message everywhere. Cost:
  the 4th `UNCHANGED` row (`gh pr view $(echo 5)`, 2, SUBST, :93) would change as well, for
  a text-only gain.
- **`_one_quoted_word` reads the tree-sitter tree** (`bashwalker.parse_source` and
  `untrusted_features`), not `bashwalker.word_parts`. `word_parts` gives up on a heredoc
  inside `$(…)` and reports the worst case ("unquoted"), which would block the brief's
  must-allow cell `--body "$(cat <<'EOF' … EOF)"`. It also reports `"${A[@]}"` as unquoted
  but `"$@"` as double, so the node walk checks `@` and `${!` itself. It is still
  bashwalker's grammar: no hand lexer.
- **Non-literal words before a wrapper's command.** `_after_options` :427 makes the wrapper
  unreadable when any word before the command is non-literal. That is blocked when the line
  names gh. Without this, `timeout "$OPT" 5 gh pr merge 5` (OPT=`--foreground`) and
  `env FOO=$X gh pr view 5` (X with a space and `gh pr merge 5`) would pass. Cost: a false
  block for `env FOO="$X" gh pr view 5`; the workaround is `FOO="$X" gh pr view 5`, a plain
  prefix assignment, which passes.
- **Conservative false blocks, all within the brief's enumeration:**
  - `pr create` with the inherited `-R/--repo` or `--help` after the verb is blocked: the
    brief's `pr create` flag list does not include them.
  - A draft flag spelled other than `--draft`, `-d` or `--draft=true` (`-dt x`, `-d=true`)
    is blocked.
  - Expansions are allowed only as the text values: `gh pr view "$N"` and `gh -R "$R" …` are
    blocked. `$'…'` values, `~/x` and globs are blocked.
  - `-b"$X"` (attached without `=`) is blocked; `--body="$X"` and `-b "$X"` pass.
  - `gh --help pr create`, `gh pr --help` and top-level `gh status` are blocked.
  - `-a=1` is blocked; only `true`/`false` are accepted.
- **Kept per the brief's closed look-through set: `sudo`, `watch`, `strace`, `chrt` …
  `gh pr merge 5` → 0.** "A non-gh command passes unless it is a look-through wrapper…"
  forbids blocking them. I added them to the stated limits (hook docstring :47-48, arch
  §8.6) rather than silently leaving a gap that is not listed. **Follow-up candidate**
  (P3, for the human): extend the closed set or keep the limit.

## 5. Scope doc passages, line by line

The brief's line numbers are for `2024ac5`; I located each passage on this base by its
content.

1. Hook docstring (brief :1-18): rewritten, :2-79. It covers the allow-list, the expansion
   rule, that git is not judged and protected branches are the host's, how a line is read,
   the stated limits (plus `sudo`/`watch`/`strace` and the untrusted-Markdown note), and the
   three protocols.
2. `guard.py` module docstring (brief :1-19) and shim comment (:33-34): rewritten, :1-25 and
   :44-46.
3. `template/AGENTS.md.jinja` (brief :12-16): edited, :15-20. It gives the short allow-list
   and says git is not judged and protected branches are the host's. **The evasion limits
   are not listed here on purpose**: this is every leaf's prompt, and a list of spellings the
   guard misses would teach a confused model the way around it. The limits are listed in the
   hook docstring, arch §8.6, INTEGRATION and the glossary.
4. `docs/04-do.md` (brief :32-35): edited, :34-40. It gives the short allow-list, says git is
   not judged, and points to the hook docstring for the full list and limits (with an
   example).
5. `template/CLAUDE.md.jinja` (brief :41-44): edited, :44-48. It gives the short allow-list,
   says git is not judged, adds the `--body-file` hint, and omits the evasion limits for the
   reason in item 3.
6. `template/docs/INTEGRATION.md.jinja`. All five passages are edited:
   - The builder-family bullet ("ready-mark block") is now "STOP discipline's `gh`
     allow-list", :70-73.
   - "can't `gh pr ready`/`merge`" is now the same allow-list (reads, comments, draft PR),
     :76-78.
   - The vendor-profiles bullet now describes the shim's `--argv` ask, the allow-answer rule
     and the shim's PATH-skip limits, :87-90.
   - The status table "[built — ready-mark blocked]" is now "[built — `gh` allow-list
     enforced]", :131.
   - The governance row now says backstop, not an authorization boundary, gives the
     allow-list and the xargs/find/script limits, and says git is not judged and protected
     branches are the host's, :147.
7. `template/PCDA/quality-cycle/08-glossary.md` (brief :313-315): the builder_guard entry is
   edited, :361-367. It gives the allow-list, `--argv`, that git is not judged, and the
   hook's and the shim's limits.
8. `docs/09-configuration-reference.md` (brief :186): the `native_guard` row is edited, :198.
   It now says "same `gh` allow-list … `--argv` … allow answer". The old wording ("same
   rules") was still true; I made it precise.
9. `docs/design/architecture/08-crosscutting-concepts.md` (brief :49): §8.6 is edited,
   :100-120. This is the full statement: the allow-list, the expansion rule, the reading
   (bashwalker or `--argv`), that git is not judged, every stated limit from the brief's
   Cases, `sudo`/`watch`/`strace`, the untrusted-body false block, and the shim-skip rule.
   The file is `status: living`, so it is not frozen.
10. `template/.claude/agents/publisher.md.jinja` (brief :17-19): the comment is edited,
    :17-20. Only the comment changed; the hook command is identical.
11. `template/README.md.jinja` (brief :147): edited, :159-162. It gives the allow-list, says
    git is not judged and that branch protection is the host's.
12. `template/docs/fork-discipline.md.jinja` (brief :82): edited, :81-85. "This is
    mechanically enforced" now reads "For `gh` this is …", because a push and a draft PR-open
    are not judged. It gives the allow-list and says git is not judged.
13. `docs/05-check.md` (brief :927-928): the passage at :1540-1542 is a verbatim quote of
    Wyrd's INTEGRATION §10, **left as quoted**. A sentence is added after it (:1544-1546):
    the allow-list, git not judged, branch protection. The passage at :1201 (the shim stays
    first on PATH) is **left**: it is true as written and says nothing about what the guard
    blocks.
14. `template/pdca.toml.jinja` (brief :725, :732):
    - The publisher comment is edited, :778-779 (the shim asks `builder_guard.py --argv`).
    - The families comment is edited, :800-801 (same `gh` allow-list via `--argv`, git not
      judged).
    - :566 ("adds the `gh` STOP-shim") is **left**: it is true and names no rule.
15. `template/PCDA/quality-cycle/05-repository-integration.md` (brief :233): edited, :235. The
    "ready-mark hook" is now the "STOP hook, which holds `gh` to an allow-list". This file is
    `status: active`, so it is not frozen.

ADR-0004's text is not touched (out of scope, frozen).

## 6. Falsifiability: red cells on the base (`b0251be`)

Each brief cell was run through the **base** hook (`git show HEAD:…`), using the venv Python
with bashwalker. A cell is red when its verdict differs from the brief's (`.pdca-scratch/base_cells.out`).

- **must-block, `--command`: 80 of 92 red** (exit 0 on the base). The 12 that are **not
  red** are already blocked by the base regex rules:
  - `gh pr ready 5`, `gh pr merge 5`, `gh pr review 5 --approve`;
  - `true; gh pr merge 5`, `ls | gh pr merge 5`,
    `git status && bash -c 'cd x; gh pr ready 5'`;
  - `echo "$(gh pr merge 5)"`, ``echo `gh pr merge 5` ``,
    `gh pr comment 5 --body "$(gh pr merge 5)"`,
    `gh pr create --draft --title "$(gh pr ready 5)"`,
    `gh issue comment 5 -b "$(bash -c 'gh pr merge 5')"`;
  - `# a comment⏎gh pr merge 5`.
- **must-allow, `--command`: 2 of 48 red.**
  - The heredoc body cell gives 2, as the brief expected.
  - `gh pr comment 5 --body 'x; gh pr merge 5'` gives 2 (the base regex splits at `;`). The
    brief did not list this one.
  - The other 46 pass on the base; they are regression guards.
- **`--argv`: all 31 red.** The 19 block cells exit 0, and the 12 allow cells exit 0 with no
  allow answer.
- **Shim cells (C4 red leg):**
  - `gh auth status -t` runs the fake gh.
  - The comment body is blocked (the `$*` flattening).
  - The stand-in hooks that exit 0 (silent, or printing "allow") let gh run.
  - The stand-in that reads stdin receives the caller's stdin.
  - DoBuildWiring gives `comment-rc=2`.
  - The stand-in that exits 2 is not red on the base (a regression guard).
- **JSON / `--command` empty-stdout cells** are not red on the base (regression guards). The
  `--argv gh pr view 5` stdout cell is red.

The brief's falsifiability list is confirmed on this base. Two differences, both noted above:
the DoBuildWiring probe is red (§2), and the comment-body `--command` cell is red too.

## 7. Refuting my own test (forced)

- **(a) Genuine red? Yes.** The project's C4 gate (`engine/scripts/run-verify.sh`,
  `PDCA_BUNDLE=$PDCA_DO_OUTPUT`) reverted the production hunks (`git apply -R`, tests kept)
  and ran both modules. The result was `test_guard_parser` FAILED (failures=26) and
  `test_guard_shim` FAILED (failures=120) on 35 + 13 tests that ran, so this is not a load
  failure. The green leg gave OK and OK, and the verdict was "C4 PASS — red without the fix,
  green with it" (final run on the final patch).
  - Every new test method is red on its own on that leg, and in two single-file reverts:
    - Base `guard.py` only (new hook): 5 failures. They are DoBuildWiring, the comment body
      as one argument, the two exit-0 stand-ins, and closed stdin.
    - Base hook only (new shim): 117 failures, covering every table cell and the
      argv-stdout cell. The shim fails closed against an old hook, so the draft/comment shim
      cells go red too.
  - I fixed two weaknesses I found in my first test draft:
    - A fake-gh record leaking between stand-in subtests made the "exits 2" subtest red for
      the wrong reason; the record is now reset per subtest.
    - A combined method hid the comment-body cell behind the `-t` cell's failure; it is now
      two methods.
- **(b) Production path? Yes.**
  - Every hook cell runs the REAL `template/.claude/hooks/builder_guard.py` (`HOOK`) as a
    subprocess.
  - Every shim cell runs the shim that `guard.shim_env` really writes, through `sh -c`, with
    the real hook copied into the fixture root.
  - DoBuildWiring goes through `leaves.do_build`.
  - The only stand-ins are the "hook" files in the three shim cells whose whole point is a
    hook that misbehaves (exit 0 silent, wrong answer, exit 2, reads stdin). They test the
    shim's production code, not a copy of it.
  - No new production symbol is imported, and the allow answer's literal is never asserted
    (only stdout non-empty).
- **(c) Fixture includes the fault? Yes.**
  - The tables are the brief's must-block cells, including the wrapped, nested, substituted
    and assignment spellings that were the faults.
  - The shim cells pass the fault itself: the quoted `;` body, the token flag, a hook that
    exits 0 without an answer, and a caller stdin that holds data.
  - The fake gh records argv exactly, one argument a line plus `--END--`, so "one argument"
    versus "split" is observable.
  - Nothing is curated out. `require_bashwalker` skips only the allow cells, on a Python
    without the parser, and does not skip in the gates' `.venv`, which has 0.2.1.

## 8. Gates and suites run (all through the project's runners or its documented invocations)

- **C4** (`run-verify.sh`): PASS (above).
- **T2 docs** (`run-docs-check.sh`): docs lint clean, site render and link audit clean. CI's
  `.github/docs-check` unit tests pass, `test_docs_permission_mode.py` passes, and
  `docs_links.py` reports 0 of 741 links broken.
- **Template suite** (`cd template && PYTHONPATH=src … -m unittest discover -s tests`):
  4176 tests, 1 failure + 1 error, both **environmental and identical on an untouched base
  copy** (`git archive HEAD template`):
  - `test_leaf_workspace_admission…test_publisher_gh_finds_no_login_in_the_os_keyring_either`:
    my sandbox refuses `socket(AF_UNIX)`.
  - `test_leaf_sandbox_install…test_real_installed_copy_nests`: this host's installed bwrap
    copy is not trusted.

  After the last hook changes I re-ran every module that names the guard: guard_shim,
  guard_parser, driver_slice, builder_sandbox_claude, leaf_workspace_admission,
  leaf_sandbox_install, do_confine, gate_input_integrity, handoff, handoff_reap and
  publish_slice. Only those same two failed.
- **Root suite** (`-m unittest discover -s tests`): 57 tests, 3 errors, all `shutil.copytree`
  hitting the **sandbox's unreadable placeholders** at the worktree root (`.mcp.json` and
  `.claude/*`). They are environmental. In their place I rendered the template with copier
  the way `test_render_and_run` does, excluding the placeholders
  (`.pdca-scratch/render_check.py`). The result:
  - No `.jinja` files are left, and the rendered `pdca.toml` is valid TOML.
  - Every edited passage is present in the render.
  - The rendered project's `test_guard_shim` and `test_guard_parser` pass (47 tests; 2
    ADR-only skips in an instance).

  **Check should re-run T3 outside this sandbox.**

## 9. Commit-ready

The target's commit hooks (`.pre-commit-config.yaml`) are a secret guard only:
forbid-machine-local-files and gitleaks. There is no formatter or linter.

- The patch touches no machine-local path.
- gitleaks 8.21.2, local (the hook pins v8.30.1), reports "no leaks found" for the patch and
  for every touched file.
- `git diff --check` is clean, no line exceeds 99 columns, and every Python file parses.

I did not stage or commit (not asked), and I did not push or open a PR.

## 10. Other observations for the human

- `test_leaf_workspace_admission` (`_LEAF_SCRIPT` :617-623, `_assert_gh_not_logged_in`
  :1130-1134) is **weakened slightly** for a shimmed (non-claude) leaf.
  - `gh auth token` is now blocked by the guard (rc 2), so "`gh auth token` found no token"
    holds by the block.
  - The following `gh auth status` is allowed and still reaches the real gh, so a reachable
    login still fails the test.
  - Not edited: out of scope. P3 at most.
- No NEEDS-HUMAN external dependency. bashwalker 0.2.1 (tree-sitter 0.27.0,
  tree-sitter-bash 0.25.1) is in the instance `.venv`. gh 2.108.0 is local; its
  `pr create`, `api`, `auth status` and `comment` flag lists match the brief's.
- **SUMMARY §10 line, for sign-off (from the brief):** `- Follow-up to file: guard rule for gh calls that set GH_DEBUG (prefix, export, env), split off from #898 at the 2026-11-14 plan revision; Milestone 0.59.1; depends on #898; first check whether gh's GH_DEBUG=api output shows the token. Draft body was in the Plan session's scratchpad.`
- A possible second follow-up (P3): decide whether to extend the closed look-through set
  (`sudo`, `watch`, `strace`, `chrt`, `taskset`, `script -c`, `su -c` …) or keep it as a
  documented limit (§4).
