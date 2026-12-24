# Result — issue 1252 / dependency-marker-needs-a-dependency

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `assemble._declared_external_deps` (`template/src/pdca_harness/assemble.py:1070-1091`) takes every build-notes line that starts with `NEEDS-HUMAN` and contains "external dependency" anywhere. A sentence that wraps just before those words ("…there is no" / "NEEDS-HUMAN external dependency.") becomes the open §6 item "external dependency.", and `NEEDS-HUMAN external dependency: none` becomes one too. `dependency_halt.declared_dependencies` (`dependency_halt.py:76-96`) reads the same parser, so the Do-exit adjudication sees the same false declarations. Fault 2 of #642.
- Success criterion: In `template/tests/test_dependency_marker_prose.py`:
  - (a) `assemble._declared_external_deps` returns `[]` for each line in the "not an item" lists under **Cases**, and `dependency_halt.declared_dependencies` returns `[]` for it as well.
  - (b) For each entry in the "still an item" list, `_declared_external_deps` returns exactly one item and `declared_dependencies` exactly one name, and both contain the dependency. The two empty-separator entries return one item and no name. The test does not pin the exact text where today's carries stray markup (`** qemu`, `(protoc): no compiler`): that is a known defect, out of scope here, and its fix must not have to rewrite this test.
  - (c) Through `assemble.assemble_summary`, a build-notes file holding all the "not an item" lines and one documented declaration puts exactly one dependency row in §6, the declared one.

  The `_declared_external_deps` half of (a), and (c), fail on the unpatched tree; (b) guards the fix.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Which build-notes lines count as a declared external dependency, plus one sentence in `docs/04-do.md` (the paragraph at `:289-300`) saying that a line which names no dependency, or says `none` or `n/a`, declares nothing, and the parser's docstring, which describes today's match. `dependency_halt.py` needs no change. / out of scope: the marker's wording in `template/agents/builder.md.jinja`; the text of an item that is still returned (stray `**` included); how `declared_dependencies` cuts the name out of an item; the plural "external dependencies", which is not read today; everything about the deferred ledger; #606 and #607.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #1252’s fix so wrapped prose and explicit no-dependency markers create no §6 item or Do-exit dependency, while supported declarations still surface.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines what both consumers must retain, what they must discard, and when an empty separator can take a continuation, giving the regression a falsifiable outcome (`brief.md:5`, `brief.md:19`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the production-path regression reproduced the false dependency items from prose and `none`, including spurious rows in the assembled §6 (`template/tests/test_dependency_marker_prose.py:203`, `template/tests/test_dependency_marker_prose.py:291`, `reviewer-red.log:2094`). |
