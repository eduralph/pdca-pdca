# Build notes — #936 claude-check-leaf-always-runs-under-seeded-policy (iteration 2)

Build base: the wave base in the lane worktree, `f4df6fb` (`main` + accepted #934 + #935).
Every `path:line` below is on that tree with this patch applied. The brief's line numbers
are `main`'s, so they have shifted (#934 and #935 added about 650 lines to `leaves.py`).

This round keeps iteration 1's design (always seed, force the built-in flag, refuse
instead of the ambient fallback, carry the operator's read denies, `other` as a built-in)
and fixes every implementation-level finding in the carry-forward. The detection code was
rewritten rather than patched, because three of the findings (shell `-c`, working
directory, `npm --`) were the same gap: the old walker only answered "is the CLI the
command", not "where does it start" and "which words reach it".

## Carry-forward findings, one by one

1. **C5: a launcher can change where Claude looks for the seed.** `_launch`
   (`template/src/pdca_harness/leaves.py:3990`) now reports `moved`, the launcher option
   that starts the command in another directory, and `_claude_check_leaf` (`:4083`) refuses
   such a leaf (`:4107-4110`). The options are data in `_LAUNCHERS` (`:3777`), field
   `moves`: `env -C/--chdir`, `sudo -D/--chdir/-R/--chroot/-i/--login`, `npx`/`npm`
   `-w/--workspace/--workspaces` (`_NPM_MOVES`, `:3770`), `pnpm -C/--dir/-F/--filter/-r/
   --recursive/-w/--workspace-root`, `yarn --cwd`, `bun --cwd`. A long option abbreviated
   the way getopt allows (`env --ch=/x`) is read as the option it abbreviates, preferring
   a moving one when ambiguous (`_option`, `:3956`, lines `:3968-3970`).
2. **C5: two `--setting-sources project` when argv already had one.** `_Confinement.scoped`
   (`:4076`, set at `:4120-4121`) is true when the words the CLI gets already carry the
   flag; `_settings_scope_argv` then adds none (`:4199`). The test now records the command
   line at the subprocess boundary: `_check_site`
   (`template/tests/test_driver_slice.py:594`) replaces only `progress.run_with_heartbeat`,
   so the real `_invoke` (`leaves.py:631-675`) assembles argv + role + model + sandbox +
   stream flags, and `_assert_seeds_the_deny_and_no_grant` checks exactly one
   `--setting-sources project` in that final list, at both sites.
3. **Shell `-c` drops the flag but was reported as confined.** POSIX shells (`sh`, `ash`,
   `bash`, `dash`, `ksh`, `mksh`, `yash`, `zsh`: `_POSIX_SHELL`, `:3773`) and `fish`
   (`:3816`) are launchers now. A `-c` command line (also clustered, `-lc`, and after
   `-o opt` / `+o opt`) is read with `_shell_commands` (`:3917`: shlex with shell
   operators, redirections and their targets dropped, assignments, reserved words and
   `exec`/`command`/`builtin` skipped by `_shell_command`, `:3896`). Words appended to argv
   never reach what it runs (they become `$0`, `$1`, …), so: under `family = "claude"` any
   shell `-c` is refused, whatever is inside; under no family / `generic` / `other` /
   own names, it is refused when Claude Code is in command position in any of its commands
   (`_runs_claude`, `:3946`), and runs as before otherwise. pnpm's `-c` / `--shell-mode`
   is the same case (`:3802-3807`). Docs 05 now tells nvm users to name the CLI's full path
   or set `PATH` with `env` instead (`docs/05-check.md:883-890`).
4. **`env -S` split with shlex, but `env` has its own escapes.** `_env_split` (`:3839`) is a
   port of GNU coreutils' `build_argv` rules: `\_` breaks words outside double quotes and is
   a space inside, `\c` ends the string, `#` opening a word is a comment, `${NAME}` expands
   from the environment the leaf inherits, single quotes keep all but `\\` and `\'`, and a
   string `env` would refuse raises ValueError (then read on blanks, since `env` would run
   nothing). Checked against the real `env` on this host (uutils coreutils 0.10.0) on five
   strings with escapes, quotes, `\c`, a comment and `${HOME}`: identical except one case
   uutils reads differently from GNU, an unset `${VAR}` standing alone (uutils gives an
   empty word, GNU none). That case runs no command GNU's reading would not, so it cannot
   turn a refusal into a spawn; the docstring says so. A `${NAME}` whose value holds `-S`
   again would re-split forever, so the splits are capped (`:4030-4034`, fail closed).
5. **False refusal of `npm exec <pkg> -- -p`; launchers without test rows.** npm reads
   every word up to a `--` as its own, wherever the `--` sits, so the `--` after the
   package now counts and only the words after it are the CLI's (`:4012-4018`; that also
   stops an npm-eaten `--setting-sources project` from setting `scoped`). New `confined`
   rows: `pnpm dlx`, `bunx`, `bun x`, `yarn dlx`, `npm exec <pkg> -- -p`.
