# Adversarial review — issue_1052, round 6 (the three round-5 rulings)

I tried to refute the evidence, the three round-5 fixes and the gate verdict. One refutation holds, a P3 gap against ruling 1's wording. The other attacks failed, and each is listed below with what was tried.

## Refutation

- NEEDS-HUMAN [impl] — **Ruling 1 is done for interactive Do only. A headless "normal return" with no builder started still leaves a held lane detached.** The ruling says: "when the builder never started, a normal return is a refused launch too … report it as a failed launch, not exit 0."
  - **What the patch does.** The interactive branch raises when the probe never ran (`template/src/pdca_harness/leaves.py:819-831`). The headless branch drops `started()`'s `False` and fails only on a non-zero wrapper exit (`leaves.py:853-870`). The `_exec_watched` docstring says as much: it relies on `systemd-run` exiting 1 (`leaves.py:901-904`).
  - **Concrete case, reproduced on `$PDCA_TARGET`.** I copied `test_a_wrapper_that_exits_before_the_probe_puts_it_back` (`template/tests/test_gate_input_integrity.py:1168`) and changed the wrapper to `["sh","-c","exit 0","wrapper"]`, headless.
    - `driver.advance` returns with no exception.
    - Do prints "the builder exited 0 but left no patch.diff" (`leaves.py:3714`).
    - `_lane_head()` is `(1, '')`, so the lane is still detached. `_on_its_branch` fails, and the marker shows the builder never ran.
    - The interactive subcase of the same script passes (`LeafError(0)`, lane back on `lane-own`).
  - **Docs over-claim.** `docs/07-crosscutting.md:694-695` says "so does a wrapper that exits before it runs the probe, interactive or not". `docs/04-do.md:369-372` says "A wrapper that fails before it runs the probe fails the Do with its own exit". Both hold only for a non-zero exit.
  - **Severity P3.** The one wrapper that `_memory_cap_prefix` builds (`leaves.py:322-350`) is `systemd-run --user --scope`, which exits 1 whenever it runs nothing. So this cannot happen with the shipped config.
  - **Fix.** Record the probe's `False` in the headless branch and raise `LeafError` whatever `rc` is, as at `:825-831`. Or, in `_do_build_launch`, treat `err is None and not run.get("spawned")` as a failed launch. Add the exit-0 subcases (headless and interactive) to the cell at `:1168`. Or narrow the two doc sentences to a non-zero exit and settle the rest with a follow-up issue (rubric: a P3 gets a follow-up issue).

## Attempts that did not refute

- **Evidence.**
  - I re-ran `tests.test_gate_input_integrity` on `$PDCA_TARGET` (git 2.53, Python 3.14, a working `systemd-run --user --scope`): 49 tests OK, no subtest skipped.
  - In `gate-logs/C4-verify.log` the red leg fails all three round-5 cells: `…env_interpreter_is_not_there…` 24 subtests, `…wrapper_that_exits_before_the_probe…` 2, `…config_worktree_git_copied…` 1. The green guard `…env_interpreter_is_there_starts` is not red.
  - Caveat: C4's red leg reverts to base, not to the round-4 code, so it does not by itself show these cells separate round 5 from round 4. Reading each assertion against the round-4 behaviour each ruling describes, they would:
    - round 4 raised `LeafError(127)` where the cell asserts `FileNotFoundError` naming the interpreter (`test_gate_input_integrity.py:1133-1134`);
    - round 4 returned normally where the cell asserts `LeafError` rc 42 (`:1191-1192`);
    - round 4 accepted the copied `user.name` where the cell asserts a refusal naming the lane's `config.worktree` (`:2007-2009`).
  - I could not run the round-4 code here.
- **Ruling 2, the `#!/usr/bin/env` check** (`leaves.py:950-1011`, called at `:788-797`). Each of these is judged right, or not judged as the docs list (`docs/04-do.md:669-677`):
  - a CR at the end of the line;
  - a tab between `env` and `X`;
  - `-S`, `-Snode`, and `NAME=` before `X`;
  - a NUL in the line;
  - an `X` that is a directory or a broken link (env fails there too);
  - relative or empty `PATH` entries (joined to `workdir`, as `Popen`'s child resolves them after `chdir`);
  - a FIFO at the script path (`O_NONBLOCK`, not `S_ISREG`, so not judged).

  A nested trampoline also starts and counts as spawned: `#!/usr/bin/env X`, where `X` is itself a script whose `#!` interpreter is missing. That falls under "Any other trampoline starts" (`docs/04-do.md:671`), so it is no new hole.
- **Ruling 3** (`template/src/pdca_harness/worktree.py:224-238`, `_settings` at `leaves.py:4224`). Every one of these is refused or makes git itself fail, so nothing leaks through:
  - a BOM;
  - a header and a key on one line;
  - `[core "x"]` and `[core.sparsecheckout]`;
  - `[include] path`;
  - a lone `\r` or `\v`;
  - a symlinked `config.worktree`.

  git 2.53 ignores a builder-written `<lane gitdir>/info/attributes` and reads only the common one (checked in scratch), so that is no new lane-state input. The flip of the copied `user.name` cell matches the ruling. Nothing is exempted for keys copied from the primary.
- **Verdict / T3.**
  - The T3 red is `PublisherLeafEnvironment` PATH (`gate-logs/T3-suite.log:1466`, `:3495`). `test_render_then_slice` (`:83-87`) is red for the same test inside the rendered run.
  - It reproduces with the base `leaves.py`, `progress.py`, `sweep.py` and `worktree.py` swapped in (scratch copy), so it predates this patch and is the out-of-scope red the brief names.
  - The `test_driver_slice.py` red-leg error (`C4-verify.log:240`) only mocks a new symbol; it makes no falsifiability claim.
<!-- pdca:leaf-complete -->
