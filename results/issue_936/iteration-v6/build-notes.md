# Build notes — #936 claude-check-leaf-always-runs-under-seeded-policy (iteration 6)

Build base: the wave base in the lane worktree, `f4df6fb` (`main` + accepted #934 + #935).
Every `path:line` below is on that tree with this patch applied. The brief's line numbers
are `main`'s, so they have shifted.

This round starts from iteration 5's patch (it applied cleanly to `f4df6fb`) and makes the
five fixes in the round-5 sign-off. The design is unchanged. Against iteration 5 (measured
with a scratch git index holding the iteration-5 tree): `leaves.py` +247 −61, tests
+172 −26, `docs/05-check.md` +90 −46, `docs/11-troubleshooting.md` +21 −9,
`template/pdca.toml.jinja` +4 −3. Whole patch against the base: +2323 −165.

I went past the literal sign-off list in four places. Each is marked **[beyond the list]**
below with the reason, and gathered again under "Decisions a human should check".

## The five sign-off items

### 1. Any `CLAUDE_*` assignment on the command line is refused

- `_claude_check_leaf` refuses when any `NAME=value` that `env`, `env -S` or `sudo` sets
  (`launch.assigned`) has a name starting with `CLAUDE_`, whatever the value
  (`template/src/pdca_harness/leaves.py:4572-4577`, prefix at `:3900`). This replaces the
  one-name `_RESTRICTED_ENV` check on assignments. The inherited `CLAUDE_CODE_RESTRICTED`
  check is kept as before (`:4578-4581`).
- The match ignores case. Linux reads env names case-sensitively, but Windows does not, and
  `claude.exe` / `claude.cmd` are in `_CLAUDE_BINARIES` (`:3753`). Lowercase
  `claude_code_restricted=1` is refused too; it costs nothing real.
- The confined row "an empty `CLAUDE_CODE_RESTRICTED=`" moved to `refused`: the rule says any.
  The confined `env --split-string=` row used `CLAUDE_X=1` as its sample assignment; it now
  uses `LLM_LOG=1`.
- Why only the command line, not the environment: this very session inherits twelve
  `CLAUDE_*` variables from the Claude Code it runs in (`CLAUDE_CODE_SESSION_ID`,
  `CLAUDE_CODE_CHILD_SESSION`, …). Refusing inherited ones would refuse every leaf of a flow
  started inside Claude Code. An inherited `CLAUDE_CONFIG_DIR` is fine: the #935 deny is
  computed from the harness's own (`_claude_config_dirs`, `:3376-3382`). An inherited
  `CLAUDE_CODE_MANAGED_SETTINGS_PATH` is the machine's own policy, like
  `/etc/claude-code/managed-settings.json`, which the harness cannot refuse either.
- What I checked in the 2.1.332 binary: its own log text says
  `CLAUDE_CODE_MANAGED_SETTINGS_PATH` names "this machine's policy folder"; the binary has a
  registry of dozens of `CLAUDE_CODE_*` names, `CLAUDE_CODE_REMOTE_SETTINGS_PATH` among them;
  and `CLAUDE_CODE_REMOTE` / `_ENVIRONMENT_KIND` / `_REMOTE_ENVIRONMENT_TYPE` gate several
  code paths. I did not find the exact path where the four remote-session variables drop
  every settings file (the round-5 adversary's reading), so the code comment does not claim
  it; the docs only say the four are covered.
- `CLAUDECODE` (no underscore) is not covered by the `CLAUDE_` prefix. The binary reads it
  only for a telemetry flag (`setClaudecode`). I kept the human's rule as written.

Tests (`template/tests/test_driver_slice.py:2255-2286`): refused rows for
`CLAUDE_CODE_MANAGED_SETTINGS_PATH` via `env` and inside `env -S`, the four remote-session
variables, `sudo CLAUDE_CONFIG_DIR=…`, and the empty `CLAUDE_CODE_RESTRICTED=`.

### 2. `NODE_OPTIONS` with a preload or an env file is refused, set or inherited

- `_node_words` splits `NODE_OPTIONS` the way Node does (spaces, `"…"`, backslash inside
  quotes) and `_node_loads` finds `--require` / `-r`, `--import`, `--loader` /
  `--experimental-loader` or any `--env-file…`, reading `_` in a name as `-` as Node does
  (`leaves.py:4460-4493`, the option set at `:3792-3793`). `_set_for` lists each value the
  variable may have: every assignment on the command line, and the harness's environment,
  each read on its own (`:4324-4334`). The refusal is at `:4582-4587`.
- Checked on this host with node v22.22.1: `NODE_OPTIONS` with `--require=x`, `--import=x`,
  `-r x` and a quoted `"-r" "x"` all run the preload, and `--experimental-loader` registers
  its module. `--env-file`, `--env_file` and `--experimental-config-file` are rejected inside
  `NODE_OPTIONS` (Node refuses to start), so refusing them costs nothing; the sign-off asked
  for `--env-file*`.
- **[beyond the list] `BUN_OPTIONS` is refused outright, set or inherited**
  (`leaves.py:4588-4593`). The `claude` on this host is the native install, a 400 MB Bun
  binary (`~/.local/share/claude/versions/2.1.332`). I ran it with `--version` only:
  `NODE_OPTIONS="--require x.cjs"` did NOT run the preload, but `BUN_OPTIONS="--preload x.js"`
  (also `-r`, `--require=`, `--import`, and quoted forms) DID, and `BUN_OPTIONS="--cwd /tmp"`
  moved the process to `/tmp`. So for the default install `NODE_OPTIONS` is not the hole;
  `BUN_OPTIONS` is, and it moves the CLI as well. Refused outright rather than by option
  because Bun has several ways in (preload aliases, `--cwd`, a config file) and the variable
  is rarely set. `BUN_OPTIONS=--env-file=…` did not load the file in this test; it is
  refused all the same.
- **[beyond the list] Node preloads on the command line are refused too**: `node` /
  `nodejs` `-r`, `--require`, `--import`, `--loader`, `--experimental-loader`,
  `--experimental-config-file` (`_NODE_LOADS`, `:3792-3796`; the launcher field `env_files`
  became `loads`, `:3764`). Round 4 had documented these as "not read". Without this,
  `env NODE_OPTIONS=--require=x node cli.js` is refused while `node --require x cli.js`
  runs, the same preload. `--experimental-config-file` with `nodeOptions.require` runs the
  preload on node 22 (checked). Likewise `bun -r` / `--preload` / `--require` / `--import`
  (`:3858-3863`), and `bunx --env-file` / `--preload` (refused) and `--cwd` (moves),
  `:3855-3857`, which closes the round-5 adversary's low-priority `bunx` note. Bun is not
  installed here, so the `bun` / `bunx` options are from Bun's docs, not checked.

Tests: refused rows at `test_driver_slice.py:2287-2319` (`env NODE_OPTIONS=--require=…`, a
quoted `-r`, `--import=` inside `env -S`, `--env_file=`, `env BUN_OPTIONS=…`, `node
--require`, `node --import=`, `uv run --env-file`, `uv --directory`, and `bunx --env-file`
at `:2330-2331`); inherited rows at `:2521-2549` (`NODE_OPTIONS --import`, `BUN_OPTIONS`,
`UV_ENV_FILE`, `UV_WORKING_DIR` refused; a `NODE_OPTIONS` that loads nothing and a
`UV_ENV_FILE` with no `uv` spawned and seeded; all of them inherited at once leave a codex
leaf as before, `:2550-2556`).

### 3. `-w` / `--worktree`, `--teleport`, `--cloud` are refused

- Removed from `_CLAUDE_NO_VALUE` (`leaves.py:3921-3930`) and listed in `_CLAUDE_MOVES`
  (`:3912`). `_session_moves` (`:4452-4457`) finds them in every word the CLI is given,
  family-added flags included, in the `=` form too, and in any group of short flags holding
  `w` (`-pw`; commander reads `-pw` as `-p -w`). The refusal is at `:4612-4616`.
- The group rule over-refuses `-dw` or `-rw` (a debug filter or session id `w`): fail
  closed, and nobody writes those.
- Per `claude --help` (2.1.332): `-w` "Create a git worktree for this session", `--teleport`
  "Resume a teleport session", `--cloud` "Create a cloud session".
- Tests (`test_driver_slice.py:2335-2345`): trailing `--worktree`, `-w NAME`, `--teleport`,
  `--cloud=…`, `-pw`. Each row checks for the move message ("…, which may start"), because a
  trailing `--worktree` is now also caught by the older "awaits a value" rule; without that
  check the row would not pin this fix (found by mutation, below).

### 4. `[[ … ]]` in bash is a test, not a command line

- `_ShellLine.read` tracks `test`: an unquoted `[[` that leads its command opens a test
  that runs to its unquoted `]]` word, newlines included. Inside it `;`, `&`, `|`, `(`, `)`,
  `<`, `>` and a newline end no command, but `$(…)`, backticks, `<(…)`, quotes and `#`
  comments are read as before (`leaves.py:4082`, `:4091-4093`, `:4103`, `:4115`,
  `:4125-4129`).
- It applies only to shells where `[[` is a reserved word: `bash`, `ksh`, `mksh`, `zsh`
  (the `conditional` launcher field, `:3779`, `:3871-3873`), passed through `_runs_claude`,
  `_shell_commands` and here-document bodies (`:4256-4281`, `:4425`).
- Checked with bash 5.3.9 and dash on this host, using a stand-in `claude` that reports when
  it runs: in bash, `[[ marker == marker && claude == claude ]] && …` runs no `claude`;
  `&&`, `||`, `(`, `)`, `<`, the regex `=~ ^(claude|codex)$` and a newline inside the test
  are all part of it; `$(claude -p)`, `` `claude -p` `` and `<(claude -p)` inside it DO run;
  `]]&& claude -p` runs it; `#` opens a comment inside the test; an unclosed test is a
  syntax error and runs nothing. In dash (`/bin/sh` here), `sh -c '[[ a == b || claude
  -p ]]'` RAN the stand-in claude, which is why `sh`/`dash` keep the old reading. zsh, ksh
  and mksh are not installed here; they are included because `[[` is reserved in each.
- Not handled: `time [[ … ]]` (the reader does not treat `time` as reserved) and
  `x=1 [[ …` (bash runs a command named `[[` there; the reader does the same). Both err
  toward detecting Claude Code.
- Tests: unchanged rows `test_driver_slice.py:2472-2478` (the sign-off's example, and `(`,
  `||`, `<` with `claude` placed where the old reader saw a command); guard rows that must
  stay detected at `:2368-2375` (`$(claude)` inside the test, `claude` after `]]`, `[[` in
  `sh -c`).

### 5. Trust boundary for no-family leaves

- Launchers added (`leaves.py:3822-3829`): `ionice`, `taskset`, `chrt`, and `uv` with its
  `run` verb. Option tables are from util-linux 2.41.3 and uv 0.13.5 `--help` on this host.
  With a stand-in `claude`, each passes the appended flags on. `chrt` 2.41.3 always wants a
  priority (`chrt -b claude -p` fails "invalid priority"), so one operand. `uv` details, all
  checked: `uv run --env-file` and an inherited `UV_ENV_FILE` load the file
  (`CLAUDE_CODE_RESTRICTED=1` reached the command); `uv --directory`, `run --directory=` and
  `UV_WORKING_DIR` move it. These go through a new `env` field: a variable that stands for an
  option (`:3766`, read at `:4375-4380`). uv takes no abbreviations (`--dir` is an error, and
  `--no-binary` is a switch the getopt-style prefix rule misread as `--no-binary-package`),
  hence `abbreviates=False` (`:3778`, `:4298`). `_UV_VALUES` (`:3800-3810`) lists uv's
  value-taking options.
- Node's `-e` / `--eval` / `-p` / `--print` / `-pe` (and Bun's `-e` / `--eval` / `--print`):
  their value is code, read for the package name (`_CLAUDE_IN_CODE`, `:3757`; `code` field
  `:3773`; `:4394-4397`). Code naming `@anthropic-ai/claude-code` is Claude Code; the words
  the harness appends land in node's own options (`node -e CODE --setting-sources project`
  fails with "bad option", checked), so such a leaf is refused under any family. `-pe` is
  one option in node (checked: `node -pe "1+1"` prints 2, `-ep` is a bad option), so
  `_option` now takes a word a launcher lists whole as that option (`:4304-4305`).
