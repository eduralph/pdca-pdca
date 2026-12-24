# Advisory code review — issue #1252 (dependency marker needs a dependency)

Lenses: correctness bugs this diff introduces, and reuse, simplification or efficiency. I checked every cited line against `$PDCA_TARGET`, which has the patch applied. I ran both readers (`assemble._declared_external_deps` and `dependency_halt.declared_dependencies`) on the target with extra probe lines, beyond what the test file covers.

## Correctness

- No blocking correctness defect found. Every listed case in the brief gets its listed verdict. The C4 log shows the new suite red without the fix (50 subtest failures) and green with it. `dependency_halt.declared_dependencies` still uses the same parser (`template/src/pdca_harness/dependency_halt.py:87`), so the invariant that both readers share one parser holds. The `while` loop at `template/src/pdca_harness/assemble.py:1097` always ends, because each pass removes a pair of `_`. Lines 10,000 characters long, full of `_`, backticks, `*`, spaced dashes or whitespace, each parse in under 0.2 s. None of the new regexes backtracks badly.
- P3 (advisory, not NEEDS-HUMAN) — `template/src/pdca_harness/assemble.py:1087-1088,1099`: `_NONE_SPAN_RE` matches `[^`]*` up to the last `none` or `n/a` before the span closes. So the span is unwrapped even when other words stand between the marker's words and `none`. Both readers then return `[]` for:
  - ``NEEDS-HUMAN `external dependency sdk: none` ``
  - ``NEEDS-HUMAN `external dependency protoc none` ``

  This is inconsistent with ``NEEDS-HUMAN `external dependency sdk:` ``, which is still an item (it is in `NAMED` at test line 126 of the new file). After unwrapping, the rule reads these lines as a bare word that runs on, which the brief accepts as a cost. But the brief's fail-closed rule says a line that can be read two ways stays an item, and code-span content is literal text. These shapes are not in any list, and the sign-off said "do not redesign the rule". A follow-up issue is enough. Narrowing `[^`]*` to an optional separator (`[\s:—–-]*`) would fix it, if anyone wants to.

## Reuse / simplification / efficiency

- Nit — `template/src/pdca_harness/assemble.py:1097-1098`: the loop runs `search` and then `sub` on every pass, so each line is scanned twice. `while True: line, n = _UNDERSCORE_PAIR_RE.subn(r"*\1*", line); if not n: break` does the same work in one scan per pass. This only runs on marker lines, so it costs nothing in practice. Cosmetic.
- Nit — `template/src/pdca_harness/assemble.py:1074`: the comment `# and whitespace` on `_EMPHASIS` is hard to read on its own. `# emphasis characters and whitespace` would say what it means.

## Conventions (rubric)

- The rubric's template-sync rule does not apply. `docs/04-do.md` has no copy under `template/`. The diff adds no `pdca.toml` key and changes no workflow pin.
- Fail open or closed: an ambiguous marker line stays an item, as the brief requires. The empty-marker rows and the stray `**` left in item text are behaviour the brief asks for, not findings.
- Tests: the new suite imports production `pdca_harness` (C5 passed). It drives §6 end to end through `assemble_summary`. T3 shows the existing suites the brief names still green.

The diff is otherwise clean on both lenses. Nothing here needs a human decision.

<!-- pdca:leaf-complete -->
