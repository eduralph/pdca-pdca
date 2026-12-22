# Adversarial review: #898 stop-guard-gh-allow-list (iteration 8)

Scope: `patch.diff` checked against the patched tree at `$PDCA_TARGET`. Environment: I could not install bashwalker 0.2.1 (the sandbox denies pypi.org), so I could not re-run the text modes myself. I ran `--argv` mode and called the hook's own `_judge` / `_code` with a stand-in parser that only builds `Word`s and does not read shell. I checked every bash behaviour below with the local `bash` 5.3, using `echo` in place of `gh`.

## Findings

- NEEDS-HUMAN [impl] — **Code that `trap` and `alias` build at run time passes, though the same code through `eval` is blocked.** `template/.claude/hooks/builder_guard.py:501-502` calls `_unreadable(False, args)`. It passes `False` instead of `names_gh`, and it never reads the code string. The `eval` / shell branch at `:496-500` does both.
  - Calling `_judge(..., names_gh=True)` directly on the line `C='gh pr merge 5'; …`:
    - `eval "$C"` → BLOCK
    - `trap "$C" EXIT` → allow
    - `trap 'eval "$C"' EXIT` → allow (the word is literal and does not contain `gh`, so this result does not depend on bashwalker)
    - `alias m="$C"` → allow
  - Bash runs the trap code at shell exit (checked: `C="echo X"; trap 'eval "$C"' EXIT` prints X). So `C='gh pr merge 5'; trap 'eval "$C"' EXIT` merges on a claude leaf.
  - This breaks the docstring's own rule at `:41-42` ("a command word it cannot read … is blocked when it names gh") and the brief's fail-closed rule that a command built at run time is blocked when the line names `gh`.
  - Fix: pass `names_gh` there, and read literal trap/alias code with `_read(...)`, the way `eval` is read. Add these cells to `MUST_BLOCK`.
- NEEDS-HUMAN [impl] — **`zsh --emulate sh -c 'gh pr merge 5'` passes.**
  - `_code` (`builder_guard.py:463-465`) treats any `--long` option as taking no argument. It then reads the next word, `sh`, as the script file (`:458-459`) and returns `[]`, so the `-c` string is never read. Checked: `_code("zsh", [--emulate, sh, -c, 'gh pr merge 5'])` → `[]`.
  - Per zsh's manual, `--emulate <mode>` takes the following word, so zsh runs the `-c` string. zsh is not installed here, so I could not run this case. zsh is the default shell on macOS and is in the brief's look-through set.
  - The wrapper reader `_after_options` fails closed on an unknown long option (`:427-429` → `None` → blocked when the line names gh). `_code` fails open.
  - Fix: return `None` from `_code` for an unknown long option (or at least add `--emulate`), and add the cell.
- NEEDS-HUMAN [impl] — **Several must-block cells depend only on bashwalker's `untrusted` list, and the suite does not test them** (provisional: I had no parser to run them).
  - `_one_quoted_word` (`builder_guard.py:280-304`) re-parses the value with no surrounding context and applies only `_MANY_WORDS`. That means `"$R"` always passes as one word. The only remaining guard is `walked.untrusted` (`:516-517`).
  - The suite covers just two spellings: `declare -n R='A[@]'` and `eval 'declare -n …'` (`test_guard_shim.py:217-218`).
  - Bash checks show each of the following makes `"$R"` into `x` `--draft=false`, which is not a draft:
    - `A=(x --draft=false); R='A[@]'; declare -n R; gh pr create --draft --title "$R"`
    - `A=(x --draft=false); f(){ local -n R=A[@]; gh pr create --draft --title "$R"; }; f`
    - the same with `typeset -n`
  - Two more lines bash also runs as code:
    - `gh pr comment 5 --body "$(cat <<EOF⏎$(gh pr merge 5)⏎EOF⏎)"`: an unquoted here-doc delimiter, so the body is expanded. The brief's "here-doc bodies are text" holds only for a quoted delimiter.
    - `X=a[\$\(gh\ pr\ merge\ 5\)]; (( X ))`: the code is in backslash-escaped text, not quoted text. The existing cell `declare -i n; n='a[$(gh pr merge 5)]'` covers only single quotes.
  - Add all five to `MUST_BLOCK`. If one passes, block it in the hook (e.g. a `declare`/`typeset`/`local` with `n` on a line that names gh), or escalate as a bashwalker gap.
