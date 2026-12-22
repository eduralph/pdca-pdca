# Adversarial review — issue 957 (guard reads shell with bashwalker)

How I checked: I ran the green leg on `$PDCA_TARGET` with the instance interpreter, which has bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. `test_guard_parser` passed 22/22 and `test_workflows` passed 4/4. I judged the red leg from the frozen `gate-logs/C4-verify.log`: 51 failures, all on verdicts and stderr text, none on imports. I compared verdicts against the base hook (`git show HEAD:template/.claude/hooks/builder_guard.py`) and drove the real `guard.shim_env` shim with a fake `gh`.

## Findings

- NEEDS-HUMAN [human] — **False allow that is new against the base: a here-doc fed to a shell.** `template/.claude/hooks/builder_guard.py:166-176` judges only each invocation's words. bashwalker reports the body as `Stdin(kind='literal', value='gh pr ready 123\n')`, with no invocation and no `untrusted` entry, so neither a rule nor criterion (3) fires. Verdicts, base → patched:
  - `git push origin feat && bash <<'EOF'⏎set -e⏎gh pr ready 123⏎EOF`: 2 → 0. This is a near twin of the brief's must-block `git push origin feat && gh pr ready 123`.
  - These also go 2 → 0: `bash <<'EOF'⏎gh pr merge 5⏎EOF`, `bash <<EOF⏎gh pr merge 5⏎EOF`, `sh -s <<'EOF'⏎gh pr ready 5⏎EOF`, `cat <<'EOF' | bash⏎gh pr merge 5⏎EOF`, `source /dev/stdin <<'EOF'⏎gh pr merge 5⏎EOF` and `ssh host <<'EOF'⏎gh pr merge 5⏎EOF`.

  Bash runs the `gh` command in every one of these. The brief's "Unchanged from today" list only names forms that *pass* today, so it does not sanction this.

  Two claims are unwarranted for a shell's stdin. Brief criterion (2) says here-doc command lines are judged "since the walker reports them". The patch repeats it in `docs/design/adr/0024-pinned-shell-parser-for-the-stop-guard.md:80` ("…and here-docs are judged") and `builder_guard.py:20`.

  C4 cannot see this, because no MUST_BLOCK cell covers a shell reading a here-doc.

  Your call: accept the gap until #898 lands (Supersedes (4) defers *unknown* stdin, but this stdin is literal text the walker hands over), or send it back to Do. Do could walk `invocation.stdin.value` when a shell head has literal stdin, or block such a line when it names `gh`, and add the cells.
