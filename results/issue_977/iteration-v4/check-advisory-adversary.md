# Adversarial review — issue 977 / confine-do-builder-to-staging-sandbox (iteration 4)

All `path:line` pins are on the target tree at `$PDCA_TARGET`: base `9d424b4` (= `0eb5675`) with the patch applied.

## Tried to refute, and could not

- **The red→green proof.** I re-ran it in a copy of the target, kept out of the target itself. `template/tests/test_builder_sandbox.py` has 79 tests. On the base it gives `FAILED (failures=101, skipped=1)`, all `AssertionError`s; C4's red leg in `gate-logs/C4-verify.log` shows the same 103 AssertionErrors and no import-error reds. With the patch it gives `OK (skipped=1)`; the one skip is the live cell. The cells drive `leaves.do_build` / `driver.advance` with only `_invoke_leaf_resilient` faked, so they exercise the production path, not a copy. C5 agrees.
- **The T3 red is not this diff's.** T3 fails on `test_leaf_workspace_admission.PublisherLeafEnvironment.test_publisher_git_check_asks_with_the_environment_the_leaf_gets` (`['PATH'] != []`). It fails the same way on the unpatched base clone (`9d424b4`). Root-suite `test_render_then_slice` fails only because it runs that same suite inside a rendered instance. The red is pre-existing and comes from the host environment, so it is no refutation.
- **The five carry-forward holes from iteration 3**, each checked against the code and its cell:
  1. `../` bundle root: `_plain` / `_inside` normalise both paths (`leaves.py` `_inside`). Covered by `ABundleRootSpelledThroughTheInstance`, `test_builder_sandbox.py:478`.
  2. A target that contains the instance is refused for every family (`_builder_edit_root`). Covered by `test_builder_sandbox.py:722`.
  3. Attached `-s` values are now parsed. I probed 16 codex spellings (`-sdanger-full-access`, `-s=…`, `--config=sandbox_mode=…`, `-csandbox_mode=…`, `SANDBOX_MODE=…`, a valueless trailing `-s`, `writable_roots` overrides). Each one that should read "not confined" did.
  4. A `worktrees/` that cannot be listed after launch refuses copy-in (`_worktree_entries(strict=True)` inside `_git_redirects`, `leaves.py:3754`).
  5. Another lane's existing git dir is skipped by `dev`/`ino` identity (`leaves.py:3816`); see the last finding below for the limit.
- **h5.** Every git call in `template/src/pdca_harness/worktree.py` goes through `_git`, which carries `-c core.hooksPath=/dev/null -c core.fsmonitor=false`.
- **The claude argv screen.** It reuses #936's allow-list (`leaves.py:5684-5689`), which is tight. The argv hold runs for every command-mode backend before any write (`leaves.py:2544`).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/families.py:174`: codex's `sandbox_off_argv` is a list of known "off" spellings, pinned to `codex exec --help` **0.169.0** (`families.py:167`). This host has codex-cli **0.172.0**, which adds `--trust` and `--dangerously-bypass-hook-trust`:
  - `--trust` "Save[s] trust for this project …, including MCP commands outside the sandbox."
  - `--dangerously-bypass-hook-trust` runs hooks without persisted trust.

  Concrete case, run against the patched `families.own_sandbox_on`: `["codex","exec","--sandbox","workspace-write","--trust"]` returns `True` and `argv_widening` returns `None`. So `_builder_launch` (`leaves.py:4256` onward) sets `unconfined = ""` and prints no "ran unconfined" line. The project is the lane worktree, which the builder writes. `--dangerously-bypass-hook-trust` gives the same result.
  - Fix: add both flags to codex's `sandbox_off_argv` and cover them with a cell.
  - Side note: the 0.172.0 binary no longer carries the string `full-auto` at all, so `--full-auto` in `sandbox_on_argv` is stale. That one fails closed, because codex rejects the flag.
