# Adversarial review — issue_1052 (round 5: rebuild for the three round-4 findings)

Scope: the three round-4 findings the human ruled on (config.worktree after a killed driver, a lane check between builder retries, a wrapped command that never starts). I read the target at `$PDCA_TARGET` with the patch applied. I re-ran the evidence in this sandbox; my own commands were run with `TMPDIR` and copies kept inside this cwd.

## Refutations that landed

- NEEDS-HUMAN [human] — **A builder script whose `#!/usr/bin/env <interpreter>` names an interpreter that is not installed still counts as spawned, so the held lane is left detached instead of being put back on its branch.** The round-4 ruling was about "an executable whose interpreter is unavailable". The fix (`_EXEC_PROBE` / `_exec_watched`, `template/src/pdca_harness/leaves.py:859`, `:871`, `:895`) only sees the *first* exec. For a script starting `#!/usr/bin/env X`, the kernel runs `/usr/bin/env` and that exec succeeds. The probe's fd closes, `started()` calls `on_spawn`, and `run["spawned"]` is set (`leaves.py:4913-4917`). `env` then exits 127 without starting X. So `_do_build_command` skips `_put_back_branch` (`leaves.py:4750-4755`). The unwrapped spawn behaves the same way: `Popen` succeeds. npm-installed CLI launchers typically start with `#!/usr/bin/env node`, so this is the common real-world way an interpreter goes missing.
  - **The cell only uses a direct-path shebang.** `template/tests/test_gate_input_integrity.py:1070` writes `#!{tmp}/no-such-interpreter`, so its green does not cover the `env` form.
  - **Reproduction.** I ran a scratch copy of that cell with only the shebang changed to `#!/usr/bin/env no-such-interp-zzz`, against the production code. All 6 subtests failed (unwrapped, `env --` and real `systemd-run`, each headless and interactive). The first failure is `LeafError(127, …)`, or `None` for interactive, where `FileNotFoundError` was expected. With that assertion skipped, `_on_its_branch` fails with `(1, '') != (0, 'refs/heads/lane-own')`, so the lane is left detached. Calling `_exec_watched` directly gives `on_spawn called 1x, rc=127` both unwrapped and under `env --`.
  - **Severity.** No ref moves and the gated tree is not affected. The cost is the v5 ruling "a refused launch must not leave a reused lane changed from attached to detached", for the most common way a builder's interpreter goes missing. Other trampolines are the same class: a `#!/bin/sh` wrapper that runs `exec node …`, or a `bwrap … claude` argv whose inner command is missing.
  - **Why `[human]`.** Exec-probing cannot tell this case apart from a builder that ran and exited 127. Closing it needs a policy call:
    - (a) accept it as a residual: list it in docs 04 "What it still does not cover", and narrow the "a script whose `#!` interpreter is not there" wording at `docs/04-do.md:346`, `:366` and `docs/07-crosscutting.md:693` to say the *direct* `#!` interpreter; or
    - (b) resolve an `env` shebang's command on the run's `PATH` before the spawn (a narrow heuristic); or
    - (c) treat exit 127 before any stream output as "never started" (a broader heuristic).

  If (a) is chosen, the docs edit is builder work. Under the rubric's severity rule this reads as P3, so a follow-up issue number would settle it.

## Refutation attempts that did not land

- **Evidence (C4).** `gate-logs/C4-verify.log` shows all three round-4 cells red on the reverted base, each for the right reason:
  - the config.worktree cell: "the next Do ran the lane's filter";
  - the retry cell: `refs/heads/main` moved, "a branch moved through the lane";
  - the wrapped interpreter subtests: `LeafError(127|1, …)`, not `FileNotFoundError`.

  On base, the unwrapped subtests are red only because the round-2 put-back is missing, not because of this round's fix. I re-ran `test_gate_input_integrity` and `test_driver_slice` on the patched tree here: `Ran 164 tests … OK`. The original interpreter cell also passes here, including its real `systemd-run` legs. Each cell drives `driver.advance` / `sweep` / `for_gate` through the production modules; only `_invoke` (the spawn) or the builder is faked.
- **config.worktree check (`worktree.py:224`, `:275`).** I tried to make git see a filter where `leaves._settings` sees only sparse keys or `()`:
  - a key on the header's own line (`[filter "x"] smudge=…`);
  - a backslash continuation, including `\` before CRLF;
  - a bare CR, VT or FF, or a BOM at the start of a line;
  - a legacy dotted `[filter.x]` header;
  - `include.path` / `includeIf`;
  - a header left with no keys under it.

  Each either fails closed (`_config_lines` returns None, so `_inert` is False) or is kept as a setting, which refuses the lane. On git 2.53 I checked that a lane git dir's own `info/attributes` is not honoured (`info/` is shared), so it is not a second per-lane config channel. Every lane-git entry point I traced goes through `_lane_git_dir`: `attached`, `head`, `detach_at`, `_reset`, `reattach`, `sweep_lane` and `_reviewer_target` (`leaves.py:5275`, the `git archive` leg). `_git_hold_before_do` runs no git in the lane. A process the builder leaves running is a documented residual (`docs/04-do.md` "A process the builder leaves running"), so a race against an orphaned builder after a killed driver is not new.
- **Retry check (`leaves.py:4901`).** It runs before `hold.before_retry` and before attempt N is spawned. A HEAD put back with `settle=False` is settled by the final `_after_builder` in the `finally`. `_RetryHalt` refuses copy-in even though the second `_git_redirects` then finds nothing. With `spawned` ≥ 1, an attempt 2 that cannot start correctly gets no put-back. I found no ordering hole.
- **Probe mechanics.**
  - `-I` keeps a builder-planted `os.py` or `PYTHONPATH` in the lane cwd from loading into the probe.
  - The write end is non-inheritable before `execvp`, so the builder's children do not hold it open and EOF arrives on exec.
  - `_memory_cap_prefix` can only produce `systemd-run --user --scope`, which execs in place, so no forking wrapper can hold the pipe open and deadlock `started()`.
  - ENOEXEC and EACCES map to `OSError` / `PermissionError` the same way as an unwrapped `Popen`.
  - On a raise, `progress.run_with_heartbeat` kills and waits for the child.
- **The T3 red is not this patch's.** `test_leaf_workspace_admission.PublisherLeafEnvironment…(family='claude', interactive=True)` fails with `['PATH'] != []` on the patched tree. It fails identically on a copy with the patch's `template/src` reverse-applied. It is the out-of-scope publisher PATH red the brief names.

Verdict: no gate-integrity or ref-safety refutation of this round's three fixes. One fitness gap remains in fix 3 (the `env` shebang above), for the human to rule on.

<!-- pdca:leaf-complete -->