- The stderr warning (`leaves.py:4553-4559`): when the command is read (any family but
  `claude`, `codex`, `gemini`), it is not found to be Claude Code, and some argv word
  contains `claude` (any case), the harness prints those words (with `repr`, so a
  multi-line shell word stays on one line) and points at `family = "claude"`. A warning,
  never a refusal: `codex exec -C ~/src/claude` with no family still runs.
- Docs 05 `docs/05-check.md:951-982` lists every launcher the harness reads, and
  `:984-1021` says in bold that a wrapper not listed is not detected, names the ones it does
  not see (`flock`, `systemd-run`, `script`, `mise exec`, `direnv exec`, `dotenv`), the
  warning, env-file launchers behind unknown wrappers (`dotenv -e`), and exactly which
  variables of the environment it reads (`CLAUDE_CODE_RESTRICTED`, `NODE_OPTIONS`,
  `BUN_OPTIONS`, and `UV_ENV_FILE` / `UV_WORKING_DIR` with `uv`). I checked every example
  there with `_claude_check_leaf`: each behaves as the docs say.
- Tests: confined rows `test_driver_slice.py:2417-2424` (`ionice`, `taskset`, `chrt`,
  `uv run` with `--with` and the `--no-binary` switch); the node code rows
  `:2320-2334`; the warning is asserted on every `unchanged` row (`:2510-2517`), on when an
  argv word holds `claude` and the family is read, off otherwise; a `flock` row pins the
  "not detected, but named" boundary (`:2481-2484`).

