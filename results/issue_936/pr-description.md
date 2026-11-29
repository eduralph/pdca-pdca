## Summary
**User impact:** When the harness has Claude Code review a contribution, the reviewer
re-runs that contribution's code on your machine. Unless you had set a sandbox exemption,
it ran under your own Claude settings, which may mean no sandbox at all. So code under
review could read your saved logins and tokens, even with the credential protection added
in #935. If the harness failed to write the sandbox policy, the reviewer ran anyway, and a
wrapper command or a family override in `pdca.toml` could also leave it unconfined.

This PR makes every Claude Code Check reviewer and advisory always run under the
harness's sandbox policy, and refuses to start one when that can't be guaranteed.

Reported in [#936](https://github.com/eduralph/pdca-harness/issues/936).

**Stacked PR:** this builds on #978 (#934) and #979 (#935), which are still open. The
branch includes their commits, so review only the last commit. Merge after those two.

## What to look at
- **One decision per leaf.** A single function reads a Check leaf's configured command and
  decides: confine it, refuse it, or run it as before. "Confine" means: write the policy,
  add `--setting-sources project`, and spawn with the built-in claude profile. Both places
  that start a Check leaf (the reviewer and the advisories) call one shared helper.
- **The allow-list.** Only these commands are confined: `claude`; `node` running Claude
  Code's `cli.js`; either one behind a bare `env`. Each must be a bare name or an absolute
  path, and can be followed only by a short list of options (`-p`, `--agent`, `--model`,
  `--allowedTools`, …). Under `family = "claude"`, or with no family, anything else is
  refused: `npx`, `sudo`, `bash -c "claude …"`, `--settings`, `--mcp-config`, `--add-dir`,
  a relative path such as `node_modules/.bin/claude`. This replaces earlier attempts to
  list the bad commands, each of which missed a way around the check.
- **A refusal looks like a leaf that didn't run.** Check records it as a startup failure,
  with an error log naming the word or setting that caused it. The sign-off summary then
  shows the usual "leaf did not run" item. No new status is added.
- **Behaviour changes you should know about:**
  - Auth kept in Claude user settings (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) no longer
    reaches any claude Check leaf. Put it in the environment instead.
  - A reviewer that used to run with no sandbox now has write and network limits, so a
    test run that downloads packages needs `allowedDomains` or `unsandboxed_commands`.
  - The policy always sets "fail if the sandbox can't start". On Ubuntu 24.04+ the stock
    `/usr/bin/bwrap` (the sandbox tool) can't create nested user namespaces, so Check gets
    a placeholder review. The fix is an AppArmor profile for a copy of bwrap that comes
    first on `PATH`. docs 05 and docs 11 explain this.
  - A non-empty `NODE_OPTIONS` or `CLAUDE_CODE_RESTRICTED` in the flow's environment
    refuses the leaf.
  - A Check leaf with no `family` and a custom script as its command is now refused.
- **Not changed:** codex and gemini Check leaves (follow-up #981). A `generic`, `other` or
  custom-family leaf in an allowed shape is confined the same way. Otherwise it runs as
  before and still gets #935's credential deny (follow-up #982 for real confinement).
- **To try it:** from `template/`, run
  `PYTHONPATH=src python3 -m unittest tests.test_driver_slice`. The new tests drive the
  real reviewer and advisory entry points with only the Claude CLI call stubbed, then read
  the policy file and the final command line.

## Root cause
`_seed_sandbox_settings` wrote a policy only when an exemption was set ("nothing promised,
nothing to seed"), and `_settings_scope_argv` added `--setting-sources project` only in
that case. When the seed write failed, it printed a warning and let the leaf run under the
ambient settings. Even with a seed, the leaf's argv and any `[families.*]` profile field
that appends argv were trusted as-is, so either one could load other settings or skip
Claude Code entirely.

## Fix
- `_check_leaf_confinement` (`template/src/pdca_harness/leaves.py:3883`) is the one reading
  of a Check leaf. Family `claude` or no family: confined if `_unconfinable_argv` (`:3813`)
  accepts the configured argv, else `_LeafNotSpawned` names the word and its index. Codex
  and gemini are taken at their word, as before. Other families are confined in an allowed
  shape, else run as before with the deny always seeded. A confined leaf is also refused for
  a `model` / `effort` / `agent` value starting with `-`, or for a refused environment
  variable (`_REFUSED_ENV`, `:3773`; the log names the variable, never its value).
- The allowed options are listed in `_CLAUDE_FLAGS`, `_CLAUDE_VALUE_OPTIONS` and
  `_CLAUDE_LIST_OPTIONS` (`:3764-3769`). Both `--opt V` and `--opt=V` work. A value may not
  start with `-` or be empty.
- A confined leaf spawns on `families.BUILTIN["claude"]` (or `["generic"]` for a non-claude
  family). `_invoke` takes that profile as given (`:633`), so no `[families.*]` override
  adds argv the allow-list never saw. `_note_ignored_overrides` prints one stderr line naming
  the ignored fields.
- `_seed_sandbox_settings` (`:3983`) seeds a confined leaf every time. It sets `enabled`,
  `allowUnsandboxedCommands: false` and `failIfUnavailable` based on the allow-list result,
  not on the profile, and adds #935's deny. A seed failure for a confined leaf now raises
  `_LeafNotSpawned` instead of falling back to ambient settings. `_settings_scope_argv`
  (`:3960`) adds the literal `--setting-sources project` (`_CLAUDE_SCOPE_ARGV`, `:3754`)
  exactly once.
- `_confine_and_seed` (`:4272`), called by `_run_review_sandboxed` (`:4334`) and
  `_run_advisory_sandboxed` (`:4762`), turns a refusal into a settled error log and reports
  it through the site's existing `unavailable` callback as `_FAIL_STARTUP`, before `_invoke`
  runs. The `_FAIL_STARTUP` text (`:4503-4504`) now also covers "the harness could not
  write the sandbox policy … or the leaf's command is not one the harness can confine".
- `_operator_denies` / `_carry_operator_denies` (`:3652`, `:3734`) copy the operator's
  user-level `denyRead`, `Read(...)` denies and `envVars` deny entries into the seed. An
  operator `allowRead` is carried only if it stays inside their own deny and, after
  normalising the path and resolving symlinks, reaches nothing the harness denies. Entries
  that can't be resolved are dropped.
- `_select_advisory` (`:4692-4699`) counts a familyless advisory in an allowed shape as
  claude when it picks the advisory that complements the builder's vendor.
- `families.py` adds a built-in `other` profile, so the template's "Other" choice resolves
  without an "unknown family" note.
- Docs: docs 05 "The leaf sandbox" (`docs/05-check.md:849`) lists the allowed shapes,
  which leaves are covered, the trust boundary and the behaviour changes above. Also
  updated: docs 09 (family names), docs 11 (auth, wrappers, bwrap) and the
  `[leaves.sandbox]` comment in `template/pdca.toml.jinja`.

**Known limits, filed as follow-ups.** A confined `generic` / `other` / custom-family leaf
runs on the generic profile, which has no output stream. A sandbox that fails to start
therefore shows up as a normal failure, not a sandbox failure, and its `model` / `effort`
are dropped. Separately, a carried operator `allowRead` is checked against the harness's
sandbox `denyRead` but not against its Read-tool denies such as `Read(//proc/**)`.

## Verification
- **Claim:** every claude Check reviewer and advisory gets the seeded policy and exactly one
  `--setting-sources project`, with no `[leaves.sandbox]` key set and whatever
  `[families.claude]` says.
  - **Checked:** `leaves.py:3883`, `:3960`, `:3983`, `:4272`.
  - **Test:** `test_a_claude_check_leaf_that_cannot_be_confined_is_not_spawned`, "confined"
    table (`template/tests/test_driver_slice.py:2292`). It covers the template argv, an
    absolute path, `node …/cli.js`, `env claude`, `--model=opus`, list options, and
    overrides of `settings_scope_argv`, `stream_argv`, `effort_argv` and `agent_flag`.
    Both entry points are tested.
- **Claim:** a leaf the harness can't confine, or whose policy can't be written, is not
  started, and the log names the cause.
  - **Checked:** `leaves.py:3813-3852`, `:4157-4210`, `:4272-4303`.
  - **Test:** the same test's "refused" table (`npx`, `bash -lc`, `sudo`, `ionice`,
    `env -S`, `env NAME=…`, `--settings`, `--mcp-config`, `--add-dir`, `--`, a missing
    value, an unwritable seed dir, an exception while building the deny, `NODE_OPTIONS`,
    `CLAUDE_CODE_RESTRICTED`). Each row asserts no spawn, a `_FAIL_STARTUP` filing and the
    log substring.
- **Claim:** the old "no exemption, no seed" tests now say "deny policy, none of the grant".
  - **Test:** `test_nothing_granted_still_seeds_the_deny_policy_and_none_of_the_grant`
    (`:1735`) and `test_a_leaf_with_no_exemption_gets_the_deny_policy_and_none_of_the_grant`
    (`:1878`), rewritten, not weakened.
- **Claim:** codex is unchanged. Non-claude families out of an allowed shape still get the
  credential deny.
  - **Test:** `test_what_a_check_leaf_the_harness_does_not_confine_is_seeded` (`:2401`) and
    the "unchanged" table in `:2292`.
- **Claim:** the operator's own denies survive `--setting-sources project`. Unsafe allows
  (`..`, a symlink into `~/.ssh`, NUL, a symlink loop) are dropped.
  - **Test:** `test_a_confined_leaf_carries_the_operators_own_read_denies` (`:2435`).
- **Red/green:** with the production changes reverted and the tests kept, `test_driver_slice`
  has 146 failures and no load errors. With the patch it passes (118 OK). The full offline
  suite passes: 2992 OK, 2 skipped, plus the render suite (52 OK). The touched modules also
  pass with `NODE_OPTIONS` and `CLAUDE_CODE_RESTRICTED` exported.
- **Live check, by hand, on Linux (Ubuntu 24.04+).** A working bwrap was put first on
  `PATH`, with no `[leaves.sandbox]` key set.
  - The harness wrote `enabled=true`, `allowUnsandboxedCommands=false` and
    `failIfUnavailable=true`, and added `--setting-sources project`.
  - Real `claude -p` started the sandbox. Reads of `~/.ssh` and `~/.config/gh/hosts.yml`
    were denied, a test `GH_TOKEN` came back empty, and writes to `$HOME` were blocked.
  - With stock `/usr/bin/bwrap` first on `PATH`, the sandboxed command failed to start
    rather than running unconfined.

Fixes #936
