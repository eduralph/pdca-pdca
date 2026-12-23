## Summary
**User impact:** people reviewing a finished fix are asked to clear a "missing external dependency" that nobody declared. A builder's note only has to mention external dependencies, or say there are none, at the start of a line. The opposite also happens: some real declarations are silently missed because of the bullet or emphasis in front of them.

This change makes a note count only when it actually names a dependency (or leaves the name blank), and reads the declarations that were being missed.

Reported in [#1252](https://github.com/eduralph/pdca-harness/issues/1252).

## What to look at
The rule that decides whether one line of `build-notes.md` declares a dependency. The new test file doubles as a list of examples: lines that count and lines that do not.

| Line in the builder's notes | Before | After |
|---|---|---|
| `NEEDS-HUMAN external dependency.` (tail of a wrapped sentence) | counted | ignored |
| `NEEDS-HUMAN external dependency: none` | counted | ignored |
| `NEEDS-HUMAN external dependency: protoc — cannot compile` | counted | counted |
| `- **NEEDS-HUMAN external dependency:** qemu` | missed | counted |
| `NEEDS-HUMAN external dependency protoc is missing` | counted | **ignored** |

The last row is a deliberate trade-off: that malformed shape looks the same as ordinary prose.

When a line is ambiguous it still counts, because an extra item costs one tick while a dropped one hides a gap. So a blank `NEEDS-HUMAN external dependency:` still opens an item, and a few wrapped sentences or longer ways of saying "none" still do too.

This differs from the issue text in three places, recorded in [a comment on the issue](https://github.com/eduralph/pdca-harness/issues/1252#issuecomment-7977190359): a blank marker still counts, a parenthesis, code span or bare word can name a dependency on its own, and more characters are allowed before `NEEDS-HUMAN`.

## Root cause
`_declared_external_deps` took any line that started with `NEEDS-HUMAN` and contained "external dependency" anywhere. Its prefix stripping (`line.strip().lstrip("-*").strip()`) also stopped at the space in `- **` and did not handle `+` or `_`.

## Fix
- The line must now name a dependency right after some occurrence of the words, in one of four forms: separator and value, parenthesis, code span, or one bare word. A separator with nothing after it also counts. `none` and `n/a` are not names.
- Before `NEEDS-HUMAN`, any run of `-`, `*`, `+`, `_` and whitespace is accepted.
- Only the marker line itself is read.
- The text of an item that is still returned is built as before. `dependency_halt.py` is unchanged and shares this parser.
- One sentence added to `docs/04-do.md`, and the docstring updated.

Known gaps, left for a follow-up: `external dependency: none --- <text>` and `` `external dependency sdk: none` `` (one code span) are both ignored, although each could be read as naming a dependency.

## Verification
- **Claim:** prose and "none" lines declare nothing, to either reader.
  **Checked:** `template/src/pdca_harness/assemble.py:1073-1101` and `:1126-1129`.
  **Test:** `template/tests/test_dependency_marker_prose.py:195-203`; the prose and "none" cases fail without the fix and pass with it.
- **Claim:** the listed named and blank declarations are still items.
  **Test:** same file, `:215-236`. These guard against over-correction, so most also pass without the fix; the newly accepted prefixes fail without it.
- **Claim:** the halt after the build step reads the same declarations.
  **Checked:** `template/src/pdca_harness/dependency_halt.py:87` calls the same parser; the tests above assert on both readers.
- **Claim:** the list of items to clear gets exactly one dependency row from notes holding all the prose and "none" lines plus one real declaration.
  **Test:** same file, `:255-272`, through `assemble_summary`; fails without the fix.
- **Suites:** root and driver test suites, docs lint, site render and link audit pass on the patched tree.

Fixes #1252
