# Advisory code review: correctness and simplification

One defect worth fixing and one small false refusal. Paths are on `$PDCA_TARGET`. I read the full patch, ran the new test file there (81 tests, OK, 1 skipped: the live `RealClaudePublisher` cell), and probed the new screens with cases of my own.

## Findings

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/publisher_confine.py:1001` (via `template/src/pdca_harness/leaf_confine.py:889-892`): **the publisher starts without the operator's own denies when their settings file cannot be read.** `_operator_denies` catches the parse or read error, prints "the leaf runs under the harness's alone", and continues. This patch makes that path serve the publisher, and extends it to `.claude/settings.local.json`.
  - Reproduced: with `{"permissions":{"deny":["Read(~/private/**)"]},}` (a trailing comma) in either `settings.local.json` or `~/.claude/settings.json`, `run_publish` started the leaf, with no deny for `~/private`.
  - Why it matters: the brief's (d) promises these denies and its last Cases rule is fail-closed. The same fault in the tracked `settings.json` does refuse the leaf. `docs/03-plan.md:614` states the carried denies without this exception, and no cell covers it.
  - Suggested fix: for the publisher only, raise `ValueError` when one of the `_operator_settings` files is there but unreadable, so it takes the existing "not started" path. Leave the Check leaves' best-effort behaviour alone. Add a cell per file.

- `template/src/pdca_harness/leaf_confine.py:1386`: minor, fails closed. The test for `..` after a wildcard is a substring test on the joined path, not a test for a `..` component. A rule that stays inside the instance, such as `Edit(docs/*..md)`, therefore refuses the leaf with a message saying it may write outside (reproduced). `if ".." in parts[cut:]` is both simpler and exact.

## Checked, no finding

- **Edit-rule screen:** `~`, `//`, `../`, symlinked, escaped, unclosed and variable paths are refused from both the argv and the tracked settings; bare `Edit` / `Write` and inside paths pass.
- **Write denies:** nested, linked and external bundle roots, and texts that are links, behave as the brief's (h) says.
- **Launch order:** refusals come before the target copy is built, and a policy failure after that still discards the copy through `finally`.
- **Code moved from `leaves.py` to `leaf_confine.py`:** behaviour is unchanged for the builder, apart from the wording "leaf's sandbox" in one message.
- **Reuse:** the argv screen, settings reader and `Edit` rule writer are shared with the builder instead of copied.

Not verified here: that Claude Code enforces the policy. The live cell was skipped in my run, so it is no evidence for that half.

<!-- pdca:leaf-complete -->
