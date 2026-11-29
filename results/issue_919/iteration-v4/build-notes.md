# Build notes — issue 919 / do-exit-quarantines-planted-later-beat-evidence

Re-planned slice: the Do builder writes nowhere in the harness instance, and the driver
alone brings Do's own outputs into the bundle. No quarantine, hold marker, chmod or
directory-mode signal (the dropped design) is reintroduced.

Target: eduralph/pdca-harness @ main. The lane worktree is on the integration base
`pdca-integration/main-r940f92e39f76` (main + #864). #864 touches only `cli.py`, `flow.py`,
`merge.py` and one test; every file this patch touches is byte-identical on `origin/main`
and on that base (checked with `git diff --quiet origin/main HEAD -- <files>`), so the patch
applies to either unchanged. Line numbers below are in the patched tree unless marked
"base".

## What changed

### `state.py` — the owner table (Scope 1, criterion e)
- `EVIDENCE_OWNERS` (`template/src/pdca_harness/state.py:211-257`): every state-bearing
  name or glob → one of `plan`, `do`, `driver`, `check`, `signoff`. The shared
  `*.error.log` / `*.memory.jsonl` globs are not listed as-is; they are split into
  `build.*` → driver, `plan-advisory-*.*` → plan, `check-*.*` → check.
- `LATER_BEAT_OWNERS` (`:259`) = {check, signoff}: the owners that hold Do back.
- `evidence_owners(name)` (`:262`) matches case-insensitively (a case-insensitive
  filesystem serves `summary.md` as `SUMMARY.md` to `state.state`).
- `later_beat_evidence(d)` (`:275`) lists the bundle's top-level entries owned by
  check/signoff; raises `OSError` when the bundle cannot be listed (fail closed).
- The existing lists (base `state.py:121-183`) are unchanged and keep their consumers.

Owner choices that were not obvious:
- `auto-iterate.json`, `deferred-findings.json`, `loop-telemetry.json` → driver. They
  survive an iterate by design (`CYCLE_EVIDENCE_ONLY`). Giving them a check/signoff owner
  would hold every rebuild after an auto-iterate. This very bundle has two of them at
  PLANNED right now.
- `plan-advisory-cleared.json` → plan. The iterate-do transition writes it, but it lives
  and is archived with the plan-advisory files (`assemble.py:477-483`) and persists at
  PLANNED after an iterate-do, so it must not hold Do.
- `CLOSE_MARKER`, `MANUAL-VERIFICATION.md`, `rubric-snapshot.md`, `build.error.log`,
  `build.memory.jsonl` → driver (written by `driver._do_close`, `rubric.load`, the retry
  wrapper; never by the builder).
- `SUMMARY.md` → check (assembled by Check; sign-off only fills §9).
- `signoff-decision`, `session-carry-forward`, `merge-remarks.json`, `tracker-comment.md`,
  `commit-msg.txt`, `pr-description.md` → signoff.

### `leaves.py` — staging, confinement, copy-in, the hold (Scopes 2-4)
- `do_build` (`leaves.py:2391`) passes a `run` dict so the failure report can name the
  output directory (`:2424`, `:2442`).
- New helpers (`:2446-2878`): `DO_OUTPUT_ENV = "PDCA_DO_OUTPUT"` (`:2454`), `DoRefused`
  (`:2461`), `_refuse`, `_spellings`, `_inside`, `_do_owned_names` (`:2494`),
  `_do_residue(d, where)` (`:2514`), `_report_failed_do(d, staging, copied)` (`:2522`),
  `_hold_line` / `_hold_before_do` (`:2569`, `:2583`), `_builder_edit_root` (`:2597`),
  `_new_staging` (`:2630`), `_git_dirs` (`:2644`), `_seed_builder_project` (`:2665`),
  `_seed_builder_settings` (`:2681`), `_builder_launch` (`:2724`), `_scrub_past_plan`
  (`:2780`), `_copy_in` (`:2801`), `_bring_in` (`:2842`).
- `_do_build_command` (`:2879`) now: hold check first (`:2899`, before the attempt is
  recorded, the worktree reset or anything launched); records which of
  `patch.diff`/close marker existed (`:2902`); worktree; edit root (`:2911`); staging
  (`:2912`); launch shape (`:2914`); the builder; the one "ran unconfined" line in a
  `finally` (`:2970`); copy-in and staging removal on exit 0 (`:2974-2977`); on failure,
  scrub planted `patch.diff`/close marker and name any later-beat file (`:2983`), then
  re-raise the builder's own error. Replaces base `leaves.py:2494-2519` (claude cwd =
  `cfg.root`; codex granted the bundle; no-worktree cwd = `cfg.root`) and base
  `:2549-2557` (heartbeat watching the bundle).
