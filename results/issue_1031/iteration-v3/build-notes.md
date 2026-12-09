# Build notes — issue #1031, iteration 3 (codex builder: argv confinement, no bundle grant, temp roots off)

## Base

I built in `$PDCA_WORKTREE`, detached at `f475324` (`origin/main`). `git merge-base --is-ancestor`
confirms that `0304352` (#1029) is an ancestor of `HEAD`. `git log 0304352..HEAD` lists the merges
of #920 (`b6e1973`), #1052 (`1ea32c8`), #1053 (`da3eec0`) and #1054 (`d96d38a`). This tree is
therefore the folded base the brief names (`main` + #920 + #1052 + #1053 + #1054).
`$PDCA_VERIFY_BASE` was not set in my environment.

I started from iteration 2's patch (`iteration-v2/patch.diff`). `git apply --check` showed it still
applied cleanly to `f475324`, and I changed it as described below. Line numbers are on the patched
tree unless marked "base", which means `f475324` itself.

## The carry-forward: two comments still described the #230 grant for codex

Both are comment-only edits, and both now state the codex contract:

1. **The `_builder_launch` docstring.**
   - Base `leaves.py:5680` ended "any other family: in the tree it edits (#136, #1029), as
     before."
   - It now has a codex bullet (`leaves.py:5730-5733`): in the tree it edits; granted its output
     directory and the git dirs a commit writes; never the bundle (#1031, `_codex_launch`); temp
     roots off; a `TMPDIR` in its output directory; the spawned argv read for its confinement.
   - The "any other family" bullet (`:5734-5735`) now says that only a family with a grounding
     flag (gemini) is granted its output directory beside the bundle (#230). A family with no
     grounding flag (generic) is granted nothing, as the tail's own comment says (`:5793-5794`).
2. **The `_do_build_launch` output-directory comment.**
   - Base `leaves.py:5963-5965` said "every other family with a grounding flag is granted it
     beside the bundle".
   - It now reads (`leaves.py:6097-6100`): a codex builder is granted it, never the bundle
     (#1031); every other family with a grounding flag is granted it beside the bundle (#230).
3. **A third stale comment, found by a sweep.** I grepped the tree for `#230`, `beside the
   bundle`, `writable root`, `extra root`, `bundle grant` and `codex.*bundle`.
   - One more hit described the old contract: `template/tests/test_evidence_provenance.py:308`
     (the same line on base) said "codex: bundle + output directory".
   - That comment also said every grant is checked in `test_do_confine.py`. It now says what
     codex gets. It also names where each grant is checked: claude's and codex's in
     `test_do_confine.py`, and codex's and gemini's in `test_builder_sandbox_codex.py`
     (`test_gemini_keeps_its_bundle_grant`, `:216`).
   - Every other hit is current:
     - the generic tail's comment (`leaves.py:5788-5794`, rewritten in iteration 2);
     - `docs/04-do.md:1063-1064`;
     - `template/pdca.toml.jinja:652-654`, which is the codex *reviewer*'s `$PDCA_TARGET` grant,
       not the builder's;
     - `copier.yml:48`, where "#230" is the role-prompt packaging, not a grant.

## Iteration 2's advisory code review: the rest of its notes

- **P3, "A retry can start with a missing `TMPDIR`": fixed.** This is the `TMPDIR` lifecycle this
  change introduces, so it is in scope. The fix is small.
  - **The cause.** `<out>/tmp` was made once, at launch (`_codex_launch`, `leaves.py:5824-5826`).
    The retries of one Do share the output directory. A dead attempt that removed or replaced
    `<out>/tmp` therefore left the retry's `TMPDIR` naming nothing, or not a directory. A dead
    attempt that left files there handed them to the retry.
  - **The fix.** `prompt_for` (`leaves.py:6207`) is the per-attempt hook Do already owns: it
    re-checks the lane, the bundle and claude's seed before a retry (`:6209-6226`). After those
    checks, it now calls `_drop_builder_tmp(launch.tmp)` and then
    `launch.tmp.mkdir(exist_ok=True)` (`:6227-6232`).
    - The drop never follows a link (`_drop_builder_tmp`, `:5832`). A file or link in its
      place is unlinked, and a directory is removed.
    - The retry then gets a real, empty directory.
    - `exist_ok=True`: whatever `rmtree` could not remove is kept, as the final drop keeps it.
    - An `OSError` from `mkdir` is recorded by the wrapper as that attempt's failure. It is not
      transient, so no further retry follows (`leaves.py:1141-1151`).
    - A non-codex builder has `launch.tmp is None`, so nothing changes for it.
  - **Comments and docs** now say "afresh before each retry":
    - `_BUILDER_TMP` (`:5802-5805`);
    - the retry paragraph in `_do_build_launch` (`:6117-6121`), which said the output directory
      still holds whatever the dead attempt left;
    - `docs/04-do.md:1069-1072`;
    - the test module's docstring.
  - **The cell: `CodexRetryTmpdir.test_a_retry_gets_its_tmpdir_afresh`**
    (`test_builder_sandbox_codex.py:444-499`).
    - The real `_invoke_leaf_resilient` and `_invoke` spawn a stand-in builder, a `/bin/sh`
      script.
    - **Attempt 1** acts on `$TMPDIR`, but only when that is exactly `$PDCA_DO_OUTPUT/tmp`, so
      it can never touch a host temp dir. Its only removal is `rmdir`, which removes nothing
      but an empty directory.
    - Attempt 1 then exits 1 with no output. The stream reader reports nothing produced, and
      `LeafError.transient` (`leaves.py:115-126`) makes that a transient death, so the real
      wrapper retries it.
    - **Attempt 2** records `ours` when its `TMPDIR` is `<out>/tmp`, then that directory's
      entries, or `missing` when it is not a directory. It then stages the outputs.
    - The cell expects `["ours"]`, BUILT, no `tmp` in the bundle, and no unconfined line.
    - Its four subtests are attempt 1 leaving a file in `$TMPDIR`, removing it, replacing it
      with a file, and replacing it with a link to the output directory. If the drop followed
      that link, it would delete the outputs, and the Do would not be BUILT.
  - **Discrimination.** I applied iteration 2's whole patch to a scratch copy of the base
    (`$PDCA_WORKTREE/.cache/v2-1031`, gitignored) and ran this test file against it. It gave
    `FAILED (failures=4)`, exactly these four subtests:
    - "left a file": `['ours', 'left']`;
    - the other three: `['ours', 'missing']`.

    The other 18 tests pass there (`.cache/codex-1031-probe/v2-discrimination.log`).
- **P3, "the `temp_roots_off_argv` check runs lazily, not at config load": no change.**
  - The brief places the check in `resolve` ("raises `ValueError` from `resolve`").
  - The finding's premise is off for Do. A command Do resolves the builder's profile in
    `_builder_sandbox_hold` (`leaves.py:5069`), called from `do_build` at `:2770`. That runs
    before the lane lock, `worktree.ensure` and any git.
  - So a malformed override stops Do before its first write. It is not first met after
    `worktree.ensure` (`:6091`), as the finding says.
- **"`_role_argv` repeats a guard": no change.** The reviewer notes that the second check is
  needed when `_spawn_argv` calls `_role_argv` directly (`:214`).
- **The object-store grant (NEEDS-HUMAN [human]): no change.** It is a scope decision, held in
  `deferred-findings.json` for the human. The claude builder has had the same grant since #1054.

## T3, the advisory gate that failed: re-checked, not this patch

- **The only T3 failure is one cell on this host.** It is
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`family='claude', interactive=True`). Its message is "keys git --version was asked with under
  another value": `['PATH'] != []`.
  - It appears once in each T3 leg: in the driver suite, and inside the root suite's
    `test_render_then_slice`, which runs the rendered driver suite.
- **It fails identically on the untouched base.** I ran this Do with
  `git archive HEAD template` extracted into `.cache/base-1031`. `PublisherLeafEnvironment` gave
  `Ran 17 tests … FAILED (failures=1)`, the same cell and the same assertion
  (`.cache/codex-1031-probe/base-publisher.log`).
- **The cause is this host.** It has the root-owned `bwrap` copy at
  `/usr/local/lib/pdca-harness/sandbox-bin/` (installed Dec 3).
  - For a claude-family leaf, `_invoke` puts that directory on the leaf's `PATH`
    (`SANDBOX_BIN_DIR`, `leaves.py:649`; `_with_sandbox_bin`, `:725`, applied at `:830`).
  - The publisher's git check asks `git --version` without it. Iteration 2 showed the cell
    passes on the base once `leaves.SANDBOX_BIN_DIR` points at a nonexistent path.
- **This patch leaves that path alone.** `_invoke`'s `run_env` line (`:830`) and the publisher
  code are untouched.
- **The `overloaded_error 529` lines in the T3 log are test output, not a live API call.**
  Stand-in leaves in `template/tests/test_attempt_harvest.py:100` and
  `test_attempt_ownership.py:54,67` print them. Iteration 2's code review read them as a live
  overload.
- The cell is outside #1031's scope (#932 / #950), so it gets a follow-up issue rather than an
  in-PR fix. See the NEEDS-HUMAN list below.

## What changed (patched tree)

### `template/src/pdca_harness/families.py`

- `FamilyProfile.temp_roots_off_argv` (`:92-98`). The codex values are at `:139-142`.
- `_STRING_LISTS` (`:104`) and the new validation in `resolve` (`:184-189`).
  - Only the new key is checked.
  - Existing keys keep their pass-through (`:190`), and unknown keys are still skipped.
  - The message is `families: [families.<name>] <key> must be a list of strings, got <type>`.
- The version pin now reads `Verified on codex-cli 0.172.0 (#291, #1031)` (`:137`). Base `:122`
  said 0.142.3.
- The codex reader (`:194-413`):
  - `codex_options` (`:238`), the clap-shaped option reader;
  - `codex_config_pair` (`:315`), the broad, normalised reading;
  - `codex_config_as_read` (`:326`), codex's own reading;
  - `codex_argv_unconfined` (`:337`), the order-independent rule;
  - `codex_dirs` (`:410`).

### `template/src/pdca_harness/leaves.py`

- `_role_argv` (`:177`), and its use in `_role_injection` (`:143`).
- `_spawn_argv` (`:205`) and `_stream_on` (`:230`). This is the one composition: `_invoke`
  spawns it (`:817-818`, interactive `:850`, `:855`), and the codex screen reads it. It
  replaces the inline composition at base `:772-775`, `:809` and `:844-847`, in the same order.
- `_Launch.profile`'s comment (`:4907-4908`) and `_Launch.tmp` (`:4910`).
- `_git_writes` (`:5207`), factored out of `_git_denies` (`:5178`). Claude's grants are unchanged.
- `_builder_launch`:
  - the docstring's codex bullet (`:5730-5735`, **this iteration**);
  - codex is routed to `_codex_launch` (`:5786-5787`);
  - the generic tail still grants gemini the bundle (#230), as at base `:5739`. Only its
    comment changed.
- `_BUILDER_STREAM` (`:5801`) and `_BUILDER_TMP` (`:5805`; its comment changed **this
  iteration**).
- `_codex_launch` (`:5808`):
  - grants: the output directory, plus `_git_writes` minus whatever lies in the edited tree, and
    **no bundle**;
  - the temp-root tail from the profile;
  - `<out>/tmp` made and put in `TMPDIR`;
  - the screen of `_spawn_argv(…)`;
  - `_Launch(…, profile, tmp=tmp)`.
- `_drop_builder_tmp` (`:5832`).
- `_codex_unconfined` (`:5844`). Its reason starts "the codex builder's argv …" (`:5874`), so the
  line `_after_builder` (`:5877`) prints carries both `ran unconfined` and `codex`.
- `_do_build_launch` (`:6080`):
  - the output-directory comment (`:6097-6100`, **this iteration**);
  - the retry paragraph (`:6117-6121`, **this iteration**);
  - `prompt_for`'s retry `TMPDIR` (`:6227-6232`, **this iteration**);
  - `stream_json=_BUILDER_STREAM` at the launch (`:6257`; base `:6113` had a literal `True`);
  - `_drop_builder_tmp` in the `finally:` that calls `_after_builder` (`:6261-6270`; base
    `:6117-6122`). That is before copy-in (`_bring_in`, `:3801`) and before every
    `_drop_output_dir` (`:3043`).

### Tests

- `template/tests/test_builder_sandbox_codex.py` (new): 19 tests. `CodexArgvReading` alone runs
  67 subtest cells.
  - The brief's fixture is `_Fake` (`:94`) and `_Lane` (`:127`). The classes are:
    - `CodexGrants` (`:201`), which includes the gemini guard (`:216`);
    - `CodexTempRoots` (`:225`): the flags, `TMPDIR`, and the success / failure / raise
      lifecycle;
    - `CodexArgvReading` (`:268`): confined spellings, mixed channels, keys codex ignores,
      `danger-full-access` in 12 spellings, 22 off or widening rows, 13 dir rows, and 3
      composed-argv override cells;
    - `CodexSpawnedArgv` (`:379`): the spawned argv, interactive included;
    - `CodexRetryTmpdir` (`:444`, **new this iteration**);
    - `CodexProfileValidation` (`:502`).
- `template/tests/test_do_confine.py:134`: the #230 test is rewritten to the new contract.
  This is unchanged from iteration 1.
- `template/tests/test_evidence_provenance.py:308`: the comment only (**this iteration**).

### Docs and template

- `docs/04-do.md`, section "How the codex builder is confined" (`:1059`):
  - the `TMPDIR` sentence now covers retries (`:1069-1072`, **this iteration**);
  - the rest is as in iteration 2. That covers the composition, how codex reads a `-c` key
    (`:1096`), and the residuals (`:1110`).
- Also in `docs/04-do.md`, as in iteration 2:
  - the unconfined-line list (`:390-395`);
  - the output-directory grant (`:790-792`);
  - the #1030 / #1031 status paragraph (`:902-906`).
- `docs/09-configuration-reference.md:196`: the `temp_roots_off_argv` row.
- `template/pdca.toml.jinja`: the codex builder comment (`:527-533`) and the commented key
  (`:772-776`).

## Choices, and what I ruled out (with costs)

- **Where the retry reset goes: `prompt_for` vs. the shared wrapper.**
  - `prompt_for`: 6 added lines, 3 of them a comment. It is Do's own per-attempt hook, and it
    already runs the lane, bundle and seed checks before a retry.
  - The wrapper alternative: putting the reset in `_invoke_leaf_resilient` would need a new
    per-attempt hook parameter. That is a parameter, a call in the loop and a docstring line,
    about 4 lines, plus the argument at the Do call site.
  - But the wrapper already calls `prompt(attempt)` right before each spawn
    (`leaves.py:1123`), and for Do that callable is `prompt_for`. A second hook would duplicate
    it. It would also widen the contract of a loop that the reviewer and both advisories share
    (`leaves.py:1059`), for a directory only Do has.
  - I ruled the wrapper out: the reset belongs to Do's state.
- **`mkdir(exist_ok=True)` vs. a strict `mkdir()`.**
  - A strict `mkdir()` fails the whole Do when a dead attempt left something `rmtree` cannot
    remove, such as a mode-0555 directory with entries.
  - That residue is the builder's own, inside its own granted output directory. It is no
    confinement question, and the final drop already keeps such residue for the report
    (`_drop_builder_tmp`'s docstring).
  - So I chose `exist_ok=True`: the retry runs with what is left, rather than the Do failing.
- **Kept from iterations 1 and 2, not re-litigated:**
  - the shared `_spawn_argv` composition (iteration 2: about 40 changed lines in `_invoke` /
    `_role_injection`, against a second copy of `_invoke`'s branching in the screen);
  - the codex-keyed reader;
  - the exact-key rule for confinement evidence (C5, iteration 1);
  - the git-dir grants (`_git_writes`);
  - both temp keys required for "confined".

## Evidence the brief asks for (codex-cli), re-run in this Do

```
$ codex --version
codex-cli 0.172.0
```

`codex exec --help` (full text in `$PDCA_WORKTREE/.cache/codex-1031-probe/exec-help-v3.txt`). Its
option set is the same as in iteration 2. Here is the line for every flag in the table:
```
  -c, --config <key=value>   Override a configuration value that would otherwise be loaded from `~/.codex/config.toml`. Use a dotted path (`foo.bar.baz`) to override nested values. The `value` portion is parsed as TOML. If it fails to parse as TOML, the raw string is used as a literal.  Examples: - `-c model="o3"` - `-c 'sandbox_permissions=["disk-full-read-access"]'` - `-c shell_environment_policy.inherit=all`
      --remote <ADDR>        Connect to an existing app server
  -p, --profile <CONFIG_PROFILE_V2>  Layer $CODEX_HOME/<name>.config.toml on top of the base user config
  -s, --sandbox <SANDBOX_MODE>  Select the sandbox policy to use when executing model-generated shell commands [possible values: read-only, workspace-write, danger-full-access]
      --dangerously-bypass-approvals-and-sandbox  Skip all confirmation prompts and execute commands without sandboxing. EXTREMELY DANGEROUS. Intended solely for running in environments that are externally sandboxed
      --dangerously-bypass-hook-trust  Run enabled hooks without requiring persisted hook trust for this invocation. DANGEROUS. Intended only for automation that already vets hook sources
  -C, --cd <DIR>             Tell the agent to use the specified directory as its working root
      --worktree             Run the session in a new managed Git worktree
      --add-dir <DIR>        Additional directories that should be writable alongside the primary workspace
      --trust                Save trust for this project and future chats, including MCP commands outside the sandbox. Persists even with --ephemeral. Does not override an explicitly untrusted project
      --json                 Print events to stdout as JSONL
  -o, --output-last-message <FILE>  Specifies file where the last message from the agent should be written
```

The help also lists options that are not in the table:

- `--enable` / `--disable <FEATURE>` (an out-of-scope residual);
- `--remote-auth-token-env`, `--strict-config`, `--ignore-user-config`, `--ignore-rules`;
- `--approve-for-me` (see NEEDS-HUMAN below);
- `-i/--image`, `-m/--model`, `--oss`, `--local-provider`, `--thread-source`,
  `--cyber-access-program`, `--skip-git-repo-check`, `--ephemeral`, `--output-schema`, `--color`;
- the subcommands `resume`, `fork` and `review`.

The reader's tables cover every option the help lists:

- every valued long option, all 17, is in `_CODEX_VALUED` (`families.py:204`);
- every short option (`-c -i -m -p -s -C -o -h -V`) is in `_CODEX_SHORT` (`:200`).

**Alias probe** (`codex exec <alias> --help`; `$PDCA_WORKTREE/.cache/codex-1031-probe/alias-probe-v3.txt`).
ACCEPTED means codex did not say "unexpected argument". REJECTED means it did.
```
ACCEPTED: --yolo            (in the bypass row, with its own cell: ["--yolo"])
REJECTED: --full-auto --dangerously-bypass-sandbox --bypass-approvals-and-sandbox
  --dangerously-skip-permissions --no-sandbox --sandbox-mode --sandbox-policy --sandbox-permissions
  --config-override --profile-v2 --config-profile --profile-name --cwd --dir --workdir --output
  --output-file --last-message --last-message-file --output-last-message-file --add-directory
  --add-dirs --writable-root --writable-roots --trust-project --trusted --trust-all
  --bypass-hook-trust --remote-addr --remote-url --worktrees --work-tree --managed-worktree --wt
  --permissions --permission-profile -P --approve --auto-approve --ask-for-approval -a --search
  --unsafe --danger --full-access
```

**Prefix inference is off.** All of these were REJECTED: `--sand`,
`--dangerously-bypass-approvals`, `--prof`, `--conf`, `--output-last`, `--add`, `--remot`,
`--work`, `--tru`, `--yol`.

**`codex exec … --help` ACCEPTED every attached or `=` spelling in the table:**
`-s=workspace-write`, `-sworkspace-write`, `--sandbox=workspace-write`,
`-c=sandbox_mode=read-only`, `-csandbox_mode=read-only`, `--config=sandbox_mode=read-only`,
`-pwide`, `--profile=wide`, `-o/dev/null`, `--remote=ws://127.0.0.1:1`, `-C/tmp`, `--cd=/tmp`,
`--add-dir=/tmp`.

**How codex reads a `-c` key.** Iteration 2 measured this with `codex sandbox` on 0.172.0, and
the reader relies on it:

- codex splits a `-c` value at its first `=` and trims the blanks around each side;
- it then compares the key as written, so a quoted key, a key in another case, and blanks
  around a `.` all set nothing that codex reads.

That table is in `iteration-v2/build-notes.md` §1. Nothing in this iteration touches the reader.

**The brief's three `codex sandbox` commands, re-run in this Do.**

- cwd: `$PDCA_WORKTREE/.cache/codex-1031-probe/cwd-v3`, which is outside the bundle dir.
- `S` = `codex sandbox -c 'sandbox_mode="workspace-write"' -c sandbox_workspace_write.exclude_slash_tmp=true -c sandbox_workspace_write.exclude_tmpdir_env_var=true --`

```
$ S cat <bundle>/brief.md | head -2
- **Slug:** builder-sandbox-codex-argv-confinement
- **Defect / goal:** #230 gives the codex builder the bundle as an extra writable root, and nothing reads its confinement from its argv. …
rc=0
$ S touch <bundle>/x
touch: cannot touch '/home/eddie/development/pdca-harness/pdca-pdca/results/issue_1031/x': Read-only file system
rc=1
$ S touch ./cwd-probe        (in cwd)
rc=0
```

`ls <bundle>/x` afterwards printed "No such file or directory".

## Red → green (the project's runner)

I ran `engine/scripts/run-verify.sh` (the C4 gate) from the instance root, with an absolute
`PDCA_BUNDLE` and `PDCA_WORKTREE` set, under a `timeout`. A relative `PDCA_BUNDLE` reads as "patch
ships no test", because the script `cd`s into the worktree before it reads the patch. The final
run, on the `patch.diff` in this bundle (byte-identical to the worktree's `git diff`), is logged at
`$PDCA_WORKTREE/.cache/codex-1031-probe/c4-verify-v3-final.log`. Afterwards `git diff` was again
byte-identical to `patch.diff`: the gate restored the tree.

```
== C4 green leg: … template/tests/test_builder_sandbox_codex.py template/tests/test_do_confine.py template/tests/test_evidence_provenance.py
Ran 19 tests … OK   /   Ran 3 tests … OK   /   Ran 48 tests … OK
== C4 red leg: bundle test(s) with the production change reverted
Ran 19 tests … FAILED (failures=83)   /   Ran 3 tests … FAILED (failures=1)   /   Ran 48 tests … OK
PDCA-EVIDENCE: C4 PASS — red without the fix, green with it
```

- The red leg has 0 `ERROR`s and 84 `AssertionError`s. Every codex test is red, including all
  four new retry subtests, whose attempt 2 found no `TMPDIR`: `['other:', 'missing']`.
- Only `test_gemini_keeps_its_bundle_grant` stays green both ways, by design.
- `test_evidence_provenance` is in the run only because its comment changed. It is green both
  ways, as a comment-only change must be.
- The test imports only `driver`, `families`, `leaves`, `state` and `config`, and touches no new
  symbol at import time.

## Refuting my own test

- **(a) Genuine red? Yes.**
  - With the production hunks reverted (the C4 red leg), every codex cell fails on an
    assertion: 83 failures across the 18 codex tests, plus the rewritten `test_do_confine` cell.
  - Iteration 2's production code is this patch's code without the retry reset; every other
    difference is a comment. Against it, the four new retry subtests fail and nothing else does.
  - The gemini guard is green both ways, by design.
- **(b) Production path? Yes.**
  - `driver.advance` runs the real chain: `do_build` → `_do_build_command` →
    `_do_build_launch` → `_builder_launch` → `_codex_launch` → `_spawn_argv` /
    `_codex_unconfined` → `families.codex_argv_unconfined`.
  - The real `_after_builder` prints the line, and the real `finally:` removes `TMPDIR`. Copy-in
    and `_drop_output_dir` are the real ones.
  - Only the builder process is faked:
    - most cells use the brief's `_invoke_leaf_resilient` fake;
    - `CodexSpawnedArgv` and `CodexRetryTmpdir` keep the real `_invoke_leaf_resilient` and
      `_invoke`, its real retry loop and `prompt_for` included, and fake only the executable.
- **(c) Fixture includes the fault? Yes.**
  - Each off, widening or ignored-key cell puts the offending word into the builder argv, or into
    a `[families.codex]` override that the composition reads.
  - The interactive cells run a real interactive spawn.
  - The `TMPDIR` cells write `$TMPDIR/scratch`.
  - The retry cells have a real attempt that dies after it left a file in its `TMPDIR`, removed
    it, or replaced it with a file or a link. The real wrapper then retries.
  - The grant cell uses a real lane, whose git dir lies outside the tree.

## Other runs

- **T3, `engine/scripts/run-suite.sh`** (`$PDCA_WORKTREE/.cache/codex-1031-probe/t3-suite-v3.log`):
  - Root suite: 52 tests, 1 failure, `test_render_then_slice`. Its rendered driver suite ran
    3742 tests with 1 failure, the base-reproduced publisher `PATH` cell above.
  - Driver suite: `Ran 3742 tests … FAILED (failures=1, skipped=4)`. The one failure is the same
    publisher `PATH` cell. That is one test more than iteration 2's 3741: the new retry test.
  - The verdict line is `PDCA-EVIDENCE: root suite FAILED (rc 1), driver suite FAILED (rc 1)`,
    the same as iteration 2's, and wholly from that pre-existing cell.
  - Render, update-compat and the workflow tests pass with the `pdca.toml.jinja` change.
  - Timing: the root suite's render took its copy of the tree before my last edit, which only
    rewords two docstring lines (`leaves.py:5734-5735`). The driver suite and the final C4 run
    ran on the final tree.
- **T2, `engine/scripts/run-docs-check.sh`:** `lint_docs: OK`, `render_site: link audit OK`.
- **C5, `engine/scripts/run-prod-path.py`:** "1 added driver-suite test(s) import the production
  package 'pdca_harness'".
- **The target's commit hooks** (`.pre-commit-config.yaml`):
  - `gitleaks stdin --redact --ignore-gitleaks-allow` found no leaks, both over `patch.diff` and
    over each touched file. The host has gitleaks 8.21.2, while the hook pins v8.30.1.
  - No path matches the machine-local-files filter.
  - The repo has no Python formatter hook and no linter config. Every added Python line is at
    most 100 columns.

## NEEDS-HUMAN

NEEDS-HUMAN uncovered channel: `codex exec --approve-for-me` ("Route approval requests through automatic review using the workspace-write sandbox"). `codex exec --help` lists it on 0.172.0 (top-level `codex --help` lists it too, re-checked this iteration), and no row of the brief's table covers it, so per the brief it gets no code. Its config spelling, as iteration 2 recorded it (`-c approvals_reviewer=…`), has no "sandbox" or "permission" substring, so the `-c` catch-all does not see it either. Please rule whether it joins the off table in a follow-up.

NEEDS-HUMAN uncovered channel: `-c projects."<path>".trust_level=trusted`, the config form of `--trust`. It has no "sandbox" or "permission" substring, so the `-c` catch-all does not screen it. Codex reads keys as written, so a quoted path segment would be ignored as a key. Whether another spelling of project trust works through `-c` is untested.

NEEDS-HUMAN uncovered channel: options placed before `exec`. `codex --help` lists top-level `-s`, `-c`, `-p`, `-C`, `--add-dir` and `--dangerously-bypass-approvals-and-sandbox` (re-checked this iteration), and the screen reads every option wherever it stands. For off and widening flags, that fails closed. But a confining `-s workspace-write` placed before `exec` (`["codex", "-s", "workspace-write", "exec"]`) is counted as a read mode, and I could not check whether a top-level `-s` reaches `exec` without a model run. If it does not, codex runs under its config's mode and no line is printed. There is no code for this here; the template's argv puts `--sandbox` after `exec`.

NEEDS-HUMAN out-of-scope follow-up: `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive) fails on any host where `sandbox_bin_dir()` trusts the #950 copy. The publisher's git check (#932) does not apply `_with_sandbox_bin` as `_invoke` does for a claude leaf. The failure is pre-existing on `f475324`, re-checked this iteration, and the T3 gate stays red on such hosts until it is fixed. Please open an issue against #950 / #932.

Deferred C1 (quoted keys) was resolved in iteration 2 in the fail-closed direction, as part of the C5 fix. A quoted or case-changed key never counts for confinement, and still counts against it. The human may overrule that. The cost of doing so is in `iteration-v2/build-notes.md` §1.

## Files outside the patch

- `$PDCA_WORKTREE/.cache/` is gitignored. It holds:
  - `codex-1031-probe/`: the probe cwd, the help and alias-probe output, and the C4, T3,
    discrimination and base logs;
  - `base-1031/`: the base `template/`;
  - `v2-1031/`: iteration 2's patch applied to the base, used for the discrimination run.

  None of it is in `patch.diff`.
- `git add -N template/tests/test_builder_sandbox_codex.py` (intent-to-add) is set in the
  worktree's index, so `git diff` includes the new file.
- `touch <bundle>/x` was refused, so nothing was written into the bundle. Cleaning up all of the
  above is the harness's job.
