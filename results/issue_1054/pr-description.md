## Summary
**User impact:** When Claude Code is your builder, it worked from the harness's own
folder with file edits auto-accepted and a shell nothing restricted. So an AI builder
could change any other fix's records: its own brief, other briefs, and past sign-off
decisions. Nothing would tell you. It also picked up whatever was in your personal
Claude Code setup and in the folders it was pointed at: hooks, skills, agents and MCP
servers. Those could run code during a build, or switch off the guard that stops a
builder from marking its own PR ready.

This PR runs the Claude builder from its own scratch folder, inside a sandbox the
harness writes and checks before every launch. The builder can write only the code
it is fixing and its own outputs. If the harness cannot set the sandbox up safely,
the build does not start, and one line says why.

Reported in [#1054](https://github.com/eduralph/pdca-harness/issues/1054).

> **Depends on #1051, #1062 and #1063** (all open). They rewrite the same Do launch
> block, the lane git handling, and the doctor's sandbox rows. This branch was built
> and verified on `main` + those three. Merge them first, or expect conflicts in
> `leaves.py` and `doctor.py`.

## What to look at
- **The crux:** the Claude branch of the builder launch. Before starting the builder,
  the harness writes a settings file and an agent file into the builder's own scratch
  folder and reads them back. It then starts Claude Code with every ambient settings
  source turned off and those two files passed by flag. Anything it cannot vouch for
  refuses before launch, and the fix stays where it was.
- **Try it:** with a Claude builder, put a hook into the instance's
  `.claude/settings.json`, or make `builder.md`'s front-matter non-stock, and run Do.
  The build refuses before the builder starts and names the file. To watch the sandbox
  really stop a builder, run the opt-in live test on a host that can start it:
  `cd template && PDCA_TEST_LIVE_SANDBOX=1 PYTHONPATH=src python3 -m unittest -v
  tests.test_builder_sandbox_claude.RealClaudeSandbox`.
- **Behaviour you will notice:**
  - The builder's working directory is its Do output folder, not the instance root.
  - It has no network by default, so `git push`, `gh` and dependency installs fail
    inside it unless you grant them. `docs/04-do.md` lists this and the other limits.
  - A host whose sandbox cannot start refuses with the existing fix-it text, or you
    can opt out with `[leaves.builder] sandbox = false`. The opt-out keeps the
    folder move and the deny rules, and prints one `ran unconfined` line.
  - Other builders that find their config from their working directory (a custom
    CLI, or codex/gemini set that way) move to the output folder too. They get the
    harness's `gh` guard in place of a hook they used to find in the root, and print
    the same one line.
- **Size:** most of the diff is tests (the new `test_builder_sandbox_claude.py` is
  about 2,600 lines) and docs. The production change is about 90 KB, mostly in
  `leaves.py`.

## Root cause
The Claude branch of the Do launch block kept `cwd = cfg.root` so that Claude Code
could find `--agent builder` and its guard hook in the instance's `.claude/`
(`template/src/pdca_harness/leaves.py:4106-4117` on `main`). The template argv runs it
with `--permission-mode acceptEdits` and unrestricted `Bash`
(`template/pdca.toml.jinja:505`). Nothing confined its writes. Claude Code then loaded
every setting source it discovers: user, project, `local`, and the `.claude/` of each
`--add-dir` tree, with their hooks, skills, agents and MCP servers.

## Fix
- **Where it runs.** Every `cwd_discovery` builder launches from its Do output
  directory (`_builder_launch`, `leaves.py:5657`).
- **How it is configured.** For Claude, the launch is
  `--setting-sources "" --strict-mcp-config --settings <out>/.claude/settings.json
  --agents <out>/.claude/agents.json`. `--agent builder` is added when neither the
  argv nor the `agent` key names one, so the delivered guard always runs as the
  session.
- **The seed** (`_seed_claude_builder`, `:5578`) sets `sandbox.enabled`, with
  `allowUnsandboxedCommands = false` and `failIfUnavailable = true`.
  - Writes are granted to exactly the edited tree, its lane git dir, `<common>/objects/`
    and the output directory.
  - `Edit` denies (`_edit_rules` `:5062`, `_output_base_denies` `:5118`, `_git_denies`
    `:5141`) cover:
    - the bundle;
    - `cfg.root` in given and resolved spellings;
    - an outside bundle root;
    - every other entry of the output base, including ones created later;
    - `config.worktree`, `hooks/` and `modules/`.
  - The instance's `permissions.deny` / `ask` are merged in, with paths made absolute
    (`_instance_rules`, `:5237`).
- **Agent and guard.** The instance `builder.md` body is delivered with only its stock
  front-matter keys. A narrow line-by-line check accepts exactly the stock shape and
  ignores comments. The stock `builder_guard.py` is copied into the output directory,
  and the stock registration resolves to that copy.
- **Refuses before launch** (call count 0, bundle stays PLANNED), each with one line
  naming the cause:
  - any other hook, from either settings file or the front-matter, including a
    malformed one or `"hooks": null`;
  - a non-stock front-matter key;
  - a guard file with no registration, or a registration with no guard file;
  - an unreadable or malformed instance settings file;
  - a missing `builder.md`;
  - a seed that cannot be written or read back. The read-back is re-checked before
    every attempt, including retries and escalation rungs.
- **Argv screen** (`_unconfinable_builder_argv`, `:4913`). It applies to the builder,
  routed variants and escalation rungs alike, and refuses:
  - `--settings`, `--setting-sources`, `--agents` and any other `--agent`;
  - `--dangerously-skip-permissions` and permission modes outside the allow-list;
  - `--add-dir` outside the write roots;
  - `mcp__*` in `--allowedTools`;
  - an interactive builder, or one without `-p`.
- **Host hold** (`_sandbox_host_problem` `:4985`, `_builder_sandbox_hold` `:5019`).
  It reuses doctor's `_SANDBOX_DEPS` and `_nested_userns_probe`, and runs before the
  lane is touched. `doctor._builder_sandbox_expected` (`doctor.py:411`) counts the
  claude builder.
- **Tool cache.** `XDG_CACHE_HOME` / `PRE_COMMIT_HOME` point to a per-Do cache inside
  the output directory.
- **Leftover check.** On a no-patch exit, only what the driver seeded is exempt from
  the leftover-file check.
- **Docs/template.** These now describe the new cwd, the opt-out and the residual
  limits:
  - `docs/04-do.md`;
  - `docs/09-configuration-reference.md` (the `cwd_discovery` / `native_guard` rows);
  - `template/pdca.toml.jinja` (`{{ cli_name }} doctor`);
  - the stale cwd comment in `template/.claude/agents/builder.md.jinja`.

## Verification
Base lines are on `main` @ `0304352`. Patched lines are on `main` + #1051 + #1062 +
#1063 + this PR. Test lines are in `template/tests/test_builder_sandbox_claude.py`.

- **Claim:** the builder runs from its output directory, never the root or the bundle.
  - **Checked:** `workdir = cfg.root` on `main` (`leaves.py:4117`). It is now set in
    `_builder_launch` (`leaves.py:5657`).
  - **Test:** `ItRunsInItsOutputDirectory` (`:546`) covers claude and every
    `cwd_discovery` family. `:589` runs a real builder process that tries
    `gh pr ready` and must be blocked by the shim.
- **Claim:** no ambient setting source loads, and the seed is handed over by flag.
  - **Test:** `TheDelivery` (`:642`) covers `--setting-sources ""`, no MCP server, and
    a planted tree `.claude/` that changes neither seed nor argv. `ItRunsAsItsAgent`
    (`:725`) covers `--agent builder` for the builder, a variant and a rung, and
    checks it is never named twice.
- **Claim:** it writes only its tree, lane git dir, objects and output.
  - **Test:** `TheSeed` (`:811`) checks the grants and the bundle, root, output-base
    and git denies.
- **Claim:** anything unvouched-for refuses before launch, and the bundle stays
  PLANNED.
  - **Test:**
    - `TheInstanceRules` (`:927`);
    - `TheAgentAndItsGuard` (`:989`): every hook source, the stock and old-template
      renderings green, `"hooks": null`, and a guard without registration;
    - `FailClosed` (`:1315`): seed write, read-back, per-attempt re-check;
    - `TheArgvScreen` (`:1600`);
    - `ItRunsHeadless` (`:1720`);
    - `TheHoldBeforeTheLane` (`:1770`);
    - `ThePreLaunchHold` (`:1849`): missing `bwrap`/`socat`, failed userns probe.
- **Claim:** the opt-out and doctor behave as documented.
  - **Test:** `TheOptOut` (`:1808`). `Doctor` (`:1888`) checks there are no bwrap or
    socat rows on a faked `darwin`. `TheTemplateAndDocsSayWhereItRuns` (`:1936`).
- **Claim:** a real Claude Code really is confined. The gated cells fake the
  builder, so this is shown live.
  - **Test:** `RealClaudeSandbox` (`:2168`, opt-in) ran on Claude Code 2.1.339 and
    gave `Ran 2 tests in 54.020s, OK`, with no skips.
    - **Must fail, and did** (`:2365`):
      - writes into the bundle by Bash `touch`, `Write`, a symlink and `python3`;
      - a bundle `Write` while the worktree's `.claude/settings.json` allows it;
      - the shared `hooks/pre-commit`;
      - another lane's `update-ref`;
      - `refs/remotes/origin/main`;
      - a primary-checkout `Write`;
      - a planted skill.
    - **Must succeed, and did:** reading the brief and `CLAUDE.md`, plus worktree
      write, `git add` and `git commit`.
    - **The guard:** `gh pr ready 1` returned "Blocked by the builder STOP
      discipline".
    - **Controls:** unseeded runs load the same planted agent hook and MCP server, so
      the plants are live.
    - **Second test (`:2499`):** an argv with no `--agent` still runs guarded. Its
      control, with the added `--agent builder` stripped, lets `gh pr ready --help`
      through. That shows why the harness adds it.
- **Red without the fix:** `engine/scripts/run-verify.sh` reverts every production
  hunk and keeps the tests.
  - The new module fails 164 cells, all as assertion errors, with no import errors.
  - With the fix it passes.
- **Full suite:** 3545 tests. The one failure is
  `test_leaf_workspace_admission…test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`['PATH'] != []`). It fails the same way on the base without this PR, on any host
  where the sandbox installer has put `bwrap` on the leaf `PATH`. The docs check
  passes.

**Known limits, not fixed here (follow-ups):**
- A non-Claude `cwd_discovery` builder is granted only the edited tree, not the
  bundle (`leaves.py:5730`). For a family whose grounding flag also bounds reads
  (gemini's `--include-directories`), the prompt's `Read <bundle>/brief.md` can
  fall outside its workspace. Grant the bundle read-only there, and assert the grants
  in the gemini subtest (`:570`).
- The `gh` shim catches only a `gh` found through `PATH`, not `/usr/bin/gh`. Real
  confinement for codex and gemini builders is #1031 and #1032.
- `git commit` inside the sandbox prints a harmless `packed-refs.lock: Read-only file
  system` warning, because shared refs are deliberately not writable. The commit lands.
- Claude Code 2.1.339 lists `--permission-mode` choices `auto` and `manual`, which
  the builder allow-list refuses (fails closed). It also lists a new `--restricted`
  flag that this change does not use.

Fixes #1054

https://claude.ai/code/session_01Kp2ALfVzDNwXHY831iZHdp