- NEEDS-HUMAN [human] — **Ordinary `gh` calls are now blocked by "unreadable" verdicts that come from harmless quoted text.** These blocks also hit the shim, where the model cannot reword the line. The code is `builder_guard.py:162-163` (ParseRefused) and `:177-182` (untrusted → block when the line names `gh`). The shim quotes each argument (`template/src/pdca_harness/guard.py:47-58`), but that does not help here.
  - (a) bashwalker marks any single-quoted text holding `[` … `$(`/backtick as untrusted ("quoted text holding a subscript with a substitution bash may evaluate"). That covers a Markdown checklist or `[#957](url)` next to a `` `$(…)` `` mention. `gh issue comment 5 --body '- [x] the guard reads `$(which gh)` now'` goes from 0 on the base to 2 in `--command` mode, in JSON mode and through the shim. Through the shim, `gh issue create --title follow-up --body 'Fixes [#957](https://x/957); see `$(id)`'` gives 2 and the fake `gh` never runs. For `gh pr …` with `$(` the base already blocked (substitution rule), so only non-`pr` calls regress.
  - (b) Arguments over 8 KiB, through the shim: `gh pr create --draft --title t --body <13.6 KB>` and `gh issue comment 5 --body <8.3 KB>` go 0 → 2 (both base verdicts checked on the base's `"gh $*"` line).
  - (b, JSON mode) `gh pr create --draft --title t --body-file - <<'EOF'⏎<9.4 KB>⏎EOF` goes 0 → 2.

  Criterion (6) aims to keep an ordinary draft PR from a non-claude leaf unblocked, and these inputs defeat that. Criterion (3) scoped the fail-closed rule with only `\⏎` and `<<-` in mind.

  Your call: accept and document this (`docs/04-do.md`, the ADR), or narrow it, for example a larger walker `Limits` for the shim's synthesized line, or leave it to #898's `--argv`.
- NEEDS-HUMAN [impl] — **The block message gives advice that cannot clear the block.** `_UNREADABLE_MSG` (`builder_guard.py:85-89`) always says "no line continuation, no `<<-` here-doc, the command name written literally". For "input over 8 KiB" or "quoted text holding a subscript…" none of that applies. Through the shim the model cannot change the quoting at all, so a model that follows the message stays blocked. This is the same kind of problem as the iteration-1 carry-forward. Fix: name the workaround that does work (write the text to a file and pass `--body-file <path>`), or word the advice per reason, and assert on it in the 8 KiB cell (`template/tests/test_guard_parser.py:218-227`). P3.
- NEEDS-HUMAN [human] — **Interpreter discovery only knows `.venv/bin/python3`.** This is in `builder_guard.py:204-208` and `guard.py:114`. `template/scripts/install.ps1:13-14` creates `.venv\Scripts\python.exe` instead. If native-Windows instances are in scope, every claude builder and publisher `gh` call is blocked after a correct install, and the message says `make install`. Any instance installed outside `<root>/.venv` hits the same block. The driver's own `sys.executable` must import bashwalker, since it is now a declared dependency and the shim already runs the hook with it (`guard.py:58`). Falling back to it in `with_guard_python` would cover both cases. The brief prescribes `.venv/bin/python3`, so this is a scope call. P3.
- NEEDS-HUMAN [human] — **The exact pin is not enforced at run time.** `_parser()` (`builder_guard.py:189-195`) trusts whatever `bashwalker` the launching `python3` imports first. That first import is not isolated, so the user site and `PYTHONPATH` count there, even though `docs/08-command-reference.md` and `_MISSING_MSG` describe the isolated rule. It never falls back to `PDCA_GUARD_PYTHON`.

  Demo: put a `bashwalker` on `PYTHONPATH` whose `walk()` returns no invocations, and set `PDCA_GUARD_PYTHON` to the good 0.2.1 interpreter. `gh pr merge 5` still exits 0. That module is contrived, but real version drift matters too. The brief says 0.2.1 *added* the `here-doc delimiter line` reason, so a 0.1.5 in a user site would bring back the misattributed substitution message that iteration 2 fixed. The ADR's "exact pin" holds for packaging only. You could check `importlib.metadata.version("bashwalker")` against the pin and treat a mismatch as "missing". P3.

## What I tried and could not break

- **C4 evidence is sound.** The red leg fails on verdicts, not imports. The test runs the real hook file, the real `guard.shim_env` and the real `leaves._invoke`. It imports no new symbol (`with_guard_python` is reached only through `_invoke`). The run-once cell now asserts `== 1`.
- **Rules hold across bash forms.** These are all blocked: `time` / `time -p`, `!`, `{ }`, `( )`, `if`, `&`, pipes, `x=$(…)`, `<(…)`, `${x:-$(…)}`, functions, `case`, `for`, `\gh`, `gh pr mer"ge"`, `gh pr $'merge'`, `command -p` / `--`, `builtin`, `coproc`. The wrapper and path forms keep the verdicts the brief lists (#898).
- **Exit codes stay 0 or 2.** Checked with non-object JSON, a non-string command, a broken parser and a latin-1 byte in a shim argument.
- **Shim quoting is correct** under dash, bash and busybox sh, including a `'`-heavy argument, an empty one, a newline, a backslash-newline and `<<-` text.
- **The ADR-0008 stamp passes `docs-immutability.yml`**: only `status` and `superseded-by` changed. Using 0024 instead of 0022 is justified, because 0022 and 0023 are taken.
<!-- pdca:leaf-complete -->
