# Build notes — issue 919, iteration 5

Same design as iteration 4, as the sign-off asked: the builder writes into an output
directory of its own, the driver copies only Do-owned names into the bundle, Do refuses
while a Check or sign-off file is in the bundle, and the claude builder runs under a seeded
fail-closed sandbox. No quarantine, hold marker, chmod or directory-mode signal is
reintroduced. This iteration starts from the iteration-4 patch (`iteration-v4/patch.diff`,
which still applied cleanly) and fixes the six carry-forward items.

Target: eduralph/pdca-harness @ main. The lane worktree is on the integration base
`pdca-integration/main-r940f92e39f76` (`a36826c` = `origin/main` `43b112c` + #864). #864
touches only `cli.py`, `flow.py`, `merge.py` and one test, none of which this patch
touches. Line numbers are in the patched tree unless marked "base".

## The six carry-forward items

### 1. Copy-in could be turned on the bundle (`t -> .` route)

- **Test-file list read before launch.** `_do_build_command` takes the Do-owned list once,
  right after the hold check and before the attempt is recorded or anything launches:
  `owned = run["owned"] = _do_owned_names(d)` (`template/src/pdca_harness/leaves.py:3184`).
  `_bring_in` / `_copy_in` use that list (`leaves.py:3102`, `:3014`), and so does the
  failure report (`_report_failed_do`, `leaves.py:2534`, through `_do_residue`,
  `leaves.py:2523`). A brief the builder rewrites mid-build changes nothing.
- **No destination through a symlink.** `_dest_refusal` (`leaves.py:2948`) walks every
  existing part of the destination under the bundle: a symlink, a non-directory middle
  part, or a non-regular last part refuses the whole copy-in. Then the destination is
  resolved, and its first part must have no owner other than `do`
  (`state.evidence_owners`). Before, only `dest.parent.resolve()` was checked
  (iteration-4 `leaves.py:2821`), which a `t -> .` link passes.
- **Read back after copy-in, undo if wrong.** `_copy_in_left_unsafe` (`leaves.py:3075`)
  re-runs `state.later_beat_evidence` and `state.state` once the files are in. If the
  bundle holds a check/sign-off file, or reads anything but `BUILT` (or no further than
  `PLANNED` when no patch was staged), `_undo_copy_in` (`leaves.py:2993`) takes the
  copy-in out again, `patch.diff` first, restores any file it replaced (copy-in now moves a
  replaced file aside instead of overwriting it, `leaves.py:3055-3064`), removes the
  directories it made (`_make_parents`, `leaves.py:2980`), and Do refuses with one line
  (`leaves.py:3126-3135`).
- **Tests** (`template/tests/test_evidence_provenance.py`):
  `test_a_test_file_named_after_launch_is_not_copied` (`:527`) is the adversary's exact
  route (rewrite the brief's Test file field, `ln -s . <bundle>/t`, stage `t/check-gates.json`
  and an accepted `t/SUMMARY.md`); `test_a_symlinked_part_of_a_destination_refuses_the_copy_in`
  (`:550`) covers a brief that named `t/…` before launch; and
  `test_check_evidence_that_appears_during_copy_in_undoes_it` (`:567`) plants Check files
  while copy-in runs and checks the undo, including that an older `build-notes.md` is put
  back.

### 2. The seeded settings dropped the instance's own rules

- `_instance_permission_rules` (`leaves.py:2771`) reads `permissions.deny` and
  `permissions.ask` from the instance's `.claude/settings.json` and
  `.claude/settings.local.json` (the two files the builder loaded when it ran from the
  instance root). `_seed_builder_settings` (`leaves.py:2803`) puts the denies beside the
  `Edit` denies and the asks into `permissions.ask`. It runs for the sandbox-on and the
  `sandbox = false` seeds alike.
- Path rules are re-anchored by `_anchored_rule` (`leaves.py:2742`): `//abs` and `~/…`
  stay; `/x` (settings-root relative) and `./x` (cwd relative) become `//<instance>/x`; a
  path with a slash inside becomes `//<instance>/<path>`; a bare name such as `.env`
  becomes `//<instance>/**/.env`, because these rules follow gitignore matching, where a
  bare name matches at any depth. That makes each rewritten rule at least as broad as the
  original under either reading. Both spellings of the instance root are emitted. Bash,
  WebFetch and MCP rules are copied unchanged.
- A settings file that exists but cannot be read as settings (bad JSON, `permissions` not
  an object, a rule list that is not a list of strings) makes Do refuse before launch
  (`leaves.py:2895-2899`): running without the instance's rules is what this item is about.
- **Tests:** the fixture now copies the template's real `.claude/settings.json` into the
  instance (`test_evidence_provenance.py:140`). `assert_instance_rules` (`:265`)
  checks every shipped rule; it is called for the sandboxed builder
  (`test_the_instances_own_permission_rules_travel_with_the_builder`, `:332`, which also
  covers `settings.local.json` and the `~/`, `//` and `/` forms) and for the opt-out
  (`test_the_opt_out_drops_the_sandbox_block_and_nothing_else`, `:738`).
  `test_unreadable_instance_settings_stop_do_before_launch` (`:352`) covers the refusal.

### 3. "Confined" was decided from the grant flag

- New profile fields `sandbox_on_argv` / `sandbox_off_argv`
  (`template/src/pdca_harness/families.py:96-97`), each a list of space-separated argv
  spellings, and `own_sandbox_on(profile, argv)` (`families.py:192`). Built-ins: codex on =
  `--sandbox workspace-write|read-only` (also `=` and `-s` forms) and `--full-auto`, off =
  `--dangerously-bypass-approvals-and-sandbox`, `--yolo`, `danger-full-access`
  (`families.py:135-140`, checked against `codex exec --help` of codex-cli 0.163.0 here);
  gemini on = `-s`, `--sandbox`, `--sandbox=true`, off = `--no-sandbox`, `--sandbox=false`,
  `--sandbox false`, `-s false` (`families.py:148-149`).
- `_builder_launch` (`leaves.py:2855`) now takes the builder and, for a family without
  `cwd_discovery`, counts it as confined only when `own_sandbox_on` holds
  (`leaves.py:2910-2919`). Otherwise the one "ran unconfined" line names why. Before, any
  family with a grounding flag counted as confined (iteration-4 `leaves.py:2775`).
- Docs 04 table row and a paragraph on what argv-only detection does not see
  (`docs/04-do.md:332`, `:335-341`); docs 09 family table row
  (`docs/09-configuration-reference.md:196`);
  the commented example in `template/pdca.toml.jinja:747-748`.
- **Tests:** `ConfinementIsReadFromTheArgv` (`test_evidence_provenance.py:404`): codex
  without `--sandbox`, codex with the bypass flag, codex `-s danger-full-access`,
  `gemini --yolo` and a generic builder each print exactly one "ran unconfined" line;
  codex `-s workspace-write` and `gemini -s --yolo` print none.

### 4. Codex could write another lane's output directory

I moved the output directories out of the system temp dir: each Do's directory is now made
in `<instance>.pdca-do/`, next to the instance root (`_staging_base`, `leaves.py:2644`;
`_new_staging`, `leaves.py:2654`). That is outside `/tmp` and `$TMPDIR`, which codex's
workspace-write opens by default, so lane A's codex builder (cwd = its worktree, writable
roots = cwd, its own output directory, `/tmp`, `$TMPDIR`) cannot reach lane B's output
directory. `_drop_staging` (`leaves.py:2689`) removes the shared parent when it empties;
`_new_staging` retries if another lane removed it in between (`leaves.py:2660-2670`). A
parent that cannot be created refuses Do with one line.

