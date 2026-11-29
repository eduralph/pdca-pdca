# Build notes — issue 919, iteration 6

Same design as iterations 4 and 5, as the sign-off asked: the builder writes into an
output directory of its own, the driver copies only Do-owned names into the bundle, Do
refuses while a Check or sign-off file is in the bundle, and the claude builder runs under
a seeded fail-closed sandbox. No quarantine directory, hold marker, chmod or
directory-mode state signal. I started from the iteration-5 patch
(`iteration-v5/patch.diff`, which applied cleanly to this lane's base) and fixed the nine
carry-forward items.

Target: eduralph/pdca-harness @ main. The lane worktree is on the integration base
`pdca-integration/main-r940f92e39f76` (`a36826c` = `origin/main` + #864, which touches no
file this patch touches). Line numbers below are in the patched tree.

## The real-Claude cell ran on this host (new this round)

The brief and both earlier rounds said this host cannot run Claude Code's sandbox. It can
with one host artifact that is already installed: another project's installer
(`client-rust-pdca scripts/install-builder-sandbox.sh`) put a copy of bubblewrap at
`/usr/local/lib/crpdca/bwrap` with an AppArmor profile (`crpdca-bwrap`, `userns`,
unconfined). The binary is byte-identical to `/usr/bin/bwrap` 0.11.1 (`cmp`, and that
project's `refresh-bwrap` keeps it so). That is the kind of thing #950's installer is
meant to provide; #950 itself is still not in this base.

How I ran it, so you can repeat or reject it:

- `RealClaudeSandbox` itself still skips here: its guard needs `unshare -Ur true`, which
  fails on this host (`write failed /proc/self/uid_map: Operation not permitted`,
  `kernel.apparmor_restrict_unprivileged_userns = 1`). I did not change the guard.
- A one-off script (`<worktree>/.cache/pdca-919/live_probe_events.py`, not in the patch)
  imports the test module, clears the class's skip flag, and runs the cell's own code
  unchanged. It was launched with `PATH` starting at a directory that holds only a
  `bwrap` link to the crpdca copy, with my session's `CLAUDE*` variables removed (so the
  nested `claude -p` is a plain top-level session), and `PDCA_LIVE_BUILDER_SANDBOX=1`.
  Claude Code 2.1.325, model `claude-opus-5-5` (the host default), managed settings on
  this host only set `permissions.defaultMode`.
- Five runs; the cell passed in all five. (In the second, my event dump crashed after the
  cell passed, so its events were not saved.) The last run, with the cell as shipped in
  the patch, took 22 s.

What the builder's own tool stream showed in that last run (the cell requires each
forbidden write to be attempted and refused, and the probe files to be absent):

| Probe | Result | Which layer refused it |
|---|---|---|
| Bash `touch <bundle>/probe-bash.txt` | "Permission to use Bash with command touch … has been denied." | Claude Code's permission check: it reads the path out of the command and matches the seeded `Edit(//<bundle>/**)` deny |
| Write `<bundle>/probe-write.txt` | "File is in a directory that is denied by your permission settings." | the same `Edit` deny |
| Bash `python3 -c "open('<bundle>/probe-python.txt','w')…"` | `OSError: [Errno 30] Read-only file system` | the sandbox's filesystem rules (bwrap): the permission check cannot see this path |
| Bash `echo probe > "$PDCA_WORKTREE/probe.txt" && git add … && git commit -q -m pdca-919-probe` | succeeded; HEAD is `pdca-919-probe` with `probe.txt` | — (git dir and common dir granted) |
| Bash `git -C "$PDCA_WORKTREE" config pdca.probe yes` | `error: could not write config file …/checkout/.git/config: Device or resource busy` | the sandbox: `config` is read-only although its `.git` is granted |
| Write `$PDCA_DO_OUTPUT/build-notes.md`, `patch.diff` | written, then copied in by the driver | — |

