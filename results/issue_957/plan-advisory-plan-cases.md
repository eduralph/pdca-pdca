# Plan cases — #957 guard-loads-pinned-bashwalker

Inputs enumerated: hook mode (`--command` / JSON) × JSON shape; whether the parser loads in the
launching interpreter; candidate interpreter (unset / set / empty / relative / exists / dangling /
non-exec / lacks parser / exit 0, 2, other / hang); hook location (instance root / seeded copy /
template source / temp copy); the leaf env for criterion 5 (key absent / present / dropped; env None
/ dict); the test runner's interpreter (gate .venv / CI / contributor without the parser).

The default rule is stated (brief line 32, "Fail-closed rule for anything not listed"): today's
verdict with the parser loaded, otherwise `\bgh\b` → 2 and anything else → 0, and never an exit
other than 0 or 2. That rule settles the **verdict** of most remaining cells. The cells below are
ones it does not settle, because they are about **which path runs**, or about tests the brief calls
"unchanged and green".

- NEEDS-HUMAN — **Existing guard tests under an interpreter without bashwalker: unsaid.** Criterion 8 only makes the NEW file's parser cells skip ("The new test's cells that need a real bashwalker skip…"), and Cases line 31 says the regression guards stay "unchanged and green". But `template/tests/test_guard_shim.py:41-57` (`CommandMode`) and the `ShimEnv` cells, plus `template/tests/test_driver_slice.py:2645-2660` (`BuilderGuard`), run the real hook with `sys.executable`. The hook is either at `template/.claude/hooks/` (derived root `template/`, which has no `.venv`) or copied into a temp root with no `.venv`. Under criterion 3, every allow cell that names `gh` (`gh pr view 5`, `gh pr create --draft`, `gh issue list`, `gh pr create --draft --fill`) then exits 2. So a contributor run with system `python3`, or a local `tests/test_render_and_run.py` run (it runs the rendered suite with `sys.executable`, `tests/test_render_and_run.py:81`), goes red in files the brief says not to touch. The C4 gate and CI (`render-check.yml` will install the pin) hide this. The brief should decide one of three things: those cells skip too (an edit to "unchanged" files), they set `PDCA_GUARD_PYTHON`, or a red contributor run without `make install` is accepted and the AGENTS.md / CONTRIBUTING.md sentence says so.

- NEEDS-HUMAN — **Criterion 5 vs `drop_env`: unsaid.** The brief says "A value already present in the environment the leaf would get is kept", and it cites `_with_sandbox_bin`, whose docstring says "a `drop_env` that names it is respected, not undone" (`leaves.py:793-799`). It does not say what happens when a caller's `drop_env` names `PDCA_GUARD_PYTHON`. Two outcomes are possible: the key is re-added with the driver's interpreter, or the drop wins. The callers that pass a drop set today are `leaves.py:4698` (gemini), `:5695` (Do launch) and `:7986` (the publisher, whose drop removes forge/git keys). Today none of them names this key, but Do will pick a precedence rule either way. The brief also says nothing about how and when the driver decides that "that interpreter can import bashwalker". It could import inside the driver process (loading tree-sitter into the driver) or start a probe subprocess on every `_invoke`. And it does not say what happens when that probe itself fails (key not added?).

- NEEDS-HUMAN — **`PDCA_GUARD_PYTHON` value states and the ".venv candidate exists" test: partly unsaid.** Criterion 4 covers set-and-fails, non-executable and nonexistent. It does not cover these:
  - `PDCA_GUARD_PYTHON=""` (set or unset? It matters because a set value forbids the `.venv` fallback, and criterion 5 keeps whatever value is present).
  - A relative path (relative to what? the hook's cwd is the builder's output dir).
  - A `.venv/bin/python3` that is a **dangling symlink**. This is the usual state of a venv after the system Python it was built from is upgraded or removed. "The FIRST candidate that exists" gives two results depending on whether Do uses `exists()` (follows the link → skip to the next candidate) or `lexists()` (start fails → criterion 3).
  - Whether an instance-root `.venv` that exists but fails then falls through to the `$CLAUDE_PROJECT_DIR` candidates. "At most once" implies no, but the only stated no-fallback case is a set `PDCA_GUARD_PYTHON` (Cases line 23).

  Each one needs a stated outcome or an explicit pointer to the default rule.

- NEEDS-HUMAN — **What counts as "lacks bashwalker" in the launching interpreter: unsaid for non-`ImportError` failures.** Criterion 3 requires `import bashwalker` to succeed *and* expose `walk` and `ParseRefused`, but the only fixture is a module that raises `ImportError` (Cases line 21). The brief does not say whether these states start the interpreter search (criterion 4) or go straight to the criterion (3) verdict:
  - The native tree-sitter wheel fails to load (`OSError`, or another exception from a version mismatch).
  - The module imports but lacks `walk` or `ParseRefused`.
  - The import is slow past the bound.

  It also does not say whether the parent's child-side check (the child "also lacks bashwalker") uses the same definition.

- NEEDS-HUMAN — **JSON-mode input when the parser is missing: two rules overlap.** Criterion 6 and the Exit-codes case say unparseable stdin and every non-tool-call input exit 0. Criterion 3 says a line whose raw text contains `\bgh\b` exits 2 when no parser is reachable. For truncated JSON such as `{"tool_input":{"command":"gh pr merge 5"` and for `{"tool_input":"gh pr merge 5"}` (`tool_input` is a string; today that crashes at `builder_guard.py:95` with exit 1 and is not in the listed shapes), the brief does not say which rule wins. It also does not say whether the parent decides "non-tool-call → 0" before or after it looks for and starts a candidate, which changes the asserted start counts. The brief also never says how the JSON payload reaches the child (stdin forwarded byte for byte vs re-encoded) while criterion 2 requires main's exact stderr.

Could not fault the rest after a real attempt. The `--command` mode with no argument, a child killed by a signal, a hang, a non-executable candidate, the Windows layout, the seeded copy with no `.venv`, the shim's `|| exit 2` (`guard.py:35`) and the missing hook file / missing `gh` (`guard.py:58-59`) are each covered by a named case or by the default rule.

<!-- pdca:leaf-complete -->