6. **The symlink half of the `allowRead` rule was untested.** New entry `~/keys/pub` with
   `~/keys` a real symlink to `~/.ssh` and the operator denying `~`
   (`test_driver_slice.py:2286-2294`, assertion `:2323`). `os.path.normpath` alone leaves
   it at `~/keys/pub`, so only following the link drops it (mutation check below).
7. **Code review: one decision instead of two calls; deny order.** Each site reads the leaf
   once (`confine = _claude_check_leaf(...)`, `leaves.py:4551`, `:4978`) and passes it to
   both `_seed_sandbox_settings` (`:4205`) and `_sandbox_argv` (`:4132`, `:4579`, `:4995`),
   so "seeded ⇒ the flag" follows from one value. `_carry_operator_denies` keeps the
   harness's rules first and appends the operator's (`:3725`) instead of re-sorting.

Robustness bits added on the way: `_launch` turns every argv word into a string and
accepts `None` (`:4006`), and `_claude_check_leaf` does the same for the family's flag
lists (`:4114-4116`). Both run before the existing `try`, and no caller of the two Check
sites catches anything, so a TOML value of the wrong type must not crash the Check.

## Unchanged from iteration 1 (still in the patch)

Always-seeded claude Check leaves (`leaves.py:4355-4368`), the refusal on a failed seed
(`:4411-4418`), `_refuse_unspawned` writing a settled `_FAIL_STARTUP` log (`:4501`), the
`_FAIL_STARTUP` prose (`:4723-4731`), the operator-deny carry-over (`:3600-3726`), `other`
as a built-in (`families.py:140`), docs 05/09/11 and the template comment. The four-label
status table in `assemble` is untouched.

## Decisions a human should check

1. **Every shell `-c` under `family = "claude"` is refused**, even one whose string forwards
   `"$@"`. With no explicit `$0` after the string, the first appended word (`--agent` or
   `--setting-sources`) becomes `$0` and is lost, so "forwards `"$@"`" alone would still
   be wrong. Checking for both the `"$@"` and an explicit `$0` would be about 20 more lines
   for a pattern that has a direct replacement (a plain argv). Fails closed; costs only
   usability.
2. **`env -S` is read with `env`'s own rules, not `shlex`**, although the brief's Detection
   line says "split with `shlex`". The iteration-1 review showed `shlex` reads `\_` as `_`
   where `env` breaks the word there, so a `--settings` could hide from the check. Reading
   it as `env` does is what that line was after (find the command `env` will run); the
   literal wording would keep the hole.
3. **Some cwd-moving options are refused without being verified offline**: `pnpm --dir`
   with `dlx`, `npx -w`, `pnpm -c` shell mode (whether pnpm joins appended words into the
   shell string). All fail closed, so a wrong guess costs a refusal, never an unconfined
   leaf. Nothing here was run against real pnpm/yarn/bun (none is installed).
4. **`run` verbs dropped.** `npm run`, `pnpm run`, `yarn run`, `bun run` run package.json
   scripts; the leaf's temp cwd has no package.json, so they cannot launch anything there.
   Under `family = "claude"` an `npm` without `--` is still refused (npm would eat the flag).
5. **Detection is still an allow-list of launchers** (the deferred finding about
   `ionice`, `flock`, `systemd-run`, `mise exec`, `direnv exec`). Under no family such a
   leaf runs as before, unseeded. Docs 05's trust-boundary paragraph now says so
   (`docs/05-check.md:910-922`). I did not add a stderr warning for a generic-profile leaf
   with `claude` in a non-command word: the deferred list leaves that call to you.
