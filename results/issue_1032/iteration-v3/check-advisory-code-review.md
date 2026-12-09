# Advisory code review — issue #1032 (gemini builder: argv + env + `.env` confinement)

Lenses: correctness bugs the patch introduces, and reuse/simplification. Every citation is on `$PDCA_TARGET` (patched head).

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/leaves.py:5960-5962`: the env pin checks only `on` and ignores `_off`. So an argv that has `-s` and also turns the sandbox off still gets `GEMINI_SANDBOX=true` in its launch env. Examples: `-s --no-sandbox`, `-s --no-s`, `-s -s5`, or a `[families.gemini]` `effort_argv = ["--no-sandbox"]` over a `-s` argv. By the patch's own reading, gemini-cli lets `GEMINI_SANDBOX` override its argv (docs/04-do.md, "lets `GEMINI_SANDBOX` override what its argv says"), so the driver silently overrides the operator's explicit `--no-sandbox`. Two consequences:
  1. The "ran unconfined" line says the argv "carries `--no-sandbox`, which switches the sandbox off" (`families.py` `gemini_argv_unconfined`), but the builder actually runs sandboxed. The one warning line misreports what happened.
  2. An operator who added `--no-sandbox` because no container backend exists on the host (the override in `tests/test_builder_sandbox_gemini.py:315`) now gets a gemini that tries to start a sandbox, which may fail to launch, instead of the warned-unconfined run they configured.

  The brief's pin cells all use a clean `-s` argv, so it does not decide this case. Suggested fix: pin only when `on and not off`, which matches the reported reason. Then add a cell asserting that the effective env for `["gemini", "-s", "--no-sandbox"]` does not get pinned to `true`. Today `tests/test_builder_sandbox_gemini.py:296` asserts only the line, not the env. Low severity, because it fails toward *more* confinement, but the line and the behaviour disagree.

- `template/src/pdca_harness/leaves.py:5964`: `_leaf_env(env, drop) or {}`. `drop` is the non-empty `("SANDBOX",)`, so `_leaf_env` never returns `None` here (`leaves.py:633-640`) and the `or {}` is dead. Trivial simplification, P3, no action required.

## Checked and clean

- **Retry `.env` re-scan** (`leaves.py:6443-6449`). `nonlocal unconfined` is updated before the final `_after_builder(d, unconfined, …)` (`:6488`), so a `.env` planted between attempts reaches the single line. The `found not in unconfined` check stops launch-time findings from repeating. The retry cell does exercise it: the lane is fresh and the plant happens between `prompt(1)` and `prompt(2)`.
- **`_dotenv_sandbox_key`** (`leaves.py`, `_dotenv_sandbox_key`). Opening with `O_NONBLOCK` means a FIFO never blocks. The read is capped, `fd` is always closed in `finally`, and any error other than a missing file counts as a finding (fail closed, as the brief asks). The regex has no nested quantifiers, so scanning stays linear.
- **`_gemini_unconfined`**. A NUL from `%00` raises `ValueError` inside `_plain`/`realpath`; it is caught and counted. A driver grant is excluded only when *every* spelling stays inside `d`/`staging`, so a symlink escaping the bundle is caught (and has a test cell). It deliberately does not reuse `_codex_unconfined` (`leaves.py:5878`): the fenced set differs (gemini keeps the bundle grant) and so does path resolution (`resolvePath` / `decodeURIComponent`), so no shared helper is being missed.
- **Gates.** C4 is red without the fix and green with it (`gate-logs/C4-verify.log`, 51 failures before the fix). T3's reds are the claude publisher PATH check (`test_leaf_workspace_admission`, family=`claude`, at `gate-logs/T3-suite.log:2106` and `:5913`), the same one rounds 1 and 2 traced to unchanged code. The root suite's `test_render_then_slice` (`:83`) fails because a rendered run it starts exits non-zero. I did not trace which test in that run failed, but the frozen log names no gemini test. The gemini code paths do not touch either test, and the log never mentions gemini.

Apart from the one `[impl]` item above, the diff is clean on both lenses.
<!-- pdca:leaf-complete -->
