# Build notes: #1252, iteration 2

Target: eduralph/pdca-harness @ main (`3047b92`). Line numbers are on that base unless marked "patched".

## What changed

- `template/src/pdca_harness/assemble.py:1083-1086`: a line used to count when it started with the
  marker and held the words anywhere. It now counts only if a name stands right after some
  occurrence of the words. The item text is built as before.
- `template/src/pdca_harness/assemble.py:1068` (patched `:1070-1133`): the new code. One regex holds
  the brief's four forms, and three small functions decide "names a dependency", "a value may
  follow below" and "is a heading".
- `template/src/pdca_harness/assemble.py:18`: imports `split`, to reuse its code-fence scanner
  (`split.py:69`). `split` imports only `state` at the top, so there is no import cycle.
- `template/src/pdca_harness/assemble.py:1079`: the docstring now describes the new rule.
- `docs/04-do.md:300`: the one sentence the brief asks for.
- `template/tests/test_dependency_marker_prose.py`: new.
- `dependency_halt.py` is untouched and still reads this one parser (`dependency_halt.py:87`).

## The carried-forward findings

| Finding | Cause in attempt 1 | Now |
|---|---|---|
| `(sdk:)` and `` `sdk:` `` were dropped | the "no colon at the end" rule was applied to every form | it applies to a bare word only |
| an empty marker before an underlined heading was an item | only `#` headings were known | underlined headings count too, with or without a blank line before them |
| `#1234 blocks the stubs` was taken for a heading | `startswith("#")` | one to six `#`, then a space or the end of the line |

I ran the new test against attempt 1's parser: 22 cases fail, including all three findings. It also
shows drops nobody had flagged: a name in double backticks, a parenthesis or code span that closes
on the next line, indented code below the marker, and a `#` comment in the marker's own code fence.

## Please look at this one: it goes a step past the brief's lists

On `main`, a marker that is both bulleted and bold (`- **…external dependency:** qemu`) is not read
at all: the bullet hides the bold (`assemble.py:1084`). The same goes for `__…__`. I made both count.
The brief's rule says emphasis carries no meaning and its invariant says a named dependency is never
dropped, and this is a natural way to write the line. It is one changed `lstrip` (patched `:1161`)
with its own test, so it is easy to take out.

Other prefixes stay unread, as today: `1.`, `+`, `>`, `###` and `- [ ]`.

## Choices where the rule left room

- **A run of separators is one separator** (`:—`, `---`). `dependency_halt.py:69` reads it the same way.
- **`none —` at the end of a line is `none`.** The sentence wrapped right after the dash.
- **A `---` under `protoc — cannot compile the stubs` is read as a divider, not an underline**, so the
  line stays an item. The cost is a false row above a heading like `Step 2 — verify` underlined with
  dashes. Underlined with `=` it is always a heading.
- **Known limit:** a bare value (`protoc`) with a `---` touching it from below reads as a heading, so an
  empty marker above it is dropped. Markdown agrees, except when the marker is bulleted and the value
  sits directly under it. Getting that case exact takes about 3 more lines and passing the raw marker
  line through two functions. As text it is the same as the heading the review asked to reject.

## Ruled out

- **Requiring a blank line before an underlined heading** (strict Markdown). One condition less, but
  "Next section" directly under the marker would stay an item, which the review may have meant.
- **Tracking HTML comments** (about 8 lines, as in `rubric.py:61-73`). It matters only when the marker
  itself is commented out, and declaring nothing is right there.
- **Requiring ` — <what it blocks>` after a dash.** Rejected on #642; the brief forbids it.

## Verification

- **C4** (`engine/scripts/run-verify.sh`): PASS. Red leg: 8 tests, 49 failing cases. Green leg: all pass.
- **T2 docs, host-CI parity, C5 production path:** all pass.
- **Must stay green unchanged:** the three suites the brief names pass, also on Python 3.11 and 3.12.
- **Rule check:** 450,000 random lines against a separate reading of the rule that shares no code with
  the patch. One kind of difference: `` `none` . `` (space before the period), which the patch reads as
  `none`.
- **Heading check:** 2,574 documents against a CommonMark parser. The only non-headings dropped were
  the bulleted case above.
- **Against the old parser:** 120,000 random documents. No item was reworded, and none was added except
  for the newly read markers.
- **Commit hooks:** the repo has no formatter. The secret scan is clean on all three files.

**The full suites are not green in this sandbox.** Every failure has a cause outside the patch:

| Test | Cause | Shown by |
|---|---|---|
| 3 root tests that copy the worktree | unreadable placeholder files the sandbox puts there | on a clean clone with the patch, all 62 root tests ran and two of the three passed; the third runs the rendered suite and fails only on the rows below |
| `test_publisher_gh_finds_no_login_in_the_os_keyring_either` | Unix sockets are blocked | same failure on the unpatched base |
| `test_real_installed_copy_nests` | the sandbox's `bwrap` copy is not trusted | same failure on the unpatched base |
| `test_no_pdca_toml_is_clean_error_not_traceback` (rendered suite only) | `/tmp` is not writable, so temp dirs land inside the project | same failure on the unpatched base; passes with `TMPDIR` set |

Check's T3 run should be green. If it is not, that is news.

**Not done:** Plan's run of the rule over 4,418 real build-notes files. My role reads only this brief,
not earlier cycles. The parser now differs from the rule as written in the choices above, so repeating
that run is worth a minute before sign-off.

## Refuting my own test

- **(a) Genuine red?** Yes. The C4 gate reverted the production change and 49 cases failed, among them
  the §6 test, which got a row for each prose line instead of the one declaration.
- **(b) Production path?** Yes. It calls the real `_declared_external_deps`, `declared_dependencies`,
  `run_gates`, `assemble_summary` and `open_needs_human`. Nothing is mocked.
- **(c) Fixture includes the fault?** Yes. Every "not an item" line of the brief is in it word for word,
  after a sentence that wraps into the marker, in one file with a real declaration that must survive.

## Housekeeping

No external tool or service was missing. I left three small scratch scripts in the shared `$TMPDIR`
(`probe_base.py`, `md_check.py`, `apply_change.py`) before I noticed that working files belong inside the
harness roots. They are harmless. The logs and the clean clone are in this output directory under
`.pdca-tool-cache/`.
