# Build notes — issue 898, iteration 2: STOP guard allow-lists + `git` shim, bypasses closed

Target: `eduralph/pdca-harness @ main`, built in the worktree at base `a36826c`
(`pdca-integration/main-r940f92e39f76`). Cites are `path:line` in the patched tree unless
marked "(base)".

## What this iteration is

Iteration 1 shipped the allow-list rewrite (the `gh` + `git push` allow-lists, the `git`
shim, `$PDCA_PROTECTED_BRANCHES`, the docs). It was accepted as the right shape but
**iterated** because the reviewers reproduced bypasses that still land work on a protected
branch — a false allow, which is the exact failure the invariant forbids. This iteration
**builds on v1** (I did not re-attempt a different approach) and closes every reproduced
bypass plus the lower-priority command-running gaps. The allow-list policy, the shim shape,
the `--argv` handshake and the test structure are unchanged from v1.

I started from v1's `patch.diff` applied to the worktree, then edited in place. The hook
(`template/.claude/hooks/builder_guard.py`) is a `.claude/*` sensitive path Claude Code
refuses to Edit/Write/`cp` in a headless session, so — as the brief says v1 did — I wrote
the final hook to a scratch file (`.cache/pdca-898/draft/`, gitignored), built a `diff -u`
hunk against the worktree copy and `git apply`-ed it; `patch.diff` is then a plain
`git diff`. I verified `patch.diff` applies clean on a fresh `a36826c` checkout
(`git apply --check` OK).

## The two C5-gating bypasses (guarded pushes created `main` / `master`)

1. **Abbreviated config section-rename** (`builder_guard.py` section-op detection,
   `_git_config_reason`). git accepts any unambiguous abbreviation of `--rename-section`
   (`--rename-sect`, `--ren`), which fell through to ordinary key handling and was read as
   "set key `staging` = value `remote.origin`" (harmless) while git actually renamed
   `staging` → `remote.origin`, planting a push refspec. Fix: match the section ops with
   `_long_prefix(arg, "rename-section", "remove-section")` (the same abbreviation helper the
   hook already uses), so `_section_reason` then judges BOTH names and blocks the `remote.*`
   target. Verified: `git config --rename-sect staging remote.origin` and `--ren …` now exit 2.

