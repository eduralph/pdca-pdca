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

Review of the fix that keeps prose, “none,” and empty markers without a continuation out of §6 and Do-exit while preserving real dependency declarations.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which inputs should reach both consumers, the §6 outcome, and the tolerated ambiguity (`brief.md:5`, `brief.md:19`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, the new tests failed on the false prose and “none” declarations and on the extra §6 rows (`template/tests/test_dependency_marker_prose.py:130`, `template/tests/test_dependency_marker_prose.py:196`). |
| C3 Change | PASS | The patch stays within declaration recognition, regression coverage, and the corresponding Do guide clarification (`template/src/pdca_harness/assemble.py:1136`, `docs/04-do.md:300`). |
| C4 Verification (red→green) | PASS | The independent replay matched the frozen gate’s 49 pre-fix failures, then passed all 8 new tests and the 88 existing tests in the three named suites (`gate-logs/C4-verify.log:14`, `gate-logs/C4-verify.log:930`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve literal names such as `n_one`, reject whitespace-padded `none`, and reject empty markers before unambiguous Setext headings — local production probes showed a hidden dependency and two ways to open a spurious §6 item (`template/src/pdca_harness/assemble.py:1124`, `template/src/pdca_harness/assemble.py:1130`, `template/src/pdca_harness/assemble.py:1101`). |
| T1 Structure | PASS | §6 and Do-exit still share the same deterministic declaration decision (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/dependency_halt.py:87`). |
| T2 Shape | PASS | Docs lint, the 80-page site render and link audit, and the remaining docs CI checks passed locally, consistent with the two frozen docs logs (`gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`). |
| T3 Runtime | PASS | Local offline discovery completed 4,191 tests with 35 skips and no failures. The frozen run completed 4,191 with 5 skips and passed the root render/update tests, whose local replay exited 77 because Python lacked Copier and the snapshot lacked release tags (`gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3894`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage for the changed Do guide and new test path — Plan records a path-based merged and closed/rejected review for the parser and halt, while the supplied one-commit snapshot cannot establish coverage of the other files (`brief.md:57`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the accepted treatment of ambiguous markers is suitable for sign-off after the parser preserves legitimate names — missed declarations hide verification gaps and false declarations add open §6 items (`brief.md:50`, `docs/04-do.md:289`). |

Production probes on the restored patch

- `NEEDS-HUMAN external dependency: n_one — needed for verification` and the code-span form containing `n_one` each returned `[]` from both declaration readers. The colon form also yielded no open §6 item through `assemble_summary`. Stripping internal underscores turns the literal name into the sentinel `none` (`template/src/pdca_harness/assemble.py:1124`, `template/src/pdca_harness/dependency_halt.py:87`).
- With literal tabs on both sides of `NONE.` inside the parentheses, `NEEDS-HUMAN external dependency (\tNONE.\t)` reached both declaration readers and produced an open §6 item. The normalization leaves the tabs in the candidate (`template/src/pdca_harness/assemble.py:1130`).
- For `NEEDS-HUMAN external dependency:\n\nStep 2 — verify\n---------------`, the site’s Markdown parser identified a level-two heading and `assemble_summary` still emitted `- [ ] external dependency:`. The blank line separates the marker from the heading. The regression tests cover a dash in a title underlined with `=` and a dependency value above a rule, leaving the hyphen-underlined heading after a blank line uncovered (`template/src/pdca_harness/assemble.py:1101`, `template/tests/test_dependency_marker_prose.py:56`).

The C5 import scanner’s frozen output identifies one added test that imports the production package. A local AST check confirmed the imports, and the red/green replay exercised both declaration readers and assembly (`gate-logs/C5-prod-path.log:10`, `template/tests/test_dependency_marker_prose.py:22`, `template/tests/test_dependency_marker_prose.py:211`). The prior-round `sdk:` declarations and the `#1234` continuation passed the direct production replay. Plan records that the rejected #642 attempt required explanatory text after the dash separator. The dash-separated name without explanation returned `protoc` locally (`brief.md:57`, `template/tests/test_dependency_marker_prose.py:87`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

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

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve literal names such as `n_one`, reject whitespace-padded `none`, and reject empty markers before unambiguous Setext headings — local production probes showed a hidden dependency and two ways to open a spurious §6 item (`template/src/pdca_harness/assemble.py:1124`, `template/src/pdca_harness/assemble.py:1130`, `template/src/pdca_harness/assemble.py:1101`).
- [ ] T5 Judgment — Confirm prior-art coverage for the changed Do guide and new test path — Plan records a path-based merged and closed/rejected review for the parser and halt, while the supplied one-commit snapshot cannot establish coverage of the other files (`brief.md:57`).
- [ ] Validation — fitness-to-purpose — Confirm the accepted treatment of ambiguous markers is suitable for sign-off after the parser preserves legitimate names — missed declarations hide verification gaps and false declarations add open §6 items (`brief.md:50`, `docs/04-do.md:289`).
- [ ] **The name comes straight after the words, with no separator.** The general rule ("What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows") classifies these lines as **Not an item**:
- [ ] **A declaration that wraps after the separator.** The parser reads one line at a time (`assemble.py:1084` `splitlines()`). The brief makes `NEEDS-HUMAN external dependency:` and `… —` with no value **Not an item**. It does not say what happens when the value is on the next line, for example:
- [ ] **The words appear more than once in a line, and it is unclear what "listed" covers.** The "not an item" example ``NEEDS-HUMAN item by design. No external dependency was missing: …`` shows that the words need not follow the marker directly. The brief never says which occurrence the separator test reads. Take `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing`:
- [ ] **The general "prose" rule drops real declarations, which goes against the brief's own invariant and its fail-closed rule.** The brief defines "Not an item" as any line where "What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows". It also says that backticks around the words are emphasis. Two lines it never lists fall under that rule:
- [ ] **Criterion (b) freezes known-bad names as the expected output.** "both functions return exactly what they return today: the same item text and the same dependency name". I measured what they return today. `**NEEDS-HUMAN external dependency:** qemu — no image to boot` gives the name `'** qemu'`, and `NEEDS-HUMAN external dependency (protoc): no compiler` gives the name `'(protoc): no compiler'`. Neither can match a `[[doctor.checks]]` id, so the halt will never confirm them. Cutting the name out is out of scope, and that's fine. But writing these strings into a new test as "correct" means the next fix has to rewrite this test. (b) should check that a non-empty item and name come back for these lines and leave the exact name alone. Otherwise the brief should state outright that it is pinning a defect.
- [ ] **The tracker record is missing from the inputs.** The bundle holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`, and `gh` is not authenticated on this host. So I could not check the problem statement against the #642 thread ("Fault 2 of #642", the four unpublished attempts, the sign-off rejection of attempt 4). I also could not resolve the `Conflicts with: 1253, 710` ids. In the target source, #250 and #341 match what the brief says (`assemble.py:1071`, `dependency_halt.py:79-82`). The thread-dependent claims are unchecked, and the human should confirm them at sign-off.
- [ ] **The scope is one fix plus a docs sentence, but the parser docstring change is put under the wrong label.** "Supersedes: none. The parser's docstring describes today's match and is updated with it" is in-scope work, but it is filed under Supersedes. Also, the comment at `dependency_halt.py:66-69` ("The marker's remainder after `assemble._declared_external_deps` strips `NEEDS-HUMAN`") describes the item shape. It needs no change unless the item text changes, which the brief rules out. Minor; noted so Do doesn't touch `dependency_halt.py` because of it.
- [ ] T5 Judgment — Confirm merged and closed or rejected work by path for `docs/04-do.md` and the new test — Plan records both checks for `assemble.py`, and the one-commit target cannot corroborate the remaining paths (`brief.md:57`).
- [ ] `template/src/pdca_harness/assemble.py:1077`: the separator regex accepts an unspaced `-` right after the words. A hyphenated compound in a wrapped sentence therefore counts as a declaration. `NEEDS-HUMAN external dependency-free build, nothing missing.` becomes a §6 item, and the halt reads `free build, nothing missing.` as its name. The brief lists a bare `-` as a separator and says an ambiguous line stays an item, so this follows the rule as written. Even so, it is the kind of prose false row #1252 was meant to remove, and the brief's list of accepted costs does not name it. A human should decide whether `-` (unlike `:`) needs a space after it, or whether this joins the accepted false rows. The cost is limited: the halt name does not resolve, so the full Check runs.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve literal names such as `n_one`, reject whitespace-padded `none`, and reject empty markers before unambiguous Setext headings — local production probes showed a hidden dependency and two ways to open a spurious §6 item (`template/src/pdca_harness/assemble.py:1124`, `template/src/pdca_harness/assemble.py:1130`, `template/src/pdca_harness/assemble.py:1101`).. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
