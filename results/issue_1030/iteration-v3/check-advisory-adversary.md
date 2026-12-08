# Adversarial review — issue_1030 (builder-sandbox-claude-seeded-policy), iteration 3

Lens: try to refute the red→green evidence and the reviewer's pass. I found one concrete hole in this diff. Everything else I attacked held; that work is listed after it.

## Findings

- NEEDS-HUMAN [impl] — **A lane created after the claude builder launches is writable to it, but the docs say other lanes are denied.**
  - **Where.** `template/src/pdca_harness/leaves.py:4783-4784` (`_git_denies`) denies other lanes' git dirs only if they are in `<common>/worktrees/` at launch. Meanwhile `leaves.py:5485-5489` and `:5524` grant the whole primary `.git` (`links.common`) as a sandbox `allowWrite` root and as an `--add-dir` working directory.
  - **Failing case.** A wave on one target uses concurrent lane slots (`worktree._wt_dir`, `<name>.pdca-wt-l<slot>`, each with its own lock):
    1. Do A launches its claude builder.
    2. Do B then runs `git worktree add`, which creates `<common>/worktrees/<B>/`.
    3. No deny rule covers `<B>/HEAD`, `index`, `ORIG_HEAD` or `logs/HEAD`, and all of them lie under a granted write root.
  - **Reproduced** with the production helpers on a real repo (`_git_links` then `_git_denies`, then a second `git worktree add`): for each of those four files, "under a granted write root=True, covered by a deny=False".
  - **Effect.** A's Bash or Edit tool can point B's `HEAD` at `main` or rewrite B's index. B's commits then land elsewhere. #1029's scan only guards the redirect files (`commondir`/`gitdir`/`.git`), not these.
  - **The docs overclaim.** `docs/04-do.md:512-513` says the builder is denied "for a lane … the other lanes", with no "there at launch" caveat. The human's iteration-2 ruling #3 required coverage of entries "created after launch" for the output base, and this is the same class.
  - **No test covers it.** No cell checks other-lane denies at all, even for lanes present at launch: `test_what_git_runs_is_denied_by_spelling…` (`tests/test_builder_sandbox_claude.py:685-715`) checks only `hooks`, `config.worktree` and `modules`.
  - **Fix (builder can iterate).** Narrow the common-dir grant to what `git commit` in a lane writes (`objects/`, `refs/`, `logs/`, plus the lane's own `worktrees/<lane>`) rather than all of `<common>`. That way the OS sandbox, not only an Edit pattern, keeps a later lane out. Add a red cell: start lane B inside the fake's `act`, assert B's git dir is neither in `allowWrite` nor writable by any granted root. Failing that, at least correct `docs/04-do.md:512-513` and list this among the residuals.

- NEEDS-HUMAN [human] — **The verdict is provisional on the live cell, which I could not run or see.**
  - **Why it matters.** Several properties rest on Claude Code 2.1.337 behaviour that no gated test exercises:
    - the reads rest on the command-line `--allowedTools Read,Grep,Glob` (`leaves.py:4543`), because the untrusted output dir ignores the seed's `allow`;
    - the guard registered in the seeded `settings.json` actually fires under `-p`;
    - Claude Code accepts the new per-character class patterns from `_all_but` (`leaves.py:4724`), with raw `\x01…￿` range ends, without rejecting or dropping the settings file.
  - **What the offline cells actually check.** They judge the deny rules against a Python re-implementation of the matcher (`tests/test_builder_sandbox_claude.py:195-287`, `_units` / `_js_case` / `_denied_by`), not against Claude Code itself.
  - **What I checked.** The installed binary does define `permissions.blockWritesOutsideWorkingDirectories` as "Refuse file-tool writes … in every permission mode … No allow rule lifts it". Its strings also say "-p runs this folder's hooks and settings". Both fit the patch's claims.
  - **Why I couldn't confirm.** `RealClaudeSandbox` makes real model calls, so I did not run it, and build-notes are withheld from me.
  - **Ask.** Sign-off should accept only a passing live run on this exact head, because the `_all_but` patterns are new in this iteration.

## Attempted to refute; could not

- **C4 red→green is real.**
  - Red leg (`gate-logs/C4-verify.log`): 84 claude-cell failures plus 2 in `test_builder_sandbox.py`, all 86 `AssertionError`, no `ERROR:`.
  - The only claude cells green before the fix are the two `TheLiveCellIsOptIn` skip-behaviour cells, which don't depend on the fix. The `s` is the live cell.
  - Green leg: I re-ran it on the target and got 77 tests OK. There were 2 skips: the live cell, and a `/tmp`-checkout skip specific to my sandbox.
- **The tests drive the production path.** `driver.advance` runs for real, with only `_invoke_leaf_resilient` faked (`tests/test_builder_sandbox_claude.py:409-421`). There is no parallel copy of the launch logic.
- **No hidden host dependence (the "Tests CI does not run" class).** I re-ran the whole offline suite (3482 tests) with `doctor._nested_userns_probe` forced to MISSING, as on a CI host without a working bwrap. No Do-path test failed. The only failures were the probe's own unit tests in `test_leaf_sandbox_install.DoctorNestedUserns`, which my stub replaces, and the known publisher test. Every cell that advances a claude builder mocks the probe.
- **T3's red is pre-existing.** `test_publisher_git_check_asks_with_the_environment_the_leaf_gets` fails the same way on the pre-patch tree (`git archive HEAD`). `test_render_then_slice` fails only because that same test fails inside the rendered instance. This matches the human's "tracked follow-up" ruling.
- **Hook screen bypasses.** I ran these through `_hooks_refused` and every one was refused:
  - `python3 < "$CLAUDE_PROJECT_DIR/evil.py"`
  - `python3 - < …`
  - `bash -e < …`
  - `…/.claude/hooks/../../evil.py`
  - a seeded package dir run as a script
  - `env python3 …` and `exec python3 …`
  - `python3 -I -- …`
  - `PYTHONPATH=. python3 …`
  - a `$(id)` argument
  - `…; ./x`
  
  The canonical guard spelling is carried.
- **The argv screen holds.** Any `--add-dir`, `--settings`, `--setting-sources`, `bypassPermissions` and unlisted options (for example `--ignore-persisted-trust`, `--mcp-config`, `--plugin-dir`) all fall to the allow-list in `_unconfinable_argv` / `_unconfinable_builder_argv`. The prompt goes in on stdin, so the trailing variadic `--allowedTools` cannot swallow it.
- **Config and fail-closed ordering.**
  - `[leaves.builder] sandbox` is read outside `LeafConfig` (`config.py`), so the key cannot break leaf parsing.
  - Every pre-launch refusal (seed, listing, hooks, nesting) runs before `_record_loop_attempt`.
  - A refused Do removes its staging directory, so no partial state is left.

<!-- pdca:leaf-complete -->
