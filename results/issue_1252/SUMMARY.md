# Result — issue 1252 / dependency-marker-needs-a-dependency

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `assemble._declared_external_deps` (`template/src/pdca_harness/assemble.py:1070-1091`) takes every build-notes line that starts with `NEEDS-HUMAN` and contains "external dependency" anywhere. A sentence that wraps just before those words ("…there is no" / "NEEDS-HUMAN external dependency.") becomes the open §6 item "external dependency.", and `NEEDS-HUMAN external dependency: none` becomes one too. `dependency_halt.declared_dependencies` (`dependency_halt.py:76-96`) reads the same parser, so the Do-exit adjudication sees the same false declarations. Fault 2 of #642. The same line match also misses a declared dependency when a bullet stands before bold (`- **NEEDS-HUMAN …`), or when the line starts with `+` or `__`; this brief fixes that too, as a second, intended change.
- Success criterion: In `template/tests/test_dependency_marker_prose.py`:
  - (a) For each line in the two "Not an item" lists under **Cases**, `assemble._declared_external_deps` returns `[]`, and so does `dependency_halt.declared_dependencies`.
  - (b) For each line in the "Still an item" list, `_declared_external_deps` returns exactly one item and `declared_dependencies` exactly one name, and both contain the dependency. For each line in the "Empty marker" list, `_declared_external_deps` returns exactly one item, whatever stands below the line. The test does not pin the exact text where today's carries stray markup (`** qemu`, `(protoc): no compiler`, the name `**` for the bold empty marker): that is a known defect, out of scope here, and its fix must not have to rewrite this test.
  - (c) Through `assemble.assemble_summary`, a build-notes file holding all the "Not an item" lines and one documented declaration puts exactly one dependency row in §6, the declared one.

  The `_declared_external_deps` half of (a), and (c), fail on the unpatched tree. (b) guards the fix: it passes there too, except for the three lines marked "new", which fail there.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: Which build-notes lines count as a declared external dependency, decided from that one line alone. This covers what follows the words and which characters may stand before `NEEDS-HUMAN`; the wider prefix (see **Cases**) is intended, not scope creep. Plus the parser's docstring, which describes today's match, and one sentence in `docs/04-do.md` (the paragraph at `:289-304`) saying that a marker line that only runs on in prose, or says `none` or `n/a`, declares nothing. Neither text may say that an empty marker is dropped. `dependency_halt.py` needs no change. / out of scope: **reading any line other than the marker line** (the value, a heading or another marker below it, a code fence or comment around it); the marker's wording in `template/agents/builder.md.jinja`; the text of an item that is still returned (stray `**` included); how `declared_dependencies` cuts the name out of an item; the plural "external dependencies", which is not read today; a marker behind anything other than the accepted prefix (`1.`, `>`, `###`, `- [ ]`, `- [x]`, `|`, a backtick, `•`), which is not read today and stays unread; everything about the deferred ledger; #606 and #607.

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

