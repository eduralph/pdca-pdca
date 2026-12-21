# Adversarial review — issue 957 / guard-loads-pinned-bashwalker (iteration 7)

I tried to refute the red→green evidence, the hook, the driver's env step and the tests. Two findings hold up. Everything else I attacked held (listed at the end).

## Findings

- NEEDS-HUMAN [human] — **A native crash during the launching Python's own `import bashwalker` still ends in an "allow".** `template/.claude/hooks/builder_guard.py:238` calls `_parser_problem()`, which imports bashwalker in-process at `:147`. The `except BaseException` at `:149` cannot catch a SIGSEGV, a SIGILL or an OOM-kill, so `_exit` at `:261` is never reached. **Concrete case (reproduced):** a launching `python3` whose bashwalker kills itself with SIGSEGV on import, run as `python3 builder_guard.py --command "gh pr merge 5"` (and the same in JSON mode), exits **139**. Claude Code reads 139 as non-blocking, so the merge goes through. Main exits 2 on the same line, because it never loads native code. Through the re-run (`:198`), the same crash is caught: a negative return code gives no verdict. This launching path is the usual one: whenever `python3` on the leaf's PATH is the instance `.venv` (an activated venv, say), the stock registration `python3 "$CLAUDE_PROJECT_DIR/…"` imports tree-sitter's native extension inside the hook process. Plausible triggers are a wheel built for a newer CPU (SIGILL), a broken native build, or a leaf memory cap that gets the process killed. The brief sanctions the unbounded parent import ("only the child is time-bounded"), so the hang variant is in-scope by design. The crash variant is not discussed anywhere, and it makes the docstring claim at `:33-34` ("No failure ends in an exit other than 0 or 2") and the invariant "no failure inside the guard turns into an allow" unwarranted. The shim is unaffected (`template/src/pdca_harness/guard.py:35`, `|| exit 2`). The one fix is to always judge in an isolated child, even when the launching Python has the parser. That costs one process start per Bash call and changes criterion (4)'s "started by an interpreter that lacks bashwalker", so it is a brief-level call.

- NEEDS-HUMAN [impl] — **The one live check of the seeded-hook launch path cannot tell "parser found" from "parser missing".** The carry-forward T3 item ("confirm interpreter delivery in a real confined Claude launch") relies on offline proxies (`template/tests/test_guard_parser.py:365`, `:756`) plus the live `TheDelivery` cells, which a human runs at sign-off. Those cells skip on every gate host (`template/tests/test_builder_sandbox_claude.py:2256-2258`: 3 skips on both C4 legs). Even when a human does run them with `PDCA_TEST_LIVE_SANDBOX=1`, they only assert blocks:
  - `:2616-2618` runs `gh pr ready 1` and checks `assertIn(GUARD_BLOCK, …)`.
  - `GUARD_BLOCK` (`:109`) is `"Blocked by the builder STOP discipline"`, a prefix that `_BLOCK_MSG` and the new `_NO_PARSER_MSG` (`builder_guard.py:73-80`) share.
  - `:2664` uses `gh pr ready --help`, which is blocked either way too.

  **Concrete case:** if Claude Code did not pass `PDCA_GUARD_PYTHON` to the seeded hook copy, or the copy could not start that interpreter, every `gh` call of the confined builder would be blocked. The live cells would still pass. **Fix:** in that cell, also assert that the block is the rules' block and not the no-parser one, e.g. `assertNotIn("bashwalker", blocked[1])`. Or add one allowed step that must get through (e.g. a `gh … --help` the rules allow). Then the human's live run at sign-off is real evidence for the #919 path. No existing assertion changes; this adds one.

## Attempted and could not refute

- **Red→green evidence.** `gate-logs/C4-verify.log`: the red leg fails 102 `test_guard_parser` subtests, each for the reason the brief predicts:
  - `[]` and `{"tool_input":{"command":5}}` exit 1;
  - no candidate is started;
  - `gh pr view 5` with no parser exits 0;
  - no `PDCA_GUARD_PYTHON` on a spawned leaf;
  - the pin is reverted.

  The green leg is OK. I re-ran `tests.test_guard_parser` myself:
  - under a Python without bashwalker: 35 ran, 11 skipped with the bashwalker reason, all OK (the contributor run, criterion 8);
  - under a venv with a stub bashwalker exposing `walk`/`ParseRefused`: `test_guard_parser` and `test_guard_shim` give 41 ran, OK.

  The hook cells run the real file as a subprocess, and the env cells use the real `leaves._invoke`.
- **Criterion (2) equivalence.** I walked main's `main()` against the new `main()`/`_command` (`builder_guard.py:206-246`). With the parser present, the only inputs that change are the criterion-(6) shapes (non-dict data, non-dict `tool_input`, truthy non-string `command`) and a failed stderr write (1 becomes 2). Both are sanctioned. The re-run judges the command the parent decoded, sent as ASCII JSON (`:183`), and its stderr is relayed decoded, so it compares equal under Latin-1 and UTF-16 stdio.
- **No-parser mode as a superset of main's blocks.** Every segment main blocks normalises to a token `gh` bounded by whitespace, a separator or the start of the line in the raw text, so `\bgh\b` (`:72`) always matches it. No line main blocks is allowed without the parser.
- **Mutants the suite catches** (checked against the cells):
  - dropping `-I` from the re-run;
  - accepting a child's 0 or 2 without `_LOADED`;
  - letting a child re-run;
  - `^gh\b` in place of `\bgh\b`;
  - an unlocked probe (the race cell);
  - returning a copy on a probe miss;
  - mutating the given env;
  - ignoring `drop_env`;
  - `sys.exit` in place of `os._exit` (the unwritable-stderr cell).
- **Driver probe vs the isolated child.** `find_spec` at `template/src/pdca_harness/leaves.py:831` runs without isolation, while the child runs `-I`. That mismatch only bites when the hook's launching Python lacks bashwalker but the driver's non-isolated one finds it via PYTHONPATH or the user site. In that case the launching `python3` usually sees the same paths, and the brief accepts the fail-closed outcome. Not raised.
- **Docs.** The iteration-6 doc findings are fixed. `docs/10-upgrading-an-instance.md:92-96` now names the live checkout, and `docs/04-do.md:36-39` says "requires … to be loaded" rather than "reads with". ADR-0008's body is untouched (frontmatter stamp only), and the index row is updated. The workflow pin is checked against the template's pin (`tests/test_workflows.py`).
<!-- pdca:leaf-complete -->