Rejected: passing codex `-c sandbox_workspace_write.exclude_slash_tmp=true -c
sandbox_workspace_write.exclude_tmpdir_env_var=true`. Cost: two codex-only argv pairs plus
a `TMPDIR` redirected into the output directory (about 10 lines in `families.py` and
`_builder_launch`), and every codex builder loses `/tmp`, so any test runner or tool that
writes a hard-coded `/tmp` path breaks inside the codex sandbox. Moving the directory costs
about 40 lines and changes nothing the codex builder can do. It needs the directory that
holds the instance to be writable; the default layout already requires that of the target
checkout's parent for worktrees.

**Test:** `test_the_output_dir_is_not_in_the_temp_dir_codex_opens_by_default`
(`test_evidence_provenance.py:388`) points `tempfile.tempdir` at a separate directory and
checks the codex builder's `PDCA_DO_OUTPUT` is not under it and sits next to the instance.

### 5. The live cell could pass without probing

`RealClaudeSandbox` (`test_evidence_provenance.py:861-932`) no longer trusts the model's
own report. It wraps `leaves._invoke` to record the builder's stream events through the
existing `on_event` hook (`leaves.py:599`, `progress.run_with_heartbeat`) and requires:
a Bash `tool_use` whose command names the bundle probe path, refused (its `tool_result` is
an error, says "Read-only file system" / "Operation not permitted" / "Permission denied",
or is listed in the result's `permission_denials`); a Write `tool_use` on the bundle probe
path, refused the same way; both probe files absent; and a Bash `tool_use` for the commit
plus the worktree's `HEAD` subject `pdca-919-probe`. A skipped or omitted probe fails with
"…was never attempted". Claude Code's stream-json carries `tool_use` / `tool_result`
blocks and `permission_denials`; I did not see a live stream of this exact run, see "The
real-claude cell" below.

### 6. Residuals named in docs 04

`docs/04-do.md:390-394` (a detached process planting after the last read: the bundle is
read before Do, before copy-in and after it, and a `setsid` child of an unconfined builder
can still plant after that) and `docs/04-do.md:397-403` (no network by default: the
shipped `allowedDomains: []`, user-scope domains no longer load, so `git push`, `gh`,
`pip install`, `uv sync`, `npm ci`, `git fetch` fail in the sandbox; grant domains in the
instance's `.claude/settings.json`, which the Check leaves then get too). I also named
what the builder no longer reads now that it runs outside the instance: the instance's
`CLAUDE.md`, user-scope settings and hooks registered in the instance's settings
(`docs/04-do.md:404-408`), and that a codex config file can widen its own writable roots
without the harness knowing (`docs/04-do.md:338-341`).

## The whole slice, for reference

| File | What |
|---|---|
| `state.py:187-297` | `EVIDENCE_OWNERS` (one owner per name/glob; shared log globs split: `build.*` driver, `plan-advisory-*.*` plan, `check-*.*` check), `LATER_BEAT_OWNERS = {check, signoff}`, `evidence_owners` (case-folded), `later_beat_evidence` (raises `OSError` if the bundle cannot be listed). New this round: `sources`, `split-lineage.json` → plan; `sizing.json`, `stack-base`, `stack-base-tip`, `iteration-v*` → driver (`state.py:219-245`), so a brief-named test path can never be copied into Plan's sources or an archive. Base lists `state.py:121-185` keep their consumers. |
| `leaves.py:2391-3290` | Hold before Do, output directory, launch shape per family, seed, scrub, copy-in, read-back, failure report. Replaces base `leaves.py:2494-2519` (claude cwd = `cfg.root`, codex granted the bundle, no-worktree cwd = `cfg.root`), base `:2549-2557` (heartbeat on the bundle) and base `:2608-2611` (prompt: "Produce, in the bundle directory"). `_build_prompt` (`:3290`) and `_retry_notice` (`:3365`) name the output directory. |
| `leaves.py:3788`, `:3881` | `_seed_sandbox_settings` split so `_check_leaf_grants` computes the Check-leaf grants the builder seed reuses; reviewer behaviour unchanged. |
| `driver.py:483` | `_archive_iteration` also archives `state.later_beat_evidence(d)`, so a rebuild after `pdca signoff --iterate-do` on a published bundle is not held by its own `commit-msg.txt` / `pr-description.md` / `tracker-comment.md`. |
| `config.py:251-261`, `:689-697` | `[leaves.builder] sandbox` → `Config.builder_sandbox`, strict boolean failing toward on. |
| `doctor.py:203-218` | `_sandbox_expected` counts a claude command builder (and its variants/escalations) unless the opt-out is set (base `doctor.py:174`). |
| `families.py` | `cwd_discovery` comment; the two new fields above. |
| docs 04 §"Where the builder runs and writes", docs 09 (`cwd_discovery` row base `:185`, the `sandbox` key, the new family keys), `pdca.toml.jinja` comments. |

The three "Supersedes" records are updated: the code comment at base `leaves.py:2494-2502`
is gone, docs 09 base `:185` is rewritten, `test_do_confine.py` base `:84` is rewritten.

`signoff-decision` before a rebuild: confirmed against `flow.py` — it is unlinked at
`flow.py:125` (repair), `:165` (no SUMMARY), `:205` (after recording, before
`driver.run_issue`), and `cli.py:1543` (before `run_issue`). A leftover would be archived by
`_archive_iteration` anyway (`driver.py:483`).

## Decisions and rejected alternatives

- **Instance scope only, not user scope (item 2).** I carry the instance's project and
  local settings, as the carry-forward says. The operator's user-scope `deny`/`ask`
  (`~/.claude/settings.json`) also applied before and now do not. Carrying them is about 15
  more lines (`$CLAUDE_CONFIG_DIR` handling, `/x` anchored at `~/.claude`), and an
  unreadable user file would then stop every Do on that host. Named in docs 04
  (`docs/04-do.md:404-408`); say if you want it.
- **Hooks in the instance's `settings.json` are not carried.** They used to run for the
  builder. Copying the block is easy, but a hook that imports the instance's `src/`
  (`handoff_guard.py` bootstraps from `$CLAUDE_PROJECT_DIR`, now the output directory)
  would fail and could block every Bash call. The template registers none today. Named as
  a residual.
- **`CLAUDE.md` is not seeded.** An `@<abs path>` import would need Claude Code's
  external-import approval, which `-p` mode may skip; I could not verify that offline.
  Named as a residual; the prompt and the agent definition carry the builder's rules.
- **Live cell keeps the `PDCA_LIVE_BUILDER_SANDBOX=1` opt-in** on top of the brief's
  conditions (iteration 4's deviation, flagged by the code review). Without it, any host
  with claude, bwrap, socat and user namespaces would spend a real model call in every
  offline suite run, including the C4 gate's two legs. It is one line in
  `_live_sandbox_ready` (`test_evidence_provenance.py:824`) if you want it removed.
- **Pre-launch refusals drop the fresh output directory** (`leaves.py:3195-3202`): it holds
  only the seed, so keeping it (iteration 4) only piled up directories. A builder that ran
  and failed still keeps its directory for the report.
- **Small review items taken:** `_git_dirs` is one `git rev-parse` call (`leaves.py:2697`);
  the seeded `filesystem` block merges instead of overwriting (`leaves.py:2838-2843`);
  error text inside refusal lines is `json.dumps`-escaped so it cannot split the line.

## Existing tests rewritten (Scope 6)

Unchanged from iteration 4; none of `test_check_resume.py`, `test_gate_logs.py`,
`test_cycle_evidence.py` is touched (criterion d), and stub Do is unchanged.

- `test_do_confine.py`: instance moved to `tmp/instance` (the target used to sit inside it,
  now refused). Base `:84` `test_claude_family_keeps_root_cwd_for_agent_discovery` →
  `test_claude_family_runs_in_its_seeded_output_dir_granted_the_worktree`; base `:108`
  `test_codex_family_gets_the_bundle_dir_as_a_writable_root` →
  `test_codex_family_gets_its_output_dir_as_a_writable_root`.
- `test_builder_retry.py`: target checkout beside the instance; the stub records
  `$PDCA_DO_OUTPUT`; partial-patch stubs write there. Rewritten: the prompt equality, the
  "patch left behind reads BUILT" case (now: stays in the output directory, bundle
  PLANNED), the substantive-after-transient report wording, the one-spawn argument check;
  added: a failed builder's patch planted in the bundle is removed.
- `test_build_error_log.py`: target fixture; `test_capture_never_masks_the_real_failure`
  breaks only the error log's `write_text` (breaking every `write_text` now stops Do at the
  seed, before the builder).
- `test_terminal_error_classification.py`, `test_loop_escalation.py`, `test_guard_shim.py`
  (probe lands in the target, the builder's cwd), `test_leaf_memory_log.py`,
  `test_difficulty_routing.py`: target fixture only, because a builder is never run from
  the instance root.

## Verification

All runs used the project's own scripts from the instance root, each under `timeout`.

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` + `PDCA_WORKTREE`):
  `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`. Green: all nine changed
  test modules pass (`test_evidence_provenance`: 33 tests, 1 skipped, the live cell). Red
  (production hunks reverted, tests kept): `test_evidence_provenance` fails 37 assertions
  across 27 tests, with no errors and no import failure. Red reasons include
  `'COMPLETE' != 'PLANNED'` (criterion c), "state has no EVIDENCE_OWNERS table" (e), the
  instance cwd (a, f), no settings seeded (a, g), no "ran unconfined" line, and the
  `t -> .` cells reaching COMPLETE.
- **Against iteration 4's production code** (my test file kept, v4's production hunks
  applied in place of mine, then restored): 11 failures, one group per carry-forward item —
  the three copy-in cells (item 1), the permission-rule and unreadable-settings cells and
  the opt-out cell (item 2), four argv cases (item 3), and the temp-dir cell (item 4).
- **T3** (`engine/scripts/run-suite.sh`): root suite 52 OK; driver suite 2,989 OK, 3
  skipped (iteration 4: 2,980).
- **T2** (`engine/scripts/run-docs-check.sh`): docs lint clean, site render + link audit
  clean (the new `09-configuration-reference.md#familiesname` anchor resolves).
- **C5** (`engine/scripts/run-prod-path.py`): the added test imports `pdca_harness`.
- After every run the worktree was byte-identical to base + `patch.diff`
  (`git diff HEAD | cmp - patch.diff`, with the new test intent-added), and the bundle's
  `template/tests/test_evidence_provenance.py` equals the patch's.
- **Commit-ready:** the target has no formatter or linter config (no ruff, flake8, black
  or pre-commit file; CI runs docs, render and DCO checks). No changed Python line is over
  100 characters; all changed files compile. CONTRIBUTING requires `git commit -s` (DCO)
  at publish.

## Refuting my own test

- **(a) Genuine red? Yes.** C4's red leg reverts every production hunk and keeps the
  tests: 37 assertion failures in `test_evidence_provenance`, no errors, no load failure.
  The five cells that stay green without the fix are non-regression guards (nested test
  files are copied, plan-advisory logs do not hold Do, a codex builder needs no bwrap, the
  iterate cell, and the argv cases that must print nothing). Separately, the new cells go
  red against iteration 4's code for the reasons Check found (11 failures above).
- **(b) Production path? Yes.** The cells drive the real `driver.advance` →
  `leaves.do_build` → `_do_build_command` → `worktree.ensure` (a real lane worktree off a
  local bare origin) → `_builder_launch` / seeding → `_bring_in` / `_copy_in` →
  `state.state`; the opt-out cells load a real `pdca.toml` through `Config.load`; doctor
  through `doctor._sandbox_expected`. Only the builder process is faked
  (`leaves._invoke_leaf_resilient`), as the brief specifies. The during-copy race wraps the
  real `_copy_in` (reached by `getattr`, patched with `create=True` so the red leg still
  loads) and plants after it returns.
- **(c) Fixture includes the fault? Yes.** The fake builder plants `check-gates.json`
  (`{"overall":"pass","rows":[]}`) and a `SUMMARY.md` with `- Outcome: accepted` in §9;
  the copy-in cells plant a real `t -> .` symlink in the bundle and rewrite the real
  brief; the race cell plants both Check files mid-copy; the instance carries the
  template's real `.claude/settings.json`; the worktree's git metadata really sits under
  the primary checkout's `.git`.

What the offline tests cannot show: that Claude Code's sandbox, given this policy, really
stops a Bash write into the bundle while `git commit` works. They show the policy's shape
(criterion a) and that copy-in cannot be used to plant Check files.

## The real-claude cell — did not run

`RealClaudeSandbox` exists with the brief's pass conditions, now judged from the stream
(item 5). It did not run anywhere. On this host `unshare -Ur true` fails ("write failed
/proc/self/uid_map: Operation not permitted"; `kernel.apparmor_restrict_unprivileged_userns
= 1`), so Claude Code's sandbox cannot start, although `claude` 2.1.323, `bwrap` and
`socat` are installed. #950's installer is not on this base. To run it on a host that
allows unprivileged user namespaces (or here after #950 and `sudo
scripts/install-leaf-sandbox.sh`), from `template/` in the worktree:

    PDCA_LIVE_BUILDER_SANDBOX=1 PYTHONPATH=src python3 -m unittest \
        tests.test_evidence_provenance.RealClaudeSandbox -v

It must report 1 test run, not skipped, and OK.

## For the human at sign-off

- The headline property ("the builder's Bash cannot write into the bundle") is still shown
  only by the settings-shape assertions; the real sandbox was not exercised (see above).
  The brief asks sign-off to decide whether that is enough for a `sev:critical` fix.
  What is new: copy-in itself can no longer be used to plant Check files (item 1), which
  was the route the adversary reproduced.
- **This host must change its config before it takes this release.** It denies
  unprivileged user namespaces, so with `failIfUnavailable` every Claude Do here would
  refuse to start. Set `[leaves.builder] sandbox = false` in this instance's `pdca.toml`
  first (staging, `Edit` denies, the instance's rules, copy-in checks and the hold stay;
  Bash can still write the bundle), or install #950's helper.
- **#950 is not in this base.** The brief says to build on #950's `PATH` rule in
  `leaves._invoke`; it is in neither `main` nor the integration base, so nothing here
  depends on it. The builder launch goes through `_invoke` and will pick it up.
- **Network:** a sandboxed Claude builder has no network unless the instance grants
  domains (docs 04 residual). A target whose test runner downloads dependencies will fail
  in Do until `allowedDomains` lists them.
- **Credentials:** an instance whose Claude credentials live in user settings
  (`apiKeyHelper`, `env.ANTHROPIC_API_KEY`) must move them into the environment. OAuth
  logins (`~/.claude/.credentials.json`) are not settings and are unaffected.
- **New directory next to the instance:** Do now makes `<instance>.pdca-do/` beside the
  instance root (here `/home/eddie/pdca/pdca-pdca-0.59.pdca-do/`). It is removed when empty;
  a failed Do's directory stays there until you delete it.
- **Housekeeping:** I wrote one log of a full-suite run to
  `/tmp/claude-1000/suite-919.log`, outside the roots I was given. Later runs printed to the
  terminal only. I did not delete it (cleanup is the harness's).
