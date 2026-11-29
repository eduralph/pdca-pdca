# Adversarial review — issue 898 (allow-list guard + `git` shim)

**Verdict: refuted.** The red→green proof is real. C4's red leg has 123 failures and 1 error, the green leg has 24 tests OK, and both run through the real hook file and the real `guard.shim_env`. The `gh` allow-list held against everything I tried. But I reproduced five working bypasses of the `git` rules at `$PDCA_TARGET`, on the codex shim and on the claude hook. The new `git` shim also breaks this repo's own suite on a codex builder. Everything below was run locally (git 2.53.0, Python 3.14.4), so nothing here is provisional.

## Findings

- NEEDS-HUMAN [impl] — **`--rep` gets past the shim's local-remote exemption.** `_push_remote` (`template/.claude/hooks/builder_guard.py:854-857`) skips the value of `--repo` / `--repo=` only when the flag is spelled out in full. git accepts the abbreviation `--rep`. In `git push --rep /tmp/x origin HEAD:main`, the guard takes `/tmp/x` as the remote, finds it local and allows the push (`:873-874`). git takes `/tmp/x` as `--rep`'s value and pushes to the positional `origin`. I ran this through a shim built by `guard.shim_env`, against the same fake-host `origin` fixture the tests use: rc 0, and the bare repo gained `refs/heads/main`. `test_git_shim_blocks_a_repo_flag_bypass` (`template/tests/test_guard_shim.py:538-546`) tests only `--repo=`, so round 1's `--repo` finding is closed for that one spelling only. `--push-opt <path>` has the same parsing gap, though I did not show that it lands. Fix: have `_push_remote` treat any prefix git accepts for `--repo` / `--push-option` as taking a value, or block `--repo` in every spelling, since it is not in the brief's push grammar. Add an `--rep` shim cell.

- NEEDS-HUMAN [impl] — **`--e=` / `--ex=` / `--u=` run a command: git accepts shorter abbreviations than the guard checks for.** `_long_prefix` (`builder_guard.py:1007-1010`) only matches an abbreviation of 3+ letters. git accepts `--e=` and `--ex=` for `git push --exec`, and `--u=` / `--up=` for `git ls-remote --upload-pack`.
  - **Codex shim.** A local remote returns "" at `:873-874`, before the receive-pack/exec check can catch the short form. `git push "--ex=git push -q origin HEAD:main; exec git-receive-pack" ./.git HEAD:refs/heads/probe` → rc 0, and the fake host gained `refs/heads/main`. The inner `git` is the real one, because git puts its exec-path first on `PATH`, so the shim never sees it.
  - **Claude hook.** `git ls-remote --u='<cmd>; exec git-upload-pack' <repo>` (and `--up=`) → `--command` rc 0, and git ran the command (marker file created).
  - **Fix:** in `_long_prefix`, match a prefix of any length (a false block on another flag that shares the prefix is acceptable). Add cells for `--e=`, `--ex=` and `ls-remote --u=`.

- NEEDS-HUMAN [impl] — **A shell reading a non-zero fd, or `source` / `.`, still runs text the hook can't see.** `_STDIN_PATHS` (`builder_guard.py:186`) lists only fd 0, and `_SHELLS` (`:182-183`) has no `source` or `.`. Each of these gets `--command` rc 0, and I confirmed bash really runs each one:
  - `exec 3<<<'gh pr merge 5'; bash /dev/fd/3`
  - `source <(echo 'gh pr merge 5')`
  - `. /dev/stdin <<<'gh pr merge 5'`
  - `echo 'gh pr merge 5' | source /dev/stdin`

  This is the same class as round 1's `bash <(…)` / `/dev/stdin` finding, and the claude leaf has no PATH shim behind the hook. Fix: block a script word under `/dev/fd/` or `/proc/*/fd/`, and judge `source` / `.` as a shell whose first argument is its script.

- NEEDS-HUMAN [impl] — **The config-redirect defence covers `GIT_CONFIG_GLOBAL` only.** `_git_config_files_reason` (`builder_guard.py:1329-1357`) reads only the files named in `_GIT_ENV_CONFIG_FILES` (`:174`). The same `[remote "origin"] push = HEAD:master` config, reached any other way, passes the shim and lands on `master` while the feature branch is checked out. Each of these gave rc 0 and created `refs/heads/master`:
  - `env -u GIT_CONFIG_GLOBAL HOME=<dir> git push`
  - `env -u GIT_CONFIG_GLOBAL XDG_CONFIG_HOME=<dir> git push`
  - `printf … >> .git/config; git push`

  Only the `GIT_CONFIG_GLOBAL=` form is blocked, and that is the form `test_guard_shim.py:548-563` tests. A related case: with `push.default=upstream` in the user's own config and a branch created from `origin/main`, the must-allow `git push origin fix/123-slug` pushes to `main`. I reproduced that with real git, and the hook returns rc 0. `docs/03-plan.md:511-513` says a bare push lands "on whatever branch is checked out", which understates both cases. Fix for the shim: on a push, ask the real git (as `_local_remote` already does) for the effective `remote.<r>.push`, `push.default`, `remote.pushDefault` and `branch.<b>.pushRemote` / `.merge` across all config scopes. Block when they send the push anywhere other than the literal `<dst>`. Then name the claude-hook limit in the docs.