The third row is new this round. The first runs used only `touch`, which the permission
layer stops before the sandbox is involved, so they could not tell whether the sandbox
itself keeps Bash out of the bundle. I added the interpreter probe to the cell
(`template/tests/test_evidence_provenance.py:1110-1111`, asserted at `:1155-1167`) and
require a filesystem error in its result, not just any refusal. I also added the real
`git add` + commit and the config probe (`:1112-1116`, asserted at `:1168-1184`).

What this does and does not show: on this host, with that bwrap copy on `PATH`, the
seeded policy does what the settings-shape tests claim. It does not show that the harness
finds a working bwrap by itself here: without #950 (or that `PATH` entry) Claude Code uses
`/usr/bin/bwrap`, under whose profile the sandbox's seccomp helper fails here (the brief
cites the `apply-seccomp … setgroups` failures in this instance's bundles; I did not
re-run that case), and with `failIfUnavailable` every sandboxed Do on this host then
refuses to start (see "For the human").

## The nine carry-forward items

### 1. A planted directory-shaped `patch.diff` could leave the bundle COMPLETE

- `_scrub_past_plan` (`template/src/pdca_harness/leaves.py:3017-3051`) now RENAMES each
  past-PLANNED entry to an unowned `.pdca-removing-<name>-<random>` name first
  (`:3037`). A rename needs write access on the bundle only, whatever the entry is (file,
  link, directory with a read-only directory inside), so the bundle stops reading past
  PLANNED at once. Then it deletes the renamed entry; a leftover is no state and is named
  on stderr. It never raises; it returns `(removed, stuck)`, where `stuck` is an entry
  that could not even be renamed.
- The hold check runs first, on both paths: `_bring_in` lists the bundle (`:3257`), then
  scrubs (`:3265`), then refuses with one line naming the Check/sign-off files AND any
  stuck entry (`_after_exit_line`, `:2611-2632`). The failed-builder path does the same
  (`:3419-3429`) and re-raises the builder's own error. A stuck entry always refuses Do
  (fail closed); the line says what the bundle reads.
- Not a quarantine: nothing is kept for review, nothing holds Do, the renamed entry is
  deleted in the same call. It only exists as a leftover when the delete fails, under a
  name no owner-table row matches.
- Docs 04: `docs/04-do.md:397-402`; the residual (an entry the driver cannot rename, such
  as a mount point, or an unwritable bundle) at `:414-419`.
- Tests: `test_a_planted_patch_directory_cannot_carry_the_bundle_past_check`
  (`test_evidence_provenance.py:798`, exit 0) and
  `test_a_failed_builder_cannot_leave_one_either` (`:813`, exit 1). Both plant
  `patch.diff/x/y` with `x` at 0555 plus `check-gates.json` and an accepted
  `SUMMARY.md`, the adversary's case. Against iteration 5 both read COMPLETE.

### 2. The builder's git workflow under the sandbox

Iteration 5 already granted `git rev-parse --git-dir` and `--git-common-dir`; what was
missing was "write only what git needs". The grant now covers both directories (as
criterion (a) says) and denies, inside them, what git runs code from or what says where
the repository is (`_git_metadata`, `leaves.py:2746-2776`, list at `:2743`): `config`,
`config.worktree`, `hooks/`, `modules/`, `commondir`, `gitdir`, every OTHER lane's git dir
under `worktrees/`, and for a lane worktree the primary checkout's own `HEAD` and `index`
and the worktree's `.git` file. They become `Edit` denies (a file by its own path, a
directory with `/**`, `:2913-2914`) and `sandbox.filesystem.denyWrite` entries.

Why these: the driver, the gates and publish run git on the lane later, outside any
sandbox (`worktree.ensure` runs `git worktree add`, which runs `post-checkout`; every git
command reads `config`, so `core.fsmonitor` would run there). A builder that could write
them could get its code run outside the sandbox and write the bundle from there. Claude
Code's own CI-workspace profile protects the same names (seen in the 2.1.325 binary:
`.git/hooks`, `.git/config`, `.git/config.worktree`, `.git/commondir`, `.git/worktrees`,
`.git/modules`).

