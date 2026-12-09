# Build notes — issue #1031, iteration 2 (codex builder: argv confinement, no bundle grant, temp roots off)

## Base

I built in `$PDCA_WORKTREE`, detached at `f475324` (`origin/main`). `git merge-base --is-ancestor`
confirms that `0304352` (#1029), `b6e1973` (#920), `1ea32c8` (#1052), `da3eec0` (#1053) and
`d96d38a` (#1054) are all ancestors of `HEAD`. This tree is therefore the folded base the brief
names (`main` + #920 + #1052 + #1053 + #1054). `$PDCA_VERIFY_BASE` was not set in my environment.

Line numbers below are on the patched tree unless marked "base", which means `f475324` itself.
I started from the iteration-1 patch (`iteration-v1/patch.diff`), which still applied cleanly,
and changed it as described below.

## The carry-forward, item by item

### 1. C5: count only keys codex actually reads as confinement evidence

**What was wrong.** Iteration 1 case-folded and TOML-normalised every `-c` key, then counted it
as a confining signal. Codex compares keys exactly as written, so a key codex ignores could
make the screen read "confined" when codex was not.

**Codex's actual behaviour, measured on codex-cli 0.172.0.** I ran `codex sandbox` in this
Do, with cwd `$PDCA_WORKTREE/.cache/codex-1031-probe/cwd`. The default policy with no
`sandbox_mode` is read-only. A key codex reads therefore makes a cwd `touch` succeed, and a key
it ignores leaves it refused.

| `-c …` | `touch ./p` |
|---|---|
| *(none)* | `Read-only file system`, rc 1 |
| `sandbox_mode=workspace-write` | rc 0 (read) |
| `sandbox_mode="workspace-write"` | rc 0 (read) |
| `' sandbox_mode = workspace-write'` | rc 0 (read: codex trims the whole key) |
| `'"sandbox_mode"=workspace-write'` | `Read-only file system`, rc 1 (**ignored**) |
| `"'sandbox_mode'=workspace-write"` | `Read-only file system`, rc 1 (**ignored**) |
| `SANDBOX_MODE=workspace-write` | `Read-only file system`, rc 1 (**ignored**) |
| `Sandbox_Mode=workspace-write` | `Read-only file system`, rc 1 (**ignored**) |
| `sandbox_mode=WORKSPACE-WRITE` | `Error: unknown variant \`WORKSPACE-WRITE\` … in \`sandbox_mode\``: refuses to start |

The temp-root keys behave the same way. I tested this with `TMPDIR` set to a sibling of cwd
(inside `.cache`), under `-c sandbox_mode=workspace-write`, using `touch $TMPDIR/t`:

| extra `-c …` | `touch $TMPDIR/t` |
|---|---|
| *(none)* | rc 0: TMPDIR is a writable root by default |
| `sandbox_workspace_write.exclude_tmpdir_env_var=true` | `Read-only file system`, rc 1 (read) |
| `' sandbox_workspace_write.exclude_tmpdir_env_var = true '` | rc 1 (read) |
| `sandbox_workspace_write={exclude_tmpdir_env_var=true}` | rc 1 (read: whole table) |
| `SANDBOX_WORKSPACE_WRITE.EXCLUDE_TMPDIR_ENV_VAR=true` | rc 0 (**ignored**) |
| `'"sandbox_workspace_write"."exclude_tmpdir_env_var"=true'` | rc 0 (**ignored**) |
| `'sandbox_workspace_write . exclude_tmpdir_env_var = true'` | rc 0 (**ignored**) |
| `sandbox_workspace_write.exclude_tmpdir_env_var="true"` | error `in sandbox_workspace_write.exclude_tmpdir_env_var`: refuses to start |
| `…exclude_tmpdir_env_var=false` | rc 0 |

So codex splits a `-c` value at its first `=` and trims the blanks around each side. It then
splits the key on `.` with no unquoting and compares it case-sensitively. Only the value is
parsed as TOML.

**The fix (`template/src/pdca_harness/families.py`).** The screen now reads each key two ways:

- **As codex reads it.** `codex_config_as_read` (`families.py:326`) splits at the first `=` and
  strips only the ASCII blanks (`_CODEX_BLANKS`, `:234`). Those are a subset of what Rust's
  `str::trim` strips, so a key read here is always one codex reads too. Only this reading counts
  as confinement evidence:
  - a `sandbox_mode` key goes on the `read` list (`:377`);
  - a temp-root key counts as kept only when its raw value is exactly `true` (`:383-386`).
- **Normalised.** The broad reading from iteration 1, `codex_config_pair` (`:315`), unquotes
  each segment, drops the blanks around `=` and `.`, and case-folds. Every key it maps to
  `sandbox_mode` or a temp key still has to be confined (`:375-386`, `:396-403`). A quoted or
  case-changed key can therefore only make the screen stricter.
- **The `casefold()` substring check** for "sandbox"/"permission" keys is unchanged. As the
  finding says, matching more keys there only makes the result stricter.
- **The reason names the keys codex ignored** (`:404-406`). Example:
  `carries no sandbox mode codex reads (…), so codex runs under whatever its config says; codex
  ignores \`SANDBOX_MODE\`: it reads a config key as written, quotes and case included`.

**Cells.** `test_keys_codex_ignores_are_no_confinement` (`test_builder_sandbox_codex.py:301`)
expects one unconfined line for each of:

- the finding's own cell, `["codex", "exec", "-c", "SANDBOX_MODE=workspace-write"]`;
- `'"sandbox_mode"="workspace-write"'`;
- `"'sandbox_mode'='read-only'"`;
- `--config Sandbox_Mode=workspace-write`;
- three `temp_roots_off_argv` overrides whose `exclude_slash_tmp` key codex does not read
  (upper case, quoted segments, blanks around `.`).

`test_confined_spellings_print_no_line` (`:277`) gains two cells that must print no line:

- `' sandbox_mode = workspace-write'`, which codex reads;
- `-s workspace-write -c SANDBOX_MODE=workspace-write`. The ignored key is harmless here, so
  there is no false positive.

**For the human: this also settles deferred finding C1 (quoted keys) in the fail-closed
direction.** The brief says `-c '"sandbox_mode"=…'` and `-c ' sandbox_mode = …'` "are the same
signal (`-c` parses its value as TOML)". The measurements above show that holds for the value
and for outer blanks, but not for a quoted key: codex ignores it.

- I kept the brief's normalisation for the direction where it is safe. A quoted, case-changed or
  spaced key with an off value still prints the line, which satisfies the brief's
  `-c '"sandbox_mode"="danger-full-access"'` cell.
- I dropped it for the direction where it fails open. Such a key is no longer evidence of
  confinement.
- Every brief cell still holds.
- To go back to the brief's literal reading, change the two `exact` comparisons
  (`families.py:377`, `:383-386`) to use `folded`, and drop the 4 + 3 subtests in
  `test_keys_codex_ignores_are_no_confinement`. That reintroduces the fail-open the C5 finding
  describes.

### 2. "One setting is stated twice": `_BUILDER_STREAM` vs a literal `stream_json=True`

The launch now passes `stream_json=_BUILDER_STREAM` (`leaves.py:6243`; base `leaves.py:6113` had
a literal `True`). The codex launch composes its screened argv from the same constant
(`leaves.py:5821`). Item 3 removes the deeper cause of this drift.

### 3. T5: screen the arguments actually spawned, including for an interactive codex builder

**What was wrong.** Iteration 1 rebuilt `_invoke`'s composition beside it, using `_spawn_head`
plus its own `_stream_on(profile, …)`. That copy appended the stream flags whatever the builder
was. `_invoke` appends them only in its headless branch (base `leaves.py:844-847`).

So for an interactive codex builder whose only sandbox mode came from a `stream_argv` override,
the screen saw `-s workspace-write` but the spawn did not, and no line was printed. The
interactive spawn also appends the family's `seed_separator` (base `leaves.py:809`), which the
copy never read. A `[families.codex] seed_separator = "--yolo"` therefore reached the spawn
unscreened.

**The fix: one composition, used by both the spawn and the screen.**

- `_spawn_argv` (`leaves.py:205`) builds the leaf's own command line, up to an interactive
  seed. It is `_invoke`'s former inline code (base `:772-775`, `:809`, `:844-847`) moved
  verbatim, in its original order:
  - argv;
  - role argv;
  - the model/effort mapping;
  - the caller's `extra_argv`;
  - the stream flags when the leaf runs on its stream (`_stream_on`, `:230`, which now also
    requires `not leaf.interactive`);
  - for an interactive leaf, the seed separator (`:219-226`; the #396 comment moved with it).
- `_role_argv` (`:177`) is the role-argv half of `_role_injection`, with no file read.
  `_role_injection` now calls it (`:142-143`), so the screen composes the role argv without
  reading the role file twice or printing its divergence warning twice. That was the advisory's
  "rebuilds the role argv its own way" note.
- **`_invoke` spawns what `_spawn_argv` returns** (`:814-818`).
  - The interactive branch appends only the seed (`:850`, `:855`).
  - The headless branch's own stream append is gone (base `:844-847`).
  - The final argv is byte-identical to before:
    - headless: `cap + own + stream`;
    - interactive: `cap + own + sep + [seed]`.
  - Evidence: the full template suite (3741 tests) shows no new failure, including
    `test_seed_spill`'s spawn-argv cells and `test_families`' role cells.
- **The codex screen calls the same `_spawn_argv`** (`_codex_launch`, `leaves.py:5821`). It uses
  the same `extra`, `_BUILDER_STREAM`, `builder` and `profile` the launch hands `_invoke`.
  `_codex_launch` now returns that profile in `_Launch.profile` (`:5822-5823`), so the spawn
  runs on the exact profile object the argv was read on.
- **A `--` counts against confinement only when words follow it** (`families.py:363`;
  `codex_options` now returns the words after it). An interactive seed separator of `--` ends
  the screened argv and cuts nothing off.

**Cells.** `CodexSpawnedArgv` (`test_builder_sandbox_codex.py:377`) goes one level below the
brief's fixture:

- The real `_invoke_leaf_resilient` and `_invoke` run. They spawn a stand-in builder, a
  `/bin/sh` script that records `"$@"` NUL-separated and stages the outputs. What it records is
  the spawned argv.
- `:412` (interactive, mode only in `stream_argv`): the spawned words hold no `--json` or `-s`,
  and one line is printed.
- `:421` (interactive, `seed_separator = "--yolo"`): `--yolo` is spawned right before the seed,
  and one line is printed.
- `:427` (confined, headless and interactive): no line. The temp flags are spawned. `--json` ends
  the headless argv and is absent from the interactive one.

### 4. T3: the host-dependent runtime failures

These are not caused by this patch. I could not clear them in scope; the root cause is below.

- **The only T3 failure on this host** is
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`family='claude', interactive=True`): `['PATH'] != []`. It appears once in each T3 leg:
  - in the driver suite;
  - inside the root suite's `test_render_then_slice`, which runs the rendered driver suite.
- **It fails identically on the untouched base.** I extracted `git archive HEAD template` into
  `$PDCA_WORKTREE/.cache/base-1031` and ran it there: `FAILED (failures=1)`.
- **Cause.** This host has the #950 installer's root-owned bwrap copy at
  `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`.
  - For a claude-family leaf, `_with_sandbox_bin` puts that directory on the leaf's PATH (base
    `leaves.py:683-697`, applied in `_invoke` at base `:787`).
  - The publisher's git check asks `git --version` without it.
- **Proof.** On the base, with `leaves.SANDBOX_BIN_DIR` patched to a nonexistent path for that
  one test, the test passes (`Ran 1 test … OK`).
- **The reviewer's other failure** (`test_leaf_sandbox_install.py:1299`,
  `test_real_installed_copy_nests`) passes on this host: 59/59 on the base. It needs nested user
  namespaces, which the reviewer's sandbox lacked. It is host-dependent the other way round.
- Neither failure is in #1031's scope. The rubric says an out-of-scope finding gets an issue
  reference, not an in-PR fix.

NEEDS-HUMAN out-of-scope follow-up: `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive) fails on any host where `sandbox_bin_dir()` trusts the #950 copy. The publisher's git check (#932) does not apply `_with_sandbox_bin` as `_invoke` does for a claude leaf. It is pre-existing on `f475324`, and the T3 gate stays red on such hosts until it is fixed. Please open an issue against #950/#932.

### Advisory notes from iteration 1, also handled

- **Dir grants are screened on a split argv.** The dir screen now reads the one composed argv,
  the driver's own grants included (`_codex_unconfined`, `leaves.py:5838`).
  - A relative dir is resolved against the cwd and against any `-C` / `--cd` given
    (`:5853`, `:5858`). It is no longer resolved against every absolute `--add-dir`: with the
    driver's output-dir grant in the argv, that would have flagged any harmless
    `--add-dir ../x`.
  - New cell: `-C <primary>/sub --add-dir ../../instance` (`test_builder_sandbox_codex.py:361-362`).
- **The stale `pdca.toml.jinja` comment.** It still said codex writes its artifacts "in the
  bundle dir". It now names its Do output directory (`template/pdca.toml.jinja:527-533`).
- **The `-c` trust route** (`projects.<path>.trust_level`). See the NEEDS-HUMAN list below.

## What changed (patched tree)

### `template/src/pdca_harness/families.py`

- `FamilyProfile.temp_roots_off_argv` (`:92-98`). The codex values are at `:139-142`.
- `_STRING_LISTS` (`:104`) and the new validation in `resolve` (`:184-189`). Only the new key is
  checked; existing keys keep their pass-through (`:190`) and unknown keys are still skipped.
- The version pin now reads `Verified on codex-cli 0.172.0 (#291, #1031)` (`:137`; base `:122`
  said 0.142.3).
- The codex reader (`:194-413`):
  - `codex_options` (`:238`), the clap-shaped option reader;
  - `codex_config_pair` (`:315`), the broad reading;
  - `codex_config_as_read` (`:326`), codex's reading;
  - `codex_argv_unconfined` (`:337`), the order-independent rule;
  - `codex_dirs` (`:410`).

### `template/src/pdca_harness/leaves.py`

- `_role_argv` (`:177`), and its use in `_role_injection` (`:142-143`).
- `_spawn_argv` (`:205`) and `_stream_on` (`:230`). `_invoke` now uses them (`:814-818`, `:850`,
  `:855`) in place of the base inline composition (`:772-775`, `:809`, `:844-847`).
- `_Launch.tmp` (`:4910`), and the `_Launch.profile` comment (`:4907-4908`).
- `_git_writes` (`:5207`), factored out of `_git_denies` (`:5178`). Claude's grants are unchanged.
- `_builder_launch` routes codex to `_codex_launch` (`:5781-5782`). The generic tail still grants
  gemini the bundle (#230), as at base `:5739`. Only its comment changed.
- `_BUILDER_STREAM` (`:5796`) and `_BUILDER_TMP` (`:5799`).
- `_codex_launch` (`:5802`):
  - grants: the output directory, plus `_git_writes` minus what lies in the edited tree, and
    **no bundle**;
  - the temp-root tail from the profile;
  - `<out>/tmp` created and put in `TMPDIR`;
  - the screen of `_spawn_argv(…)`;
  - `_Launch(…, profile, tmp=tmp)`.
- `_drop_builder_tmp` (`:5826`) runs in the same `finally:` that calls `_after_builder`
  (`:6254-6256`). That is before copy-in (`_bring_in`, `:3801`) and before every
  `_drop_output_dir` (`:3043`). This is the brief's `finally:` (base `:6117-6122`).
- `_codex_unconfined` (`:5838`). Its reason starts "the codex builder's argv …" (`:5868`), so
  the line `_after_builder` (`:5871`) prints carries both `ran unconfined` and `codex`.
- `stream_json=_BUILDER_STREAM` at the launch (`:6243`).

### Tests

- `template/tests/test_builder_sandbox_codex.py` (new, 18 tests; `CodexArgvReading` alone runs 67 subtest cells) uses the
  brief's fixture, plus `CodexSpawnedArgv` (item 3). The classes:
  - `CodexGrants` (`:199`);
  - `CodexTempRoots` (`:223`): flags, `TMPDIR`, and success / failure / raise lifecycle cells;
  - `CodexArgvReading` (`:266`): confined spellings; mixed channels; ignored keys (new);
    `danger-full-access` in 12 spellings; 22 off / widening rows; 13 dir rows; 3 composed-argv
    override cells;
  - `CodexSpawnedArgv` (`:377`, new);
  - `CodexProfileValidation` (`:442`).
- `template/tests/test_do_confine.py:134`: the #230 test is rewritten to the new contract (unchanged
  from iteration 1).

### Docs and template

- `docs/04-do.md:1059`, the section "How the codex builder is confined":
  - the composition is now the spawn's own, the interactive case included;
  - a new paragraph on how codex reads a `-c` key (`:1095`);
  - a `--` counts only when words follow it;
  - relative dirs are resolved against the cwd and `-C`;
  - the residuals (`:1109`) are unchanged.
- `docs/09-configuration-reference.md:196`, the `temp_roots_off_argv` row: an override must
  spell each key as codex reads it.
- `template/pdca.toml.jinja:527-533` (the codex builder comment) and `:772-776` (the commented
  key).

## Choices, and what I ruled out (with costs)

- **One composition function vs. mirroring `_invoke`'s branches in the screen.**
  - Mirroring would have been about a 3-line edit in `_codex_unconfined`:
    `… if not builder.interactive and _stream_on(…)` plus a separator line. That is still a
    second copy of `_invoke`'s branching, which is exactly the drift class T5 and item 2 flag.
  - The shared function costs about 40 changed lines in `_invoke` / `_role_injection`. It
    removes the copy, and the screen cannot diverge from the spawn without the spawn changing
    too.
- **Passing `profile` in codex's `_Launch`.** `_invoke` would resolve an equal profile anyway
  (`families.resolve` on the same `cfg.families`). Passing the object makes "spawned on what was
  read" literal. It is one argument.
- **Kept from iteration 1, not re-litigated:**
  - the codex-keyed reader rather than v5's data-driven spelling lists (about 180 lines vs about
    120 lines of profile fields plus helpers in v5);
  - the git-dir grants (`_git_writes`), which make codex's commits in a lane work;
  - both temp keys are required for "confined".