- NEEDS-HUMAN [impl] — **On the shim, git program variables the leaf inherits or exports are never judged.** `argv_reason` (`builder_guard.py:1366-1368`) reads only `GIT_CONFIG_PARAMETERS` / `GIT_CONFIG_KEY_*`, and its docstring calls the rest of the environment "the leaf's own". On a codex leaf, `GIT_SSH_COMMAND='env -u GIT_SSH_COMMAND git push -q origin HEAD:main; exit 1 #' git fetch -q origin` put `refs/heads/main` on the fake host. So did the `export …; git fetch` form. `--command` blocks the same line (rc 2). The brief lists these `GIT_SSH_COMMAND` / `GIT_EDITOR` / … assignments as command-running spellings. The shim can't tell an inline value from an inherited one, but it can compare. Fix: bake the driver's values of `_GIT_ENV_BLOCKED` / `_GIT_ENV_PROGRAMS` into the shim, the way `PDCA_PROTECTED_BRANCHES` already is (`template/src/pdca_harness/guard.py:68-77`), and block a call where any of them differs.

- NEEDS-HUMAN [human] — **The `git` shim false-blocks this repo's own suite on a codex builder.** I ran `template/tests` with the env that `guard.shim_env` builds for a codex builder. 10 tests that pass without the shim fail:
  - `test_merge_third_remote.py:220` — `git config remote.other.fetch …` → "Blocked by the STOP discipline".
  - 8 of the new `ShimEnv` tests — their own fixture's `git config core.sshCommand <fake-ssh>` (`test_guard_shim.py:455-458`) is refused.
  - `test_claude_builder_gets_the_protected_list_and_no_shim` — it sees the outer shim on `PATH`.

  The run also took 1174 s, against 273 s for the whole T3 gate, which includes this suite. AGENTS.md tells a builder to keep this suite green, and the brief names "a false block stalls a build" as a risk. T3 did not catch this because it runs outside any shim. Two options, and this is a scope call: exempt config writes in a scratch repo whose remotes are all local (as pushes to local repos already are), or have the suite run with the real git.

- NEEDS-HUMAN [human] — **On the claude leaf, a runner outside the closed wrapper set runs `gh` / `git` unjudged, with no shim behind it.** `_run_reason` stops at the first word that is not a known wrapper (`builder_guard.py:1253-1255`). Each of these gets `--command` rc 0:
  - `setsid gh pr merge 5`
  - `find . -maxdepth 0 -exec gh pr merge 5 \;`
  - `watch -n1 gh pr merge 5`
  - `script -qc 'gh pr merge 5' /dev/null`
  - `unbuffer gh pr merge 5`
  - `trap 'gh pr merge 5' EXIT`
  - an alias defined on an earlier line (with `expand_aliases`)

  This follows the brief's closed set, so it is not a build slip. A codex leaf has the PATH shim as a second layer, but the brief gives a claude builder "no shim". Decide whether claude leaves should also get the shims.

- NEEDS-HUMAN [impl] — **The test refers to a new Python name, against the brief's instruction.** `test_guard_shim.py:569` uses `guard.PROTECTED_ENV`. The brief says to assert on exit codes, refs and env, "never on a new Python symbol by name". The C4 red leg (`gate-logs/C4-verify.log`) shows `AttributeError: module 'pdca_harness.guard' has no attribute 'PROTECTED_ENV'`, so that cell fails pre-fix on a missing name rather than on a wrong verdict. Use the literal `"PDCA_PROTECTED_BRANCHES"` instead.

## Where the verdict leaned too hard

- `check-gates.json` C5 row: "patch adds no new test file — nothing to assert". The gate checked nothing. I confirmed by reading the tests that they drive the real hook (`test_guard_shim.py:21`) and the real `guard.shim_env`, so the outcome holds, but this row is not evidence for it.
- The C4 green is real but covers only the spellings the tests name: `--repo=`, `GIT_CONFIG_GLOBAL=`, `/dev/stdin`. Findings 1–5 are the same bypass classes in other spellings. A green C4 means round 1's bypasses are closed as written, not as classes.

## Attempted and could not break

- **`gh`:** `-XGET -XPUT`, `--method get`, `--draft=false` after `--draft` (the last one wins), flags before the verb or sub-verb, and field flags on `api graphql`.
- **Lexer (the hook's shell-line reader):** quoting, `$'…'`, brace lists, `${X:-gh}`, an unquoted heredoc with a live `$()`, `case`, `if`, `(( ))`, `coproc`, and redirections around the command word.
- **Wrappers:** `--` handling, `env -S` in both spellings, `busybox sh -c`, `flock … -c`, `sudo -E --`, `doas -u`.
- **Protected list:** a leaf cannot shrink it on either path. A `fix/x:HEAD` push creates a harmless `refs/heads/HEAD`, and git itself rejects `fix/x:@` and `refs/heads//main`.
- **Handshake:** an old hook under the new shim blocks everything.

<!-- pdca:leaf-complete -->