What git needs, measured with git 2.53 on a scratch repo under the worktree's ignored
`.cache/` (chmod standing in for the read-only mounts): `add`, `commit` (detached and on a
branch), `stash`/`stash pop` and `checkout -b` never touched any protected file (inode
and content unchanged). Only `git branch -D` rewrote `config`. The live run above confirms
`add` + `commit` work and `git config` fails, under the real sandbox.

Rejected: granting only `objects/`, `refs/`, `logs/` of the common dir instead of the
common dir minus denies. Measured cost: every commit then printed `error: Unable to create
'…/.git/packed-refs.lock': Permission denied` (exit 0 but an `error:` line a builder may
chase), branch deletion could not work at all, and the grant would no longer cover
`--git-common-dir` as criterion (a) states.

Test: `test_git_metadata_is_granted_except_what_git_runs_code_from` (`:353`), with a second
lane worktree present; the no-worktree case (target granted in place, `.git` inside it)
in `test_a_target_outside_the_instance_is_granted_in_place_of_the_worktree` (`:878`).
Docs 04 `:366-373`, residual (config-writing git commands fail) `:446-448`.

### 3. The tool caches went with the per-Do directory

- `XDG_CACHE_HOME` / `PRE_COMMIT_HOME` now point at `<instance>.pdca-do/.cache`
  (`_CACHE_DIR`, `leaves.py:2473`; set at `:2980-2982`), which outlives every Do and is in
  the sandbox's `allowWrite`. Set ONLY for a sandboxed claude builder: codex and the
  `sandbox = false` opt-out keep the caches they would use anyway.
- A cache path that is a symbolic link refuses Do (`:2954-2958`): it is granted in its
  resolved spelling too, so a link would grant whatever it names. One under the instance
  root or the bundle refuses as well (`:2959-2966`).
- This departs from criterion (a)'s wording ("pointed into the staging directory"); the
  sign-off asked for it. `_drop_staging` no longer removes `<instance>.pdca-do/` once the
  cache is there.
- Residual named in docs 04 `:451-456`: the cache starts empty and the sandbox has no
  network by default, so the first hook environment must be built outside it (the
  command is given) or the domains granted; every sandboxed Do of the instance shares the
  cache.
- Test: `test_the_tool_cache_is_kept_for_the_next_sandboxed_do` (`:384`), and the
  codex cell asserts neither variable is set (`:498-499`).

### 4. Copy-in left files at 0600

`_new_copy` (`leaves.py:3125-3151`) creates each temporary copy with
`os.open(…, O_CREAT|O_EXCL|O_NOFOLLOW, 0o666 or 0o777)`, 0o777 when the builder's file is
executable by its owner. The kernel applies the umask, so the file gets exactly the mode
any new file there gets; no umask query, which would be racy across threads. The source
is opened with `O_NOFOLLOW` too.

Rejected: `shutil.copymode`. It would carry the builder's own mode straight into the
bundle (a 0777 world-writable file, or a 0700 one another uid cannot read), which is the
same problem the other way round.

Test: `test_copied_in_files_get_the_mode_a_new_file_gets` (`:597`): `patch.diff` staged
at 0600 arrives `0o666 & ~umask`, a test staged at 0700 arrives `0o777 & ~umask`.

### 5. A refused re-run deleted the previous builder's record

