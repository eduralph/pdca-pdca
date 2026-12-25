## Summary
**User impact:** When Codex reviews a change, it re-runs the tests that come with
that change. Those tests could read your saved logins, such as your GitHub token,
SSH keys and Codex login. Codex is the template's default reviewer, so this is the
common setup.

This PR runs a Codex reviewer or advisory under a policy that keeps those logins
from the commands it runs. If the harness cannot show that the policy is in force,
the reviewer does not start.

Reported in [#981](https://github.com/eduralph/pdca-harness/issues/981).

## What to look at
- **The default setup needs no edit.** The template's Codex reviewer keeps the
  same write access and gets the credential deny on top.
- **It refuses rather than runs unprotected.** `pdca doctor` shows this before a
  run, and the reviewer's error log says why.
- **Escalation stays refused.** A command that asks to leave the sandbox does not
  run, even if your Codex config would let a second model approve it.

**Before upgrading:** these Codex reviewers or advisories will no longer start:

- the configured command turns the sandbox off or replaces the policy (the bypass
  flag, `danger-full-access`, `--profile` and the like)
- Codex is installed inside `~/.codex`, as its standalone installer does
- the flow sets any `CODEX_EXEC_SERVER_*` variable, or Codex's home has an
  `environments.toml`
- native Windows (use WSL2)
- Codex is too old for permission profiles, or its sandbox cannot start on the
  host

Tests that need `CODEX_API_KEY` or `CODEX_ACCESS_TOKEN` no longer see them, under
a Claude reviewer too. Codex itself still gets both.

To try it: set `GH_TOKEN` to a made-up value, or put a dummy
`~/.config/gh/hosts.yml` under a throwaway home, and have a Codex reviewer's
command read it.

## Root cause
The harness's credential deny was written only into a Claude settings file, which
Codex never reads, and a Codex Check leaf's command line was accepted unread.
`--sandbox workspace-write` confines writes, not reads.

## Fix
- The configured command is read against an allow-list. Its `--sandbox` mode is
  removed, because it would silently override a permission profile. The harness
  then adds a profile with the same deny list and unset variables as a Claude
  leaf, no login shell and no approvals. `read-only` gets no write access.
- Before every spawn, `codex sandbox` runs a command under that policy. It must
  be unable to read a denied probe file, able to read a file in its cwd, and see
  none of the denied variables. A failure, error or 60 s timeout refuses the leaf,
  filed like a refused Claude leaf.
- `pdca doctor` runs the same proof.
- `[leaves.sandbox] network_access` now opens the network inside the profile; the
  read deny stays.
- Docs, config comments and existing tests are updated to match.

**Known limits**

- The operator's own read denies, from Codex or Claude Code config, do not apply
  to a Codex leaf. MCP servers and hooks in the Codex config run outside the
  policy.
- Managed Codex settings that forbid `approval_policy = "never"` and require a
  reviewing model could let a command leave the sandbox. That setup was not
  exercised.
- `--json` in the leaf's configured command is accepted, but the harness adds it
  again and Codex exits with an error. Leave it out.
- The docs still say `network_access` settles the reviewer's closed-PR prior-art
  check. It does not: `gh` cannot read its login inside the sandbox.
- Not checked: whether a command can read a denied variable from another process's
  environment under `/proc`.

## Verification
- **Claim:** real Codex cannot read a decoy credential, still writes its cwd and a
  temp directory, has the denied variables unset, runs no escalated command, and
  still logs in with its own variables.
  - **Checked:** `template/tests/test_codex_check_leaf_confine.py:867`
    (`LiveCodex`), reviewer and advisory, on codex-cli 0.179.0 on Linux against a
    local stand-in model server. All passed without skips. These tests skip where
    Codex or its sandbox is unavailable.
- **Claim:** the composed command carries the whole deny list and nothing that
  lets the leaf out of it.
  - **Checked:** `template/src/pdca_harness/families.py:472` and `:543`,
    `template/src/pdca_harness/leaf_confine.py:1247`; tests in `ComposedArgv`
    (`test_codex_check_leaf_confine.py:345`).
- **Claim:** a leaf whose policy cannot be shown to hold is never started.
  - **Checked:** `template/src/pdca_harness/leaf_confine.py:1030` (the proof),
    `template/src/pdca_harness/leaves.py:974` (called right before the spawn);
    tests in `NotSpawned` (`test_codex_check_leaf_confine.py:529`).
- **Claim:** `pdca doctor` reports a refused leaf as a required failure.
  - **Checked:** `template/src/pdca_harness/doctor.py:236`; tests in `DoctorRow`
    (`test_codex_check_leaf_confine.py:712`). One case doctor cannot see: a
    bundle's target that lies in a denied location is refused only at spawn.
- **Test:** `template/tests/test_codex_check_leaf_confine.py` fails without the
  fix and passes with it. The root and offline driver suites and the docs lint,
  render and link audit also pass.

Fixes #981
