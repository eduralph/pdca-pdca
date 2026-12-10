# Build notes — issue #1031, iteration 4 (codex builder: argv confinement, no bundle grant, temp roots off)

## Base

I built in `$PDCA_WORKTREE`, detached at `f475324` (`origin/main`).

- `git merge-base --is-ancestor` confirms that the tips of the prerequisite branches are all
  ancestors of `HEAD`:
  - #1029: `fix/1029-builder-sandbox-base-no-root-and-git-audit`, `9078dfe`
  - #920: `fix/920-do-exit-restores-pre-existing-bundle-inputs`, `12a5280`
  - #1052: `fix/1052-builder-gate-input-integrity`, `6d0a4fe`
  - #1053: `fix/1053-doctor-sandbox-deps-linux-gate`, `df11e82`
  - #1054: `fix/1054-builder-sandbox-claude-seeded-policy`, `781599d`
- So this tree is the folded base the brief names (`main` + #920 + #1052 + #1053 + #1054).
- `$PDCA_VERIFY_BASE` was not set in my environment.

I started from iteration 3's patch (`iteration-v3/patch.diff`). `git apply --check` showed it
still applied cleanly to `f475324`.

- Line numbers are on the patched tree, unless marked "base", which means `f475324`.
- The only production file changed this iteration is `leaves.py`: +40 / −13 lines against
  v3, comments and docstrings included.
- `families.py` and `pdca.toml.jinja` are byte-identical to v3. I diffed both against v3's
  patch applied to a scratch base copy (`.cache/v3b-1031`).

## The carry-forward from iteration 3

### T5: "Do not start a retry with stale scratch" (fixed)

**The defect.** v3's `prompt_for` reset the codex builder's `TMPDIR` before a retry in two
steps: `_drop_builder_tmp(launch.tmp)`, then `launch.tmp.mkdir(exist_ok=True)`.

- `_drop_builder_tmp` suppresses every error (`leaves.py:5833-5842`).
- So when `rmtree` could not remove what the dead attempt left (EACCES), the directory stayed.
  `mkdir(exist_ok=True)` was then a no-op, and attempt 2 was spawned on that attempt's
  scratch, although the docs promised "again, empty, before each retry".

**The fix: verify, or refuse the retry.** This is the reviewer's second option. It is also how
every other check before a retry already behaves (#920, #1052, #1054).

- **`_fresh_builder_tmp(tmp) -> str`** (`leaves.py:5845-5865`, new). It returns `""` only when
  all of the following hold:
  - the old directory is gone after `_drop_builder_tmp`;
  - a **strict** `tmp.mkdir()` (no `exist_ok`) made the new one, so nothing that stands there
    now can be mistaken for the driver's;
  - the new one reads back, by `lstat`, as a directory with no entries.

  Otherwise it returns why not, in one of three shapes, with every path and name passed
  through `json.dumps`:
  - "could not be removed: it still holds [...]", listing up to 5 names;
  - "could not be removed, and is no directory";
  - "could not be made afresh (<OSError>)".

  It never raises.
- **`prompt_for`** (`leaves.py:6253-6258`) now runs, in v3's place:
  `if launch.tmp is not None and (why := _fresh_builder_tmp(launch.tmp)): unfresh[:] = [why]; raise _RetryHalt(attempt)`.
  `unfresh` is declared beside `between` / `unseeded` (`:6231`).
- **The refusal handler** (`except _RetryHalt`, `leaves.py:6297`) gets an `unfresh` branch in
  its `why` (`:6313-6314`). The one "Do refused" line then reads as below, verbatim from a run
  with the fix applied (`c4-verify-v4-a.log`; the wording is unchanged since):
  `Do refused: after the builder failed on attempt 1, the codex builder's TMPDIR, which each retry gets afresh, "/tmp/…/issue_CX1-…/tmp" could not be removed: it still holds ["sub"], so attempt 2 was not started and nothing was copied in.`
- **What happens next is the existing machinery, unchanged.**
  - The `finally:` runs `_drop_builder_tmp` once more (`:6294-6295`).
  - `_drop_output_dir(..., only_if_empty=True)` keeps the output directory, because it holds
    the residue.
  - `_report_failed_do` says it is kept, and the bundle stays PLANNED.
- **Docs and comments now say "afresh, or the retry is not spawned":**
  - the `_RetryHalt` docstring (`:2860-2868`);
  - `_BUILDER_TMP` (`:5803-5806`);
  - the retry paragraph in `_do_build_launch` (`:6151-6153`, appended after the base text,
    which is unchanged);
  - `docs/04-do.md:1073-1080` (the codex section);
  - the list of reasons a retry is not started (`docs/04-do.md:851-861`, which now names the
    codex `TMPDIR` beside #1052's and #1054's checks);
  - the test module's docstring.

**The cell: `CodexRetryTmpdir.test_no_retry_on_scratch_the_driver_cannot_remove`**
(`test_builder_sandbox_codex.py:520-550`).

- It uses the same real-wrapper harness as v3's retry cell. The real `_invoke_leaf_resilient`
  and `_invoke` spawn a `/bin/sh` stand-in. Its attempt 1 acts on `$TMPDIR`, but only when that
  is `$PDCA_DO_OUTPUT/tmp`, and dies with no output, which is a transient death. Its attempt 2,
  if spawned, records what it saw. I refactored `_retried` into `_standin` plus `_retried`
  (`:467-505`), so the new cell can assert a refusal.
- The fault is a real OS permission error, not a mock:
  1. `mkdir "$TMPDIR/sub" && printf x > "$TMPDIR/sub/left" && chmod 500 "$TMPDIR/sub"`: the
     driver's `rmtree` cannot unlink `left`. The line must hold `["sub"]`.
  2. `printf x > "$TMPDIR/left" && chmod 000 "$TMPDIR"`: the driver can neither remove nor
     list it. The line must hold "Permission denied".
- Each subtest asserts:
  - attempt 2 was never spawned (no `seen` file);
  - `DoRefused` was raised;
  - exactly one "— Do refused:" line, naming the TMPDIR path and the reason;
  - the bundle is still PLANNED, with no `patch.diff`;
  - the output directory holding the scratch is kept.
- It is skipped under euid 0, because root unlinks whatever a directory's mode. That follows
  the suite's own convention (`test_builder_sandbox.py:519`,
  `test_builder_sandbox_claude.py:972`, `test_attempt_harvest.py:187`).
- A `_writable` clean-up (`:95-102`) gives the owner back the rwx bits before `setUp`'s
  `rmtree`, so nothing is left in `/tmp`. I checked: no `instance.pdca-do/issue_CX*` was left
  after the runs.
- **Discrimination against v3.** I put v3's patch on a scratch base copy (`.cache/v3b-1031`,
  applied with `GIT_CEILING_DIRECTORIES` set, see "A pitfall I hit" below) and ran this test
  file on it. It gave `FAILED (failures=2)`, exactly the two new subtests (log
  `.cache/codex-1031-probe/v3-discrimination.log`):
  - `attempt 2 was spawned, and found ['ours', 'sub'] there`;
  - `attempt 2 was spawned, and found ['ours'] there`. The stand-in's `ls` of a mode-000
    directory prints nothing.

  The other 18 tests pass there.
- v3's four "retry gets it afresh" subtests (`:507-518`) still pass with the strict `mkdir()`.

### T3: "Confirm a clean full-suite run on a working host" (not this patch; tracked by #1066)

I ran `engine/scripts/run-suite.sh` twice, and both runs gave the same result:

- `.cache/codex-1031-probe/t3-suite-v4.log`, before three docs-only rewordings;
- `t3-suite-v4-final.log`, on the final tree, the one `patch.diff` holds.

- **Root suite: 52 tests, 1 failure.** The failure is `test_render_then_slice`. Its rendered
  driver suite ran `3743 tests … FAILED (failures=1, skipped=28)`.
- **Driver suite: `Ran 3743 tests … FAILED (failures=1, skipped=4)`.**
- **The one failure in both legs is the same cell:**
  `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets`
  (`family='claude', interactive=True`), with `['PATH'] != []`.
- **It is pre-existing on this host.** On a `git archive HEAD template` copy of the unpatched
  base (`.cache/base-1031`), `PublisherLeafEnvironment` gave `Ran 17 tests … FAILED
  (failures=1)`, the same cell and the same assertion (`base-publisher-v4.log`).
- **The cause.** This host has the #950 copy `/usr/local/lib/pdca-harness/sandbox-bin/bwrap`, so
  a claude leaf's `PATH` gets that directory, while the publisher's git check does not.
- **It is already tracked:** **#1066**, open, P1, "tests:
  test_publisher_git_check_asks_with_the_environment_the_leaf_gets fails on main (PATH
  mismatch) and reds T3 in every cycle". That issue names #1029, #1052, #1053 and #1054 as
  cycles it reddened. Under the rubric's out-of-scope rule, #1066 is this finding's issue
  reference. This patch touches no env or PATH handling.
- **The new test runs in T3.** 3743 is one more than v3's 3742, and `skipped=4` is the same as
  v3's, so the new cell ran and was not skipped.
- **The reviewer's other two T3 notes:**
  - `test_leaf_sandbox_install.py:1299` (`test_real_installed_copy_nests`) is an optional
    real-host cell. It does not fail here: there is no FAIL for it in either leg. The reviewer
    ran it inside codex's own sandbox, where a nested `bwrap --unshare-user` cannot start,
    and reported it failing on the pre-fix tree too. It is host-dependent, and has no issue.
  - `tests/test_update_compat.py:245` skipped only on the reviewer's tagless copy. This
    worktree has 58 tags (`v0.59.0` latest), and all five `UpdateCompat` cells ran and passed
    (`t3-suite-v4-final.log:58-67`). They exercise the `pdca.toml.jinja` change through a real
    template update.

## Earlier carry-forwards, re-checked as still addressed

- **Iteration 1, C5: exact keys.** A case- or quote-changed key never counts for confinement:
  `codex_argv_unconfined`, `families.py:337`. The `test_keys_codex_ignores_are_no_confinement`
  cells (`test_builder_sandbox_codex.py:314`) include `-c SANDBOX_MODE=workspace-write`.
- **Iteration 1: one source for the stream flag.** `stream_json=_BUILDER_STREAM` is at the
  launch (`leaves.py:6283`), and the screen composes from the same constant (`:5828`).
- **Iteration 1, T5: interactive argv.** The screen reads `_spawn_argv` (`leaves.py:205`), the
  one composition `_invoke` spawns (`:817`). `CodexSpawnedArgv` checks it on real spawns.
- **Iteration 2: comments.** The `_builder_launch` docstring has a codex bullet
  (`:5731-5734`), and `_do_build_launch` has its output-directory comment (`:6122-6124`).

## What changed, in full (patched tree)

- **`template/src/pdca_harness/families.py`** (unchanged since v3):
  - `FamilyProfile.temp_roots_off_argv` (`:92-98`), with codex's values at `:141-142`;
  - `_STRING_LISTS` (`:104`) and the new validation in `resolve` (`:159`, the raise at `:188`);
  - the version pin, now `Verified on codex-cli 0.172.0` (`:137`; base `:122`, 0.142.3);
  - the reader (`:194-413`): `codex_options` (`:238`), `codex_config_pair` (`:315`),
    `codex_config_as_read` (`:326`), `codex_argv_unconfined` (`:337`) and `codex_dirs`
    (`:410`).
- **`template/src/pdca_harness/leaves.py`**:
  - `_role_argv` (`:177`), `_spawn_argv` (`:205`) and `_stream_on` (`:230`). `_invoke` now
    spawns `_spawn_argv` (`:817-818`, interactive `:850`, `:855`). That replaces base
    `:772-775`, `:809` and `:844-847`, in the same order.
  - `_Launch.tmp` (`:4911`).
  - `_git_writes` (`:5208`), factored out of `_git_denies` (`:5179`).
  - The codex route in `_builder_launch` (`:5787`).
  - `_BUILDER_STREAM` / `_BUILDER_TMP` (`:5802`, `:5806`).
  - `_codex_launch` (`:5809`).
  - `_drop_builder_tmp` (`:5833`).
  - **`_fresh_builder_tmp` (`:5845`, new this iteration).**
  - `_codex_unconfined` (`:5868`). Its reason starts "the codex builder's argv …", so the line
    `_after_builder` prints (`:5901`) carries both `ran unconfined` and `codex`.
  - In `_do_build_launch` (`:6104`):
    - **the `prompt_for` check (`:6253-6258`) and the refusal branch (`:6313-6314`), new
      this iteration**;
    - `stream_json=_BUILDER_STREAM` (`:6283`);
    - the `finally:` drop (`:6294-6295`; base `:6117-6122`).
- **Tests:**
  - `template/tests/test_builder_sandbox_codex.py` (new): 20 tests, 6 classes.
  - `template/tests/test_do_confine.py:134`: #230's test, rewritten to the new contract.
  - `template/tests/test_evidence_provenance.py:308-311`: a comment.
- **Docs and template:**
  - `docs/04-do.md`: `:391-395`, `:790-793`, `:851-861`, `:903-909`, and the section
    `:1062-1122`;
  - `docs/09-configuration-reference.md:196`;
  - `template/pdca.toml.jinja`: `:527-533` and `:772-776`.

## Choices, and what I ruled out (with costs)

- **Refuse the retry (chosen) vs. give each retry a new `TMPDIR` name (`<out>/tmp-<attempt>`).**
  - **What refusing costs:** +3 lines at the call sites, plus `_fresh_builder_tmp` (21 lines,
    6 of them docstring). The `prompt_for` block stays 3 lines (it replaces v3's 3), there is
    +1 for `unfresh`, and +2 for the handler's `why`.
  - **What a new name would cost.** `_invoke_leaf_resilient` hands the same `env` dict to every
    attempt (`leaves.py:1119-1123`, `**kw`), so `prompt_for` could re-point
    `env["TMPDIR"]`. But `_Launch.tmp` would become a list, and the `finally:` would loop over
    it. Sketch:
    `fresh = out / f"tmp-{attempt}"; fresh.mkdir(); env["TMPDIR"] = str(fresh); tmps.append(fresh)`.
    With the loop and the `NamedTuple` change, that is about +10 lines at the call sites. It
    would still need the same read-back helper, since the new name may already exist.
  - **Why the new name is worse.** It mutates a dict through a call boundary the wrapper owns.
    And the scratch the driver could not remove would still sit inside the retry's granted
    output directory, readable by it, so "a retry never runs on that scratch" would not hold.
  - The reviewer named both options. Refusing restores the docs' promise with the smaller
    change, and fails closed (rubric: "a gate, a guard or a state check fails closed").
- **Where the check runs: `prompt_for`, not the wrapper's `reset`.** The wrapper does call a
  `reset()` before every attempt (`leaves.py:1118-1121`). That is the `on_event` observer's
  own reset (`_BashSandboxProbe`, #934), and Do passes no `on_event`. `prompt_for` is the
  per-attempt callable Do owns, and #1052's and #1054's checks before a retry already run
  there. So the `TMPDIR` check sits beside them, and raises the same `_RetryHalt`.
- **Strict `mkdir()` plus a read-back vs. `mkdir(exist_ok=True)` plus a listing.** The strict
  form proves the directory is the driver's: anything already standing there fails it. The
  read-back (`lstat` is a directory, with no entries) then checks what the reviewer asked for,
  "a verified empty directory", in two lines.
- **No chmod-and-retry inside the removal.** That would mean an `onexc` / `onerror` handler
  (`onerror` is deprecated since Python 3.12), about +8 lines. It still would not cover every
  failure (another uid, `chattr +i`, a mount point), so the refusal would be needed anyway. The
  case is a dead attempt that made its own scratch unremovable: rare, and the refusal names it.
- **Kept from iterations 1-3, not re-litigated:**
  - the shared `_spawn_argv` composition;
  - the codex-keyed reader;
  - the exact-key rule;
  - `_git_writes`;
  - both temp keys being required for "confined".

## Evidence the brief asks for (codex-cli), re-run in this Do

All of it is under `$PDCA_WORKTREE/.cache/codex-1031-probe/`.

```
$ codex --version
codex-cli 0.172.0
```

`codex exec --help` (full text: `exec-help-v4.txt`, 128 lines) gives these lines for every flag
in the table:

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

**Options the help lists that no row of the table covers:**

- `--enable` / `--disable <FEATURE>` (the out-of-scope residual);
- `--remote-auth-token-env`, `--strict-config`, `--ignore-user-config`, `--ignore-rules`;
- `--approve-for-me` (see NEEDS-HUMAN below);
- `-i/--image`, `-m/--model`, `--oss`, `--local-provider`, `--thread-source`,
  `--cyber-access-program`, `--skip-git-repo-check`, `--ephemeral`, `--output-schema`,
  `--color`;
- the subcommands `resume`, `fork` and `review`.

The option set is the same as v3's. Every valued long option, all 17 of them, is in
`_CODEX_VALUED` (`families.py:204`), and every short option is in `_CODEX_SHORT` (`:200`).

**Alias probe.** The script is `alias-probe-v4.sh` and its output `alias-probe-v4.txt`.
ACCEPTED means codex did not say "unexpected argument"; REJECTED means it did.

```
ACCEPTED: --yolo            (in the bypass row, with its own cell: ["--yolo"])
ACCEPTED: --approve-for-me  (a listed option, probed as a control; see NEEDS-HUMAN)
REJECTED: --full-auto --dangerously-bypass-sandbox --bypass-approvals-and-sandbox
  --dangerously-skip-permissions --no-sandbox --sandbox-mode --sandbox-policy --sandbox-permissions
  --config-override --profile-v2 --config-profile --profile-name --cwd --dir --workdir --output
  --output-file --last-message --last-message-file --output-last-message-file --add-directory
  --add-dirs --writable-root --writable-roots --trust-project --trusted --trust-all
  --bypass-hook-trust --remote-addr --remote-url --worktrees --work-tree --managed-worktree --wt
  --permissions --permission-profile -P --approve --auto-approve --ask-for-approval -a --search
  --unsafe --danger --full-access --auto-review --yes --dangerously-auto-approve
```

- **Prefix inference is off.** All of these were REJECTED: `--sand`,
  `--dangerously-bypass-approvals`, `--prof`, `--conf`, `--output-last`, `--add`, `--remot`,
  `--work`, `--tru`, `--yol`, `--approve-for`.
- **Every attached or `=` spelling in the table was ACCEPTED:** `-s=workspace-write`,
  `-sworkspace-write`, `--sandbox=workspace-write`, `-c=sandbox_mode=read-only`,
  `-csandbox_mode=read-only`, `--config=sandbox_mode=read-only`, `-pwide`, `--profile=wide`,
  `-o/dev/null`, `--remote=ws://127.0.0.1:1`, `-C/tmp`, `--cd=/tmp`, `--add-dir=/tmp`.

**The brief's three `codex sandbox` commands, re-run in this Do.**

- cwd: `.cache/codex-1031-probe/cwd-v4`, which is outside the bundle dir.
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

**The reviewer's suggested write probe, re-run here as well.** Last round the reviewer
recorded that it stopped at the app-server socket check on their host. Here it ran to the
end.

- The probe directory was `.cache/codex-1031-probe/review-probe` (`edit/`, `bundle/`,
  `shared/`), not `/tmp`, and the cwd was `edit/`. `TMPDIR` was `shared/`.
- **A**, with the driver's flags: `review fixture` / `read ok, cwd write ok, bundle write
  denied, TMPDIR write denied`, rc 0.
- **B**, the control, the same but without `exclude_tmpdir_env_var=true`: `TMPDIR write
  ALLOWED`. So that flag is what keeps `$TMPDIR` out.
- Codex itself made `codex-bwrap-synthetic-mount-targets-1000/` under `$TMPDIR`. A real codex
  builder therefore does write into `<out>/tmp`, which is one more reason the driver removes
  it, and makes it afresh for a retry.

## Red → green (the project's runner)

I ran `engine/scripts/run-verify.sh` (the C4 gate) from the instance root, with an absolute
`PDCA_BUNDLE` and `PDCA_WORKTREE`, under `timeout 1500`, on this bundle's final `patch.diff`.
The log is `.cache/codex-1031-probe/c4-verify-v4-final.log`.

```
== C4 green leg: … template/tests/test_builder_sandbox_codex.py template/tests/test_do_confine.py template/tests/test_evidence_provenance.py
Ran 20 tests … OK   /   Ran 3 tests … OK   /   Ran 48 tests … OK
== C4 red leg: bundle test(s) with the production change reverted
Ran 20 tests … FAILED (failures=85)   /   Ran 3 tests … FAILED (failures=1)   /   Ran 48 tests … OK
PDCA-EVIDENCE: C4 PASS — red without the fix, green with it
```

- **The red leg has 0 `ERROR`s, 0 `_FailedTest` and 86 `AssertionError`s.**
- **Every codex test method is red**, with only `test_gemini_keeps_its_bundle_grant` green on
  both legs, by design. Per test:
  - `off_and_widening_rows` 22;
  - `dir_grants…` 13;
  - `danger_full_access…` 12;
  - `keys_codex_ignores…` 7;
  - `mixed_channels…` 6;
  - `retry_gets_its_tmpdir_afresh` 4;
  - `confined_spellings…` 4;
  - `composed_argv_overrides…` 3;
  - `no_retry_on_scratch…` 2 (`attempt 2 was spawned, and found ['other:', 'missing']`);
  - and the rest, one or two each.
- **`test_evidence_provenance`** is in the run only because its comment changed. It is green on
  both legs, as a comment-only change must be.
- **Afterwards `git diff` was byte-identical to `patch.diff`.** The gate restored the tree.
- **My first C4 run failed on the green leg, and it was my test's fault.** The new cell's filter
  `"Do refused" in ln` also matched `_report_failed_do`'s two follow-up lines, which quote
  "the 'Do refused' line above". I narrowed it to `"— Do refused:"`. The production line was
  right in that run (`c4-verify-v4-a.log`).

## Refuting my own test

- **(a) Genuine red? Yes.**
  - With the production hunks reverted (the C4 red leg), every codex cell fails on an
    assertion: 85 failures across 19 codex tests, plus the rewritten `test_do_confine` cell.
  - Against v3's production, which is this patch without this iteration's fix, exactly the two
    new subtests fail, because attempt 2 is spawned on the stale scratch. Nothing else fails.
  - The gemini guard is green both ways, by design.
- **(b) Production path? Yes.**
  - `driver.advance` runs the real chain: `do_build` → `_do_build_command` →
    `_do_build_launch` → `_builder_launch` → `_codex_launch` → `_spawn_argv` /
    `_codex_unconfined` → `families.codex_argv_unconfined`.
  - The retry cells keep the real `_invoke_leaf_resilient` (its retry loop, `prompt_for` and
    `_fresh_builder_tmp`), the real `_invoke`, the real `_RetryHalt` handler, and the real
    `_drop_output_dir` and `_report_failed_do`. Only the executable is a stand-in.
- **(c) Fixture includes the fault? Yes.**
  - The new cell's dead attempt really leaves an EACCES-protected `sub/left`, or a mode-000
    `TMPDIR`, and the driver's own `rmtree` really fails on it. Nothing is mocked: no patched
    `rmtree`, no patched `_drop_builder_tmp`.
  - The other cells put the offending word into the builder argv or a `[families.codex]`
    override, run real interactive spawns, or write `$TMPDIR/scratch`, as in v3.

## Other runs

- **T3, `engine/scripts/run-suite.sh`:** see the T3 section above. The verdict is
  `root suite FAILED (rc 1), driver suite FAILED (rc 1)`, and it comes wholly from the
  pre-existing #1066 cell. Render, update-compat and the workflow tests pass.
- **T2, `engine/scripts/run-docs-check.sh`, final patch:** `docs lint clean, site render + link
  audit clean`. That includes the new in-page anchor at `docs/04-do.md:856`.
- **Host CI parity, `engine/scripts/run-host-ci.sh`, from the patched worktree, final patch:**
  `host CI parity on the patched tree — docs lint clean, site render + link audit clean`.
- **C5, `engine/scripts/run-prod-path.py`:** "1 added driver-suite test(s) import the production
  package 'pdca_harness'".
- **The target's commit hooks** (`.pre-commit-config.yaml`):
  - `gitleaks stdin --no-banner --redact --ignore-gitleaks-allow` finds no leaks, both over
    `patch.diff` and over each touched file. The host has gitleaks 8.21.2; the hook pins
    v8.30.1.
  - No touched path matches the machine-local-files filter.
  - The repo has no formatter or linter hook.
  - Every added Python line is at most 100 columns, and each changed file compiles
    (`py_compile`).

## A pitfall I hit (no effect on the patch)

My first scratch copy for the v3 discrimination run (`.cache/v3-1031`) silently stayed base
code.

- `git apply` run inside `$PDCA_WORKTREE/.cache/…` finds the enclosing repository and skips,
  rc 0, every patch path outside the current directory.
- I confirmed the worktree was untouched (`git diff` was identical to `patch.diff`).
- I re-made the copy as `.cache/v3b-1031`, with `GIT_CEILING_DIRECTORIES` set.
- Only the `v3b` run counts as evidence.

## NEEDS-HUMAN

NEEDS-HUMAN uncovered channel: `codex exec --approve-for-me` ("Route approval requests through automatic review using the workspace-write sandbox"). `codex exec --help` lists it on 0.172.0, re-checked this iteration, and the probe accepts it. No row of the brief's table covers it, so per the brief it gets no code. Its config spelling (`-c approvals_reviewer=…`, as iteration 2 recorded it) has no "sandbox" or "permission" substring, so the `-c` catch-all does not see it either. Please rule whether it joins the off table, in a follow-up or here.

NEEDS-HUMAN uncovered channel: `-c projects."<path>".trust_level=trusted`, the config form of `--trust`. It has no "sandbox" or "permission" substring, so the `-c` catch-all does not screen it. Codex reads keys as written, so a quoted path segment would be ignored as a key. Whether another spelling of project trust works through `-c` is untested.

NEEDS-HUMAN uncovered channel: options placed before `exec`. `codex --help` lists top-level `-s`, `-c`, `-p`, `-C`, `--add-dir` and `--dangerously-bypass-approvals-and-sandbox`, and the screen reads every option wherever it stands. For off and widening flags, that fails closed. But a confining `-s workspace-write` placed before `exec` (`["codex", "-s", "workspace-write", "exec"]`) counts as a read mode, and I could not check without a model run whether a top-level `-s` reaches `exec`. If it does not, codex runs under its config's mode and no line is printed. There is no code for this here; the template's argv puts `--sandbox` after `exec`.

NEEDS-HUMAN out-of-scope (already filed): T3 stays red on any host where `sandbox_bin_dir()` trusts the #950 copy, through `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (claude, interactive). It is reproduced on unpatched `f475324` in this Do, and it is tracked as **#1066** (open, P1). Clearing T3 needs #1066 fixed on `main`, not a change in this bundle. Auto-iterating on T3 alone cannot turn it green.

Deferred C1 (quoted keys) was resolved in iteration 2 in the fail-closed direction: a quoted or case-changed key never counts for confinement, and still counts against it. The human may overrule that. The cost of doing so is in `iteration-v2/build-notes.md` §1.

## Files outside the patch

- `$PDCA_WORKTREE/.cache/` is gitignored, and none of it is in `patch.diff`. It holds:
  - `codex-1031-probe/`: the probe cwd, the review-probe directory, the help and alias-probe
    output and script, and the C4, T2, host-CI, T3, discrimination and base logs;
  - `base-1031/`: the unpatched base `template/`;
  - `v3-1031/`: the scratch copy that stayed base code (see the pitfall above);
  - `v3b-1031/`: iteration 3's patch on the base, used for the discrimination run;
  - `applycheck/`: a pristine `git archive HEAD` tree, where `git apply --check` of the final
    `patch.diff` passed;
  - `base-leaves.py`: a copy of the base `leaves.py`, used for base line numbers.
- `git add -N template/tests/test_builder_sandbox_codex.py` (intent-to-add) is set in the
  worktree's index, so `git diff` includes the new file.
- The bundle copy of the test, `template/tests/test_builder_sandbox_codex.py`, is
  byte-identical to the worktree's.
- `touch <bundle>/x` was refused, so the codex probes wrote nothing into the bundle. Cleaning
  up `.cache/` is the harness's job.