### Also this round

- A confined row for the nvm `PATH` example docs 05 recommends (`test_driver_slice.py:2390`),
  which the round-5 adversary noted nothing pinned.
- Refusal text was reworded where the variable checks join `_set_for`'s phrase. None of it
  contains the word `generic`, which `_assert_not_spawned` checks on every refused row.
- docs 11 (`docs/11-troubleshooting.md:162-188`): the "not spawned" reasons list, plus an
  entry for the new warning. `template/pdca.toml.jinja:877-881`: the example list.
- One docs-lint failure on the way: `lint_docs.py` blanks inline code line by line, and an
  example of mine wrapped `bash -c '[[ … ]]'` across two lines, so its second half read as an
  Obsidian wikilink. Reflowed so the code span sits on one line.

## Refuting my own test

- **(a) Genuine red?** Yes.
  - C4 wrapper (`engine/scripts/run-verify.sh`, under `timeout`, on the final bundle
    patch): green leg `Ran 117 tests … OK`; red leg (production hunks reverted)
    `Ran 117 tests … FAILED (failures=276, errors=1)`; `PDCA-EVIDENCE: C4 PASS`. Log:
    `results/issue_936/.c4-local.log`. Round 5 had 168 failures.
  - Against iteration 5's code (the final test file over round 5's `leaves.py`, through the
    same wrapper's green leg): 49 rows red, each at BOTH sites, 98 sub-failures, every one
    of the five items represented. (An early run, before the last rows were added, gave 94.)
  - Mutations through the wrapper, `leaves.py` restored after each (checked byte-equal), each
    red at both sites on the rows written for it: any-`CLAUDE_*` rule → one-name check: 5
    rows; `NODE_OPTIONS` check off: 5; `BUN_OPTIONS` check off: 2; session-move check off:
    5; `[[` reading off: 2; `ionice` / `taskset` / `chrt` each not a launcher: 1 each; `uv`
    not a launcher: 5; `uv` abbreviating: 1; node code reading off: 5; warning off: 16;
    `-pe` exact match off: 1; node preloads not refused: 2; uv variables off: 2; `bunx`
    loads off: 1; `sh`/`dash` reading `[[` as a test: 1. The first `[[` mutation run showed
    one of my `[[` rows did not pin the fix (its `claude` never sat where a command starts);
    I moved `claude` and re-ran: red.
  - Guard rows that pass on round 5 too, on purpose (they stop the new rules from going
    too far): the three `[[` rows that must stay detected, a `NODE_OPTIONS` that loads
    nothing, `UV_ENV_FILE` without `uv`, `node -e` code without the package, the nvm row,
    and codex with every refused variable inherited.