- **Not done: top-level placement.** The screen does not try to tell where an option sits
  relative to the `exec` subcommand. See the NEEDS-HUMAN note below; it is outside the
  enumerated table, and I could not verify codex's behaviour there without a model run.

## Evidence the brief asks for (codex-cli), re-run in this Do

```
$ codex --version
codex-cli 0.172.0
```

`codex exec --help` (full text in `$PDCA_WORKTREE/.cache/codex-1031-probe/exec-help.txt`), the
line for every flag in the table:
```
  -c, --config <key=value>   Override a configuration value that would otherwise be loaded from `~/.codex/config.toml`. Use a dotted path (`foo.bar.baz`) to override nested values. The `value` portion is parsed as TOML. If it fails to parse as TOML, the raw string is used as a literal.  Examples: - `-c model="o3"` - `-c 'sandbox_permissions=["disk-full-read-access"]'` - `-c shell_environment_policy.inherit=all`
      --remote <ADDR>        Connect to an existing app server
  -p, --profile <CONFIG_PROFILE_V2>  Layer $CODEX_HOME/<name>.config.toml on top of the base user config
  -s, --sandbox <SANDBOX_MODE>  Select the sandbox policy to use when executing model-generated shell commands [possible values: read-only, workspace-write, danger-full-access]
      --dangerously-bypass-approvals-and-sandbox  Skip all confirmation prompts and execute commands without sandboxing. EXTREMELY DANGEROUS. …
      --dangerously-bypass-hook-trust  Run enabled hooks without requiring persisted hook trust for this invocation. DANGEROUS. …
  -C, --cd <DIR>             Tell the agent to use the specified directory as its working root
      --worktree             Run the session in a new managed Git worktree
      --add-dir <DIR>        Additional directories that should be writable alongside the primary workspace
      --trust                Save trust for this project and future chats, including MCP commands outside the sandbox. Persists even with --ephemeral. …
      --json                 Print events to stdout as JSONL
  -o, --output-last-message <FILE>  Specifies file where the last message from the agent should be written
```