2. **`GIT_CONFIG_GLOBAL=<file>` under the `--argv` shim** (`argv_reason` +
   `_git_config_files_reason`). `--command` blocks the inline env var (the brief's table),
   but `--argv` only copied `GIT_CONFIG_*` *parameters*, not the config-FILE pointers, so a
   file with `remote.origin.push=HEAD:master` redirected a bare `git push` to `master`.
   I did **not** blanket-block `GIT_CONFIG_GLOBAL` in argv mode — that rejects the common,
   benign `GIT_CONFIG_GLOBAL=/dev/null` isolation idiom (the project's own
   `test_waves_quoted_paths.py:29` uses it), a false block on every git call. Instead the
   shim reads the file's KEYS with the real git (`git config --file <path> --includes
   --list`) and runs each through the existing `_config_key_reason`: `/dev/null` and a
   missing file list nothing → pass; a file that sets `remote.*` / a command-running key →
   block. `--includes` follows `[include]` directives the way git does, and an `include.*`
   key is itself blocked, so a redirect cannot hide behind an include. Only judged for a
   `git` call (the gh shim sets no real-git pointer).

## The other reproduced bypasses (adversary + code-review, impl)

3. **A leaf could shrink the protected list.** `_is_protected` read
   `$PDCA_PROTECTED_BRANCHES` and a non-empty value *replaced* the built-ins, so
   `PDCA_PROTECTED_BRANCHES=x git push origin HEAD:main` passed. Two defenses:
   the hook now ALWAYS unions `main,master,release/*` with the variable (the variable only
   *widens*), which covers the hook and the shim and the claude native path; and
   `guard.shim_env` bakes the driver's computed value into the `git` shim inline
   (`PDCA_PROTECTED_BRANCHES=<value> …`, beside `PDCA_GUARD_REAL_GIT`), so a leaf's shell
   override loses for the shim path too — belt and suspenders. `leaves.py` now sets the
   variable in `env` BEFORE `guard.shim_env` so the shim can read it to bake.

4. **`env -S'…'` / `--split-string='…'` with the value attached.** `_scan_reason` split
   each word on spaces but tested the basename of `-Sgh`, not `gh`. Fix: strip a leading
   flag prefix (`-X` or `--name=`) before the basename check (`_FLAG_PREFIX`), so `-Sgh`
   and `--split-string=gh` are judged. Detection-only — never removes an existing block.

5. **A shell reading from a pipe / process substitution / stdin device.** `_shell_reason`
   blocked only `-`, a missing script, or a bare variable. Now a script word that is a
   process substitution (`subst`, e.g. `bash <(echo 'gh pr merge 5')`) or one of
   `/dev/stdin` / `/dev/fd/0` / `/proc/self/fd/0` is blocked — the hook cannot see what
   those feed the shell.

6. **Command-running / enabling config keys the block-list missed.** Added to
   `_CONFIG_BLOCKED`: `protocol.*` (the `ext::` / `fd::` enabler — confirmed git default-
   denies the transport, so blocking the enabler closes it), `gpg.*.defaultkeycommand`,
   `man.*`, `browser.*`, `submodule.*.update`, `submodule.*.command`, `trailer.*.command`,
   `trailer.*.cmd`, `interactive.difffilter`; added `GIT_ALLOW_PROTOCOL` and
   `GIT_PROXY_COMMAND` to `_GIT_ENV_BLOCKED`. `git clone` carries its OWN `-c` / `--config`
   (not the global `-c` before the verb) — `_clone_config_reason` now judges those keys.
   `declare -x` / `typeset` / `local` are judged like `export` (`_EXPORTERS`), so
   `declare -x GIT_SSH_COMMAND=… ; git …` is caught at the declare.

7. **`--repo` decoy fooled the local-remote exemption.** `_push_remote` returned the
   `--repo` value, but git pushes to the POSITIONAL `<repository>` when both are given
   (confirmed: `git push --repo=B origin …` lands on `origin`). So `--repo=/tmp/x origin
   HEAD:main` was exempted as "local" while the real push went to the host. Fix:
   `_push_remote` skips `--repo`'s value and returns the first positional; `--repo` then
   also trips the push grammar's unknown-flag block.

8. **`git subtree -P d push …` not judged as a push.** The subcommand is not the first
   positional (git reads `-P <prefix>` before it). `_subtree_push_args` skips subtree's
   value options to find the real subcommand, so `subtree push` (with options before it)
   routes to `_push_reason`.

9. **Docs that still named only the `gh` shim / the old three spellings:**
   `template/CLAUDE.md.jinja`, `template/docs/INTEGRATION.md.jinja` (×3),
   `template/pdca.toml.jinja` (×4), `template/PCDA/quality-cycle/08-glossary.md` — updated
   to the `gh` + `git` allow-lists. (These were outside v1's Supersedes list but contradict
   the hook; the adversary flagged them.)

## Deliberately NOT changed (deferred to the human, or a documented limit)

- **`gh`'s own credential-helper push is blocked** (`git -c credential.helper=… push`).
  This fails CLOSED (a false block, never a false allow), and `credential.*` is on the
  brief's list. `template/AGENTS.md.jinja` already tells the leaf to `git push` first, then
  `gh pr create --draft`; the driver's own publish pushes deterministically before drafting.
  Narrowing the rule to gh's exact form is a judgement call left for the human.
- **`remote.*` config on a fixture remote** (`test_merge_third_remote.py:220` under a codex
  shim), **substitution in a commit/PR body**, **`gh pr comment` on merge-bot hosts**,
  **`setsid` / `source` / `find -exec`** — all deferred-findings.json items: rule decisions
  for the brief author, not reproduced false *allows* of a protected push. Left as the
  brief's stated limits.
- **The dead `_Command.piped_from` field** (code-review minor): removing it touches the
  lexer, which is the riskiest code; it is inert, so I left it rather than risk the
  tokeniser for a cosmetic cleanup.

## Cost of the chosen fixes (so the human can weigh them)

- The config-file judging (#2) adds ONE `git config --file … --list` subprocess per git
  call **only when** `GIT_CONFIG_GLOBAL/SYSTEM/CONFIG` is set (rare; the driver sets none).
  A normal git call under the shim pays nothing extra.
- Judging `protocol.*` / `submodule.*` / … config (#6) can false-block a leaf that
  legitimately sets one of those keys — fail-closed, and non-push git is a block-list the
  brief chose. No driver test sets these through the hook (only `test_guard_shim` and
  `test_driver_slice.BuilderGuard` drive the hook; neither uses them).
- Net diff vs v1 is ~+120 lines in the hook (new helpers + constants), not a rewrite.

## Verification

- **C4 gate, the project's own runner** (`engine/scripts/run-verify.sh`, via
  `PDCA_BUNDLE` / `PDCA_WORKTREE`): `PDCA-EVIDENCE: C4 PASS — red without the fix, green
  with it`. Green leg: `Ran 24 tests … OK`. Red leg (production hunks reverted, test kept):
  `FAILED (failures=123, errors=1)` — every new block cell fails under the old hook, and
  the shim cells' pushes land because the reverted `guard.py` writes no `git` shim. The
  worktree was restored byte-equal to the full patch afterwards (checked).
- **Offline driver suite** (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`): `Ran 2973 tests … OK (skipped=2)`, including the regression guards
  `test_driver_slice.BuilderGuard` and `test_publish_slice.PublisherGuard`.
- **Root render + update-compat suite** (`python3 -m unittest discover -s tests`, venv
  copier 9.x): `Ran 52 tests … OK` — the template doc edits render through copier cleanly.
- **Docs**: `lint_docs: OK`; `render_site: 70 pages, link audit OK`.
- **Commit-readiness**: the target ships no formatter / `.pre-commit-config.yaml`;
  `git diff --check` clean; every changed `.py` compiles (AST-parsed).

## Refute the test (forced)

- **(a) Genuine red? Yes.** `run-verify.sh` reverted the production hunks (hook, guard.py,
  leaves.py) and kept the test: 123 subtest failures + 1 error across `CommandMode`,
  `ShimEnv` and the protected-list cells. The new bypass cells (`--rename-sect`,
  `subtree -P … push`, `env -S'…'`, `bash <(…)`, the config-file redirect, the `--repo`
  decoy, the shrink) each PASS the command on the old hook / land the ref with no `git`
  shim, so each assertion flips red. No network (the fixture's `origin` is an scp URL served
  by a fake `ssh` that writes a local bare repo and leaves a mark).
- **(b) Production path? Yes.** Every cell runs the real
  `template/.claude/hooks/builder_guard.py` as a subprocess, the real `guard.shim_env`'s
  written shims, and the real `leaves.do_build`. The config-file cell runs a real
  `git config --file` read; the push cells run the real `git` binary against the fixture.
  Nothing is mocked or re-implemented.
- **(c) Fixture includes the fault? Yes.** The config-file cell installs an actual global
  config with `remote.origin.push=HEAD:master` and proves the shim blocks it while a
  positive control (`GIT_CONFIG_GLOBAL=/dev/null`) still pushes a feature branch. The
  `--repo` cell names a real local decoy path and a real (non-local) positional origin. The
  shrink cell sets `PDCA_PROTECTED_BRANCHES=throwaway` in the leaf's shell and a baked
  non-built-in branch (`staging`), proving the leaf cannot unprotect it.

No external dependency was missing (`gh` 2.103.3 and git 2.53.0 are installed; the test
uses a fake `gh` on `PATH`), so there is no NEEDS-HUMAN dependency item.