- **(b) Production path?** Yes. Every row goes through the real `_run_review_sandboxed` and
  `_run_advisory_sandboxed`, the real `_read_check_leaf` → `_claude_check_leaf` → `_launch`
  / `_ShellLine`, the real seed and the real `_invoke`. Only `progress.run_with_heartbeat`
  (the process start) is replaced (`_check_site`, `test_driver_slice.py:599-637`). The
  warning is read off the stderr the real sites produce.
- **(c) Fixture includes the fault?** Yes. The argv rows are the exact failing shapes
  (`env CLAUDE_CODE_MANAGED_SETTINGS_PATH=…`, `NODE_OPTIONS="… \"-r\" …"`, `claude -pw`,
  `bash -c '[[ … && claude == claude ]]'`, `uv run --no-binary claude`, …), and the
  inherited rows put the variable in the real `os.environ` the leaf inherits. That Node,
  Bun, uv, bash and dash really behave as those rows assume was checked on this host
  outside the test (items 2-5).

## Other runs (all on the final tree)

- T3 (`engine/scripts/run-suite.sh`, under `timeout`): root suite `Ran 52 tests … OK`,
  driver suite `Ran 2991 tests … OK (skipped=2)`, `PDCA-EVIDENCE: root suite OK, driver
  suite OK`. Log: `results/issue_936/.t3-local.log`.
