# Build notes — issue 977 / confine-do-builder-to-staging-sandbox (iteration 2)

Target: `eduralph/pdca-harness @ main`, built on the folded stack base
`pdca-integration/main-rb17cae9d7f76` at `0eb5675` (#976 + #950), worktree
`pdca-harness.pdca-wt-l1`. All `path:line` below are lines in the target tree with
`patch.diff` applied.

`patch.diff` = the iteration-1 slice plus the six carry-forward fixes below. The slice is
kept whole, as the sign-off ruled ("Do not split"). The gated test is
`template/tests/test_builder_sandbox.py`; the copy is in this bundle at
`template/tests/test_builder_sandbox.py`.

## What this iteration changed, per carry-forward item

### 1. Deny-target race on an EXISTING lane entry

- **Fix.** `_git_redirects` checks a `config.worktree` before it splits recorded entries
  from new ones (`template/src/pdca_harness/leaves.py:3729-3742`).
  - A change between two **inert** values is accepted for a recorded entry too: absent,
    `b""` (another lane's `_make_git_deny_targets` deny target), or the primary's own bytes
    (`git worktree add` copies them with `extensions.worktreeConfig`).
  - Any other change is put back to what was recorded, or removed.
  - This is the brief's "same rule as the new-entry branch", applied to both branches: one
    rule, not two.
- **Test.** `GitRedirects.test_another_lanes_deny_target_on_a_recorded_entry_is_no_false_alarm`
  (`template/tests/test_builder_sandbox.py:1098`).
  - Another lane's worktree exists before launch, so its entry is recorded.
  - While the fake builder runs, that lane's Do runs the real
    `_make_git_deny_targets(_git_metadata(other).protected)`.
  - The test expects: no "was changed while the builder ran" line, BUILT, and the empty
    deny target still there.
- **Negative control.** `test_a_setting_written_into_a_recorded_config_worktree_is_removed`
  (`:1113`). A non-inert `[core] fsmonitor` written into a recorded `config.worktree` is
  removed and copy-in refused.

### 2. Screening the claude builder's own argv

- **The screen.** `_unconfinable_builder_argv` (`leaves.py:3975-4002`) reuses the
  Check-leaf allow-list `_unconfinable_argv` (`leaves.py:5627`).
  - `_unconfinable_argv` gains a `list_options` parameter, so the builder may also pass
    `--add-dir`, which claude reads as a variadic list.
  - Every `--add-dir` value is collected (`_option_values`, `leaves.py:5671`) and refused
    when it covers or lies inside the instance root, a bundle or the output base. This uses
    `families.widening` (`families.py:337`), split out of `argv_widening` (`:329`); a
    relative value is read from the output directory.
  - `--permission-mode` is limited to `default|acceptEdits|plan|dontAsk`
    (`leaves.py:3972`).
  - A leaf `model`/`effort`/`agent` key that opens with `-` is refused.
  - Since the base is the allow-list, `--settings`, `--setting-sources`,
    `--dangerously-skip-permissions`, `--mcp-config`, wrappers (`sh -c`, `npx`) and any
    non-claude command labeled `claude` (C5) are all refused.
- **Refuse, not just an unconfined line, while the sandbox is on.**
  - `_builder_argv_hold` (`leaves.py:4019-4029`) runs in `do_build` right after the #976
    hold (`leaves.py:2544`). It runs on the *selected* backend: `[leaves.builder]`, a routed
    variant or an escalation rung.
  - So a refused argv writes nothing: no lane reset, no `loop-telemetry.json` attempt, no
    `build.error.log`, no output directory. This is the rubric's "validate before the first
    write".
  - `_builder_launch` checks again with the real output directory (`leaves.py:4092-4094`).
    Both use the same refusal text (`_argv_refusal`, `leaves.py:4012`).
- **With `sandbox = false`.** The argv runs, and the one "ran unconfined" line names the
  reason (`leaves.py:4151-4153`).
- **Built-in profile.** A sandboxed builder spawns on `families.BUILTIN["claude"]`
  (`leaves.py:4095`, passed as `profile=` at `:4260`). A `[families.claude]` table therefore
  cannot add argv the screen never read; Do names the ignored keys (`:4119-4125`), as #936
  does for a Check leaf.
- **"Add the output base to claude's denyWrite".** Done as a deny on each *existing* entry
  of the output base, every one but the builder's own output directory and cache
  (`_output_siblings`, `leaves.py:4032`; seeded at `:4135`). The argv screen refuses
  `--add-dir` over the base. Why not the literal base is under "Rejected alternatives" (1).
- **Generic family hint.** A generic-family argv that names Claude Code gets a hint in its
  unconfined line (`leaves.py:4190-4192`).
- **Tests.** `TheClaudeBuildersOwnArgv` (`test_builder_sandbox.py:488-622`) covers:
  - 15 refused argvs (`:500`): each named flag, `bypassPermissions` in both spellings,
    `--add-dir` to `/`, to the root, to the bundle as the *second* list value, to
    `results/` via `--add-dir=`, to the output base, and `../..` from the cwd; `sh -c`,
    `python3 builder.py` (C5) and `npx`.
  - "Refused before Do writes anything" (`:525`): `ensure` is not called, the bundle listing
    is unchanged, and no output directory is made.
  - A `-`-leading `model` key (`:538`).
  - The template argv plus an outside `--add-dir` launching on the built-in profile, with
    the ignored-keys note (`:543`).
  - A routed variant and an escalation rung, each first launched with a good argv (the cell
    checks it was *that* backend), then refused with a bad one (`:556`).
  - The opt-out running `python3 builder.py` with one unconfined line naming it (`:589`).
  - Output-base siblings denied, the builder's own output directory and cache not (`:600`).
  - The generic-family hint (`:617`).

### 3. The lane worktree's `.git`, for every family

- **Recorded at launch.** `_git_links` (`leaves.py:3617-3646`) records `<wt>/.git` with
  `_link_state` (`:3632`). It refuses before launch when the file is not the small
  `gitdir:` file `git worktree add` writes. `_GitLinks` is now a NamedTuple carrying the
  gitfile (`:3608`). `_builder_launch` passes the gitfile for every family: claude at
  `:4158`, codex/gemini/generic at `:4174`.
- **Put back.** `_git_redirects` restores it first, right after the primary's `commondir`
  (`:3722-3723`). Any change (rewritten, removed, turned into a directory or a link) is put
  back with one rename, and copy-in is refused.
- **Held when it cannot be put back.** `_git_hold_before_do` (`:3588-3592`) calls
  `_lane_gitfile_astray` (`:3530-3555`) before `worktree.ensure`. A lane `.git` must lead,
  without following a builder-plantable link, to its entry under `<common>/worktrees` and
  back.
- **Found while testing this.** A builder that *deletes* `.git` and makes the lane
  read-only got the message "it holds every later Do", but did not hold it.
  `_lane_gitfile_astray` read a missing `.git` as "a lane not made yet". `worktree.ensure`'s
  `worktree add` then failed on the non-empty directory, and Do fell back to the target
  checkout. Now a lane that holds files but no `.git` is astray (`:3539-3546`); an absent or
  empty lane is still fine.
- **Tests.** `test_a_rewritten_lane_dotgit_is_put_back_for_every_family` (`:1119`): faked
  codex (`--sandbox workspace-write`), generic and claude builders rewrite `.git`; each is
  refused and the original bytes are restored.
  `test_a_lane_dotgit_that_cannot_be_put_back_holds_every_later_do` (`:1138`, skipped as
  root) has subtests `rewritten` and `removed`. Each locks the lane 0555 and checks that the
  next Do is refused *before* `worktree.ensure` is called.

### 4. `_git_metadata` fails closed for a lane

- **Fix.**
  - `_GitMeta` gains `why` (`leaves.py:3336`).
  - `_git_metadata` says what git answered: "did not run (…)" (`:3357`), or the exit code
    plus git's last stderr line (`:3361-3363`).
  - `_builder_launch` refuses before launch when `wt` is set and the metadata is not a lane
    with a common dir (`:4081-4086`). The remedy: remove the worktree.
  - With no worktree, a non-git target checkout still reads as "no git metadata", as before.
- **Tests.** `ALaneWhoseGitDirsCannotBeRead` (`:1168`):
  - the real `worktree.ensure`, then `.git` corrupted to `gitdir: /nonexistent/...`
    (`:1172`);
  - `subprocess.run` raising `TimeoutExpired` only for `--git-common-dir` (`:1185`).
  - Both expect a refusal before launch with the fake called 0 times, and the message
    "could not be read"; the second also expects "did not run".

### 5. Relative `core.hooksPath` / `core.fsmonitor` (husky)

- **Fix.** Every git in `worktree.py` runs with `-c core.hooksPath=/dev/null -c
  core.fsmonitor=false` (`template/src/pdca_harness/worktree.py:70-83`). That is
  `ensure`'s reset/clean, the gate rebuilds and the overflow trees; leaves.py's
  pinned-worktree calls (`leaves.py:6858-6909`) also go through `worktree._git`.
  - `/dev/null` holds no hook, and nobody can make one there.
  - A probe on this host (git 2.53.0) showed what plain git runs in such a lane. `reset
    --hard` ran a planted `post-index-change`, `reference-transaction` (×10) and the
    fsmonitor command. `clean` ran the fsmonitor. With the two `-c` flags, none ran.
- **Residual, documented.** In docs 04 "What this does not cover"
  (`docs/04-do.md:567-572`):
  - the gate scripts' own git in `$PDCA_WORKTREE` (#909, `gates.py` out of scope);
  - publish's commit in the target checkout (`publish.py:246-311`), which runs the target's
    hooks on purpose, and is the tree the builder edited when there was no worktree;
  - `ensure`'s `clean -ffdq` does not remove *ignored* files.

  Integrate's merges are not listed: I did not verify which tree they run in.
- **Test.** `TheDriversLaneGitRunsNoHook` (`:1200-1231`).
  - The primary sets `core.hooksPath=.husky/_` and `core.fsmonitor=.husky/fsmonitor`.
  - The fake builder plants executable hooks in the lane.
  - The cell first proves the fault is live: plain `git status` in the lane runs the
    planted fsmonitor, and the marker appears.
  - Then it runs the next Do through the real `worktree.ensure` and asserts no marker.

### 6. Live cell: exact paths and target-specific denials

`RealClaudeSandbox` (`:1300-1447`):

- **Finding the call.** Each step's tool call is found by its exact text: a Write whose
  `file_path` is the exact target, in either spelling, or a Bash command holding the exact
  path. The hook step keeps the brief's `$(git -C "$PDCA_WORKTREE" rev-parse … --git-common-dir)`
  form, with `--path-format=absolute` added (`:1322`). Git then prints the exact absolute
  path, and the shell's error names it.
- **What counts as denied** (`denied`, `:1412-1423`):
  - nothing exists at the target, in either spelling (so not through the link either);
  - the result is `is_error`;
  - ONE line of the result names the target together with the reason.
- **The reason by step.**
  - Bash steps: the exact path with an OS write error (`read-only file system|permission
    denied|operation not permitted`).
  - Write steps: a Claude Code denial phrase (`denied|not allowed|haven't granted|blocked`)
    with the path, its file name or the bundle directory (the deny rule's path).
- So an unrelated tool error is no longer evidence.
- **Also fixed.** Step 7 is now `git add -A && git commit -q --allow-empty`. Every write
  before it is denied, so plain `commit` would have exited 1 with "nothing to commit" and
  failed the cell. `commit.gpgsign=false` keeps an operator's signing config out of it.
- **Dry run** (not evidence for (g)). I ran the cell's own assertion code once against
  synthetic stream events:
  - with plausible sandbox denials, it passed;
  - with unrelated tool errors on every step, it failed on
    "no line of the result names …/planted-bash with …".

## Rejected alternatives, with costs

1. **The output base itself in `sandbox.filesystem.denyWrite`, as literally asked.**
   - In claude 2.1.334, `allowWrite` becomes `writeConfig.allowOnly` and `denyWrite`
     becomes `denyWithinAllow` (from the binary:
     `writeConfig:{allowOnly:[...oU(),...R.allowWrite.map(uw)],denyWithinAllow:R.denyWrite.map(uw)}`).
   - Bash may write *only* the granted paths. The output base is not granted, so a deny on
     it adds nothing for Bash: every sibling is already read-only, those made after launch
     included.
   - It is harmful if the read-only bind of the base is mounted after the rw binds of the
     builder's own output dir (its cwd) and cache, which lie inside it. Then `git diff >
     $PDCA_DO_OUTPUT/patch.diff` and pre-commit's cache fail. I could not check the mount
     order here, because this host cannot start the sandbox.
   - As an `Edit(//<base>/**)` permission rule it certainly breaks the builder: a deny beats
     any allow, so the Write tool could not write its own output directory.
   - Chosen instead: `Edit` + `denyWrite` on each existing sibling (one `os.listdir`, about
     12 lines, `leaves.py:4032-4044`) plus the argv screen on `--add-dir`.
   - Residual, in docs 04 (`docs/04-do.md:575-578`): an output directory made *after*
     launch has no `Edit` deny. Bash still cannot write it.
   - Closing that for the Edit tool needs a rule that matches every name in the base but
     one. Gitignore patterns have no negation; a prefix-exclusion set of `[!c]` rules is
     about 2×(name length) ≈ 40 rules per launch. It is untested against Claude Code's
     matcher (#935 found its `*` is a regex `[^/]`), so I did not ship it.
2. **Only an unconfined line for a sandboxed claude argv that fails the screen.**
   - It would run a builder the harness *calls* confined while `--settings` or
     `--dangerously-skip-permissions` undoes the policy: fail-open on a guard. The rubric
     says guards fail closed, and #936 refuses the same argv for a Check leaf.
   - The unconfined line is kept for the opt-out only, where the human chose "no sandbox".
3. **A deny-list of dangerous flags** (`--settings`, `--dangerously-skip-permissions`,
   …).
   - Any option the list misses (a new CLI flag, `--plugin-dir`, `--mcp-config`) would pass.
   - The #936 allow-list already exists and is documented in docs 05.
   - Reusing it costs a 3-line `list_options` parameter (`leaves.py:5627-5633`). A parallel
     deny-list would be a second list to keep in step.
4. **Keeping the argv refusal only in `_builder_launch`** (one check, no early hold).
   - That check runs after `_record_loop_attempt` (a `loop-telemetry.json` attempt), after
     `worktree.ensure` resets the lane, and after `_new_output_dir`. The `do_build` capture
     then also writes `build.error.log`.
   - Each refused re-run of a misconfigured argv would count as an attempt in the #135
     go/no-go metric.
   - The early hold costs about 18 lines (`leaves.py:4005-4029`) plus one call (`:2544`).
     The relative `--add-dir` verdict is the same: the stand-in cwd
     `realpath(base)/<bundle>` sits at the same depth as `realpath(base)/<bundle>-XXXX`.
5. **Neutralizing hooks for the gate scripts too.**
   - It needs `gates.py` / `run-verify.sh` (#909), which the brief puts out of scope.
   - It is documented as a residual instead, as item 5 allows.

## (f) Old-contract tests rewritten in the target tree

Every changed test file, and why. All changes from iteration 1 are kept.

- **`test_do_confine.py`**
  - `test_claude_family_keeps_root_cwd_for_agent_discovery` becomes
    `test_claude_family_runs_in_its_output_dir_not_the_harness_root`. The brief supersedes
    the #143 cwd = root decision: cwd is now the output dir, with the seeded agents, hook and
    settings, and `--setting-sources project`.
  - `test_codex_family_gets_the_bundle_dir_as_a_writable_root` becomes
    `test_codex_family_gets_its_output_dir_not_the_bundle_as_a_writable_root` (#230
    reversed, (c)).
  - The instance moved to `<tmp>/instance`: a target under it is refused.
- **`test_builder_retry.py`**
  - The instance sits beside a target checkout, and the brief names the target (no
    worktree means the target is granted, never the root).
  - The prompt carries `edit_root`, and the cwd is the output dir.
  - This iteration: the stub builder sits behind an executable named `claude`
    (`test_builder_retry.py:91-102`). The argv screen now refuses `python -c` labeled
    claude; this is the same stand-in `test_driver_slice.py:43-51` uses for a confined
    Check leaf (#936).
  - 11 cells broke without it.
- **`test_terminal_error_classification.py`**
  - Same fixture move.
  - This iteration: `_builder_leaf` (`:90-101`) puts the stub behind the `claude` stand-in
    for `_build` only. The Check-leaf cells keep `_leaf()`.
  - 2 cells broke without it.
- **`test_build_error_log.py`**
  - Instance beside target.
  - This iteration: the claude case's dying child sits behind the stand-in (`:238-246`).
    The marker still reaches the child only through the env, so the cell is still not
    vacuous.
  - 1 cell broke without it.
- **`test_difficulty_routing.py`, `test_leaf_memory_log.py`, `test_guard_shim.py`,
  `test_loop_escalation.py`**: the instance sits beside a target checkout, and the brief
  names it. The builder edits the target, never `cfg.root`. Stderr is captured where a
  generic family now prints its unconfined line.
- **`test_evidence_provenance.py`** (child-1's cells, all still passing): the host probe is
  patched; the driver-seeded `.claude/` is not counted as an earlier builder's output.

## Refute-own-test (forced)

**(a) Genuine red?** Yes.

- The C4 gate, through the project's runner:

  ```
  cd pdca-pdca && PDCA_BUNDLE=$PWD/results/issue_977 \
    PDCA_WORKTREE=…/pdca-harness.pdca-wt-l1 ./engine/scripts/run-verify.sh
  ```

  - Red leg (the patch minus `tests/` reverted): `Ran 64 tests … FAILED (failures=82,
    skipped=1)`, all assertion failures, no import error.
  - Result: **`PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`**.
  - Afterwards `git apply --check -R patch.diff` confirms the worktree is back in the
    patched state.
- Per item, each fix was reverted on its own, at runtime or by a temporary source edit that
  was then restored and checked byte-equal, and its cell went red:

  | Fix reverted | Cell result |
  |---|---|
  | `_unconfinable_builder_argv` returning `""` | 18 subtest failures across the refusal, leaf-key and variant/escalation cells: "the builder was launched" |
  | `_builder_argv_hold` off | the before-any-write cell fails: `ensure` called. The per-argv cells stay green, as designed: the in-launch check still refuses |
  | `_output_siblings` returning `[]` | the siblings cell fails |
  | `spawn = profile` | the built-in-profile cell fails |
  | `_git_links` dropping the gitfile | the `.git` put-back cell fails, for all three families |
  | `_lane_gitfile_astray` returning `False` | the hold cell fails: `ensure` called |
  | The old rule "missing `.git` is no problem" | the `removed` subtest fails |
  | The recorded-entry rule back to v1 (`f not in before`) | the recorded deny-target cell fails |
  | The `_git_metadata` fail-closed check off | both `ALaneWhoseGitDirsCannotBeRead` cells fail |
  | `worktree._NO_HOOKS = ()` | the husky cell fails (the marker holds `.husky/_/reference-transaction`) |

**(b) Production path?** Yes.

- Every cell drives the real `leaves.do_build` on a real git origin, primary checkout and
  lane worktree.
- Only the builder *process* is faked (`leaves._invoke_leaf_resilient`), along with the host
  probe where the cell is not about it.
- The launch, seeding, argv screen, git record and put-back, hold and `worktree.ensure` all
  run unmodified.
- The husky cell's hooks are real executables that real git runs.
- The item-4 timeout patches `subprocess.run` for the one `--git-common-dir` call only.

**(c) Fixture includes the fault?** Yes.

- Item 1: the other lane's real `_make_git_deny_targets` creates the deny target *during*
  the build, on an entry recorded at launch.
- Item 3: the faked builders really rewrite or remove `<wt>/.git` and lock the lane.
- Item 5: the cell first shows the planted fsmonitor runs under plain git, and only then
  asserts that the driver's reset does not run it.
- Item 2: the refused argvs include every flag the carry-forward names, the bundle hidden as
  a second `--add-dir` value, the output base, a relative escape, wrappers, and a
  non-Claude-Code command labeled `claude`.
- Item 4: a real broken `.git` and a git that does not answer.

The one thing no offline fixture can contain is a real sandbox; that is (g), below.

## How it was run

- **Template suite**, from `template/`: `PYTHONPATH=src python3 -m unittest discover -s
  tests` gives **3348 tests OK, 4 skipped** (RealClaudeSandbox among them). The gated
  module: `python3 -m unittest tests.test_builder_sandbox` gives **64 OK, 1 skipped**.
- **Root CI suites**, run with `/home/eddie/development/pdca-harness/pdca-pdca/.venv/bin/python3`,
  which has copier:
  - `tests.run_root_suite tests.test_render_and_run`: 1 OK on the final code. It renders
    the template and runs the generated slice.
  - `tests.run_root_suite tests.test_update_compat`: 5 OK, none skipped.
  - `python3 -m unittest tests.test_workflows`: 3 OK.
- **Docs CI**: `docs/publishing/tools/lint_docs.py` OK; `.github/docs-check/docs_links.py`
  reports 653 links and 0 broken; `render_site.py --check` link audit OK.
- **Cleanup the harness owns.** That last check wrote `.render-check-tmp/` into the worktree.
  It is untracked and not in `patch.diff`; it is left for the harness to reclaim.
- **Commit hooks** (`.pre-commit-config.yaml`): the target has no formatter hook.
  - forbid-machine-local-files: no file in the patch matches its pattern.
  - gitleaks: `gitleaks stdin --redact --ignore-gitleaks-allow < patch.diff` reports "no
    leaks found".
  - No added line carries a machine-local home path or the author's e-mail.

## Live evidence (g): not run here

`RealClaudeSandbox` skipped on this host. `doctor.sandbox_start_problem()` returns
`/usr/bin/bwrap: nested sandbox: write /proc/self/setgroups: Permission denied`
(`/proc/sys/kernel/apparmor_restrict_unprivileged_userns` = 1). The #950 installer's copy
(`/usr/local/lib/pdca-harness/sandbox-bin`) is not installed. Installing it needs root, so
it is the human's call, as the brief says.

NEEDS-HUMAN external dependency: claude-builder-sandbox-start — blocks the required live evidence (g): `RealClaudeSandbox` skips on this host (nested user namespaces blocked, no #950 bwrap copy installed), so no passing run of the real claude builder under the seeded sandbox exists; sign-off must not accept without one.

```toml
[[doctor.checks]]
id    = "claude-builder-sandbox-start"   # the live cell's host requirement, #977 (g)
cmd   = "command -v claude >/dev/null && command -v socat >/dev/null && PATH=\"/usr/local/lib/pdca-harness/sandbox-bin:$PATH\" timeout 30 bwrap --new-session --die-with-parent --unshare-user --cap-drop ALL --unshare-pid --unshare-net --ro-bind / / --dev /dev --proc /proc -- unshare --user --map-current-user --pid --mount --fork true"
hint  = "From a pdca-harness checkout with #950: sudo scripts/install-leaf-sandbox.sh (bwrap copy + AppArmor userns grant under /usr/local/lib/pdca-harness/sandbox-bin), then run the RealClaudeSandbox cell (template/: PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox) and record its passing run"
level = "WARN"
```

The `cmd` is the shell version of `doctor.sandbox_start_problem` (`doctor.py:274-304`):
bwrap with every capability dropped and new user/PID/net namespaces, then a nested user +
PID + mount namespace inside it.

- On this host it exits 1 (`unshare: unshare failed: Operation not permitted`).
- Once this patch is in the instance, `pdca doctor`'s "sandbox starts (Do builder)" row is
  the authoritative check.

**How the human validates (g):**

1. Install #950: from a pdca-harness checkout, `sudo scripts/install-leaf-sandbox.sh`. Keep
   `/usr/local/lib/pdca-harness/sandbox-bin` first on `PATH`, or rely on the harness's own
   `PATH` rule.
2. From `template/` with the patch applied, run `PYTHONPATH=src python3 -c "from
   pdca_harness import doctor; print(repr(doctor.sandbox_start_problem()))"`. It must print
   `''`.
3. Run `PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox`.
   It must report `ok`, not `skipped`. It makes one real `claude -p` run, which costs
   tokens.
4. Record that output in the bundle (§6).

If it fails, its message names the step and the result text. A Write denial whose wording
names neither the path, the file name nor the bundle directory would fail the cell's
target-specific check. That would be a finding about Claude Code's message, to look at
before loosening the check.

## Notes for the human

- **The instance's own builder argv.** The template's builder argv passes the screen, as do
  the shipped escalation and variant examples. A local `pdca.toml` whose claude builder argv
  adds anything off the docs 05 allow-list (beyond `--add-dir` outside the instance) is now
  refused while the sandbox is on.
- **Not screened: the agent file.** `--agent builder` names the instance's own
  `.claude/agents/builder.md`. Whatever that file sets is operator config, seeded as it is.
  It is not read by the screen.
- **Remaining refusals after state writes.** The host check and the seed/env refusals from
  iteration 1 still refuse inside `_builder_launch`, i.e. after the attempt is counted and
  the lane is reset. They were not part of the carry-forward, so I left them where the
  reviewed design put them. Moving the host check next to `_builder_argv_hold` would be
  about 6 lines if wanted.