6. Carried from iteration 1: `[families.claude] settings_scope_argv` overrides are forced
   to the built-in flag, not refused; only `codex` and `gemini` are taken at their word;
   no render-time test for `other` (the patch renders nothing new; the reviewer confirmed
   a `copier update` keeps an existing `[families.other]`); the operator-deny carry-over
   is on the Check seed only, not the plan seed; `doctor._sandbox_expected`
   (`doctor.py:174`) still expects bwrap/socat only with an exemption (#917's doctor rows).

## Rejected alternatives (with the cost)

- **Cwd gap: pass the seed with `--settings <seed>` so its location does not matter.**
  Rejected. `--settings` is the flag criterion (a) and `_settings_flags` treat as an escape,
  and a moved cwd would still load that other directory's `.claude/settings.json` beside
  it, since array settings concatenate. Refusing costs one `moves` set per launcher entry
  plus 4 lines in `_claude_check_leaf`.
- **`env -S`: refuse any `-S` string holding a backslash** (the reviewer's cheaper option,
  about 3 lines). Rejected. Under no family a refusal needs the CLI detected first, so a
  backslash-bearing `-S` string that runs some other CLI would be refused, or a claude one
  missed. The port is about 55 lines and makes the reading exact.
- **Duplicate flag: strip the leaf's own `--setting-sources project`.** Rejected. The
  leaf's flag can sit inside an `env -S` string, which would have to be rewritten. Skipping
  the harness's own is one line (`:4199`).
- **Shell `-c` read like iteration 1 read `npx -c`** (shlex-split the string, check its
  first word). Rejected. `bash -lc 'source ~/.nvm/nvm.sh && claude -p'`, the common nvm
  form, has `source` as its first word, so it would be missed under no family.

## Refuting my own test

- **(a) Genuine red?** Yes. `engine/scripts/run-verify.sh` (the C4 runner) reverts the
  production hunks and re-runs `template/tests/test_driver_slice.py`: green leg `Ran 116
  tests … OK`; red leg `Ran 116 tests … FAILED (failures=96)`, no load failure →
  `PDCA-EVIDENCE: C4 PASS`. Log: `results/issue_936/.c4-local.log`. In the main refusal
  test all 42 `refused` and 34 `confined` sub-cases are red on the base; the 22
  `unchanged` sub-cases pin "no change" and are green on both legs, as is
  `test_a_stub_check_leaf_never_reaches_the_seed` (a guard). Each new behaviour was also
  broken on purpose, one at a time, and the matching rows went red:
  allowRead symlinks not followed → the operator-deny test fails (only the `~/keys/pub`
  assertion can catch that); harness flag always appended → the two "already in the argv"
  rows; no cwd check → 14 sub-cases; shells not launchers → 8; `env -S` back to shlex → 4;
  npm always eating the flag → the 2 `npm exec <pkg> -- -p` rows. Run against iteration 1's
  `leaves.py`, the new test fails 36 sub-cases: every row the reviewers asked for.
- **(b) Production path?** Yes. The tests drive the real `_run_review_sandboxed` and
  `_run_advisory_sandboxed`; the refusal test and the seed-failure test now go through the
  real `_invoke` too, with only `progress.run_with_heartbeat` (the process start) replaced,
  and read the seed from the cwd that command would start in. Detection is exercised
  through the sites, never by calling `_launch` directly. Only pre-existing API is
  imported (C4's red leg loads the module with no error).
- **(c) Fixture includes the fault?** Yes. The refused rows put the real argv shapes on the
  leaf (`bash -lc`, `env -C`, `env -S 'claude\_-p\_--settings\_/x'`, `npm exec` without
  `--`, …) and the real `[families.*]` tables; the seed-failure cases make the seed's own
  `write_text` raise `OSError(28)`; the allowRead case puts real symlinks on disk. The
  `unchanged` rows include the near misses (`codex exec -C ~/src/claude`,
  `sh -c 'echo claude > /tmp/x; my-reviewer'`, `bash -lc 'my-reviewer --flag'`).

Other runs: docs gate (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 70 pages
rendered, link audit OK. `git diff --check` clean. No new line over 100 columns in the
Python files. The target has no commit hooks, pre-commit config or Python formatter, and
its CI runs no Python linter (`.github/workflows/`), so there is nothing else to run before
commit. T3 (`engine/scripts/run-suite.sh`): root suite `Ran 52 tests … OK` (includes the
copier render), driver suite `Ran 2990 tests … OK (skipped=2)`; log
`results/issue_936/.t3-local.log`. `results/issue_936/.leaves.py.wip` is a scratch copy
of the patched `leaves.py` I restored from after each mutation check; it is not part of
the patch and can be ignored.

## BLOCKING live check — for sign-off

Not done: it needs a live Claude Code session under the vendor sandbox, which only a human
runs. The steps are in `results/issue_936/MANUAL-VERIFICATION.md` (Verdict left blank).
This round's step 3 drives the REAL advisory site and the real `_invoke`, swapping only the
process start, so the human checks the seed and command line the harness actually
produces. Dry-run at Do with no model started: it printed one `--setting-sources project`
and `enabled: True`, `allowUnsandboxedCommands: False`, `failIfUnavailable: True`, with no
grant. Host facts measured: `/usr/bin/bwrap` (first on PATH) fails the nested-userns probe
(rc 1); `/usr/local/lib/crpdca/bwrap` passes (rc 0);
`kernel.apparmor_restrict_unprivileged_userns = 1`; Claude Code 2.1.332.

No `NEEDS-HUMAN external dependency:` marker: Plan named this host dependency in
`External dependencies`, and the working bwrap is present.

## Warning for THIS instance (pdca-pdca)

Root `pdca.toml` runs two claude Check advisories with no exemption: `adversary`
(`pdca.toml:892-900`) and `code-review` (`pdca.toml:918-925`); `[leaves.sandbox]` holds only
`network_access = true` for codex (`pdca.toml:1142-1143`). Once this lands, both advisories
are always seeded with `failIfUnavailable`, so on this host they **refuse to start (a
`sandbox-empty` placeholder and a §6 item) unless the flow's PATH has a working bwrap
first**, for example a symlink to `/usr/local/lib/crpdca/bwrap` in a directory before
`/usr/bin`. The codex reviewer is unaffected. Both advisories' argv are plain `claude -p …`,
so none of the new launcher refusals applies to them.