- NEEDS-HUMAN [human] — `families.py:100-101`, `:405-406` and `docs/04-do.md:563`: "confined" is read from argv alone. The docs disclaim only one direction: a sandbox *switched on* outside argv is not seen. The other direction, a sandbox *widened* outside argv, is not disclaimed. Concrete case:
  - `~/.codex/config.toml` (or a `-p <profile>` layer, `$CODEX_HOME/<name>.config.toml`) sets `[sandbox_workspace_write] writable_roots = ["/home/<user>/development"]`. The 0.172.0 binary carries `writable_roots`.
  - The argv is `codex exec --sandbox workspace-write`.
  - Result: no unconfined line, yet codex may write `<instance>/results/*`. `-p wide` also reads as confined; I checked it.

  The human must choose one of:
  - the driver pins it, e.g. appends `-c sandbox_workspace_write.writable_roots=[]` beside `temp_roots_off_argv` (check that `--add-dir <out>` survives that);
  - docs 04 "What this does not cover" names config-file widening as a residual.
- NEEDS-HUMAN [impl] — `leaves.py:4248-4252`: `TMPDIR` is redirected to the output directory only when `temp_roots_off_argv` is non-empty, which today means codex only. This rests on gemini-cli internals I could not check here, since no gemini is installed: verify against gemini-cli's `sandbox.ts` before fixing.
  - My understanding: gemini's `-s` sandbox mounts `os.tmpdir()` read-write (a docker/podman `--volume` of the tmpdir). Its macOS Seatbelt profiles allow writes under `TMP_DIR`.
  - Concrete case: the patch's own premise for codex, an instance under `/tmp`, with `argv = ["gemini","-s"]` (`families.py:194`). It reads as confined (`test_gemini_is_confined_only_with_its_sandbox_flag`), yet it could write every bundle and every lane's output directory under `/tmp`.
  - If confirmed, the cheap fix is to set `TMPDIR` to the output directory for every argv-confined family, not only codex.
- NEEDS-HUMAN [impl] — `leaves.py:3987` and `:4015`: the seeded settings carry the instance's `permissions.deny` / `permissions.ask` and then **overwrite** `policy["hooks"]` with builder_guard alone. With `--setting-sources project` (`leaves.py:5674`) and cwd = the output directory, the builder no longer loads the instance's `.claude/settings.json`.
  - Concrete case: an instance that registered its own `"hooks": {"PreToolUse": …}` there (a custom secret or command guard) had that hook fire for the builder before this patch. It now silently stops firing, with no stderr note. The seed even copies the hook's script (`_seed_builder_project`), but not its registration.
  - This is a guard failing open where the design does not say so. The shipped template registers no settings-level hooks, so it is P3-sized.
  - Fix: carry the instance's `hooks` (their `$CLAUDE_PROJECT_DIR` paths resolve to the seeded copy), or print one note naming the dropped settings keys, as Do already does for ignored `[families.claude]` keys.
- NEEDS-HUMAN [human] — sign-off item 5 is fixed only for the **seeded** sandbox. The skip at `leaves.py:3816` gets the other lanes' git dirs only via `_shut_entries(git) if sandboxed` (`leaves.py:4244`). The codex/gemini path calls `_git_links(d, git.common, gitfile)` with no `shut` (`leaves.py:4256`).
  - Concrete case: a builder configured as `codex exec --sandbox workspace-write`. The driver itself calls it confined, and its writable roots do not include the primary's `.git`. While it runs, a person runs `git -C <lane-2> sparse-checkout set --no-cone /f`. The driver then puts lane 2's `config.worktree` back to its launch bytes, undoing the person's change, and refuses this Do's copy-in.
  - That hits the rubric's "never sweep a worktree another run or a human still owns". `test_builder_sandbox.py:1272` / `:1302` encode the rollback for argv-confined codex on purpose, and `docs/04-do.md:627` declares it a residual.
  - Extending `shut` to an argv-confined builder is a one-line change. Whether argv-confinement is trustworthy enough to justify it is a scope decision, and the two codex findings above argue against it. Confirm the narrowing, or require it.
- NEEDS-HUMAN [human] — whether the real sandbox holds is shown only by the live cell `RealClaudeSandbox` (`test_builder_sandbox.py:1614`). Its assertions are strong: exact target paths, an OS or deny error naming each path, a harmless-probe precondition, the guard's own `Blocked by the builder STOP discipline` text, and a real commit. I did not run it, because it makes real model calls. My verdict on (g) is therefore provisional: sign-off must re-run the brief's command and see it pass, not skip.
<!-- pdca:leaf-complete -->