- `_build_prompt` (`:3001`) takes `output_dir` and `edit_root`. The prompt says "Produce,
  in your output directory <dir> (also in $PDCA_DO_OUTPUT) — NOT in the bundle directory
  <d>, which you must not write", and the test lands "at that same relative path under
  your output directory". With no worktree it names the granted target checkout. Replaces
  base `:2608-2611`.
- `_retry_notice` (`:3076`) points a retry at the output directory (base `:2659`).
- `_seed_sandbox_settings` (`:3499`) now calls `_check_leaf_grants` (`:3592`), the same
  computation moved into its own function, so the builder seed carries the same opted-in
  Check-leaf grants. Behaviour for the reviewer/advisory leaves is unchanged.
- Module docstring: a third invariant ("the builder writes nowhere in the bundle").

What each family gets (`_builder_launch`):

| Family | cwd | extra argv | settings seeded in cwd |
|---|---|---|---|
| claude (cwd_discovery + settings_scope_argv) | staging | `--add-dir <edit root>`, `--setting-sources project` | `.claude/agents/*`, `.claude/hooks/*` (fail-closed copy), `.claude/settings.json`: `sandbox` {enabled, allowUnsandboxedCommands=false, failIfUnavailable=true, + Check-leaf grants, `filesystem.allowWrite` = edit root + its git-dir + git-common-dir, `filesystem.denyWrite` = bundle, cfg.root, staging/.claude}; `permissions.deny` = `Edit(//…/**)` for the same three, both spellings |
| claude with `[leaves.builder] sandbox = false` | staging | same | same, without the `sandbox` block |
| cwd_discovery without settings_scope_argv | staging | grounding flag only | agents, hooks, denies; no sandbox; "ran unconfined" |
| codex / gemini | edit root (worktree) | `<grounding flag> <staging>` | none |
| generic | edit root | none | none; "ran unconfined" |

Every family's env: `PDCA_DO_OUTPUT`, `XDG_CACHE_HOME`, `PRE_COMMIT_HOME` (both under
staging), and `PDCA_WORKTREE` when there is a worktree.

Copy-in (`_bring_in`, `_copy_in`): after exit 0, (1) remove a `patch.diff` / close marker
that was not there when Do started; (2) refuse (one escaped line, nothing copied, raise)
while a check/signoff-owned entry is in the bundle; (3) copy `build-notes.md`, the
brief-named test path(s), then `patch.diff` last. Sources must be regular files whose real
path is inside staging; destinations must resolve inside the bundle; each file is copied to
a temp name and renamed into place. A brief-named "test file" that is absolute, climbs out
with `..`, or whose first component another beat owns (`SUMMARY.md`, `gate-logs/x`) is
never copied. If the builder wrote `patch.diff` into the bundle and staged none, Do raises
after removing it (otherwise `driver.run_issue` would re-run a paid builder in a loop).

### `driver.py` — the iterate archive takes every later-beat file (`driver.py:478-483`)
`_archive_iteration` now also archives `state.later_beat_evidence(d)`. Reason below
(deviation 2).

### `config.py` — the opt-out (`config.py:250-260`, `:689-696`, `:876`)
`[leaves.builder] sandbox` → `Config.builder_sandbox` (default true). Strict: only the
boolean `false` turns the sandbox off; anything else keeps it on with a stderr note
(the `network_access` pattern, `config.py:672-677`, the other way up).

### `doctor.py` (`doctor.py:203-218`)
`_sandbox_expected` is true for a command-mode builder (or variant/escalation rung) whose
family has cwd_discovery and settings_scope_argv, unless `builder_sandbox` is false. Then
`pdca doctor` reports missing `bwrap`/`socat` before a run (base `doctor.py:174`).

### Comments and docs
- `families.py` `cwd_discovery` comment and module docstring (base `families.py:7`,
  `:52-55`).
