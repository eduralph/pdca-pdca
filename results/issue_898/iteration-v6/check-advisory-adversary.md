# Adversarial review — issue 898 / stop-guard-gh-allow-list

Scope: `patch.diff` against `$PDCA_TARGET`, the patched tree. The probes ran the real
`template/.claude/hooks/builder_guard.py` under the instance `.venv` (bashwalker 0.2.1) with a
fake `gh` first on `PATH`. No GitHub call was made.

## Evidence (re-run)

- **Red→green holds.** `tests.test_guard_shim` + `tests.test_guard_parser` on the patched
  target: 48 tests OK. `gate-logs/C4-verify.log` red leg: 120 failures, including the cells that
  matter (the stand-in hook that exits 0 and prints nothing, the closed stdin, `--argv`, the
  `gh auth status -t` shim cell). The cells run production code, not a copy: `HOOK` is the
  template hook (`template/tests/test_guard_shim.py:24`), `ShimEnv.setUp` copies it, and the
  shim comes from the real `guard.shim_env`. The C5 row's "pass" is vacuous ("patch adds no new
  test file — nothing to assert"), but reading the tests confirms the claim. Not a finding.

## Refutation attempts that landed

- NEEDS-HUMAN [human] — **An on-list read starts a blocked `gh` through `gh`'s own browser
  variable, and the claude hook cannot see it.**
  - `--command "GH_BROWSER='gh pr ready' gh pr view 5 --web"` → exit 0. So do
    `BROWSER='gh pr merge --squash' gh repo view --web`,
    `export GH_BROWSER='gh pr ready'; gh pr view 5 --web` and
    `GH_FORCE_TTY=1 GH_PAGER='gh pr ready 5' gh pr list`.
  - Verified offline on gh 2.108: `GH_BROWSER="<recorder> pr ready" gh search prs foo --web`
    ran the recorder with `pr ready https://github.com/search?...`. `gh` splits the variable
    into words and runs it with the URL appended, so the line above runs
    `gh pr ready <PR 5 url>`. The PAGER variant was not executed.
  - Why it passes: the hook judges only `invocation.words`, so assignments are never read
    (`template/.claude/hooks/builder_guard.py:502`), and `--web` on the reads passes because
    `_READS` reads no flags (`:136`, `:378`).
  - The claude builder gets no shim (`template/src/pdca_harness/leaves.py:5577`,
    `native_guard`). The non-claude shim should catch the inner call, since `gh` looks `gh` up
    on `PATH`.
  - The brief puts "any other environment-variable rule" out of scope, so this is not an
    in-PR fix. But it is a single-line route around the invariant, and the stated limits omit
    it (`builder_guard.py:44-51`, `docs/design/architecture/08-crosscutting-concepts.md:110-117`).
  - Human: widen the GH_DEBUG follow-up to the variables that make `gh` run a command:
    `GH_BROWSER`/`BROWSER`, `GH_PAGER`/`PAGER` with `GH_FORCE_TTY`, and
    `GH_EDITOR`/`EDITOR`/`VISUAL` with `pr create -e`. Also decide whether the stated-limits
    text should name this route now.
- NEEDS-HUMAN [human] — **The patch edits `test_guard_parser.py`, which the brief says must
  stay unchanged.**
  - It rewrites three `UNCHANGED` rows (`template/tests/test_guard_parser.py:94`, `:96`, `:100`)
    and the module docstring (`:8`). The brief (Test file) calls this file a regression guard
    that stays "unchanged", and says the fake-`gh` edits are "the only permitted edit to
    existing assertions".
  - Rows `:94` (`gh pr comment 5 --body 'x; gh pr merge 5'` 2→0) and `:100`
    (`FOO=1 gh pr merge 5` 0→2) contradict the brief's own must-allow / must-block cells, so
    those edits are forced: the brief is inconsistent.
  - Row `:96` is not forced: only the pinned stderr changes, from `SUBST` to the new
    `UNTRUSTED` text, and the exit code stays 2.
  - Needs explicit sign-off on the deviation.
- NEEDS-HUMAN [human] — **The brief's motivating false block is only partly lifted
  (fitness).**
  - A realistic Markdown body still exits 2 with `_UNTRUSTED_MSG`
    (`template/.claude/hooks/builder_guard.py:499`):
    `gh pr create --draft --title "fix: x" --body "$(cat <<'EOF'⏎## Summary⏎- fix `foo` in [bar](baz)⏎⏎## Test plan⏎- [x] `make test`⏎EOF⏎)"`.
    A body with only backticks, or only brackets, passes.
  - This is bashwalker 0.2.1's untrusted rule, kept as the brief requires, and the
    `--body-file` advice documents it. So the patch conforms, but the Defect's "standard"
    heredoc form, written with ordinary Markdown, still stalls a claude builder.
  - Human: accept it as a stated limit, or open a follow-up on the parser.
