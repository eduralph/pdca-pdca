# Advisory code review — issue_1252 (dependency marker must name a dependency)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. Every line cited is on the patched target tree. I probed the patched parser directly (`PYTHONPATH=src`, read-only) on top of reading the frozen C4 log, which shows the new test red before the fix and green after it.

## Findings

- `template/src/pdca_harness/assemble.py:1101` (P3, advisory, not gating): `_is_heading` treats a bare value line followed by `---` as a Setext heading, so the marker above it is dropped. The exception is a value line that contains a spaced dash. I ran these on the patched tree:
  - `NEEDS-HUMAN external dependency:\nprotoc\n---\n` returns `[]`.
  - `…:\nlibfoo-dev\n---\n` also returns `[]`.
  - `…:\n**protoc** — missing\n---\n` stays an item.

  CommonMark does read `protoc` over `---` as an h2, so the code follows the brief's "heading ⇒ not an item" rule. Last round's carry-forward asked for exactly this Setext rejection. Still, the brief calls a dropped declaration the expensive direction, and only the spaced-dash form is kept, which is a narrow exception. A test (`VALUE_BELOW`) pins the kept form and nothing pins the dropped form, so the trade-off is not visible in the tests. This is a low-likelihood input. I'm noting it for the record, not asking for a change this round.
- `template/src/pdca_harness/assemble.py:1159` (reuse, fine): the patch reuses `split._unfenced` instead of adding a second fence tracker. That is the right call, because fence handling matches across modules, and `split` imports only `state`, so there is no import cycle. Two small notes, no action needed:
  - The helper is private (`_`-prefixed) but is now used from another module.
  - The fence flag is ignored for the marker line itself (`_fenced`). So a marker inside a fenced example still counts, as it did before the patch, and `test_a_comment_in_the_markers_own_code_fence_is_no_heading` relies on that.
- `template/src/pdca_harness/assemble.py:1162` (efficiency, fine): `lines[i + 1:]` copies the rest of the file for each marker line. It runs only after the `startswith("needs-human")` check, so the cost is O(markers × lines) on a small file. That is negligible.

## Checked, nothing found

- **Brief cases:** every "not an item" and "still an item" case in the brief behaves as specified. That includes `: n/a.`, `: N/A — …`, `` `none` ``, `_none_`, a later occurrence that names the dependency, `none of the runners…`, a parenthesis or code span that wraps onto the next line, and an empty separator followed by a heading, another marker, blank lines or the end of the file.
- **Underscore in names:** stripping `_` from the matching copy only does not break names that contain one. `my_tool` is kept with its original text.
- **Regex groups:** `form.lastgroup` (`assemble.py:1130`) cannot point at the wrong group. None of the groups are nested, and in the code-span alternative `code` closes after `ticks`.
- **One shared parser:** `dependency_halt.declared_dependencies` still delegates to `_declared_external_deps`. `dependency_halt.py` is unchanged.
- **Test strength:** the new test file goes through the production package (C5). It checks both readers in both directions, and the §6 case runs through `assemble_summary` and `signoff.open_needs_human`. It can fail: C4 shows 49 failing subtests before the fix. Names are checked with `assertIn`, as the brief requires, so they are not pinned to today's stray markup.
- **Template sync:** `docs/04-do.md` has no copy under `template/docs/`, and the patch adds no config key, so nothing needed to change under `template/`.
- **Pre-existing, outside this diff:** an ordered-list or blockquote prefix (`1. NEEDS-HUMAN …`, `> NEEDS-HUMAN …`) is still not read as a marker. The bullet strip at `assemble.py:1161` behaved the same way before the patch.

No NEEDS-HUMAN items: the diff is clean on both lenses apart from the P3 note above.

<!-- pdca:leaf-complete -->
