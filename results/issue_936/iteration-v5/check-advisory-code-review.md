# Advisory code review — #936, round 5

Scope: the round-4 fixes (trailing no-value switch, env-file launchers, the docs nvm example, the docs list of unseen forms) and a fresh pass over the patch for bugs and cleanups. I ran `_claude_check_leaf` on the patched tree at `$PDCA_TARGET` against edge-case argvs. The gate logs show C4 red-then-green and T3 green (2991 tests OK).

## Findings

- NEEDS-HUMAN [impl] — **`NODE_OPTIONS` reopens the hole that round-4 item 3 closed for `node --env-file`.** `template/src/pdca_harness/leaves.py:4408` checks only `CLAUDE_CODE_RESTRICTED`, both in the leaf's `env`/`sudo` assignments and in the harness's environment. `_NODE_ENV_FILES` (`leaves.py:3781`) refuses `--env-file` only when it is on `node`'s own command line. I ran the patched code: `["env", "NODE_OPTIONS=--env-file=/x", "claude", "-p"]` and `["env", "NODE_OPTIONS=--require=/x.js", "claude", "-p"]` (no family) both return `_Confinement(claude=True, refusal='')`, so they are seeded and spawned as "confined". The same applies when `NODE_OPTIONS` comes from the flow's environment. When `claude` is the npm-installed Node script, that loads a file or preload the harness never reads, and either one can set `CLAUDE_CODE_RESTRICTED`. `docs/05-check.md:972` names only `node --require` / `--import` as unread and says nothing about `NODE_OPTIONS`. The cheapest fix in the round-4 spirit (don't grow the parser) is to treat a non-empty `NODE_OPTIONS` that holds `--env-file`, `--require`/`-r` or `--import`, whether in `launch.assigned` or in `os.environ`, the way `CLAUDE_CODE_RESTRICTED` is treated, and add one refused row. If that is judged out of scope, name `NODE_OPTIONS` in the docs 05 trust-boundary paragraph instead.
- NEEDS-HUMAN [human] — **`_CLAUDE_NO_VALUE` lists CLI flags that may start the session somewhere other than the seeded cwd, but nothing treats them as a move.** `leaves.py:3872` lists `-w`/`--worktree`, `--teleport` and `--cloud` only so a trailing one isn't refused. `["claude", "-p", "--worktree"]` returns confined with no refusal. The docstring at `leaves.py:4373` defines "confined" as the CLI starting where the policy is seeded, and the launcher equivalents (`env -C`, `npx -w`, …) are refused. If `--worktree` really runs the session from another directory, or `--cloud`/`--teleport` runs it off the host, the seeded project file may not be the one loaded. I could not confirm what these flags do in Claude Code 2.1.332 from here. A human should decide whether they belong in the refusal list or are harmless in a non-git temp cwd.
- **Minor, fails closed:** an option value that starts with `-` is read as an option. For example, `["claude", "-p", "--append-system-prompt", "-be terse"]` is refused because `-be terse` "awaits a value" (`leaves.py:4345`, `:4443`). This is a usability cost, not a gap, and docs 05 already says unknown options are taken to await a value. No action needed unless someone hits it.

## Round-4 items: checked, no defect found

- A trailing `--continue` / `-c` / `--resume` / `--verbose` is no longer refused, and a trailing `--model` still is. Both are pinned at both Check sites (`template/tests/test_driver_slice.py` `confined` and `refused` tables). `env -S 'claude -p' --continue` also reads correctly.
- `node --env-file[=]`, `--env-file-if-exists`, `bun --env-file`, and `env -f` / `--file` (including the abbreviation `--fi`) are all refused, with rows in the `refused` table.
- The docs 05 nvm example `env -S "PATH=…/nvm/…/bin:${PATH} claude -p"` keeps the flow's `PATH`. `_env_split` expands `${PATH}` the way GNU `env` does, and the leaf reads as claude and confined.
- Docs 05 now names the forms the reader does not see (`function`, `coproc`, unlisted wrappers, `node -e`) and says such a leaf without `family = "claude"` runs unseeded.

## Reuse / simplification

Nothing worth filing. The new helpers have no existing equivalent in `leaves.py`, and the seed reuses #935's `_deny_credentials` rather than rebuilding it. The size of the shell reader is a scope question the human already settled in rounds 3 and 4.

<!-- pdca:leaf-complete -->