- T2 (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, 70 pages rendered, link audit
  OK. Log: `results/issue_936/.t2-local.log`.
- Host CI parity (`engine/scripts/run-host-ci.sh`, from the worktree): lint clean, render
  and link audit clean. The target's own docs CI checkers: `docs_links: 633 relative links in
  76 Markdown files, 0 broken`, `adr_index: 14 ADRs, 0 problems`, checker tests `Ran 6 … OK`.
- Commit-readiness: `git diff --check` clean; the longest added Python line is 100
  characters; the three changed Python files compile. The target has no pre-commit config,
  no `core.hooksPath`, no active git hook, no formatter or linter config, and no lint step in
  its CI; ruff / black / pyflakes are not installed here.
- `results/issue_936/test_driver_slice.py` is the final test file, byte-for-byte, and
  `git diff` of the worktree equals `results/issue_936/patch.diff`.

## Decisions a human should check

1. **[beyond the list] `BUN_OPTIONS` is refused outright**, set on the command line or
   inherited (item 2). It is the real hole for the native CLI on this host; `NODE_OPTIONS` is
   not. If you want only named options refused, the set would be Bun's preload aliases,
   `--cwd`, `--env-file` and its config option.
2. **[beyond the list] `node --require` / `--import` / `--loader` / a Node config file on the
   command line are refused**, and Bun's preload options and `bunx --env-file` / `--preload`
   / `--cwd` (item 2). This reverses round 4's "documented, not read" for Node preloads, to
   match the `NODE_OPTIONS` rule.
3. **[beyond the list] `uv run --env-file`, `UV_ENV_FILE` and `UV_WORKING_DIR` are refused**
   (item 5). Adding `uv run` to detection without them would have read those leaves as
   confined while uv loads a file or moves the CLI (both checked).
4. **[beyond the list] `[[` reading is limited to bash, zsh, ksh and mksh** (item 4). The
   sign-off said "bash"; dash really runs what follows `||` there (checked), so `sh` / `dash`
   keep the old reading.
5. **`--bg` / `--background`, `--desktop`, `--remote-control`, `--from-pr` and `--tmux` are
   still accepted**, per the sign-off's explicit list of three. Per `claude --help`, `--bg`
   "Start[s] the session in the background and return[s] immediately" and `--desktop` opens
   it "in the Claude Desktop app instead of the terminal": both hand the session to another
   process, and I could not check whether that process runs under the seed. `--tmux`
   "requires --worktree", which is refused.
6. **Over-refusals that cost real setups:** a flow started from a VS Code JavaScript Debug
   Terminal (which sets `NODE_OPTIONS=--require …bootloader.js`) or under an APM agent loaded
   with `--require` refuses every claude Check leaf; so does any `BUN_OPTIONS`. The error log
   names the variable and the option, and docs 05 says to unset it for the flow.
7. Still open from earlier rounds, not in this sign-off, so not touched: a NUL in an operator
   `denyRead` path is still carried into the seed; `_NOT_CLAUDE` is `_Confinement()` under a
   second name.

## BLOCKING live check — still to do, for sign-off

It needs a live Claude Code session under the vendor sandbox, which only a human runs. The
steps are in `results/issue_936/MANUAL-VERIFICATION.md` (Verdict left blank), carried from
round 5. New this round: step 1 also clears `BUN_OPTIONS` and shows `NODE_OPTIONS`, since
either can now refuse the leaf.

Dry run at Do this round (the real advisory site, model start replaced by a print, temp
files under the worktree's scratch dir): one `--setting-sources project` in
`['claude', '-p', '--permission-mode', 'acceptEdits', '--allowedTools',
'Read,Bash,Grep,Glob', '--setting-sources', 'project', '--output-format', 'stream-json',
'--verbose']`; seed `enabled: True`, `allowUnsandboxedCommands: False`,
`failIfUnavailable: True`; its `sandbox` keys are only those three, `filesystem` and
`credentials`.

Host facts, re-measured: `/usr/bin/bwrap` is first on `PATH` and fails the nested-userns
probe (rc 1); `/usr/local/lib/crpdca/bwrap` passes it (rc 0);
`kernel.apparmor_restrict_unprivileged_userns = 1`; Claude Code 2.1.332 (native, Bun);
none of `CLAUDE_CODE_RESTRICTED`, `NODE_OPTIONS`, `BUN_OPTIONS`, `UV_ENV_FILE`,
`UV_WORKING_DIR` set in this session.

No `NEEDS-HUMAN external dependency:` marker: Plan named this host dependency in `External
dependencies`, and the working bwrap is present.

## Warning for THIS instance (pdca-pdca)

Root `pdca.toml` runs two claude Check advisories with no exemption, `adversary` and
`code-review` (`[[leaves.advisory]]`, family `claude`). `[leaves.sandbox]` holds only
`network_access = true` for codex. Once this lands, both advisories are always seeded with
`failIfUnavailable`. On this host they **refuse to start (a `sandbox-empty` placeholder and a
§6 item) unless the flow's `PATH` has a working bwrap first**, for example a symlink to
`/usr/local/lib/crpdca/bwrap` in a directory before `/usr/bin`.

They are also **refused before spawn if the flow runs with `CLAUDE_CODE_RESTRICTED` or
`BUN_OPTIONS` set, or with a `NODE_OPTIONS` that holds a preload or an env file** (none is
set in this session). I read the reviewer and both advisories from the root `pdca.toml`
through this round's `_claude_check_leaf` (argv, models and efforts as configured): both
advisories are "Claude Code, confined, no refusal" (`--agent code-review` holds a `w` but is
no short flag), and the codex reviewer is read as before (not Claude Code, no seed, no flag,
no warning).

## Housekeeping

- Scratch files live in the worktree's untracked `.scratch-936/` (stand-in `claude`, env
  files, probe and mutation scripts, a scratch git index with the round-5 tree, temp dirs,
  logs). It is not in the patch.
- uv wrote its cache under `.scratch-936/uv-cache` (`UV_CACHE_DIR` set there).
- A slow binary search I ran in the background wrote its output to the tool's own task file
  under `/tmp/claude-1000/…`, which the harness manages; I created nothing else outside the
  given roots this round.