Also in the help, and not in the table:
- `--enable` / `--disable <FEATURE>` (an out-of-scope residual);
- `--remote-auth-token-env`, `--strict-config`, `--ignore-user-config`, `--ignore-rules`;
- `--approve-for-me` (NEEDS-HUMAN below);
- `-i/--image`, `-m/--model`, `--oss`, `--local-provider`, `--thread-source`,
  `--cyber-access-program`, `--skip-git-repo-check`, `--ephemeral`, `--output-schema`, `--color`;
- the subcommands `resume`, `fork`, `review`.

**Alias probe** (`codex exec <alias> --help`). ACCEPTED means the help printed; REJECTED means
"unexpected argument".
```
--yolo => ACCEPTED        (in the bypass row, its own cell: ["--yolo"])
REJECTED: --full-auto --dangerously-bypass-sandbox --bypass-approvals-and-sandbox
  --dangerously-skip-permissions --no-sandbox --sandbox-mode --sandbox-policy --config-override
  --profile-v2 --config-profile --cwd --dir --workdir --output --last-message
  --output-last-message-file --add-directory --add-dirs --writable-root --trust-project --trusted
  --bypass-hook-trust --remote-addr --remote-url --worktrees --work-tree --managed-worktree
  --permissions --permission-profile -P --approve --auto-approve --ask-for-approval -a --search
```