| C3 Change | PASS | The diff stays within the shared declaration filter, its tests and the matching documentation (`template/src/pdca_harness/assemble.py:1181`, `template/src/pdca_harness/dependency_halt.py:84`, `docs/04-do.md:300`). |
| C4 Verification (red→green) | PASS | The same 11 tests produced 116 failures on the stashed base and passed after the patch was restored, matching the frozen C4 evidence (`reviewer-red.log:2181`, `reviewer-green.log:4`, `gate-logs/C4-verify.log:2199`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix the empty-marker lookahead so a real heading after `</pre>` cannot open a false §6 row and a continuation naming `needs-human-check` cannot silently lose its §6 row. Both outcomes reproduced through `assemble_summary` (`template/src/pdca_harness/assemble.py:1174`, `template/src/pdca_harness/assemble.py:1210`). |
| T1 Structure | PASS | Both §6 and Do-exit still use one deterministic declaration classifier, so decisions about which lines qualify have a single source (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/dependency_halt.py:87`). |
| T2 Shape | PASS | The changed documentation passed local lint, render, relative-link and ADR checks. The host-parity log also records a clean render and link audit (`.github/workflows/docs-check.yml:40`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | All 88 tests in the three named companion suites passed locally. The frozen T3 log records that the root suite passed 62 tests and the offline driver suite completed 4,194 tests with five skips (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3882`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate recorded deferral and runs the substantive audit at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage by changed path before sign-off. The brief records the merged and closed/rejected work checked for the parser, including the rejected dash rule. The single-commit target cannot corroborate that history or establish coverage of the docs and new test paths (`brief.md:57`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the declaration boundary and documented treatment of ambiguous wrapped prose keep dependency gaps visible with an acceptable sign-off burden (`brief.md:26`, `brief.md:50`, `docs/04-do.md:300`). |

### C5 reproductions

The production `assemble_summary` calls used the same bundle setup as the §6 regression test (`template/tests/test_dependency_marker_prose.py:291`).

- `<pre>\nexample\n</pre>\nNEEDS-HUMAN external dependency:\n# Next section\n` produced `- [ ] external dependency:`. The project’s Markdown parser recognizes `# Next section` as a heading after `</pre>`, so §6 should be empty. The lookahead keeps the HTML block open until a blank line (`template/src/pdca_harness/assemble.py:1174`).
- ``NEEDS-HUMAN external dependency:\n`needs-human-check` — unavailable\n`` produced an empty §6. The next line is the value, so §6 should contain one dependency row. The lookahead matches the start of the code span as another marker (`template/src/pdca_harness/assemble.py:1212`).

An independent AST scan confirmed the added regression test imports the production package (`template/tests/test_dependency_marker_prose.py:23`, `gate-logs/C5-prod-path.log:10`). The brief declares no external dependencies for this fix (`brief.md:54`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1252 (dependency marker must name a dependency)

Lenses: correctness bugs the patch introduces, and reuse, simplification and efficiency. Line numbers are in the patched target at `$PDCA_TARGET`.

Gate evidence: C4 is red before the fix and green after it (`gate-logs/C4-verify.log`). T3 passes, with 4194 driver tests OK (`gate-logs/T3-suite.log`). I probed the parser offline against the patched tree. Every Cases line in the brief behaves as specified. `dependency_halt.declared_dependencies` still delegates to the one parser (`template/src/pdca_harness/dependency_halt.py:76-96`). Pathological inputs (long runs of `_`, backticks, dashes and separators, and 30k-line notes) finish in under 25 ms, so the new regexes show no backtracking risk.

## Findings

- NEEDS-HUMAN [human] — **Scope and fitness of the hand-written CommonMark block walker.** `_BLOCK_RE` and `_heading_lines` (`template/src/pdca_harness/assemble.py:1114-1178`) add about 65 lines of Markdown block parsing. It handles list-item indents, tabs, the `2.` wrapped-text exception, HTML-tag blocks, link definitions, table delimiter rows and fence-length matching. All of that answers one question in the empty-separator lookahead: is the next non-blank line a heading (`assemble.py:1210-1212`)? The walker grew one shape per round in iterations 1-3, driven by adversarial C5 probes. The rubric names "Hand-written Markdown parsing" as a recurring defect class, and each shape added is more surface for the next probe. The brief's own cost model ("a false row costs one tick", and Precedence: "where the rule can still be read two ways, the line is an item") would accept a much smaller rule that errs toward keeping the item. Such a rule needs only two checks:
  - an ATX `#{1,6}(\s|$)` line outside a fence or comment;
  - a `=+`/`-+` underline directly under a non-blank, non-marker line.

  A human should decide between two options. One is to keep the full walker as the maintained contract. If so, it may deserve its own module and tests rather than living privately in `assemble.py`. The other is to cap heading detection at the simpler rule and accept false rows in the exotic shapes (lists, raw HTML, tabs). The patch is not wrong. The question is whether this precision fits the purpose.
- **Reuse (P3, folds into the item above).** `split._unfenced` (`template/src/pdca_harness/split.py:69-91`) is already the repo's fence tracker: opener char and length, closer at least as long with no info string. `_heading_lines` writes its own fence logic at `assemble.py:1172-1173`. If the walker is simplified, reuse `_unfenced` and drop the private copy. If it stays, the repo now has two fence parsers that may drift apart.
- **Asymmetry the walker exposes, outside scope (P3, issue reference rather than an in-PR fix).** The walker treats a `# …` inside a code fence or HTML comment as non-structure. The marker scan in `_declared_external_deps` (`assemble.py:1206-1213`) still reads a `NEEDS-HUMAN external dependency: <dep> — …` line inside a fence as a real declaration. `NO_HEADING_BELOW["the marker's own fence"]` in the new test pins that. So a builder who quotes the documented form in a fenced example still opens a §6 row and feeds the Do-exit halt. This was true before the patch too (pre-existing), and the brief keeps the scan out of scope. Noted only because the block state to fix it is now computed and then thrown away.
- **Minor correctness, no tag (very unlikely input).** The "another NEEDS-HUMAN line below" test `re.match(r"[\W\d_]*needs-human", lines[below], re.IGNORECASE)` (`assemble.py:1211-1212`) has no word boundary. A value line below an empty separator that starts with a word like `needs-human-review …` is taken for a marker, and the declaration is dropped, which is the expensive direction. A trailing `\b` (or `(?![\w-])`) would close this. I would not spend a round on it.
- **Minor efficiency, no tag.** `_heading_lines(lines)` (`assemble.py:1205`) walks the whole build-notes file on every call, even when no line starts with `NEEDS-HUMAN`, which is the common case. `assemble_summary` and `declared_dependencies` both call it. Computing it lazily on the first marker match would skip the walk. The measured cost is about 25 ms on 30k lines, so this is cosmetic.

No correctness bug was found in the declared-dependency rule itself (`_names_external_dep`, `assemble.py:1088-1110`), in the docstring update, or in the `docs/04-do.md` sentence. `docs/04-do.md` has no `template/` counterpart, so the template-sync rule does not apply. The new test (`template/tests/test_dependency_marker_prose.py`) imports the production package, checks both readers, and goes through `assemble_summary` for criterion (c). Per C4 it can fail.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Fix the empty-marker lookahead so a real heading after `</pre>` cannot open a false §6 row and a continuation naming `needs-human-check` cannot silently lose its §6 row. Both outcomes reproduced through `assemble_summary` (`template/src/pdca_harness/assemble.py:1174`, `template/src/pdca_harness/assemble.py:1210`).
- [ ] T5 Judgment — Confirm prior-art coverage by changed path before sign-off. The brief records the merged and closed/rejected work checked for the parser, including the rejected dash rule. The single-commit target cannot corroborate that history or establish coverage of the docs and new test paths (`brief.md:57`).
- [ ] Validation — fitness-to-purpose — Decide whether the declaration boundary and documented treatment of ambiguous wrapped prose keep dependency gaps visible with an acceptable sign-off burden (`brief.md:26`, `brief.md:50`, `docs/04-do.md:300`).
- [ ] **Scope and fitness of the hand-written CommonMark block walker.** `_BLOCK_RE` and `_heading_lines` (`template/src/pdca_harness/assemble.py:1114-1178`) add about 65 lines of Markdown block parsing. It handles list-item indents, tabs, the `2.` wrapped-text exception, HTML-tag blocks, link definitions, table delimiter rows and fence-length matching. All of that answers one question in the empty-separator lookahead: is the next non-blank line a heading (`assemble.py:1210-1212`)? The walker grew one shape per round in iterations 1-3, driven by adversarial C5 probes. The rubric names "Hand-written Markdown parsing" as a recurring defect class, and each shape added is more surface for the next probe. The brief's own cost model ("a false row costs one tick", and Precedence: "where the rule can still be read two ways, the line is an item") would accept a much smaller rule that errs toward keeping the item. Such a rule needs only two checks:
- [ ] **The name comes straight after the words, with no separator.** The general rule ("What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows") classifies these lines as **Not an item**:
- [ ] **A declaration that wraps after the separator.** The parser reads one line at a time (`assemble.py:1084` `splitlines()`). The brief makes `NEEDS-HUMAN external dependency:` and `… —` with no value **Not an item**. It does not say what happens when the value is on the next line, for example:
- [ ] **The words appear more than once in a line, and it is unclear what "listed" covers.** The "not an item" example ``NEEDS-HUMAN item by design. No external dependency was missing: …`` shows that the words need not follow the marker directly. The brief never says which occurrence the separator test reads. Take `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing`:
- [ ] **The general "prose" rule drops real declarations, which goes against the brief's own invariant and its fail-closed rule.** The brief defines "Not an item" as any line where "What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows". It also says that backticks around the words are emphasis. Two lines it never lists fall under that rule:
- [ ] **Criterion (b) freezes known-bad names as the expected output.** "both functions return exactly what they return today: the same item text and the same dependency name". I measured what they return today. `**NEEDS-HUMAN external dependency:** qemu — no image to boot` gives the name `'** qemu'`, and `NEEDS-HUMAN external dependency (protoc): no compiler` gives the name `'(protoc): no compiler'`. Neither can match a `[[doctor.checks]]` id, so the halt will never confirm them. Cutting the name out is out of scope, and that's fine. But writing these strings into a new test as "correct" means the next fix has to rewrite this test. (b) should check that a non-empty item and name come back for these lines and leave the exact name alone. Otherwise the brief should state outright that it is pinning a defect.
- [ ] **The tracker record is missing from the inputs.** The bundle holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`, and `gh` is not authenticated on this host. So I could not check the problem statement against the #642 thread ("Fault 2 of #642", the four unpublished attempts, the sign-off rejection of attempt 4). I also could not resolve the `Conflicts with: 1253, 710` ids. In the target source, #250 and #341 match what the brief says (`assemble.py:1071`, `dependency_halt.py:79-82`). The thread-dependent claims are unchecked, and the human should confirm them at sign-off.
- [ ] **The scope is one fix plus a docs sentence, but the parser docstring change is put under the wrong label.** "Supersedes: none. The parser's docstring describes today's match and is updated with it" is in-scope work, but it is filed under Supersedes. Also, the comment at `dependency_halt.py:66-69` ("The marker's remainder after `assemble._declared_external_deps` strips `NEEDS-HUMAN`") describes the item shape. It needs no change unless the item text changes, which the brief rules out. Minor; noted so Do doesn't touch `dependency_halt.py` because of it.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm merged and closed or rejected work by path for `docs/04-do.md` and the new test — Plan records both checks for `assemble.py`, and the one-commit target cannot corroborate the remaining paths (`brief.md:57`).
- [ ] `template/src/pdca_harness/assemble.py:1077`: the separator regex accepts an unspaced `-` right after the words. A hyphenated compound in a wrapped sentence therefore counts as a declaration. `NEEDS-HUMAN external dependency-free build, nothing missing.` becomes a §6 item, and the halt reads `free build, nothing missing.` as its name. The brief lists a bare `-` as a separator and says an ambiguous line stays an item, so this follows the rule as written. Even so, it is the kind of prose false row #1252 was meant to remove, and the brief's list of accepted costs does not name it. A human should decide whether `-` (unlike `:`) needs a space after it, or whether this joins the accepted false rows. The cost is limited: the halt name does not resolve, so the full Check runs.
- [ ] T5 Judgment — Confirm prior-art coverage for the changed Do guide and new test path — Plan records a path-based merged and closed/rejected review for the parser and halt, while the supplied one-commit snapshot cannot establish coverage of the other files (`brief.md:57`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Drop the empty-separator lookahead from the brief; ship only the one-line rule. - Why rejected: the one-line rule (four forms, plus empty / `none` / `n/a`) fixes the reported defect and the review found no bug in it. The empty-separator rule needs about 65 lines of hand-written Markdown block parsing (`_BLOCK_RE`, `_heading_lines`), drove most of the rebuild findings in rounds 1-3, and is still wrong in two reproduced cases: a heading after `</pre>` opens a false row, and a value on the next line that starts with `needs-human-check` is dropped. - Evidence: over 4635 build-notes files on this machine, none holds an empty marker. The patch takes declared items from 407 to 372; all 35 dropped are prose, no declaration is lost. - Change in the brief: a line whose words are followed by a separator and nothing else stays an item with today's text, whatever stands below it. Remove the "Empty separator" rule and the "Not an item - an empty separator with nothing below it" cases; list those lines under "Still an item" (one item, no name) and under the accepted known costs (a false row costs one tick). Adjust success criteria (a)-(c) to match. - Keep: the one-line rule, its cases, the `docs/04-do.md` sentence and the docstring update (minus its next-line part). Attempt 4's `_names_external_dep` and its tests for that rule can be reused; `_BLOCK_RE`, `_heading_lines` and the lookahead must not return.
- By / date: Eduard Ralph / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
