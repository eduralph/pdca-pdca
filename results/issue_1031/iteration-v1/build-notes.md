# Build notes — issue #1031 (codex builder: argv confinement, no bundle grant, temp roots off)

## Base

Built in `$PDCA_WORKTREE` at `f475324` (detached; `main` after the prerequisites merged).
`git log` shows `0304352` (#1029, PR #1039) as an ancestor, plus `b6e1973` (#920, PR #1051),
`1ea32c8` (#1052), `da3eec0` (#1053) and `d96d38a` (#1054, PR #1065). So this tree **is** the
folded base the brief asks for (`main` + #920 + #1052 + #1053 + #1054). `$PDCA_VERIFY_BASE` was not
set in my environment. Every `path:line` below is on this tree **after** the patch, unless it says
"base".

## What changed and why

### `template/src/pdca_harness/families.py`
- `FamilyProfile.temp_roots_off_argv` (`families.py:92-98`). This is the new temp-root field. Codex
  ships `-c sandbox_workspace_write.exclude_slash_tmp=true -c
  sandbox_workspace_write.exclude_tmpdir_env_var=true` (`:139-142`).
- `_STRING_LISTS` (`:101-104`) and the new check in `resolve` (`:184-189`). An override of a key in
  `_STRING_LISTS` must be a list of strings, or `resolve` raises
  `ValueError("families: [families.<name>] <key> must be a list of strings, got <type>")`. A list
  that holds a non-string reports `got list holding int`.
  - Only the new key is checked. Existing keys keep their pass-through (`:190`), and unknown keys
    are still skipped (`:182`).
- The version pin is now `Verified on codex-cli 0.172.0 (#291, #1031)` (`:137`). Before, it said
  `0.142.3` (base `families.py:122`).
- The codex reader (`:192-372`). It is pure and import-light (stdlib `json` and `re`).
  - `codex_options` (`:235`) reads argv the way clap does:
    - `--opt v` and `--opt=v`;
    - `-o v`, `-o=v` and `-ov`;
    - a cluster of short options, up to one that takes a value;
    - a valued option followed by another option has no value, so that next option is still
      read (fails closed);
    - `--` ends the reading.
  - `codex_config_pair` (`:311`) normalises TOML dotted keys. It splits on the first `=` and on
    `.` only outside quotes, unquotes each segment (basic strings get their escapes decoded,
    `\uXXXX` / `\UXXXXXXXX` included), and drops whitespace around `=` and `.`.
  - `codex_argv_unconfined` (`:320`) is the order-independent rule. The argv reads as confined
    only if all of these hold:
    - there is at least one mode signal, and every one is `workspace-write` or `read-only`;
    - both temp-root keys are `true` and never anything else;
    - no option from `_CODEX_OFF` (`:212`) is present;
    - no `-c profile` is present;
    - no other `-c` key contains `sandbox` or `permission`, except
      `sandbox_workspace_write.network_access`;
    - there is no `--`.
  - `codex_dirs` (`:369`) returns the `--add-dir` / `--cd` / `-C` values.

### `template/src/pdca_harness/leaves.py`
- `_spawn_head` (`leaves.py:196`) and `_stream_on` (`:207`) pull `_invoke`'s argv composition into
  shared helpers. `_invoke` now calls them (`:791`, `:861`), so the spawn and the screen cannot
  drift apart. Before, the code was inline at base `leaves.py:771-775` and `:844-845`.
- `_builder_launch` sends codex to `_codex_launch` (`:5761-5762`). It is reached only when
  `cwd_discovery` is off; a codex builder set to `cwd_discovery = true` still takes #1054's
  unconfined branch above it. The generic tail (`:5763-5771`) still grants gemini/other the
  bundle, as #230 did; only its comment changed.
- `_codex_launch` (`:5782`):
  - The grants are the output directory plus `_git_writes(links)`, minus what lies in the edited
    tree. The bundle is **not** granted.
  - It appends `profile.temp_roots_off_argv`.
  - It makes `<out>/tmp` and sets `env["TMPDIR"]` to it.
  - It computes `unconfined` with `_codex_unconfined`, and returns `_Launch(..., tmp=tmp)`.
- `_codex_unconfined` (`:5816`) screens the composed argv in `_invoke`'s order:
  - `leaf.argv`, then the role argv, then `_mapped_argv` (via `_spawn_head`);
  - then the driver's grants and the temp-root tail;
  - then `stream_argv` (`_BUILDER_STREAM = True`, `:5776`, mirroring `stream_json=True` at the
    call site, `:6222`).
  - The dir screen covers everything except the driver's own grants. Relative dirs are read
    against the cwd and against every absolute dir given; `~` is expanded. A dir is a hit when
    it covers, or lies inside, `cfg.root`, `cfg.bundle_root` or `d`, or the output base outside
    this Do's own output directory.
  - The reason starts with "the codex builder's argv …", so `_after_builder`'s line
    (`:5852`, its print at `:5864`) carries both `ran unconfined` and `codex`.
- `_git_writes` (`:5187`) is factored out of `_git_denies`, which now calls it (`:5179`, `:5184`).
  The writable set is identical to before. Claude's argv is unchanged, and
  `test_do_confine`'s claude cell still passes.
- `_Launch.tmp` (`:4890`) and `_drop_builder_tmp` (`:5804`). The removal sits in the **same
  `finally:`** that calls `_after_builder` (`:6231-6235`). That is before copy-in (`_bring_in`,
  `:3782`) and before every `_drop_output_dir` (`:3024`), so those see the directory as if the
  builder never wrote it.
  - `_drop_builder_tmp` never follows a link the builder put in its place (it unlinks it), and
    never raises. A leftover keeps the output directory for the report.

### Tests
- `template/tests/test_builder_sandbox_codex.py` (new) — the brief's fixture:
  - `_invoke_leaf_resilient` is monkeypatched to record `workdir`, `extra_argv`, `env`, `kw` /
    `drop_env`, and the call count;
  - `driver.advance` runs from PLANNED in a lane, with the instance root beside the checkout.
  - The cells (subTests) are:
    - grants, plus a gemini guard;
    - the TMPDIR lifecycle × {success, failure returned, raise};
    - confined spellings that print no line (each also asserts the temp-root flags and that no
      bundle is granted, so the cell is red pre-fix);
    - mixed channels / order / quoted key / no signal;
    - `danger-full-access` in 12 spellings;
    - 22 off/widening rows;
    - 12 dir rows (absolute, `=`, attached `-C`, relative `../instance`, `/`, the output base and
      a sibling inside it, the bundle root, a bundle);
    - 3 composed-argv override cells (`effort_argv` + `effort`, `stream_argv`,
      `temp_roots_off_argv`);
    - validation (bare string, list holding an int).
- `template/tests/test_do_confine.py:134` — the #230 test is rewritten to the new contract:
  output dir, lane git dir, `objects`, and the temp flags, with no bundle and
  `TMPDIR=<out>/tmp`.

### Docs / template
- `docs/04-do.md`: a new section "How the codex builder is confined (issue #1031)". It covers the
  rule and the residuals: config-file `writable_roots`, profiles, and feature toggles not
  screened. The stale "codex on top of the bundle" text and the "until #1031 lands" text are
  updated.
- `docs/09-configuration-reference.md`: a `temp_roots_off_argv` row.
- `template/pdca.toml.jinja`: the codex builder comment no longer says the bundle is granted. A
  commented `temp_roots_off_argv` key is added to the `[families.mycli]` example.

## Choices, and what I ruled out

- **Grants: the tree's git dirs.** The brief says the builder "keeps … the tree's git dirs". On
  base, codex got only `[--add-dir <bundle>, --add-dir <out>]` (base `leaves.py:5739`), so for a
  lane it never had them. Its commits in a lane would fail under `workspace-write`, because the
  lane git dir lives under the primary `.git`.
  - I grant exactly what claude gets writable (`_git_writes`: the lane git dir and
    `<common>/objects`).
  - Codex has no deny list. What git reads there as a repository's location or settings
    (`commondir`, `gitdir`, `config.worktree`, HEAD) is still audited once the builder stops
    (#1029/#1052).
  - **Human may prefer** not to grant this; dropping it is a 1-line change in `_codex_launch`
    (`grants = [staging]`) plus 2 lines in each test.
- **The dir screen skips the driver's own grants.** It is not literally "the composed argv".
  The brief scopes the dir row to "a builder-argv `--add-dir` / `-C` / `--cd`". The driver's
  grants are its own output directory and the git dirs, which lie in the target checkout, not
  the instance.
  - The temp-root tail and `stream_argv` **are** dir-screened, so an override that injects
    `--add-dir` is caught.
  - Mode/off reading covers the whole composed argv, grants included.
- **Codex-keyed, not data-driven.** v5 (`issue_977/iteration-v5/patch.diff`) declared
  `sandbox_on_argv` / `sandbox_off_argv` / `config_flags` / … as profile fields. I did not reuse
  that shape.
  - The brief's rule is order-independent, across channels, with TOML key normalisation. That
    does not fit "spelling lists" without the parser hard-coding codex semantics anyway.
  - Six override-able spelling lists would also let an instance switch the screen off by
    config.
  - Cost of the v5 shape: about 120 lines of profile fields + `_overrides_normalized` /
    `_values_split` / `_mode_options` / `_has_run` (v5 diff lines 639-944), versus a ~180-line
    table-driven reader keyed on the codex name. That matches the existing
    `_claude_builder(profile)` name check (`leaves.py:4893`).
  - Reused from v5: the idea of `_overrides_normalized` (in `codex_config_pair`), `_values_split`
    (in `codex_options`' attached-value handling), `argv_dirs` + `widening` (in `codex_dirs` and
    the relative/`~`/multi-base reading in `_codex_unconfined`), and `_SANDBOX_WORDS` as the
    fail-closed catch-all (`_CODEX_SANDBOX_WORDS`).
  - Replaced: v5's last-value-wins rule.
  - Fixed: the `-p`, `-c profile=` and `-o` holes.
- **Requiring both temp-root keys = `true` to read as confined.** The brief says a confined argv
  carries them. Requiring them also catches an instance that empties `temp_roots_off_argv`. The
  "alone" cells still print no line, because the driver always appends them.
- **A `--` anywhere reads as unconfined.** The driver appends its flags after `leaf.argv`, so a
  `--` in it would turn them into positionals.
- **The validation error surfaces wherever the profile is read.** That is Do launch, `_invoke`,
  and also `pdca doctor` (`doctor.py:349`). A malformed `temp_roots_off_argv` therefore makes
  doctor raise rather than report. This follows the brief's "raises `ValueError` from
  `resolve`"; I left the existing keys' pass-through alone.

## Evidence the brief asks for (codex-cli)

```
$ codex --version
codex-cli 0.172.0
```

The `codex exec --help` line for every flag in the table:
```
  -c, --config <key=value>   Override a configuration value … The `value` portion is parsed as TOML …
                             Examples: … `-c 'sandbox_permissions=["disk-full-read-access"]'` …
  -s, --sandbox <SANDBOX_MODE>  … [possible values: read-only, workspace-write, danger-full-access]
  -p, --profile <CONFIG_PROFILE_V2>  Layer $CODEX_HOME/<name>.config.toml on top of the base user config
      --dangerously-bypass-approvals-and-sandbox  Skip all confirmation prompts and execute commands without sandboxing …
      --dangerously-bypass-hook-trust  Run enabled hooks without requiring persisted hook trust …
  -C, --cd <DIR>             Tell the agent to use the specified directory as its working root
      --worktree             Run the session in a new managed Git worktree
      --add-dir <DIR>        Additional directories that should be writable alongside the primary workspace
      --trust                Save trust for this project and future chats, including MCP commands outside the sandbox …
  -o, --output-last-message <FILE>  Specifies file where the last message from the agent should be written
      --remote <ADDR>        Connect to an existing app server
      --json                 Print events to stdout as JSONL
```
Also present, and **not** in the table: `--enable` / `--disable <FEATURE>` (an out-of-scope
residual), `--remote-auth-token-env`, `--strict-config`, `--ignore-user-config`,
`--ignore-rules`, `--approve-for-me` (see NEEDS-HUMAN below), `--image`, `--model`, `--oss`,
`--local-provider`, `--thread-source`, `--cyber-access-program`, `--skip-git-repo-check`,
`--ephemeral`, `--output-schema`, `--color`.

Alias probe: `codex exec <alias> --help`. ACCEPTED means the help printed; REJECTED means
"unexpected argument".
```
--yolo => ACCEPTED            (added to the bypass row: its own cell, `["--yolo"]`)
--full-auto --dangerously-bypass-sandbox --bypass-sandbox --no-sandbox --sandbox-mode
--sandbox-policy --config-override --profile-v2 --config-profile --cwd --dir --workdir --output
--last-message --output-last-message-file --add-directory --add-dirs --writable-root
--trust-project --trusted --bypass-hook-trust --remote-addr --remote-url --worktrees
--managed-worktree --permissions --approve  => REJECTED
```
Prefix inference (clap `infer_long_args`) is off. Each of these was REJECTED with "tip: a similar
argument exists": `--sand`, `--dangerously-bypass-approvals`, `--prof`, `--conf`, `--output-last`,
`--add`, `--remot`, `--work`, `--tru`.

Every spelling in the table is ACCEPTED by `codex exec … --help`: `--sandbox v`,
`--sandbox=v`, `-s v`, `-s=v`, `-sv`, `-c k=v`, `-ck=v`, `-c=k=v`, `--config k=v`,
`--config=k=v`, `-p x`, `--profile x`, `--profile=x`, `-px`, `-o f`,
`--output-last-message f`, `-of`, `--remote a`, `--remote=a`, `--worktree`, `--add-dir d`,
`--add-dir=d`, `-C d`, `-Cd`, `--cd d`, `--cd=d`, `--trust`,
`--dangerously-bypass-hook-trust`, `--dangerously-bypass-approvals-and-sandbox`.

The three `codex sandbox` commands, run with cwd = `$PDCA_WORKTREE`, outside the bundle dir
(`S` = `codex sandbox -c 'sandbox_mode="workspace-write"' -c
sandbox_workspace_write.exclude_slash_tmp=true -c
sandbox_workspace_write.exclude_tmpdir_env_var=true`):
```
$ S cat <bundle>/brief.md | head -2
- **Slug:** builder-sandbox-codex-argv-confinement
- **Defect / goal:** #230 gives the codex builder the bundle as an extra writable root, …
rc=0
$ S touch <bundle>/x
touch: cannot touch '/home/eddie/development/pdca-harness/pdca-pdca/results/issue_1031/x': Read-only file system
rc=1
$ S touch ./.codex-sandbox-probe        (in cwd)
rc=0
$ S touch /tmp/pdca-1031-probe          (temp root, outside cwd)
touch: cannot touch '/tmp/pdca-1031-probe': Read-only file system
rc=1
```

NEEDS-HUMAN uncovered channel: `codex exec --approve-for-me` ("Route approval requests through automatic review using the workspace-write sandbox"). It is shown by `codex exec --help` on 0.172.0, and no row of the brief's table covers it, so per the brief it gets no code. v5 counted it as off: with a reviewer model set, a model can approve a command's request to run unsandboxed. The same applies to its config spelling `-c approvals_reviewer=…`. The human should rule whether it joins the off table in a follow-up.

## Red → green (project runner)

I ran `engine/scripts/run-verify.sh` (the C4 gate) with `PDCA_BUNDLE` set to this bundle and
`PDCA_WORKTREE` set to the lane:
```
== C4 green leg: … test_builder_sandbox_codex.py test_do_confine.py
Ran 14 tests … OK  /  Ran 3 tests … OK
== C4 red leg: bundle test(s) with the production change reverted
Ran 14 tests … FAILED (failures=65)  /  Ran 3 tests … FAILED (failures=1)
PDCA-EVIDENCE: C4 PASS — red without the fix, green with it
```
The red leg has no `ERROR`, only `FAIL`: every red is an AssertionError. The test imports only
`driver`, `families`, `leaves`, `state` and `config`, all on `main`, and touches no new symbol at
import.

## Refuting my own test

- **(a) Genuine red?** Yes. With the production hunks reverted (run-verify's red leg), every
  codex cell fails (65 subTest failures across 13 codex tests, plus the rewritten #230 test).
  - The confined-spelling cell is red too: it also asserts the temp-root flags and no bundle
    grant.
  - The gemini cell stays green both ways, by design (an over-reach guard).
- **(b) Production path?** Yes. `driver.advance` runs the real `do_build` → `_do_build_command`
  → `_builder_launch` / `_codex_launch` → `_codex_unconfined` → the real
  `families.codex_argv_unconfined`.
  - The real lane is made with git; the real `_after_builder` prints the line; the real
    `finally:` removes TMPDIR; the real copy-in and `_drop_output_dir` run.
  - Only the process spawn (`_invoke_leaf_resilient`) is faked, as the brief's fixture
    prescribes.
- **(c) Fixture includes the fault?** Yes.
  - Each off/widening cell puts the offending flag into the builder argv, or into a
    `[families.codex]` override (`effort_argv` with `effort="high"`, `stream_argv`,
    `temp_roots_off_argv`), and the screen reads it from the composition.
  - The TMPDIR cells really write `$TMPDIR/scratch`.
  - The grant cell runs a real lane, whose git dir lies outside the tree.

## Other observations

- Full template suite (`PYTHONPATH=src python3 -m unittest discover -s tests`, run from
  `template/`): 3737 tests, 1 failure.
  - The failure is
    `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
    (claude, interactive): `PATH` differs.
  - It is **pre-existing**: it fails identically with my `template/src` hunks reverted. It comes
    from this host's PATH and is unrelated.
- Root suite (`.venv/bin/python3 -m unittest discover -s tests`, run from the worktree root):
  52 tests, 1 failure, `test_render_and_run.RenderAndRun.test_render_then_slice`. It runs the
  rendered template's suite, and the only failure inside it is the same pre-existing
  `PublisherLeafEnvironment` `PATH` test above. No root test pins the `pdca.toml.jinja` lines
  I changed.
- The docs gate (`engine/scripts/run-docs-check.sh`) is clean: lint OK, render and link audit OK.
- `gitleaks stdin` over `patch.diff`: no leaks. That is the target's only commit hook besides
  the machine-local-files filter, which none of these paths match.
- Stray files I could not clean up (cleanup is the harness's, not mine):
  - `$PDCA_WORKTREE/.codex-sandbox-probe`, the empty file from the "touch in cwd" sandbox
    probe. It is **not** in `patch.diff`, which lists its paths explicitly.
  - `results/issue_1031/.verify-run.log`, the captured run-verify output.