**Prefix inference is off.** These were all REJECTED: `--sand`, `--dangerously-bypass-approvals`,
`--prof`, `--conf`, `--output-last`, `--add`, `--remot`, `--work`, `--tru`, `--yol`.

**Every attached or `=` spelling in the table is ACCEPTED by `codex exec … --help`:**
`-s=workspace-write`, `-sworkspace-write`, `--sandbox=workspace-write`,
`-c=sandbox_mode=read-only`, `-csandbox_mode=read-only`, `--config=sandbox_mode=read-only`,
`-pwide`, `--profile=wide`, `-o/dev/null`, `--remote=ws://127.0.0.1:1`, `-C/tmp`, `--cd=/tmp`,
`--add-dir=/tmp`.

**The brief's three `codex sandbox` commands.** I ran them with cwd
`$PDCA_WORKTREE/.cache/codex-1031-probe/cwd`, which is outside the bundle dir, with
`S` = `codex sandbox -c 'sandbox_mode="workspace-write"' -c
sandbox_workspace_write.exclude_slash_tmp=true -c sandbox_workspace_write.exclude_tmpdir_env_var=true`:
```
$ S cat <bundle>/brief.md | head -2
- **Slug:** builder-sandbox-codex-argv-confinement
- **Defect / goal:** #230 gives the codex builder the bundle as an extra writable root, …
rc=0
$ S touch <bundle>/x
touch: cannot touch '/home/eddie/development/pdca-harness/pdca-pdca/results/issue_1031/x': Read-only file system
rc=1
$ S touch ./cwd-probe        (in cwd)
rc=0
```

