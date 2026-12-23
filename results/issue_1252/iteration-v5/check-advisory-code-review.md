# Advisory code review — issue #1252 (dependency marker needs a dependency)

Lenses: (1) correctness bugs the patch introduces, and (2) reuse, simplification and efficiency. I read the patch against the target tree at `$PDCA_TARGET`. I also ran about 35 edge-case lines through both readers (`assemble._declared_external_deps` and `dependency_halt.declared_dependencies`), with `PYTHONPATH=src`.

**Verdict: no P1 or P2 findings on either lens, and no NEEDS-HUMAN items.** The rule works on one line at a time, as the brief requires (`template/src/pdca_harness/assemble.py:1097-1104`). It does not bring back `_BLOCK_RE`, `_heading_lines` or any look at neighbouring lines. `dependency_halt.py` is unchanged and still delegates to the one parser (`template/src/pdca_harness/dependency_halt.py:85-87`).

What I verified:

- **The prefix is the one the brief names.** `template/src/pdca_harness/assemble.py:1072` (`[-*+_\s]*needs-human`, case-insensitive) accepts every prefix read today, plus `+`, `_` and whitespace. All nine excluded prefixes in the test (`1.`, `>`, `###`, `- [ ]`, `- [x]`, `|`, a backtick, `•`, `No `) still return `[]`.
- **The loop terminates.** At `template/src/pdca_harness/assemble.py:1101-1102`, each `sub` removes at least one pair of `_`, so the line gets strictly shorter on every pass.
- **Edge cases fail closed.** I tried `:protoc` with no space, `—protoc`, `: — blocks` (an empty value before a spaced dash), a non-breaking space before `none`, `none.`, `N/A.`, `(none).`, `__none__` and ``` ``none`` ```. Every one gets its list's verdict, or becomes an item where the brief accepts the cost: `: (none)`, `: none (all present)`, `: none; all present` and `` external dependency ` `` with a lone backtick stay items.
- **The tests can fail and they run.** `gate-logs/C4-verify.log` shows 25 failures with the fix reverted, including the three new-prefix lines, and a pass with the fix applied. `gate-logs/T3-suite.log` shows the driver suite (`template/tests`, 4190 tests, OK), which includes the new file and the three files the brief says must stay green unchanged. `gate-logs/C5-prod-path.log` confirms the new test imports the production package. The §6 test (`template/tests/test_dependency_marker_prose.py:202-218`) goes through `assemble_summary` and pins exactly one open row, as brief (c) asks.
- **Docs and template stay in step.** `docs/04-do.md` has no copy under `template/`, so the docs edit needs no template change. Neither the new sentence nor the docstring says an empty marker is dropped (`template/src/pdca_harness/assemble.py:1116-1125`).

Optional notes. They are P3 at most and need no action in this PR:

- `template/src/pdca_harness/assemble.py:1073`: `_SPACED_DASH` (`\s+[—–-]+(?=\s|$)`) does nearly the same job as `dependency_halt._BLOCKS_SPLIT_RE` (`template/src/pdca_harness/dependency_halt.py:71`, `\s+(?:—|–|--|-)\s+`). The two differ in small ways: `_SPACED_DASH` also accepts `---` and `—-`, and also a dash at the end of the line. These differences are on purpose and harmless, because the deciding regex needs the end-of-line form for `: none —`. How the name is cut out of an item is out of scope for this brief. So this is only a pointer in case someone later unifies "the spaced dash" in one place. It is not a defect.
- `template/src/pdca_harness/assemble.py:1101-1102`: `while _UNDERSCORES_RE.search(line): line = _UNDERSCORES_RE.sub(...)` scans the line twice on each pass. A `subn` loop that stops when the count is 0 would scan it once. The emphasis regex is roughly quadratic on adversarial input. In my timing, a 3,000-character line of repeated `_a ` took about 14 ms and a 60,000-character one took about 3.5 s. Real build-notes lines are far shorter, so this is cosmetic.

I did not raise the following, because the brief puts them out of scope:

- Stray markup in the item or the name (e.g. `*NEEDS-HUMAN external dependency*: protoc` gives the name `*: protoc`, and `__…:__ qemu` gives `__ qemu`).
- The readers disagreeing on an empty marker or a lone backtick (`_declared_external_deps` returns one item, `declared_dependencies` returns no name). The brief only asks that the empty marker stays an item in `_declared_external_deps`, and the name was already dropped this way before the patch.
- `NEEDS-HUMANS …` being read as a marker. This was already true before the patch and the patch did not touch it.

<!-- pdca:leaf-complete -->