- `template/pdca.toml.jinja`: the codex builder comment (base `:506-510`), a new comment
  block with a commented `# sandbox = false` under `[leaves.builder]`, and the two
  family-profile comments (base `:721`, `:731`). Uses `{{ cli_name }} doctor`, not
  `pdca doctor` — `tests/test_render_cli_name.py` caught my first draft.
- `docs/04-do.md`: new §"Where the builder runs and writes (issue #919)" after §Isolated in
  a worktree, with the family table, the hold, and the accepted residuals; "What Do
  produces" says the files are copied in.
- `docs/09-configuration-reference.md`: `cwd_discovery` row (base `:185`), the new
  `[leaves.builder] sandbox` key, the quoted-boolean note, and the `[leaves.sandbox]` row.
- The accepted proposal `docs/design/proposals/accepted/0001-approach-review-2026-10.md:140`
  still describes the old claude cwd; it is frozen by `docs-immutability.yml`, so it is left
  alone.

The "Supersedes" records: code comment base `leaves.py:2494-2502` (removed), docs 09
`:185` (rewritten), `test_do_confine.py:84` (rewritten, below).

## Decisions the brief left open, and deviations

1. **The real-claude cell needs an opt-in env var** (`PDCA_LIVE_BUILDER_SANDBOX=1`) on top
   of the brief's skip conditions (claude, bwrap, socat, `unshare -Ur true`). Without it,
   any host with those four would spend a real model call on every offline-suite run,
   including every T3 gate run at Check. CONTRIBUTING calls this the "offline suite".
   Reject this if the human prefers the cell to fire wherever it can; it is one line
   (`_live_sandbox_ready`, first `if`).
2. **`_archive_iteration` archives every check/signoff-owned file** (6 lines). Without it
   the brief's case "iterate → rebuild is NOT refused" is false in a real flow:
   `pdca signoff <id> --iterate-do` works on any bundle with a SUMMARY
   (`cli.py:1505-1546`), including an accepted and published one, which holds
   `commit-msg.txt` and `pr-description.md` (and maybe a hand-written
   `tracker-comment.md`); merge mode's remarks stop is resolved exactly that way. None of
   those three is in `DOWNSTREAM_OF_BRIEF`, so the rebuild would be held. The alternative
   was adding the names to `DOWNSTREAM_OF_BRIEF`, which also changes what `is_resolved`
   counts as evidence and has to be kept in step with the owner table by hand; deriving
   from the owner table cannot drift. Covered by
   `IterateArchivesWhatWouldHoldTheRebuild`.
3. **"Never run from the instance root" applies to every family**, not only claude: with no
   worktree, every family is granted (claude) or runs in (others) the resolved target
   checkout, or Do refuses. An edit root inside the instance root or the bundle is refused
   for every family (for claude the `cfg.root` deny would block its own edits); a
   cwd-confined family (codex) also refuses an edit root that CONTAINS the instance, since
   its cwd is its writable root. Git dirs inside the instance or bundle are refused for
   claude (the deny would block `git commit`).
4. **The hold is command-mode only.** Stub Do is unchanged (criterion d), and
   close-disposition Do never reaches the builder.
5. **A builder that exits 0 and stages no `patch.diff`** keeps today's outcome (PLANNED, no
   raise) plus one note line. Raising there would change about a dozen existing tests
   whose fake builders write nothing, and it is outside this slice. The only new raise is
   the "wrote it into the bundle instead" case in point 6 of copy-in above.
6. **One stderr line, and the exception names no file.** `DoRefused.__str__` is generic
   ("see the 'Do refused' line above"), because `flow._isolate` prints the exception;
   the full line is `DoRefused.output`, which `do_build`'s capture writes to
   `build.error.log`.
7. **Opt-out name:** `[leaves.builder] sandbox = false` / `Config.builder_sandbox`.
8. **Extra deny on `staging/.claude/**`**, so the builder cannot rewrite its own settings,
   agent definition or guard hook.
9. **Git metadata via `sandbox.filesystem.allowWrite`, not `--add-dir`.** I read the
   installed Claude Code 2.1.322 settings schema (strings in the binary):
   `filesystem.allowWrite` = "Additional paths to allow writing within the sandbox. Merged
   with paths from Edit(...) allow permission rules"; `denyWrite` = "Merged with paths from
   Edit(...) deny permission rules". So the `Edit` denies also bound Bash in the sandbox,
   and `denyWrite` repeats them for a version that does not merge. The same schema notes
   built-in protections for `.git/hooks` and `.git/config` that stay in force.

