## Summary
**User impact:** If you use Gemini CLI as the builder with its sandbox on, an extra
`--include-directories` in its command can give it access to your whole project, other
tasks' files or even your entire disk, and nothing tells you.

This PR makes the harness warn (`ran unconfined`), naming the directory, whenever that
option reaches beyond the two folders the current build needs.

Reported in [#1099](https://github.com/eduralph/pdca-harness/issues/1099).

**Merge order:** this builds on #1103 (the fix for #1098), so that one needs to merge
first.

## What to look at
- **Behaviour change:** a warning only. The sandbox stays on and nothing is blocked.
- **What stays quiet:** no `--include-directories` of your own, or one that points at this
  build's task folder or output folder, or somewhere inside them.
- **The warning errs on the side of caution.** It also prints when the harness cannot be
  sure where a value leads. On Windows (including Cygwin and MSYS2) that means *any*
  value you add, even a harmless one.
- **The checkout the builder works in is not exempt.** `--include-directories .` warns,
  although Gemini CLI already has that folder in its workspace.
- **Try it:** configure a Gemini builder as `gemini -s --include-directories /etc` and run
  a build: you should see the warning. Drop the option and it goes away.
- **Not covered:** directories granted through Gemini CLI settings files
  (`context.includeDirectories`) or by an IDE companion are not read. Nor is a case where
  the harness's own folder paths contain `,` or `%`, which Gemini CLI would misread.

## Root cause
The check added for #1098 only asks whether Gemini CLI will start its sandbox. It does not
look at which directories the command line adds to that sandbox's workspace through
`--include-directories`.

## Fix
- `families.gemini_include_dirs` and `families.gemini_resolve_path` read the values as
  Gemini CLI v0.73.0 does: every spelling (`=`, `--includeDirectories`, repeated), comma
  lists, `~` and `%userprofile%` (against `GEMINI_CLI_HOME`, else `HOME`).
- `leaves._gemini_widened` resolves relative values against the builder's working
  directory, follows symlinks, and accepts only paths equal to or inside the bundle or the
  output directory.
- It fails closed on a value that is not a string or starts with `-`, a relative value
  under `--worktree`, a path containing `%`, and any value on a Windows-like host.
- The harness's own two grants are skipped by their *position* in the command line, not by
  value, so an operator value naming the same path is still checked (this matters after a
  `--`, or when the path contains a comma).
- `docs/04-do.md`, "Where the gemini builder runs", describes the rules and the limits.
- One case in `template/tests/test_builder_sandbox_gemini.py` now uses `--allowed-tools`
  in place of `--include-directories`, which would now rightly warn.

## Verification
Line numbers are with this change applied on top of #1103.

- **Claim:** a grant beyond the bundle and output directory produces the warning, and the
  sandbox is still held on.
  **Checked:** `template/src/pdca_harness/leaves.py:5946-5948` (launch),
  `:5959-6027` (containment and fail-closed cases).
- **Claim:** values are split, unquoted and expanded as Gemini CLI does it.
  **Checked:** `template/src/pdca_harness/families.py:643-698`, against v0.73.0's
  `config.ts:124-134`, `:469-476`, `:717-720`, `resolvePath.ts:10-26` and
  `workspaceContext.ts:137-150`.
- **Claim:** the harness's own grants never trigger the warning.
  **Checked:** `template/src/pdca_harness/leaves.py:217-237` records where they sit while
  composing the command that is spawned.
- **Claim:** the limits are documented.
  **Checked:** `docs/04-do.md:1206-1274`.
- **Test:** `template/tests/test_builder_sandbox_gemini_include_dirs.py` (new, 16 tests)
  passes with the fix; with the production and docs changes reverted it fails on
  assertions (33 failures, subtests included). From `template/`:
  `PYTHONPATH=src python3 -m unittest tests.test_builder_sandbox_gemini_include_dirs`.
- **Docs:** lint, site render and link audit are clean.
- **Broader suites:** one test,
  `test_publisher_git_check_asks_with_the_environment_the_leaf_gets`, fails both with and
  without this change on some hosts (#1066).
- **Not exercised:** the tests fake the builder, so Gemini CLI's behaviour here comes from
  reading its source. There was no native Windows run.

One sentence earlier in `docs/04-do.md` (around line 910) still speaks of #1099 as not yet
landed; it is outside the section edited here.

Fixes #1099