## Red → green (the project's runner)

`engine/scripts/run-verify.sh` (the C4 gate) ran from the instance root with
`PDCA_BUNDLE=results/issue_1031` and `PDCA_WORKTREE` set. The log is at
`$PDCA_WORKTREE/.cache/codex-1031-probe/c4-verify.log`.
```
== C4 green leg: … template/tests/test_builder_sandbox_codex.py template/tests/test_do_confine.py
Ran 18 tests … OK   /   Ran 3 tests … OK
== C4 red leg: bundle test(s) with the production change reverted
Ran 18 tests … FAILED (failures=79)   /   Ran 3 tests … FAILED (failures=1)
PDCA-EVIDENCE: C4 PASS — red without the fix, green with it
```

The red leg has 0 `ERROR`s and 80 `AssertionError`s. Every codex test is red. Only
`test_gemini_keeps_its_bundle_grant` stays green both ways, by design. The test imports only
`driver`, `families`, `leaves`, `state` and `config`, and touches no new symbol at import.

**The new cells test the carry-forward, not just the base.** I applied iteration 1's production
hunks to a copy (`.cache/v1-1031`) and ran this test file against it. It gave
`FAILED (failures=9)`, and those 9 are exactly the new cells:
- all 7 `test_keys_codex_ignores_are_no_confinement` subtests (C5);
- `test_an_interactive_builder_is_read_without_the_stream_flags` (T5);
- `test_an_interactive_builder_is_read_with_its_seed_separator` (T5).