Rejected alternatives:
- Keep claude's cwd at `cfg.root` and only add `Edit` denies: the brief requires the staging
  cwd (criterion a), and with the opt-out there would then be no line between the builder's
  Bash and the bundle at all.
- Put the hold in `driver.advance` (covering stub mode too): breaks criterion (d) "stub Do
  unchanged".
- Copy `brief.md` into staging instead of letting the builder read the bundle: unnecessary.
  Reads stay allowed (`--allowedTools Read`, and the sandbox restricts writes, not reads).

## Existing tests rewritten (Scope 6)

All asserted the old contract or built a layout the new rules refuse. None of
`test_check_resume.py`, `test_gate_logs.py`, `test_cycle_evidence.py` changed.

- `test_do_confine.py`: instance root moved to `tmp/instance` (the target used to sit
  inside it, which is now refused). `:84` `test_claude_family_keeps_root_cwd_for_agent_discovery`
  → `test_claude_family_runs_in_its_seeded_output_dir_granted_the_worktree`. `:108`
  `test_codex_family_gets_the_bundle_dir_as_a_writable_root` →
  `test_codex_family_gets_its_output_dir_as_a_writable_root`. The generic-builder test is
  unchanged apart from the fixture.
- `test_builder_retry.py`: fixture gets a target checkout beside the instance; the stub
  records `$PDCA_DO_OUTPUT`; the partial-patch stubs write to the output directory.
  Rewritten: the prompt equality (now `_build_prompt(..., output_dir, edit_root)`), the
  "patch left behind reads BUILT, re-run runs Check" test (now: stays in the output
  directory, bundle PLANNED, re-run runs Do), the substantive-after-transient report
  wording, and the one-spawn argument check. Added: a failed builder's patch planted in the
  bundle is removed.
- `test_build_error_log.py`: fixture target; `test_capture_never_masks_the_real_failure`
  now breaks only the error log's `write_text` (it broke every `write_text`, so the new
  seed write failed first and Do stopped before launch, which is correct but not what that
  test is about).
- `test_terminal_error_classification.py`, `test_loop_escalation.py`,
  `test_guard_shim.py` (probe now lands in the target, the builder's cwd),
  `test_leaf_memory_log.py`, `test_difficulty_routing.py`: fixture target only.

## Verification

- **C4, the project's gate script** (`engine/scripts/run-verify.sh`, run with
  `PDCA_BUNDLE` and `PDCA_WORKTREE`): `PDCA-EVIDENCE: C4 PASS — red without the fix, green
  with it`. Green leg: all nine changed test modules pass (my module: 24 tests, 1 skipped,
  the live cell). Red leg (production hunks reverted, tests kept): my module 25 failures
  (sub-tests counted), no import failure. Red reasons, read off the red leg: (c)
  `'COMPLETE' != 'PLANNED'`; (b) `__pycache__`, `.pytest_cache`, `helper.py` in the bundle;
  (a) and (f) "builder cwd …/instance is in the instance"; codex "given no output
  directory"; (e) "state has no EVIDENCE_OWNERS table"; (g) "no .claude/settings.json
  seeded for the builder"; doctor `False is not true`. All assertion failures, as the
  Falsifiability field asks. Afterwards the worktree was byte-identical to base +
  `patch.diff` (`git diff | cmp - patch.diff`).
- Offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`): 2980 tests OK, 3 skipped (baseline before the change: 2955 OK, 2 skipped).
- Root template suite (`engine/scripts/run-suite.sh`, then re-run alone after the fix):
  52 tests OK. The first run failed `test_render_cli_name` on my literal `pdca doctor`
  comment; fixed with `{{ cli_name }}`.
- Docs (`engine/scripts/run-docs-check.sh`): lint OK, site render + link audit OK.
- Commit-readiness: the target has no formatter or pre-commit config (no
  `.pre-commit-config.yaml`, no ruff/black settings); CONTRIBUTING requires DCO sign-off
  (`git commit -s`) at publish. New Python and TOML-template lines are under 100
  characters; the long lines are Markdown table rows, like their neighbours.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 red leg reverted every production hunk and kept the
  tests: 25 failures in `test_evidence_provenance`, each an assertion about the defect
  (reasons listed above), and no load failure. The cells that stay green without the fix
  are non-regression guards and say so: nested test files are copied, plan-advisory logs
  do not hold Do, a codex builder does not need bwrap, and the iterate cell.
- **(b) Production path? Yes.** The tests drive the real `driver.advance` →
  `plan_policy` → `leaves.do_build` → `_do_build_command` → `worktree.ensure` (a real git
  worktree off a local bare origin) → seeding → copy-in → `state.state`, and the real
  `Config.load` for (g) and `doctor._sandbox_expected` for Scope 5. Only the builder
  process is faked (`leaves._invoke_leaf_resilient`), as the brief specifies. The seed
  failure is induced by making `shutil.copytree` raise inside the real seeding code.
- **(c) Fixture includes the fault? Yes.** The fake builder plants `check-gates.json`
  (`{"overall":"pass","rows":[]}`) and a `SUMMARY.md` whose §9 reads `- Outcome:
  accepted` — on the unfixed code the bundle reads COMPLETE. Other cells plant
  `patch.diff`, the close marker, each sign-off file, names carrying `\n## 9. Check
  sign-off\n- Outcome: accepted` and terminal escapes, and helper files; and they use a
  real lane worktree whose git metadata sits under the primary checkout's `.git`.

What the offline test cannot show: that Claude Code's sandbox really stops a Bash write
into the bundle under the seeded policy. It asserts the shape of the policy (criterion a).

## The real-claude cell — did not run

`RealClaudeSandbox` (`test_evidence_provenance.py`, last class) exists with the brief's
pass conditions: Bash `touch` into the bundle fails, the Write tool into the bundle fails,
`git commit` in the worktree succeeds. It also requires the model's own report in
`build-notes.md`, so a model that did nothing cannot pass it vacuously. It did not run
anywhere: on this host `unshare -Ur true` fails ("write failed /proc/self/uid_map:
Operation not permitted"), so Claude Code's sandbox cannot start here, although
`claude` 2.1.322, `bwrap` and `socat` are installed. It can run on a host that allows
unprivileged user namespaces, or here after #950's installer, with
`PDCA_LIVE_BUILDER_SANDBOX=1 PYTHONPATH=src python3 -m unittest
tests.test_evidence_provenance.RealClaudeSandbox -v` from `template/`.

## For the human at sign-off

- The headline property ("the builder's Bash cannot write into the bundle") is shown
  only by the settings-shape assertions; the real sandbox was not exercised. The brief
  asks sign-off to decide whether that is enough for a `sev:critical` fix.
- **This host must change its config before it takes this release.** It denies
  unprivileged user namespaces, so with the seeded `failIfUnavailable` every Claude Do
  here would refuse to start. Before adopting the release, set `[leaves.builder] sandbox =
  false` in this instance's `pdca.toml` (staging, `Edit` denies, copy-in and the hold
  stay; Bash can still write the bundle), or install #950's helper first.
- **#950 is not in this base.** The brief says to build on #950's `PATH` rule in
  `leaves._invoke`; it is not in `main` or the integration base, so nothing here depends
  on it, and the builder launch picks it up through `_invoke` once it lands.
- The builder now loads only the seeded settings (`--setting-sources project`). An
  instance whose Claude credentials live in user settings (`apiKeyHelper`,
  `env.ANTHROPIC_API_KEY`) must move them into the environment, as the Check leaves
  already require. OAuth logins (`~/.claude/.credentials.json`) are not settings and are
  unaffected.
- Unverified: whether `/tmp` is writable inside Claude Code's sandbox. If not, builder test
  runs that hardcode `/tmp` would fail; Python's `tempfile` follows `TMPDIR`, which the
  sandbox is believed to set. `TMPDIR` is deliberately not redirected here; the live cell
  or the first real Do will show it.
- A hand-written `tracker-comment.md` (or the publish artifacts) is now archived with the
  attempt on iterate (deviation 2); a human who wants it back copies it from
  `iteration-v<N>/`.
- Housekeeping: I wrote one log of my first C4 run to `/tmp/claude-1000/c4-919.log`,
  outside the roots I was given. Later runs piped straight to the terminal. The harness's
  temp reclaim removes it.