- NEEDS-HUMAN [human] — **`--recover`, which the brief allow-lists, can override `--draft`.**
  - `_PR_CREATE` (`builder_guard.py:176-179`) takes `--recover <file>`, as the brief lists.
  - In gh's source, `createRun` unmarshals the recover file into `shared.IssueMetadataState`, which has a `Draft bool` field. `submitPR` then sends `"draft": state.Draft`.
  - So `gh pr create --draft --title x --body y --recover r.json`, with `r.json` = `{"Draft":false}`, opens a ready PR. I read this from the gh source; I did not run it (no gh, no network).
  - The patch follows the brief. Whether to drop `--recover` from the list is a scope decision.
- NEEDS-HUMAN [human] — **The patch edits a test file the brief froze.**
  - The brief (Test file) says `template/tests/test_guard_parser.py` stays "unchanged, must stay green". The patch rewrites three of its pinned rows (`test_guard_parser.py:94`, `:96`, `:100`) and adds `UNTRUSTED` (`:77-82`).
  - Rows `:94` and `:100` are forced by the brief's own cells: the must-allow `gh pr comment 5 --body 'x; gh pr merge 5'` and the look-through of `FOO=1`. The brief contradicts itself here.
  - Row `:96` is different. It now blocks a single-quoted Markdown body, which is literal text under the brief's variable rule, with a new message. A test that guarded old behaviour has been rewritten to match new behaviour. Someone should approve that change rather than wave it through.
- NEEDS-HUMAN [human] — **Out of scope here; suggest folding into the GH_DEBUG follow-up.**
  - The hook does not judge assignment values. So `GH_BROWSER='sh -c "gh pr merge 5"' gh pr view 5 --web` passes on a claude leaf, and gh's browser launcher runs the `sh -c` string. The same goes for `GH_EDITOR`/`EDITOR` with the allow-listed `pr create -e`, and `GH_PAGER` with `GH_FORCE_TTY`. This is from gh's launcher code; I did not run it.
  - The stated-limit text in every edited doc names only `GH_DEBUG`, so it understates the environment-variable gap.
- NEEDS-HUMAN [human] — **Different spellings of the command name.** `builder_guard.py:489-490` (exact basename `gh`) and `_GH_WORD` (`:210`, case-sensitive) let these through on a claude leaf:
  - `GH pr merge 5` on macOS's default case-insensitive filesystem
  - `gh.exe pr merge 5` under Git Bash on Windows (the hook already looks for Windows `.venv` paths)

  The brief defines a gh command by basename and lists "a link by another name" as a stated limit. Whether case and `.exe` variants count is a platform-scope call.

## Tried and could not refute

- **The red→green proof.** I read the C4 log (`gate-logs/C4-verify.log`):
  - The green leg ran 35 + 14 tests, with no skips, so bashwalker was loaded.
  - The red leg had 146 failures, spread across the allow, block, `--argv`, JSON-stdout, stand-in-hook and closed-stdin cells. They fail on verdicts, not on hangs.
  - The tests drive the real `HOOK` file, the real `guard.shim_env` and the real `leaves.do_build`. C5's trivial pass ("no new test file") hides nothing.
  - Every must-block and must-allow cell in the brief is in `MUST_BLOCK` / `MUST_ALLOW`, and every ⁺ cell is in `ARGV_*`. I checked this by script.
- **The `--argv` allow-list**, run through the real hook with the stand-in parser. All of these behave as the brief specifies:
  - pflag edge cases: bundled shorthands, `-X=GET`, `-iXPUT`, a repeated `--method`, a value-taking flag swallowing `--draft`, `--draft=TRUE`/`-d=true`/`-dw`, operands after `--`
  - `auth status --active=1` and `-ah`
  - global flags before the verb: `--help pr merge`, `-R` alone
  - `help`/`search`
- **The shim protocol** (`guard.py:52-57`): it runs gh only on the exact allow line, and fails closed on exit 0 with no output, on a crash, or on extra stdout. JSON and `--command` modes print nothing to stdout, including on the re-run path, where the child's stdout is captured.

<!-- pdca:leaf-complete -->