- NEEDS-HUMAN [human] — **P3: the command name must match exactly and case-sensitively.**
  - `GH pr merge 5` and `gh.exe pr merge 5` → exit 0, because the check is
    `os.path.basename(...) == "gh"` (`template/.claude/hooks/builder_guard.py:472-473`), and
    `_GH_WORD` is case-sensitive too.
  - On a case-insensitive filesystem (macOS APFS by default, Windows), `GH` runs `gh`. In Git
    Bash on Windows, a platform the hook supports (`.venv/Scripts/python.exe`), `gh.exe` does.
  - The shim covers both, since its `PATH` lookup finds the shim. The brief's stated limits
    name only "a symlink with another name".
  - Options: a one-line fix (`name.lower().removesuffix(".exe") == "gh"`, plus
    `re.IGNORECASE`) or a follow-up issue.
- Not raised as NEEDS-HUMAN (unverified): `gh pr create --draft --recover f.json` → exit 0
  (`--recover` is on the brief's list, `builder_guard.py:161`). If `gh` loads the recover JSON
  over the state it submits, `Draft` included, a hand-written `{"Draft": false}` file would open
  a non-draft PR. Checking that needs a repository and the API, which were not available here.
  This is a deliberate route, not a confused one; keep it in mind for the follow-up above.

## Attempted, could not refute

- **Shell structure.** All of these were blocked:
  - substitutions in assignments, `local`/`declare`/`export` values, redirect targets,
    `[[ ]]`, arithmetic and `${…:-$(…)}`;
  - unquoted here-doc bodies, `<(…)`/`>(…)`, `coproc`, `{ }`, `( )`, `if`/`while`/`for`/
    `case`/`select`, functions, `!`, `&`;
  - quoted or escaped command words (`\gh`, `g\h`, `'gh'`), quoted verbs (`mer''ge`), and
    `time VAR=1 gh …`.
- **Wrappers.**
  - Blocked: bundled and attached options (`env -iu A`, `timeout -vk 5 60`, `nice -15`,
    `ionice -c3`, `stdbuf -oL`, `exec -cl`), `--`, nested wrappers, `command`/`builtin`
    chains, and `time -p --`.
  - Passed, as stated limits: `env -S`/`--split-string`, `bash -s <<<`.
- **`-c` / `eval`.** Blocked: `-xc`, `-c -e`, `-O x -c`, `-co pipefail`, `--rcfile x -c`,
  nested `bash -c "bash -c '…'"`, `eval --`, split `eval` words, and the code reached through
  positional parameters (`bash -c 'gh "$@"' _ pr merge 5`).
- **Fidelity to `gh`'s flag parser (pflag).**
  - Value flags take a following `--draft`; attached `-X=PUT` and `-iXPUT` are read as
    pflag reads them; empty `-X=`/`--method=` and a repeated `-X GET -X PUT` all block.
  - `--draft --draft=false`, `-d=true`, `-dt`, `--draft=TRUE` and `--` operands block.
  - Global flags: `--repo` taking the verb as its value, `gh pr --repo o/r merge`, and
    `gh --version pr merge` all block.
- **Expansions.**
  - Allowed, correctly: `"$*"`, `"${A[*]}"`, `--title="$T"`.
  - Blocked: `"${#A[@]}"`, `"$T"x`, `-b"$B"`, `-F "$F"`, `~`, globs, braces, and
    `"${T//x/$(gh pr merge 5)}"`.
- **Modes.**
  - `--argv` through the re-run (system `python3` plus `PDCA_GUARD_PYTHON`, non-ASCII words)
    answers allow and block correctly.
  - A stray `"argv"` key in Claude Code's JSON is ignored outside `--child`.
  - `--argv` with no words exits 0 with no allow answer, so the shim blocks.
  - JSON and `--command` allows print nothing on stdout.
- **Shim** (`template/src/pdca_harness/guard.py:47-52`): `$(…) || exit 2` plus the exact-line
  check fails closed when the hook exits non-zero, prints nothing, or prints extra lines.
- **Role prompts.** No `gh` call the builder or publisher prompt tells the leaf to make is now
  blocked (`template/agents/builder.md.jinja:179-181`,
  `template/agents/publisher.md.jinja:99-100`).
<!-- pdca:leaf-complete -->