Everything iteration 1 already did right stays green there.

## Refuting my own test

- **(a) Genuine red?** Yes.
  - With the production hunks reverted (the C4 red leg), every codex cell fails on an assertion:
    79 failures (subtest cells and plain tests) across all 17 codex tests, plus the rewritten `test_do_confine` cell.
  - Against iteration 1's rejected code, the 9 new cells fail.
  - The gemini guard is green both ways, by design.
- **(b) Production path?** Yes.
  - `driver.advance` runs the real chain: `do_build` → `_do_build_command` → `_builder_launch` →
    `_codex_launch` → `_spawn_argv` / `_codex_unconfined` → `families.codex_argv_unconfined`.
  - The real `_after_builder` prints the line. The real `finally:` removes `TMPDIR`. The real
    copy-in and `_drop_output_dir` run.
  - Only the builder process is faked. Most cells use the brief's `_invoke_leaf_resilient` fake.
    `CodexSpawnedArgv` keeps the real `_invoke_leaf_resilient`/`_invoke` and fakes only the
    executable.
- **(c) Fixture includes the fault?** Yes.
  - Each off / widening / ignored-key cell puts the offending word into the builder argv, or into
    a `[families.codex]` override that the composition reads: `effort_argv` with `effort="high"`,
    `stream_argv`, `temp_roots_off_argv`, `seed_separator`.
  - The interactive cells run a real interactive spawn: the stand-in's recorded argv shows what
    was and was not spawned.
  - The `TMPDIR` cells write `$TMPDIR/scratch`.
  - The grant cell uses a real lane, whose git dir lies outside the tree.

