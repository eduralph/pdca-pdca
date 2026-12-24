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

Fix #1252 so wrapped prose and empty or “none” dependency markers stop creating spurious §6 items while genuine declarations still reach §6 and the Do-exit check.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The four declaration forms and the next-line exception give testable rules for what reaches §6 and Do-exit, with explicit examples of the ambiguous prose the maintainer chose to retain (`brief.md:19`, `brief.md:27`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | Stashing the production change reproduced 30 assertion failures across six tests, including 18 open dependency rows where exactly one was expected (`template/tests/test_dependency_marker_prose.py:175`, `gate-logs/C4-verify.log:578`). |
| C3 Change | PASS | The diff stays within declaration eligibility, its regression coverage, and the guide update (`template/src/pdca_harness/assemble.py:1152`, `template/tests/test_dependency_marker_prose.py:157`, `docs/04-do.md:295`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 94 focused tests passed, including the six new tests and the three existing suites named in the brief (`template/tests/test_dependency_marker_prose.py:157`, `gate-logs/C4-verify.log:14`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve `(sdk:)` and the code span containing `sdk:`, and reject an empty marker before a Setext heading — the production rerun dropped both declared names from §6 and Do-exit and emitted an empty §6 item before `Next section` underlined with dashes (`template/src/pdca_harness/assemble.py:1117`, `template/src/pdca_harness/assemble.py:1122`). |
| T1 Structure | PASS | Both entry points share one deterministic eligibility rule, and the tests call the production readers directly (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/dependency_halt.py:87`, `template/tests/test_dependency_marker_prose.py:19`, `gate-logs/C5-prod-path.log:10`). |
| T2 Shape | PASS | Local docs lint, the 80-page render and internal-link audit, and the host workflow’s checker tests and base checkers all passed (`.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`). |
| T3 Runtime | PASS | The local driver suite ran 4,189 tests with 35 skips. The frozen gate records 4,189 driver tests with five skips and 62 passing root tests including render and update compatibility. The local root runner returned 77 because its Python could not import Copier (`template/Makefile:95`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3895`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed or rejected work by path for `docs/04-do.md` and the new test — Plan records both checks for `assemble.py`, and the one-commit target cannot corroborate the remaining paths (`brief.md:57`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the declaration rules fit real build notes — the maintainer owns the trade-off between extra sign-off items and overlooked dependency claims (`brief.md:50`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1252 (dependency marker needs a dependency)

Scope: `template/src/pdca_harness/assemble.py:1070-1157`, `template/tests/test_dependency_marker_prose.py`, `docs/04-do.md:295-297`. Every brief case, plus some extra edge cases, was run against the patched tree at `$PDCA_TARGET`. Every Cases line behaves as the brief specifies. C4 shows the new tests red before the fix and green after it. The other three suites stay unchanged. Findings:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/assemble.py:1117`: the empty-separator lookahead treats any next line that starts with `#` as a heading (`nxt.startswith("#")`). A value line that starts with an issue reference is dropped. For example, `NEEDS-HUMAN external dependency:` followed by `#1234 blocks the stubs` returns `[]`. The brief says a dropped declaration is the expensive direction, because it hides a gap. A Markdown ATX heading is `#{1,6}` followed by whitespace or the end of the line. Match that with something like `re.match(r"#{1,6}(\s|$)", nxt)`, and add a subtest. This is a low-likelihood case, but the code errs the wrong way.
- NEEDS-HUMAN [human] — `template/src/pdca_harness/assemble.py:1077`: the separator regex accepts an unspaced `-` right after the words. A hyphenated compound in a wrapped sentence therefore counts as a declaration. `NEEDS-HUMAN external dependency-free build, nothing missing.` becomes a §6 item, and the halt reads `free build, nothing missing.` as its name. The brief lists a bare `-` as a separator and says an ambiguous line stays an item, so this follows the rule as written. Even so, it is the kind of prose false row #1252 was meant to remove, and the brief's list of accepted costs does not name it. A human should decide whether `-` (unlike `:`) needs a space after it, or whether this joins the accepted false rows. The cost is limited: the halt name does not resolve, so the full Check runs.
- `template/src/pdca_harness/assemble.py:1108` (simplification, not blocking): `rest[len(rest) - len(rest.lstrip(_DEP_EMPHASIS)):]` is the same as `rest.lstrip(_DEP_EMPHASIS)`. The same goes for `_dep_name_given` at `:1089-1091`: it strips emphasis and whitespace twice to handle a period inside emphasis (`**none.**`). That is correct but could be written as one normalisation step. Neither changes behaviour.
- `template/src/pdca_harness/assemble.py:1152-1153` (efficiency, no action needed): `lines[i + 1:]` copies the rest of the file for each line. Short-circuit evaluation means this runs only on marker lines that contain the words, and build-notes files are small. Passing `i` and indexing instead would avoid the copy, but this is not a hot path.
- Test file `template/tests/test_dependency_marker_prose.py:81-94` (reuse, no action needed): `_stub_config` copies the per-file helper that about ten other suites define, including `test_external_dependency_section6.py:24`. This follows the existing convention, so it is not raised as a finding.

No correctness bug was found in the four forms, the `none`/`n/a` test, emphasis handling, the multi-occurrence rule or the next-line rule beyond the two items above. Both readers still share one parser, as the brief requires (`template/src/pdca_harness/dependency_halt.py:76-96`, unchanged). The test drives the production `pdca_harness` package (C5), and the §6 test goes through `assemble_summary`.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve `(sdk:)` and the code span containing `sdk:`, and reject an empty marker before a Setext heading — the production rerun dropped both declared names from §6 and Do-exit and emitted an empty §6 item before `Next section` underlined with dashes (`template/src/pdca_harness/assemble.py:1117`, `template/src/pdca_harness/assemble.py:1122`).
- [ ] T5 Judgment — Confirm merged and closed or rejected work by path for `docs/04-do.md` and the new test — Plan records both checks for `assemble.py`, and the one-commit target cannot corroborate the remaining paths (`brief.md:57`).
- [ ] Validation — fitness-to-purpose — Decide whether the declaration rules fit real build notes — the maintainer owns the trade-off between extra sign-off items and overlooked dependency claims (`brief.md:50`).
- [ ] `template/src/pdca_harness/assemble.py:1117`: the empty-separator lookahead treats any next line that starts with `#` as a heading (`nxt.startswith("#")`). A value line that starts with an issue reference is dropped. For example, `NEEDS-HUMAN external dependency:` followed by `#1234 blocks the stubs` returns `[]`. The brief says a dropped declaration is the expensive direction, because it hides a gap. A Markdown ATX heading is `#{1,6}` followed by whitespace or the end of the line. Match that with something like `re.match(r"#{1,6}(\s|$)", nxt)`, and add a subtest. This is a low-likelihood case, but the code errs the wrong way.
- [ ] `template/src/pdca_harness/assemble.py:1077`: the separator regex accepts an unspaced `-` right after the words. A hyphenated compound in a wrapped sentence therefore counts as a declaration. `NEEDS-HUMAN external dependency-free build, nothing missing.` becomes a §6 item, and the halt reads `free build, nothing missing.` as its name. The brief lists a bare `-` as a separator and says an ambiguous line stays an item, so this follows the rule as written. Even so, it is the kind of prose false row #1252 was meant to remove, and the brief's list of accepted costs does not name it. A human should decide whether `-` (unlike `:`) needs a space after it, or whether this joins the accepted false rows. The cost is limited: the halt name does not resolve, so the full Check runs.
- [ ] **The name comes straight after the words, with no separator.** The general rule ("What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows") classifies these lines as **Not an item**:
- [ ] **A declaration that wraps after the separator.** The parser reads one line at a time (`assemble.py:1084` `splitlines()`). The brief makes `NEEDS-HUMAN external dependency:` and `… —` with no value **Not an item**. It does not say what happens when the value is on the next line, for example:
- [ ] **The words appear more than once in a line, and it is unclear what "listed" covers.** The "not an item" example ``NEEDS-HUMAN item by design. No external dependency was missing: …`` shows that the words need not follow the marker directly. The brief never says which occurrence the separator test reads. Take `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing`:
- [ ] **The general "prose" rule drops real declarations, which goes against the brief's own invariant and its fail-closed rule.** The brief defines "Not an item" as any line where "What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows". It also says that backticks around the words are emphasis. Two lines it never lists fall under that rule:
- [ ] **Criterion (b) freezes known-bad names as the expected output.** "both functions return exactly what they return today: the same item text and the same dependency name". I measured what they return today. `**NEEDS-HUMAN external dependency:** qemu — no image to boot` gives the name `'** qemu'`, and `NEEDS-HUMAN external dependency (protoc): no compiler` gives the name `'(protoc): no compiler'`. Neither can match a `[[doctor.checks]]` id, so the halt will never confirm them. Cutting the name out is out of scope, and that's fine. But writing these strings into a new test as "correct" means the next fix has to rewrite this test. (b) should check that a non-empty item and name come back for these lines and leave the exact name alone. Otherwise the brief should state outright that it is pinning a defect.
- [ ] **The tracker record is missing from the inputs.** The bundle holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`, and `gh` is not authenticated on this host. So I could not check the problem statement against the #642 thread ("Fault 2 of #642", the four unpublished attempts, the sign-off rejection of attempt 4). I also could not resolve the `Conflicts with: 1253, 710` ids. In the target source, #250 and #341 match what the brief says (`assemble.py:1071`, `dependency_halt.py:79-82`). The thread-dependent claims are unchecked, and the human should confirm them at sign-off.
- [ ] **The scope is one fix plus a docs sentence, but the parser docstring change is put under the wrong label.** "Supersedes: none. The parser's docstring describes today's match and is updated with it" is in-scope work, but it is filed under Supersedes. Also, the comment at `dependency_halt.py:66-69` ("The marker's remainder after `assemble._declared_external_deps` strips `NEEDS-HUMAN`") describes the item shape. It needs no change unless the item text changes, which the brief rules out. Minor; noted so Do doesn't touch `dependency_halt.py` because of it.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve `(sdk:)` and the code span containing `sdk:`, and reject an empty marker before a Setext heading — the production rerun dropped both declared names from §6 and Do-exit and emitted an empty §6 item before `Next section` underlined with dashes (`template/src/pdca_harness/assemble.py:1117`, `template/src/pdca_harness/assemble.py:1122`).; `template/src/pdca_harness/assemble.py:1117`: the empty-separator lookahead treats any next line that starts with `#` as a heading (`nxt.startswith("#")`). A value line that starts with an issue reference is dropped. For example, `NEEDS-HUMAN external dependency:` followed by `#1234 blocks the stubs` returns `[]`. The brief says a dropped declaration is the expensive direction, because it hides a gap. A Markdown ATX heading is `#{1,6}` followed by whitespace or the end of the line. Match that with something like `re.match(r"#{1,6}(\s|$)", nxt)`, and add a subtest. This is a low-likelihood case, but the code errs the wrong way.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-22

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