Fix #1252 so prose and explicit no-dependency markers stay out of Summary §6 and Do-exit adjudication, while named dependencies and deliberately empty markers remain visible.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines four declaration forms, the intended prefix expansion, and the accepted empty-marker behavior, with outcomes for both readers and Summary §6 (`brief.md:5`, `brief.md:19`, `brief.md:56`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the eight-test suite reported 50 assertion failures, including bogus `none` declarations from both readers and extra rows in §6 (`template/tests/test_dependency_marker_prose.py:193`, `template/tests/test_dependency_marker_prose.py:271`, `gate-logs/C4-verify.log:824`). |
| C3 Change | PASS | The change stays within the approved single-line classification and prefix scope, and §6 and Do exit share the same declaration decision (`template/src/pdca_harness/assemble.py:441`, `template/src/pdca_harness/assemble.py:1126`, `template/src/pdca_harness/dependency_halt.py:87`). |
| C4 Verification (red→green) | PASS | After restoring the patch, all 96 tests across the new regression suite and three required companion suites passed locally. The frozen C4 log independently records the eight tests passing with the fix (`template/tests/test_dependency_marker_prose.py:255`, `gate-logs/C4-verify.log:14`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve `NEEDS-HUMAN external dependency: none --- debug adapter — unavailable on CI` as a named declaration. The brief excludes `---` from its reason separators, yet both readers returned `[]` and the §6 test with this declaration produced zero rows, hiding the gap (`brief.md:21`, `template/src/pdca_harness/assemble.py:1075`, `template/tests/test_dependency_marker_prose.py:271`). |
| T1 Structure | PASS | Both consumers use the same deterministic classifier, and the regression exercises both production entry points plus Summary assembly (`template/src/pdca_harness/dependency_halt.py:87`, `template/tests/test_dependency_marker_prose.py:183`, `template/tests/test_dependency_marker_prose.py:268`). |
| T2 Shape | PASS | Local docs lint, the 80-page render and internal-link audit, the relative-link and ADR checks, and their tests passed. Both frozen docs gates also show clean renders (`docs/04-do.md:300`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`). |
| T3 Runtime | PASS | The frozen run records 62 successful root tests and a successful 4,198-test driver run with five skips. The four parser-related suites also passed locally (`gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3894`). |
| T4 Contribution | N/A | Check deferred the contribution audit because the PR description had yet to be drafted. The required substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art dispositions still cover the reviewed base — the brief records the by-path merged and closed/rejected search, and the disposable target has one synthetic commit and no remote for independent history verification (`brief.md:61`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether retaining blank or ambiguous declarations is an acceptable sign-off cost for keeping real dependency gaps visible to both §6 and Do exit (`brief.md:54`, `brief.md:56`, `template/src/pdca_harness/assemble.py:1119`). |

<!-- pdca:leaf-complete -->

### Advisory — code-review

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

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Preserve `NEEDS-HUMAN external dependency: none --- debug adapter — unavailable on CI` as a named declaration. The brief excludes `---` from its reason separators, yet both readers returned `[]` and the §6 test with this declaration produced zero rows, hiding the gap (`brief.md:21`, `template/src/pdca_harness/assemble.py:1075`, `template/tests/test_dependency_marker_prose.py:271`).
- [x] T5 Judgment — Confirm the recorded prior-art dispositions still cover the reviewed base — the brief records the by-path merged and closed/rejected search, and the disposable target has one synthetic commit and no remote for independent history verification (`brief.md:61`).
- [x] Validation — fitness-to-purpose — Decide whether retaining blank or ambiguous declarations is an acceptable sign-off cost for keeping real dependency gaps visible to both §6 and Do exit (`brief.md:54`, `brief.md:56`, `template/src/pdca_harness/assemble.py:1119`).
- [x] **What may come before `NEEDS-HUMAN`: the default rule gives two answers here, and the cases list only part of what today accepts.**
- [x] **A second change is hidden in the scope: the brief widens what the parser recognises, as well as narrowing it.** The issue is about lines that are wrongly counted (precision): prose and `none`. The #1252 body only says "Matching stays bullet- and case-insensitive." The brief adds three cases marked "new" (brief:44): `- **NEEDS-HUMAN …`, `+ NEEDS-HUMAN …`, `__NEEDS-HUMAN …:__`. Today these are missed because `line.strip().lstrip("-*").strip()` (`assemble.py:1085`) stops at the space after `-` and does not handle `+` or `_`. Catching them is a separate fix for missed declarations (recall), and it changes the marker-prefix match, not "which lines … count, decided from that one line." The same brief puts the sibling prefixes `1.`, `>`, `###`, `- [ ]` out of scope as "not read today" (brief:18), so it draws its own line in the middle of the same defect class. Either split the prefix widening out, or name it in the Defect/Scope as a second, intended change so that Check does not score it as scope creep.
- [x] **Rule form 4 can be read two ways, and the fail-closed clause then contradicts the main repro.** Form 4 (brief:24) is "ONE bare word that does not end in a colon, followed by the end of the line…". Unlike form 3 ("a space, then a code span"), it does not require a space before the word. Read literally, the `.` in `NEEDS-HUMAN external dependency.` is a one-token "word" followed by end-of-line, so the line names a dependency. The fail-closed rule (brief:55) says "Where the rule can still be read two ways, the line is an item," and "The rule decides every line; the lists are its examples." That makes the headline case (brief:32, and the Repro at :56) an item, which is the exact opposite of criterion (a). The same applies to `external dependency** here.` → `here.`. Say "a space, then one bare word containing at least one letter or digit". Otherwise the Do and Check readers can each cite the brief for opposite verdicts.
- [x] **The brief relies on an artifact this review cannot check.** Citations (brief:59) let Do reuse `iteration-v4/patch.diff` ("`_names_external_dep` without its `value_below` parameter … the test's `PROSE`, `NONE`, `NAMED` and `Section6` parts") and says "The review found no bug in that rule." Neither the diff nor `iteration-v4/SUMMARY.md` §9 (the empty-marker ruling cited at brief:61) is among the plan-review inputs. The claim that the prototype "gives the listed result for every case" (brief:11) therefore cannot be checked here. Attempt 4's rule had already been changed (the lookahead was removed), so the human should confirm that removing `value_below` does not change any listed case. In particular, the three "Empty marker" lines must stay items when nothing below them is read.
- [x] **A step the brief requires before publish is still open.** The brief reverses two rulings in the published #1252 body (brief:61). The separator-only lines move from "Not an item" to "still an item", and a parenthesis, code span or bare word now names a dependency on its own. It says "A comment on #1252 must record both before publish." `notes.json` shows `"comments":[]`. Until that comment exists, anyone reviewing against the issue body (or Check grounding on it) will read the empty-marker rows as a regression. Track it as a sign-off precondition.
- [x] **The Conflicts-with IDs were not resolved.** `Conflicts with: 1253, 710` (brief:14). There is no `dependency-state.json` in the inputs, and `gh` is not authenticated in this sandbox, so neither ID could be confirmed. Both are conflicts, not `Depends on`, so a wrong ID would not leave the bundle stuck. The issue body's own value was `child-2`, a placeholder, so the human should confirm that 1253 is the real published ID of the other half of the split.
- [x] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm merged and closed or rejected work by path for `docs/04-do.md` and the new test — Plan records both checks for `assemble.py`, and the one-commit target cannot corroborate the remaining paths (`brief.md:57`).
- [x] `template/src/pdca_harness/assemble.py:1077`: the separator regex accepts an unspaced `-` right after the words. A hyphenated compound in a wrapped sentence therefore counts as a declaration. `NEEDS-HUMAN external dependency-free build, nothing missing.` becomes a §6 item, and the halt reads `free build, nothing missing.` as its name. The brief lists a bare `-` as a separator and says an ambiguous line stays an item, so this follows the rule as written. Even so, it is the kind of prose false row #1252 was meant to remove, and the brief's list of accepted costs does not name it. A human should decide whether `-` (unlike `:`) needs a space after it, or whether this joins the accepted false rows. The cost is limited: the halt name does not resolve, so the full Check runs.
- [x] **The name comes straight after the words, with no separator.** The general rule ("What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows") classifies these lines as **Not an item**:
- [x] **A declaration that wraps after the separator.** The parser reads one line at a time (`assemble.py:1084` `splitlines()`). The brief makes `NEEDS-HUMAN external dependency:` and `… —` with no value **Not an item**. It does not say what happens when the value is on the next line, for example:
- [x] **The words appear more than once in a line, and it is unclear what "listed" covers.** The "not an item" example ``NEEDS-HUMAN item by design. No external dependency was missing: …`` shows that the words need not follow the marker directly. The brief never says which occurrence the separator test reads. Take `NEEDS-HUMAN external dependency. A real external dependency: protoc — missing`:
- [x] **The general "prose" rule drops real declarations, which goes against the brief's own invariant and its fail-closed rule.** The brief defines "Not an item" as any line where "What follows the words is neither a separator (`:`, `—`, `–`, `--`, `-`) nor a parenthesis that a separator follows". It also says that backticks around the words are emphasis. Two lines it never lists fall under that rule:
- [x] **Criterion (b) freezes known-bad names as the expected output.** "both functions return exactly what they return today: the same item text and the same dependency name". I measured what they return today. `**NEEDS-HUMAN external dependency:** qemu — no image to boot` gives the name `'** qemu'`, and `NEEDS-HUMAN external dependency (protoc): no compiler` gives the name `'(protoc): no compiler'`. Neither can match a `[[doctor.checks]]` id, so the halt will never confirm them. Cutting the name out is out of scope, and that's fine. But writing these strings into a new test as "correct" means the next fix has to rewrite this test. (b) should check that a non-empty item and name come back for these lines and leave the exact name alone. Otherwise the brief should state outright that it is pinning a defect.
- [x] **The tracker record is missing from the inputs.** The bundle holds only `brief.md`. There is no `notes.json`, no `sources/` and no `dependency-state.json`, and `gh` is not authenticated on this host. So I could not check the problem statement against the #642 thread ("Fault 2 of #642", the four unpublished attempts, the sign-off rejection of attempt 4). I also could not resolve the `Conflicts with: 1253, 710` ids. In the target source, #250 and #341 match what the brief says (`assemble.py:1071`, `dependency_halt.py:79-82`). The thread-dependent claims are unchecked, and the human should confirm them at sign-off.
- [x] **The scope is one fix plus a docs sentence, but the parser docstring change is put under the wrong label.** "Supersedes: none. The parser's docstring describes today's match and is updated with it" is in-scope work, but it is filed under Supersedes. Also, the comment at `dependency_halt.py:66-69` ("The marker's remainder after `assemble._declared_external_deps` strips `NEEDS-HUMAN`") describes the item shape. It needs no change unless the item text changes, which the brief rules out. Minor; noted so Do doesn't touch `dependency_halt.py` because of it.
- [x] T5 Judgment — Confirm prior-art coverage for the changed Do guide and new test path — Plan records a path-based merged and closed/rejected review for the parser and halt, while the supplied one-commit snapshot cannot establish coverage of the other files (`brief.md:57`).
- [x] T5 Judgment — Decide whether the brief's affected-path search is sufficient for sign-off. It records merged, closed and rejected work, while the local path query found only the synthetic base commit and the supplied copy has no remote (`brief.md:61`, `template/agents/reviewer.md.jinja:156`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-23

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up issue (from #1252 sign-off): two marker shapes are still dropped by `_declared_external_deps`: `NEEDS-HUMAN external dependency: none --- <text>` (`---` is read as a reason dash) and ``NEEDS-HUMAN `external dependency sdk: none` `` (one code span that names `sdk`).
