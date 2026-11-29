# Advisory code review — #936 (claude Check leaf always runs under the seeded policy)

Scope: correctness bugs the diff adds, plus reuse/simplification. The gates are green
(C4 red→green, T3 suite OK). The seed, argv and refusal paths read correctly. The refusal is
caught at both Check sites before any spawn, filed as `_FAIL_STARTUP` with a settled log, and
the codex path is unchanged. Two findings need action; the others are minor notes.

- NEEDS-HUMAN [impl] — A shell `-c` launcher is not handled like `npx -c`.
  `template/src/pdca_harness/leaves.py:3810` (`_claude_command`) has no entry for
  `sh` / `bash` / `zsh -c` in `_LAUNCHERS` (`:3749`). I ran it against the patched tree:
  `_claude_check_leaf(claude, ["sh","-c","claude -p"])` returns `(True, "")`, which means
  "confined". But `_invoke` appends `--setting-sources project` after the `-c` string, so the
  shell takes it as `$0` / `$1` and it never reaches `claude`. The CLI then loads the seeded
  project file plus the operator's user and local scopes, so their `excludedCommands` and
  `allowRead` re-open the policy. This is the exact case the `reaches=False` branch (`:3899`)
  refuses for `npx -c`. Under no family (or `generic` / `other`), the same argv returns
  `(False, "")`: no seed and no refusal, so the leaf runs as before #936. docs 05:892-896 tells
  operators to use `family = "claude"` "however it is launched", but for `sh -c` that does not
  confine the leaf either. Fix: read `-c` / `-lc` of the common shells as a command line, the
  way `_CALL_STRING` is read for npx/npm. For family claude, return `reaches=False` (refuse).
  Without a family, detect claude inside the string. Add a `refused` row for each in
  `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned`.

- NEEDS-HUMAN [impl] — The symlink half of the `allowRead` rule is not tested on its own.
  `template/tests/test_driver_slice.py:2232-2238` makes `~/src` a symlink but tests
  `~/src/../.ssh`. `os.path.normpath` alone folds that to `~/.ssh`, which the harness denies,
  so the test passes even if `_allow_spellings` (`leaves.py:3636`, used at `:3699`) never
  followed a link. The brief asks for a path that only symlink resolution catches. Add an
  `allowRead` entry such as `~/keys/pub`, with `~/keys` a symlink to `~/.ssh` and the operator
  denying `~`, and assert it is dropped. The code looks right to me (`_spellings_along`
  resolves each link along the path, and `_meets` then hits the `.ssh` deny), but no test
  pins it.

- `template/src/pdca_harness/leaves.py:3978` and `:4068` — simplification, not a bug.
  `_claude_check_leaf` (and the argv parse inside it) runs twice per spawn: once in
  `_seed_sandbox_settings` and again in `_settings_scope_argv`. Both get the same
  `(profile, leaf.argv)`, so they cannot disagree today. Passing the seed's verdict into
  `_sandbox_argv` would make "seeded ⇒ the flag is added" follow from one decision instead of
  two calls that happen to match.

- `template/src/pdca_harness/leaves.py:3724-3725` (`_carry_operator_denies`) — minor.
  `permissions["deny"]` is rebuilt as `sorted(set(...))`, so the harness's own deny order from
  `_deny_credentials` is lost. Claude Code does not care about rule order, and `filesystem.allowRead`
  is set only here, so nothing is overwritten. I'm noting it only because a later edit that
  relies on the order (or on duplicates) would break without warning.

Nothing else found. The other paths I checked are clean: `env -S` re-splitting (it always
consumes the option, so the loop cannot spin forever), `npm exec` with and without `--`,
`timeout` operand counting, codex/gemini taken at their word, stub leaves never reaching the
seed, and the error-log text (it does not contain `generic`).

<!-- pdca:leaf-complete -->