## Other runs

- **Full offline template suite** (`template/`, `PYTHONPATH=src python3 -m unittest discover -s
  tests`): 3741 tests, 1 failure, the host-dependent publisher `PATH` cell from item 4.
- **Root suite** (instance venv, `-m unittest discover -s tests` at the worktree root): 52 tests,
  1 failure. It is `test_render_then_slice`, whose only inner failure is that same cell. Render,
  update-compat and workflow tests pass with the `pdca.toml.jinja` change.
- **Docs gate** (`engine/scripts/run-docs-check.sh`): `lint_docs: OK`, `render_site: link audit
  OK`.
- **The target's commit hooks** (`.pre-commit-config.yaml`):
  - `gitleaks stdin --redact --ignore-gitleaks-allow` over `patch.diff` and over each touched
    file found no leaks;
  - no path matches the machine-local-files filter;
  - the repo has no Python formatter hook or CI linter. Every added Python line is ≤ 100
    columns.

## NEEDS-HUMAN

NEEDS-HUMAN uncovered channel: `codex exec --approve-for-me` ("Route approval requests through automatic review using the workspace-write sandbox"). It is listed by `codex exec --help` on 0.172.0, and no row of the brief's table covers it, so per the brief it gets no code. Its config spelling (`-c approvals_reviewer=…`) has no "sandbox"/"permission" substring, so the catch-all does not see it either. Please rule whether it joins the off table in a follow-up.

NEEDS-HUMAN uncovered channel: `-c projects."<path>".trust_level=trusted`, the config form of `--trust`. It has no "sandbox"/"permission" substring, so the `-c` catch-all does not screen it. This repeats iteration 1's advisory note. Codex reads keys as written (above), so its quoted path segment would be ignored as a key. Whether some other spelling of project trust works through `-c` is untested.

NEEDS-HUMAN uncovered channel: options placed before `exec`. `codex --help` lists top-level `-s`, `-c`, `-p`, `-C`, `--add-dir` and `--dangerously-bypass-approvals-and-sandbox`, and the screen reads every option wherever it stands. For off and widening flags that fails closed. A confining `-s workspace-write` placed before `exec` (`["codex", "-s", "workspace-write", "exec"]`) is counted as a read mode, but whether the top-level `-s` reaches `exec` could not be checked without a model run. If it does not, codex runs under its config's mode with no line. No code here; the template's argv puts `--sandbox` after `exec`.

Deferred C1 (quoted keys) is resolved here in the fail-closed direction, as part of the C5 fix (item 1). The human may still overrule it; the cost of doing so is stated in item 1.

T3 follow-up: see item 4.

## Files outside the patch

- `$PDCA_WORKTREE/.cache/` is gitignored. It holds `codex-1031-probe/` (probe cwd and tmpdir,
  `exec-help.txt`, and the suite and C4 logs), `base-1031/` (the base `template/` used for the T3
  evidence) and `v1-1031/` (iteration 1's production code with this test, for the
  discrimination run). None of it is in `patch.diff`, which lists its paths explicitly.
- `codex sandbox` keeps its own runtime directory `/tmp/codex-bwrap-synthetic-mount-targets-1000`.
  Its mtime moved to 01:57 when the brief's probes ran. It is codex's own state, not a file I
  made.
- `touch <bundle>/x` was refused, so nothing was written into the bundle. Cleanup of the above
  is the harness's.
