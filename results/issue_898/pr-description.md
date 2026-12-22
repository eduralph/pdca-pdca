## Summary

**User impact:** AI agent sessions that are only meant to open draft pull requests could still merge one through another `gh` command, open a pull request already marked ready, change repository secrets or workflows, or print your GitHub login token. At the same time, ordinary commands, such as opening a draft with a multi-line description, were refused.

This PR replaces the short block-list with an allow-list: agents may read, comment and open draft pull requests with `gh`, and every other `gh` command is refused.

Reported in [#898](https://github.com/eduralph/pdca-harness/issues/898). This covers the `gh` half of that report; `git` commands are tracked separately in #962.

**Merge order:** this builds on #1245, which adds the shell parser the guard uses. Merge that one first.

## What to look at

The rules are in one file, `template/.claude/hooks/builder_guard.py`. To try them, use a Python that has `bashwalker` 0.2.1:

```sh
python3 template/.claude/hooks/builder_guard.py --command "gh -X PUT api repos/o/r/pulls/5/merge"; echo $?  # 2, was 0
python3 template/.claude/hooks/builder_guard.py --command "gh pr create --title x"; echo $?                 # 2, was 0
python3 template/.claude/hooks/builder_guard.py --command "gh pr create --draft --title x"; echo $?         # 0
```

Behaviour changes you may notice:

- A `gh` command split over lines with a backslash is now refused. So is a `gh` call on the same line as `source …` or `((i++))`. The parser does not trust these lines. Run `gh` by itself on one line.
- A quoted body where a `[` comes before a backtick or `$(` (a Markdown checklist that quotes code) is refused. Pass it with `--body-file`.
- A project that takes the new `gh` wrapper but keeps an old hook file will have every `gh` call refused.
- One refusal message can be misleading: a title or body is not involved, a `gh pr` argument holds a plain variable next to an escaped `\$(`, and the message talks about command substitution. The refusal itself is correct.

This is a safety net against a mistaken agent, not a security boundary. Branch protection on the host is still what protects your branches. The known gaps are listed in [architecture §8.6](docs/design/architecture/08-crosscutting-concepts.md).

## Root cause

The guard matched only `gh pr ready`, `gh pr merge` and `gh pr review --approve`, so anything it did not name passed. The `gh` PATH shim also flattened its arguments into one string before asking for a verdict, and ran `gh` on any exit 0.

## Fix

- **Allow-list** (`builder_guard.py`): listed read commands; `pr comment` / `issue comment` with body and repo flags only; `api` with GET only; `auth status` without token flags; `pr create` with `--draft` and a fixed flag list. Everything else is blocked.
- **Look-through:** every command in a line is judged, including those inside wrappers such as `timeout` and `env`, `sh -c`, `eval` and `trap`. `alias` is blocked on a line that names `gh`.
- **Expansions:** `$NAME`, `${NAME}`, `$(…)` and backticks pass only inside a fully double-quoted `--title` or `--body` value.
- **Shim** (`guard.py`): passes `"$@"` to a new `--argv` mode with stdin closed, and runs `gh` only on the explicit allow answer.
- **Parser gaps:** where `bashwalker` 0.2.1 misreads a substitution as plain text or drops a lone `-`, the hook detects it, so these cannot slip a command past.
- **Docs and templates:** updated to describe the new rules and their limits.

## Verification

- **Claim:** `gh` calls off the allow-list exit 2 and calls on it exit 0.
  - **Checked:** `template/.claude/hooks/builder_guard.py:397-426` (verdict per command), `:511-533` (wrappers and nested shell code).
  - **Test:** `template/tests/test_guard_shim.py:330-389`.
- **Claim:** without the parser, no `gh` call is allowed.
  - **Checked:** `template/.claude/hooks/builder_guard.py:724-750`.
  - **Test:** `template/tests/test_guard_shim.py:407-445`.
- **Claim:** the shim judges the exact arguments and runs `gh` only when allowed.
  - **Checked:** `template/src/pdca_harness/guard.py:46-58`.
  - **Test:** `template/tests/test_guard_shim.py:520-585`, against a fake `gh`.
- **Red to green:** with the production changes reverted, the two guard test files report 26 and 272 failures, all on verdicts. With them, all 54 tests pass with none skipped.
- **Full suites:** root and offline driver suites pass; docs lint and link audit are clean.
- **Edited expectations:** three rows in `template/tests/test_guard_parser.py` change on purpose. A quoted comment body is now allowed, `FOO=1 gh pr merge 5` is now blocked, and one message differs.

Fixes #898
