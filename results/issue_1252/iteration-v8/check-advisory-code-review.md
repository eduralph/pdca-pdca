# Advisory code review: issue #1252 (dependency marker needs a dependency)

Lenses: correctness bugs the patch introduces, and reuse, simplification or efficiency. Every citation is on the target at `$PDCA_TARGET`.

**Verdict: I found no correctness defect in this diff. I found no NEEDS-HUMAN item.**

## What I checked

- **The rule gives each brief line its listed verdict.** I ran both readers (`assemble._declared_external_deps` and `dependency_halt.declared_dependencies`) on extra edge cases. Bulleted and `[impl]`-tagged markers, tab indents, `n/a — …`, `(none) (protoc)` and a non-breaking space before the dash all behave as the brief's rule and its fail-closed clause say. The readers still share one parser (`template/src/pdca_harness/dependency_halt.py:87`). `dependency_halt.py` is unchanged, as the brief asks.
- **Item text is cut from the original line, not the rewritten one.** `_UNDERSCORE_PAIR_RE` rewrites `_x_` to `*x*` only on a local copy in `_names_external_dep` (`template/src/pdca_harness/assemble.py:1094-1095`). The item is still cut from the original `line` (`assemble.py:1123-1125`), so the text of an item that is still returned keeps today's form, as Scope requires.
- **The rewrite loop always ends.** Each pass that finds a match replaces at least one `_…_` pair, so the number of underscores goes down every time (`assemble.py:1094-1095`).
- **The wider prefix still reads every prefix read today.** `[-*+_\s]*needs-human` (`assemble.py:1073`) covers the old `strip().lstrip("-*").strip()` prefixes. It does not read the block-structure prefixes the brief keeps unread. The test checks those in `UNREAD`.
- **The tests can fail, and they exercise production code.** The C4 log (`gate-logs/C4-verify.log`) shows 48 failures on the unpatched tree. They are exactly the PROSE and NONE lines the old prefix already read, the Section6 test, and the four lines behind the new prefix. No old NAMED line regressed, which matches the brief's "(b) passes there too, except …". C5 confirms that the test imports `pdca_harness`. T3 passes: 4198 tests OK, including the three existing suites the brief requires to stay green unchanged.
- **Docs and template are in step.** `docs/04-do.md` has no rendered copy under `template/`. The new sentence (`docs/04-do.md:300-301`) does not say that an empty marker is dropped, as the brief requires.

## Minor notes (P3, no action needed)

- **The rewrite loop scans twice per pass.** `template/src/pdca_harness/assemble.py:1094-1095` calls `search` and then `sub` on every pass. A `subn` loop (`line, n = RE.subn(...)` until `n == 0`) gives the same result with half the scans. This is cosmetic: the loop runs only on marker lines.
- **Separator values can be slow on absurd lines.** The lazy `.*?` value with its spaced-dash lookahead (`assemble.py:1077`, the `_SPACED_DASH` alternation) is quadratic in line length. My probe took about 1.3 s for a 20,000-space line after `external dependency:` and under 0.5 s at 5,000. A real build-notes line is far shorter, so this has no practical effect.
- **Two edge cases land on the brief's accepted-cost side.** `…: none..` (two periods) is treated as none, and `` …: `` `` (an empty code span after the separator) is an item that the halt reports with no name, like any empty marker today. Neither is a case the brief lists, and neither changes a listed verdict.

<!-- pdca:leaf-complete -->
