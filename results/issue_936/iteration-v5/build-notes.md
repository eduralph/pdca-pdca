# Build notes — #936 claude-check-leaf-always-runs-under-seeded-policy (iteration 5)

Build base: the wave base in the lane worktree, `f4df6fb` (`main` + accepted #934 + #935).
Every `path:line` below is on that tree with this patch applied. The brief's line numbers
are `main`'s, so they have shifted.

This round starts from iteration 4's patch (it applied cleanly to `f4df6fb`) and fixes only
the four items in the round-4 sign-off. Nothing else in the design changed: no new launcher,
no shell-parser change. Against iteration 4 (measured with a scratch git index holding the
iteration-4 tree): `leaves.py` +48 −22, tests +22 −1, `docs/05-check.md` +41 −18,
`docs/11-troubleshooting.md` +2 −1.

## The four sign-off items, one by one

### 1. Docs: the nvm example dropped the flow's `PATH`

`docs/05-check.md:912-922`. The example now prepends the nvm directory and keeps the flow's
`PATH` behind it:

```toml
argv = ["env", "-S", "PATH=/home/you/.nvm/versions/node/v22/bin:${PATH} claude -p"]
```

and says why: a `PATH` written out in full drops the directory that puts the working `bwrap`
first (point 3 of the same section, `docs/05-check.md:1009-1028`).

Checked on this host, with a stand-in `claude` script in a scratch dir that prints its
arguments and `PATH`, and an extra directory put in front of `/usr/bin` to play the bwrap
link dir:
- uutils `env` 0.10.0 (`/usr/bin/env` here) and GNU `env` (`/usr/bin/gnuenv`) both expand
  `${PATH}` inside `-S`, put the nvm dir first, keep the rest in order (the extra dir still
  before `/usr/bin`), find the stand-in through the new `PATH`, and pass the appended
  `--setting-sources project` on to it.
- `_claude_check_leaf` reads that exact argv as Claude Code with no refusal.

I dropped the old "name the CLI by its full path" alternative instead of fixing it. A full
path puts nothing on `PATH`, so it only works for a CLI that needs nothing else from there;
an npm install run through `#!/usr/bin/env node` needs nvm's `node`. I did not test every
install method, so I left it out rather than state when it works.

### 2. T5: a trailing no-value switch (`--continue`) was refused

Root cause: `_CLAUDE_NO_VALUE` held only some of Claude Code's no-value flags, and any
option not in it is taken to await a value. `claude -p --continue` (no model, no effort,
nothing the harness puts after argv) therefore ended on an "awaiting" option and was refused.

What the CLI actually does (read out of the 2.1.332 binary, the chunk holding `tde`):
- `vHs()` applies `Y_("--setting-sources")`, an early scan of `process.argv` that keeps the
  last `--setting-sources` and stops at `--`.
- That scan skips the word after a flag only when the flag is in its value set `a` (90
  entries; the variadic ones, set `Oot`, also skip further words that do not start with
  `-`), or in its optional-value set `l` (14 entries) and the next word does not start with
  `-`. Any other flag, known or not, skips nothing.

Fix (`template/src/pdca_harness/leaves.py:3856-3873`): `_CLAUDE_NO_VALUE` now lists every flag
`claude --help` shows with no value or an optional value, except `--restricted`, which is
refused on its own. The check at `leaves.py:4443` is unchanged: the logic was right, its data
was short. Checked by script, not by eye: I parsed `claude --help` and the four sets out of
the binary.
- help no-value flags minus mine = `{--restricted}`;
- help optional-value flags = my optional-value flags;
- mine ∩ the CLI's value set `a` = ∅;
- my optional-value flags ⊆ `l`; my no-value flags ⊆ the CLI's own boolean sets.

An unlisted option is still taken to await a value (fail closed). Rejected alternative: list
the flags that DO take a value (the CLI's set `a`, 90 entries, about the same size as the
42 now listed) and treat every other option as safe. That would match the 2.1.332 scan
exactly and also stop the false refusals below, but a value-taking flag added by a newer CLI
would then be read as safe, and its value would swallow the harness's flag: fail open on an
upgrade. The deciding reason is the direction of failure, not size.

Still refused (fail closed, named in docs 05 at `docs/05-check.md:892-893`): a group of short
flags (`-pc`), and hidden flags the help does not list (`--remote`, `--rc`, `--init-only`, …).
Reading groups letter by letter would be about 4 lines in `_awaits_value`; not done, since
the sign-off asked for the minimum and nobody reported a group.

Tests (`template/tests/test_driver_slice.py`), each run at both Check sites:
- confined rows `--continue` (family claude, `:2322`), `-c` (no family, `:2324`) and
  `--resume`, an optional value (`:2325`);
- a refused row `--not-a-claude-flag` (`:2228-2230`) pinning the fail-closed default. This
  one passes on iteration 4 too; it guards the rule, it is not red evidence.

### 3. C5: a launcher that loads an env file could set `CLAUDE_CODE_RESTRICTED` unseen

Which launcher options load variables from a file, checked here:
- `node` / `nodejs` `--env-file` and `--env-file-if-exists`, both the `=value` and the
  next-word form (node v22.22.1: all four put `CLAUDE_CODE_RESTRICTED=1` from a file into the
  process, and a child it spawns inherits it);
- `env -f` / `--file`: the uutils `env` that is `/usr/bin/env` on this host has it, and
  `-f x`, `--file=x`, `--file x`, `-fx`, `-if x` and `-f` inside an `env -S` string all load
  the file. GNU `env` has no such option (it errors and runs nothing), so refusing it there
  costs nothing. This is the "and similar" of the sign-off: same hole, launcher the harness
  already reads.
- `bun --env-file` (from bun's docs; bun is not installed here).
- Not a way in: `NODE_OPTIONS` (so `npm --node-options`) rejects it ("node: --env-file= is
  not allowed in NODE_OPTIONS", checked).

Code:
- `_Launcher.env_files` (`leaves.py:3761`), filled for `env` (`:3790-3792`), `bun`
  (`:3824-3825`), `node` / `nodejs` (`:3781-3783`, `:3827-3828`). Each option is also added
  to `takes_value`, so its file is read as its value, not as the command. Before this,
  `env -f x.env claude -p` read `x.env` as the command: no family, not detected, unseeded;
  family claude, "confined".
- `_Launch.loaded` (`:4243`), recorded in `_launch` next to `moved` (`:4290-4291`) and passed
  on every return (`:4276`, `:4278`, `:4296`, `:4305`, `:4320`, `:4323`).
- `_claude_check_leaf` refuses right after `blocked` (`:4401-4405`), naming the option.

Tests: refused rows (`test_driver_slice.py:2263-2274`) for `node --env-file=` under family
claude, `node --env-file-if-exists FILE`, `env -f FILE` and `bun --env-file=` with no family.

Not handled, on purpose:
- `bunx --env-file`: I could not confirm bunx takes it.
- An automatic `.env` in the working directory (bun, yarn): the leaf's working directory is a
  fresh temp dir holding only `patch.diff`, `brief.md`, `check-gates.json`, the gate logs
  and `.claude/` (`leaves.py:73`, `:4873-4882`, `:5309-5314`).
- Node preloads (`--require`, `--import`) run code that could set the variable. That is code,
  not a file of variables, the same class as a wrapper script; docs 05 now says so
  (`docs/05-check.md:971-973`).

### 4. Docs: name the forms the reader does not see

`docs/05-check.md:949-977`. The trust-boundary paragraph now lists them: launchers it does
not know (`ionice`, `taskset`, `flock`, `systemd-run`, `uv run`, `script`), a script of your
own or code that starts the CLI (`node -e`), a shell function, a named `coproc`, and a
command whose name is known only at run time. Then it says plainly: such a leaf without
`family = "claude"` runs unseeded, with no policy and no flag, as every claude Check leaf ran
before #936. The "name only known when it runs" sentence moved here from the paragraph above
so it is not said twice.

Checked with `_claude_check_leaf`, no family: every listed form returns "not Claude Code".
An unnamed `coproc { claude -p; }` IS seen (and refused), which is why the docs say "a named
`coproc`". No parser or launcher-list change.

docs 11 (`docs/11-troubleshooting.md:168-169`) gains the env-file reason in its list of what
the error log can name. The `template/pdca.toml.jinja` comment only gives examples and points
at docs 05, so I left it.

## Refuting my own test

- **(a) Genuine red?** Yes.
  - C4 wrapper (`engine/scripts/run-verify.sh`, under `timeout`, on the final patch): green
    leg `Ran 117 tests … OK`; red leg (production hunks reverted) `Ran 117 tests … FAILED
    (failures=168, errors=1)`; `PDCA-EVIDENCE: C4 PASS`. Log: `results/issue_936/.c4-local.log`.
    Round 4 had 152 failures; the 8 new rows add 16 (each runs at both sites).
  - Against iteration 4's code (new test rows in, round-5 code not yet written): 14
    sub-failures, the 7 new rows at both sites. The `--continue` rows failed with "0 != 1"
    spawns (refused), the env-file rows with "the leaf was spawned".
  - Mutations, file restored after each, every one red on the row written for it, at both
    sites: drop `-c`/`--continue` → the two trailing-switch rows; drop `-r`/`--resume` → the
    `--resume` row; no env-file set on `node` → both node rows; `--env-file-if-exists` not
    read → its row; no env-file set on `env` → the `env -f` row; `-f` not taking a value →
    the `env -f` row; no env-file set on `bun` → the bun row; the `loaded` refusal removed →
    all four env-file rows; unknown options read as no-value → the `--not-a-claude-flag` row.
- **(b) Production path?** Yes. Every row goes through the real `_run_review_sandboxed` and
  `_run_advisory_sandboxed`, the real `_read_check_leaf` → `_claude_check_leaf` → `_launch`,
  the real seed and the real `_invoke`. Only `progress.run_with_heartbeat` (the process start)
  is replaced (`_check_site`, `test_driver_slice.py:599-637`).
- **(c) Fixture includes the fault?** Yes. The argv rows are the exact failing shapes: a
  trailing `--continue` with nothing after it, `node --env-file=…`, `env -f FILE`. The harness
  refuses on the option and never reads the file, so the test needs no file on disk. That
  node and uutils `env` really load such a file and pass the variable on was checked on this
  host outside the test (item 3).

## Other runs

- T3 (`engine/scripts/run-suite.sh`, under `timeout`): root suite `Ran 52 tests … OK`,
  driver suite `Ran 2991 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root suite OK, driver suite
  OK` (log: `results/issue_936/.t3-local.log`). Run on the final tree.
- T2 (`engine/scripts/run-docs-check.sh`, on the final docs): `lint_docs: OK`, 70 pages
  rendered, link audit OK (log: `results/issue_936/.t2-local.log`).
- Host CI parity (`engine/scripts/run-host-ci.sh`, from the worktree): lint clean, render and
  link audit clean. The target's own docs CI checkers: `docs_links: 632 relative links in 76
  Markdown files, 0 broken`, `adr_index: 14 ADRs, 0 problems`, checker tests `Ran 6 … OK`.
- Commit-readiness: `git diff --check` clean; no added Python line over 100 characters. The
  target has no active git hooks, no pre-commit config and no linter or formatter config, and
  ruff / pyflakes / black are not installed here; the three changed Python files compile.
- `results/issue_936/test_driver_slice.py` is the final test file, byte-for-byte.

## Decisions a human should check

1. **Optional-value flags that move the session are now accepted at the end of argv**:
   `--worktree`, `--cloud`, `--teleport`, `--remote-control`, and no-value `--bg`,
   `--desktop`. They were already accepted anywhere else in argv in round 4; this round only
   stops refusing them in last place, because their syntax cannot swallow the flag. Whether
   a Check leaf should be allowed them at all is a separate question nobody raised.
2. **`env -f` counts**, though the sign-off named Node: the uutils `env` on this host loads a
   file of variables with it.
3. Still open from round 4's code review, not in the sign-off list, so not touched: a NUL in
   an operator `denyRead` path is still carried into the seed; `_NOT_CLAUDE` is just
   `_Confinement()` under a second name.

## BLOCKING live check — still to do, for sign-off

It needs a live Claude Code session under the vendor sandbox, which only a human runs. The
steps are in `results/issue_936/MANUAL-VERIFICATION.md` (Verdict left blank), carried from
round 4 with this round's host facts. Nothing in the steps changes this round.

Dry run at Do this round, model start replaced by a print, temp files in the worktree: the
same as round 4. One `--setting-sources project` in `['claude', '-p', '--permission-mode',
'acceptEdits', '--allowedTools', 'Read,Bash,Grep,Glob', '--setting-sources', 'project',
'--output-format', 'stream-json', '--verbose']`; seed `enabled: True`,
`allowUnsandboxedCommands: False`, `failIfUnavailable: True`; no `network` or
`excludedCommands` key.

Host facts, re-measured: `/usr/bin/bwrap` is first on `PATH` and fails the nested-userns
probe (rc 1); `/usr/local/lib/crpdca/bwrap` passes it (rc 0);
`kernel.apparmor_restrict_unprivileged_userns = 1`; Claude Code 2.1.332;
`CLAUDE_CODE_RESTRICTED` unset in this session.

No `NEEDS-HUMAN external dependency:` marker: Plan named this host dependency in `External
dependencies`, and the working bwrap is present.

## Warning for THIS instance (pdca-pdca)

Root `pdca.toml` runs two claude Check advisories with no exemption, `adversary` and
`code-review` (`[[leaves.advisory]]`, family `claude`). `[leaves.sandbox]` holds only
`network_access = true` for codex. Once this lands, both advisories are always seeded with
`failIfUnavailable`. On this host they **refuse to start (a `sandbox-empty` placeholder and a
§6 item) unless the flow's `PATH` has a working bwrap first**, for example a symlink to
`/usr/local/lib/crpdca/bwrap` in a directory before `/usr/bin`.

They are also **refused before spawn if the flow runs with `CLAUDE_CODE_RESTRICTED` set**
(it is not set in this session). None of the round-5 refusals applies to them: I read both
argv, models and efforts from the root `pdca.toml` through `_read_check_leaf` and got
"Claude Code, no refusal" for each. The codex reviewer is read as before: not Claude Code,
no seed, no flag.

## Housekeeping

- Scratch files live in the worktree's untracked `.scratch-936/` (test env file, stand-in
  `claude`, temp dirs, a scratch git index). It is not in the patch.
- One slip: on the first T2 run I sent the wrapper's output to `/tmp/t2-936.log`, outside the
  roots the harness gave me. It holds only that log; the final T2 log is in the bundle. I did
  not delete it (cleanup is the harness's).
