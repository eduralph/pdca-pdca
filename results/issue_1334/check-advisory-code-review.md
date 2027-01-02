# Advisory code review: correctness, reuse, efficiency

No finding needs a human decision, and I found no way past the policy in the driver's half. The notes below are minor and optional.

## Findings

- `template/src/pdca_harness/publisher_confine.py:783` (P3, correctness): `_publisher_refusal` catches only `OSError` and `ValueError`. An unlisted key in the tracked `.claude/settings.json` that holds objects nested about 900 deep parses as JSON. The recursive `_empty` (`template/src/pdca_harness/leaf_confine.py:984`) then raises `RecursionError`. I reproduced that in `_publisher_settings`, which both publish and `pdca doctor` reach through `_publisher_refusal`. By reading, both would end in a traceback instead of the one-line reason that (f) and (j) ask for. It still fails closed, as no leaf starts. `_settings_object` already turns the decoder's own `RecursionError` into a reason. Catching it here too would match.
- `template/src/pdca_harness/leaf_confine.py:653` (P3, test gap; the code is right): no cell covers the `os.path.realpath(cwd)` or the NFC step in `_claude_project_folders`. Replacing either on a scratch copy left the new test file green. If the `realpath` were lost, an instance reached through a link would have its own saved-output folder denied, against (d). The effect is lost function, not a leak.
- `template/src/pdca_harness/leaf_confine.py:1078` (P3, test gap; the code is right): dropping the `.replace("?", "")` in `_stems` also leaves the new test file green. It matters when a home's own name holds a glob character, which `_rule_path` writes as `?`.
- `template/src/pdca_harness/publisher_confine.py:919` (simplification): the `while rule and rule[-1] == "**"` loop in `_covers` is redundant, because `match` already lets `**` stand for no component. With and without it, results were the same for every pattern of up to four parts from `a`, `b`, `*`, `**`, `?` against four paths.

## What was checked

- **This round's fix:** `_read_patterns` / `_covers` refuse `..`, `../`, `.`, `./.`, `../**` and `./../**`. `issue_1/**` and `results/**` still refuse, and `/issue_1/**` and `issue_1/*` still start. About 50 spellings were run directly.
- **Docs:** `docs/03-plan.md` now says that the `WebFetch` tool runs outside the sandbox, as the carry-forward asked.
- **Tests:** the new file ran here with 119 tests, OK, 1 skipped (the live class). Of 18 guards removed or changed one at a time, 11 broke a cell. Besides those named above, three survived:
  - The symlink check in `open_up`: by reading, what the link leads to is denied either way.
  - The `_inside(target, d)` half of the linked-text check: without it the leaf is refused more often, not less.
  - The lower-casing in the MCP screen: older code that this patch moved, and I did not run the builder's suite against that change.
- **Gates:** `gate-logs/C4-verify.log` shows the red leg failing on assertions, not on an import. `gate-logs/T3-suite.log` shows both suites OK.

Not checked: whether Claude Code enforces the policy. The live test and the interactive publish are still owed at sign-off, as the brief says.

<!-- pdca:leaf-complete -->