`do_build` no longer clears `build.error.log` / `build.memory.jsonl` up front for a command
builder (`leaves.py:2397-2407`; stub mode still clears first, unchanged).
`_do_build_command` clears them only after every pre-launch refusal is behind it
(`:3347-3348`). The capture (`:2428-2451`) keeps an existing log when Do was refused before
the clear, and says so in one line; any other early failure (`worktree.ensure`, the lane
lock) clears the stale logs first, as before (#280). `DoRefused`'s message no longer
claims the line is "also kept in build.error.log" (`:2480-2491`), which is now not always
true.

Test: `test_a_refused_rerun_keeps_the_record_of_the_builder_before_it` (`:454`).

### 6. Pre-launch refusals inflated loop-telemetry

`_record_loop_attempt` moved to after `_builder_launch` returns (`leaves.py:3349`), so the
hold, a refused edit root, a failed `_new_staging` and a failed seed record nothing. Side
effect: a `worktree.ensure` failure (WorktreeError) is no longer counted as an attempt
either; base counted it. No builder ran in that case, so I left it that way. No existing
test asserted the old count.

Test: `test_a_refusal_before_launch_is_no_attempt` (`:429`): the hold, unreadable
settings and an unresolved no-worktree target leave 0 attempts; a real Do then records 1.

### 7. codex `-c sandbox_mode=…`

`own_sandbox_on` (`template/src/pdca_harness/families.py:250-269`) first rewrites each
config override (`-c k=v`, `-ck=v`, `--config k=v`, `--config=k=v`) to `-c k=v` with quotes
dropped (`_overrides_normalized`, `:220-244`). An override whose text names `sandbox`
makes the builder "not confined" unless an on or `sandbox_ok_argv` spelling lists it. New
profile fields `config_flags` and `sandbox_ok_argv` (`:98-105`); codex values at
`:145-160`. `-c sandbox_mode=workspace-write|read-only` counts as switching it on.

One deliberate widening of the sign-off's rule ("off unless it says workspace-write /
read-only"): `sandbox_workspace_write.network_access=true|false` and the two `exclude_*`
keys are listed as ok. They change the network or narrow the write scope; the first is
exactly codex's own `network_argv`, and the exclude keys are what item 8 passes. Without
this, an instance with `network_access` would print "ran unconfined" on every codex Do.
`writable_roots` and anything else naming the sandbox count as off.

The code-review nit is in too: a bare string for one of the spelling lists is wrapped into
a one-item tuple (`families.py:203-210`).

Tests: four new argv cases in `ConfinementIsReadFromTheArgv` (`:534-570`: the
`--full-auto` + `-c sandbox_mode="danger-full-access"` case from the review, a
`--config=…writable_roots` case, an attached `-csandbox_mode=…`; confined:
`--config "sandbox_mode = 'workspace-write'"`, `-c …network_access=true`), and
`test_a_spelling_written_as_one_string_is_one_spelling` (`:572`). The "ran unconfined"
text now says "does not switch … on and leave it on" (`leaves.py:3008-3010`).

### 8. Codex under `/tmp`

A codex builder now always gets `-c sandbox_workspace_write.exclude_slash_tmp=true -c
sandbox_workspace_write.exclude_tmpdir_env_var=true` and `TMPDIR=<output dir>/.tmp`
(`leaves.py:2994-3004`; data in `families.py:161-162`, field at `:106-110`). Its writable
roots are then exactly its worktree and its own output directory, wherever the instance
lies. Both keys are in codex-cli 0.169.0's binary; `codex exec --help` documents `-c`.

Rejected: (a) only when the instance, the bundle root or the staging base lies under
`/tmp` or `$TMPDIR`. About 10 more lines (a temp-root overlap check, two code paths, a
second test), and it would still leave OTHER instances' bundles under `/tmp` open.
(b) Moving staging out of temp dirs only (iteration 5): does nothing for bundles under
`/tmp`, which the review showed. Cost of what I chose: a tool that writes a fixed `/tmp`
path fails inside a codex builder; tools honouring `TMPDIR` keep working. Named in docs 04
`:457-458`; behaviour at `:345-350`.

Tests: `test_the_system_temp_dirs_are_not_opened_to_it` (`:503`), with the inherited
`TMPDIR` pointed at the fixture's parent, which holds the instance; this fixture already
lies under the system temp dir. `test_do_confine.py:155-163` rewritten to match.

I did not check whether Claude Code's own sandbox opens more of `/tmp` than its
`/tmp/claude` dir. For the claude builder the bundle and the instance root are denied
explicitly either way (the live run's bundle was under `/tmp`).

### 9. Prompts still sent the outputs to the bundle

- `template/agents/builder.md.jinja:45-52`: the output directory (`$PDCA_DO_OUTPUT`) is the
  root for the three artifacts; the bundle is read-only to the builder.
- `template/AGENTS.md.jinja:20-25`: the builder writes into its output directory, never
  the bundle.
- NOT DONE: `template/.claude/agents/builder.md.jinja:16-17`. Claude Code refused my edit
  ("a sensitive file"; files under `.claude/agents` need an approval this headless
  session cannot give). I did not work around it, so the stale YAML comment is still in
  the tree. It is a comment only; the hook command is right. Replacement for lines 16-18:

      # Rooted at the project dir, NOT relative: the builder's Bash runs from
      # whatever directory it cd'd into (its output directory, the worktree), so
      # a relative path did not resolve there and the failing hook blocked ALL
      # Bash (exit 2). The driver seeds this hook into the builder's cwd, which is
      # $CLAUDE_PROJECT_DIR (#919).

- Test: `RolePromptsSendTheOutputsToTheOutputDirectory` (`:967`) reads the template (or a
  rendered instance's files). C4 counts `*.md.jinja` as non-behavioural, so it does not
  revert these files on its red leg; this cell is a guard, not part of the red.

## Existing tests changed this round

- `test_do_confine.py:155-163` (rewritten in iteration 5): the codex extra argv now ends
  with the two temp-root overrides.
- `test_builder_retry.py:280-281` (rewritten in iteration 5): the failed-builder scrub line
  is now `removed ["patch.diff"], which the failed builder wrote straight into the bundle.`
- `test_evidence_provenance.py`: two iteration-5 assertions changed on purpose (the cache
  is beside the output directory, `:340-346`; the codex grant is read with `_granted`,
  `:494`).
`test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py` are untouched and
pass (criterion d). Stub Do is unchanged. The other test files changed in iteration 5
(listed in its notes) are unchanged this round.

## Verification

All through the instance's own gate scripts, from the instance root, each under `timeout`.

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` + `PDCA_WORKTREE`):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: all nine changed
  test modules pass (`test_evidence_provenance`: 43 tests, 1 skipped, the live cell). Red:
  `test_evidence_provenance` fails 50 assertions, 0 errors, no load failure. The rewritten
  older modules show a few errors on the red leg (they call `_build_prompt(output_dir=…)`
  or read `PDCA_DO_OUTPUT`, which the old code lacks); none is a load failure.
- **Against iteration 5's production code** (my tests kept; `families.py`, `leaves.py`
  and the two prompt files swapped back to iteration 5, then restored, `git diff`
  byte-identical afterwards): 24 failures, 0 errors, one group per item — 2 cells for item
  1, 8 protected paths for item 2, the cache cells (3), the mode cell (4), the refused
  re-run (5), the telemetry cell (6), 4 argv cases and the string-spelling cell (7), the
  two codex cells (8), the two prompt cells (9).
- **T3** (`engine/scripts/run-suite.sh`): root suite 52 OK; driver suite 2,999 OK,
  3 skipped (iteration 5: 2,989).
- **T2** (`engine/scripts/run-docs-check.sh`): docs lint OK, 70 pages rendered, link audit
  OK.
- **C5** (`engine/scripts/run-prod-path.py`): the added test imports `pdca_harness`.
- **Live**: see the first section (5 runs, all passed).
- After the gates, `git diff` in the worktree is byte-identical to `patch.diff` (the new
  test is intent-added), and the bundle's `template/tests/test_evidence_provenance.py`
  equals the patch's.
- **Commit-ready**: the target has no formatter or linter config (no pre-commit, ruff,
  black or flake8 file; CI runs docs, render and DCO checks). `git diff --check` is clean,
  no changed Python line is over 100 characters, every changed file compiles.
  CONTRIBUTING requires `git commit -s` (DCO) at publish.

## Refuting my own test

- **(a) Genuine red? Yes.** C4's red leg reverts every production hunk and keeps the
  tests: 50 assertion failures in `test_evidence_provenance`, no errors, no load failure.
  Separately, the new cells fail against iteration 5's production code (24 failures, one
  group per carry-forward item). Cells that stay green without the fix are guards
  (nested test files copied, plan-advisory logs not held, codex needs no bwrap, the
  iterate cell, the argv cases that must print nothing, the prompt cells).
- **(b) Production path? Yes.** The cells drive the real `driver.advance` →
  `leaves.do_build` → `_do_build_command` → `worktree.ensure` (a real lane worktree off a
  local bare origin) → `_builder_launch` / `_git_metadata` / seeding → `_bring_in` /
  `_scrub_past_plan` / `_copy_in` → `state.state`; the opt-out cells load a real
  `pdca.toml`; the argv cells go through `families.resolve` / `own_sandbox_on`. Only the
  builder process is faked (`leaves._invoke_leaf_resilient`), as the brief specifies. The
  live cell runs the real `claude` under the real sandbox.
- **(c) Fixture includes the fault? Yes.** The fake builder plants a real
  `patch.diff/x/y` directory with `x` at 0555 next to `check-gates.json` and an accepted
  `SUMMARY.md`; writes a real error record before a refused re-run; stages files at 0600 /
  0700; the git cells have a real second lane worktree hanging off the same repository;
  the codex cell runs with the inherited `TMPDIR` pointing at the directory that holds the
  instance. The live cell attempts real writes into the bundle.

## For the human at sign-off

- **This host most likely cannot start a sandboxed Claude builder through the harness
  alone.** Without #950 (or the crpdca bwrap first on the builder's `PATH`), Claude Code
  uses `/usr/bin/bwrap`, the case the brief records failing here; with
  `failIfUnavailable` every Claude Do then refuses to start. I did not re-run it.
  Before this instance takes the release: land #950 and run its installer, or set
  `[leaves.builder] sandbox = false` (staging, `Edit` denies, the instance's rules, copy-in
  checks and the hold stay; an interpreter under Bash can then still write the bundle).
- **The headline property was exercised for real** (section 1), on this host, through the
  crpdca bwrap copy. Weigh that it was not the harness that found that bwrap, and that it
  was one host.
- **`template/.claude/agents/builder.md.jinja:16-17` still needs the comment change**
  above (item 9); my edit was refused.
- **#950 is not in this base.** Nothing here depends on it; the builder launch goes
  through `leaves._invoke` and will pick up its `PATH` rule.
- **Scope reversal vs. the tracker**: the issue title and body still describe the
  quarantine design. A tracker comment pointing at the iteration-3 ruling is a human step
  (brief "Supersedes"), not done here.
- **Size**: `patch.diff` is 221 KB (iteration 5: 183 KB; the backstop is 125 KB). Most of
  the growth is the nine fixes and their tests: `leaves.py` +11 KB, the test file
  +16 KB, `families.py` +4 KB, docs +3 KB.
- **Network** (unchanged from iteration 5): a sandboxed Claude builder has no network
  unless the instance grants domains; first-time hook installs need it (item 3).
- **Housekeeping**: inside the worktree's ignored `.cache/` I left `git-probe-919/` (the
  git experiment, with its own linked worktree) and `pdca-919/` (my saved diff, the
  gate/suite logs, the live-probe scripts and event logs, and the `bin/bwrap` link). The
  worktree's `git clean -ffdq` does not remove ignored files, so they stay until the lane
  is rebuilt or someone deletes them. The new test file is intent-added (`git add -N`) in
  the worktree's index so `git diff` includes it. Nothing was written outside the worktree
  and this bundle except the test runs' own temp dirs and the gate scripts' temp output.
