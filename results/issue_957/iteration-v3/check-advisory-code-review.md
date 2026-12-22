# Advisory code review — issue 957 (guard reads shell with bashwalker)

Lens: correctness bugs the patch introduces, plus reuse, simplification and efficiency. Every
line cited below is on the patched target tree. I ran the verdicts with the hook itself
(`.venv/bin/python3 -I template/.claude/hooks/builder_guard.py --command …`, bashwalker 0.2.1).

- NEEDS-HUMAN [impl] — **The "command word is not literal" rule is applied after the wrappers are stripped, so it blocks lines the brief allows.** `template/.claude/hooks/builder_guard.py:169-172` runs `_command()` (`:116-126`) first, then tests `command[0].literal`. Criterion (3) puts the non-literal test on the invocation's *command word*, which is the walker's `command_head`. Here the test lands on whatever word follows `timeout`, `nice`, `env` and the other wrappers. Each of these exits 2 with "the command word is not literal", although the command word (`timeout` or `env`) is literal:
  - `timeout "$T" gh pr view 5`
  - `env "$X" gh pr list`
  - `timeout 30 "$TOOL" --flag; gh issue list` (the second command is not even a `gh pr` call)

  Today's hook allows all three. Nothing ready-marks or merges a PR here, so this over-blocks. It fails closed, but it is new policy outside the brief's scope (variables are #898's), and the message points the model at the wrong word. Fix: decide literalness on `head` itself, i.e. `head is not None and not head.literal`, and keep `_command()` only for `_forbidden`. Add a must-allow cell such as `timeout "$T" gh pr view 5` to `template/tests/test_guard_parser.py` (`MUST_ALLOW`, `:69`).
- NEEDS-HUMAN [human] — **Through the shim, a long `--body` is now refused.** The shim (`template/src/pdca_harness/guard.py:56-58`) joins every argument into one quoted line. bashwalker refuses any line over 8 KiB, and `builder_guard.py:162-163` then blocks it because it names `gh`. So a non-claude leaf running `gh pr create --draft --body "<a PR body over ~8 KiB>"` gets exit 2, where today the call goes through. I confirmed this with a 9000-character `--body`: rc 2, "input over 8 KiB". The fix advice in `_UNREADABLE_MSG` (`builder_guard.py:85-89`: no line continuation, no `<<-`, a literal command name) does not help with this cause; `--body-file` would. The brief accepts "refused ⇒ block if it names `gh`" (criterion 3) and lists the over-8-KiB cell. What it does not cover is that the shim makes a line out of an argv that was never a shell line. Options:
  - accept this and mention `--body-file` in the refusal message;
  - leave it to #898's `--argv` mode, which judges argv directly.
- Clean otherwise. I checked these points and found no defect:
  - The shim's POSIX quoting (`guard.py:44-58`, `'\''` escaping through `.format`) gives back exactly the argv `gh` receives (the test covers `'`, `(`, backticks and a newline).
  - `_rerun` (`builder_guard.py:215-235`) is bounded, re-runs at most once through `PDCA_GUARD_RERUN`, and maps any start failure, timeout or odd exit code to the criterion (4) verdict.
  - `_run` and `os._exit` (`:290-313`) keep the exit code at 0 or 2.
  - `_stdin_command` (`:264-272`) handles non-object JSON and a non-string command.
  - `command_head` returns an object that is in `invocation.words` (I checked), so the `next(...)` in `_command` (`:120`) cannot raise `StopIteration`. If it ever did, `_run` would still fail closed.
  - `guard.with_guard_python` (`guard.py:101-119`) copies the env and does not mutate the input, and it runs after `drop_env` (`leaves.py:899`).
  - `tests/test_workflows.py:105-116` keeps render-check's bashwalker pin equal to the template's pin.
  - In the new test, `len(starts) == 1` now proves the re-run really happened (`test_guard_parser.py`, `FindsTheParser`).
  - No reuse or efficiency issues: the hook needs no new helper, and the walker runs once per line.

<!-- pdca:leaf-complete -->
