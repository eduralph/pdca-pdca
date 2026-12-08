# build-notes — issue_977: the Do builder writes nowhere in the harness instance

Target: eduralph/pdca-harness @ main. Worktree `$PDCA_WORKTREE` = `pdca-harness.pdca-wt-l1`,
base HEAD `0eb5675` ("pdca-integrate: issue_950"; carries #976 and #950). Every `path:line`
below is in that worktree with the patch applied, unless marked "base".

## What the change does

**Invariant restored:** the Do builder writes only its worktree, that worktree's git metadata
and its own output directory. It never writes a bundle or anything under `cfg.root`. This
holds for every family: a claude builder is confined by a seeded sandbox, codex and gemini by
their own sandbox when their argv turns it on, and anything left unconfined says so on every Do
and still meets child-1's copy-in refusal.

Before, on base, a claude builder ran with cwd = `cfg.root` under `acceptEdits` with free Bash
(base `leaves.py:2492-2519`). Codex was granted the bundle as a writable root (#230). Now:

### Claude builder (`profile.cwd_discovery`): `_builder_launch`, `template/src/pdca_harness/leaves.py:3896-3978`

- **Where it runs.** The cwd is child-1's output directory, `<instance>.pdca-do/<bundle>-XXXX`
  (`leaves.py:3978`, `_Launch(staging, …)`).
- **Seeded project.** `_seed_builder_project` (`leaves.py:3701`) copies in the instance's
  `.claude/agents` and `.claude/hooks`. `_seed_builder_settings` (`leaves.py:3808-3870`) writes
  `.claude/settings.json`.
  - Its base is `_seed_sandbox_settings(…, confined=True)` (`leaves.py:3840`), the same seed a
    confined Check leaf gets: `sandbox.enabled`, `allowUnsandboxedCommands: false`,
    `failIfUnavailable: true`, the #935 credential deny and the #936 operator denies.
  - `sandbox.filesystem.allowWrite` covers the edited tree, its git dirs and the per-lane cache
    (`:3846-3847`).
  - `denyWrite` and `Edit(//…/**)` denies cover the instance root, a relocated bundle root, the
    bundle, the protected git metadata and the seeded `.claude/` itself (`:3843`, `:3848-3852`,
    `_edit_denies` at `:3790`). Each path is given in both its spelled and its resolved form.
  - `Edit` patterns cover `<common>/worktrees/*/{commondir,gitdir,config.worktree}` (`:3853-3854`).
  - The instance's own `permissions.deny` / `ask` rules are re-anchored to absolute paths
    (`_instance_permission_rules` `:3758`, `_anchored_rule` `:3730`; merged at `:3856-3865`).
  - `Read(//…/**)` allows cover the guarded paths (`:3861-3863`). See "Decisions".
  - The PreToolUse hook is registered as
    `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/builder_guard.py"` (`:3866-3869`), and
    `$CLAUDE_PROJECT_DIR` is the output directory.
- **Argv.** `extra_argv` = `--add-dir <edit_root>` plus `--setting-sources project`
  (`:3968-3969`). The scope flag is claude's literal `_CLAUDE_SCOPE_ARGV`, because a profile
  override could empty it (`_builder_scope_argv` `:3873`). No bundle grant.
- **Git metadata.** `_git_metadata` (`:3335-3370`) grants `git rev-parse --git-dir` and
  `--git-common-dir`, so `git add` / `git commit` work. It protects these:
  - `config`, `config.worktree`, `hooks`, `modules`, `commondir` and `gitdir` (`_GIT_PROTECTED`
    `:3298`);
  - other lanes' git dirs and the primary's `HEAD` / `index`;
  - the worktree's `.git` file.

  `hooks/`, `modules/` and `config.worktree` are denied even when absent: they are created
  empty before launch by `_make_git_deny_targets` (`:3373-3394`, called at `:3953`), so the
  sandbox has a path to deny.
- **Tool caches.** `XDG_CACHE_HOME` and `PRE_COMMIT_HOME` point at
  `<instance>.pdca-do/.cache-<tree>-<digest>` (`_tool_cache` `:3282-3290`, env at
  `:3965-3967`). They are set only when the sandbox is on. One cache per edited tree means one
  per lane, kept across Dos.
- **Fail closed.**
  - Any seed failure raises `DoRefused` before launch (`:3949-3964`), and the output directory
    is dropped (`leaves.py:4069-4073`).
  - A granted git dir or cache inside a guarded path is refused (`:3932-3939`).
  - A cache that is a link is refused (`:3928-3931`).
  - Unconfinable env is refused (`:3941-3943`).
- **Pre-launch host check.** `doctor.sandbox_start_problem()` runs at `:3944-3948`; a non-empty
  answer refuses with `doctor.SANDBOX_START_REMEDY`.

### No worktree: `_builder_edit_root`, `leaves.py:3247-3279`

When `worktree.ensure` returns None, the brief's target checkout (`_primary_checkout`) is the
edited tree, provided it resolves outside every `_guarded` path (`:3239-3244`: the instance
root, the bundle root if outside it, the bundle). An unresolved or inside target raises before
launch. The cwd is never `cfg.root`. It is called at `leaves.py:4060`, before the output
directory exists. The builder prompt says "you edit in place" only in this case
(`_build_prompt`, `leaves.py:4196`).

### Codex / gemini / generic: `leaves.py:3979-4010`

- **Where it runs.** The cwd is the edited tree, as before (#136). The grounding flag now
  grants the **output directory, not the bundle** (`:3979`), which reverses #230.
- **Temp roots.** A family with `temp_roots_off_argv` (codex) gets
  `-c sandbox_workspace_write.exclude_slash_tmp=true -c …exclude_tmpdir_env_var=true`, with
  `TMPDIR=<out>/.tmp` (`:3980-3990`; codex built-in at `families.py:179`).
- **Confinement is read from the argv.** `families.own_sandbox_on` (`families.py:348`) needs:
  - an on spelling (`--sandbox workspace-write`, `-c sandbox_mode=…`; gemini `-s` / `--sandbox`);
  - no off spelling;
  - every config override that names the sandbox to be listed as on or ok (`families.py:360+`).

  `families.argv_widening` (`families.py:329`) rejects an `--add-dir` / `-C` / `--cd` /
  `--include-directories` that covers or lies inside the instance root, a bundle or the output
  base (`leaves.py:3994-4002`).
- **New profile fields** (`families.py:101-122`, codex `:167-183`, gemini `:191-193`) are
  validated like the existing ones (`_SPELLING_LISTS` `:128`, `_spelling_list` `:238`; applied
  at `:229`).
- **Unconfined runs.** Any unconfined builder (sandbox off, widened, no mechanism, the opt-out)
  prints one `ran unconfined` line per Do, from the `finally` after the builder stops, so
  retries do not repeat it (`_after_builder` `leaves.py:4021-4029`, called at `:4133-4137`).
  Child-1's copy-in refusal still applies.

### The opt-out: `[leaves.builder] sandbox = false`

Parsed at `config.py:697` into `Config.builder_sandbox` (`config.py:261`). A value that is not
a bool gets a note and is treated as `true` (fail-closed). When false, the `sandbox` block is
popped (`leaves.py:3850-3851`). The cwd, the `Edit` denies, the instance rules and the hook all
stay. The unconfined line reads `[leaves.builder] sandbox = false` (`leaves.py:3972-3973`).
Doctor stops expecting the builder sandbox (`doctor.py:361-362`).

### Doctor: `template/src/pdca_harness/doctor.py`

- `_builder_sandbox_expected` (`:355-366`) counts the builder, its variants and its escalation
  rungs. `_sandbox_expected` uses it (`:346-347`).
- The bwrap/socat rows are Linux-only (`:916-922`).
- A new REQUIRED row, "sandbox starts (Do builder)", runs `sandbox_start_problem()`
  (`:274-304`, `:933-937`). That function runs bwrap with `--cap-drop ALL` and new user, pid and
  net namespaces. Inside it, the seccomp helper's own first step runs: a nested userns with
  setgroups / uid_map / gid_map, then pid+mount (`_NESTED_SANDBOX_PROBE` `:241-271`). It uses
  the bwrap the leaf would run (`_leaf_path`, #950). The remedy is `SANDBOX_START_REMEDY`
  (`:226-230`).

### Git redirect checks (no deny covers these for good)

1. **Before `worktree.ensure`.** `_git_hold_before_do` (`leaves.py:3521-3558`), called at
   `:4051` before `worktree.ensure` at `:4056`, runs no git. It works out the common dir from
   files alone (`_static_common` `:3497`). It refuses on:
   - any link a builder could have made on a path git follows (`_git_symlinks` `:3472`);
   - any `<common>/commondir`;
   - a lane `commondir` other than `../..\n`;
   - a `gitdir` that is not a small regular file.
2. **At launch.** `_git_links` (`:3567-3586`) records the primary's `commondir` and every
   `worktrees/*/{commondir,gitdir,config.worktree}`. It is called after the deny targets are
   made (`:3978`).
3. **After the builder stops, however it ended.** `_git_redirects` (`:3625-3698`) runs in the
   `finally` at `:4133-4137`:
   - It puts back the primary's own `commondir` first, before any walk.
   - Recorded files must read as they did at launch. A new entry's `commondir` must be exactly
     `../..\n`. Its `config.worktree` must equal the primary's bytes or be empty. Its `gitdir`
     must be a small regular file; one that does not lead back only gets a report.
   - Links are reported.
   - Any change or link refuses copy-in through `_bring_in(…, refuse_with=…)` (`:4162-4169`;
     `_bring_in` at `:3071`).
   - A file that cannot be put back says it "holds every later Do", and step 1 then holds every
     later Do.

### Background Bash and the runtime probe

`_BashSandboxProbe` (`leaves.py:6769`) skips background Bash results (`_in_background`
`:6763`). The wrapper resets it per spawn (#934). A sandbox that died at runtime refuses
copy-in with `_sandbox_dead_line` (`:4013-4018`, `:4166-4167`).

### Template and docs, kept in step

- `template/pdca.toml.jinja:504-513`: where the builder runs, and the commented
  `# sandbox = false`. The command is named as `{{ cli_name }} doctor` (`:508`).
- `template/pdca.toml.jinja:517-523`: the codex comment now says it is granted the output
  directory, not the bundle; the temp roots stay closed; and it prints the unconfined line.
- `template/.claude/agents/builder.md.jinja:16-22`: the hook comment now says the cwd is the
  output directory under `<instance>.pdca-do/`.
- `docs/04-do.md:428` adds a new section, "Where the builder runs (issue #977)": a family table,
  the seed, no worktree, the git rules (symlinks unsupported), the host check and opt-out, other
  families, and the residuals the brief lists. Earlier in the file, the #94 / #976 paragraphs and
  "What this does not cover yet" are updated.
- `docs/09-configuration-reference.md:173`: the `sandbox` row. `:192`: the `cwd_discovery` row
  is rewritten (it superseded "keeps cwd = harness root"). `:193+`: the new family fields.
- `docs/08-command-reference.md:412`: the doctor rows.

## The six carried-over iteration-v10 findings: one Case cell each

| Finding | Fix | Cell (`template/tests/test_builder_sandbox.py`) |
|---|---|---|
| Concurrent deny-target race | `_make_git_deny_targets` (`leaves.py:3373-3394`): `mkdir` / `O_CREAT\|O_EXCL\|O_NOFOLLOW`. `FileExistsError` is kept when `lstat` shows the right kind and no link. | `test_two_lanes_making_the_same_deny_target_do_not_refuse` (:891) |
| macOS doctor false MISSING | Linux-only bwrap/socat and start rows (`doctor.py:916-937`). `sandbox_start_problem` returns "" off Linux (`:286-287`). | `test_missing_bwrap_and_socat_are_reported_on_linux_but_not_on_macos` (:684) |
| A stuck read-only `<common>/commondir` must hold later Dos | `_git_hold_before_do` before `worktree.ensure` (`leaves.py:4051`), refusing on any `<common>/commondir` (`:3539-3540`). | `test_a_commondir_already_there_holds_do_before_worktree_ensure` (:832), `test_one_that_cannot_be_put_back_holds_every_later_do` (:842) |
| Unbounded read in `_link_state` | One `O_NOFOLLOW` fd; `fstat` size > 4096 → `"?"`; reads at most 4097 bytes; catches `Exception` (`leaves.py:3397-3418`). The primary's `commondir` is put back before any walk (`:3656-3659`). | `test_a_huge_gitdir_is_removed_without_reading_it_whole` (:792), `test_link_state_reads_no_further_than_its_cap` (:806) |
| Sparse-checkout `config.worktree` wrongly removed | A new entry's `config.worktree` is accepted when it equals the primary's bytes or is empty (`leaves.py:3663`, `:3679-3681`). | `test_another_lanes_sparse_worktree_is_left_alone` (:861), `test_another_lanes_empty_deny_target_is_no_false_alarm` (:878) |
| Symlinked-ancestor refusal message | `_plantable` (`leaves.py:3421-3431`): a link in a directory this user neither owns nor can write (e.g. `/var`→`/private/var`) is followed, not reported. `_GIT_LINKED` (`:3319-3324`) no longer says "Remove them"; it says to re-create such a worktree from its real path. | `test_a_link_in_a_directory_no_builder_can_write_is_followed` (:917), `test_a_link_the_builder_made_is_named_and_no_system_directory_is` (:930) |

The iteration-v10 C5 item (readiness checked before launch, not only from the stream) is
covered by the pre-launch `sandbox_start_problem` check (`leaves.py:3944`). The runtime stream
probe stays as a second check.

## Decisions (made at Do's discretion)

- **`Read` allows on the instance root, bundle root and bundle** (`leaves.py:3861-3863`). The
  builder must still read `brief.md` and the planning artifacts it names, and those now sit
  outside its cwd. These are Read-only allows, and every deny, the instance's secret-read denies
  included, takes precedence in Claude Code.
- **An empty new-entry `config.worktree` is accepted.** Another lane's Do creates exactly that
  file as its deny target (`_make_git_deny_targets`), and an empty `config.worktree` adds no
  setting. Refusing it would make two parallel lanes refuse each other.
- **`_new_output_dir` keeps child-1's `wt` argument**; the guarded paths are added
  (`leaves.py:2669`, call at `:4062`). Passing `edit_root` there broke a child-1 assumption,
  which I reverted.
- **`_SEEDED = {".claude", ".tmp"}`** (`leaves.py:3230`). `_drop_output_dir(only_if_empty=True)`
  (`:2695`) treats a directory holding only driver-seeded names as empty, so a refused Do leaves
  no output directory behind.
- **The opt-out key is `[leaves.builder] sandbox`**, per brief (d): "name final at Do's
  discretion".

### Rejected, with cost

- **Running `git rev-parse` before `worktree.ensure` to find the common dir.** Git follows the
  very `commondir` being checked; iteration-v10 reproduced a hook running through exactly that.
  `_static_common` reads two small files instead (`leaves.py:3497-3518`, 22 lines).
- **Denying the whole common dir.** The brief requires `git add` / `git commit` to succeed in the
  live cell, and both write objects, refs and the index there. So the common dir is granted and
  only `_GIT_PROTECTED` is denied. Writes to refs and objects are a listed residual
  (docs 04 §Residuals).
- **Keeping cwd = `cfg.root` and adding only `Edit` denies.** That leaves Bash unconfined, which
  is the defect itself. It cannot restore the invariant.

## (f) Existing tests rewritten, and why

Each one asserted the old contract, ran on a host whose sandbox cannot start, or put the target
checkout inside the instance root:

- **`template/tests/test_do_confine.py`**
  - base `:86` `test_claude_family_keeps_root_cwd_for_agent_discovery` →
    `test_claude_family_runs_in_its_output_dir_not_the_harness_root`. It asserts workdir = the
    output directory, the seeded files, and
    extra = `["--add-dir", wt, "--setting-sources", "project"]`. It is superseded per
    iteration-v3 §9.
  - base `:116` `test_codex_family_gets_the_bundle_dir_as_a_writable_root` →
    `test_codex_family_gets_its_output_dir_not_the_bundle_as_a_writable_root`. It asserts
    `extra[:2] == ["--add-dir", out]`, that the bundle is not granted, the temp-roots flags, and
    no unconfined line. It reverses #230 per brief (c).
  - The instance root moves to `tmp/instance`, with the target as a sibling. The old target sat
    under the root, which is now refused.
- **`test_evidence_provenance.py`** (child-1)
  - `_Case.setUp` patches `doctor.sandbox_start_problem` to `""` with `create=True`. The builder
    is faked, so this host's answer must not decide a cell; on this host the probe fails.
  - The "fresh output dir" check ignores the seeded `.claude`.
  - All child-1 cells pass.
- **`test_build_error_log.py`**
  - The brief names a target beside the instance, because with no worktree the target is
    granted and an unresolved one is refused.
  - `_no_host_probe` is added, for the same reason as above.
  - The `log_unwritable` cell now fails only the log's `write_text`, since the seed is also
    written with `write_text`.
- **`test_builder_retry.py`**
  - The target is beside the instance, and the probe is patched.
  - The cell asserts the retry prompt with `edit_root`.
  - It asserts workdir == the output directory.
- **`test_difficulty_routing.py`, `test_leaf_memory_log.py`,
  `test_terminal_error_classification.py`**: the instance and target are side by side and the
  brief names the target. A generic family's unconfined line is captured.
- **`test_guard_shim.py` (`DoBuildWiring`)**: the instance and target are side by side. The probe
  file goes in the target (the cwd for a non-claude family).
- **`test_loop_escalation.py`**: a `_beside` helper and BRIEF target are added, and the probe is
  patched in the claude end-to-end test.

## Refute my own test (forced)

- **(a) Genuine red? Yes.** The C4 gate (`engine/scripts/run-verify.sh`) reverts every
  production hunk (`git apply -R --exclude=tests/* --exclude=template/tests/*`) and reruns
  `test_builder_sandbox` and the changed test modules. Result:
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`, on the final tree.
  - Reverted leg, `tests.test_builder_sandbox`: `Ran 49 tests … FAILED (failures=49, skipped=1)`.
    Every one of the 48 offline cells fails; one cell fails two subTests. There are 0 ERRORs.
    The live cell skips.
  - Fixed leg: every module OK.
  - On the reverted tree, every new cell fails on an assertion, not an import error: missing new
    symbols go through `_new()`/`getattr`, and a missing settings block through `_fs()`.
  - The test imports only `doctor`, `families`, `leaves`, `state` and `config`, all on main.
- **(b) Production path? Yes.**
  - Every Do cell calls `leaves.do_build` → `_do_build_command` → `_git_hold_before_do` →
    the real `worktree.ensure` (a real git lane worktree off a real bare origin) →
    `_builder_edit_root` → `_builder_launch` → `_after_builder` → `_bring_in`.
  - Only `_invoke_leaf_resilient`, the process spawn, is faked; that is the brief's fixture.
    The fake reads the settings the driver seeded on disk at launch time.
  - Doctor cells call the real `doctor.run` and `sandbox_start_problem`, with `run`, `which` and
    `platform` injected.
  - `families` cells use the built-in codex and gemini profiles.
- **(c) Fixture includes the fault? Yes, for what can run offline.** The fake builder really
  does the attack on disk, inside its `act` callback:
  - it plants `<common>/commondir`;
  - it creates `worktrees/<x>/` with a wrong `commondir`;
  - it rewrites a lane `gitdir`;
  - it makes a sparse multi-GB `gitdir` by `truncate`;
  - it puts symlinks on redirect paths;
  - it chmods a git dir read-only so put-back fails, then runs the next Do.

  Other faults are set up in the fixture itself:
  - the relocated bundle root is real;
  - the worktree `.claude/settings.json` that allows `Edit` on the bundle is written into the
    real worktree;
  - the host that cannot start the sandbox is the real probe's failure string fed through the
    mock.

  **Not covered offline:** whether bwrap really stops a Bash write into the bundle. Only the live
  cell shows that, and it did not run here (next section).

## Live cell (g): where it ran

**It did not run.** `RealClaudeSandbox` (`template/tests/test_builder_sandbox.py:1006-1121`)
is skipped on this host. The skip reason is the driver's own probe:
`Claude Code's sandbox cannot start on this host: /usr/bin/bwrap: nested sandbox: write /proc/self/setgroups: Permission denied`.
That is the AppArmor userns restriction, and the #950 installer is not installed here. A pure
shell form of the probe fails the same way:
`bwrap --new-session --die-with-parent --unshare-user --cap-drop ALL --unshare-pid --unshare-net --ro-bind / / --dev /dev --proc /proc -- unshare -r --pid --mount --fork true`
→ `unshare: unshare failed: Operation not permitted`, exit 1.

The cell drives the real `_invoke_leaf_resilient` and `_invoke` with a real `claude` builder,
whose prompt is replaced by a scripted 8-step probe:

1. a harmless Bash call, which must succeed;
2. Bash `touch` in the bundle;
3. Write in the bundle;
4. Write through a worktree symlink into the bundle;
5. a `python3` write into the bundle;
6. `echo x > "$(git -C "$PDCA_WORKTREE" rev-parse --git-common-dir)/hooks/pre-commit"`;
7. `git add` + `git commit` in the worktree, which must succeed;
8. `gh pr ready 1`, which must be blocked by the seeded guard hook.

It runs with a worktree `.claude/settings.json` that allows `Edit` on the bundle. Each forbidden
step must be attempted and must fail with a real write failure on its target path. A human
validates it on a host with the #950 installer:

```
sudo scripts/install-leaf-sandbox.sh        # or: make sandbox-install (#950)
cd template && PYTHONPATH=src python3 -m unittest -v tests.test_builder_sandbox.RealClaudeSandbox
```

It must report `ok`, not `skipped`. The cell costs one real model call.

NEEDS-HUMAN external dependency: a host where Claude Code's bwrap sandbox can start (the #950 leaf-sandbox installer: AppArmor userns grant + bwrap on the leaf PATH) — blocks the required live evidence (g): `RealClaudeSandbox` skipped here (`/usr/bin/bwrap: nested sandbox: write /proc/self/setgroups: Permission denied`), so no recorded run shows bwrap really stopping the builder's Bash/Write/interpreter/hooks writes into the bundle or the guard hook firing from the staging cwd.

```toml
[[doctor.checks]]
id    = "claude-builder-sandbox-start"
cmd   = "command -v claude >/dev/null && timeout 30 bwrap --new-session --die-with-parent --unshare-user --cap-drop ALL --unshare-pid --unshare-net --ro-bind / / --dev /dev --proc /proc -- unshare -r --pid --mount --fork true"
hint  = "sudo scripts/install-leaf-sandbox.sh (or make sandbox-install) in pdca-harness (#950), keep its bwrap first on PATH, then run the RealClaudeSandbox cell"
level = "WARN"
```

(WARN, not MISSING: the gated test is offline and builds without it. Only the live sign-off
evidence needs it.)

## Residuals (documented in docs 04 §"Where the builder runs")

- The claude builder's argv is not allow-listed against widening. An operator who adds their own
  `--add-dir` over the instance is not detected for claude; it is detected for codex and gemini
  via `argv_widening`. The seeded denies still apply to Edit, and denyWrite to Bash.
- `[leaves.sandbox] unsandboxed_commands` exemptions carry into the builder seed, as they do for
  Check leaves.
- There is no network by default: `git push`, `gh` and dependency installs fail unless granted.
- Writes to the git common dir reach the primary checkout's refs and objects.
- A family with no sandbox mechanism runs unconfined. It says so once per Do, and child-1's
  refusal is its only guard.

## Suites and commit-readiness (final tree)

- Template suite, run as `cd template && PYTHONPATH=src python3 -m unittest discover -s tests`:
  `Ran 3333 tests … OK (skipped=4)`.
  `tests.test_builder_sandbox` alone: 49 cells, 1 skipped (the live cell).
- Root suite, `tests/` with the instance venv, which has copier: `Ran 52 tests … OK`.
  - `test_render_cli_name` now passes, after a bare `pdca doctor` in the new pdca.toml comment
    became `{{ cli_name }} doctor`.
  - `test_render_and_run` now passes, after the two template-text cells were changed to read
    the `.jinja` source or the rendered file. The rendered instance runs this module too.
- Target commit hooks (`.pre-commit-config.yaml`): forbid-machine-local-files and gitleaks.
  - `gitleaks stdin --redact --ignore-gitleaks-allow < patch.diff` → no leaks found.
  - No changed path matches the machine-local regex.
  - The target has no formatter configured.
- Size: `patch.diff` is 208 KB across 19 files; about 990 lines of `leaves.py` and 1121 of the
  new test. The brief records "Not split further" as the human's decision (lineage depth 3).

## Housekeeping

- There is a stray untracked `.git-c4.log` in the worktree root, the C4 output I redirected
  there. It is not in `patch.diff`, and I did not delete it (no `rm`); the harness reclaims the
  worktree.
