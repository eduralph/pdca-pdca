# Advisory code review — issue 837 / split-children-carry-parent-prerequisites

Lenses: bugs the patch introduces, plus reuse / simplification / efficiency. All citations are to the patched tree at `$PDCA_TARGET`. I ran the patched `split._rewrite` / `_validate_ordering` on scratch bodies to check the edge cases below. All gates are green (C4 red→green, T3 suite OK).

I found no correctness bug in the main path. The things I checked that hold up:
- Fence handling: `_unfenced` marks the opening fence line as fenced, so the insert index puts the line above the fence, not inside it (`template/src/pdca_harness/split.py:884`).
- The `none` handling for both the parent and the child.
- Classifying `Child-1` as an undeclared sibling.
- The `--ids` checks staying the same (`split.py:811`).
- Inheritance happening inside `materialise`, so the convergence report sees it.
- Both branches of the closing advisory in `cli._split`.

The tests read results back through the scheduler's own readers, as the brief asks. The remaining items are minor.

- `template/src/pdca_harness/split.py:865-870` — a field also counts as computed when the only line the scheduler would read is a fenced example (`as_is[field]`), even with no parent ids and no real child line. Example: a body holding only a fenced `- **Depends on:** 77` gets an inserted `- **Depends on:** none` line. Brief criterion (2) says a field that is not computed is written "exactly as today … no `none` line is inserted", but the invariant and the fail-closed rule (Cases, last bullet) ask that the scheduler never read an example. The patch chose the invariant, which I think is the right call, and its docstring says so. It is still a third trigger the brief does not define, and it changes bytes for a parent with no outside ids. Criterion (4)'s byte-identity promise excludes fenced lookalikes, so no test is broken. Recorded for the sign-off reader, not flagged.
- NEEDS-HUMAN [impl] — `template/src/pdca_harness/split.py:213-232` (reached from `_validate_ordering`, `split.py:~585`): a sibling ref followed by a note, such as `Depends on: child-1 (needs the API)`, or two labels with no comma (`child-1 child-2`), no longer matches `_SIBLING_RE` as a whole token. It falls through to the outside-id branch and is refused with "which is not a plain tracker id — ids may hold letters, digits…". Before the patch it got "not a child of this proposal". It is still refused, so nothing unsafe ships. But the new message points the author at tracker-id syntax when they meant a sibling. A token that *starts* sibling-shaped (`re.match(r"(?i)child-\d+\b", tok)`) could get the sibling message, or a hint to drop the trailing note. No existing test pins this message.
- `template/src/pdca_harness/split.py:912` — when a child body has no `Slug` line, an inserted field goes at index 0, above the `# Brief` heading. The scheduler still reads it correctly; this only matters for how the file looks. Not flagged.
- Reuse: `template/src/pdca_harness/split.py:83-88` (`_FIELD_LABELS`) copies the label pairs that `brief.depends_on` / `conflicts_with` / `depends_on_merged` / `stacks_on` hard-code (`template/src/pdca_harness/brief.py:202`, `:215`, `:224`). If `brief.py` ever adds a spelling, the writer will stop seeing a line the reader reads. `_validate_ordering`'s read-back check (`split.py:601`) would catch that drift and refuse rather than ship it, so this is a cleanup, not a defect. The brief keeps `brief.py` out of scope, so a shared constant there would need a scope call. Not flagged.
- Efficiency: no concern. `_child_edges` runs about three times per child per accept (validate read-back, materialise, `_inheritance_notes`), each a single pass over one short body.

<!-- pdca:leaf-complete -->
